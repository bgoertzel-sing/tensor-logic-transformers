"""Every ledger rule and leak check built here, each with a violation that fails."""
import json
import os

import pytest

from tlt import leaks
from tlt.ledger import ORDER, Ledger, LedgerError, LeakError, Store


def _ledger(tmp_path):
    return Ledger(str(tmp_path / "ledger.jsonl"), str(tmp_path))


def test_steps_in_order_pass(tmp_path):
    L = _ledger(tmp_path)
    for s in ORDER:
        L.begin(s)
        L.end(s)
    assert [r["step"] for r in L.rows] == ORDER


def test_out_of_order_step_stops(tmp_path):
    L = _ledger(tmp_path)
    L.begin("freeze_sources")
    L.end("freeze_sources")
    with pytest.raises(LedgerError):
        L.begin("split")          # skips assign_families


def test_repeated_step_stops(tmp_path):
    L = _ledger(tmp_path)
    L.begin("freeze_sources")
    L.end("freeze_sources")
    with pytest.raises(LedgerError):
        L.begin("freeze_sources")


def test_checksum_mismatch_stops(tmp_path):
    L = _ledger(tmp_path)
    (tmp_path / "f.json").write_text("{}")
    L.begin("freeze_sources")
    L.end("freeze_sources", ["f.json"])
    assert L.verify() == 1
    (tmp_path / "f.json").write_text('{"x": 1}')
    with pytest.raises(LedgerError):
        L.verify()


def test_heldout_read_before_open_stops(tmp_path):
    L = _ledger(tmp_path)
    os.makedirs(tmp_path / "data" / "graphs")
    (tmp_path / "data" / "graphs" / "gh.json").write_text("{}")
    (tmp_path / "data" / "graphs" / "gt.json").write_text("{}")
    st = Store(str(tmp_path), L, {"gh": "heldout", "gt": "train"})
    assert st.load("gt") == {}
    with pytest.raises(LeakError):
        st.load("gh")
    for s in ORDER[:ORDER.index("open_heldout") + 1]:
        L.begin(s)
        L.end(s)
    assert st.load("gh") == {}


def test_l1():
    split = {"ga": "train", "gb": "heldout"}
    assert leaks.l1_disjoint({"ga": ["aaaaaaaaaa"], "gb": ["bbbbbbbbbb"]}, split)["shared"] == 0
    with pytest.raises(LeakError):
        leaks.l1_disjoint({"ga": ["aaaaaaaaaa"], "gb": ["aaaaaaaaaa"]}, split)


def test_l2():
    split = {"ga": "train", "gb": "heldout"}
    roots = {"ga": ["pppppppppp"], "gb": ["qqqqqqqqqq"]}
    assert leaks.l2_records({"ga": ["pppppppppp"], "gb": ["qqqqqqqqqq"]}, roots, split)["crossing"] == 0
    with pytest.raises(LeakError):
        leaks.l2_records({"ga": ["pppppppppp", "qqqqqqqqqq"], "gb": ["qqqqqqqqqq"]}, roots, split)


def test_l3():
    split = {"ga": "train", "gb": "heldout"}
    assert leaks.l3_vocabulary(["data/graphs/ga.json"], split, ["cites"])["files_read"] == 1
    with pytest.raises(LeakError):
        leaks.l3_vocabulary(["data/graphs/ga.json", "data/graphs/gb.json"], split, ["cites"])


def test_l4():
    ok = {"gaaaaaaaaaa": ["bbbbbbbbbb"]}
    leaks.l4_identifiers(ok, {"gaaaaaaaaaa": ["bbbbbbbbbb"]}, [("x", '{"a": "bbbbbbbbbb"}')], ["placebo"])
    with pytest.raises(LeakError):
        leaks.l4_identifiers({"gaaaaaaaaaa": ["year2018xx"]}, {}, [], [])
    with pytest.raises(LeakError):
        leaks.l4_identifiers({"gaaaaaaaaaa": ["bbbbbbbbbb"], "gcccccccccc": ["bbbbbbbbbb"]}, {}, [], [])
    with pytest.raises(LeakError):
        leaks.l4_identifiers({}, {"g": ["bbbbbbbbbb", "bbbbbbbbbb"]}, [], [])
    with pytest.raises(LeakError):
        leaks.l4_identifiers({}, {}, [("x", '{"year": "2018"}')], [])
    with pytest.raises(LeakError):
        leaks.l4_identifiers({}, {}, [("x", '{"arm": "placebo"}')], ["placebo"])


def test_l5():
    assert leaks.l5_check(50, 100, False)["inside_band"]
    assert leaks.l5_check(90, 100, True)["randomized"]
    with pytest.raises(LeakError):
        leaks.l5_check(90, 100, False)


def test_l6():
    split = {"ga": "train", "gb": "heldout"}
    rows = [{"step": "calibrate", "read": ["data/graphs/ga.json"]}]
    leaks.l6_reads(rows, split)
    with pytest.raises(LeakError):
        leaks.l6_reads(rows + [{"step": "select", "read": ["data/graphs/gb.json"]}], split)


def test_a5_threshold_frozen_first():
    rows = [{"step": "freeze_threshold"}, {"step": "open_heldout"}]
    leaks.a5_frozen_first(rows, 1.0, 2.0)
    with pytest.raises(LeakError):
        leaks.a5_frozen_first(list(reversed(rows)), 1.0, 2.0)
    with pytest.raises(LeakError):
        leaks.a5_frozen_first(rows, 3.0, 2.0)
