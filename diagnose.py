#!/usr/bin/env python3
"""Training-only diagnostics of a finished run (not part of the gate).

  python3 diagnose.py --out results

Reads the run's split, ledger, models and TRAINING graphs only; it refuses to
open a held-out graph. For every task it reports:
  * the training loss of the selected head and of the gold rule's program
    (one-hot slots), so a miss can be told apart as an optimization failure
    (gold loss lower) or a rule the training questions cannot tell apart;
  * for each of the 9 protocol inits, whether the exported program is exact
    on every training question;
  * for tasks whose selected program is not exact on training, 10 extra inits
    (init seeds 1000..1009) under the same F3 settings, and how many of them
    export a program exact on training. This is exploratory evidence for a
    protocol decision; it changes no result.
"""
import argparse
import json
import os
import sys
import time

import torch

from tlt import gold as G
from tlt import head as H
from tlt.worlds import TASKS
from tlt_export.exporter import Facts, choose_ops, readable, run_program

GOLD_OPS = {
    "bib_d1": ["id", "id", "id", "id", "cites"],
    "bib_d2": ["cites", "id", "inJournal^-1", "id", "id"],
    "bib_d3": ["cites", "id", "inJournal^-1", "id", "year"],
    "arm_d1": ["id", "id", "id", "id", "receives"],
    "arm_d2": ["armOf^-1", "id", "armName^-1", "id", "id"],
    "arm_d3": ["armOf^-1", "id", "armName^-1", "id", "receives"],
    "evt_d3": ["hasEvent", "id", "eventType^-1", "id", "eventDate"],
}
EXTRA_INITS = list(range(1000, 1010))


def train_exact(ops, graphs, task, gold):
    bad = 0
    for g in graphs:
        fx = Facts(g["facts"])
        for q in g["queries"]:
            if q["task"] == task:
                bad += set(run_program(ops, fx, g["entities"], q["a1"], q["a2"], q["answer_type"])) != gold[q["qid"]]
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results")
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args(argv)
    torch.set_num_threads(a.threads)
    torch.use_deterministic_algorithms(True)
    root = a.out
    split = json.load(open(os.path.join(root, "data", "split.json")))
    summ = json.load(open(os.path.join(root, "summary.json")))
    vocab = json.load(open(os.path.join(root, "vocab.json")))["vocab"]
    train = {}
    for gid, side in sorted(split.items()):
        if side == "train":
            p = os.path.join(root, "data", "graphs_layout_randomized", gid + ".json")
            if not os.path.exists(p):     # L5 randomization applies only to some worlds
                p = os.path.join(root, "data", "graphs", gid + ".json")
            train[gid] = json.load(open(p))
    gold = {}
    for g in train.values():
        gold.update(G.gold_answers(g))
    out = {}
    t0 = time.time()
    for task in summ["config"]["tasks"]:
        world = TASKS[task]["world"]
        ops = H.library(vocab[world])
        gs = [g for g in train.values() if g["world"] == world]
        b = H.Batch(gs, ops, task, gold)
        theta_gold = torch.full((5, len(ops)), -1e9, dtype=torch.float64)
        for k, op in enumerate(GOLD_OPS[task]):
            theta_gold[k, ops.index(op)] = 0.0
        with torch.no_grad():
            gold_loss = float(H.loss_fn(H.scores(theta_gold, b), b))
        d = {"gold_program": readable(GOLD_OPS[task]),
             "gold_program_train_errors": train_exact(GOLD_OPS[task], gs, task, gold),
             "gold_program_train_loss": gold_loss, "inits": {}}
        for s in summ["config"]["seeds"]:
            for i in range(3):
                init = 10 * s + i
                wj = json.load(open(os.path.join(root, "models", "all_inits", "%s_s%d_init%d.json" % (task, s, init))))
                p = choose_ops({"slots": wj["slots"]})
                d["inits"][init] = {"train_loss": wj["train_loss"], "program": readable(p),
                                    "train_errors": train_exact(p, gs, task, gold)}
        sel = [summ["selected_init"]["%s_s%d" % (task, s)] for s in summ["config"]["seeds"]]
        d["selected_train_errors"] = [d["inits"][i]["train_errors"] for i in sel]
        d["selected_slots_top2"] = {}
        for s in summ["config"]["seeds"]:
            wj = json.load(open(os.path.join(root, "models", "%s_s%d.weights.json" % (task, s))))
            d["selected_slots_top2"][s] = [
                sorted(zip(sl["weights"], sl["ops"]), reverse=True)[:2] for sl in wj["slots"]]
        if any(d["selected_train_errors"]):
            ex = {}
            for init in EXTRA_INITS:
                th, loss = H.train_one(b, init)
                p = [ops[int(k)] for k in torch.argmax(th, 1)]
                ex[init] = {"train_loss": loss, "program": readable(p), "train_errors": train_exact(p, gs, task, gold)}
                print(task, init, loss, ex[init]["train_errors"], ex[init]["program"], flush=True)
            d["extra_inits"] = ex
            d["extra_inits_train_exact"] = sum(v["train_errors"] == 0 for v in ex.values())
        out[task] = d
        print(task, {k: v for k, v in d.items() if k not in ("inits", "extra_inits")}, flush=True)
    out["_seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(root, "diagnostics.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    lines = ["# Training-only diagnostics (not part of the gate; measured)", "",
             "| task | gold program | gold: training errors / loss | selected inits: training errors | lowest protocol-init loss | extra inits exact on training |",
             "|---|---|---|---|---|---|"]
    for task in summ["config"]["tasks"]:
        d = out[task]
        lo = min(v["train_loss"] for v in d["inits"].values())
        lines.append("| %s | %s | %d / %.4f | %s | %.4f | %s |" % (
            task, d["gold_program"], d["gold_program_train_errors"], d["gold_program_train_loss"],
            d["selected_train_errors"], lo,
            ("%d of %d" % (d["extra_inits_train_exact"], len(EXTRA_INITS))) if "extra_inits" in d else "not run (selected exact)"))
    lines.append("")
    lines.append("Top two operations per slot of each selected head (weight):")
    lines.append("")
    for task in summ["config"]["tasks"]:
        for s, slots in out[task]["selected_slots_top2"].items():
            lines.append("- %s seed %s: %s" % (task, s, " | ".join(
                "%s %.3f, %s %.3f" % (a[1], a[0], b[1], b[0]) for a, b in slots)))
    lines.append("")
    lines.append("Run time: %.1f s" % out["_seconds"])
    with open(os.path.join(root, "diagnostics.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
