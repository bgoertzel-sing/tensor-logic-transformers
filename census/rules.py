"""Candidate rules for the class-level count: types and enumeration only. Reads no data.

Grammar (protocol A1, C1; paper Eq. 12): x1 = e_a1 M1 M2, x2 = e_a2 M3 M4, score = (x1*x2) M5. Each slot is a relation,
its inverse or the identity. Method and the EI relations follow lemma1.py of t-2026-12-28-tlt-p1a-protocol-census
(worker.protocosmopopos); receives, classOf, reportOf and evidenceSpan are the B3.1 relations added here.
"""
import itertools

# types: A arm, S study, C contrast, O endpoint, L polarity, I intervention, K drug class, P report
TYPES = {"armOf": ("A", "S"), "intArm": ("C", "A"), "cmpArm": ("C", "A"), "outcomeOf": ("C", "O"),
         "label": ("C", "L"), "firstShown": ("C", "A"),
         "receives": ("A", "I"), "classOf": ("I", "K"), "reportOf": ("P", "S"), "evidenceSpan": ("C", "P")}
CENSUS = ["armOf", "intArm", "cmpArm", "outcomeOf", "label", "firstShown"]
ID = ("id", 0)

# query name -> (type of anchor 1, type of anchor 2, answer type, gold program)
QUERIES = {
    "Q1": ("A", "L", "O", (("intArm", -1), ID, ("label", -1), ID, ("outcomeOf", 1))),   # protocol B3.3
    "Q2": ("S", "K", "I", (("armOf", -1), ("receives", 1), ("classOf", -1), ID, ID)),    # protocol B3.3
    "S1": ("S", "I", "A", (("armOf", -1), ID, ("receives", -1), ID, ID)),                # secondary, chosen here
}


def otype(op, t):
    if t is None or op == ID:
        return t
    a, b = TYPES[op[0]]
    if op[1] == 1:
        return b if t == a else None
    return a if t == b else None


def programs(query, relations=None):
    a1, a2, ans, _ = QUERIES[query]
    ops = [ID] + [(r, d) for r in (relations or TYPES) for d in (1, -1)]
    left = [(p, otype(p[1], otype(p[0], a1))) for p in itertools.product(ops, repeat=2)]
    right = [(p, otype(p[1], otype(p[0], a2))) for p in itertools.product(ops, repeat=2)]
    return [l + r + (m,) for l, tl in left if tl for r, tr in right if tr == tl
            for m in ops if otype(m, tl) == ans]


def show(p):
    return " ; ".join(n + {0: "", 1: "", -1: "^-1"}[d] for n, d in p)


if __name__ == "__main__":
    assert len(programs("Q1", CENSUS)) == 15  # the census's own number
    for q, (a1, a2, ans, gold) in QUERIES.items():
        ps = programs(q)
        assert gold in ps
        print(f"{q}: anchors ({a1},{a2}) -> {ans}: {len(ps)} type-valid programs;",
              sum(any(n in ("receives", "classOf") for n, _ in p) for p in ps), "use receives or classOf;",
              sum(any(n == "classOf" for n, _ in p) for p in ps), "use classOf")
        for p in ps:
            print("   ", "GOLD" if p == gold else "    ", show(p))
