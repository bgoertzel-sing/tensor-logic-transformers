"""Hard and soft selection, breadth readings and answer tables (PLAN.md sections 2 and 4). Counts nothing by itself.

  python3 heads.py    planted cases, then on verified facts: every hard and soft pick of P1f (its panel and the natural
                      split, all ten readings, both losses, both strengths) must come back from this code

A table holds one row per (question, candidate): X[row, rule] = the rule returns the candidate, y[row] = gold.
"""
import collections, json, math
import numpy as np
import bank as B
import facts as F

c = F.c
LOSSES, TAUS = ("cross-entropy", "squared"), (0.1, 1.0)
sig = lambda z: 1 / (1 + np.exp(-z))


class Table:
    def __init__(self, X, y, sizes, fam, panel):
        self.X, self.y, self.sizes = np.asarray(X, bool), np.asarray(y, bool), np.asarray(sizes)
        self.fam, self.panel = list(fam), list(panel)
        assert len(self.X) == len(self.y) == self.sizes.sum() and len(self.sizes) == len(self.fam) == len(self.panel)
        assert self.sizes.min() > 0, "a question without candidates"
        self.start = np.concatenate([[0], np.cumsum(self.sizes)[:-1]])

    any_ = lambda self, Z: np.logical_or.reduceat(Z, self.start)
    errors = lambda self: self.any_(self.X != self.y[:, None]).sum(0)

    def breadth(self):
        """(a) returned candidates over question-candidate pairs, (b) questions with a non-empty answer."""
        return {"a": (self.X.sum(0), len(self.X)), "b": (self.any_(self.X).sum(0), len(self.sizes))}

    def loss_rows(self):
        """Distinct (answers, gold) rows with their weight: mean over candidates, then over questions."""
        w = np.repeat(1 / self.sizes, self.sizes) / len(self.sizes)
        u, ix = np.unique(np.packbits(np.column_stack([self.X, self.y]), axis=1), axis=0, return_inverse=True)
        Z = np.unpackbits(u, axis=1)[:, :self.X.shape[1] + 1].astype(float)
        return Z[:, :-1], Z[:, -1], np.bincount(ix.ravel(), w)


# ---------------------------------------------------------------- selection
def prior(length, cov=None, U=None):
    w = 2.0 ** -np.asarray(length, float)
    if cov is not None:
        w = w * (1 + np.asarray(cov, float)) / (1 + float(U))
    return w / w.sum()


def hard(err, length, cov=None):
    key = [(int(e), int(l)) + (() if cov is None else (-v,)) for e, l, v in zip(err, length, err if cov is None else cov)]
    q = np.array([k == min(key) for k in key], float)
    return q / q.sum()


def soft(rows, pi, tau, loss):
    """Minimizer of Eq. 7 with amplitude 1. Convex in q; damped Newton in log q, scaled by sqrt(q)."""
    X, y, w = rows

    def f(lq):
        s = X @ np.exp(lq)
        z = 8 * (s - 0.5)
        data = w @ (np.logaddexp(0, z) - y * z) if loss == "cross-entropy" else w @ (y - s) ** 2
        return data + tau * np.exp(lq) @ (lq - np.log(pi)), s
    lq = np.log(pi)
    v, s = f(lq)
    for _ in range(300):
        q = np.exp(lq)
        if loss == "cross-entropy":
            p = sig(8 * (s - 0.5))
            g, h = X.T @ (8 * w * (p - y)), 64 * w * p * (1 - p)
        else:
            g, h = X.T @ (2 * w * (s - y)), 2 * w
        g = g + tau * (lq - np.log(pi))
        g = g - q @ g
        if np.abs(np.sqrt(q) * g).max() < 1e-10:
            return q
        r = np.sqrt(q)
        A = (X * r).T * h @ (X * r) + tau * np.eye(len(q))
        a, b = np.linalg.solve(A, np.column_stack([-r * g, r])).T
        u = (a - (r @ a) / (r @ b) * b) / r  # the step keeps sum(q) = 1 to first order
        slope, t = (q * g) @ u, 1.0
        while True:
            n = lq + t * u
            n = n - np.logaddexp.reduce(n)
            nv, ns = f(n)
            if nv <= v + 1e-4 * t * slope + 1e-15:
                break
            t /= 2
            assert t > 1e-12, "soft head: line search failed"
        lq, v, s = n, nv, ns
    raise AssertionError("soft head not converged")


# ---------------------------------------------------------------- designed arms (P1f's three rosters)
def designed(classes, top, bank=None):
    """Every arm of 1..top different classed drugs, asked about each class in it. Candidates are the arm's drugs.
    bank=None: coverage of (right, broader). Otherwise of every short rule, where the arm is intervention or comparator
    with probability 1/2 and each of its drugs is equally likely to be named first."""
    D = len(classes)
    size = collections.Counter(k for ks in classes.values() for k in set(ks))
    n = 2 if bank is None else len(bank)
    a, b, U, Q = np.zeros(n), np.zeros(n), 0, 0
    for m in range(1, top + 1):
        for j in range(1, m + 1):  # j of the arm's m drugs have the class
            N = sum(math.comb(s, j) * math.comb(D - s, m - j) for s in size.values())
            U += N * m
            Q += N
            if bank is None:
                a += [N * j, N * m]
                b += N
                continue
            for role in (1, -1):
                for first, pr in ((1, j / m), (-1, (m - j) / m)):  # the first-named drug has the class, or not
                    kinds = [(k, f, x) for k, f, x in ((1, 1, first == 1), (1, -1, j - (first == 1)),
                                                       (-1, 1, first == -1), (-1, -1, m - j - (first == -1))) if x > 0]
                    if not pr:
                        continue
                    V = np.array([[1, role, -role, k, f, 1, 1] for k, f, _ in kinds], np.int8)
                    X = B.fires(V, bank)
                    a += N * pr / 2 * (X * np.array([[float(x)] for *_, x in kinds])).sum(0)
                    b += N * pr / 2 * X.any(0)
    return {"a": (a, U), "b": (b, Q)}


# ---------------------------------------------------------------- long bank: Eq. 12 programs on the facts that are true
def adjacency(s, fx):
    R = collections.defaultdict(set)
    R["reportOf"].add(("P", "S"))
    for pid, ai, ac, o, _, first in s["contrasts"]:
        R["armOf"] |= {(ai, "S"), (ac, "S")}
        R["outcomeOf"].add((pid, o))
        R["evidenceSpan"].add((pid, "P"))
        for a in (ai, ac):
            v = fx["role"][pid, a]
            if v:
                R["intArm" if v > 0 else "cmpArm"].add((pid, a))
        R["label"] |= {(pid, l) for l in ("inc", "dec", "nsd") if fx["lab"][pid, l] == 1}
        if first:
            R["firstShown"].add((pid, ai if first == "int" else ac))
    R["receives"] = {k for k, v in fx["rec"].items() if v == 1}
    R["classOf"] = {k for k, v in fx["cls"].items() if v == 1}
    adj = {}
    for r, xs in R.items():
        for x, y in xs:
            adj.setdefault((r, 1), {}).setdefault(x, set()).add(y)
            adj.setdefault((r, -1), {}).setdefault(y, set()).add(x)
    return adj


def long_bank(q):
    """One program per rule: [(name, steps, program)]; identity placements of one rule are merged."""
    out = {}
    for p in c.PROGS[q]:
        # the two branches are kept apart, so only placements of the identity inside a branch are merged ...
        name = " * ".join(" ; ".join(x for x in c.show(z).split(" ; ") if x != "id") or "id" for z in (p[:2], p[2:4], p[4:]))
        out.setdefault(name, p)
    # ... then rules whose branches are read in either order from the same path (P1f's reading: same path, same rule)
    path = {}
    for name, p in out.items():
        path.setdefault(" ; ".join(x for x in name.replace(" * ", " ; ").split(" ; ") if x != "id"), p)
    return [(n, sum(o != c.ID for o in p), p) for n, p in path.items()]


# ---------------------------------------------------------------- known answers
def planted():
    rng = np.random.default_rng(1)
    X = rng.integers(0, 2, (300, 6))
    X[:, 4] = X[:, 0]
    t = Table(X, X[:, 0], [3] * 100, ["f"] * 100, ["p"] * 100)
    assert t.errors()[[0, 4]].tolist() == [0, 0] and t.errors()[[1, 2, 3, 5]].min() > 0
    L = [2, 1, 1, 1, 2, 1]
    cov = [2, 9, 9, 9, 5, 9]
    assert hard(t.errors(), L).tolist() == [.5, 0, 0, 0, .5, 0] and hard(t.errors(), L, cov).tolist() == [0, 0, 0, 0, 1, 0]
    rows = t.loss_rows()
    assert abs(rows[2].sum() - 1) < 1e-12
    for loss in LOSSES:
        for tau in TAUS:
            q = soft(rows, prior(L, cov, 9), tau, loss)
            assert abs(q[4] / q[0] - 6 / 3) < 1e-8, "Proposition 2"  # tied rules split as the prior does
    print("planted heads ok: ties found, hard breadth step, Proposition 2 split")


def p1f():
    import panel as O
    M, S, prot, _ = F.load()
    unclear = lambda a: any(m["status"] == "ambiguous" for m in M["strings"].get(a, {"matches": []})["matches"])
    want = json.load(open(F.HERE + "/../census/results_panel/panel.json"))
    lb = long_bank("Q2")
    assert sorted(n for _, n, _ in lb) == [3, 4], lb
    lb.sort(key=lambda x: x[1])  # right, broader
    length = [n for _, n, _ in lb]
    n = worst = 0
    for name, split in (("panel", O.make_panel(S, prot, unclear)[0]), ("natural", prot)):
        roster = frozenset(k for p, (f, x) in split.items() if x == "train" for ks in S[p]["classes"].values() for k in ks)
        T = {}
        for tr in (True, False):
            X, y, z, fam, pan = [], [], [], [], []
            for p in sorted(split):
                f, side = split[p]
                if (side == "train") != tr:
                    continue
                s = S[p]
                adj = adjacency(s, B.verified(s))
                assert adj == s["adj"], p
                for q in c.queries("Q2", p, s, roster):
                    A = [c.run(g, adj, *q) for _, _, g in lb]
                    D = sorted(s["classes"])
                    X += [[d in a for a in A] for d in D]
                    y += [d in A[0] for d in D]
                    z.append(len(D)); fam.append(f); pan.append(side)
            T[tr] = Table(X, y, z, fam, pan)
        cl = {d: ks for p, (f, x) in split.items() if x == "train" and not S[p]["ambiguous"]
              for d, ks in S[p]["classes"].items() if ks}
        R = {f"arms of up to {m} drugs": designed(cl, m) for m in (2, 3, 4)}
        R["training questions"], R["held-out questions"] = T[True].breadth(), T[False].breadth()
        read = {f"on ({k}), {r}": v[k] for r, v in R.items() for k in "ab"} | {"off": (None, None)}
        err, rows = T[True].errors(), T[True].loss_rows()
        assert len(want[name]["picks"]) == len(read) == 11
        for x in want[name]["picks"]:
            cov, U = read[x["weakness"]]
            if cov is not None:
                old = [x["breadth"]["right"], x["breadth"]["broader"], x["breadth"]["roster"]]
                assert np.allclose([*cov, U], old, rtol=1e-12, atol=0), (name, x["weakness"], cov, U, old)
            assert ["right", "broader"][int(hard(err, length, cov).argmax())] == x["hard"]
            for o in x["soft"]:
                q = soft(rows, prior(length, cov, U), o["tau"], o["loss"])
                worst = max(worst, abs(q[0] - q[1] - o["margin"]))
                assert abs(q[0] - q[1] - o["margin"]) < 2e-6, (name, x["weakness"], o, q)
                n += 1
        # the short bank's designed rosters agree with P1f's closed form on the two rules they share
        names = [b[0] for b in B.BANK["Q2"]]
        i, j = names.index(B.RIGHT["Q2"]), names.index(B.CHAINS[0])
        for m in (2, 3, 4):
            s_, l_ = designed(cl, m, B.BANK["Q2"]), designed(cl, m)
            for k in "ab":
                assert np.allclose(s_[k][0][[i, j]], l_[k][0], rtol=1e-9) and s_[k][1] == l_[k][1], (m, k)
    print(f"P1f reproduced: {n} soft fits, largest margin difference {worst:.1e}; 22 hard picks; breadth of all readings")


if __name__ == "__main__":
    planted()
    for q in ("Q1", "Q2", "S1"):
        b = long_bank(q)
        print(q, len(c.PROGS[q]), "programs,", len(b), "rules")
    p1f()
