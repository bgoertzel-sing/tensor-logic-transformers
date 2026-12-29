"""P1b-2 code: candidate training, development rules and data, policy scoring (docs/P1b2_PLAN.md)."""
import torch

import candidates_p1b2 as C
from evaluate_p1b2 import policy_pick, steps_per_seed
from tlt import head as H
from tlt import p1b2 as P
from tlt.dev_data import dev_pool, earlier_ids
from tlt.dev_rules import DEV
from tlt.extra_tasks import EXTRA
from tlt.train_p1b2 import init_theta, train_start
from tlt.worlds import TASKS


def _small_batch(rule="dev_bib_c", n=4):
    graphs = [g for g in dev_pool()["train"] if g["world"] == DEV[rule]["world"]][:n]
    gs, gold = [], {}
    for g in graphs:
        g2, gd = P.build_questions(g, rule, DEV[rule])
        gs.append(g2)
        gold.update(gd)
    vocab = sorted({f[0] for g in graphs for f in g["facts"]})
    return H.Batch(gs, H.library(vocab), rule, gold)


def test_r1_is_f3a_bit_for_bit():
    b = _small_batch()
    th1, l1 = H.train_one(b, 2001, 60, "S1")
    th2, l2, _ = train_start(b, 2001, C.RECIPES["R1"], steps=60, probe_step=30)
    assert torch.equal(th1, th2) and l1 == l2


def test_probe_is_the_prefix_of_the_long_run():
    b = _small_batch()
    for r in C.RECIPES.values():
        th_short, l_short, p_short = train_start(b, 3001, r, steps=40, probe_step=40)
        _, _, p_long = train_start(b, 3001, r, steps=90, probe_step=40)
        assert l_short == p_short == p_long


def test_identity_bias_only_on_identity_column():
    b = _small_batch()
    t0 = init_theta(b, 5, C.RECIPES["R1"])
    t3 = init_theta(b, 5, C.RECIPES["R3"])
    d = t3 - t0
    i = b.ops.index("id")
    assert torch.all(d[:, i] == 2.5) and torch.count_nonzero(d) == H.N_SLOTS


def test_balanced_loss_selection_uses_plain_bce():
    b = _small_batch()
    th, loss, _ = train_start(b, 7, C.RECIPES["R2"], steps=20, probe_step=10)
    assert abs(loss - float(H.loss_fn(H.scores(th, b), b))) < 1e-15


def test_dev_rules_are_new_and_enough():
    assert not set(DEV) & set(TASKS) and not set(DEV) & set(EXTRA)
    gate_rules = {t["rule"].split("[")[0].strip() for t in TASKS.values()}
    assert not {d["rule"].split("[")[0].strip() for d in DEV.values()} & gate_rules
    assert len(DEV) >= 12 and {d["depth"] for d in DEV.values()} == {1, 2, 3}


def test_dev_graphs_disjoint_from_earlier_pools():
    used = earlier_ids()
    ids = set()
    for side in dev_pool().values():
        for g in side:
            ids |= set(g["entities"])
            ids.add(g["graph_id"][1:])
            assert g["queries"] == []
    assert not ids & used


def test_candidates_and_seeds_fixed():
    assert len(C.CANDIDATES) <= 8
    allowed = {"name", "init_std", "id_bias", "pos_weight"}
    assert all(set(r) <= allowed for r in C.RECIPES.values())
    earlier = set(range(0, 23)) | set(range(1000, 1010)) | set(range(2000, 2012)) | set(C.DEV_INITS)
    gate = {i for s in (0, 1, 2) for i in C.gate_inits(s, 32)}
    assert not gate & earlier and len(gate) == 96


def test_policy_pick():
    starts = [{"init": i, "plain_bce": l, "plain_bce_step100": p, "train_errors": e}
              for i, (l, p, e) in enumerate([(0.5, 0.1, 1), (0.01, 0.9, 0), (0.2, 0.2, 1), (0.3, 0.3, 1), (0.4, 0.4, 1)])]
    cont, kept = policy_pick(starts, {"probes": 5, "keep_after_probe": 5})
    assert kept["init"] == 1
    cont, kept = policy_pick(starts, {"probes": 5, "keep_after_probe": 2})
    assert [s["init"] for s in cont] == [0, 2] and kept["init"] == 2
    assert steps_per_seed(C.POLICIES["B32x4"]) == 32 * 100 + 4 * 1900
