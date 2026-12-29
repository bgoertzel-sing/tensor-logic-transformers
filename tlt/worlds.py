"""Seeded generator of constructed graphs with known rules.

Three small worlds (bibliography, arms, manuscript events) modelled on the
three tasks of paper Section 5.1. Each generated graph is one panel and one
family. Every entity gets an opaque id of ten lowercase letters, drawn from a
seeded RNG; ids are unique across the whole pool, so graphs share no entities.
Real-looking values (years, dates, names) exist only in a separate value map
that the model never reads.

A graph file holds: graph id, world, entity types, facts (rel, subj, obj) and
queries (qid, task, a1, a2, answer type). Gold answers are NOT in the graph
file; they come from tlt.gold (plain set operations).
"""
import random
import string

GEN_SEED = "tlt-p1b-constructed-2026-12-29"

# relation -> (domain type, range type)
SCHEMAS = {
    "bib": {
        "cites": ("Paper", "Ref"),
        "listedUnder": ("Ref", "Paper"),     # display: the block a reference is printed under
        "listedFirst": ("Paper", "Ref"),     # display: first reference printed in the paper's block
        "inJournal": ("Ref", "Journal"),
        "year": ("Ref", "Year"),
    },
    "arm": {
        "armOf": ("Arm", "Trial"),
        "armName": ("Arm", "Name"),
        "receives": ("Arm", "Regimen"),
        "shownFirst": ("Trial", "Arm"),      # display: arm block shown first
    },
    "evt": {
        "hasEvent": ("Manuscript", "Event"),
        "eventType": ("Event", "EventType"),
        "eventDate": ("Event", "Date"),
        "firstEvent": ("Manuscript", "Event"),  # display: event printed first
    },
}

# task -> world, depth (premises joined in the gold rule), anchor types, answer type
TASKS = {
    "bib_d1": {"world": "bib", "depth": 1, "a1": "Paper", "a2": "Paper", "answer": "Ref",
               "rule": "Ans(R) <- cites(P, R)   [anchors a1 = a2 = P]"},
    "bib_d2": {"world": "bib", "depth": 2, "a1": "Paper", "a2": "Journal", "answer": "Ref",
               "rule": "Ans(R) <- cites(P, R) & inJournal(R, J)"},
    "bib_d3": {"world": "bib", "depth": 3, "a1": "Paper", "a2": "Journal", "answer": "Year",
               "rule": "Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y)"},
    "arm_d1": {"world": "arm", "depth": 1, "a1": "Arm", "a2": "Arm", "answer": "Regimen",
               "rule": "Ans(X) <- receives(A, X)   [anchors a1 = a2 = A]"},
    "arm_d2": {"world": "arm", "depth": 2, "a1": "Trial", "a2": "Name", "answer": "Arm",
               "rule": "Ans(A) <- armOf(A, T) & armName(A, N)"},
    "arm_d3": {"world": "arm", "depth": 3, "a1": "Trial", "a2": "Name", "answer": "Regimen",
               "rule": "Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X)"},
    "evt_d3": {"world": "evt", "depth": 3, "a1": "Manuscript", "a2": "EventType", "answer": "Date",
               "rule": "Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D)"},
}

GRAPHS_PER_WORLD = 90


class IdDrawer:
    """Opaque ids: ten lowercase letters, unique over the pool."""

    def __init__(self, rng, used):
        self.rng = rng
        self.used = used

    def __call__(self):
        while True:
            s = "".join(self.rng.choice(string.ascii_lowercase) for _ in range(10))
            if s not in self.used:
                self.used.add(s)
                return s


def _new(ents, draw, typ):
    e = draw()
    ents[e] = typ
    return e


def gen_bib(rng, draw, values):
    ents, facts = {}, []
    papers = [_new(ents, draw, "Paper") for _ in range(4)]
    journals = [_new(ents, draw, "Journal") for _ in range(4)]
    for j in journals:
        values[j] = "journal-" + "".join(rng.choice("ABCDEFGH") for _ in range(3))
    years = [_new(ents, draw, "Year") for _ in range(5)]
    for y, v in zip(years, rng.sample(range(1990, 2025), 5)):
        values[y] = v
    refs, owner = [], {}
    cited = {p: [] for p in papers}
    for p in papers:
        k = rng.choice([0, 1, 1, 2, 3, 4, 5])
        while len(cited[p]) < k:
            shared = [r for r in refs if r not in cited[p]]
            if shared and rng.random() < 0.3:
                r = rng.choice(shared)          # a reference shared with another paper
            else:
                r = _new(ents, draw, "Ref")
                refs.append(r)
                owner[r] = p
                facts.append(("inJournal", r, rng.choice(journals)))
                facts.append(("year", r, rng.choice(years)))
            cited[p].append(r)
    for p in papers:
        order = list(cited[p])
        rng.shuffle(order)
        for r in order:
            facts.append(("cites", p, r))
        if order:
            facts.append(("listedFirst", p, order[0]))
    for r in refs:
        facts.append(("listedUnder", r, owner[r]))  # printed once, under its first citer
    queries = []
    for p in papers:
        queries.append({"task": "bib_d1", "a1": p, "a2": p, "answer_type": "Ref"})
    for p in papers:
        for j in journals:
            queries.append({"task": "bib_d2", "a1": p, "a2": j, "answer_type": "Ref"})
            queries.append({"task": "bib_d3", "a1": p, "a2": j, "answer_type": "Year"})
    return ents, facts, queries


ARM_NAMES = ["placebo", "low dose", "high dose", "usual care"]


def gen_arm(rng, draw, values):
    ents, facts = {}, []
    trials = [_new(ents, draw, "Trial") for _ in range(3)]
    names = [_new(ents, draw, "Name") for _ in range(4)]
    for n, v in zip(names, ARM_NAMES):
        values[n] = v
    regimens = [_new(ents, draw, "Regimen") for _ in range(6)]
    for i, x in enumerate(regimens):
        values[x] = "regimen-%d" % i
    arms = []
    for t in trials:
        k = rng.choice([1, 2, 2, 3])
        nm = rng.sample(names, k)
        if k >= 2 and rng.random() < 0.15:
            nm[1] = nm[0]                       # two arms of one trial with the same name
        tarms = []
        for i in range(k):
            a = _new(ents, draw, "Arm")
            tarms.append(a)
            facts.append(("armOf", a, t))
            facts.append(("armName", a, nm[i]))
            r = rng.choice([0, 1, 1, 1, 2, 2])
            for x in rng.sample(regimens, r):
                facts.append(("receives", a, x))
        rng.shuffle(tarms)
        facts.append(("shownFirst", t, tarms[0]))
        arms.extend(tarms)
    queries = []
    for a in arms:
        queries.append({"task": "arm_d1", "a1": a, "a2": a, "answer_type": "Regimen"})
    for t in trials:
        for n in names:
            queries.append({"task": "arm_d2", "a1": t, "a2": n, "answer_type": "Arm"})
            queries.append({"task": "arm_d3", "a1": t, "a2": n, "answer_type": "Regimen"})
    return ents, facts, queries


EVENT_TYPES = ["received", "revised", "accepted"]


def gen_evt(rng, draw, values):
    ents, facts = {}, []
    mss = [_new(ents, draw, "Manuscript") for _ in range(4)]
    kinds = [_new(ents, draw, "EventType") for _ in range(3)]
    for k, v in zip(kinds, EVENT_TYPES):
        values[k] = v
    dates = [_new(ents, draw, "Date") for _ in range(8)]
    for d, v in zip(dates, sorted(rng.sample(range(1, 365), 8))):
        values[d] = "day-%03d" % v
    for m in mss:
        evs = []
        counts = [1 if rng.random() < 0.85 else 0, rng.choice([0, 0, 1, 2]), 1 if rng.random() < 0.8 else 0]
        for kind, c in zip(kinds, counts):
            for _ in range(c):
                e = _new(ents, draw, "Event")
                evs.append(e)
                facts.append(("hasEvent", m, e))
                facts.append(("eventType", e, kind))
                facts.append(("eventDate", e, rng.choice(dates)))
        rng.shuffle(evs)
        if evs:
            facts.append(("firstEvent", m, evs[0]))
    queries = []
    for m in mss:
        for k in kinds:
            queries.append({"task": "evt_d3", "a1": m, "a2": k, "answer_type": "Date"})
    return ents, facts, queries


GENERATORS = {"bib": gen_bib, "arm": gen_arm, "evt": gen_evt}


def generate_pool(n_per_world=GRAPHS_PER_WORLD, seed=GEN_SEED, used=None):
    """Return a list of (graph, value_map). Deterministic in (seed, n_per_world, used).
    `used`: ids that must not be drawn (another pool's ids, so the pools share none)."""
    used = set() if used is None else set(used)
    pool = []
    for world in ("bib", "arm", "evt"):
        for i in range(n_per_world):
            rng = random.Random("%s|%s|%d" % (seed, world, i))
            draw = IdDrawer(rng, used)
            values = {}
            ents, facts, queries = GENERATORS[world](rng, draw, values)
            gid = "g" + draw()
            for qi, q in enumerate(queries):
                q["qid"] = "%s:%d" % (gid, qi)
            graph = {"graph_id": gid, "world": world,
                     "entities": ents,
                     "facts": [list(f) for f in facts],
                     "queries": queries}
            pool.append((graph, values))
    return pool
