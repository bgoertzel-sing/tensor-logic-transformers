"""Designed challenge panel of amendment F32: mixed-class arms kept out of training. Offline, trains nothing.

  python3 panel.py planted     known-answer cases only
  python3 panel.py             planted cases, leak checks, count, breadth and picks -> results_panel/

Facts, split, rules, fit and held-out count are P1e's (count.py), unchanged.
"""
import collections, hashlib, itertools, json, math, os, re, sys
import numpy as np
from scipy.optimize import minimize
import count as c
from rules import ID, show

P = c.PROGS["Q2"]
RIGHT = "armOf^-1 ; receives ; classOf^-1"
BROAD = "armOf^-1 ; classOf^-1 ; receives^-1 ; receives"
RULE = [" ; ".join(x for x in show(p).split(" ; ") if x != "id") for p in P]
LEN = [sum(o != ID for o in p) for p in P]
assert set(RULE) == {RIGHT, BROAD} and {RULE[i]: LEN[i] for i in range(len(P))} == {RIGHT: 3, BROAD: 4}
NAME = {RIGHT: "right", BROAD: "broader"}
OUT = os.path.dirname(os.path.abspath(__file__)) + "/results_panel"
BAR = {"families": 120, "gold_empty": 120, "gold_single": 120, "gold_multiple": 30}


# ---------------------------------------------------------------- arms: drugs and their classes only, no rule is run
def arm_status(drugs, classes, ambiguous):
    sets = [frozenset(classes[d]) for d in sorted(set(drugs))]
    if len(sets) > 1 and len(set(sets)) > 1:
        return "mixed"
    return "unknown" if ambiguous else "not mixed"


def mixed_kind(drugs, classes):
    ks = {d: set(classes[d]) for d in drugs}
    cl = [d for d in ks if ks[d]]
    if any(not ks[a] & ks[b] for a, b in itertools.combinations(cl, 2)):
        return "two classed drugs sharing no class"
    if any(ks[a] != ks[b] for a, b in itertools.combinations(cl, 2)):
        return "classed drugs sharing some classes"
    return "classed drug + placebo" if all(d == c.PLACEBO for d in ks if not ks[d]) else "classed drug + unclassed drug"


def make_panel(S, split, unclear):
    """unclear(arm string) -> True if its name match is ambiguous. Returns the panel split, removed families, arm counts."""
    st, kinds, fam = collections.Counter(), collections.Counter(), collections.defaultdict(set)
    for p, (f, side) in split.items():
        where = "train" if side == "train" else "held out"
        for a, ds in S[p]["drugs"].items():
            x = arm_status(ds, S[p]["classes"], unclear(a))
            st[where, x] += 1
            fam[where, x].add(f)
            if x == "mixed":
                k = mixed_kind(ds, S[p]["classes"])
                kinds[where, k] += 1
                fam[where, k].add(f)
    removed = fam["train", "mixed"]
    keep = {p: v for p, v in split.items() if v[0] not in removed}
    arms = {w: {k: {"arms": n[w, k], "families": len(fam[w, k])} for n in (st, kinds) for (v, k) in sorted(n) if v == w}
            for w in ("train", "held out")}
    return keep, sorted(removed, key=lambda f: (len(f), f)), arms


# ---------------------------------------------------------------- breadth (Eq. 6 read for rules that return sets)
def breadth_questions(studies, roster):
    """studies: [(pmc, study)]. (a) returned drugs over question-drug pairs, (b) questions with a non-empty answer."""
    a, b, U, n = [0] * len(P), [0] * len(P), 0, 0
    for pmc, s in studies:
        for q in c.queries("Q2", pmc, s, roster):
            n += 1
            U += len(s["classes"])
            for i, p in enumerate(P):
                x = len(c.run(p, s["adj"], *q))
                a[i] += x
                b[i] += x > 0
    return {"a": (a, U), "b": (b, n)}


def breadth_arms(classes, top):
    """Closed form over every arm of 1..top different classed drugs, asked about each class in the arm."""
    D = len(classes)
    size = collections.Counter(k for ks in classes.values() for k in set(ks))
    right = broad = n = 0
    for m in range(1, top + 1):
        qs = sum(math.comb(D, m) - math.comb(D - s, m) for s in size.values())
        right += math.comb(D - 1, m - 1) * sum(size.values())
        broad += m * qs
        n += qs
    f = lambda r, b: [r if x == RIGHT else b for x in RULE]
    return {"a": (f(right, broad), broad), "b": (f(n, n), n)}  # the arm's own drugs are the candidates, so U = broad


def breadth_arms_run(classes, top):
    """The same by building every arm and running the rules."""
    studies = []
    for m in range(1, top + 1):
        for ds in itertools.combinations(sorted(classes), m):
            s = {"contrasts": [], "drugs": {"x": list(ds)}, "ambiguous": False, "classes": {d: classes[d] for d in ds}}
            s["adj"] = c.tables({**s, "contrasts": [("c", "x", "x", "o", "inc", "")]})
            studies.append(("x", s))
    return breadth_questions(studies, frozenset())


# ---------------------------------------------------------------- picks
def rows(train, roster):
    """Training loss table: {(answers of the programs, gold): weight}, mean over the study's drugs, then questions."""
    W, n, g = collections.Counter(), 0, RULE.index(RIGHT)
    for pmc in sorted(train):
        s = train[pmc][0]
        for q in c.queries("Q2", pmc, s, roster):
            n += 1
            A = [c.run(p, s["adj"], *q) for p in P]
            for d in s["classes"]:
                W[tuple(int(d in x) for x in A), int(d in A[g])] += 1 / len(s["classes"])
    return {k: v / n for k, v in W.items()}


def prior(cov=None, U=None):
    w = np.array([2.0 ** -l * (1 if cov is None else (1 + cov[i]) / (1 + U)) for i, l in enumerate(LEN)])
    return w / w.sum()


def soft(W, pi, tau, loss):
    X, y = np.array([k[0] for k in W], float), np.array([k[1] for k in W], float)
    w = np.array(list(W.values()))

    def f(phi):
        lq = phi - np.logaddexp.reduce(phi)
        q = np.exp(lq)
        s = X @ q
        if loss == "cross-entropy":
            z = 8 * (s - 0.5)
            L, dL = w @ (np.logaddexp(0, z) - y * z), 8 * w * (1 / (1 + np.exp(-z)) - y)
        else:
            L, dL = w @ (y - s) ** 2, -2 * w * (y - s)
        dq = X.T @ dL + tau * (lq - np.log(pi) + 1)
        return L + tau * (q @ (lq - np.log(pi))), q * (dq - q @ dq)
    best = min((minimize(f, x0, jac=True, method="BFGS", options={"gtol": 1e-10, "maxiter": 5000}) for x0 in
                (np.log(pi), np.zeros(len(P)))), key=lambda r: r.fun)
    q = np.exp(best.x - np.logaddexp.reduce(best.x))
    assert np.abs(f(best.x)[1]).max() < 1e-7, "soft head not converged"
    return q


def by_rule(q):
    return {NAME[r]: float(sum(q[i] for i in range(len(P)) if RULE[i] == r)) for r in (RIGHT, BROAD)}


def hard(err, cov=None):
    key = lambda i: (err[i], LEN[i]) + (() if cov is None else (-cov[i],))
    top = {r: min(key(i) for i in range(len(P)) if RULE[i] == r) for r in (RIGHT, BROAD)}
    if top[RIGHT] == top[BROAD]:
        return "tie", "none"
    k = next(j for j in range(3) if top[RIGHT][j] != top[BROAD][j])
    return NAME[min(top, key=top.get)], ("training errors", "steps", "breadth")[k] + f" by {abs(top[RIGHT][k] - top[BROAD][k])}"


def picks(err, W, readings):
    out = []
    pick = lambda q: "tie" if abs(q["right"] - q["broader"]) < 1e-9 else max(q, key=q.get)
    for name, cov, U in [("off", None, None)] + readings:
        h, m = hard(err, cov)
        r = {"weakness": name, "breadth": None if cov is None else
             {NAME[x]: cov[RULE.index(x)] for x in (RIGHT, BROAD)} | {"roster": U}, "hard": h, "hard_margin": m, "soft": []}
        for loss in ("cross-entropy", "squared"):
            for tau in (0.1, 1.0):
                q = by_rule(soft(W, prior(cov, U), tau, loss))
                r["soft"].append({"loss": loss, "tau": tau, "pick": pick(q), "weight": {k: round(v, 6) for k, v in q.items()},
                                  "margin": round(q["right"] - q["broader"], 6)})
        r["prior"] = {k: round(v, 6) for k, v in by_rule(prior(cov, U)).items()}
        out.append(r)
    return out


# ---------------------------------------------------------------- one training side, always against the same held-out side
def side(S, split, info):
    train = {p: (S[p], f) for p, (f, x) in split.items() if x == "train"}
    test = {p: (S[p], f, x) for p, (f, x) in split.items() if x != "train"}
    ft = c.fit("Q2", train)
    assert P[ft["gold"]] == c.QUERIES["Q2"][3] and RULE[ft["gold"]] == RIGHT
    out, dis, near = c.heldout("Q2", ft, test)
    asked = {p for p, (s, _) in train.items() if c.queries("Q2", p, s, ft["roster"])}
    gold, kq, kf = collections.Counter(), collections.Counter(), collections.defaultdict(set)
    for p in asked:
        for q in c.queries("Q2", p, train[p][0], ft["roster"]):
            n = len(c.run(P[ft["gold"]], train[p][0]["adj"], *q))
            gold["gold_" + ("empty" if not n else "single" if n == 1 else "multiple")] += 1
            if n:
                kq[q[1]] += 1
                kf[q[1]].add(train[p][1])
    fams = len({train[p][1] for p in asked})
    classes = {d: ks for s, _ in train.values() if not s["ambiguous"] for d, ks in s["classes"].items() if ks}
    tr, he = [(p, train[p][0]) for p in sorted(train)], [(p, test[p][0]) for p in sorted(test)]
    B = {"arms of up to 2 drugs": breadth_arms(classes, 2), "arms of up to 3 drugs": breadth_arms(classes, 3),
         "arms of up to 4 drugs": breadth_arms(classes, 4), "training questions": breadth_questions(tr, ft["roster"]),
         "held-out questions": breadth_questions(he, ft["roster"])}
    readings = [(f"on ({k}), {r}", *B[r][k]) for k in "ab" for r in B]
    size = {"families": fams, **{k: gold[k] for k in ("gold_empty", "gold_single", "gold_multiple")}}
    # rules differ on a held-out query, whether or not training tells them apart
    diff = collections.defaultdict(lambda: [0, set()])
    b = RULE.index(BROAD)
    for p, (s, f, x) in test.items():
        for q in c.queries("Q2", p, s, ft["roster"]):
            if c.run(P[b], s["adj"], *q) != c.run(P[ft["gold"]], s["adj"], *q):
                diff[x][0] += 1
                diff[x][1].add(f)
    return {"train_families": len({f for _, f in train.values()}), "train_articles": len(train),
            "class_question": {**size, "articles": len(asked), "queries": ft["queries"]},
            "too_thin": any(size[k] < BAR[k] for k in BAR), "roster": len(ft["roster"]), "classed_drugs": len(classes),
            "per_class": {k: [kq[k], len(kf[k])] for k in sorted(kq)},
            "errors": {show(P[i]): {"rule": NAME[RULE[i]], "steps": LEN[i], "inexact": ft["err"][i],
                                    "families": ft["sep"][i]} for i in range(len(P))},
            "tie": len(ft["eq"]) == len(P), "heldout": out,
            "rules_differ": {x: {"queries": n, "families": len(fs)} for x, (n, fs) in sorted(diff.items())},
            "picks": picks(ft["err"], rows(train, ft["roster"]), readings)}, dis, ft, classes


# ---------------------------------------------------------------- leak checks on the final split
def leaks(S, split, prot, info, roster):
    ids, recs, linked = c.load("ids")["map"], c.load("pubmed_records"), c.load("linked_pubmed_uncapped")
    own, link, fams, pairs = ({True: set(), False: set()} for _ in range(4))
    for p, (f, x) in split.items():
        t = x == "train"
        pm = ids[p]["pmid"]
        regs = c.registry_ids(recs[pm])
        fams[t].add(f)
        own[t] |= {"family " + f, "pmid " + pm, "pmc " + p} | {"registry " + r for r in regs}
        own[t] |= {"doi " + str(ids[p]["doi"]).lower()} if ids[p].get("doi") else set()
        link[t] |= {"pmid " + str(y) for r in regs for y in linked.get(r, ())}
        pairs[t] |= c.pairs_of(S[p], True)
    assert not fams[True] & fams[False] and not (own[True] | link[True]) & (own[False] | link[False]), "L1"
    assert not own[True] & link[False] and not own[False] & link[True], "L2"
    trained = {k for p, (f, x) in split.items() if x == "train" for ks in S[p]["classes"].values() for k in ks}
    assert roster == trained and info["class_held_out"] not in roster, "L3"
    every = set().union(*(c.pairs_of(S[p], True) for p in prot))
    held = sorted(every, key=lambda x: c.sha(c.SEED + "|" + x))[:info["pairs_held_out"]]
    assert len(every) == info["distinct_pairs"] and not pairs[True] & set(held), "L9"
    assert all(split[p][1] == "unseen drug pair" for p in split if c.pairs_of(S[p], True) & set(held)), "L9"
    # L4: opaque letter-only ids per family, then a scan of the serialized graphs; the rules must answer the same on them
    owner, tokens, vocab = {}, 0, {r for p in split for r, d in S[p]["adj"]}
    for p, (f, x) in split.items():
        def code(kind, e):
            h = hashlib.sha256(f"{c.SEED}|opaque|{f}|{kind}|{p if kind != 'drug' and kind != 'class' else ''}|{e}".encode()).hexdigest()
            o = "".join(chr(97 + int(ch, 16)) for ch in h[:20])
            assert owner.setdefault(o, (f, kind, e, p if kind not in ("drug", "class") else "")) == (
                f, kind, e, p if kind not in ("drug", "class") else ""), "L4: one id, two entities"
            return o
        s = S[p]
        facts = [["armOf", code("arm", a), code("study", "S")] for a in s["drugs"]]
        facts += [["receives", code("arm", a), code("drug", d)] for a, ds in s["drugs"].items() for d in ds]
        facts += [["classOf", code("drug", d), code("class", k)] for d, ks in s["classes"].items() for k in ks]
        text = json.dumps(sorted(facts))
        assert not re.search(r"\d", text) and all(r in vocab and re.fullmatch("[a-p]{20}", u) and re.fullmatch("[a-p]{20}", v)
                                                  for r, u, v in json.loads(text)), "L4: surface string"
        tokens += 2 * len(facts)
        adj = {}
        for r, u, v in json.loads(text):
            adj.setdefault((r, 1), {}).setdefault(u, set()).add(v)
            adj.setdefault((r, -1), {}).setdefault(v, set()).add(u)
        for _, k in c.queries("Q2", p, s, roster):
            for g in P:
                assert c.run(g, adj, code("study", "S"), code("class", k)) == {code("drug", d) for d in c.run(g, s["adj"], "S", k)}, "L4"
    swap = lambda x: "|".join(reversed(x.split("|")))
    return {"L1": "pass", "L2": "pass", "L3": "pass", "L4": f"pass, {len(owner)} ids, {tokens} tokens scanned", "L9": "pass",
            "roster_sha256": c.sha("\n".join(sorted(roster))),
            "reported_only": {"held-out pairs that occur with the arms swapped in training": len({swap(x) for x in held} & pairs[True])}}


# ---------------------------------------------------------------- known answers, through the same functions
def planted():
    c.planted()
    K = {"d1": ["K1"], "d2": ["K2"], "d3": ["K3"], "e1": ["K1"], "u": [], c.PLACEBO: [], "m": ["K1", "K2"]}
    for ds, amb, want in ((["d1"], 0, "not mixed"), (["d1", "d2"], 0, "mixed"), (["d1", "e1"], 0, "not mixed"),
                          (["d1", c.PLACEBO], 0, "mixed"), ([c.PLACEBO], 0, "not mixed"), (["d1", "u"], 0, "mixed"),
                          (["u", c.PLACEBO], 0, "not mixed"), (["m"], 0, "not mixed"), (["m", "d1"], 0, "mixed"),
                          (["d1"], 1, "unknown"), (["d1", "d2"], 1, "mixed"), ([], 0, "not mixed")):
        assert arm_status(ds, K, amb) == want, (ds, amb)

    def st(x, y):
        s = {"contrasts": [("c", "x", "y", "o", "inc", "int")], "drugs": {"x": x, "y": y}, "ambiguous": False,
             "classes": {d: K[d] for d in x + y}}
        return {**s, "adj": c.tables(s)}
    S = {f"t{i}": st(["d1"], ["d2"]) for i in range(5)} | {"t8": st(["d3"], ["u"]), "t9": st(["d1", "d2"], ["d2"]),
                                                          "h1": st(["d1", "d2"], ["d2"]), "h2": st(["d1"], ["d2"])}
    split = {p: ("F" + p, "train" if p[0] == "t" else "new family") for p in S}
    keep, removed, arms = make_panel(S, split, lambda a: False)
    assert removed == ["Ft9"] and set(split) - set(keep) == {"t9"} and arms["held out"]["mixed"] == {"arms": 1, "families": 1}
    r, dis, _, cl = side(S, keep, {})
    n, _, _, _ = side(S, split, {})
    assert r["tie"] and not n["tie"] and len(dis) == 2 and r["heldout"]["new family"]["families_disagree"] == 1
    assert n["heldout"]["new family"]["disagree"] == 0 and n["rules_differ"] == r["rules_differ"]
    # three drugs, one class each: up to 2 drugs 9 against 15; up to 3 drugs 12 against 24
    b, g = RULE.index(BROAD), RULE.index(RIGHT)
    for top, want in ((2, (9, 15)), (3, (12, 24))):
        a = breadth_arms(cl, top)["a"][0]
        assert (a[g], a[b]) == want, (a, want)
    mess = {"a": ["K1", "K2"], "b": ["K2"], "d": ["K2", "K3", "K4"], "e": ["K4"], "f": ["K5"], "g": ["K1"]}
    for top in (1, 2, 3, 4):
        assert breadth_arms(mess, top) == breadth_arms_run(mess, top), top
    # weakness must be able to choose the broader rule: tie in training and breadth 1 + 2 against 1 + 8 gives 6 : 9
    W = {((1, 1, 1, 1), 1): 0.5, ((0, 0, 0, 0), 0): 0.5}
    cov = [2 if x == RIGHT else 8 for x in RULE]
    x = picks([0] * 4, W, [("on", cov, 8)])
    assert (x[0]["hard"], x[1]["hard"]) == ("right", "right") and all(s["pick"] == "right" for s in x[0]["soft"])
    assert all(s["pick"] == "broader" and abs(s["weight"]["broader"] - 0.6) < 1e-6 for s in x[1]["soft"]), x[1]
    assert abs(x[0]["soft"][0]["weight"]["right"] - 2 / 3) < 1e-6
    print("planted panel ok: 1 family removed, tie found, 2 of 2 disagreements, breadth by formula = by running, "
          "a broader pick is detected when breadth is large enough")


def main():
    planted()
    M = json.load(open(c.EV + "/mapping.json"))
    S = c.studies(M)
    prot, info = c.protocol_split(S)
    unclear = lambda a: any(m["status"] == "ambiguous" for m in M["strings"].get(a, {"matches": []})["matches"])
    os.makedirs(OUT, exist_ok=True)
    keep, removed, arms = make_panel(S, prot, unclear)
    text = "".join(f + "\n" for f in removed)
    open(OUT + "/removed_families.txt", "w").write(text)
    assert {p for p in prot if prot[p][1] != "train"} == {p for p in keep if keep[p][1] != "train"}, "test side changed"
    assert not {f for f, _ in keep.values()} & set(removed), "removed family still used"
    panel, dis, ft, classes = side(S, keep, info)
    natural, dis_n, ft_n, _ = side(S, prot, info)
    lk = {"panel": leaks(S, keep, prot, info, ft["roster"]), "natural": leaks(S, prot, prot, info, ft_n["roster"])}
    assert breadth_arms(classes, 2) == breadth_arms_run(classes, 2), "breadth formula"
    old = json.load(open(os.path.dirname(OUT) + "/results/count.json"))["protocol"]["queries"]["Q2"]
    assert natural["heldout"] == old["heldout"] and natural["class_question"]["queries"] == old["train_queries"], "P1e not reproduced"
    R = {"split": info, "arms": arms, "removed": {"families": len(removed), "sha256": c.sha(text)}, "bar": BAR,
         "panel": panel, "natural": natural, "leaks": lk}
    json.dump(R, open(OUT + "/panel.json", "w"), indent=1, sort_keys=True)
    order = sorted({d["family"] for d in dis}, key=lambda f: c.sha("tlt-p1f-handcheck|" + f))
    json.dump({"families_in_order": order, "queries": dis}, open(OUT + "/disagreements.json", "w"), indent=1, sort_keys=True)
    print("P1e's natural count comes back; leak checks", lk["panel"])
    print("arms", json.dumps(arms, indent=1))
    print("removed families", len(removed), c.sha(text)[:12])
    for n in ("panel", "natural"):
        r = R[n]
        print("==", n, {k: r[k] for k in ("train_families", "class_question", "too_thin", "roster", "classed_drugs", "tie")})
        print("  errors", r["errors"]); print("  heldout", r["heldout"]); print("  rules differ", r["rules_differ"])
        for x in r["picks"]:
            print("  ", x["weakness"], "| breadth", x["breadth"], "| hard", x["hard"], x["hard_margin"], "| soft",
                  [(s["loss"][:2], s["tau"], s["pick"], s["margin"]) for s in x["soft"]])


if __name__ == "__main__":
    planted() if sys.argv[1:] == ["planted"] else main()
