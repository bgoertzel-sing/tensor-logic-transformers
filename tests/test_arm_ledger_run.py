"""Ledgered arm-binding run on made-up families only."""
import json
import os

import pytest
import torch

import arm_binding as A
import arm_ledger_run as R
from tests.test_arm_binding import made_up
from tlt import head as H
from tlt.ledger import ORDER, LeakError, Ledger, Store


def test_one_fold_with_ledger(tmp_path):
    torch.set_num_threads(1)
    fams = made_up(18)
    r = R.run_fold(fams, A.make_folds(fams), A.predicted(), 0, str(tmp_path / "f0"), {}, steps=120)
    assert r["primary_pass"]
    rows = [json.loads(l) for l in open(tmp_path / "f0" / "ledger.jsonl")]
    assert [x["step"] for x in rows] == ORDER
    info = {x["step"]: x["info"] for x in rows}
    split = json.load(open(tmp_path / "f0" / "data" / "split.json"))
    readers = {x["step"] for x in rows for p in x["read"] if split[os.path.basename(p)[:-5]] == "heldout"}
    assert readers == {"evaluate"}
    assert info["layout_check"]["L5"]["share_first"] == 1.0 and info["layout_check"]["L5"]["randomized"]
    assert {"L1", "L2", "L4"} <= set(info["leak_checks_ids"]) and "L3" in info["vocabulary"] and "L6" in info["evaluate"]
    assert [len(r["secondary"][k]) for k in ("length", "invariance")] == [3, 3]


def test_layout_is_seeded_and_mixed():
    fams = made_up(60)
    s = [R.lay_out(f)["layout_swapped"] for f in fams]
    assert s == [R.lay_out(f)["layout_swapped"] for f in fams] and 15 < sum(s) < 45
    f = fams[s.index(True)]
    assert R.lay_out(f)["arms"] == f["arms"][::-1]


def test_crisp_head_gives_each_programs_answers():
    ops = H.library(sorted(A.RELATIONS))
    items = [(f, p, a) for f in made_up(3) for p in A.PRESENTATIONS for a in (0, 1)]
    for name, p in A.BANK.items():
        theta = torch.full((5, len(ops)), -60.0, dtype=torch.float64)
        for k, o in enumerate(p["ops"]):
            theta[k, ops.index(o)] = 60.0
        anc = torch.tensor([60.0, -60.0] if p["a1"] == "q" else [-60.0, 60.0], dtype=torch.float64)
        for (f, pr, a), s in zip(items, R.score_dicts(theta, anc, items, ops)):
            assert {c for c, v in s.items() if v > 0.5} == A.answer_matrix(p, A.present(f, pr, a)[0])
        assert R.NAMES[int(R.log_q(theta, anc, ops).argmax())] == name


def test_heldout_file_cannot_be_read_early(tmp_path):
    st = Store(str(tmp_path), Ledger(str(tmp_path / "l.jsonl"), str(tmp_path)), {"gaaaaaaaaaa": "heldout"})
    with pytest.raises(LeakError):
        st.load("gaaaaaaaaaa")


def test_uncommitted_list_is_refused(tmp_path):
    p = tmp_path / "list.json"
    p.write_text(json.dumps({"families": made_up(12)}))
    with pytest.raises(SystemExit):
        R.main(["--list", str(p), "--list-sha256", A.sha_file(p), "--p1d", str(tmp_path), "--fold", "0",
                "--out", str(tmp_path / "o")])
    assert not os.path.exists(tmp_path / "o")
