import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bib_reproduce_check as C  # noqa: E402


def test_cut_keeps_rows_through_step(tmp_path):
    p = tmp_path / "ledger.jsonl"
    p.write_text("".join(json.dumps({"step": s}) + "\n" for s in ["a", "b", "c"]))
    C.cut(str(p), "b")
    assert [json.loads(l)["step"] for l in p.read_text().splitlines()] == ["a", "b"]


def test_maxdiff_flags_structure_and_values():
    assert C._maxdiff({"w": [1.0, 2.0]}, {"w": [1.0, 2.5]}) == 0.5
    assert C._maxdiff({"w": [1.0]}, {"w": [1.0, 2.0]}) == float("inf")
    assert C._maxdiff({"a": "x"}, {"a": "y"}) == float("inf")


def test_build_check_detects_a_changed_file(tmp_path):
    com, reb = tmp_path / "c", tmp_path / "r"
    for d in (com, reb):
        (d / "data").mkdir(parents=True)
        (d / "data" / "f.json").write_text("1")
    h = C.sha(str(com / "data" / "f.json"))
    rows = [{"index": i, "step": "s%d" % i, "utc": str(i), "read": [], "info": {},
             "wrote": {"data/f.json": h} if i == 0 else {}} for i in range(C.BUILD_STEPS)]
    for d in (com, reb):
        (d / "ledger.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (com / "SHA256SUMS").write_text("%s  ./data/f.json\n" % h)
    assert C.build(str(com), str(reb))
    (reb / "data" / "f.json").write_text("2")
    assert not C.build(str(com), str(reb))
