"""P2a count: the planted known-answer cases, each in its own process because gate2/ and census/ use plain module names."""
import os
import subprocess
import sys

import pytest

GATE2 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gate2")


def run(code):
    pytest.importorskip("sklearn")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1"}
    r = subprocess.run([sys.executable, "-c", code], cwd=GATE2, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]


@pytest.mark.parametrize("module", ["bank", "heads", "grounder", "disagree"])
def test_planted(module):
    run(f"import {module}; {module}.planted()")


def test_resampled_fit_stays_inside_its_families():
    run("""
import grounder as G
fams = [f"F{i // 3}" for i in range(300)]
a = [i for i in range(300) if G.fold(fams[i]) != 0]
b = G.resample(a, fams, 1)
assert set(b) < set(a) and b == G.resample(a, fams, 1) != G.resample(a, fams, 2)
assert all(b.count(i) == b.count(i - i % 3) for i in set(b))  # whole families are drawn
""")
