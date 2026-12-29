#!/usr/bin/env python3
"""Why the c7e8055 arm_d2 head answers 344/348 held-out questions while its
argmax export answers 216/348 (requested in answer 1). Reads the committed
results/ of c7e8055 (models, already-seen held-out graphs); changes nothing.

The head's slots are mixtures. Expanding Eq. 12 over the operations with
weight >= 0.01 in each slot gives a weighted sum of crisp programs; only
type-consistent ones are non-zero. We list them with their weight (product of
slot weights), their exact count on the held-out questions, and the head's.

  python3 analyze_arm_d2.py --run results
"""
import argparse
import itertools
import json
import os

from tlt import gold as G
from tlt.enumerate import type_valid_programs
from tlt_export.exporter import Facts, readable, run_program


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    split = json.load(open(os.path.join(a.run, "data", "split.json")))
    wj = json.load(open(os.path.join(a.run, "models", "arm_d2_s%d.weights.json" % a.seed)))
    valid = set(type_valid_programs("arm_d2"))
    graphs = []
    for gid, side in sorted(split.items()):
        if side != "heldout":
            continue
        g = json.load(open(os.path.join(a.run, "data", "graphs", gid + ".json")))
        if g["world"] == "arm":
            graphs.append(g)
    qs = [(g, q) for g in graphs for q in g["queries"] if q["task"] == "arm_d2"]
    gold = {}
    for g in graphs:
        gold.update(G.gold_answers(g))
    slots = [[(op, w) for op, w in zip(s["ops"], s["weights"]) if w >= 0.01] for s in wj["slots"]]
    rows = []
    tot_w = 0.0
    for combo in itertools.product(*slots):
        ops = tuple(op for op, _ in combo)
        w = 1.0
        for _, x in combo:
            w *= x
        if ops not in valid:
            continue
        tot_w += w
        ex = 0
        for g, q in qs:
            fx = Facts(g["facts"])
            ex += set(run_program(ops, fx, g["entities"], q["a1"], q["a2"], q["answer_type"])) == gold[q["qid"]]
        rows.append((w, readable(list(ops)), ex))
    rows.sort(reverse=True)
    print("arm_d2 seed %d: slots (ops with weight >= 0.01):" % a.seed)
    for k, s in enumerate(slots):
        print("  slot %d: %s" % (k + 1, ", ".join("%s %.3f" % x for x in sorted(s, key=lambda t: -t[1]))))
    print("type-consistent crisp programs in the expansion: %d, total weight %.4f" % (len(rows), tot_w))
    for w, p, ex in rows:
        print("  weight %.4f  exact %d/%d  %s" % (w, ex, len(qs), p))


if __name__ == "__main__":
    main()
