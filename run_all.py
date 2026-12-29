#!/usr/bin/env python3
"""One command for every number of tlt P1b (CPU; no network, no real data).

  python3 run_all.py --out results

Steps run in the fixed ledger order of protocol A4 (see tlt/ledger.py). Any
leak or ledger violation stops the run with exit code 3 and a STOPPED line.
--inject <check> commits one deliberate violation (used by the tests).
"""
import argparse
import hashlib
import json
import os
import random
import resource
import statistics
import subprocess
import sys
import time

import torch

from tlt import gold as goldmod
from tlt import head as H
from tlt import leaks
from tlt import metrics as M
from tlt import readout as RO
from tlt.enumerate import answer_table, type_valid_programs
from tlt.ledger import Ledger, LedgerError, LeakError, Store, sha256_file
from tlt.worlds import SCHEMAS, TASKS, generate_pool
from tlt_export.exporter import readable

REPO = os.path.dirname(os.path.abspath(__file__))
SPLIT_SEED = hashlib.sha256(b"tlt-p1-split-2026-12-28").hexdigest()   # protocol A4
TRAIN_PCT = 65                                                        # protocol F19 (bibliography)
INJECTIONS = ["none", "L1", "L2", "L3", "L4", "L5", "L6", "order", "checksum"]


def panel_of(family):
    return "train" if int(hashlib.sha256((SPLIT_SEED + "|" + family).encode()).hexdigest(), 16) % 100 < TRAIN_PCT else "heldout"


def jdump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, sort_keys=True, indent=1)


class Log:
    def __init__(self, path):
        self.f = open(path, "w")
        self.t0 = time.time()

    def __call__(self, *a):
        line = "[%8.2fs] " % (time.time() - self.t0) + " ".join(str(x) for x in a)
        print(line, flush=True)
        self.f.write(line + "\n")
        self.f.flush()


def _inject_shared_id(pool, split_of, root_type):
    """Give a held-out graph an entity id that a training graph of the same world uses."""
    for world in ("bib",):
        tr = next(g for g, v in pool if g["world"] == world and split_of(g["graph_id"]) == "train")
        he = next(g for g, v in pool if g["world"] == world and split_of(g["graph_id"]) == "heldout")
        typ = root_type if root_type else "Journal"
        src = next(e for e, t in tr["entities"].items() if t == typ)
        dst = next(e for e, t in he["entities"].items() if t == typ)
        he["entities"][src] = he["entities"].pop(dst)
        he["facts"] = [[r, src if s == dst else s, src if o == dst else o] for r, s, o in he["facts"]]
        for q in he["queries"]:
            q["a1"] = src if q["a1"] == dst else q["a1"]
            q["a2"] = src if q["a2"] == dst else q["a2"]


def _skew_layout(g, gold):
    """Make the first-displayed record a witness of a gold answer wherever possible (L5 violation)."""
    rel = leaks.DISPLAY_FIRST[g["world"]]
    wit = leaks._witnesses(g)
    first = {}
    for q in g["queries"]:
        if gold[q["qid"]] and q["a1"] not in first:
            ws = sorted(wit(q))
            if ws and g["entities"].get(q["a1"]) in ("Paper", "Trial", "Manuscript"):
                first[q["a1"]] = ws[0]
    g["facts"] = [f for f in g["facts"] if not (f[0] == rel and f[1] in first)] + \
        [[rel, a, w] for a, w in sorted(first.items())]


def _randomize_layout(g):
    """Seeded re-draw of the display-first record within each family (protocol L5)."""
    rel = leaks.DISPLAY_FIRST[g["world"]]
    member = {"listedFirst": "cites", "shownFirst": "armOf^-1", "firstEvent": "hasEvent"}[rel]
    rng = random.Random("tlt-p1b-layout|" + g["graph_id"])
    kids = {}
    for r, s, o in g["facts"]:
        if member.endswith("^-1") and r == member[:-3]:
            kids.setdefault(o, []).append(s)
        elif r == member:
            kids.setdefault(s, []).append(o)
    facts = [f for f in g["facts"] if f[0] != rel]
    for a in sorted(kids):
        facts.append([rel, a, rng.choice(sorted(kids[a]))])
    g["facts"] = facts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results")
    ap.add_argument("--per-world", type=int, default=90)
    ap.add_argument("--steps", type=int, default=H.STEPS)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--tasks", nargs="+", default=sorted(TASKS))
    ap.add_argument("--inject", choices=INJECTIONS, default="none")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--setting", choices=sorted(H.SETTINGS), default="S0",
                    help="F3 setting (S0 = F3 as first fixed; F3a = the setting chosen in docs/F3a_PLAN.md)")
    ap.add_argument("--f3b", default=None,
                    help="P1b-2 candidate adopted as F3b (docs/P1b2_PLAN.md): its recipe and start policy replace "
                         "the setting's training; starts 4000 + 100 s + i")
    ap.add_argument("--exclude-pool-seeds", nargs="*", default=[],
                    help="generator seeds of earlier pools whose ids the new held-out graphs must not use")
    ap.add_argument("--heldout-seed", default=None,
                    help="generator seed of NEW held-out graphs; the original held-out panel is then kept as 'seen'")
    a = ap.parse_args(argv)
    try:
        return run(a)
    except (LeakError, LedgerError) as e:
        print("STOPPED: %s: %s" % (type(e).__name__, e), flush=True)
        with open(os.path.join(a.out, "STOPPED"), "w") as f:
            f.write("%s: %s\n" % (type(e).__name__, e))
        return 3


def run(a):
    t_start = time.time()
    torch.set_num_threads(a.threads)
    torch.use_deterministic_algorithms(True)
    root = os.path.abspath(a.out)
    os.makedirs(root, exist_ok=True)
    for p in ("STOPPED",):
        if os.path.exists(os.path.join(root, p)):
            os.remove(os.path.join(root, p))
    log = Log(os.path.join(root, "run.log"))
    led = Ledger(os.path.join(root, "ledger.jsonl"), root)
    log("tlt P1b run; torch", torch.__version__, "python", sys.version.split()[0], "inject", a.inject,
        "steps", a.steps, "seeds", a.seeds, "tasks", a.tasks)

    # (1) sources frozen ---------------------------------------------------
    led.begin("freeze_sources")
    pool = generate_pool(a.per_world)
    new_ids = set()
    if a.heldout_seed:
        used = set()
        for g, _ in pool:
            used.update(g["entities"])
            used.add(g["graph_id"][1:])
        for ps in a.exclude_pool_seeds:   # F3b run: also disjoint from the F3a held-out and development pools
            for g, _ in generate_pool(a.per_world, seed=ps, used=set(used)):
                used.update(g["entities"])
                used.add(g["graph_id"][1:])
        fresh = generate_pool(a.per_world, seed=a.heldout_seed, used=used)
        fresh = [(g, v) for g, v in fresh if panel_of(g["graph_id"]) == "heldout"]
        new_ids = {g["graph_id"] for g, _ in fresh}
        pool = pool + fresh
    if a.inject in ("L1", "L2"):
        _inject_shared_id(pool, panel_of, "Paper" if a.inject == "L2" else None)
    written = []
    ids, roots, types = {}, {}, {}
    value_strings = set()
    for g, values in pool:
        gid = g["graph_id"]
        jdump(os.path.join(root, "data", "graphs", gid + ".json"), g)
        jdump(os.path.join(root, "data", "values", gid + ".json"), values)
        written += ["data/graphs/%s.json" % gid, "data/values/%s.json" % gid]
        ids[gid] = sorted(g["entities"])
        types[gid] = sorted(g["entities"])
        roots[gid] = sorted(e for e, t in g["entities"].items() if t in leaks.ROOT_TYPES)
        value_strings.update(str(v) for v in values.values())
    if a.inject == "L4":
        g0 = pool[0][0]
        gid0 = g0["graph_id"]
        ids[gid0] = ids[gid0] + ["year2018ab"]
    jdump(os.path.join(root, "data", "ids.json"), ids)
    jdump(os.path.join(root, "data", "roots.json"), roots)
    written += ["data/ids.json", "data/roots.json"]
    led.end("freeze_sources", written, {"graphs": len(pool), "per_world": a.per_world,
                                        "heldout_seed": a.heldout_seed, "new_heldout_graphs": len(new_ids)})
    log("freeze_sources:", len(pool), "graphs")

    # (2) families ---------------------------------------------------------
    led.begin("assign_families")
    families = {g["graph_id"]: g["graph_id"] for g, _ in pool}   # one constructed graph = one family = one panel
    jdump(os.path.join(root, "data", "families.json"), families)
    led.end("assign_families", ["data/families.json"], {"families": len(families)})

    # (3) split, (4) publish ---------------------------------------------
    led.begin("split")
    split = {gid: panel_of(f) for gid, f in families.items()}
    if a.heldout_seed:   # F3a final run: original held-out panel is already seen; the new graphs are the test
        split = {gid: ("heldout" if gid in new_ids else ("seen" if side == "heldout" else side))
                 for gid, side in split.items()}
    jdump(os.path.join(root, "data", "split.json"), split)
    led.end("split", ["data/split.json"], {"seed_string": "tlt-p1-split-2026-12-28", "train_pct": TRAIN_PCT,
                                            "train": sum(v == "train" for v in split.values()),
                                            "heldout": sum(v == "heldout" for v in split.values()),
                                            "seen": sum(v == "seen" for v in split.values())})
    led.begin("publish_split")
    led.note_read("data/split.json")
    led.end("publish_split", [], {"split_sha256": sha256_file(os.path.join(root, "data", "split.json"))})
    log("split:", sum(v == "train" for v in split.values()), "train /", sum(v == "heldout" for v in split.values()), "held-out families")
    store = Store(root, led, split)
    world_of = {g["graph_id"]: g["world"] for g, _ in pool}
    del pool   # from here on, graphs are read through the store only

    # leak checks on the id index ------------------------------------------
    led.begin("leak_checks_ids")
    led.note_read("data/ids.json")
    led.note_read("data/roots.json")
    checks = {}
    checks["L2"] = leaks.l2_records(ids, roots, split)
    checks["L1"] = leaks.l1_disjoint(ids, split)
    checks["L4_ids"] = leaks.l4_identifiers(ids, types, [], [])
    led.end("leak_checks_ids", [], checks)
    log("leak checks on ids:", checks)

    train_ids = sorted(g for g in split if split[g] == "train")
    held_ids = sorted(g for g in split if split[g] == "heldout")
    seen_ids = sorted(g for g in split if split[g] == "seen")

    # (5) vocabulary and roster from training only (L3) -------------------
    led.begin("vocabulary")
    vocab, roster = {}, {}
    tr_graphs = {}
    for gid in train_ids:
        g = store.load(gid)
        tr_graphs[gid] = g
        vocab.setdefault(g["world"], set()).update(f[0] for f in g["facts"])
        roster.setdefault(g["world"], set()).update(g["entities"].values())
    if a.inject == "L3":
        rel = store.path(held_ids[0])
        led.note_read(rel)   # a held-out file read around the firewall
        with open(os.path.join(root, rel)) as f:
            vocab[world_of[held_ids[0]]].update(x[0] for x in json.load(f)["facts"])
    checks["L3"] = leaks.l3_vocabulary(led.reads, split, sorted(set().union(*vocab.values())))
    for t in a.tasks:
        if TASKS[t]["answer"] not in roster[TASKS[t]["world"]]:
            raise LeakError("L3: answer type of %s not in the training roster" % t)
    vocab = {w: sorted(v) for w, v in vocab.items()}
    roster = {w: sorted(v) for w, v in roster.items()}
    jdump(os.path.join(root, "vocab.json"), {"vocab": vocab, "roster": roster,
                                              "candidates": {t: "every entity of type %s in the panel" % TASKS[t]["answer"] for t in a.tasks}})
    # L4: scan of the training model inputs
    checks["L4_train_inputs"] = leaks.l4_identifiers({}, {}, [(gid, json.dumps(tr_graphs[gid])) for gid in train_ids], sorted(value_strings))
    led.end("vocabulary", ["vocab.json"], {"vocab": vocab, "L3": checks["L3"], "L4_train_inputs": checks["L4_train_inputs"]})
    log("vocabulary:", vocab)

    # training labels ---------------------------------------------------
    led.begin("labels_train")
    gold_tr = {}
    for gid in train_ids:
        led.note_read(store.path(gid))
        gold_tr[gid] = goldmod.gold_answers(tr_graphs[gid])
    jdump(os.path.join(root, "labels_train.json"), {gid: {q: sorted(s) for q, s in d.items()} for gid, d in gold_tr.items()})
    led.end("labels_train", ["labels_train.json"], {"questions": sum(len(d) for d in gold_tr.values())})

    # L5 layout ------------------------------------------------------------
    led.begin("layout_check")
    if a.inject == "L5":
        for gid in train_ids:
            _skew_layout(tr_graphs[gid], gold_tr[gid])
    l5 = {}
    randomized = {}
    l5_written = []
    for world in sorted(vocab):
        gw = [(tr_graphs[g], gold_tr[g]) for g in train_ids if world_of[g] == world]
        hits, n = leaks.layout_share(gw)
        share = hits / n if n else 0.5
        rnd = False
        if not (0.4 <= share <= 0.6) and a.inject != "L5":
            for g, _ in gw:
                _randomize_layout(g)
                p = "data/graphs_layout_randomized/%s.json" % g["graph_id"]
                jdump(os.path.join(root, p), g)
                l5_written.append(p)
            rnd = True
            hits, n = leaks.layout_share(gw)
        randomized[world] = rnd
        l5[world] = leaks.l5_check(hits, n, rnd)
        for g, _ in gw:
            led.note_read(store.path(g["graph_id"]))
    checks["L5"] = l5
    led.end("layout_check", l5_written, l5)
    log("L5 layout:", l5)

    # train (F2, F3) -------------------------------------------------------
    led.begin("train")
    for gid in train_ids:
        led.note_read(store.path(gid))
    runs = {}
    written = []
    for task in a.tasks:
        world = TASKS[task]["world"]
        ops = H.library(vocab[world])
        gs = [tr_graphs[g] for g in train_ids if world_of[g] == world]
        labels = {}
        for g in gs:
            labels.update(gold_tr[g["graph_id"]])
        b = H.Batch(gs, ops, task, labels)
        if a.f3b:
            for s in a.seeds:
                for init, (theta, loss, extra) in _train_f3b(b, a.f3b, s).items():
                    runs[(task, s, init)] = (theta, loss)
                    p = "models/all_inits/%s_s%d_init%d.json" % (task, s, init)
                    jdump(os.path.join(root, p), {"task": task, "seed": s, "init": init, "train_loss": loss,
                                                  "steps": a.steps, "lr": H.LR, "f3b": a.f3b, **extra,
                                                  **H.weights_json(theta, ops)})
                    written.append(p)
                    log("train %s seed %d init %d: loss %.6g export %s" % (
                        task, s, init, loss, readable([ops[int(k)] for k in torch.argmax(theta, 1)])))
            continue
        for s in a.seeds:
            for i in range(3):
                init = 10 * s + i
                t0 = time.time()
                theta, loss = H.train_one(b, init, a.steps, a.setting)
                runs[(task, s, init)] = (theta, loss)
                p = "models/all_inits/%s_s%d_init%d.json" % (task, s, init)
                jdump(os.path.join(root, p), {"task": task, "seed": s, "init": init, "train_loss": loss,
                                              "steps": a.steps, "lr": H.LR, "setting": a.setting,
                                              "setting_cfg": H.SETTINGS[a.setting],
                                              **H.weights_json(theta, ops)})
                written.append(p)
                log("train %s seed %d init %d: loss %.6g (%.1fs) export %s" % (
                    task, s, init, loss, time.time() - t0,
                    readable([ops[int(k)] for k in torch.argmax(theta, 1)])))
    led.end("train", written, {"optimizer": "Adam", "lr": H.LR, "steps": a.steps, "setting": a.setting, "f3b": a.f3b,
                               "setting_cfg": H.SETTINGS[a.setting],
                               "loss": "per-candidate BCE on sigmoid(8(s-0.5)), mean over candidates (selection: plain BCE at final T)",
                               "inits": "10s, 10s+1, 10s+2"})

    # select init by training loss (F2) ---------------------------------
    led.begin("select")
    chosen = {}
    written = []
    for task in a.tasks:
        ops = H.library(vocab[TASKS[task]["world"]])
        for s in a.seeds:
            cands = [(v[1], k[2]) for k, v in sorted(runs.items()) if k[0] == task and k[1] == s]
            loss, init = min(cands)
            chosen[(task, s)] = init
            p = "models/%s_s%d.weights.json" % (task, s)
            jdump(os.path.join(root, p), H.weights_json(runs[(task, s, init)][0], ops))
            written.append(p)
    led.end("select", written, {"%s_s%d" % k: v for k, v in chosen.items()})

    if a.inject == "order":
        led.begin("open_heldout")   # before calibration and freezing: must stop

    # calibrate tau on training single-answer questions (A5) -------------
    led.begin("calibrate")
    taus = {}
    for task in a.tasks:
        world = TASKS[task]["world"]
        ops = H.library(vocab[world])
        gs = [tr_graphs[g] for g in train_ids if world_of[g] == world]
        for g in gs:
            led.note_read(store.path(g["graph_id"]))
        if a.inject == "L6":
            gs = gs + [store.load(next(h for h in held_ids if world_of[h] == world))]
        labels = {}
        for g in gs:
            labels.update(gold_tr[g["graph_id"]])
        b = H.Batch(gs, ops, task, labels)
        for s in a.seeds:
            wj = json.load(open(os.path.join(root, "models/%s_s%d.weights.json" % (task, s))))
            with torch.no_grad():
                sc = H.scores(H.theta_from_weights(wj), b)
            qs = []
            for qi, qid in enumerate(b.qids):
                gi = int(b.qg[qi])
                cmap = {b.index[gi][j]: float(sc[qi, j]) for j in range(sc.shape[1]) if b.cand[qi, j] > 0}
                qs.append((cmap, set(labels[qid])))
            tau, info = RO.calibrate(qs)
            taus["%s_s%d" % (task, s)] = {"tau": tau, **info}
    jdump(os.path.join(root, "models", "thresholds.json"), taus)
    led.end("calibrate", ["models/thresholds.json"], taus)
    log("thresholds:", {k: round(v["tau"], 4) for k, v in taus.items()})

    led.begin("freeze_threshold")
    frozen = ["models/thresholds.json"] + ["models/%s_s%d.weights.json" % (t, s) for t in a.tasks for s in a.seeds]
    for p in frozen:
        led.note_read(p)
    led.end("freeze_threshold", frozen, {})
    tau_mtime = os.path.getmtime(os.path.join(root, "models", "thresholds.json"))
    checks["L6"] = leaks.l6_reads(led.rows, split)

    if a.inject == "checksum":
        p = os.path.join(root, "models", "%s_s%d.weights.json" % (a.tasks[0], a.seeds[0]))
        wj = json.load(open(p))
        wj["slots"][0]["weights"][0] += 0.5
        jdump(p, wj)

    # held-out ------------------------------------------------------------
    led.begin("open_heldout")
    led.end("open_heldout", [], {"heldout_families": len(held_ids), "seen_families": len(seen_ids)})
    led.begin("evaluate")
    led.verify()                     # weights and thresholds unchanged since frozen
    he_graphs = {}
    first_read = time.time()
    for gid in held_ids + seen_ids:
        he_graphs[gid] = store.load(gid)
        if randomized.get(world_of[gid]):
            _randomize_layout(he_graphs[gid])
    checks["A5"] = leaks.a5_frozen_first(led.rows, tau_mtime, first_read)
    checks["L4_heldout_inputs"] = leaks.l4_identifiers({}, {}, [(g, json.dumps(he_graphs[g])) for g in held_ids + seen_ids], sorted(value_strings))
    gold_he = {gid: goldmod.gold_answers(he_graphs[gid]) for gid in held_ids + seen_ids}
    nm_he = {gid: goldmod.near_miss_answers(he_graphs[gid]) for gid in held_ids}
    nm_tr = {gid: goldmod.near_miss_answers(tr_graphs[gid]) for gid in train_ids}
    # the exporter reads graph files from disk: write any randomized held-out graph next to the frozen one
    he_paths = {gid: os.path.join(root, store.path(gid)) for gid in held_ids + seen_ids}
    for gid in held_ids + seen_ids:
        if randomized.get(world_of[gid]):
            he_paths[gid] = os.path.join(root, "data", "graphs_layout_randomized", gid + ".json")
            jdump(he_paths[gid], he_graphs[gid])

    rows = []
    seen_rows = []
    programs = {}
    panels = [("heldout", held_ids, rows, "exports")]
    if seen_ids:
        panels.append(("seen", seen_ids, seen_rows, os.path.join("exports", "seen")))
    for task, (panel, panel_ids, prow, exdir) in [(t, p) for t in a.tasks for p in panels]:
        world = TASKS[task]["world"]
        ops = H.library(vocab[world])
        gids = [g for g in panel_ids if world_of[g] == world]
        gs = [he_graphs[g] for g in gids]
        b = H.Batch(gs, ops, task)
        for s in a.seeds:
            wpath = os.path.join(root, "models/%s_s%d.weights.json" % (task, s))
            wj = json.load(open(wpath))
            tau = taus["%s_s%d" % (task, s)]["tau"]
            with torch.no_grad():
                sc = H.scores(H.theta_from_weights(wj), b)
            # the standalone exporter, in its own process, given only weights and facts
            outp = os.path.join(root, exdir, "%s_s%d.json" % (task, s))
            os.makedirs(os.path.dirname(outp), exist_ok=True)
            cmd = [sys.executable, "-m", "tlt_export.exporter", "--weights", wpath, "--out", outp, "--graphs"] + [he_paths[g] for g in gids]
            subprocess.run(cmd, cwd=REPO, check=True)
            ex = json.load(open(outp))
            if panel == "heldout":
                programs["%s_s%d" % (task, s)] = {"program": ex["program"], "slots": ex["slots"]}
            for qi, qid in enumerate(b.qids):
                gi = int(b.qg[qi])
                g = gs[gi]
                gid = g["graph_id"]
                q = next(x for x in g["queries"] if x["qid"] == qid)
                cmap = {b.index[gi][j]: float(sc[qi, j]) for j in range(sc.shape[1]) if b.cand[qi, j] > 0}
                head_set = RO.readout(cmap, tau)
                exp = ex["graphs"][gid][qid]
                exp_set = set(exp["answers"])
                gset = gold_he[gid][qid]
                fs = {tuple(f) for f in g["facts"]}
                wok = sum(M.witness_ok(exp["witness"][y], fs, q["a1"], q["a2"], y) for y in exp["answers"])
                prow.append({"task": task, "depth": TASKS[task]["depth"], "seed": s, "family": gid, "qid": qid,
                             "card": M.card(gset), "export_exact": int(exp_set == gset), "head_exact": int(head_set == gset),
                             "agree": int(exp_set == head_set), "witness_ok": wok, "witness_n": len(exp["answers"]),
                             "logloss": M.logloss(cmap, gset)})
            log("eval %s %s seed %d: %s" % (panel, task, s, M.summarize([r for r in prow if r["task"] == task and r["seed"] == s])))

    # U1: near misses and exhaustive enumeration ----------------------------
    nearmiss = {}
    enum = {}
    for task in a.tasks:
        world = TASKS[task]["world"]
        gtr = [tr_graphs[g] for g in train_ids if world_of[g] == world]
        ghe = [he_graphs[g] for g in held_ids if world_of[g] == world]
        qhe = [(g["graph_id"], q["qid"]) for g in ghe for q in g["queries"] if q["task"] == task]
        qtr = [(g["graph_id"], q["qid"]) for g in gtr for q in g["queries"] if q["task"] == task]
        nearmiss[task] = {}
        for name in goldmod.NEAR_MISSES[task]:
            nearmiss[task][name] = {
                "heldout_questions": len(qhe),
                "heldout_differ": sum(nm_he[g][q][name] != gold_he[g][q] for g, q in qhe),
                "train_differ": sum(nm_tr[g][q][name] != gold_tr[g][q] for g, q in qtr),
            }
        progs = type_valid_programs(task)
        at_he = answer_table(progs, ghe, task)
        at_tr = answer_table(progs, gtr, task)
        wrong_he = {p: sum(at_he[p][q] != gold_he[g][q] for g, q in qhe) for p in progs}
        wrong_tr = {p: sum(at_tr[p][q] != gold_tr[g][q] for g, q in qtr) for p in progs}
        empty_he = sum(bool(gold_he[g][q]) for g, q in qhe)
        exact = [p for p in progs if wrong_he[p] == 0]
        others = [wrong_he[p] for p in progs if wrong_he[p] > 0] + [empty_he]
        min_tr = min(list(wrong_tr.values()) + [sum(bool(gold_tr[g][q]) for g, q in qtr)])
        fit = [p for p in progs if wrong_tr[p] == min_tr]
        enum[task] = {
            "type_valid_programs": len(progs) + 1,
            "exact_on_heldout": len(exact),
            "exact_on_heldout_programs": sorted({readable(list(p)) for p in exact}),
            "other_programs": len(others),
            "other_min_heldout_wrong": min(others),
            "other_median_heldout_wrong": statistics.median(others),
            "always_empty_heldout_wrong": empty_he,
            "train_min_errors": min_tr,
            "train_equally_fitting": len(fit),
            "train_fitting_all_exact_on_heldout": all(wrong_he[p] == 0 for p in fit),
            "heldout_questions": len(qhe),
            "heldout_disagreement_nu": sum(len({at_he[p][q] for p in fit}) > 1 for g, q in qhe) / len(qhe),
        }
        log("U1 %s: %s" % (task, {k: v for k, v in enum[task].items() if k != "exact_on_heldout_programs"}))
        log("near misses %s: %s" % (task, nearmiss[task]))
    led.end("evaluate", [], {"rows": len(rows)})

    # report ---------------------------------------------------------------
    led.begin("report")
    summary = build_summary(rows, a, programs, taus, chosen, runs, checks, nearmiss, enum, split)
    if seen_rows:
        summary["seen"] = {
            "note": "original held-out panel (generator seed %s): ALREADY SEEN before F3a; not used for Gate 1" % "tlt-p1b-constructed-2026-12-29",
            "by_seed": {s: M.summarize([r for r in seen_rows if r["seed"] == s]) for s in a.seeds},
            "by_task_seed": {"%s_s%d" % (t, s): M.summarize([r for r in seen_rows if r["task"] == t and r["seed"] == s])
                             for t in a.tasks for s in a.seeds}}
        with open(os.path.join(root, "rows_seen.jsonl"), "w") as f:
            for r in seen_rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    elapsed = time.time() - t_start
    ru_self = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    ru_kids = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    summary["run"] = {"seconds": round(elapsed, 1), "peak_rss_kib_self": ru_self, "peak_rss_kib_children_max": ru_kids,
                      "torch": torch.__version__, "python": sys.version.split()[0], "threads": a.threads}
    jdump(os.path.join(root, "summary.json"), summary)
    with open(os.path.join(root, "tables.md"), "w") as f:
        f.write(tables_md(summary))
    with open(os.path.join(root, "rows.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    led.end("report", ["summary.json", "tables.md", "rows.jsonl"] + (["rows_seen.jsonl"] if seen_rows else []), {"gate": summary["gate"]})
    n = led.verify()
    log("ledger verified:", n, "files; gate:", summary["gate"])
    log("run time %.1fs; peak RSS self %d KiB, children max %d KiB" % (elapsed, ru_self, ru_kids))
    return 0


def _train_f3b(b, cand, s):
    """F3b training of one (task, seed): {init: (theta, plain BCE, record)} of the starts trained to the end.
    Policy B32x4 trains every start 100 steps and reruns the 4 lowest to 2,000 (same run, deterministic)."""
    from candidates_p1b2 import CANDIDATES, POLICIES, RECIPES, gate_inits
    from tlt.train_p1b2 import PROBE_STEP, train_start
    rname, pname = CANDIDATES[cand]
    recipe, pol = RECIPES[rname], POLICIES[pname]
    inits = gate_inits(s, pol["probes"])
    if pol["keep_after_probe"] < pol["probes"]:
        probes = {i: train_start(b, i, recipe, steps=PROBE_STEP)[2] for i in inits}
        keep = sorted(inits, key=lambda i: (probes[i], i))[:pol["keep_after_probe"]]
    else:
        probes, keep = {}, inits
    out = {}
    for i in sorted(keep):
        th, loss, p100 = train_start(b, i, recipe)
        out[i] = (th, loss, {"recipe": rname, "policy": pname, "plain_bce_step100": p100,
                             "probe_losses_of_seed": {str(k): v for k, v in sorted(probes.items())}})
    return out


def build_summary(rows, a, programs, taus, chosen, runs, checks, nearmiss, enum, split):
    S = {"config": {"per_world": a.per_world, "steps": a.steps, "seeds": a.seeds, "tasks": a.tasks,
                    "train_pct": TRAIN_PCT, "split_seed_string": "tlt-p1-split-2026-12-28",
                    "setting": a.setting, "setting_cfg": H.SETTINGS[a.setting], "heldout_seed": a.heldout_seed,
                    "f3b": a.f3b, "exclude_pool_seeds": a.exclude_pool_seeds},
         "families": {"train": sum(v == "train" for v in split.values()), "heldout": sum(v == "heldout" for v in split.values()),
                      "seen": sum(v == "seen" for v in split.values())}}
    S["by_seed"] = {s: M.summarize([r for r in rows if r["seed"] == s]) for s in a.seeds}
    for s in a.seeds:
        rs = [r for r in rows if r["seed"] == s]
        S["by_seed"][s]["ci_export_exact"] = M.bootstrap(rs, "export_exact")
        S["by_seed"][s]["ci_head_exact"] = M.bootstrap(rs, "head_exact")
        S["by_seed"][s]["ci_agree"] = M.bootstrap(rs, "agree")
    S["by_depth_seed"] = {"d%d_s%d" % (d, s): M.summarize([r for r in rows if r["depth"] == d and r["seed"] == s])
                          for d in (1, 2, 3) for s in a.seeds}
    S["by_card_seed"] = {"%s_s%d" % (c, s): M.summarize([r for r in rows if r["card"] == c and r["seed"] == s])
                         for c in ("empty", "single", "multiple") for s in a.seeds}
    S["by_task_seed"] = {"%s_s%d" % (t, s): M.summarize([r for r in rows if r["task"] == t and r["seed"] == s])
                         for t in a.tasks for s in a.seeds}
    S["programs"] = programs
    S["gold_rules"] = {t: TASKS[t]["rule"] for t in a.tasks}
    S["thresholds"] = taus
    S["selected_init"] = {"%s_s%d" % k: v for k, v in chosen.items()}
    S["train_losses"] = {"%s_s%d_init%d" % k: v[1] for k, v in runs.items()}
    S["checks"] = checks
    S["near_miss"] = nearmiss
    S["enumeration"] = enum
    gate = {}
    for s in a.seeds:
        b = S["by_seed"][s]
        gate[s] = {"export_all_exact": b["export_exact"] == b["n"], "agreement": b["agree_rate"],
                   "pass": b["export_exact"] == b["n"] and b["agree_rate"] >= 0.99}
    S["gate"] = gate
    S["misses"] = [r for r in rows if not (r["export_exact"] and r["head_exact"] and r["agree"])][:200]
    return S


def tables_md(S):
    cfg = S["config"]
    out = ["# tlt P1b results (all figures measured by run_all.py)", "",
           "F3 setting: %s %s; held-out generator seed: %s" % (cfg.get("setting", "S0"), json.dumps(cfg.get("setting_cfg"), sort_keys=True),
                                                             cfg.get("heldout_seed") or "original pool"), ""]

    def tab(title, keyf, keys):
        out.append("## " + title)
        out.append("")
        out.append("| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |")
        out.append("|---|---|---|---|---|---|---|---|")
        for k, label, s in keys:
            b = keyf[k]
            if not b.get("n"):
                continue
            out.append("| %s | %d | %d | %d (%.3f) | %d (%.3f) | %d (%.3f) | %d / %d | %.4f |" % (
                label, s, b["n"], b["export_exact"], b["export_exact_rate"], b["head_exact"], b["head_exact_rate"],
                b["agree"], b["agree_rate"], b["witness_ok"], b["witness_n"], b["logloss_family_weighted"]))
        out.append("")
    seeds = S["config"]["seeds"]
    tab("By seed (all held-out questions)", S["by_seed"], [(s, "all", s) for s in seeds])
    out.append("Family-clustered 95% bootstrap intervals (2,000 resamples, seed 0):")
    out.append("")
    for s in seeds:
        b = S["by_seed"][s]
        out.append("- seed %d: export exact %s, head exact %s, agreement %s" % (s, b["ci_export_exact"], b["ci_head_exact"], b["ci_agree"]))
    out.append("")
    tab("By depth (premises joined) and seed", S["by_depth_seed"], [("d%d_s%d" % (d, s), "depth %d" % d, s) for d in (1, 2, 3) for s in seeds])
    tab("By gold answer count and seed", S["by_card_seed"], [("%s_s%d" % (c, s), c, s) for c in ("empty", "single", "multiple") for s in seeds])
    tab("By task and seed", S["by_task_seed"], [("%s_s%d" % (t, s), t, s) for t in S["config"]["tasks"] for s in seeds])
    out.append("## Exported programs and thresholds")
    out.append("")
    out.append("| task | gold rule | seed | selected init | exported program | tau |")
    out.append("|---|---|---|---|---|---|")
    for t in S["config"]["tasks"]:
        for s in seeds:
            k = "%s_s%d" % (t, s)
            out.append("| %s | %s | %d | %d | %s | %.4f |" % (t, S["gold_rules"][t], s, S["selected_init"][k], S["programs"][k]["program"], S["thresholds"][k]["tau"]))
    out.append("")
    out.append("## Near-miss rules: questions that tell them from the gold rule")
    out.append("")
    out.append("| task | near-miss rule | held-out questions | held-out questions where it differs | training questions where it differs |")
    out.append("|---|---|---|---|---|")
    for t, d in S["near_miss"].items():
        for name, v in d.items():
            out.append("| %s | %s | %d | %d | %d |" % (t, name, v["heldout_questions"], v["heldout_differ"], v["train_differ"]))
    out.append("")
    out.append("## Every type-valid Eq. 12 program (exhaustive)")
    out.append("")
    out.append("| task | programs | exact on all held-out | those programs (the gold rule and variants equal to it on these graphs) | other programs: fewest / median held-out questions wrong | equally fitting on training | all of them exact on held-out | nu |")
    out.append("|---|---|---|---|---|---|---|---|")
    for t, e in S["enumeration"].items():
        out.append("| %s | %d | %d | %s | %d / %s | %d | %s | %.3f |" % (
            t, e["type_valid_programs"], e["exact_on_heldout"], "; ".join(e["exact_on_heldout_programs"]),
            e["other_min_heldout_wrong"], e["other_median_heldout_wrong"], e["train_equally_fitting"],
            e["train_fitting_all_exact_on_heldout"], e["heldout_disagreement_nu"]))
    out.append("")
    out.append("## Gate (protocol A3) per seed")
    out.append("")
    for s, g in S["gate"].items():
        out.append("- seed %s: export exact on every held-out question: %s; export/head agreement %.4f; pass: %s" % (s, g["export_all_exact"], g["agreement"], g["pass"]))
    out.append("")
    if "seen" in S:
        out.append("## Original held-out graphs (ALREADY SEEN; not used for the gate)")
        out.append("")
        out.append(S["seen"]["note"] + ".")
        out.append("")
        tab("Already-seen held-out graphs, by seed", S["seen"]["by_seed"], [(s, "seen: all", s) for s in seeds])
        tab("Already-seen held-out graphs, by task and seed", S["seen"]["by_task_seed"],
            [("%s_s%d" % (t, s), "seen: " + t, s) for t in S["config"]["tasks"] for s in seeds])
    out.append("## Leak and ledger checks")
    out.append("")
    for k, v in S["checks"].items():
        out.append("- %s: %s" % (k, json.dumps(v, sort_keys=True)))
    out.append("")
    if "run" in S:
        out.append("Run: %s" % json.dumps(S["run"], sort_keys=True))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.exit(main())
