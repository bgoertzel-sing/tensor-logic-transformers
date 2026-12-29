"""Development rules of the P1b-2 plan (docs/P1b2_PLAN.md).

Sixteen constructed rules of depth 1 to 3 on the three P1b worlds. None is one
of the seven gate tasks (tlt.worlds.TASKS) and none is one of the six P1b extra
tasks (tlt.extra_tasks.EXTRA). Their graphs come from a new generator seed
(DEV_SEED) with ids disjoint from every earlier pool; the A4 split rule puts each
graph on the training or the development-check side, and only training-side
questions are used to choose. Questions: every (a1, a2) pair of the anchor types
in a graph (a1 = a2 for the same-anchor rules); gold answers are plain set
operations written here, independent of the head and the exporter.

How many identity steps a rule needs (the fewest identity steps over the
programs of its gold class on the training graphs) is measured, not stated
here: evaluate_p1b2.py writes it to results_p1b2_select/dev_rules.json.
"""
from .gold import _objs, _subjs

DEV_SEED = "tlt-p1b2-dev-2026-12-29"


def _has(ix, rel, s, o):
    return (s, o) in ix.get(rel, ())


def _u(sets):
    return set().union(set(), *sets)


DEV = {
    # ---------------------------------------------------------------- bibliography
    "dev_bib_a": {"world": "bib", "depth": 1, "a1": "Ref", "a2": "Ref", "answer": "Year", "same_anchor": True,
                  "rule": "Ans(Y) <- year(R, Y)   [a1 = a2 = R]",
                  "gold": lambda ix, r, _: _objs(ix, "year", r)},
    "dev_bib_b": {"world": "bib", "depth": 1, "a1": "Journal", "a2": "Journal", "answer": "Ref", "same_anchor": True,
                  "rule": "Ans(R) <- inJournal(R, J)   [a1 = a2 = J]",
                  "gold": lambda ix, j, _: _subjs(ix, "inJournal", j)},
    "dev_bib_f": {"world": "bib", "depth": 1, "a1": "Ref", "a2": "Ref", "answer": "Paper", "same_anchor": True,
                  "rule": "Ans(P) <- cites(P, R)   [a1 = a2 = R]",
                  "gold": lambda ix, r, _: _subjs(ix, "cites", r)},
    "dev_bib_c": {"world": "bib", "depth": 2, "a1": "Paper", "a2": "Year", "answer": "Ref",
                  "rule": "Ans(R) <- cites(P, R) & year(R, Y)",
                  "gold": lambda ix, p, y: {r for r in _objs(ix, "cites", p) if _has(ix, "year", r, y)}},
    "dev_bib_d": {"world": "bib", "depth": 2, "a1": "Paper", "a2": "Paper", "answer": "Journal", "same_anchor": True,
                  "rule": "Ans(J) <- cites(P, R) & inJournal(R, J)   [a1 = a2 = P]",
                  "gold": lambda ix, p, _: _u(_objs(ix, "inJournal", r) for r in _objs(ix, "cites", p))},
    "dev_bib_e": {"world": "bib", "depth": 3, "a1": "Paper", "a2": "Year", "answer": "Journal",
                  "rule": "Ans(J) <- cites(P, R) & year(R, Y) & inJournal(R, J)",
                  "gold": lambda ix, p, y: _u(_objs(ix, "inJournal", r) for r in _objs(ix, "cites", p) if _has(ix, "year", r, y))},
    # ---------------------------------------------------------------- trial arms
    "dev_arm_a": {"world": "arm", "depth": 1, "a1": "Trial", "a2": "Trial", "answer": "Arm", "same_anchor": True,
                  "rule": "Ans(A) <- armOf(A, T)   [a1 = a2 = T]",
                  "gold": lambda ix, t, _: _subjs(ix, "armOf", t)},
    "dev_arm_f": {"world": "arm", "depth": 1, "a1": "Regimen", "a2": "Regimen", "answer": "Arm", "same_anchor": True,
                  "rule": "Ans(A) <- receives(A, X)   [a1 = a2 = X]",
                  "gold": lambda ix, x, _: _subjs(ix, "receives", x)},
    "dev_arm_b": {"world": "arm", "depth": 2, "a1": "Trial", "a2": "Regimen", "answer": "Arm",
                  "rule": "Ans(A) <- armOf(A, T) & receives(A, X)",
                  "gold": lambda ix, t, x: {a for a in _subjs(ix, "armOf", t) if _has(ix, "receives", a, x)}},
    "dev_arm_c": {"world": "arm", "depth": 2, "a1": "Name", "a2": "Regimen", "answer": "Arm",
                  "rule": "Ans(A) <- armName(A, N) & receives(A, X)",
                  "gold": lambda ix, n, x: {a for a in _subjs(ix, "armName", n) if _has(ix, "receives", a, x)}},
    "dev_arm_d": {"world": "arm", "depth": 2, "a1": "Trial", "a2": "Trial", "answer": "Regimen", "same_anchor": True,
                  "rule": "Ans(X) <- armOf(A, T) & receives(A, X)   [a1 = a2 = T]",
                  "gold": lambda ix, t, _: _u(_objs(ix, "receives", a) for a in _subjs(ix, "armOf", t))},
    "dev_arm_e": {"world": "arm", "depth": 3, "a1": "Name", "a2": "Regimen", "answer": "Trial",
                  "rule": "Ans(T) <- armName(A, N) & receives(A, X) & armOf(A, T)",
                  "gold": lambda ix, n, x: _u(_objs(ix, "armOf", a) for a in _subjs(ix, "armName", n) if _has(ix, "receives", a, x))},
    # ---------------------------------------------------------------- manuscript events
    "dev_evt_a": {"world": "evt", "depth": 1, "a1": "Manuscript", "a2": "Manuscript", "answer": "Event", "same_anchor": True,
                  "rule": "Ans(E) <- hasEvent(M, E)   [a1 = a2 = M]",
                  "gold": lambda ix, m, _: _objs(ix, "hasEvent", m)},
    "dev_evt_b": {"world": "evt", "depth": 2, "a1": "Manuscript", "a2": "Date", "answer": "Event",
                  "rule": "Ans(E) <- hasEvent(M, E) & eventDate(E, D)",
                  "gold": lambda ix, m, d: {e for e in _objs(ix, "hasEvent", m) if _has(ix, "eventDate", e, d)}},
    "dev_evt_c": {"world": "evt", "depth": 2, "a1": "EventType", "a2": "Date", "answer": "Event",
                  "rule": "Ans(E) <- eventType(E, K) & eventDate(E, D)",
                  "gold": lambda ix, k, d: {e for e in _subjs(ix, "eventType", k) if _has(ix, "eventDate", e, d)}},
    "dev_evt_d": {"world": "evt", "depth": 3, "a1": "Manuscript", "a2": "Date", "answer": "EventType",
                  "rule": "Ans(K) <- hasEvent(M, E) & eventDate(E, D) & eventType(E, K)",
                  "gold": lambda ix, m, d: _u(_objs(ix, "eventType", e) for e in _objs(ix, "hasEvent", m) if _has(ix, "eventDate", e, d))},
}
