"""The disagreement count (PLAN.md sections 5, 6 and 8): weakness on against weakness off, on given fact tables.

  python3 disagree.py planted    known-answer cases only
  python3 disagree.py pilot      planted cases, then Q2 on the short bank, hard head and one soft setting, two by two
"""
import collections, gzip, json, sys, time
import numpy as np
import bank as B
import facts as F
import heads as H
from grounder import EV, HI, LABELS, LO

c = F.c
tv = lambda p: 1 if p >= HI else -1 if p <= LO else 0
SETTINGS = [("hard", None, None)] + [("soft", l, t) for l in H.LOSSES for t in H.TAUS]
KINDS = [("short", "Q2"), ("short", "Q1"), ("long", "Q2"), ("long", "Q1"), ("long", "S1")]


class ClassFacts(dict):
    """Predicted classOf: a class the model knows is false unless listed; an unknown class or unseen drug is unknown."""
    def __init__(self, xs, drugs, known):
        super().__init__(xs)
        self.drugs, self.known = drugs, known

    def __missing__(self, k):
        return -1 if k[0] in self.drugs and k[1] in self.known else 0


def articles(S, split, L):
    roster = frozenset(k for p, (f, x) in split.items() if x == "train" for ks in S[p]["classes"].values() for k in ks)
    out = {}
    for p in sorted(split):
        s = S[p]
        qs = {q: c.queries(q, p, s, roster) for q in ("Q1", "Q2", "S1")}
        lay = B.layout(s, F.text(p), L) if qs["Q2"] or qs["S1"] else {"drugs": [], "first": None}
        out[p] = {"s": s, "fam": split[p][0], "side": split[p][1], "qs": qs, "lay": lay}
    return out


def predicted(D, arts):
    """{article: three-valued facts} from the grounder's probabilities."""
    owner = {x[0]: p for p, a in arts.items() for x in a["s"]["contrasts"]}
    rec, cls, role, lab = (collections.defaultdict(dict) for _ in range(4))
    drugs, known = collections.defaultdict(set), {}
    parts = [set(u["classes"]) for u in D["log"]["classOf"]]
    for p, a, d, _, q in D["pred"]["receives"]:
        rec[p][a, d] = tv(q[1])
    for p, d, k, q in D["pred"]["classOf"]:
        drugs[p].add(d)
        assert known.setdefault(p, k) == k
        cls[p].update({(d, x): tv(v) for x, v in q.items()})
    for pid, a, _, q in D["pred"]["intArm"]:
        role[owner[pid]][pid, a] = tv(q[1])
    for pid, _, q in D["pred"]["label"]:
        lab[owner[pid]].update({(pid, l): tv(v) for l, v in zip(LABELS, q)})
    return {p: {"rec": B.Facts(rec[p], 0), "cls": ClassFacts(cls[p], drugs[p], parts[known[p]] if p in known else set()),
                "role": B.Facts(role[p], 0), "lab": B.Facts(lab[p], 0)} for p in arts}


# ---------------------------------------------------------------- tables: the facts change, questions and gold don't
def table(arts, fx, kind, q):
    X, y, z, fam, pan = [], [], [], [], []
    lb = LONG[q] if kind == "long" else None
    gold = c.QUERIES[q][3]
    for p, a in arts.items():
        s, qs = a["s"], a["qs"][q]
        if not qs:
            continue
        C = {"Q1": lambda: sorted({x[3] for x in s["contrasts"]}), "Q2": lambda: a["lay"]["drugs"],
             "S1": lambda: sorted(s["drugs"])}[q]()
        if kind == "long":
            adj = H.adjacency(s, fx[p])
            for u in qs:
                A = [c.run(g, adj, *u) for _, _, g in lb]
                X.append(np.array([[d in x for x in A] for d in C], bool))
        elif q == "Q2":
            X.append(B.fires(B.q2_table(s, fx[p], a["lay"], [k for _, k in qs]), B.BANK[q]))
        else:
            X.append(B.project(B.fires(B.q1_table(s, fx[p], qs), B.BANK[q]), s, len(qs))[0])
        for u in qs:
            g = c.run(gold, s["adj"], *u)
            assert g <= set(C), (p, u)
            y += [d in g for d in C]
            z.append(len(C)); fam.append(a["fam"]); pan.append(a["side"])
    return H.Table(np.concatenate(X), y, z, fam, pan)


LONG = {q: H.long_bank(q) for q in ("Q1", "Q2", "S1")}
LONG["Q2"].sort(key=lambda x: x[1])  # right, broader: the order designed() uses


def names_lengths(kind, q):
    b = LONG[q] if kind == "long" else B.BANK[q]
    return [x[0] for x in b], [x[1] for x in b]


def grid(kind):
    """Q1's uniform grid: role x first shown x label x asked polarity, one contrast each."""
    arts = {}
    for r in (1, 0):
        for f in (1, 0):
            for l in LABELS:
                for ask in LABELS:
                    ai, ac = ("x", "y") if r else ("y", "x")
                    s = {"contrasts": [("g", ai, ac, "o", l, "int" if f == r else "cmp")], "drugs": {"x": [], "y": []},
                         "classes": {}, "ambiguous": False}
                    s["adj"] = c.tables(s)
                    arts[f"{r}{f}{l}{ask}"] = {"s": s, "fam": "g", "side": "g", "qs": {"Q1": [("x", ask)]}, "lay": None}
    return table(arts, {p: B.verified(a["s"]) for p, a in arts.items()}, kind, "Q1").breadth()["a"]


def readings(kind, q, tr, he, classes):
    R = {}
    if q == "Q2":
        for m in (2, 3, 4):
            v = H.designed(classes, m, B.BANK["Q2"] if kind == "short" else None)
            R.update({f"({k}) arms of up to {m} drugs": v[k] for k in "ab"})
    if q == "Q1":
        R["uniform grid"] = grid(kind)
    for n, t in (("training questions", tr), ("held-out questions", he)):
        R.update({f"({k}) {n}": v for k, v in t.breadth().items()})
    return R


# ---------------------------------------------------------------- on against off
def family_mean(v, fam):
    d = collections.defaultdict(list)
    for x, f in zip(v, fam):
        d[f].append(x)
    return float(np.mean([np.mean(x) for x in d.values()]))


def score(T, w):
    s = T.X @ w
    A = s > 0.5 + 1e-9
    z = 8 * (s - 0.5)
    loss = np.add.reduceat(np.logaddexp(0, z) - T.y * z, T.start) / T.sizes
    return A, ~T.any_(A != T.y), loss


def compare(tr, he, kind, q, R, settings=SETTINGS):
    names, length = names_lengths(kind, q)
    err, rows, fam, pan = tr.errors(), tr.loss_rows(), np.array(he.fam), np.array(he.panel)
    sides = {x: pan == x for x in sorted(set(he.panel))} | {"all": np.ones(len(pan), bool)}
    out = []
    for head, loss, tau in settings:
        fit = lambda cov, U: H.hard(err, length, cov) if head == "hard" else H.soft(rows, H.prior(length, cov, U), tau, loss)
        w0 = fit(None, None)
        A0, r0, l0 = score(he, w0)
        for name, (cov, U) in R.items():
            w = fit(cov, U)
            A, r, l = score(he, w)
            d = he.any_(A != A0)
            top = lambda v: [names[i] for i in np.flatnonzero(v > v.max() - 1e-9)]
            x = {"bank": kind, "query": q, "head": head, "loss": loss, "tau": tau, "reading": name,
                 "top off": top(w0), "top on": top(w), "side": {}}
            for n, m in sides.items():
                e = d & m
                x["side"][n] = {"questions": int(m.sum()), "families": len(set(fam[m])), "differ": int(e.sum()),
                                "families differ": len(set(fam[e])), "on right": int((e & r).sum()),
                                "off right": int((e & r0).sum()), "both wrong": int((e & ~r & ~r0).sum()),
                                "exact on": int((m & r).sum()), "exact off": int((m & r0).sum()),
                                "log loss on - off": family_mean((l - l0)[m], fam[m])}
            out.append(x)
    return out


# ---------------------------------------------------------------- planted cases (PLAN.md section 8, points 2 and 3)
def planted():
    K = {"d1": ["K1"], "d2": ["K2"], "d3": ["K1"], "d4": ["K2"], "d5": ["K3"]}

    def art(name, side, x, y, first):
        s = {"contrasts": [("c" + name, "x", "y", "o", "inc", "int")], "drugs": {"x": x, "y": y}, "ambiguous": False,
             "classes": {d: K[d] for d in x + y}}
        s["adj"] = c.tables(s)
        return {"s": s, "fam": "F" + name, "side": side, "qs": {"Q2": [("S", "K1"), ("S", "K2")]},
                "lay": {"drugs": ["d1", "d2", "d3", "d4"], "first": first}}
    tr = {f"t{i}": art(f"t{i}", "train", *(["d1"], ["d2"])[::1 if i % 2 else -1], ["d1", "d2", "d3", "d4"][i % 4]) for i in range(8)}
    he = {"h1": art("h1", "new family", ["d1", "d2"], ["d2"], "d3"), "h2": art("h2", "new family", ["d1"], ["d2"], "d4")}
    vf = lambda A: {p: B.verified(a["s"], a["lay"]["drugs"], K) for p, a in A.items()}
    read = "(a) arms of up to 3 drugs"

    def n(tr, fh):
        a, b = table(tr, vf(tr), "short", "Q2"), table(he, fh, "short", "Q2")
        R = readings("short", "Q2", a, b, {d: K[d] for d in ("d1", "d2", "d5")})
        return compare(a, b, "short", "Q2", {read: R[read]}, SETTINGS[:1])[0]
    x = n(tr, vf(he))
    assert x["top off"] == [B.RIGHT["Q2"], B.CHAINS[0]] and x["top on"] == [B.CHAINS[0]], x
    v = x["side"]["all"]
    assert (v["differ"], v["families differ"], v["off right"], v["on right"]) == (2, 1, 2, 0), v
    assert n({**tr, "t9": art("t9", "train", ["d1", "d2"], ["d2"], "d1")}, vf(he))["side"]["all"]["differ"] == 0
    bad = vf(he)
    bad["h1"]["rec"]["x", "d2"] = -1  # one wrong fact splits the combination arm, and the disagreement goes away
    assert n(tr, bad)["side"]["all"]["differ"] == 0
    bad = vf(he)
    bad["h2"]["rec"]["x", "d2"] = 1  # one wrong fact makes a combination arm, and a disagreement appears
    assert n(tr, bad)["side"]["all"]["families differ"] == 2
    print("planted count ok: 2 of 2 found, 0 after a separating study, one wrong fact removes or makes a disagreement")


def setup():
    M, S, split, _ = F.load()
    arts = articles(S, split, F.lexicon(M))
    with gzip.open(EV + "/pred.json.gz", "rt") as h:
        D = json.load(h)
    classes = {d: ks for a in arts.values() if a["side"] == "train" and not a["s"]["ambiguous"]
               for d, ks in a["s"]["classes"].items() if ks}
    cls = {d: [k for k, _ in v["atc4"]] for d, v in M["drugs"].items()}
    part = lambda t: {p: a for p, a in arts.items() if (a["side"] == "train") == t}
    return arts, part(True), part(False), {"verified": {p: B.verified(a["s"], a["lay"]["drugs"], cls) for p, a in arts.items()},
                                           "predicted": predicted(D, arts)}, classes


def two_by_two(tr, he, fx, classes, kind, q, settings=SETTINGS):
    T = {(n, t): table(A, f, kind, q) for n, f in fx.items() for t, A in ((True, tr), (False, he))}
    for t in (True, False):
        a, b = T["verified", t], T["predicted", t]
        assert (a.sizes == b.sizes).all() and (a.y == b.y).all(), "questions or gold differ between conditions"
    out = {}
    for a in fx:
        for b in fx:
            x, y = T[a, True], T[b, False]
            out[f"train {a}, held-out {b}"] = {"training": {"questions": len(x.sizes), "errors": x.errors().tolist()},
                                               "rows": compare(x, y, kind, q, readings(kind, q, x, y, classes), settings)}
    return out


def pilot():
    t = time.time()
    _, tr, he, fx, classes = setup()
    print(f"setup {time.time() - t:.1f} s", flush=True)
    names, _ = names_lengths("short", "Q2")
    for cond, r in two_by_two(tr, he, fx, classes, "short", "Q2", SETTINGS[:2]).items():
        e = r["training"]["errors"]
        best = sorted(range(len(e)), key=lambda i: e[i])[:4]
        print("==", cond, "| training questions", r["training"]["questions"], "| fewest errors", [(names[i], e[i]) for i in best])
        for x in r["rows"]:
            v = x["side"]["all"]
            print(f"  {x['head']} {x['tau'] or ''} {x['reading']}: differ {v['differ']}/{v['questions']} questions, "
                  f"{v['families differ']}/{v['families']} families; on right {v['on right']}, off right {v['off right']}; "
                  f"exact on/off {v['exact on']}/{v['exact off']}; dloss {v['log loss on - off']:+.5f}; top on {x['top on'][:2]}")
    print(f"pilot done {time.time() - t:.1f} s")


if __name__ == "__main__":
    planted()
    if sys.argv[1:] == ["pilot"]:
        pilot()
