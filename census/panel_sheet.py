"""Hand-check sheet of amendment F32: the arms that separate the two class rules, first 100 families in the fixed order.

  python3 panel_sheet.py <output.tsv>     contains arm strings from the source, so it stays out of the repository
"""
import json, os, sys
import count as c


def sheet():
    """[(arm id, family, pmcid, shift, drugs, classes asked that the arm separates, arm string)], mapping, facts, output"""
    M = json.load(open(c.EV + "/mapping.json"))
    S = c.studies(M)
    D = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/results_panel/disagreements.json"))
    F = D["families_in_order"]
    F = F if len(F) <= 120 else F[:100]
    by, out = {}, []
    for q in D["queries"]:
        by.setdefault(q["family"], {}).setdefault(q["pmcid"], []).append(q)
    for n, f in enumerate(F, 1):
        k = 0
        for p, qs in sorted(by[f].items()):
            s, asked = S[p], {q["anchors"][1] for q in qs}
            for a, ds in sorted(s["drugs"].items()):
                sep = sorted(x for x in asked if any(x in s["classes"][d] for d in ds) and any(x not in s["classes"][d] for d in ds))
                if sep:
                    k += 1
                    out.append((f"{n}.{k}", f, p, qs[0]["panel"], ds, sep, a))
        assert k, f
    return out, M, S, D


if __name__ == "__main__":
    rows, M, S, _ = sheet()
    with open(sys.argv[1], "w", encoding="utf-8") as out:
        out.write("arm_id\tfamily\tpmcid\tshift\tdrugs\tclasses_asked_that_it_separates\tarm\n")
        for i, f, p, x, ds, sep, a in rows:
            names = ", ".join(M["drugs"][d]["name"] + ("" if S[p]["classes"][d] else "*") for d in ds)
            out.write(f"{i}\t{f}\t{p}\t{x}\t{names}\t{' '.join(sep)}\t{a}\n")
