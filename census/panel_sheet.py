"""Hand-check sheet of amendment F32: the arms that separate the two class rules, first 100 families in the fixed order.

  python3 panel_sheet.py <output.tsv>     contains arm strings from the source, so it stays out of the repository
"""
import json, os, sys
import count as c

M = json.load(open(c.EV + "/mapping.json"))
S = c.studies(M)
D = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/results_panel/disagreements.json"))
F = D["families_in_order"]
F = F if len(F) <= 120 else F[:100]
by = {}
for q in D["queries"]:
    by.setdefault(q["family"], {}).setdefault(q["pmcid"], []).append(q)
with open(sys.argv[1], "w", encoding="utf-8") as out:
    out.write("arm_id\tfamily\tpmcid\tshift\tdrugs\tclasses_asked_that_it_separates\tarm\n")
    for n, f in enumerate(F, 1):
        k = 0
        for p, qs in sorted(by[f].items()):
            s, asked = S[p], {q["anchors"][1] for q in qs}
            for a, ds in sorted(s["drugs"].items()):
                sep = sorted(x for x in asked if any(x in s["classes"][d] for d in ds) and any(x not in s["classes"][d] for d in ds))
                if sep:
                    k += 1
                    names = ", ".join(M["drugs"][d]["name"] + ("" if s["classes"][d] else "*") for d in ds)
                    out.write(f"{n}.{k}\t{f}\t{p}\t{qs[0]['panel']}\t{names}\t{' '.join(sep)}\t{a}\n")
        assert k, f
