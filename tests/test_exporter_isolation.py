"""A4 of the order: the exporter imports nothing from the training code."""
import ast
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(REPO, "tlt_export")
STDLIB_OK = {"argparse", "json", "sys"}


def _imports(path):
    tree = ast.parse(open(path).read())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                mods.add("." * node.level + (node.module or ""))
            else:
                mods.add(node.module.split(".")[0])
    return mods


def test_exporter_source_imports_only_stdlib():
    for fn in os.listdir(EXP):
        if fn.endswith(".py"):
            mods = _imports(os.path.join(EXP, fn))
            assert mods <= STDLIB_OK, (fn, mods)
            assert "tlt" not in mods and "torch" not in mods and "numpy" not in mods


def test_exporter_runtime_loads_no_training_module():
    code = ("import sys, tlt_export.exporter; "
            "bad=[m for m in sys.modules if m=='tlt' or m.startswith('tlt.') or m in ('torch','numpy')]; "
            "print(bad); sys.exit(1 if bad else 0)")
    r = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_exporter_runs_without_the_training_package(tmp_path):
    shutil.copytree(EXP, tmp_path / "tlt_export")
    g = {"graph_id": "gx", "entities": {"p": "Paper", "r": "Ref", "j": "Journal", "y": "Year"},
         "facts": [["cites", "p", "r"], ["inJournal", "r", "j"], ["year", "r", "y"]],
         "queries": [{"qid": "q0", "a1": "p", "a2": "j", "answer_type": "Year"}]}
    ops = ["cites", "cites^-1", "inJournal", "inJournal^-1", "year", "year^-1", "id"]
    pick = ["cites", "id", "inJournal^-1", "id", "year"]
    w = {"slots": [{"ops": ops, "weights": [float(o == p) for o in ops]} for p in pick]}
    (tmp_path / "w.json").write_text(json.dumps(w))
    (tmp_path / "g.json").write_text(json.dumps(g))
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, "-m", "tlt_export.exporter", "--weights", "w.json", "--graphs", "g.json"],
                       cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["graphs"]["gx"]["q0"]["answers"] == ["y"]
    assert out["program"] == "Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y)"
