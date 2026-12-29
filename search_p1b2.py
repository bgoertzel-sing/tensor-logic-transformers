#!/usr/bin/env python3
"""Reference only (order step 4): exhaustive search over the type-valid Eq. 12 programs.

  python3 search_p1b2.py --out results_p1b2_select

Not a candidate and not head training: it scores every type-valid program
crisply (one-hot slots, tlt.head.loss_fn, the same plain BCE the head uses) on
the training questions of each development rule and keeps the lowest. Reported:
programs scored, wall time, whether the kept program is exact on training.

Growth with the schema: the number of type-valid programs is counted (not run)
for random typed schemas with R relations over K entity types (seeded), and the
measured seconds per scored program are used to project the search time. The
projection is labelled derived (it assumes the cost per program stays as
measured on these graphs).
"""
import argparse
import json
import os
import random
import statistics
import sys
import time

import torch

from tlt import p1b2 as P
from tlt.dev_data import dev_pool
from tlt.dev_rules import DEV

from select_p1b2 import batch_for, vocab_of


def count_programs(schema, a1, a2, ans):
    """Number of type-valid (o1..o5) for anchor types a1, a2 and answer type ans."""
    def nxt(t):
        return P.steps_from(schema, t)
    from collections import Counter
    b1 = Counter(t2 for _, t1 in nxt(a1) for _, t2 in nxt(t1))
    b2 = Counter(t2 for _, t1 in nxt(a2) for _, t2 in nxt(t1))
    return sum(b1[w] * b2[w] * sum(1 for _, t5 in nxt(w) if t5 == ans) for w in b1)


def growth(sec_per_prog):
    rows = []
    for K in (4, 8, 16):
        for R in (5, 10, 20, 40, 80, 160):
            counts = []
            for rep in range(20):
                rng = random.Random("tlt-p1b2-schema|%d|%d|%d" % (K, R, rep))
                types = ["T%d" % i for i in range(K)]
                schema = {"r%d" % i: (rng.choice(types), rng.choice(types)) for i in range(R)}
                a1, a2, ans = rng.choice(types), rng.choice(types), rng.choice(types)
                counts.append(count_programs(schema, a1, a2, ans))
            med = statistics.median(counts)
            rows.append({"types": K, "relations": R, "library_steps": 2 * R + 1,
                         "untyped_programs": (2 * R + 1) ** 5, "type_valid_median": med,
                         "type_valid_max": max(counts),
                         "projected_seconds_median": med * sec_per_prog})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_p1b2_select")
    ap.add_argument("--threads", type=int, default=1)
    a = ap.parse_args(argv)
    torch.set_num_threads(a.threads)
    torch.use_deterministic_algorithms(True)
    os.makedirs(a.out, exist_ok=True)
    train = dev_pool()["train"]
    vocab = vocab_of(train)
    res = {}
    per = []
    for rule in sorted(DEV):
        b, gs, gold, ops = batch_for(rule, train, vocab)
        t0 = time.time()
        progs = P.type_valid_programs(DEV[rule])
        scored = sorted((P.crisp_loss(p, ops, b), p) for p in progs)
        sec = time.time() - t0
        best = scored[0][1]
        err = P.train_errors(best, gs, rule, gold)
        res[rule] = {"type_valid_programs": len(progs), "seconds": round(sec, 3), "kept": list(best),
                     "kept_bce": scored[0][0], "kept_exact_on_training": err == 0, "kept_train_errors": err}
        per.append(sec / len(progs))
        print(rule, res[rule], flush=True)
    sp = statistics.median(per)
    out = {"rules": res, "median_seconds_per_program": sp, "growth": growth(sp),
           "worlds": {w: {"relations": len(v), "library_steps": 2 * len(v) + 1} for w, v in vocab.items()}}
    with open(os.path.join(a.out, "exhaustive_reference.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
