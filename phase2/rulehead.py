"""The rule head: scores, hard order, soft arm, and the only thing it passes on (Phi).

Scores come from the verified Eq. 12 head (tlt.head, tlt.p1b2.scores_W) with one operation per slot. The exported rule is
run by tlt_export. Neither is changed. The soft arm is gate2.heads.soft (Eq. 7), also unchanged.
"""
import importlib
import os
import sys

import numpy as np
import torch

from phase2.data import graph
from phase2.schema import RELATIONS, VOCAB, bank, length
from tlt import head as H
from tlt.p1b2 import onehot, scores_W
from tlt_export import exporter

OPS = H.library(VOCAB)
BETA, KAPPA = H.SHARPNESS, 0.5
assert set(VOCAB) == set(RELATIONS)


class Table:
    """X[row, rule]: the rule returns the candidate. One row per question and candidate; y is the gold answer."""

    def __init__(self, studies, facts, task, programs=None, ops=None, chunk=200):
        self.programs = list(bank(task) if programs is None else programs)
        X, y, self.qids, self.sizes, self.cands = [], [], [], [], []
        keep = [(s, f) for s, f in zip(studies, facts) if any(q["task"] == task for q in s.questions)]
        for i in range(0, len(keep), chunk):
            gs = [graph(s, f) for s, f in keep[i:i + chunk]]
            gold = {q["qid"]: q["answers"] for s, _ in keep[i:i + chunk] for q in s.questions}
            b = H.Batch(gs, ops or OPS, task, gold)
            m = b.cand.bool()
            X.append(torch.stack([scores_W(onehot(p, b.ops), b)[m] > KAPPA for p in self.programs], 1).numpy())
            y.append(b.y[m].numpy() > 0)
            self.qids += b.qids
            self.sizes += m.sum(1).tolist()
            for k, qg in enumerate(b.qg.tolist()):
                self.cands.append([e for j, e in enumerate(b.index[qg]) if m[k, j]])
        # a question without a candidate has the empty answer under every rule
        self.X, self.y, self.sizes = np.concatenate(X), np.concatenate(y), np.array(self.sizes)
        full = np.flatnonzero(self.sizes)
        self.start = np.concatenate([[0], np.cumsum(self.sizes)])[:-1][full]

    def errors(self):
        """Questions whose answer set is not exact, per rule."""
        return np.logical_or.reduceat(self.X != self.y[:, None], self.start).sum(0)

    def breadth(self):
        """The one reading used (proposal, part d): returned candidates over the training questions."""
        return self.X.sum(0)


def hard_order(table, weakness=True):
    """Fewest inexact training answer sets, then fewest steps, then greatest breadth; then the bank's own order."""
    err, br = table.errors(), table.breadth()
    keys = [(int(e), length(p)) + ((-int(b),) if weakness else ()) for e, p, b in zip(err, table.programs, br)]
    best = min(keys)
    tied = [i for i, k in enumerate(keys) if k == best]
    return {"program": table.programs[tied[0]], "errors": int(err[tied[0]]), "questions": len(table.qids),
            "breadth": int(br[tied[0]]), "tied": [table.programs[i] for i in tied]}


def _gate2_heads():
    """gate2/ uses plain module names; load it without leaving them behind."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    names = ("heads", "bank", "facts", "count", "rules", "rxnav")
    path, saved = list(sys.path), {n: sys.modules.pop(n) for n in names if n in sys.modules}
    try:
        sys.path.insert(0, os.path.join(root, "gate2"))
        return importlib.import_module("heads")
    finally:
        sys.path[:] = path
        for n in names:
            sys.modules.pop(n, None)
        sys.modules.update(saved)


def soft_weights(table, weakness, tau, loss="cross-entropy"):
    """Eq. 7 weights q over the bank, from training questions only."""
    G = _gate2_heads()
    sizes = table.sizes[table.sizes > 0]
    t = G.Table(table.X, table.y, sizes, [0] * len(sizes), [0] * len(sizes))
    cov = (table.breadth(), len(table.X)) if weakness else (None, None)
    return G.soft(t.loss_rows(), G.prior([length(p) for p in table.programs], *cov), tau, loss)


def phi(score, start, sizes):
    """Eq. 19 for each (question, candidate): (squashed "the rule fired", squashed "the candidate was returned").
    A candidate is returned if its score is above 0.5. The score itself is not passed on: neither the number of proofs nor
    the soft head's mixed score. So the answer can be rebuilt exactly from the export."""
    s = (np.asarray(score, float) > KAPPA).astype(float)
    fired = np.repeat(np.maximum.reduceat(s, start), sizes[sizes > 0]) if len(s) else s
    sq = lambda v: 1 / (1 + np.exp(-BETA * (v - KAPPA)))
    return np.column_stack([sq(fired), sq(s)])


def weights_file(program, ops=None):
    """The exporter's input: one operation per slot."""
    ops = ops or OPS
    return {"slots": [{"ops": list(ops), "weights": [float(o == op) for o in ops]} for op in program]}


def export_answers(program, studies, facts, task):
    """{qid: {"answers", "witness"}} from the Boolean exporter."""
    gs = []
    for s, f in zip(studies, facts):
        g = graph(s, f)
        g["queries"] = [q for q in g["queries"] if q["task"] == task]
        gs.append(g)
    out = exporter.export(weights_file(program), gs)
    return {q: a for g in out["graphs"].values() for q, a in g.items()}, out["program"]
