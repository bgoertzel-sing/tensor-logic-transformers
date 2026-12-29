"""bib_head computes tlt.head's Eq. 12 and F3b training (P1c)."""
import torch

import candidates_p1b2 as C
import bib_head as BH
from tlt import head as H
from tlt.train_p1b2 import train_start
from tests.test_p1b2 import _small_batch
from tlt import p1b2 as P
from tlt.dev_data import dev_pool
from tlt.dev_rules import DEV


def _pair(rule="dev_bib_c", n=4):
    graphs = [g for g in dev_pool()["train"] if g["world"] == DEV[rule]["world"]][:n]
    gs, gold = [], {}
    for g in graphs:
        g2, gd = P.build_questions(g, rule, DEV[rule])
        gs.append(g2)
        gold.update(gd)
    vocab = sorted({f[0] for g in graphs for f in g["facts"]})
    ops = H.library(vocab)
    return H.Batch(gs, ops, rule, gold), BH.SBatch(gs, ops, rule, gold)


def _dense_to_sparse(sd, b, sb):
    """Dense scores [Q, n] -> {qid: {entity: score}} for candidates."""
    out = {}
    for k, qid in enumerate(b.qids):
        ids = b.index[int(b.qg[k])]
        out[qid] = {ids[i]: float(sd[k, i]) for i in range(len(ids)) if b.cand[k, i] > 0}
    return out


def test_scores_and_loss_equal_dense():
    for rule in ["dev_bib_c", "dev_arm_b", "dev_evt_b"]:
        b, sb = _pair(rule)
        g = torch.Generator().manual_seed(7)
        th = torch.randn(5, len(b.ops), generator=g, dtype=torch.float64)
        dense = _dense_to_sparse(H.scores(th, b), b, sb)
        sparse = BH.query_scores(th, sb)
        assert dense.keys() == sparse.keys()
        for q in dense:
            assert dense[q].keys() == sparse[q].keys()
            for e in dense[q]:
                assert abs(dense[q][e] - sparse[q][e]) < 1e-12
        ld = float(H.loss_fn(H.scores(th, b), b))
        ls = float(BH.loss_multi(BH.scores_multi(th[None], sb), sb)[0])
        assert abs(ld - ls) < 1e-12


def test_stacked_training_equals_single_starts():
    b, sb = _pair("dev_bib_c")
    rec = C.RECIPES["R3"]
    best, th, loss, r = BH.train_f3b(sb, 0, steps=60, probe_step=20)
    for i in r["continued"]:
        th1, l1, p1 = train_start(b, i, rec, steps=60, probe_step=20)
        assert abs(p1 - r["plain_bce_step100"][i]) < 1e-9
        assert abs(l1 - r["final_plain_bce"][i]) < 1e-9
    for i in r["starts"]:
        _, _, p1 = train_start(b, i, rec, steps=20, probe_step=20)
        assert abs(p1 - r["plain_bce_step100"][i]) < 1e-9
    assert r["kept"] == min(r["continued"], key=lambda i: (r["final_plain_bce"][i], i))


def test_crisp_loss_equals_p1b2():
    b, sb = _pair("dev_bib_c")
    progs = P.type_valid_programs(DEV["dev_bib_c"])[:5]
    for prog in progs:
        assert abs(P.crisp_loss(prog, b.ops, b) - BH.crisp_loss(prog, sb)) < 1e-12
