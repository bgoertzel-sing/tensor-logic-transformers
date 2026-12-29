"""Draw the hand-check samples (fixed seeds): 50 matched strings, and 50 unmatched strings to look for missed drugs.

Writes <evidence>/handcheck_matched.tsv and handcheck_unmatched.tsv; the verdicts are entered by hand.
"""
import json, random
from rxnav import EV

M = json.load(open(EV + "/mapping.json"))
S = M["strings"]
pick = {"matched": sorted(s for s, v in S.items() if any(m["status"] == "matched" for m in v["matches"])),
        "unmatched": sorted(s for s, v in S.items() if not v["matches"])}
for name, pop in pick.items():
    with open(f"{EV}/handcheck_{name}.tsv", "w", encoding="utf-8") as f:
        for i, s in enumerate(random.Random(20261229).sample(pop, 50)):
            ms = "; ".join(f"{m['term']} => " + "+".join(f"{M['drugs'][d]['name']} {[k for k, _ in M['drugs'][d]['atc4']]}"
                           for d in m["drugs"]) + f" ({m['status']}, {m['how']})" for m in S[s]["matches"])
            f.write(f"{i}\t{s}\t{ms}\n")
    print(name, "population", len(pop))
