#!/usr/bin/env python3
"""Apply the F3a selection rule of docs/F3a_PLAN.md to select_f3a.py outputs.

  python3 summarize_f3a.py --sel results_f3a_select

Score = inits (2000-2011) whose argmax program is exact on every training
question, summed over the seven tasks. Highest score wins; ties go to the
simplest (S1 < S2 < ... < S6). S0 (F3 as first fixed) is the reference and
cannot be chosen; a winner must score above it. Writes selection.json/.md.
"""
import argparse
import json
import os
import sys

from tlt.extra_tasks import EXTRA
from tlt.worlds import TASKS

CANDIDATES = ["S1", "S2", "S3", "S4", "S5", "S6"]   # order of simplicity (the tie rule)
NAMES = {"S0": "F3 as first fixed", "S1": "wide init", "S2": "anneal", "S3": "entropy", "S4": "slot noise",
         "S5": "wide init + anneal", "S6": "anneal + entropy"}
INITS = [str(i) for i in range(2000, 2012)]


def load(sel, setting, task):
    p = os.path.join(sel, "%s_%s.json" % (setting, task))
    return json.load(open(p)) if os.path.exists(p) else None


def triples(d):
    """Of the 4 triples (2000-2002, ...), how many keep an exact program under the lowest-BCE rule."""
    n = 0
    for k in range(4):
        tri = [d["inits"][str(2000 + 3 * k + i)] for i in range(3)]
        n += min(tri, key=lambda v: v["plain_bce"])["train_errors"] == 0
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sel", default="results_f3a_select")
    a = ap.parse_args(argv)
    tasks = sorted(TASKS)
    table, score, trip = {}, {}, {}
    for s in ["S0"] + CANDIDATES:
        table[s] = {}
        for t in tasks:
            d = load(a.sel, s, t)
            if d is None:
                print("missing %s %s" % (s, t))
                return 2
            table[s][t] = {"exact": d["exact"], "triples": triples(d),
                           "min_bce": min(v["plain_bce"] for v in d["inits"].values())}
        score[s] = sum(v["exact"] for v in table[s].values())
        trip[s] = sum(v["triples"] for v in table[s].values())
    best = max(score[s] for s in CANDIDATES)
    chosen = next(s for s in CANDIDATES if score[s] == best)
    adopted = best > score["S0"]
    extra = {}
    for s in ["S0", chosen]:
        for t in sorted(EXTRA):
            d = load(a.sel, "x" + s, t)
            if d is not None:
                extra.setdefault(s, {})[t] = d["exact"]
    out = {"score": score, "per_task": table, "triples_lowest_bce": trip, "chosen": chosen if adopted else None,
           "best_candidate": chosen, "best_score": best, "reference_S0": score["S0"], "adopted": adopted,
           "extra_tasks": extra}
    with open(os.path.join(a.sel, "selection.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    L = ["# F3a selection (training graphs only; inits 2000-2011; measured)", "",
         "Cells: inits of 12 whose argmax program is exact on every training question of the task.", "",
         "| setting | " + " | ".join(tasks) + " | score (of 84) | triples kept exact under lowest-BCE (of 28) |",
         "|---|" + "---|" * (len(tasks) + 2)]
    for s in ["S0"] + CANDIDATES:
        L.append("| %s %s | " % (s, NAMES[s]) + " | ".join(str(table[s][t]["exact"]) for t in tasks)
                 + " | %d | %d |" % (score[s], trip[s]))
    L += ["", "Rule (docs/F3a_PLAN.md): highest score; tie to the simplest (S1 < ... < S6); must beat S0.", "",
          "Result: best candidate %s (%s) with %d of 84 against S0's %d; adopted as F3a: %s." % (
              chosen, NAMES[chosen], best, score["S0"], adopted), ""]
    if extra:
        L += ["## Extra constructed training tasks (not used to choose)", "",
              "| setting | " + " | ".join("%s (d%d)" % (t, EXTRA[t]["depth"]) for t in sorted(EXTRA)) + " |",
              "|---|" + "---|" * len(EXTRA)]
        for s, d in extra.items():
            L.append("| %s %s | " % (s, NAMES[s]) + " | ".join(str(d.get(t, "-")) for t in sorted(EXTRA)) + " |")
        L += ["", "Rules: " + "; ".join("%s: %s" % (t, EXTRA[t]["rule"]) for t in sorted(EXTRA)), ""]
    with open(os.path.join(a.sel, "selection.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
