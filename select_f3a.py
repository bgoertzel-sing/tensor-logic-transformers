#!/usr/bin/env python3
"""F3a selection on training graphs only (docs/F3a_PLAN.md).

  python3 select_f3a.py --run results --out results_f3a_select --settings S0 S1 ... [--extra]

Reads the training panel of a finished c7e8055-style run (split.json; the L5
layout-randomized copy where one exists, as diagnose.py does) and never opens a
held-out graph. For each setting, task and init seed 2000-2011 it trains the head
and records whether the argmax program is exact on every training question.
--extra runs the six extra constructed tasks (tlt/extra_tasks.py) instead.
"""
import argparse
import json
import os
import sys
import time

import torch

from tlt import gold as G
from tlt import head as H
from tlt.extra_tasks import EXTRA, with_extra_queries
from tlt.worlds import TASKS
from tlt_export.exporter import Facts, choose_ops, readable, run_program

INITS = list(range(2000, 2012))


def train_errors(ops, graphs, task, gold):
    bad = 0
    for g in graphs:
        fx = Facts(g["facts"])
        for q in g["queries"]:
            if q["task"] == task:
                bad += set(run_program(ops, fx, g["entities"], q["a1"], q["a2"], q["answer_type"])) != gold[q["qid"]]
    return bad


def load_train(run):
    split = json.load(open(os.path.join(run, "data", "split.json")))
    vocab = json.load(open(os.path.join(run, "vocab.json")))["vocab"]
    train = {}
    for gid, side in sorted(split.items()):
        if side != "train":
            continue
        p = os.path.join(run, "data", "graphs_layout_randomized", gid + ".json")
        if not os.path.exists(p):
            p = os.path.join(run, "data", "graphs", gid + ".json")
        train[gid] = json.load(open(p))
    return train, vocab


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results")
    ap.add_argument("--out", default="results_f3a_select")
    ap.add_argument("--settings", nargs="+", default=sorted(H.SETTINGS))
    ap.add_argument("--tasks", nargs="+", default=None)
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--threads", type=int, default=1)
    a = ap.parse_args(argv)
    torch.set_num_threads(a.threads)
    torch.use_deterministic_algorithms(True)
    os.makedirs(a.out, exist_ok=True)
    train, vocab = load_train(a.run)
    specs = EXTRA if a.extra else TASKS
    tasks = a.tasks or sorted(specs)
    for setting in a.settings:
        for task in tasks:
            outp = os.path.join(a.out, "%s%s_%s.json" % ("x" if a.extra else "", setting, task))
            if os.path.exists(outp):
                continue
            world = specs[task]["world"]
            ops = H.library(vocab[world])
            gs, gold = [], {}
            for g in train.values():
                if g["world"] != world:
                    continue
                if a.extra:
                    g, gd = with_extra_queries(g, task)
                else:
                    gd = {k: v for k, v in G.gold_answers(g).items()}
                gs.append(g)
                gold.update(gd)
            b = H.Batch(gs, ops, task, gold)
            res = {}
            t0 = time.time()
            for init in INITS:
                th, loss = H.train_one(b, init, H.STEPS, setting)
                p = choose_ops(H.weights_json(th, ops))
                err = train_errors(p, gs, task, gold)
                res[init] = {"plain_bce": loss, "program": readable(p), "train_errors": err}
                print(setting, task, init, "%.5f" % loss, err, readable(p), flush=True)
            d = {"setting": setting, "task": task, "questions": len(b.qids), "inits": res,
                 "exact": sum(v["train_errors"] == 0 for v in res.values()), "seconds": round(time.time() - t0, 1)}
            with open(outp, "w") as f:
                json.dump(d, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
