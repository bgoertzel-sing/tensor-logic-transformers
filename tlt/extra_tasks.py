"""Extra constructed training tasks for the F3a selection report (docs/F3a_PLAN.md).

Six rules of depth 1 to 3 that are not among the seven P1b tasks. Their questions
are built in memory on training graphs (every pair of anchor entities of the
right types; a1 = a2 at depth 1); gold answers are plain set operations. They are
reported only and are not used to choose the F3a setting.
"""
import copy

from .gold import _objs, _subjs, index

EXTRA = {
    "bib_x1": {"world": "bib", "depth": 1, "a1": "Ref", "a2": "Ref", "answer": "Journal",
               "rule": "Ans(J) <- inJournal(R, J)   [anchors a1 = a2 = R]"},
    "bib_x2": {"world": "bib", "depth": 2, "a1": "Year", "a2": "Journal", "answer": "Ref",
               "rule": "Ans(R) <- year(R, Y) & inJournal(R, J)"},
    "arm_x1": {"world": "arm", "depth": 1, "a1": "Arm", "a2": "Arm", "answer": "Name",
               "rule": "Ans(N) <- armName(A, N)   [anchors a1 = a2 = A]"},
    "arm_x3": {"world": "arm", "depth": 3, "a1": "Trial", "a2": "Regimen", "answer": "Name",
               "rule": "Ans(N) <- armOf(A, T) & receives(A, X) & armName(A, N)"},
    "evt_x2": {"world": "evt", "depth": 2, "a1": "Manuscript", "a2": "EventType", "answer": "Event",
               "rule": "Ans(E) <- hasEvent(M, E) & eventType(E, K)"},
    "evt_x3": {"world": "evt", "depth": 3, "a1": "EventType", "a2": "Date", "answer": "Manuscript",
               "rule": "Ans(M) <- eventType(E, K) & eventDate(E, D) & hasEvent(M, E)"},
}


def _has(ix, rel, s, o):
    return (s, o) in ix.get(rel, ())


GOLD_X = {
    "bib_x1": lambda ix, r, _: _objs(ix, "inJournal", r),
    "bib_x2": lambda ix, y, j: {r for r in _subjs(ix, "year", y) if _has(ix, "inJournal", r, j)},
    "arm_x1": lambda ix, a, _: _objs(ix, "armName", a),
    "arm_x3": lambda ix, t, x: set().union(set(), *[_objs(ix, "armName", a) for a in _subjs(ix, "armOf", t)
                                                    if _has(ix, "receives", a, x)]),
    "evt_x2": lambda ix, m, k: {e for e in _objs(ix, "hasEvent", m) if _has(ix, "eventType", e, k)},
    "evt_x3": lambda ix, k, d: set().union(set(), *[_subjs(ix, "hasEvent", e) for e in _subjs(ix, "eventType", k)
                                                    if _has(ix, "eventDate", e, d)]),
}


def with_extra_queries(graph, task):
    """A copy of graph whose queries are the questions of extra task `task`, and their gold."""
    spec = EXTRA[task]
    g = copy.deepcopy(graph)
    ents = g["entities"]
    a1s = sorted(e for e, t in ents.items() if t == spec["a1"])
    a2s = sorted(e for e, t in ents.items() if t == spec["a2"])
    pairs = [(a, a) for a in a1s] if spec["depth"] == 1 else [(a, b) for a in a1s for b in a2s]
    ix = index([tuple(f) for f in g["facts"]])
    qs, gold = [], {}
    for i, (a, b) in enumerate(pairs):
        qid = "%s:%s:%d" % (g["graph_id"], task, i)
        qs.append({"task": task, "a1": a, "a2": b, "answer_type": spec["answer"], "qid": qid})
        gold[qid] = GOLD_X[task](ix, a, b)
    g["queries"] = qs
    return g, gold
