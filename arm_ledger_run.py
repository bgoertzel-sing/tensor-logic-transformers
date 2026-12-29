#!/usr/bin/env python3
"""P1d, one fold in the A4 order with ledger rows: leak checks L1-L6, seeded layout (L5), the primary computation
again under that layout, and the secondary Eq. 12 head with F3b's starts.

  python3 arm_ledger_run.py --list LIST.json --list-sha256 HEX --p1d results_p1d --fold K --out DIR [--made-up]

Written after the first scoring run (arm_scores.json) had been seen. That run had no ledger, kept the registry order as
display order (L5 asks for a seeded layout when the share is outside [0.4, 0.6]) and did not use F3b's starts for the
secondary head. arm_binding.py, the list, folds and predicted values are used unchanged.

L5: by B2.4 every training question is about the first-displayed arm, so the share is 1 under any layout. The seeded
draw only decides which registry arm is displayed first.

Secondary head. Scores are tlt.head.scores (Eq. 12). U needs a1 = t, so a1 is a two-way softmax mixture of q and t whose
logits start at 0; F3b's draws are otherwise unchanged. q(g) = product of g's slot weights and anchor weight, normalized
over the six programs. Training objective: BCE of the head's scores summed over training questions and candidates (the
sum over i in Eq. 7) + KL(q || prior), tau = 1. Starts are chosen by plain BCE as F3b says. No L-BFGS.
"""
import argparse
import hashlib
import json
import math
import os
import random
import time
from fractions import Fraction

import torch

import arm_binding as A
from candidates_p1b2 import CANDIDATES, POLICIES, RECIPES, gate_inits
from tlt import head as H
from tlt import leaks
from tlt.ledger import Ledger, LeakError, Store
from tlt.readout import calibrate
from tlt.train_p1b2 import PROBE_STEP, init_theta
from tlt_export.exporter import Facts, choose_ops, readable, run_program

NAMES = list(A.BANK)
ANCHORS = ("q", "t")
SCHEMA_WORDS = set(A.RELATIONS) | {"Trial", "Query", "Arm", "Regimen", "entities", "facts"}


def rng_of(tag, family):
    return random.Random(hashlib.sha256("|".join((A.SEED, tag, family)).encode()).hexdigest())


def graph_id(family):
    r = rng_of("graph", family)
    return "g" + "".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(10))


def lay_out(fam):
    """The family with its arms in seeded display order (arm 0 is displayed first)."""
    swap = rng_of("layout", fam["family"]).random() < 0.5
    return dict(fam, arms=fam["arms"][::-1] if swap else list(fam["arms"]), layout_swapped=swap)


# ------------------------------------------------------------------ secondary head
def batches(items, ops):
    """items: (family, presentation, arm). One batch per anchor of branch 1."""
    out = []
    for anchor in ANCHORS:
        graphs, labels = [], {}
        for n, (f, pres, arm) in enumerate(items):
            g, ids = A.present(f, pres, arm)
            qid = "%d" % n
            labels[qid] = A.gold(f, ids, arm)
            graphs.append({"entities": g["entities"], "facts": g["facts"], "queries": [
                {"qid": qid, "task": "arm", "a1": g[anchor], "a2": g["t"], "answer_type": "Regimen"}]})
        out.append(H.Batch(graphs, ops, "arm", labels))
    return out


def head_scores(theta, anc, bs):
    w = torch.softmax(anc, 0)
    return w[0] * H.scores(theta, bs[0]) + w[1] * H.scores(theta, bs[1])


def log_q(theta, anc, ops):
    lw, la = torch.log_softmax(theta, 1), torch.log_softmax(anc, 0)
    v = [sum(lw[k, ops.index(o)] for k, o in enumerate(A.BANK[g]["ops"])) + la[ANCHORS.index(A.BANK[g]["a1"])]
         for g in NAMES]
    return torch.log_softmax(torch.stack(v), 0)


def train_start(bs, ops, pi, seed, recipe, steps):
    theta = init_theta(bs[0], seed, recipe).requires_grad_(True)
    anc = torch.zeros(2, dtype=torch.float64, requires_grad=True)
    lp = torch.tensor([math.log(pi[g]) for g in NAMES], dtype=torch.float64)
    n = float(bs[0].cand.sum())
    opt = torch.optim.Adam([theta, anc], lr=H.LR)

    def parts():
        lq = log_q(theta, anc, ops)
        return H.loss_fn(head_scores(theta, anc, bs), bs[0]), (lq.exp() * (lq - lp)).sum()
    for _ in range(steps):
        opt.zero_grad()
        bce, kl = parts()
        (n * bce + kl).backward()
        opt.step()
    with torch.no_grad():
        bce, kl = parts()
    return theta.detach(), anc.detach(), float(bce), float(kl), n


def train_f3b(bs, ops, pi, seed, steps=H.STEPS):
    rname, pname = CANDIDATES["C6"]
    recipe, pol = RECIPES[rname], POLICIES[pname]
    assert recipe["pos_weight"] == "none"
    inits = gate_inits(seed, pol["probes"])
    probe = {i: train_start(bs, ops, pi, i, recipe, PROBE_STEP)[2] for i in inits}
    keep = sorted(inits, key=lambda i: (probe[i], i))[:pol["keep_after_probe"]]
    runs = {i: train_start(bs, ops, pi, i, recipe, steps) for i in keep}
    best = min(keep, key=lambda i: (runs[i][2], i))

    def share(r):
        lq = log_q(r[0], r[1], ops)
        return float(torch.sigmoid(lq[NAMES.index("J")] - lq[NAMES.index("F")]))
    info = {"seed": seed, "kept_init": best, "finalists": [
        {"init": i, "plain_bce": runs[i][2], "kl": runs[i][3], "objective": runs[i][4] * runs[i][2] + runs[i][3],
         "J_share": share(runs[i])} for i in keep]}
    return runs[best][0], runs[best][1], info


def score_dicts(theta, anc, items, ops):
    bs = batches(items, ops)
    s = head_scores(theta, anc, bs)
    return [{c: float(s[n, j]) for j, c in enumerate(bs[0].index[n]) if bs[0].cand[n, j] > 0}
            for n in range(len(items))]


def eval_head(m, items, ops):
    slots = choose_ops(H.weights_json(torch.tensor(m["theta"], dtype=torch.float64), ops))
    anchor = ANCHORS[max((0, 1), key=lambda i: (m["anchor"][i], -i))]
    sd = score_dicts(torch.tensor(m["theta"], dtype=torch.float64), torch.tensor(m["anchor"], dtype=torch.float64),
                     items, ops)
    head = exact = agree = 0
    for (f, pres, arm), s in zip(items, sd):
        g, ids = A.present(f, pres, arm)
        y = A.gold(f, ids, arm)
        h = {c for c, v in s.items() if v > m["tau"]}
        e = set(run_program(slots, Facts(g["facts"]), g["entities"], g[anchor], g["t"], "Regimen"))
        head += h == y
        exact += e == y
        agree += e == h
    name = [g for g in NAMES if tuple(slots) == A.BANK[g]["ops"] and anchor == A.BANK[g]["a1"]]
    n = len(items)
    return {"export": name[0] if name else "outside the bank", "export_clause": readable(slots), "export_anchor": anchor,
            "queries": n, "head_exact": head / n, "export_exact": exact / n, "agreement": agree / n}


# ------------------------------------------------------------------ one fold
def run_fold(fams, folds, pred, k, root, inputs, steps=H.STEPS):
    os.makedirs(os.path.join(root, "data", "graphs"))
    led = Ledger(os.path.join(root, "ledger.jsonl"), root)

    def save(rel, obj):
        with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
            f.write("\n")
        return rel

    gid = {f["family"]: graph_id(f["family"]) for f in fams}
    led.begin("freeze_sources")
    led.end("freeze_sources", [save("data/graphs/%s.json" % gid[f["family"]], lay_out(f)) for f in fams],
            {"inputs": inputs, "families": len(fams)})
    led.begin("assign_families")
    led.end("assign_families", [save("data/families.json", {g: f for f, g in gid.items()})], {"families": len(gid)})
    led.begin("split")
    split = {gid[f]: ("heldout" if v == k else "train") for f, v in folds.items()}
    led.end("split", [save("data/split.json", split)], {"fold": k})
    led.begin("publish_split")
    led.end("publish_split", [], {"split_sha256": A.sha_file(os.path.join(root, "data", "split.json"))})

    led.begin("leak_checks_ids")
    tr, he = A.split(fams, folds, k)                          # L1 on family and trial ids
    idx, types, roots, texts, values = {}, {}, {}, [], set()
    for f in fams:
        g0, ents = gid[f["family"]], {}
        for pres in A.PRESENTATIONS:
            for arm in (0, 1):
                g, ids = A.present(f, pres, arm)
                ents.update(g["entities"])
                texts.append((g0, json.dumps({"entities": g["entities"], "facts": g["facts"]})))
        idx[g0], types[g0] = sorted(ents), ents
        roots[g0] = [e for e, t in ents.items() if t == "Trial"]
        values |= {f["family"], f["nct"]} | {s for a in f["arms"] for s in [a["label"]] + list(a["interventions"])}
    values = {v for v in values if len(v) >= 5 and v not in SCHEMA_WORDS}
    checks = {"L1": dict(leaks.l1_disjoint(idx, split), train_families=len(tr), heldout_families=len(he)),
              "L2": leaks.l2_records(idx, roots, split), "L4": leaks.l4_identifiers(idx, types, texts, values)}
    checks["L4"]["surface_strings_scanned"] = len(values)
    A.check_inputs(fams)
    led.end("leak_checks_ids", [], checks)

    store = Store(root, led, split)
    sides = {s: sorted(g for g, x in split.items() if x == s) for s in ("train", "heldout")}
    led.begin("vocabulary")
    train = [store.load(g) for g in sides["train"]]
    vocab = sorted({r for f in train for r, _, _ in A.present(f, "original", 0)[0]["facts"]})
    l3 = leaks.l3_vocabulary(list(led.reads), split, vocab)
    ops = H.library(vocab)
    led.end("vocabulary", [save("data/vocabulary.json", {"relations": vocab, "ops": ops})], {"L3": l3})

    led.begin("labels_train")
    items = [(f, "original", 0) for f in train]
    led.end("labels_train", [], {"questions": len(items), "rule": "one per training family, about the first-displayed arm"})
    led.begin("layout_check")
    hits = 0
    for f in train:
        g, ids = A.present(f, "original", 0)
        hits += A.answer_matrix(A.BANK["F"], g) == A.gold(f, ids, 0)
    swapped = sum(f["layout_swapped"] for f in train)
    led.end("layout_check", [], {"L5": leaks.l5_check(hits, len(train), True), "registry_arm_1_displayed_first": swapped,
                                 "note": "share is 1 by construction (B2.4); layout drawn with a seed"})

    led.begin("train")
    viol, alive = A.violations(train), A.survivors(train)
    post = {kind: A.posterior(A.prior(kind, viol), alive) for kind in A.PRIORS}
    bs = batches(items, ops)
    heads = {kind: [train_f3b(bs, ops, A.prior(kind, viol), s, steps) for s in (0, 1, 2)]
             for kind in ("length", "invariance")}
    led.end("train", [], {"survivors": alive, "violations": viol, "head": "F3b C6 starts + KL, tau = 1", "steps": steps})
    led.begin("select")
    led.end("select", [], {"rule": "lowest plain training BCE", "kept": {
        kind: [h[2]["kept_init"] for h in hs] for kind, hs in heads.items()}})
    led.begin("calibrate")
    prim = {kind: A.evaluate(post[kind], train, [])[1] for kind in A.PRIORS}
    model = {"primary": {kind: dict(prim[kind], posterior={g: str(p) for g, p in post[kind].items()})
                         for kind in A.PRIORS}, "secondary": {}}
    for kind, hs in heads.items():
        model["secondary"][kind] = []
        for theta, anc, info in hs:
            cal = [(s, set(A.gold(f, A.present(f, p, a)[1], a)))
                   for (f, p, a), s in zip(items, score_dicts(theta, anc, items, ops))]
            tau, ti = calibrate(cal)
            q = log_q(theta, anc, ops).exp()
            model["secondary"][kind].append(dict(info, tau=tau, tau_rule=ti["rule"], theta=theta.tolist(),
                                                 anchor=anc.tolist(), q={g: float(v) for g, v in zip(NAMES, q)}))
    led.end("calibrate", [], {"questions": len(items)})
    led.begin("freeze_threshold")
    led.end("freeze_threshold", [save("data/model.json", model)])
    frozen = os.path.getmtime(os.path.join(root, "data", "model.json"))

    led.begin("open_heldout")
    led.end("open_heldout", [], {"families": len(sides["heldout"])})
    led.begin("evaluate")
    first_read = time.time()
    held = [store.load(g) for g in sides["heldout"]]
    res = {"fold": k, "train_families": len(train), "heldout_families": len(held), "primary": {}, "secondary": {}}
    ok = True
    for kind in A.PRIORS:
        rows, info = A.evaluate(post[kind], train, held)
        assert info == prim[kind]
        s = A.summarize(rows, info)
        s["deviation"] = abs(s["mean_log_loss"] - pred["predicted"][kind]["mean_log_loss"])
        s["within_tolerance"] = s["deviation"] <= pred["tolerance"]
        if kind in pred["gated"]:
            ok &= s["within_tolerance"]
        if kind == "invariance":
            ok &= info["export"] == "J" and all(r["export_exact"] for r in rows) and s["agree"] >= pred["min_agreement"]
        res["primary"][kind] = s
    test = [(f, p, a) for f in held for p in A.PRESENTATIONS for a in (0, 1)]
    for kind, ms in model["secondary"].items():
        pi = A.prior(kind, viol)
        res["secondary"][kind] = []
        for m in ms:
            fin = next(x for x in m["finalists"] if x["init"] == m["kept_init"])
            rows, info = A.evaluate({g: Fraction(m["q"][g]) for g in NAMES}, train, held)
            res["secondary"][kind].append(dict(
                eval_head(m, test, ops), seed=m["seed"], kept_init=m["kept_init"], J_share=fin["J_share"],
                prior_J_share=float(pi["J"] / (pi["J"] + pi["F"])), J_share_of_finalists=[x["J_share"] for x in m["finalists"]],
                plain_bce=fin["plain_bce"], kl=fin["kl"], q=m["q"], tau=m["tau"], tau_rule=m["tau_rule"],
                bank_mean_log_loss=A.summarize(rows, info)["mean_log_loss"]))
    res["primary_pass"] = bool(ok)
    end = {"L6": leaks.l6_reads(led.rows, split), "A5": leaks.a5_frozen_first(led.rows, frozen, first_read)}
    led.end("evaluate", [save("result.json", res)], end)
    led.begin("report")
    led.end("report", [], {"files_verified": led.verify(), "primary_pass": res["primary_pass"]})
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for k in ("list", "list-sha256", "p1d", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--fold", type=int, required=True, choices=range(A.N_FOLDS))
    ap.add_argument("--steps", type=int, default=H.STEPS)
    ap.add_argument("--made-up", action="store_true")
    a = ap.parse_args(argv)
    torch.set_num_threads(1)
    fp, pp = (os.path.join(a.p1d, n) for n in ("arm_folds.json", "arm_predicted.json"))
    if not a.made_up:
        if a.steps != H.STEPS:
            raise SystemExit("steps are fixed by F3b")
        A.require_committed([a.list, fp, pp, __file__, A.__file__])
    if os.path.exists(a.out):
        raise SystemExit("refusing to overwrite " + a.out)
    fams = A.load_list(a.list, a.list_sha256, a.made_up)
    folds = A.make_folds(fams)
    saved = json.load(open(fp))
    if saved["folds"] != folds or saved["list_sha256"] != a.list_sha256:
        raise SystemExit("folds file does not belong to this list")
    inputs = {os.path.basename(p): A.sha_file(p) for p in (a.list, fp, pp, __file__, A.__file__)}
    res = run_fold(fams, folds, json.load(open(pp)), a.fold, a.out, inputs, a.steps)
    print("fold", a.fold, "primary", "PASS" if res["primary_pass"] else "FAIL")


if __name__ == "__main__":
    main()
