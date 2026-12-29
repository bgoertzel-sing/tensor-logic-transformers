#!/usr/bin/env python3
"""Score the P1b-2 candidates on the development rules (docs/P1b2_PLAN.md: Trials, Bar and selection rule).

  python3 evaluate_p1b2.py --sel results_p1b2_select

Reads only the trial records <recipe>_<rule>.json written by select_p1b2.py (training side of the development graphs)
and the development training graphs (for dev_rules.json). Writes evaluation.json, evaluation.md and dev_rules.json.
"""
import argparse
import json
import os
import random
import statistics
import sys

from candidates_p1b2 import (BAR, BOOTSTRAP, BOOTSTRAP_SEED, CANDIDATES, DEV_INITS, POLICIES, RECIPES)
from tlt import head as H
from tlt import p1b2 as P
from tlt.dev_data import dev_pool
from tlt.dev_rules import DEV
from tlt.train_p1b2 import PROBE_STEP


def policy_pick(starts, pol):
    """starts: list of records. Returns (continued records, kept record)."""
    if pol["keep_after_probe"] < pol["probes"]:
        cont = sorted(starts, key=lambda r: (r["plain_bce_step100"], r["init"]))[:pol["keep_after_probe"]]
    else:
        cont = list(starts)
    kept = min(cont, key=lambda r: (r["plain_bce"], r["init"]))
    return cont, kept


def steps_per_seed(pol):
    p, k = pol["probes"], pol["keep_after_probe"]
    return p * H.STEPS if k == p else p * PROBE_STEP + k * (H.STEPS - PROBE_STEP)


def dev_rules_table():
    train = dev_pool()["train"]
    out = {}
    for rule, spec in sorted(DEV.items()):
        gs, gold = [], {}
        for g in train:
            if g["world"] == spec["world"]:
                g2, gd = P.build_questions(g, rule, spec)
                gs.append(g2)
                gold.update(gd)
        progs = P.type_valid_programs(spec)
        gc = [p for p in progs if P.train_errors(p, gs, rule, gold) == 0]
        out[rule] = {"depth": spec["depth"], "rule": spec["rule"], "questions": len(gold),
                     "correct_answers": sum(len(v) for v in gold.values()),
                     "type_valid_programs": len(progs), "gold_class": len(gc),
                     "fewest_identity_steps": min(sum(o == "id" for o in p) for p in gc)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sel", default="results_p1b2_select")
    a = ap.parse_args(argv)
    rules = sorted(DEV)
    rec = {}
    for r in RECIPES:
        for rule in rules:
            d = json.load(open(os.path.join(a.sel, "%s_%s.json" % (r, rule))))
            assert sorted(int(i) for i in d["starts"]) == DEV_INITS
            rec[(r, rule)] = [dict(v, init=int(i)) for i, v in sorted(d["starts"].items())]
    dr = dev_rules_table()
    json.dump(dr, open(os.path.join(a.sel, "dev_rules.json"), "w"), indent=1, sort_keys=True)
    res = {}
    for c, (r, pname) in CANDIDATES.items():
        pol = POLICIES[pname]
        rows = {}
        for rule in rules:
            starts = rec[(r, rule)]
            n = len(starts)
            share = sum(s["train_errors"] == 0 for s in starts) / n
            sec = statistics.mean(s["seconds"] for s in starts)
            rng = random.Random("%s|%s|%s" % (BOOTSTRAP_SEED, c, rule))
            contains = kept = 0
            for _ in range(BOOTSTRAP):
                draw = [starts[rng.randrange(n)] for _ in range(pol["probes"])]
                cont, k = policy_pick(draw, pol)
                contains += any(s["train_errors"] == 0 for s in cont)
                kept += k["train_errors"] == 0
            # the policy applied once to the 32 recorded starts in order (for B32x4 this is exactly one seed)
            cont32, k32 = policy_pick(starts[:pol["probes"]], pol)
            rows[rule] = {"share_exact": share, "exact_starts": sum(s["train_errors"] == 0 for s in starts), "starts": n,
                          "sec_per_start": sec, "steps_per_seed": steps_per_seed(pol),
                          "sec_per_seed": sec * steps_per_seed(pol) / H.STEPS,
                          "p_contains": contains / BOOTSTRAP, "p_kept_exact": kept / BOOTSTRAP,
                          "closed_form_contains": 1 - (1 - share) ** pol["keep_after_probe"] if pol["keep_after_probe"] == pol["probes"] else None,
                          "recorded_set_kept_exact": k32["train_errors"] == 0}
        reach = all(v["p_kept_exact"] >= BAR for v in rows.values())
        res[c] = {"recipe": r, "policy": pname, "rules": rows, "reaches_bar": reach,
                  "min_p_kept_exact": min(v["p_kept_exact"] for v in rows.values()),
                  "rules_at_bar": sum(v["p_kept_exact"] >= BAR for v in rows.values()),
                  "total_sec_per_seed": sum(v["sec_per_seed"] for v in rows.values())}
    at_bar = [c for c in CANDIDATES if res[c]["reaches_bar"]]
    chosen = min(at_bar, key=lambda c: (res[c]["total_sec_per_seed"], list(CANDIDATES).index(c))) if at_bar else None
    out = {"candidates": res, "chosen": chosen, "bar": BAR, "bootstrap": BOOTSTRAP}
    json.dump(out, open(os.path.join(a.sel, "evaluation.json"), "w"), indent=1, sort_keys=True)
    L = ["# P1b-2 candidates on the development rules (training side only)", "",
         "evaluate_p1b2.py; trial records from select_p1b2.py. Measured: shares, seconds per start. Derived: seconds per",
         "seed (policy steps x measured seconds per step). Chances: %d resampled seeds per candidate and rule." % BOOTSTRAP, "",
         "Bar: P(kept head exact) >= %.2f on every development rule. **Chosen: %s**" % (BAR, chosen), "",
         "## Summary", "",
         "| candidate | recipe | policy | rules at bar (of 16) | min P(kept exact) | total s per seed over 16 rules | reaches bar |",
         "|---|---|---|---|---|---|---|"]
    for c in CANDIDATES:
        x = res[c]
        L.append("| %s | %s %s | %s | %d | %.3f | %.0f | %s |" % (c, x["recipe"], RECIPES[x["recipe"]]["name"], x["policy"],
                                                           x["rules_at_bar"], x["min_p_kept_exact"], x["total_sec_per_seed"], x["reaches_bar"]))
    L += ["", "## Share of starts exact per recipe and rule (exact / 32) and mean seconds per 2,000-step start", "",
          "| rule | depth | fewest id steps | " + " | ".join("%s" % r for r in RECIPES) + " |",
          "|---|---|---|" + "---|" * len(RECIPES)]
    for rule in rules:
        cells = []
        for r in RECIPES:
            s = rec[(r, rule)]
            cells.append("%d/32 (%.1fs)" % (sum(x["train_errors"] == 0 for x in s), statistics.mean(x["seconds"] for x in s)))
        L.append("| %s | %d | %d | %s |" % (rule, dr[rule]["depth"], dr[rule]["fewest_identity_steps"], " | ".join(cells)))
    L += ["", "## Per candidate and rule: P(seed's set contains an exact start) / P(kept head is exact)", "",
          "| rule | " + " | ".join(CANDIDATES) + " |", "|---|" + "---|" * len(CANDIDATES)]
    for rule in rules:
        L.append("| %s | %s |" % (rule, " | ".join("%.2f / %.2f" % (res[c]["rules"][rule]["p_contains"], res[c]["rules"][rule]["p_kept_exact"]) for c in CANDIDATES)))
    open(os.path.join(a.sel, "evaluation.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
