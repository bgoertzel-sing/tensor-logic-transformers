#!/usr/bin/env python3
"""Gate 1 by depth and task: F3 (c7e8055), F3a (3a519ad) and F3b (P1b-2) side by side.

  python3 compare_p1b2.py --f3 results --f3a results_f3a --f3b results_p1b2_gate > results_p1b2_gate/compare.md

Each run's held-out panel is its own: F3 the original held-out graphs, F3a the graphs of seed
tlt-p1b-heldout-F3a-2026-12-29, F3b the graphs of seed tlt-p1b2-heldout-F3b-2026-12-29 (the gate panel of each run).
Cells: export exact / questions (head exact), and agreement.
"""
import argparse
import json
import os

TASKS = ["arm_d1", "bib_d1", "arm_d2", "bib_d2", "arm_d3", "bib_d3", "evt_d3"]


def load(d):
    return json.load(open(os.path.join(d, "summary.json")))


def cell(x):
    return "%d/%d (%d), %.3f" % (x["export_exact"], x["n"], x["head_exact"], x["agree_rate"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--f3", default="results")
    ap.add_argument("--f3a", default="results_f3a")
    ap.add_argument("--f3b", default="results_p1b2_gate")
    a = ap.parse_args()
    runs = [("F3", load(a.f3)), ("F3a", load(a.f3a)), ("F3b", load(a.f3b))]
    L = ["# Gate 1: F3, F3a, F3b by seed, depth and task (each on its own held-out panel)", "",
         "Cells: export exact / questions (head exact), export-head agreement. Measured.", "",
         "## Gate per seed", "", "| run | seed 0 | seed 1 | seed 2 |", "|---|---|---|---|"]
    for name, S in runs:
        g = S["gate"]
        L.append("| %s | %s |" % (name, " | ".join("%s: export all exact %s, agreement %.4f" % (
            "PASS" if g[str(s)]["pass"] else "fail", g[str(s)]["export_all_exact"], g[str(s)]["agreement"]) for s in (0, 1, 2))))
    L += ["", "## By depth", "", "| depth | run | seed 0 | seed 1 | seed 2 |", "|---|---|---|---|---|"]
    for d in (1, 2, 3):
        for name, S in runs:
            L.append("| %d | %s | %s |" % (d, name, " | ".join(cell(S["by_depth_seed"]["d%d_s%d" % (d, s)]) for s in (0, 1, 2))))
    L += ["", "## By task", "", "| task | run | seed 0 | seed 1 | seed 2 |", "|---|---|---|---|---|"]
    for t in TASKS:
        for name, S in runs:
            L.append("| %s | %s | %s |" % (t, name, " | ".join(cell(S["by_task_seed"]["%s_s%d" % (t, s)]) for s in (0, 1, 2))))
    print("\n".join(L))


if __name__ == "__main__":
    main()
