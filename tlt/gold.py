"""Independent gold answers: plain Python set operations, one hand-written
function per rule. Shares no code with the head (tlt.head) or the exporter
(tlt_export). Also holds the named near-miss rules used to show that the
questions tell the right rule from simpler or wrong ones.

Input: a graph's fact list [(rel, s, o), ...] and its entity types.
"""


def index(facts):
    fwd = {}
    for r, s, o in facts:
        fwd.setdefault(r, set()).add((s, o))
    return fwd


def _objs(ix, rel, s):
    return {o for (x, o) in ix.get(rel, ()) if x == s}


def _subjs(ix, rel, o):
    return {x for (x, y) in ix.get(rel, ()) if y == o}


# ---------------------------------------------------------------- gold rules
def bib_d1(ix, p, _p2):
    return _objs(ix, "cites", p)


def bib_d2(ix, p, j):
    return {r for r in _objs(ix, "cites", p) if (r, j) in ix.get("inJournal", ())}


def bib_d3(ix, p, j):
    out = set()
    for r in _objs(ix, "cites", p):
        if (r, j) in ix.get("inJournal", ()):
            out |= _objs(ix, "year", r)
    return out


def arm_d1(ix, a, _a2):
    return _objs(ix, "receives", a)


def arm_d2(ix, t, n):
    return {a for a in _subjs(ix, "armOf", t) if (a, n) in ix.get("armName", ())}


def arm_d3(ix, t, n):
    out = set()
    for a in arm_d2(ix, t, n):
        out |= _objs(ix, "receives", a)
    return out


def evt_d3(ix, m, k):
    out = set()
    for e in _objs(ix, "hasEvent", m):
        if (e, k) in ix.get("eventType", ()):
            out |= _objs(ix, "eventDate", e)
    return out


GOLD = {"bib_d1": bib_d1, "bib_d2": bib_d2, "bib_d3": bib_d3,
        "arm_d1": arm_d1, "arm_d2": arm_d2, "arm_d3": arm_d3, "evt_d3": evt_d3}


# ---------------------------------------------------------------- near misses
def _listed(ix, p):
    return _subjs(ix, "listedUnder", p)


NEAR_MISSES = {
    "bib_d1": {
        "layout: refs printed under P": lambda ix, p, _: _listed(ix, p),
        "layout: P's first-printed ref only": lambda ix, p, _: _objs(ix, "listedFirst", p),
    },
    "bib_d2": {
        "layout: printed under P, in J": lambda ix, p, j: {r for r in _listed(ix, p) if (r, j) in ix.get("inJournal", ())},
        "drop P: any ref in J": lambda ix, p, j: _subjs(ix, "inJournal", j),
        "drop J: every ref P cites": lambda ix, p, j: _objs(ix, "cites", p),
        "first-printed ref of P, if in J": lambda ix, p, j: {r for r in _objs(ix, "listedFirst", p) if (r, j) in ix.get("inJournal", ())},
    },
    "bib_d3": {
        "split witness (Eq. 3): P cites some ref in J; years of any ref P cites":
            lambda ix, p, j: (set().union(*[_objs(ix, "year", r) for r in _objs(ix, "cites", p)])
                              if bib_d2(ix, p, j) else set()),
        "layout: refs printed under P": lambda ix, p, j: set().union(set(), *[_objs(ix, "year", r) for r in _listed(ix, p) if (r, j) in ix.get("inJournal", ())]),
        "drop P: years of any ref in J": lambda ix, p, j: set().union(set(), *[_objs(ix, "year", r) for r in _subjs(ix, "inJournal", j)]),
        "drop J: years of every ref P cites": lambda ix, p, j: set().union(set(), *[_objs(ix, "year", r) for r in _objs(ix, "cites", p)]),
    },
    "arm_d1": {
        "trial-level: regimens of any arm of A's trial": lambda ix, a, _: set().union(set(), *[_objs(ix, "receives", b) for t in _objs(ix, "armOf", a) for b in _subjs(ix, "armOf", t)]),
    },
    "arm_d2": {
        "drop T: arms with name N in any trial": lambda ix, t, n: _subjs(ix, "armName", n),
        "drop N: every arm of T": lambda ix, t, n: _subjs(ix, "armOf", t),
        "layout: T's first-shown arm": lambda ix, t, n: _objs(ix, "shownFirst", t),
    },
    "arm_d3": {
        "split witness: T has an arm named N; regimens of any arm of T":
            lambda ix, t, n: (set().union(set(), *[_objs(ix, "receives", a) for a in _subjs(ix, "armOf", t)])
                              if arm_d2(ix, t, n) else set()),
        "drop T: regimens of any arm named N": lambda ix, t, n: set().union(set(), *[_objs(ix, "receives", a) for a in _subjs(ix, "armName", n)]),
        "layout: regimens of T's first-shown arm": lambda ix, t, n: set().union(set(), *[_objs(ix, "receives", a) for a in _objs(ix, "shownFirst", t)]),
    },
    "evt_d3": {
        "split witness: M has an event of type K; dates of any event of M":
            lambda ix, m, k: (set().union(set(), *[_objs(ix, "eventDate", e) for e in _objs(ix, "hasEvent", m)])
                              if any((e, k) in ix.get("eventType", ()) for e in _objs(ix, "hasEvent", m)) else set()),
        "drop M: dates of any event of type K": lambda ix, m, k: set().union(set(), *[_objs(ix, "eventDate", e) for e in _subjs(ix, "eventType", k)]),
        "layout: date of M's first-printed event": lambda ix, m, k: set().union(set(), *[_objs(ix, "eventDate", e) for e in _objs(ix, "firstEvent", m)]),
    },
}


def gold_answers(graph):
    """{qid: set of answers} for every query of the graph."""
    ix = index([tuple(f) for f in graph["facts"]])
    return {q["qid"]: GOLD[q["task"]](ix, q["a1"], q["a2"]) for q in graph["queries"]}


def near_miss_answers(graph):
    """{qid: {near-miss name: set}}"""
    ix = index([tuple(f) for f in graph["facts"]])
    out = {}
    for q in graph["queries"]:
        out[q["qid"]] = {name: set(fn(ix, q["a1"], q["a2"])) for name, fn in NEAR_MISSES[q["task"]].items()}
    return out
