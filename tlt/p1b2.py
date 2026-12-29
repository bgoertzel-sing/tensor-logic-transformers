"""Shared helpers of the P1b-2 study (head training; docs/P1b2_DIAGNOSIS.md, docs/P1b2_PLAN.md).

Nothing here changes Eq. 12, the step library, the readout, the threshold rule,
the metrics or the argmax export: tlt.head.scores, tlt.head.library and
tlt_export.exporter are used as they are. This module adds
  * a generic task spec (world, anchor types, answer type, gold function), so
    the development rules of the plan are built the same way as tlt.extra_tasks;
  * type-valid program enumeration for any spec (the tlt.enumerate rule);
  * scoring with slot weights given directly (W instead of softmax(theta)), for
    the line and gradient diagnostics;
  * crisp (one-hot) programs as weights.
"""
import copy

import torch

from tlt import head as H
from tlt.gold import index
from tlt.worlds import SCHEMAS
from tlt_export.exporter import Facts, run_program


def scores_W(W, b):
    """Eq. 12 with slot weights W [5, T] given directly (same code path as H.scores)."""
    M = torch.einsum("kt,gtij->kgij", W, b.R)
    x1 = H._step(M[0][b.qg, b.a1], M[1], b)
    x2 = H._step(M[2][b.qg, b.a2], M[3], b)
    return H._step(x1 * x2, M[4], b)


def onehot(prog, ops):
    W = torch.zeros(H.N_SLOTS, len(ops), dtype=torch.float64)
    for k, op in enumerate(prog):
        W[k, ops.index(op)] = 1.0
    return W


def crisp_loss(prog, ops, b):
    with torch.no_grad():
        return float(H.loss_fn(scores_W(onehot(prog, ops), b), b))


def steps_from(schema, typ):
    out = [("id", typ)]
    for r, (d, rng) in sorted(schema.items()):
        if d == typ:
            out.append((r, rng))
        if rng == typ:
            out.append((r + "^-1", d))
    return out


def type_valid_programs(spec, schema=None):
    schema = schema or SCHEMAS[spec["world"]]
    progs = []
    for o1, ty1 in steps_from(schema, spec["a1"]):
        for o2, ty2 in steps_from(schema, ty1):
            for o3, ty3 in steps_from(schema, spec["a2"]):
                for o4, ty4 in steps_from(schema, ty3):
                    if ty4 != ty2:
                        continue
                    for o5, ty5 in steps_from(schema, ty2):
                        if ty5 == spec["answer"]:
                            progs.append((o1, o2, o3, o4, o5))
    return progs


def build_questions(graph, task, spec):
    """A copy of graph whose queries are every (a1, a2) pair of the spec's anchor
    types (a1 = a2 when spec['same_anchor']), with gold from spec['gold']."""
    g = copy.deepcopy(graph)
    ents = g["entities"]
    a1s = sorted(e for e, t in ents.items() if t == spec["a1"])
    a2s = sorted(e for e, t in ents.items() if t == spec["a2"])
    pairs = [(a, a) for a in a1s] if spec.get("same_anchor") else [(a, c) for a in a1s for c in a2s]
    ix = index([tuple(f) for f in g["facts"]])
    qs, gold = [], {}
    for i, (a, c) in enumerate(pairs):
        qid = "%s:%s:%d" % (g["graph_id"], task, i)
        qs.append({"task": task, "a1": a, "a2": c, "answer_type": spec["answer"], "qid": qid})
        gold[qid] = set(spec["gold"](ix, a, c))
    g["queries"] = qs
    return g, gold


def train_errors(prog, graphs, task, gold):
    bad = 0
    for g in graphs:
        fx = Facts(g["facts"])
        for q in g["queries"]:
            if q["task"] == task:
                bad += set(run_program(list(prog), fx, g["entities"], q["a1"], q["a2"], q["answer_type"])) != gold[q["qid"]]
    return bad


def answer_sets(prog, graphs, task):
    out = {}
    for g in graphs:
        fx = Facts(g["facts"])
        for q in g["queries"]:
            if q["task"] == task:
                out[q["qid"]] = frozenset(run_program(list(prog), fx, g["entities"], q["a1"], q["a2"], q["answer_type"]))
    return out
