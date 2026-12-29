"""Exhaustive enumeration of type-valid Eq. 12 programs (useless-if check U1).

Every assignment of the five slots to forward, inverse or identity steps of
the world's relations that is type-consistent (branch 1 from a1's type,
branch 2 from a2's type, both ending at one type, slot 5 from there to the
answer type) is run crisply with the standalone exporter's executor. A program
that is not type-consistent returns the empty set everywhere, so one
'always empty' program stands for all of them. For each program we count the
held-out questions where its answer set differs from gold.
"""
from tlt_export.exporter import Facts, run_program

from .worlds import SCHEMAS, TASKS


def steps_from(schema, typ):
    out = [("id", typ)]
    for r, (d, rng) in sorted(schema.items()):
        if d == typ:
            out.append((r, rng))
        if rng == typ:
            out.append((r + "^-1", d))
    return out


def type_valid_programs(task):
    t = TASKS[task]
    schema = SCHEMAS[t["world"]]
    progs = []
    for o1, ty1 in steps_from(schema, t["a1"]):
        for o2, ty2 in steps_from(schema, ty1):
            for o3, ty3 in steps_from(schema, t["a2"]):
                for o4, ty4 in steps_from(schema, ty3):
                    if ty4 != ty2:
                        continue
                    for o5, ty5 in steps_from(schema, ty2):
                        if ty5 == t["answer"]:
                            progs.append((o1, o2, o3, o4, o5))
    return progs


def answer_table(programs, graphs, task):
    """{program: {qid: frozenset}} over all queries of `task` in graphs."""
    out = {p: {} for p in programs}
    for g in graphs:
        fx = Facts(g["facts"])
        for q in g["queries"]:
            if q["task"] != task:
                continue
            for p in programs:
                out[p][q["qid"]] = frozenset(run_program(p, fx, g["entities"], q["a1"], q["a2"], q["answer_type"]))
    return out
