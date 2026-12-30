"""Short rule bank on three-valued facts (PLAN.md section 2). Builds tables and answers only; selects and counts nothing.

  python3 bank.py    planted cases, then on verified facts: the right rules give P1e's gold answers on every question,
                     and the same-arm chain gives the same answers as P1f's broader rule

Values: 1 true, -1 false, 0 unknown. A positive literal fires on 1, a negated one on -1, neither on 0.
Facts of one article: rec[arm, drug], cls[drug, class], role[prompt, arm] (is the prompt's intervention), lab[prompt, label].
"""
import itertools
import numpy as np
import facts as F

c = F.c
OPP = {"inc": "dec", "dec": "inc"}
Q2_LIT = ["inStudy", "inInt", "inCmp", "classOf", "firstDrug"]
Q1_LIT = ["intArm", "cmpArm", "firstShown", "label", "opposite"]
CHAINS = ["sameArm+classOf", "sameStudy+classOf"]
AND = lambda *v: min(v)
OR = lambda vs: max(vs, default=-1)


def rules(lits, chains=()):
    """[(name, literal count, ((column, sign), ...))]"""
    s = lambda i, v: ("" if v > 0 else "not ") + lits[i]
    out = [(s(i, v), 1, ((i, v),)) for i in range(len(lits)) for v in (1, -1)]
    out += [(s(i, v) + " & " + s(j, w), 2, ((i, v), (j, w))) for i, j in itertools.combinations(range(len(lits)), 2)
            for v in (1, -1) for w in (1, -1)]
    return out + [(n, 2, ((len(lits) + k, 1),)) for k, n in enumerate(chains)]


BANK = {"Q2": rules(Q2_LIT, CHAINS), "Q1": rules(Q1_LIT)}
RIGHT = {"Q2": "inStudy & classOf", "Q1": "intArm & label"}
assert len(BANK["Q2"]) == 52 and len(BANK["Q1"]) == 50


class Facts(dict):
    """A fact table with a default: false for verified facts (closed world), unknown for predicted ones."""
    def __init__(self, xs, default):
        super().__init__(xs)
        self.default = default

    def __missing__(self, k):
        return self.default


def verified(s, drugs=(), classes=None):
    """drugs, classes: the candidate drugs and the mapping's classes. A drug that is only named in the text has its classes
    too; without them classOf alone would pass for the right rule (found by the planted case, before any count)."""
    cls = {(d, k): 1 for d, ks in s["classes"].items() for k in ks} | {(d, k): 1 for d in drugs for k in classes[d]}
    return {"rec": Facts({(a, d): 1 for a, ds in s["drugs"].items() for d in ds}, -1),
            "cls": Facts(cls, -1),
            "role": Facts({(x[0], x[1]): 1 for x in s["contrasts"]}, -1),
            "lab": Facts({(x[0], x[4]): 1 for x in s["contrasts"]}, -1)}


def layout(s, text, L):
    """Candidate drugs (verified, or named in the text or an arm) and the one named first. The same in every condition."""
    ms = [d for *_, d in F.mentions(F.toks(text), L)]
    arm = {d for a in s["drugs"] for *_, d in F.mentions(F.toks(a), L)}
    return {"drugs": sorted(set(ms) | arm | set(s["classes"])), "first": ms[0] if ms else None}


def q2_table(s, fx, lay, ks):
    """Literal values, one row per (class asked, candidate drug)."""
    rec, cls, role = fx["rec"], fx["cls"], fx["role"]
    arms, D = sorted(s["drugs"]), lay["drugs"]
    is_int = {a: OR(role[x[0], a] for x in s["contrasts"] if a in x[1:3]) for a in arms}
    is_cmp = {a: OR(-role[x[0], a] for x in s["contrasts"] if a in x[1:3]) for a in arms}
    st = {d: OR(rec[a, d] for a in arms) for d in D}
    it = {d: OR(AND(rec[a, d], is_int[a]) for a in arms) for d in D}
    cm = {d: OR(AND(rec[a, d], is_cmp[a]) for a in arms) for d in D}
    out = []
    for k in ks:
        has = {a: OR(AND(rec[a, e], cls[e, k]) for e in D) for a in arms}
        any_ = OR(has.values())
        out += [[st[d], it[d], cm[d], cls[d, k], 0 if lay["first"] is None else 1 if d == lay["first"] else -1,
                 OR(AND(rec[a, d], has[a]) for a in arms), AND(st[d], any_)] for d in D]
    return np.array(out, np.int8).reshape(-1, 7)


def q1_table(s, fx, qs):
    """Literal values, one row per (question, contrast). A contrast that doesn't list the arm can't bind it: all false."""
    out = []
    for a, l in qs:
        for pid, ai, ac, _, _, first in s["contrasts"]:
            here = a in (ai, ac)
            r = fx["role"][pid, a] if here else -1
            fs = -1 if not here else 0 if first is None else 1 if a == (ai if first == "int" else ac) else -1
            out.append([r, -r if here else -1, fs, fx["lab"][pid, l], fx["lab"][pid, OPP[l]] if l in OPP else -1])
    return np.array(out, np.int8).reshape(-1, 5)


def fires(V, bank):
    """Rows x rules, boolean."""
    return np.column_stack([np.logical_and.reduce([V[:, i] == v for i, v in body]) for _, _, body in bank])


def project(X, s, nq):
    """Q1 contrasts -> outcomes: an outcome is returned if any of its contrasts fires. Rows: (question, sorted outcome)."""
    os_ = sorted({x[3] for x in s["contrasts"]})
    ix = np.array([os_.index(x[3]) for x in s["contrasts"]])
    X = X.reshape(nq, len(ix), -1)
    return np.concatenate([np.stack([X[q][ix == o].any(0) for o in range(len(os_))]) for q in range(nq)]), os_


def planted():
    s = {"contrasts": [("1", "x", "y", "o1", "inc", "int"), ("2", "x", "y", "o2", "dec", "cmp")], "ambiguous": False,
         "drugs": {"x": ["d1", "d2"], "y": ["d2"]}, "classes": {"d1": ["K1"], "d2": ["K2"]}}
    lay = {"drugs": ["d1", "d2", "d3"], "first": "d2"}
    name = {n: i for i, (n, _, _) in enumerate(BANK["Q2"])}
    ans = lambda fx, r, k="K1": [d for d, v in zip(lay["drugs"], fires(q2_table(s, fx, lay, [k]), BANK["Q2"])[:, name[r]]) if v]
    fx = verified(s)
    assert ans(fx, RIGHT["Q2"]) == ["d1"] and ans(fx, CHAINS[0]) == ["d1", "d2"] == ans(fx, CHAINS[1])
    assert ans(fx, "inInt & not inCmp") == ["d1"] and ans(fx, "not inStudy") == ["d3"] and ans(fx, "firstDrug") == ["d2"]
    fx["cls"]["d1", "K1"] = 0  # unknown: neither the literal nor its negation fires, and the chain can't either
    assert ans(fx, RIGHT["Q2"]) == [] == ans(fx, CHAINS[0]) and "d1" not in ans(fx, "not classOf")
    fx = verified(s)
    fx["rec"]["x", "d1"] = -1  # one wrong fact takes the witness away
    assert ans(fx, RIGHT["Q2"]) == [] == ans(fx, CHAINS[0]) and ans(fx, "not inStudy") == ["d1", "d3"]
    n1 = {n: i for i, (n, _, _) in enumerate(BANK["Q1"])}
    X, os_ = project(fires(q1_table(s, verified(s), [("x", "inc"), ("x", "dec")]), BANK["Q1"]), s, 2)
    assert X[:, n1[RIGHT["Q1"]]].tolist() == [True, False, False, True] and os_ == ["o1", "o2"]
    assert X[:, n1["intArm & opposite"]].tolist() == [False, True, True, False]
    print("planted bank ok")


def main():
    planted()
    M, S, split, _ = F.load()
    L = F.lexicon(M)
    roster = frozenset(k for p, (f, x) in split.items() if x == "train" for ks in S[p]["classes"].values() for k in ks)
    P = c.PROGS["Q2"]
    gold2 = P.index(c.QUERIES["Q2"][3])
    broad = next(i for i, p in enumerate(P) if p[0] == c.ID or p[1] == c.ID)
    r2, b2 = ([n for n, _, _ in BANK["Q2"]].index(x) for x in (RIGHT["Q2"], CHAINS[0]))
    r1 = [n for n, _, _ in BANK["Q1"]].index(RIGHT["Q1"])
    G1 = c.QUERIES["Q1"][3]
    classes = {d: [k for k, _ in v["atc4"]] for d, v in M["drugs"].items()}
    alone = [n for n, _, _ in BANK["Q2"]].index("classOf")
    n = {"Q2": 0, "Q1": 0, "right and same-arm differ": 0, "candidate drugs": 0,
         "classOf alone is wrong": 0}
    for p in sorted(split):
        s, fx = S[p], verified(S[p])
        q2 = c.queries("Q2", p, s, roster)
        if q2:
            lay = layout(s, F.text(p), L)
            fx = verified(s, lay["drugs"], classes)
            X = fires(q2_table(s, fx, lay, [k for _, k in q2]), BANK["Q2"]).reshape(len(q2), len(lay["drugs"]), -1)
            for x, q in zip(X, q2):
                got = [frozenset(d for d, v in zip(lay["drugs"], x[:, i]) if v) for i in (r2, b2)]
                assert got == [c.run(P[i], s["adj"], *q) for i in (gold2, broad)], (p, q)
                n["Q2"] += 1
                n["right and same-arm differ"] += got[0] != got[1] and split[p][1] != "train"
                n["candidate drugs"] += len(lay["drugs"])
                n["classOf alone is wrong"] += frozenset(d for d, v in zip(lay["drugs"], x[:, alone]) if v) != got[0]
        q1 = c.queries("Q1", p, s, roster)
        X, os_ = project(fires(q1_table(s, fx, q1), BANK["Q1"]), s, len(q1))
        for x, q in zip(X.reshape(len(q1), len(os_), -1), q1):
            assert frozenset(o for o, v in zip(os_, x[:, r1]) if v) == c.run(G1, s["adj"], *q), (p, q)
            n["Q1"] += 1
    assert n["right and same-arm differ"] == 750, n  # P1f's number, held-out questions
    print("verified facts: both banks give the same answers on every question", n)


if __name__ == "__main__":
    main()
