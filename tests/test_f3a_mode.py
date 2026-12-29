"""F3a final-run mode: new held-out graphs from a new generator seed; the
original held-out panel is kept as 'seen', closed until open_heldout, and
reported apart from the gate."""
import json
import os

import pytest

import run_all
from tlt import head as H
from tlt.ledger import LeakError, Ledger, Store
from tlt.worlds import generate_pool

SMALL = ["--per-world", "12", "--steps", "5", "--seeds", "0", "--tasks", "bib_d3", "--threads", "1",
         "--setting", "S5", "--heldout-seed", "test-seed"]


def test_new_heldout_run(tmp_path):
    out = str(tmp_path / "f3a")
    assert run_all.main(SMALL + ["--out", out]) == 0
    split = json.load(open(os.path.join(out, "data", "split.json")))
    assert set(split.values()) == {"train", "heldout", "seen"}
    old = {g["graph_id"]: g for g, _ in generate_pool(12)}
    old_ids = set(old) | {e for g in old.values() for e in g["entities"]}
    for gid, side in split.items():
        assert (gid in old) == (side != "heldout")
        if side == "heldout":
            g = json.load(open(os.path.join(out, "data", "graphs", gid + ".json")))
            assert not (set(g["entities"]) | {gid}) & old_ids
    S = json.load(open(os.path.join(out, "summary.json")))
    assert S["config"]["setting"] == "S5" and "seen" in S
    assert S["by_seed"]["0"]["n"] == sum(1 for _ in open(os.path.join(out, "rows.jsonl")))


def test_seen_graphs_closed_before_open_heldout(tmp_path):
    led = Ledger(str(tmp_path / "l.jsonl"), str(tmp_path))
    st = Store(str(tmp_path), led, {"gx": "seen"})
    with pytest.raises(LeakError):
        st.load("gx")


def test_settings_are_the_plan():
    assert H.SETTINGS["S0"] == {"init_std": 0.1, "anneal": False, "entropy": 0.0, "noise": False}
    assert set(H.SETTINGS) == {"S0", "S1", "S2", "S3", "S4", "S5", "S6"}
