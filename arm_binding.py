#!/usr/bin/env python3
"""P1d arm binding (protocol B2): folds, predicted values and scoring.

  python3 arm_binding.py folds   --list LIST.json --list-sha256 HEX --out DIR
  python3 arm_binding.py predict --out DIR
  python3 arm_binding.py score   --list LIST.json --list-sha256 HEX --out DIR

`score` refuses to run unless the list, folds, predicted values and this file are committed and unchanged. With
--made-up every family id must start with "madeup" and the commit check is skipped; without it every id must be a
PMID. So a real family can't be scored through the made-up path.

LIST.json: {"families": [{"family", "nct", "arms": [{"label", "interventions", ...}, {...}]}]}, arms in registry order.
The original display order is the registry order. A regimen is the set of an arm's intervention names (rules, M4) and
is one node of the graph.
"""
import argparse
import hashlib
import json
import math
import os
import random
import re
import string
import subprocess
from fractions import Fraction

import numpy as np

from tlt.readout import calibrate
from tlt_export.exporter import Facts, run_program

SEED = hashlib.sha256(b"tlt-p1-split-2026-12-28").hexdigest()
N_FOLDS = 3
TOL, IMPL_TOL, MIN_AGREE = 0.0005, 0.01, 0.99
PRESENTATIONS = ("original", "reversed", "renamed")
ID_RE = re.compile(r"^[a-z]{10}$")
RELATIONS = ("queried", "shownFirst", "shownSecond", "armOf", "otherArm", "receives")

# Anchors: a2 is always the trial t; a1 is the query node q, except in U, which has no premise about q (a1 = a2 = t).
# Length = number of distinct premises (checked by premises()).
BANK = {
    "J": {"a1": "q", "ops": ("queried", "id", "armOf^-1", "id", "receives"), "length": 3},
    "F": {"a1": "q", "ops": ("shownFirst", "id", "armOf^-1", "id", "receives"), "length": 3},
    "S": {"a1": "q", "ops": ("shownSecond", "id", "armOf^-1", "id", "receives"), "length": 3},
    "O": {"a1": "q", "ops": ("queried", "otherArm", "armOf^-1", "id", "receives"), "length": 4},
    "U": {"a1": "t", "ops": ("armOf^-1", "id", "armOf^-1", "id", "receives"), "length": 2},
    "N": {"a1": "q", "ops": ("id", "id", "id", "id", "receives"), "length": 1},
}
PRIORS = ("length", "invariance", "wrong_symmetry")


def premises(p):
    lits = set()
    for anchor, ops in ((p["a1"], p["ops"][:2]), ("t", p["ops"][2:4])):
        path = tuple(o for o in ops if o != "id")
        lits.update((anchor, path[:i + 1]) for i in range(len(path)))
    return len(lits) + (p["ops"][4] != "id")


assert all(premises(p) == p["length"] for p in BANK.values())


# ------------------------------------------------------------------ families and folds
def sha_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_list(path, want_sha, made_up):
    if sha_file(path) != want_sha:
        raise ValueError("family list does not have the stated checksum")
    fams = json.load(open(path, encoding="utf-8"))["families"]
    check_families(fams, made_up)
    return fams


def regimen(arm):
    return frozenset(" ".join(i.lower().split()) for i in arm["interventions"])


def check_families(fams, made_up):
    ids = [f["family"] for f in fams]
    if len(set(ids)) != len(ids) or len({f["nct"] for f in fams}) != len(fams):
        raise ValueError("a family or trial occurs twice")
    for f in fams:
        if not (f["family"].startswith("madeup") if made_up else f["family"].isdigit()):
            raise ValueError("family id %r does not fit this mode" % f["family"])
        if len(f["arms"]) != 2:
            raise ValueError("%s: not two arms" % f["family"])
        a, b = f["arms"]
        if " ".join(a["label"].lower().split()) == " ".join(b["label"].lower().split()):
            raise ValueError("%s: arms not distinct" % f["family"])
        if not regimen(a) or not regimen(b) or regimen(a) == regimen(b):
            raise ValueError("%s: regimens empty or not distinct" % f["family"])


def fold_of(family):
    return int(hashlib.sha256((SEED + "|" + family).encode()).hexdigest(), 16) % N_FOLDS


def make_folds(fams):
    folds = {f["family"]: fold_of(f["family"]) for f in fams}
    if set(folds.values()) != set(range(N_FOLDS)):
        raise ValueError("an empty fold")
    return folds


# ------------------------------------------------------------------ presentations
def draw_ids(family, naming):
    rng = random.Random(hashlib.sha256("|".join((SEED, "ids", family, naming)).encode()).hexdigest())
    names = ("t", "a0", "a1", "x0", "x1", "q0", "q1")
    ids = []
    while len(ids) < len(names):
        s = "".join(rng.choice(string.ascii_lowercase) for _ in range(10))
        if s not in ids:
            ids.append(s)
    return dict(zip(names, ids))


def present(fam, presentation, arm):
    """Model input for one query about registry arm `arm`, plus the role -> id map (never given to a program)."""
    ids = draw_ids(fam["family"], "renamed" if presentation == "renamed" else "original")
    first = 1 if presentation == "reversed" else 0
    q = ids["q%d" % arm]
    facts = [("queried", q, ids["a%d" % arm]),
             ("shownFirst", q, ids["a%d" % first]), ("shownSecond", q, ids["a%d" % (1 - first)]),
             ("otherArm", ids["a0"], ids["a1"]), ("otherArm", ids["a1"], ids["a0"])]
    for i in (0, 1):
        facts += [("armOf", ids["a%d" % i], ids["t"]), ("receives", ids["a%d" % i], ids["x%d" % i])]
    ents = {ids["t"]: "Trial", q: "Query", ids["a0"]: "Arm", ids["a1"]: "Arm", ids["x0"]: "Regimen", ids["x1"]: "Regimen"}
    g = {"entities": ents, "facts": sorted(facts), "q": q, "t": ids["t"]}
    return g, ids


def gold(fam, ids, arm):
    """Gold answer from the source record: the regimen node whose intervention set is the queried arm's."""
    want = regimen(fam["arms"][arm])
    return frozenset(ids["x%d" % i] for i in (0, 1) if regimen(fam["arms"][i]) == want)


def check_inputs(fams):
    """L4: only opaque ids and schema words reach a program, and no id names entities of two families."""
    owner = {}
    for f in fams:
        for pres in PRESENTATIONS:
            for arm in (0, 1):
                g, _ = present(f, pres, arm)
                for r, s, o in g["facts"]:
                    if r not in RELATIONS:
                        raise ValueError("L4: relation %r" % r)
                    for e in (s, o):
                        if not ID_RE.match(e) or owner.setdefault(e, f["family"]) != f["family"]:
                            raise ValueError("L4: id %r" % e)
        a, b = (set(draw_ids(f["family"], n).values()) for n in ("original", "renamed"))
        if a & b:
            raise ValueError("L4: renaming kept an id in %s" % f["family"])
    return len(owner)


# ------------------------------------------------------------------ running programs, two independent ways
def anchors(p, g):
    return (g["q"] if p["a1"] == "q" else g["t"]), g["t"]


def answer_matrix(p, g):
    """Eq. 12 with one-hot slots: score = (e_a1 M1 M2 * e_a2 M3 M4) M5; answers = regimens with score > 0."""
    ids = sorted(g["entities"])
    ix = {e: i for i, e in enumerate(ids)}
    M = {"id": np.eye(len(ids))}
    for r in RELATIONS:
        m = np.zeros((len(ids), len(ids)))
        for r2, s, o in g["facts"]:
            if r2 == r:
                m[ix[s], ix[o]] = 1.0
        M[r], M[r + "^-1"] = m, m.T
    a1, a2 = anchors(p, g)
    e = np.eye(len(ids))
    o = p["ops"]
    s = ((e[ix[a1]] @ M[o[0]] @ M[o[1]]) * (e[ix[a2]] @ M[o[2]] @ M[o[3]])) @ M[o[4]]
    return frozenset(c for c in ids if g["entities"][c] == "Regimen" and s[ix[c]] > 0)


def answer_export(p, g):
    """The same program through the standalone Boolean exporter: {answer: witness path}."""
    a1, a2 = anchors(p, g)
    return run_program(p["ops"], Facts(g["facts"]), g["entities"], a1, a2, "Regimen")


def witness_ok(path, g):
    facts = {tuple(f) for f in g["facts"]}
    for op, x, y in path:
        if not (x == y if op == "id" else (op[:-3], y, x) in facts if op.endswith("^-1") else (op, x, y) in facts):
            return False
    return True


# ------------------------------------------------------------------ priors, posterior, predicted values
def roles(ans, ids):
    back = {v: k for k, v in ids.items()}
    return frozenset(back[a] for a in ans)


def violations(train):
    """Declared invariances broken on at least one unlabeled edited training presentation (B2.3)."""
    out = {g: {"reorder": 0, "rename": 0, "queried_arm": 0} for g in BANK}
    for f in train:
        base, ids = present(f, "original", 0)
        edits = {"reorder": present(f, "reversed", 0), "rename": present(f, "renamed", 0),
                 "queried_arm": present(f, "original", 1)}
        for g, p in BANK.items():
            want = roles(answer_matrix(p, base), ids)
            for name, (eg, eids) in edits.items():
                if roles(answer_matrix(p, eg), eids) != want:
                    out[g][name] = 1
    return out


def prior(kind, viol):
    v = {g: 0 if kind == "length" else viol[g]["reorder"] + viol[g]["rename"] if kind == "invariance"
         else viol[g]["queried_arm"] for g in BANK}
    w = {g: Fraction(1, 2 ** (BANK[g]["length"] + 2 * v[g])) for g in BANK}
    z = sum(w.values())
    return {g: x / z for g, x in w.items()}


def survivors(train):
    """Programs that reproduce every training label: one query per family, about the first-displayed arm (B2.4)."""
    out = []
    for g, p in BANK.items():
        if all(answer_matrix(p, gr) == gold(f, ids, 0) for f in train for gr, ids in [present(f, "original", 0)]):
            out.append(g)
    return out


def posterior(pi, alive):
    z = sum(pi[g] for g in alive)
    if not z:
        raise ValueError("no program fits the training labels")
    return {g: (pi[g] / z if g in alive else Fraction(0)) for g in BANK}


def predicted():
    """Eq. 13 from the declared lengths and violation counts alone; reads no family."""
    out = {}
    for kind, vj, vf in (("length", 0, 0), ("invariance", 0, 1), ("wrong_symmetry", 1, 0)):
        j, f = (Fraction(1, 2 ** (3 + 2 * v)) for v in (vj, vf))
        pj = j / (j + f)
        out[kind] = {"P_J": float(pj), "mean_log_loss": round(-0.5 * math.log(pj), 4)}
    return {"predicted": out, "tolerance": TOL, "implementation_failure_above": IMPL_TOL,
            "min_agreement": MIN_AGREE, "gated": ["length", "invariance"], "source": "protocol B2.5, B2.7"}


# ------------------------------------------------------------------ scoring
def candidate_scores(post, g):
    s = {c: Fraction(0) for c, t in g["entities"].items() if t == "Regimen"}
    ans = {}
    for name, p in BANK.items():
        ans[name] = answer_matrix(p, g)
        for c in ans[name]:
            s[c] += post[name]
    return s, ans


def evaluate(post, train, held):
    cal = []
    for f in train:
        g, ids = present(f, "original", 0)
        s, _ = candidate_scores(post, g)
        cal.append(({c: float(v) for c, v in s.items()}, set(gold(f, ids, 0))))
    tau, tau_info = calibrate(cal)
    top = max(post.values())
    best = [g for g in BANK if post[g] == top]
    export = best[0] if len(best) == 1 else None
    rows = []
    for f in held:
        for pres in PRESENTATIONS:
            for arm in (0, 1):
                g, ids = present(f, pres, arm)
                y = gold(f, ids, arm)
                s, ans = candidate_scores(post, g)
                pc = float(sum(post[n] for n in BANK if ans[n] == y))
                head = frozenset(c for c, v in s.items() if float(v) > tau)
                r = {"family": f["family"], "presentation": pres, "arm": arm, "p_correct": pc,
                     "log_loss": -math.log(max(pc, 1e-300)), "J_F_differ": ans["J"] != ans["F"], "head_exact": head == y,
                     "candidate_log_loss": sum(-math.log(max(float(v if c in y else 1 - v), 1e-300))
                                               for c, v in s.items()) / len(s)}
                if export:
                    e = answer_export(BANK[export], g)
                    r.update(export_exact=frozenset(e) == y, agree=frozenset(e) == head,
                             witness_ok=bool(e) and all(witness_ok(w, g) for w in e.values()))
                rows.append(r)
    return rows, {"tau": tau, "tau_rule": tau_info["rule"], "export": export or "tie"}


def mean(x):
    x = list(x)
    return sum(x) / len(x)


def family_means(rows, key):
    d = {}
    for r in rows:
        d.setdefault(r["family"], []).append(float(r[key]))
    return [mean(v) for _, v in sorted(d.items())]


def bootstrap(vals, n=2000, seed=0):
    v = np.array(vals)
    m = v[np.random.default_rng(seed).integers(0, len(v), (n, len(v)))].mean(1)
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def summarize(rows, info):
    ll = family_means(rows, "log_loss")
    out = dict(info, queries=len(rows), families=len(ll), mean_log_loss=mean(ll), mean_log_loss_ci95=bootstrap(ll),
               candidate_log_loss=mean(family_means(rows, "candidate_log_loss")),
               J_F_differ=sum(r["J_F_differ"] for r in rows), head_exact=mean(r["head_exact"] for r in rows),
               p_correct_first_arm_after_reversal=mean(
                   r["p_correct"] for r in rows if r["presentation"] == "reversed" and r["arm"] == 0))
    if info["export"] != "tie":
        for k in ("export_exact", "agree", "witness_ok"):
            out[k] = mean(r[k] for r in rows)
        out["export_exact_by_presentation"] = {
            p: mean(r["export_exact"] for r in rows if r["presentation"] == p) for p in PRESENTATIONS}
    return out


def split(fams, folds, k):
    train = [f for f in fams if folds[f["family"]] != k]
    held = [f for f in fams if folds[f["family"]] == k]
    if {f["family"] for f in train} & {f["family"] for f in held} or {f["nct"] for f in train} & {f["nct"] for f in held}:
        raise ValueError("L1: a family or trial on both sides of the split")
    return train, held


def score(fams, folds, pred, secondary=True):
    res = {"ids_checked": check_inputs(fams), "folds": {}}
    agree, ok = [], True
    for k in range(N_FOLDS):
        train, held = split(fams, folds, k)
        viol, alive = violations(train), survivors(train)
        r = {"train_families": len(train), "heldout_families": len(held), "violations": viol, "survivors": alive,
             "primary": {}}
        for kind in PRIORS:
            post = posterior(prior(kind, viol), alive)
            rows, info = evaluate(post, train, held)
            s = summarize(rows, info)
            dev = abs(s["mean_log_loss"] - pred["predicted"][kind]["mean_log_loss"])
            s.update(posterior={g: str(p) for g, p in post.items()}, deviation=dev, within_tolerance=dev <= pred["tolerance"],
                     implementation_failure=dev > pred["implementation_failure_above"])
            if kind in pred["gated"]:
                ok &= s["within_tolerance"]
            if kind == "invariance":
                ok &= info["export"] == "J" and all(x["export_exact"] for x in rows)
                agree += [x.get("agree", False) for x in rows]
            r["primary"][kind] = s
        if secondary:
            r["secondary"] = {kind: [train_head(prior(kind, viol), train, held, s) for s in (0, 1, 2)]
                              for kind in ("length", "invariance")}
        res["folds"][str(k)] = r
    res["agreement"] = mean(agree)
    res["pass"] = bool(ok and res["agreement"] >= pred["min_agreement"])
    return res


# ------------------------------------------------------------------ secondary: Eq. 12 slots with the Eq. 7 KL term
def train_head(pi, train, held, seed, steps=2000):
    """Slot logits theta[5, ops] and an anchor logit give each bank program the weight q(g), the product of its slot
    weights normalized over the bank. Objective, tau = 1: E_q[L] + KL(q || prior), where L(g) is the summed training
    loss of g (per-candidate BCE on sigmoid(8 (s - 0.5)), as in F3). Inits 10s, 10s+1, 10s+2, lowest objective kept.
    Adam (lr 0.05, 2,000 steps) is followed by L-BFGS to convergence; both J shares are reported."""
    import torch
    names = list(BANK)
    ops = sorted({o for p in BANK.values() for o in p["ops"]})
    idx = torch.tensor([[ops.index(o) for o in BANK[g]["ops"]] for g in names])
    anc = torch.tensor([0 if BANK[g]["a1"] == "q" else 1 for g in names])
    lp = torch.tensor([math.log(pi[g]) for g in names], dtype=torch.float64)
    L = torch.zeros(len(names), dtype=torch.float64)
    for f in train:
        gr, ids = present(f, "original", 0)
        y = gold(f, ids, 0)
        for i, g in enumerate(names):
            a = answer_matrix(BANK[g], gr)
            L[i] += sum(math.log1p(math.exp(4.0 if (c in a) != (c in y) else -4.0))
                        for c, t in gr["entities"].items() if t == "Regimen")

    def logq(w):
        th = w[:-2].view(5, len(ops))
        return torch.log_softmax(sum(th[k][idx[:, k]] for k in range(5)) + w[-2:][anc], 0)

    def objective(w):
        q = logq(w)
        return (q.exp() * (L + q - lp)).sum()

    share = lambda w: float(torch.sigmoid(logq(w)[names.index("J")] - logq(w)[names.index("F")]))
    best = None
    for init in range(10 * seed, 10 * seed + 3):
        gen = torch.Generator().manual_seed(init)
        w = torch.randn(5 * len(ops) + 2, generator=gen, dtype=torch.float64).requires_grad_(True)
        opt = torch.optim.Adam([w], lr=0.05)
        for _ in range(steps):
            opt.zero_grad()
            objective(w).backward()
            opt.step()
        after_adam = share(w.detach())
        opt = torch.optim.LBFGS([w], max_iter=2000, tolerance_grad=1e-10, tolerance_change=1e-16, line_search_fn="strong_wolfe")

        def closure():
            opt.zero_grad()
            v = objective(w)
            v.backward()
            return v
        opt.step(closure)
        obj = float(closure().detach())
        rec = (obj, init, w.detach().clone(), after_adam, float(w.grad.abs().max()))
        if best is None or obj < best[0]:
            best = rec
    obj, init, w, after_adam, grad = best
    q = {g: Fraction(float(v)) for g, v in zip(names, logq(w).exp())}
    rows, info = evaluate(q, train, held)
    s = summarize(rows, info)
    return {"seed": seed, "kept_init": init, "objective": obj, "optimum": float(-torch.logsumexp(lp - L, 0)),
            "max_grad": grad, "J_share_after_adam": after_adam, "J_share": share(w),
            "prior_J_share": float(pi["J"] / (pi["J"] + pi["F"])), "mean_log_loss": s["mean_log_loss"],
            "map_program": max(q, key=q.get), "head_exact": s["head_exact"]}


# ------------------------------------------------------------------ command line
def write_json(path, obj):
    if os.path.exists(path):
        raise SystemExit("refusing to overwrite " + path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
    print(sha_file(path), path)


def require_committed(paths):
    here = os.path.dirname(os.path.abspath(__file__))
    for p in paths:
        p = os.path.abspath(p)
        for cmd in (["ls-files", "--error-unmatch", p], ["diff", "--quiet", "HEAD", "--", p]):
            if subprocess.run(["git", "-C", here] + cmd, capture_output=True).returncode:
                raise SystemExit("not committed, or changed since the commit: " + p)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=("folds", "predict", "score"))
    ap.add_argument("--list")
    ap.add_argument("--list-sha256")
    ap.add_argument("--out", required=True)
    ap.add_argument("--made-up", action="store_true")
    a = ap.parse_args(argv)
    fp, pp = os.path.join(a.out, "arm_folds.json"), os.path.join(a.out, "arm_predicted.json")
    if a.stage == "predict":
        return write_json(pp, predicted())
    if not a.made_up:
        require_committed([a.list, __file__] + ([fp, pp] if a.stage == "score" else []))
    fams = load_list(a.list, a.list_sha256, a.made_up)
    folds = make_folds(fams)
    if a.stage == "folds":
        return write_json(fp, {"list_sha256": a.list_sha256, "seed_sha256": SEED, "folds": folds,
                               "sizes": [list(folds.values()).count(k) for k in range(N_FOLDS)]})
    saved = json.load(open(fp))
    if saved["folds"] != folds or saved["list_sha256"] != a.list_sha256:
        raise SystemExit("folds file does not belong to this list")
    res = score(fams, folds, json.load(open(pp)))
    res["made_up"] = a.made_up
    res["inputs"] = {os.path.basename(p): sha_file(p) for p in (a.list, fp, pp, __file__)}
    write_json(os.path.join(a.out, "arm_scores.json"), res)
    print("PASS" if res["pass"] else "FAIL")


if __name__ == "__main__":
    main()
