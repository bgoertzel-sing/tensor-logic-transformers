"""Map every intervention and comparator string to RxNorm ingredients and ATC level-4 classes. Reads no labels.

Writes <evidence>/mapping.json: string -> terms, drugs, ambiguous terms; and drug -> name, classes.
"""
import collections, json
from mapping import PLACEBO, atc4, concepts, map_all_drugs
from rxnav import EV
from segment import clean, terms

PLACEBO_CUI = "8375"

if __name__ == "__main__":
    C = concepts()
    raw = [l.rstrip("\n") for l in open(EV + "/terms_raw.txt", encoding="utf-8")]
    T = {t: map_all_drugs(t, C) for t in sorted({t for s in raw for t in terms(s)})}
    S, drugs = {}, set()
    for s in raw:
        rows = [r for t in terms(s) for r in T[t]]
        if PLACEBO.search(clean(s)):
            rows.append(("placebo", "matched", (PLACEBO_CUI,), "exact", "placebo"))
        S[s] = {"matches": [{"term": t, "status": st, "drugs": list(d), "how": h, "name": n} for t, st, d, h, n in rows]}
        drugs |= {x for r in rows for x in r[2]}
    D = {d: {"name": C[d][0] if d in C else "?", "atc4": atc4(d)} for d in sorted(drugs)}
    assert D[PLACEBO_CUI]["atc4"] == [] and ["A10BA", "Biguanides"] in [list(x) for x in D["6809"]["atc4"]]
    json.dump({"strings": S, "drugs": D}, open(EV + "/mapping.json", "w"), indent=0, sort_keys=True, ensure_ascii=False)
    st = collections.Counter("ambiguous" if any(m["status"] == "ambiguous" for m in v["matches"]) else
                             "matched" if v["matches"] else "unmatched" for v in S.values())
    print("terms", len(T), "with a match", sum(bool(v) for v in T.values()), "how", collections.Counter(r[3] for v in T.values() for r in v))
    print("strings", st, "drugs", len(D), "with a class", sum(bool(d["atc4"]) for d in D.values()))
