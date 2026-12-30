"""Typed schema (protocol B3.1), question types (B3.3), the rule bank, and when two rules mean the same.

The bank is every type-valid program of the verified Eq. 12 head (tlt.p1b2.type_valid_programs, unchanged).
"""
import functools
import itertools

from tlt.p1b2 import type_valid_programs

# relation -> (domain, range)
RELATIONS = {
    "armOf": ("Arm", "Study"), "receives": ("Arm", "Intervention"), "classOf": ("Intervention", "DrugClass"),
    "cI": ("Contrast", "Arm"), "cC": ("Contrast", "Arm"), "endpointOf": ("Contrast", "Endpoint"),
    "timeOf": ("Contrast", "Time"), "polarity": ("Contrast", "Polarity"),
    "firstShown": ("Contrast", "Arm"), "listedFirst": ("Study", "Intervention"),
}
PROVENANCE = ("reportOf", "evidenceSpan")            # exported with a record, never a premise
DISPLAY = ("firstShown", "listedFirst")              # layout only
PREDICTED = ("receives", "classOf", "cI", "cC", "polarity", "timeOf")
GIVEN = ("armOf", "endpointOf") + DISPLAY
FUNCTIONAL = ("armOf", "cI", "cC", "endpointOf", "timeOf", "polarity", "firstShown", "listedFirst")
VOCAB = sorted(RELATIONS)

# slot order when a study has more than 32 entities (design, choice 9)
TYPES = ("Study", "Polarity", "Arm", "Contrast", "Endpoint", "Intervention", "DrugClass", "Time")
MAX_SLOTS = 32
VALUES = {"true": 1, "false": -1, "unknown": 0}

# question type -> anchors, answer type, right rule (used in reports and to make data, never to select)
TASKS = {
    "outcome": {"a1": "Arm", "a2": "Polarity", "answer": "Endpoint",
                "gold": ("cI^-1", "id", "polarity^-1", "id", "endpointOf")},
    "class": {"a1": "Study", "a2": "DrugClass", "answer": "Intervention",
              "gold": ("armOf^-1", "receives", "classOf^-1", "id", "id")},
    "arm": {"a1": "Study", "a2": "Intervention", "answer": "Arm",
            "gold": ("armOf^-1", "id", "receives^-1", "id", "id")},
    "time": {"a1": "Study", "a2": "Time", "answer": "Endpoint",
             "gold": ("armOf^-1", "cI^-1", "timeOf^-1", "id", "endpointOf")},
}


@functools.lru_cache(None)
def bank(task):
    return tuple(type_valid_programs(TASKS[task], RELATIONS))


def base_relation(op):
    return op[:-3] if op.endswith("^-1") else op


def length(prog):
    return sum(op != "id" for op in prog)


def uses_display(prog):
    return any(base_relation(op) in DISPLAY for op in prog)


# ---------------------------------------------------------------- meaning of a rule, as a conjunctive query
# What holds in every study: one Study per graph, one value for a FUNCTIONAL relation, and, if data.total_relations()
# finds it true of every training study, an arm has its study and a comparison has its two arms.
CAN_BE_TOTAL = ("armOf", "cI", "cC")


def query(prog, task=None, total=(), functional=FUNCTIONAL, same_anchor=False):
    """(atoms, {A1, A2, Y -> term}): identity steps substituted, then the facts above applied until nothing changes."""
    parent, new = {}, itertools.count()

    def find(v):
        while v in parent:
            v = parent[v]
        return v

    def merge(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[a] = b
        return a != b

    raw = set()
    for op, x, z in zip(prog, ("A1", "U", "A2", "V", "W"), ("U", "W", "V", "W", "Y")):
        if op == "id":
            merge(x, z)
        else:
            raw.add((base_relation(op),) + ((z, x) if op.endswith("^-1") else (x, z)))
    if same_anchor:
        merge("A1", "A2")
    while True:
        raw = {(r, find(x), find(z)) for r, x, z in raw}
        if any([merge(a[2], b[2]) for a, b in itertools.combinations(sorted(raw), 2)
                if a[0] == b[0] and a[0] in functional and a[1] == b[1]]):
            continue
        if task is None:
            break
        t = TASKS[task]
        types = {find("A1"): t["a1"], find("A2"): t["a2"], find("Y"): t["answer"]}
        for r, x, z in raw:
            types[x], types[z] = RELATIONS[r]
        studies = sorted(v for v in types if types[v] == "Study")
        if any([merge(v, studies[0]) for v in studies[1:]]):
            continue
        have = {(r, x) for r, x, _ in raw}
        add = [(r, v, f"N{next(new)}") for v in sorted(types) for r in total
               if types[v] == RELATIONS[r][0] and (r, v) not in have]
        if not add:
            break
        raw |= set(add)
    return frozenset(raw), {v: find(v) for v in ("A1", "A2", "Y")}


def contained(p, q):
    """Every answer of p is an answer of q on all such facts: a homomorphism from q to p (Chandra and Merlin)."""
    (pa, ph), (qa, qh) = p, q
    start = {}
    for v in ("A1", "A2", "Y"):
        if start.setdefault(qh[v], ph[v]) != ph[v]:
            return False

    def search(todo, m):
        if not todo:
            return True
        r, x, z = todo[0]
        return any(search(todo[1:], {**m, x: b, z: c}) for a, b, c in pa
                   if a == r and m.get(x, b) == b and m.get(z, c) == c)
    return search(sorted(qa), start)


def same_meaning(p, q, **kw):
    a, b = query(p, **kw), query(q, **kw)
    return contained(a, b) and contained(b, a)
