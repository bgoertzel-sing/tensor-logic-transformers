"""Boolean exporter for the Eq. 12 two-branch head.

  x1 = e_a1 M1 M2,   x2 = e_a2 M3 M4,   score = (x1 * x2) M5          (Eq. 12)

Export (protocol A1): take the highest-weight operation in each of the five
slots and run the resulting clause as a Boolean program on hard facts:

  Ans(Y) <- S1(A1, U) & S2(U, W) & S3(A2, V) & S4(V, W) & S5(W, Y)

where an operation is a relation name `r` (forward step), `r^-1` (inverse
step) or `id` (identity). Answers are restricted to entities of the query's
answer type. For every answer one witness path is returned.

Inputs this module reads, and nothing else:
  * a weights file: {"slots": [{"ops": [...], "weights": [...]}, x5]}
    (any other key is refused, so no threshold, score or label can reach it);
  * a facts file: {"entities": {id: type}, "facts": [[rel, s, o], ...],
    "queries": [{"qid", "a1", "a2", "answer_type"}, ...]} (other keys ignored).

Usage: python -m tlt_export.exporter --weights W.json --graphs G1.json [G2.json ...]
prints one JSON object {"program", "slots", "graphs": {gid: {qid: {...}}}}.
"""
import argparse
import json
import sys

N_SLOTS = 5
ALLOWED_WEIGHT_KEYS = {"slots"}


class ExportInputError(ValueError):
    pass


def choose_ops(weights):
    """Highest-weight operation per slot; ties go to the earliest listed op."""
    if set(weights) - ALLOWED_WEIGHT_KEYS:
        raise ExportInputError("weights file has keys other than 'slots': %s"
                               % sorted(set(weights) - ALLOWED_WEIGHT_KEYS))
    slots = weights["slots"]
    if len(slots) != N_SLOTS:
        raise ExportInputError("expected 5 slots, got %d" % len(slots))
    ops = []
    for s in slots:
        w = s["weights"]
        best = max(range(len(w)), key=lambda i: (w[i], -i))
        ops.append(s["ops"][best])
    return ops


class Facts:
    def __init__(self, facts):
        self.fwd = {}
        self.bwd = {}
        for r, s, o in facts:
            self.fwd.setdefault((r, s), set()).add(o)
            self.bwd.setdefault((r, o), set()).add(s)

    def step(self, op, node):
        """Nodes reachable from `node` by one operation."""
        if op == "id":
            return {node}
        if op.endswith("^-1"):
            return self.bwd.get((op[:-3], node), set())
        return self.fwd.get((op, node), set())


def _branch(fx, op_a, op_b, anchor):
    """{w: (u)} for every w reachable from anchor via op_a then op_b (smallest u kept)."""
    reach = {}
    for u in sorted(fx.step(op_a, anchor)):
        for w in fx.step(op_b, u):
            if w not in reach:
                reach[w] = u
    return reach


def run_program(ops, fx, entities, a1, a2, answer_type):
    """Answer set and witness path per answer for one query."""
    b1 = _branch(fx, ops[0], ops[1], a1)
    b2 = _branch(fx, ops[2], ops[3], a2)
    answers = {}
    for w in sorted(set(b1) & set(b2)):
        for y in fx.step(ops[4], w):
            if entities.get(y) != answer_type or y in answers:
                continue
            u, v = b1[w], b2[w]
            answers[y] = [[ops[0], a1, u], [ops[1], u, w], [ops[2], a2, v], [ops[3], v, w], [ops[4], w, y]]
    return answers


def _lit(op, x, z):
    if op == "id":
        return ("eq", x, z)
    if op.endswith("^-1"):
        return ("rel", op[:-3], z, x)
    return ("rel", op, x, z)


def readable(ops):
    """Clause text with identity steps substituted away."""
    lits = [_lit(ops[0], "A1", "U"), _lit(ops[1], "U", "W"),
            _lit(ops[2], "A2", "V"), _lit(ops[3], "V", "W"), _lit(ops[4], "W", "Y")]
    parent = {}

    def find(v):
        while parent.get(v, v) != v:
            v = parent[v]
        return v
    rank = {"A1": 0, "A2": 0, "Y": 1, "W": 2, "U": 3, "V": 3}
    for lit in lits:
        if lit[0] == "eq":
            a, b = find(lit[1]), find(lit[2])
            if a != b:
                keep, drop = (a, b) if rank[a] <= rank[b] else (b, a)
                parent[drop] = keep
    body = []
    for lit in lits:
        if lit[0] == "rel":
            body.append("%s(%s, %s)" % (lit[1], find(lit[2]), find(lit[3])))
    eqs = []
    if find("A2") == "A1":
        eqs.append("A1 = A2")
    head = find("Y")
    text = "Ans(%s) <- " % head + (" & ".join(eqs + body) if (eqs or body) else "true")
    return text


def export(weights, graphs):
    ops = choose_ops(weights)
    out = {"program": readable(ops), "slots": ops, "graphs": {}}
    for g in graphs:
        fx = Facts(g["facts"])
        ents = g["entities"]
        res = {}
        for q in g["queries"]:
            ans = run_program(ops, fx, ents, q["a1"], q["a2"], q["answer_type"])
            res[q["qid"]] = {"answers": sorted(ans), "witness": ans}
        out["graphs"][g["graph_id"]] = res
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--weights", required=True)
    ap.add_argument("--graphs", nargs="+", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    with open(a.weights) as f:
        weights = json.load(f)
    graphs = []
    for p in a.graphs:
        with open(p) as f:
            g = json.load(f)
        graphs.append({"graph_id": g["graph_id"], "entities": g["entities"],
                       "facts": g["facts"], "queries": g["queries"]})
    res = export(weights, graphs)
    txt = json.dumps(res, sort_keys=True)
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt)
    else:
        sys.stdout.write(txt + "\n")


if __name__ == "__main__":
    main()
