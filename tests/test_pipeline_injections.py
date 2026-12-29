"""Each deliberate violation stops the real pipeline (exit 3, STOPPED file);
the same small run without a violation finishes."""
import os

import pytest

import run_all

SMALL = ["--per-world", "12", "--steps", "5", "--seeds", "0", "--tasks", "bib_d3", "evt_d3", "--threads", "1"]


def test_clean_small_run_finishes(tmp_path):
    out = str(tmp_path / "ok")
    assert run_all.main(SMALL + ["--out", out]) == 0
    assert os.path.exists(os.path.join(out, "summary.json"))
    assert not os.path.exists(os.path.join(out, "STOPPED"))


@pytest.mark.parametrize("inj,needle", [
    ("L1", "L1"), ("L2", "L2"), ("L3", "L3"), ("L4", "L4"), ("L5", "L5"),
    ("L6", "A4/L6"), ("order", "out of order"), ("checksum", "checksum mismatch"),
])
def test_violation_stops_run(tmp_path, inj, needle):
    out = str(tmp_path / inj)
    assert run_all.main(SMALL + ["--out", out, "--inject", inj]) == 3
    msg = open(os.path.join(out, "STOPPED")).read()
    assert needle in msg, msg
    assert not os.path.exists(os.path.join(out, "summary.json"))
