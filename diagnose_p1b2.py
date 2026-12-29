#!/usr/bin/env python3
"""P1b-2 step 1: why does head training get stuck? Training graphs only.

  python3 diagnose_p1b2.py --task bib_d2 --out results_p1b2_diag [--threads 1]

Reads the training panel of the c7e8055 run (results/, the same panel as F3 and
F3a, with the L5 layout-randomized bibliography copies) and never opens a
held-out graph. Under F3a (setting S1: theta ~ N(0, 1), Adam 0.05, 2,000 steps,
plain BCE) and the selection inits 2000-2011 it measures, per init:
  * the trajectory (loss, largest slot weight, argmax program) at fixed steps;
  * the final head: loss, argmax program, training errors;
  * the gold class on training (type-valid programs exact on every training
    question), their crisp losses, the nearest gold program (slot Hamming);
  * the loss along the straight line in weight space from the final head to that
    gold program, and from the crisp argmax program to it (barrier height);
  * the crisp 1-slot and 2-slot neighbourhoods of the argmax program;
  * per-slot gradients dL/dW at the final head: the first-order gain of moving
    weight from the argmax op to the gold op, and the size of dL/dtheta (what
    the softmax lets through);
  * class balance: share of positive candidates, the loss split into positive
    and negative candidates for the final head, the gold program and the empty
    answer;
  * ablation (diagnostic only, not a candidate: it changes the step library):
    the same 12 inits with the display relations' steps removed.
"""
import argparse
import itertools
import json
import os
import sys
import time

import torch

from tlt import gold as G
from tlt import head as H
from tlt import p1b2 as P
from tlt.extra_tasks import EXTRA, with_extra_queries
from tlt.worlds import TASKS
from tlt_export.exporter import choose_ops, readable

from select_f3a import load_train

INITS = list(range(2000, 2012))
SNAP = [0, 25, 50, 100, 200, 400, 800, 1200, 1999]
DISPLAY = {"listedFirst", "listedUnder", "shownFirst", "firstEvent"}


def train_traced(b, init_seed, init_std=1.0, steps=H.STEPS):
    """F3a training (= H.train_one(..., setting='S1')) with snapshots."""
    g = torch.Generator().manual_seed(init_seed)
    theta = (torch.randn(H.N_SLOTS, len(b.ops), generator=g, dtype=torch.float64) * init_std).requires_grad_(True)
    opt = torch.optim.Adam([theta], lr=H.LR)
    trace = []
    for t in range(steps):
        opt.zero_grad()
        l = H.loss_fn(H.scores(theta, b), b)
        l.backward()
        if t in SNAP:
            W = torch.softmax(theta.detach(), 1)
            gn = theta.grad.norm(dim=1)
            trace.append({"step": t, "loss": float(l.detach()), "max_w": [round(float(x), 4) for x in W.max(1).values],
                          "argmax": list(choose_ops(H.weights_json(theta.detach(), b.ops))),
                          "grad_theta_norm": [float(x) for x in gn]})
        opt.step()
    th = theta.detach()
    with torch.no_grad():
        final = float(H.loss_fn(H.scores(th, b), b))
    return th, final, trace


def split_loss(s, b):
    logits = H.SHARPNESS * (s - 0.5)
    l = torch.nn.functional.binary_cross_entropy_with_logits(logits, b.y, reduction="none")
    n = b.cand.sum()
    pos = (l * b.cand * b.y).sum() / n
    neg = (l * b.cand * (1 - b.y)).sum() / n
    return float(pos), float(neg)


def hamming(p, q):
    return sum(x != y for x, y in zip(p, q))


def setup(task, train):
    if task in TASKS:
        spec = dict(TASKS[task])
        world = spec["world"]
        gs, gold = [], {}
        for g in train.values():
            if g["world"] == world:
                gs.append(g)
                gold.update(G.gold_answers(g))
    else:
        spec = dict(EXTRA[task])
        world = spec["world"]
        gs, gold = [], {}
        for g in train.values():
            if g["world"] == world:
                g2, gd = with_extra_queries(g, task)
                gs.append(g2)
                gold.update(gd)
    return spec, world, gs, gold


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results")
    ap.add_argument("--task", required=True)
    ap.add_argument("--out", default="results_p1b2_diag")
    ap.add_argument("--threads", type=int, default=1)
    a = ap.parse_args(argv)
    torch.set_num_threads(a.threads)
    torch.use_deterministic_algorithms(True)
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    train, vocab = load_train(a.run)
    spec, world, gs, gold = setup(a.task, train)
    ops = H.library(vocab[world])
    b = H.Batch(gs, ops, a.task, gold)
    npos, ncand = float((b.y * b.cand).sum()), float(b.cand.sum())

    progs = P.type_valid_programs(spec)
    errs = {p: P.train_errors(p, gs, a.task, gold) for p in progs}
    gcls = [p for p in progs if errs[p] == 0]
    gl = {p: P.crisp_loss(p, ops, b) for p in gcls}
    crisp_all = sorted((P.crisp_loss(p, ops, b), p) for p in progs)
    rank_gold = min(i for i, (l, p) in enumerate(crisp_all) if p in gl)
    empty_pos = npos * float(torch.nn.functional.softplus(torch.tensor(4.0, dtype=torch.float64))) / ncand
    empty_neg = (ncand - npos) * float(torch.nn.functional.softplus(torch.tensor(-4.0, dtype=torch.float64))) / ncand
    out = {"task": a.task, "rule": spec["rule"], "world": world, "ops": ops, "questions": len(b.qids),
           "candidates": ncand, "positives": npos, "positive_share": npos / ncand,
           "type_valid_programs": len(progs), "gold_class": [list(p) for p in gcls],
           "gold_class_crisp_loss": {",".join(p): l for p, l in gl.items()},
           "gold_class_readable": sorted({readable(list(p)) for p in gcls}),
           "best_crisp_programs": [[l, list(p), errs[p]] for l, p in crisp_all[:8]],
           "rank_of_best_gold_by_crisp_loss": rank_gold,
           "empty_answer_loss": {"pos": empty_pos, "neg": empty_neg, "total": empty_pos + empty_neg},
           "inits": {}}
    gbest = min(gl, key=gl.get)
    out["gold_split_loss"] = dict(zip(("pos", "neg"), split_loss(P.scores_W(P.onehot(gbest, ops), b), b)))
    for init in INITS:
        th, loss, trace = train_traced(b, init)
        W = torch.softmax(th, 1)
        prog = tuple(choose_ops(H.weights_json(th, ops)))
        err = P.train_errors(prog, gs, a.task, gold)
        rec = {"loss": loss, "program": list(prog), "readable": readable(list(prog)), "train_errors": err,
               "trace": trace, "max_w": [float(x) for x in W.max(1).values]}
        with torch.no_grad():
            rec["split_loss"] = dict(zip(("pos", "neg"), split_loss(H.scores(th, b), b)))
        valid = prog in errs
        rec["argmax_type_valid"] = valid
        rec["argmax_crisp_loss"] = P.crisp_loss(prog, ops, b)
        near = min(gcls, key=lambda p: (hamming(p, prog), gl[p]))
        rec["nearest_gold"] = list(near)
        rec["hamming_to_nearest_gold"] = hamming(near, prog)
        Wg = P.onehot(near, ops)
        Wc = P.onehot(prog, ops)
        line, cline = [], []
        with torch.no_grad():
            for i in range(21):
                al = i / 20
                line.append(float(H.loss_fn(P.scores_W((1 - al) * W + al * Wg, b), b)))
                cline.append(float(H.loss_fn(P.scores_W((1 - al) * Wc + al * Wg, b), b)))
        rec["line_head_to_gold"] = line
        rec["line_crisp_to_gold"] = cline
        rec["barrier_head_to_gold"] = max(line) - line[0]
        rec["barrier_crisp_to_gold"] = max(cline) - cline[0]
        # crisp neighbourhoods of the argmax program
        if err:
            n1 = []
            for k in range(5):
                for op in ops:
                    if op != prog[k]:
                        q = list(prog); q[k] = op
                        n1.append((P.crisp_loss(q, ops, b), q))
            n1.sort()
            rec["crisp_1slot_best"] = [n1[0][0], n1[0][1]]
            rec["crisp_1slot_lower_than_argmax"] = sum(l < rec["argmax_crisp_loss"] - 1e-12 for l, _ in n1)
            # 2-slot moves: only type-valid targets are scored (a type-invalid program
            # answers the empty set everywhere; the 1-slot list above checks that)
            rec["crisp_1slot_invalid_losses"] = sorted({round(l, 12) for l, q in n1 if tuple(q) not in errs})
            n2best = None
            for k1, k2 in itertools.combinations(range(5), 2):
                for o1 in ops:
                    for o2 in ops:
                        if o1 == prog[k1] or o2 == prog[k2]:
                            continue
                        q = list(prog); q[k1] = o1; q[k2] = o2
                        if tuple(q) not in errs:
                            continue
                        l = P.crisp_loss(q, ops, b)
                        if n2best is None or l < n2best[0]:
                            n2best = (l, q)
            rec["crisp_2slot_best"] = ([n2best[0], n2best[1], errs[tuple(n2best[1])]] if n2best else None)
        # per-slot gradient at the final head
        Wl = W.clone().requires_grad_(True)
        H.loss_fn(P.scores_W(Wl, b), b).backward()
        gW = Wl.grad
        slots = []
        for k in range(5):
            ia, ig = ops.index(prog[k]), ops.index(near[k])
            gth = W[k] * (gW[k] - (W[k] * gW[k]).sum())
            slots.append({"argmax": prog[k], "gold": near[k], "w_argmax": float(W[k, ia]), "w_gold": float(W[k, ig]),
                          "gain_move_to_gold": float(gW[k, ia] - gW[k, ig]),
                          "dL_dtheta_gold": float(gth[ig]), "dL_dtheta_norm": float(gth.norm())})
        rec["slots"] = slots
        out["inits"][init] = rec
        print(a.task, init, "%.5f" % loss, err, readable(list(prog)), "ham", rec["hamming_to_nearest_gold"],
              "barrier %.4f" % rec["barrier_head_to_gold"], flush=True)
    out["exact_inits"] = sum(r["train_errors"] == 0 for r in out["inits"].values())
    # ablation: display relations' steps removed (diagnostic only)
    abl_ops = [o for o in ops if o.replace("^-1", "") not in DISPLAY]
    if len(abl_ops) < len(ops):
        b2 = H.Batch(gs, abl_ops, a.task, gold)
        ab = {}
        for init in INITS:
            th, loss, _ = train_traced(b2, init)
            prog = tuple(choose_ops(H.weights_json(th, abl_ops)))
            ab[init] = {"loss": loss, "program": readable(list(prog)), "train_errors": P.train_errors(prog, gs, a.task, gold)}
        out["no_display_ablation"] = {"ops": abl_ops, "inits": ab, "exact_inits": sum(v["train_errors"] == 0 for v in ab.values())}
    out["seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(a.out, "diag_%s.json" % a.task), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
