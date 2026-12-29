import math

import torch

from tlt import gold as G
from tlt import head as H
from tlt import readout as RO
from tlt.worlds import SCHEMAS, generate_pool
from tlt_export.exporter import export

from .rules import TRUE_OPS, one_hot

POOL = generate_pool(6)


def test_crisp_head_scores_are_witness_counts_and_match_export():
    """Proposition 1 with one-hot slots: the score is the crisp witness count,
    so score > 0.5 gives the exported answer set."""
    ops = H.library(sorted(SCHEMAS["bib"]))
    graphs = [g for g, _ in POOL if g["world"] == "bib"]
    b = H.Batch(graphs, ops, "bib_d3")
    w = one_hot(TRUE_OPS["bib_d3"], ops)
    theta = torch.tensor([[0.0 if x > 0 else -1e9 for x in s["weights"]] for s in w["slots"]], dtype=torch.float64)
    sc = H.scores(theta, b)
    ex = export(w, [dict(g, queries=[q for q in g["queries"] if q["task"] == "bib_d3"]) for g in graphs])
    for qi, qid in enumerate(b.qids):
        gi = int(b.qg[qi])
        got = {b.index[gi][j] for j in range(sc.shape[1]) if b.cand[qi, j] > 0 and sc[qi, j] > 0.5}
        assert got == set(ex["graphs"][graphs[gi]["graph_id"]][qid]["answers"])
        assert all(abs(float(v) - round(float(v))) < 1e-9 for v in sc[qi])


def test_batched_scores_equal_direct_eq12():
    ops = H.library(sorted(SCHEMAS["bib"]))
    graphs = [g for g, _ in POOL if g["world"] == "bib"]
    b = H.Batch(graphs, ops, "bib_d3")
    theta = torch.randn(5, len(ops), generator=torch.Generator().manual_seed(3), dtype=torch.float64)
    assert torch.allclose(H.scores(theta, b), H.scores_reference(theta, b), atol=1e-12)


def test_training_settings_match_protocol_f3():
    assert H.LR == 0.05 and H.STEPS == 2000 and H.INIT_STD == 0.1 and H.SHARPNESS == 8.0 and H.N_SLOTS == 5


def test_init_is_seeded():
    ops = H.library(sorted(SCHEMAS["evt"]))
    graphs = [g for g, _ in POOL if g["world"] == "evt"]
    labels = {}
    for g in graphs:
        labels.update(G.gold_answers(g))
    b = H.Batch(graphs, ops, "evt_d3", labels)
    t1, l1 = H.train_one(b, 7, steps=20)
    t2, l2 = H.train_one(b, 7, steps=20)
    t3, _ = H.train_one(b, 8, steps=20)
    assert torch.equal(t1, t2) and l1 == l2 and not torch.equal(t1, t3)


def test_calibration_midpoint_and_empty_set():
    qs = [({"a": 1.0, "b": 0.1}, {"a"}), ({"c": 0.9, "d": 0.2}, {"c"}), ({"e": 0.0, "f": 0.0}, set())]
    tau, info = RO.calibrate(qs)
    assert info["rule"] == "midpoint" and math.isclose(tau, (0.2 + 0.9) / 2)
    assert RO.readout({"x": 0.1, "y": 0.2}, tau) == set()
    assert RO.readout({"x": 1.9, "y": 1.0}, tau) == {"x", "y"}


def test_calibration_overlap_picks_smallest_best():
    qs = [({"a": 1.0, "b": 0.6}, {"a"}), ({"c": 0.5, "d": 0.1}, {"c"})]
    tau, info = RO.calibrate(qs)
    assert info["rule"] == "overlap"
    assert info["acc"] == 1 and tau < 1.0
