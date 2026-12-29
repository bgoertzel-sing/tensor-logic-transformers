#!/usr/bin/env python3
"""Per task: how many initializations reach a program exact on the training
questions before (F3, c7e8055) and after (F3a), on the 9 final-run inits
(0-2, 10-12, 20-22) and on the 12 selection inits (2000-2011). Training only.
Because enumeration gives nu = 0 (the programs fitting training equally well
are exactly the gold rule's class), exact on training = the right program.

  python3 f3a_before_after.py --before results --after results_f3a --sel results_f3a_select
"""
import argparse
import json
import os

from select_f3a import load_train, train_errors
from tlt import gold as G
from tlt.worlds import TASKS
from tlt_export.exporter import choose_ops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="results")
    ap.add_argument("--after", default="results_f3a")
    ap.add_argument("--sel", default="results_f3a_select")
    ap.add_argument("--chosen", default="S1")
    a = ap.parse_args()
    diag = json.load(open(os.path.join(a.before, "diagnostics.json")))
    train, _ = load_train(a.after)
    tb, _ = load_train(a.before)
    assert sorted(train) == sorted(tb), "training panels differ"
    out = {}
    L = ["# Inits reaching the right program, before (F3) and after (F3a = %s); training questions only" % a.chosen, "",
         "| task | final-run inits, F3 (c7e8055) | final-run inits, F3a | selected head exact, F3 (seeds 0/1/2) | selected head exact, F3a | selection inits, F3 | selection inits, F3a |",
         "|---|---|---|---|---|---|---|"]
    summ = json.load(open(os.path.join(a.after, "summary.json")))
    for task in sorted(TASKS):
        world = TASKS[task]["world"]
        gs = [g for g in train.values() if g["world"] == world]
        gold = {}
        for g in gs:
            gold.update(G.gold_answers(g))
        before = {int(k): v["train_errors"] == 0 for k, v in diag[task]["inits"].items()}
        after = {}
        for s in (0, 1, 2):
            for i in range(3):
                init = 10 * s + i
                wj = json.load(open(os.path.join(a.after, "models", "all_inits", "%s_s%d_init%d.json" % (task, s, init))))
                after[init] = train_errors(choose_ops({"slots": wj["slots"]}), gs, task, gold) == 0
        sel_b = [before[diag_init] for diag_init in [json.load(open(os.path.join(a.before, "summary.json")))["selected_init"]["%s_s%d" % (task, s)] for s in (0, 1, 2)]]
        sel_a = [after[summ["selected_init"]["%s_s%d" % (task, s)]] for s in (0, 1, 2)]
        s0 = json.load(open(os.path.join(a.sel, "S0_%s.json" % task)))["exact"]
        s1 = json.load(open(os.path.join(a.sel, "%s_%s.json" % (a.chosen, task))))["exact"]
        out[task] = {"final_inits_before": sum(before.values()), "final_inits_after": sum(after.values()),
                     "selected_before": sel_b, "selected_after": sel_a, "selection_before": s0, "selection_after": s1}
        L.append("| %s | %d / 9 | %d / 9 | %s | %s | %d / 12 | %d / 12 |" % (
            task, sum(before.values()), sum(after.values()), "/".join("yes" if x else "no" for x in sel_b),
            "/".join("yes" if x else "no" for x in sel_a), s0, s1))
    tot = lambda k: sum(v[k] for v in out.values())
    L.append("| all | %d / 63 | %d / 63 | %d / 21 | %d / 21 | %d / 84 | %d / 84 |" % (
        tot("final_inits_before"), tot("final_inits_after"), sum(sum(v["selected_before"]) for v in out.values()),
        sum(sum(v["selected_after"]) for v in out.values()), tot("selection_before"), tot("selection_after")))
    with open(os.path.join(a.after, "before_after.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    with open(os.path.join(a.after, "before_after.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
