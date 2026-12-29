"""Second computation of the class-level figures, by plain set logic instead of running the rules.

  python3 verify.py [results folder]

Uses the split assignment and the arm -> drug table of count.py, but not its rule runner, fit or heldout. For each split
it recomputes, for the rules that compete with the gold rule, how many training families rule them out, and how many
held-out queries and families would disagree if a rule is ruled out by none:
  Q2 co-arm     all drugs of every arm that has a drug of the class (gold: only the drugs of the class)
  S1 co-drug    arms sharing any drug with an arm that receives the drug (gold: arms that receive the drug)
  S1 class      arms receiving any drug that shares a class with the drug
"""
import json, os, sys
import count as c

RULES = {("Q2", "co-arm"): "armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives",
         ("S1", "co-drug"): "armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1",
         ("S1", "class"): "armOf^-1 ; receives ; classOf ; classOf^-1 ; receives^-1"}


def differing(s, q, rule):
    """Number of this study's queries with a class or drug present on which the rule and the gold rule differ."""
    if s["ambiguous"]:
        return 0
    arms, cl = {a: set(d) for a, d in s["drugs"].items()}, {d: set(k) for d, k in s["classes"].items()}
    n = 0
    if q == "Q2":  # a class absent from the study gives the empty set under both rules
        for k in set().union(*cl.values()) if cl else ():
            gold = {d for d in cl if k in cl[d]}
            n += gold != set().union(*(ds for ds in arms.values() if ds & gold))
        return n
    for d in cl:
        gold = {a for a, ds in arms.items() if d in ds}
        pool = set().union(*(arms[a] for a in gold)) if rule == "co-drug" else {e for e in cl if cl[e] & cl[d]}
        n += gold != {a for a, ds in arms.items() if ds & pool}
    return n


def main(folder):
    R = json.load(open(folder + "/count.json"))
    M = json.load(open(c.EV + "/mapping.json"))
    S, Sx = c.studies(M), c.studies(M, how=("exact",))
    splits = {f"census seed {i}": (S, c.census_split(S, i)[0]) for i in (0, 1, 2)}
    splits["protocol"] = (S, c.protocol_split(S)[0])
    splits["check: exact names only, protocol"] = (Sx, c.protocol_split(Sx)[0])
    splits["check: placebo not in pairs, protocol"] = (S, c.protocol_split(S, placebo=False)[0])
    assert set(splits) == set(R)
    for n, (T, sp) in splits.items():
        expected = {q: {} for q in ("Q2", "S1")}
        for (q, rule), text in RULES.items():
            hit = {p: differing(T[p], q, rule) for p in sp}
            against = len({f for p, (f, side) in sp.items() if side == "train" and hit[p]})
            r = R[n]["queries"][q]
            listed = {x["rule"]: x["train_families_against"] for x in r["rejected"]}
            assert (text in r["equally_supported"]) == (against == 0), (n, q, rule, against)
            assert against == 0 or listed[text] == against, (n, q, rule, against, listed[text])
            held = [p for p, (f, side) in sp.items() if side != "train" and hit[p]]
            print(f"{n} | {q} {rule}: ruled out by {against} training families; differs from gold on "
                  f"{sum(hit[p] for p in held)} held-out queries in {len({sp[p][0] for p in held})} families")
            if against == 0:
                expected[q][rule] = {p: hit[p] for p in held}
        for q, e in expected.items():
            assert len(e) <= 1, "two competing rules survive: overlap not handled here"
            hit = next(iter(e.values()), {})
            h = R[n]["queries"][q]["heldout"].values()
            assert sum(x["disagree"] for x in h) == sum(hit.values()), (n, q)
            assert sum(x["families_disagree"] for x in h) == len({sp[p][0] for p in hit}), (n, q)
    print("verify ok: every figure matches count.json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + "/results")
