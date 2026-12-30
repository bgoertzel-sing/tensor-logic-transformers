"""P1c: training, calibration, freeze (phase 'train') and the single Gate 1 evaluation (phase 'evaluate').

phase train     labels_train, train (F3b head: 2 conditions x 3 tasks x seeds 0-2), select, train_controls (GCN sum and
                mean, same runs), calibrate (A5; B1.4's 128 single-year source questions for 5.2), freeze_threshold (L6)
                -> commit code, split file, thresholds and heads before the held-out files are opened (order step 3)
phase evaluate  open_heldout, evaluate (head, Boolean export in its own process, gold, controls), report rows
Usage: python3 bib_run.py --out results_p1c --phase train|evaluate [--threads 4]
"""
import argparse, collections, gzip, json, os, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torch  # noqa: E402

from bib_ledger import Ledger, Store, LeakError, write_json, read_json, sha256_file  # noqa: E402
from bib_build import SPEC, TASKS, gold_keys, witnesses, card  # noqa: E402
import bib_head as BH  # noqa: E402
import bib_gcn as BG  # noqa: E402
from tlt import head as H  # noqa: E402
from tlt import readout as RO  # noqa: E402
from tlt import metrics as MT  # noqa: E402
from tlt_export.exporter import readable  # noqa: E402

SEEDS = [0, 1, 2]
CONDS = {"native": ["src"], "display_feedback": ["src", "src_fb"]}
AGGS = ["sum", "mean"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def tuples(g):
    return {tuple(f) for f in g["facts"]}


def labels_of(graphs):
    out = {}
    for g in graphs.values():
        fx = tuples(g)
        for q in g["queries"]:
            out[q["qid"]] = sorted(gold_keys(fx, q["task"], q["a1"], q["a2"]))
    return out


def batch_graphs(graphs, meta, kinds, task):
    return [graphs[gid] for gid in sorted(graphs) if meta[gid]["kind"] in kinds
            and any(q["task"] == task for q in graphs[gid]["queries"])]


def items_of(gs, task):
    return [(g, q) for g in gs for q in g["queries"] if q["task"] == task]


JOB_THREADS = 2   # torch threads per training job (fixed, so reruns give the same floats)
SMOKE = os.environ.get("P1C_SMOKE") == "1"   # tests only: 30 head steps (probe 10), 3 GCN epochs


def _load_train(root):
    meta = read_json(root, "data/meta_train.json")
    graphs = {gid: read_json(root, "data/train/%s.json.gz" % gid) for gid in sorted(meta)}
    lab = {k: set(v) for k, v in read_json(root, "data/labels_train.json").items()}
    vocab = read_json(root, "data/vocabulary.json")
    return meta, graphs, lab, vocab


def _job(args):
    """One training job in its own process: ('head', cond, task, seed) or ('gcn', cond, task, seed, agg)."""
    root, job = args
    torch.set_num_threads(JOB_THREADS)
    meta, graphs, lab, vocab = _load_train(root)
    kind, cond, task, s = job[:4]
    gs = batch_graphs(graphs, meta, CONDS[cond], task)
    t0 = time.time()
    if kind == "head":
        ops = H.library(vocab["relations"])
        b = BH.SBatch(gs, ops, task, lab)
        gold_bce = BH.crisp_loss(SPEC[task]["gold_prog"], b)
        best, th, loss, rec = BH.train_f3b(b, s, steps=30, probe_step=10) if SMOKE else BH.train_f3b(b, s)
        rec.update({"condition": cond, "task": task, "seed": s, "train_questions": len(b.qids),
                    "train_graphs": len(gs), "gold_program": SPEC[task]["gold_prog"],
                    "gold_program_crisp_plain_bce": gold_bce, "seconds": round(time.time() - t0, 1),
                    "threads": JOB_THREADS})
        p = "models/%s/%s/seed%d.json" % (cond, task, s)
        write_json(root, p, H.weights_json(th, ops))
        write_json(root, "models/%s/%s/seed%d.record.json" % (cond, task, s), rec)
        return job, [p, "models/%s/%s/seed%d.record.json" % (cond, task, s)], {
            "kept": best, "final_plain_bce": loss, "gold_crisp_bce": gold_bce,
            "init_id_weight_mean": rec["initial_identity_weight"]["mean"], "seconds": rec["seconds"]}
    agg = job[4]
    rels, types = BG.relations(vocab["relations"]), vocab["types"]
    qb = BG.QGraphs(items_of(gs, task), rels, types, lab)
    model, fl = BG.train(qb, 2 + len(types), len(rels), agg, s, epochs=3 if SMOKE else BG.EPOCHS)
    p = "gcn_models/%s/%s/%s_seed%d.pt" % (cond, task, agg, s)
    os.makedirs(os.path.dirname(os.path.join(root, p)), exist_ok=True)
    torch.save(model.state_dict(), os.path.join(root, p) + ".part")
    os.replace(os.path.join(root, p) + ".part", os.path.join(root, p))   # a stopped run leaves no half-written .pt
    info = {"final_bce": fl, "seconds": round(time.time() - t0, 1), "threads": JOB_THREADS}
    info.update(machine())   # the 2026-12-30 move to the pod: record where each control was trained
    write_json(root, p[:-3] + ".info.json", info)   # per-job record, so an interrupted run can resume
    return job, [p, p[:-3] + ".info.json"], info


def machine():
    """Host and library versions of the process that trained a job."""
    import platform, socket
    import numpy
    return {"host": socket.gethostname(), "python": platform.python_version(), "torch": torch.__version__,
            "numpy": numpy.__version__}


def _gcn_done(root, job):
    """Resume: a GCN job whose weights file already exists is not retrained (each job is seeded on its own).
    Its info comes from the .info.json written beside it (or recovered from the first run's log)."""
    if job[0] != "gcn":
        return None
    p = "gcn_models/%s/%s/%s_seed%d.pt" % (job[1], job[2], job[4], job[3])
    if not os.path.exists(os.path.join(root, p)):
        return None
    ip = p[:-3] + ".info.json"
    if os.path.exists(os.path.join(root, ip)):
        return job, [p, ip], dict(read_json(root, ip), resumed=True)
    return job, [p], {"resumed": True, "info_missing": True}


def _run_jobs(root, jobs, n):
    import multiprocessing as mp
    out, todo = [], []
    for j in jobs:
        d = _gcn_done(root, j)
        if d:
            log("resume: kept", *j)
            out.append(d)
        else:
            todo.append(j)
    if not todo:
        return sorted(out, key=lambda x: [str(v) for v in x[0]])
    with mp.get_context("spawn").Pool(n) as pool:
        for job, written, info in pool.imap_unordered(_job, [(root, j) for j in todo]):
            log(*job, json.dumps(info))
            out.append((job, written, info))
    return sorted(out, key=lambda x: [str(v) for v in x[0]])


def phase_train(a, root):
    L = Ledger(os.path.join(root, "ledger.jsonl"), root, resume=True)
    store = Store(root, L)
    vocab = read_json(root, "data/vocabulary.json")
    ops = H.library(vocab["relations"])
    meta = read_json(root, "data/meta_train.json")

    # Resume: steps already in the ledger (checksums verified on load) are not redone.
    if L.done("labels_train"):
        graphs = {gid: read_json(root, "data/train/%s.json.gz" % gid) for gid in sorted(meta)}
        labels = read_json(root, "data/labels_train.json")
        log("resume: labels_train already recorded")
    else:
        L.begin("labels_train")
        graphs = {gid: store.load("data/train/%s.json.gz" % gid) for gid in sorted(meta)}
        labels = labels_of(graphs)
        write_json(root, "data/labels_train.json", labels)
        cnt = collections.Counter((meta[gid]["kind"], q["task"], card(labels[q["qid"]])) for gid, g in graphs.items() for q in g["queries"])
        L.end("labels_train", ["data/labels_train.json"], {"counts": {"|".join(k): v for k, v in sorted(cnt.items())}})
    lab = {k: set(v) for k, v in labels.items()}
    if not L.done("train"):
        _phase_heads(a, root, L, meta, ops)
    else:
        log("resume: train and select already recorded")
    _phase_rest(a, root, L, meta, ops, vocab, graphs, lab)


def _phase_heads(a, root, L, meta, ops):
    L.begin("train")
    for gid in sorted(meta):
        L.note_read("data/train/%s.json.gz" % gid)
    jobs = [("head", c, t, s) for c in CONDS for t in TASKS for s in SEEDS]
    res = _run_jobs(root, jobs, a.jobs)
    written = [p for _, w, _ in res for p in w]
    runs = {"%s|%s|%d" % j[1:4]: info for j, _, info in res}
    L.end("train", written, {"runs": runs, "ops": ops, "threads_per_job": JOB_THREADS})

    L.begin("select")
    sel = {}
    for cond in CONDS:
        for task in TASKS:
            for s in SEEDS:
                rec = read_json(root, "models/%s/%s/seed%d.record.json" % (cond, task, s))
                L.note_read("models/%s/%s/seed%d.record.json" % (cond, task, s))
                sel["%s|%s|%d" % (cond, task, s)] = {"kept": rec["kept"], "continued": rec["continued"],
                                                     "final_plain_bce": rec["final_plain_bce"]}
    write_json(root, "selection.json", sel)
    L.end("select", ["selection.json"], {"rule": "F3b: lowest final plain training BCE among the 4 continued starts"})


def _phase_rest(a, root, L, meta, ops, vocab, graphs, lab):
    L.begin("train_controls")
    for gid in sorted(meta):
        L.note_read("data/train/%s.json.gz" % gid)
    rels = BG.relations(vocab["relations"])
    types = vocab["types"]
    jobs = [("gcn", c, t, s, g) for c in CONDS for t in TASKS for g in AGGS for s in SEEDS]
    res = _run_jobs(root, jobs, a.jobs)
    gwritten = [p for _, w, _ in res for p in w]
    ginfo = {"%s|%s|%s|%d" % (j[1], j[2], j[4], j[3]): info for j, _, info in res}
    write_json(root, "gcn_models.json", ginfo)
    L.end("train_controls", gwritten + ["gcn_models.json"], {"runs": ginfo})

    L.begin("calibrate")
    for gid in sorted(meta):
        L.note_read("data/train/%s.json.gz" % gid)
    th = {}
    for cond, kinds in CONDS.items():
        for task in TASKS:
            gs = batch_graphs(graphs, meta, kinds, task)
            b = BH.SBatch(gs, ops, task, lab)
            qb = BG.QGraphs(items_of(gs, task), rels, types, lab)
            if task == "bib_d3":
                gc = batch_graphs(graphs, meta, ["calib52"], task)
                b52 = BH.SBatch(gc, ops, task, lab)
                qb52 = BG.QGraphs(items_of(gc, task), rels, types, lab)
            for s in SEEDS:
                k = "%s|%s|%d" % (cond, task, s)
                theta = H.theta_from_weights(read_json(root, "models/%s/%s/seed%d.json" % (cond, task, s)))
                sc = BH.query_scores(theta, b)
                ent = {"head": RO.calibrate([(sc[q], lab[q]) for q in sc])}
                if task == "bib_d3":
                    sc52 = BH.query_scores(theta, b52)
                    assert len(sc52) == 128 and all(len(lab[q]) == 1 for q in sc52)
                    ent["head_52"] = RO.calibrate([(sc52[q], lab[q]) for q in sc52])
                for agg in AGGS:
                    model = BG.RGCN(2 + len(types), len(rels), agg)
                    model.load_state_dict(torch.load(os.path.join(root, "gcn_models/%s/%s/%s_seed%d.pt" % (cond, task, agg, s))))
                    gsc = BG.query_scores(model, qb)
                    ent["gcn_" + agg] = RO.calibrate([(gsc[q], lab[q]) for q in gsc])
                    if task == "bib_d3":
                        g52 = BG.query_scores(model, qb52)
                        ent["gcn_%s_52" % agg] = RO.calibrate([(g52[q], lab[q]) for q in g52])
                th[k] = {name: {"tau": v[0], "info": v[1]} for name, v in ent.items()}
                th[k]["train_exact_head"] = sum(1 for q in sc if RO.readout(sc[q], th[k]["head"]["tau"]) == lab[q]) / len(sc)
    write_json(root, "thresholds.json", th)
    L.end("calibrate", ["thresholds.json"], {"n": len(th)})

    L.begin("freeze_threshold")
    for r in L.rows:
        if r["step"] in ("vocabulary", "labels_train", "train", "select", "train_controls", "calibrate"):
            bad = [p for p in r["read"] if "/heldout/" in p or "_heldout" in p]
            if bad:
                raise LeakError("L6: step %s read held-out files %s" % (r["step"], bad[:3]))
    l6 = {"steps_checked": ["vocabulary", "labels_train", "train", "select", "train_controls", "calibrate"],
          "heldout_reads": 0,
          "files_read": {r["step"]: len(r["read"]) for r in L.rows if r["step"] in ("vocabulary", "labels_train", "train", "calibrate", "train_controls")}}
    frozen = {"thresholds.json": sha256_file(os.path.join(root, "thresholds.json"))}
    for cond in CONDS:
        for task in TASKS:
            for s in SEEDS:
                p = "models/%s/%s/seed%d.json" % (cond, task, s)
                frozen[p] = sha256_file(os.path.join(root, p))
    write_json(root, "frozen.json", {"L6": l6, "sha256": frozen})
    L.end("freeze_threshold", ["frozen.json"], {"L6": l6})
    log("frozen; commit before evaluate")


def export_run(weights_path, graph_paths, out_path):
    cmd = [sys.executable, "-m", "tlt_export.exporter", "--weights", weights_path, "--out", out_path, "--graphs"] + graph_paths
    subprocess.run(cmd, check=True, cwd=os.path.dirname(os.path.abspath(__file__)))
    with open(out_path) as f:
        return json.load(f)


def categorical(scores):
    if not scores:
        return set()
    m = max(scores.values())
    return {c for c, v in scores.items() if abs(v - m) <= 1e-9 * max(1.0, abs(m))}


def layout_heuristic(facts, a1, a2):
    by = collections.defaultdict(set)
    for r, s, o in facts:
        by[r].add((s, o))
    R = {r for (r, p) in by["listedUnder"] if p == a1 and (r, a2) in by["inJournal"]}
    return {y for (r, y) in by["publicationYear"] if r in R}


def phase_evaluate(a, root):
    L = Ledger(os.path.join(root, "ledger.jsonl"), root, resume=True)
    store = Store(root, L)
    vocab = read_json(root, "data/vocabulary.json")
    ops = H.library(vocab["relations"])
    rels, types = BG.relations(vocab["relations"]), vocab["types"]
    frozen = read_json(root, "frozen.json")
    for p, hsh in frozen["sha256"].items():
        if sha256_file(os.path.join(root, p)) != hsh:
            raise LeakError("frozen file changed: %s" % p)
    th = read_json(root, "thresholds.json")
    steps = [r["step"] for r in L.rows]
    if steps[-1] != "freeze_threshold":
        raise LeakError("A5: threshold not frozen before held-out opened")

    L.begin("open_heldout")
    meta = read_json(root, "data/meta_heldout.json")
    L.end("open_heldout", [], {"heldout_graphs": len(meta), "thresholds_sha256": frozen["sha256"]["thresholds.json"]})

    L.begin("evaluate")
    graphs = {gid: store.load("data/heldout/%s.json.gz" % gid) for gid in sorted(meta)}
    labels = labels_of(graphs)
    lab = {k: set(v) for k, v in labels.items()}
    write_json(root, "data/labels_heldout.json", labels)
    keys = read_json(root, "data/keys_heldout.json.gz")
    tr_keys = read_json(root, "data/keys_train.json.gz")
    tr_ref = {k for km in tr_keys.values() for k in km.values() if k.startswith("R:")}
    qinfo = {}
    for gid, g in graphs.items():
        fx = tuples(g)
        for q in g["queries"]:
            m = meta[gid]["queries"][q["qid"]]
            wit = witnesses(fx, q["task"], q["a1"], q["a2"]) if q["task"] == "bib_d3" else set()
            overlap = any(keys[gid].get(w) in tr_ref for w in wit)
            qinfo[q["qid"]] = {"gid": gid, "task": q["task"], "family": m["family"], "kind": meta[gid]["kind"],
                               "edit": m.get("edit", "native"), "card": card(lab[q["qid"]]), "depth": SPEC[q["task"]]["depth"],
                               "uses_training_ref": overlap, "layout": None}
            if q["task"] == "bib_d3":
                qinfo[q["qid"]]["layout_exact"] = layout_heuristic(fx, q["a1"], q["a2"]) == lab[q["qid"]]
            qinfo[q["qid"]]["n_candidates"] = sum(1 for t in g["entities"].values() if t == q["answer_type"])
    tmp = tempfile.mkdtemp(prefix="p1c_export_")
    gpath = {}
    for gid, g in graphs.items():
        p = os.path.join(tmp, gid + ".json")
        with open(p, "w") as f:
            json.dump({"graph_id": g["graph_id"], "entities": g["entities"], "facts": g["facts"], "queries": g["queries"]}, f)
        gpath[gid] = p
    rows, programs, written = [], {}, []
    for cond in CONDS:
        for task in TASKS:
            gs = [graphs[gid] for gid in sorted(graphs) if any(q["task"] == task for q in graphs[gid]["queries"])]
            b = BH.SBatch(gs, ops, task, None)
            qb = BG.QGraphs(items_of(gs, task), rels, types, None)
            for s in SEEDS:
                k = "%s|%s|%d" % (cond, task, s)
                wp = os.path.join(root, "models/%s/%s/seed%d.json" % (cond, task, s))
                theta = H.theta_from_weights(read_json(root, "models/%s/%s/seed%d.json" % (cond, task, s)))
                sc = BH.query_scores(theta, b)
                ex = export_run(wp, [gpath[g["graph_id"]] for g in gs], os.path.join(tmp, "export.json"))
                programs[k] = {"slots": ex["slots"], "program": ex["program"],
                               "gold_slots": SPEC[task]["gold_prog"], "gold_program": readable(SPEC[task]["gold_prog"])}
                ep = "exports/%s/%s/seed%d.json.gz" % (cond, task, s)
                write_json(root, ep, ex, gz=True)
                written.append(ep)
                gsc = {}
                for agg in AGGS:
                    model = BG.RGCN(2 + len(types), len(rels), agg)
                    model.load_state_dict(torch.load(os.path.join(root, "gcn_models/%s/%s/%s_seed%d.pt" % (cond, task, agg, s))))
                    gsc[agg] = BG.query_scores(model, qb)
                for g in gs:
                    fx = tuples(g)
                    for q in g["queries"]:
                        if q["task"] != task:
                            continue
                        qid = q["qid"]
                        qi = qinfo[qid]
                        is52 = qi["kind"] == "p52"
                        tau = th[k]["head_52" if is52 else "head"]["tau"]
                        head = RO.readout(sc[qid], tau)
                        e = ex["graphs"][g["graph_id"]][qid]
                        exp = set(e["answers"])
                        gold = lab[qid]
                        wok = sum(1 for y, path in e["witness"].items() if MT.witness_ok(path, fx, q["a1"], q["a2"], y))
                        row = {"cond": cond, "seed": s, "qid": qid, "export_exact": exp == gold, "head_exact": head == gold,
                               "agree": exp == head, "witness_ok": wok, "witness_n": len(e["witness"]),
                               "logloss": MT.logloss(sc[qid], gold), "categorical_exact": categorical(sc[qid]) == gold,
                               "export_answers": sorted(exp), "head_answers": sorted(head)}
                        for agg in AGGS:
                            gt = th[k]["gcn_%s_52" % agg if is52 else "gcn_" + agg]["tau"]
                            row["gcn_%s_exact" % agg] = RO.readout(gsc[agg][qid], gt) == gold
                        row.update({kk: qi[kk] for kk in qi if kk not in ("gid",)})
                        rows.append(row)
                log("eval", k, programs[k]["program"])
    write_json(root, "rows.json.gz", rows, gz=True)
    write_json(root, "programs.json", programs)
    L.end("evaluate", written + ["data/labels_heldout.json", "programs.json", "rows.json.gz"], {"rows": len(rows)})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_p1c")
    ap.add_argument("--phase", choices=["train", "evaluate"], required=True)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--jobs", type=int, default=4, help="parallel training processes (each uses JOB_THREADS threads)")
    a = ap.parse_args(argv)
    torch.set_num_threads(a.threads)
    if a.phase == "train":
        phase_train(a, a.out)
    else:
        phase_evaluate(a, a.out)


if __name__ == "__main__":
    main()
