#!/usr/bin/env python3
"""P1b-2 trials: candidate head trainings on the development rules (training side only).

  python3 select_p1b2.py --recipes R1 --rules dev_bib_a ... --out results_p1b2_select [--threads 1]

Uses the development graphs (tlt.dev_data.dev_pool, "train" side only; the
"check" side and every gate-task graph stay closed) and the development rules
(tlt.dev_rules.DEV). For each recipe, rule and start seed in DEV_INITS it
trains one start for 2,000 steps (tlt.train_p1b2.train_start) and records the
plain BCE at step 100 and at the end, the argmax program (exporter's tie rule),
whether that program is exact on every training question of the rule, and the
wall seconds. The candidates (recipe x start policy) are scored from these
records by evaluate_p1b2.py.
"""
import argparse
import json
import os
import sys
import time

import torch

from tlt import head as H
from tlt import p1b2 as P
from tlt.dev_data import dev_pool
from tlt.dev_rules import DEV
from tlt.train_p1b2 import train_start
from tlt_export.exporter import choose_ops, readable

from candidates_p1b2 import DEV_INITS, RECIPES


def vocab_of(graphs):
    v = {}
    for g in graphs:
        v.setdefault(g["world"], set()).update(f[0] for f in g["facts"])
    return {w: sorted(s) for w, s in v.items()}


def batch_for(rule, graphs, vocab):
    spec = DEV[rule]
    gs, gold = [], {}
    for g in graphs:
        if g["world"] != spec["world"]:
            continue
        g2, gd = P.build_questions(g, rule, spec)
        gs.append(g2)
        gold.update(gd)
    ops = H.library(vocab[spec["world"]])
    return H.Batch(gs, ops, rule, gold), gs, gold, ops


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipes", nargs="+", required=True)
    ap.add_argument("--rules", nargs="+", default=sorted(DEV))
    ap.add_argument("--out", default="results_p1b2_select")
    ap.add_argument("--threads", type=int, default=1)
    a = ap.parse_args(argv)
    torch.set_num_threads(a.threads)
    torch.use_deterministic_algorithms(True)
    os.makedirs(a.out, exist_ok=True)
    train = dev_pool()["train"]
    vocab = vocab_of(train)
    for c in a.recipes:
        cfg = RECIPES[c]
        for rule in a.rules:
            outp = os.path.join(a.out, "%s_%s.json" % (c, rule))
            if os.path.exists(outp):
                continue
            b, gs, gold, ops = batch_for(rule, train, vocab)
            res = {}
            for init in DEV_INITS:
                t0 = time.time()
                th, loss, probe = train_start(b, init, cfg)
                sec = time.time() - t0
                p = choose_ops(H.weights_json(th, ops))
                err = P.train_errors(p, gs, rule, gold)
                res[init] = {"plain_bce": loss, "plain_bce_step100": probe, "program": list(p), "readable": readable(p),
                             "train_errors": err, "adam_steps": H.STEPS, "seconds": round(sec, 2),
                             "max_w": [round(float(x), 4) for x in torch.softmax(th, 1).max(1).values]}
                print(c, rule, init, "%.5f" % loss, err, "%.1fs" % sec, readable(p), flush=True)
            d = {"recipe": c, "cfg": cfg, "rule": rule, "questions": len(b.qids), "starts": res,
                 "exact": sum(v["train_errors"] == 0 for v in res.values()), "n_starts": len(res)}
            with open(outp, "w") as f:
                json.dump(d, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
