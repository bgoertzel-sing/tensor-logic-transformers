"""Stand-in grounder (PLAN.md section 3): logistic regression on TF-IDF, CPU only. Writes probabilities, no rule is run.

  python3 grounder.py planted    known-answer cases only
  python3 grounder.py pilot      one out-of-fold part of every relation, printed, nothing written
  python3 grounder.py boot N     the same with the fit families resampled (seed N) -> pred_bootN.json.gz
  python3 grounder.py            all relations, out-of-fold for training families -> <P2A_EVIDENCE>/pred.json.gz

Settings are fixed, not tuned: C = 10, terms seen in at least 2 items, 5 folds. intArm and cmpArm have exactly opposite
labels on a prompt's two arms, so one model serves both (cmpArm = 1 - intArm). The label model sees which string is the
prompt's intervention, as Evidence Inference's own task does; the arm-role model doesn't.
"""
import collections, gzip, hashlib, json, os, re, sys, time
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import facts as F

EV = os.environ.get("P2A_EVIDENCE", "/srv/hive-evidence/t-2026-12-30-tlt-p2a-gate2-proposal")
K, HI, LO = 5, 2 / 3, 1 / 3
LABELS = ["inc", "dec", "nsd"]
fold = lambda f: int(hashlib.sha256(f"tlt-p2a-oof-2026-12-30|{f}".encode()).hexdigest(), 16) % K
PV = re.compile(r"\bp\s*(?:-?\s*value)?\s*([<>=≤≥])\s*0?[.·](\d+)")


def pval(m):
    v = float("0." + m.group(2))
    return " psig " if v < 0.05 or (v == 0.05 and m.group(1) in "<≤") else " pnotsig "


def clean(t):
    return re.sub(r"\d+(?:[.·,]\d+)*", " 0 ", PV.sub(pval, t.lower()))


def sentences(t):
    return [x for x in (F.toks(clean(s)) for s in re.split(r"(?<=[.;?!])\s+(?=[A-Z(])|\n+", t)) if len(x) > 3]


# ---------------------------------------------------------------- items: (family, words, cues, target), text in, no rule
def drug_items(pmc, s, text, L):
    """receives: one item per arm x named drug. classOf: one row per named drug."""
    tk = F.toks(text)
    ms = F.mentions(tk, L)
    at = collections.defaultdict(list)
    masked = list(tk)
    for i, j, d in ms:
        at[d].append((i, j))
        masked[i:j] = ["otherdrug"] * (j - i)
    arms = {a: {d for *_, d in F.mentions(F.toks(a), L)} for a in s["drugs"]}
    named = sorted(set(at).union(*arms.values()))
    win = {}
    for d in named:
        win[d] = [masked[max(0, i - 8):i] + ["thisdrug"] + masked[j:j + 8] for i, j in at[d][:6]]
    rec, cls = [], []
    for a in sorted(arms):
        ta = F.toks(clean(a))
        sa = set(ta)
        for d in named:
            near = [w for x in win[d] for w in x]
            cues = {"in arm": d in arms[a], "drugs in arm": min(len(arms[a]), 4), "in another arm":
                    any(d in x for b, x in arms.items() if b != a), "mentions": np.log1p(len(at[d])),
                    "arm words near": len(sa & set(near)) / max(1, len(sa)), "first in arm x in arm":
                    d in arms[a] and a.startswith(tuple(" ".join(tk[i:j]) for i, j in at[d][:1]) or ("\0",))}
            words = ["n_" + w for w in near] + [("a_" if d in arms[a] else "b_") + w for w in ta]
            rec.append(((pmc, a, d), " ".join(words), cues))
    names = {d: n for xs in L.values() for n, d in xs}
    for d in named:
        nm = "^" + " ".join(names[d]) + "$"
        grams = ["g_" + nm[i:i + n].replace(" ", "_") for n in (3, 4, 5) for i in range(len(nm) - n + 1)]
        cls.append(((pmc, d), " ".join(["name_" + "_".join(names[d])] * 3 + grams + ["n_" + w for x in win[d][:3] for w in x]), {}))
    return rec, cls


def contrast_items(pmc, s, text):
    """role: one item per prompt x arm of its pair. label: one item per prompt."""
    sents = sentences(text)
    sets = [set(x) for x in sents]
    role, lab = [], []
    for pid, ai, ac, o, _, _ in s["contrasts"]:
        A, B, O = (set(F.toks(clean(x))) - {"0", "the", "of", "and", "in", "with", "to"} for x in (ai, ac, o))
        score = [2 * len(O & x) / max(1, len(O)) + len(A & x) / max(1, len(A)) + len(B & x) / max(1, len(B))
                 + 0.5 * bool(x & {"psig", "pnotsig", "significant", "significantly"}) for x in sets]
        top = sorted(range(len(sents)), key=lambda i: (-score[i], i))[:4]

        def words(X, Y):
            out = []
            for i in top:
                x = ["armx" if w in X - Y else "army" if w in Y - X else "outc" if w in O else w for w in sents[i]]
                x = [w for n, w in enumerate(x) if not n or w != x[n - 1]]
                out += x + [p + "_" + q for p, q in zip(x, x[1:])]
            return out
        for me, X, other, Y in ((ai, A, ac, B), (ac, B, ai, A)):
            tx, ty = text.lower().find(me), text.lower().find(other)
            role.append(((pid, me), " ".join(words(X, Y) + ["x_" + w for w in F.toks(clean(me))] + ["y_" + w for w in F.toks(clean(other))]),
                         {"shown first": tx >= 0 and (ty < 0 or tx < ty), "longer": len(me) > len(other)}))
        lab.append(((pid,), " ".join(words(A, B) + ["o_" + w for w in F.toks(clean(o))]), {}))
    return role, lab


# ---------------------------------------------------------------- models
class Model:
    def __init__(self, items, fams, y, multi=False):
        self.fams = frozenset(fams)
        self.tf = TfidfVectorizer(analyzer=str.split, min_df=2, sublinear_tf=True)
        self.dv = DictVectorizer()
        X = hstack([self.tf.fit_transform(w for _, w, _ in items), self.dv.fit_transform(c for *_, c in items)]).tocsr()
        lr = lambda: LogisticRegression(C=10, max_iter=2000, solver="liblinear")
        if multi:  # y: list of sets; one binary model per class with a positive item
            self.classes = sorted(set().union(*y))
            self.m = [lr().fit(X, [k in v for v in y]) for k in self.classes]
        else:
            self.classes = sorted(set(y))
            assert len(self.classes) > 1, "a relation has an empty class in training"
            self.m = LogisticRegression(C=10, max_iter=3000).fit(X, y)

    def proba(self, items, fams):
        assert not self.fams & set(fams), "a family would be predicted by a model that saw it"
        X = hstack([self.tf.transform(w for _, w, _ in items), self.dv.transform(c for *_, c in items)]).tocsr()
        if isinstance(self.m, list):
            return np.column_stack([m.predict_proba(X)[:, 1] for m in self.m])
        return self.m.predict_proba(X)


def resample(a, fams, boot):
    """Items of a bootstrap sample of the fit's families. Folds stay by family, so out-of-fold stays out of fold."""
    by = collections.defaultdict(list)
    for i in a:
        by[fams[i]].append(i)
    names = sorted(by)
    pick = np.random.default_rng([20261230, boot]).integers(0, len(names), len(names))
    return [i for j in sorted(pick) for i in by[names[j]]]


def crossfit(name, items, fams, y, side, multi=False, only=None, boot=None):
    """Probabilities for every item: training families out of fold, held-out families from the full training fit."""
    P, used = [None] * len(items), []
    train = [i for i in range(len(items)) if side[fams[i]] == "train"]
    held = {f for f in fams if side[f] != "train"}
    parts = [([i for i in train if fold(fams[i]) != k], [i for i in train if fold(fams[i]) == k]) for k in range(K)]
    parts.append((train, [i for i in range(len(items)) if side[fams[i]] != "train"]))
    for k, (a, b) in enumerate(parts):
        if only is not None and k != only:
            continue
        t = time.time()
        a = a if boot is None else resample(a, fams, boot)
        assert not {fams[i] for i in a} & held, "a held-out family reached a fit"
        m = Model([items[i] for i in a], [fams[i] for i in a], [y[i] for i in a], multi)
        for i, p in zip(b, m.proba([items[i] for i in b], [fams[i] for i in b])):
            P[i] = (k, p)
        used.append({"part": k if k < K else "held-out", "fit families": len(m.fams), "fit items": len(a), "predicted items": len(b),
                     "fit families sha256": F.c.sha("\n".join(sorted(m.fams))), "classes": m.classes})
        print(f"{name} part {k}: fit {len(a)} items of {len(m.fams)} families, predicted {len(b)}, {time.time() - t:.1f} s", flush=True)
    return P, used


def build(M, S, split, L):
    out = {n: ([], [], []) for n in ("receives", "classOf", "intArm", "label")}
    cls = {d: {k for k, _ in v["atc4"]} for d, v in M["drugs"].items()}
    roster = {k for p, (f, x) in split.items() if x == "train" for ks in S[p]["classes"].values() for k in ks}

    def add(n, f, its, y):
        for it in its:
            out[n][0].append(it); out[n][1].append(f); out[n][2].append(y(it[0]))
    for p in sorted(split):
        s, f, T = S[p], split[p][0], F.text(p)
        if not s["ambiguous"]:
            rec, cl = drug_items(p, s, T, L)
            add("receives", f, rec, lambda k: int(k[2] in s["drugs"][k[1]]))
            add("classOf", f, cl, lambda k: cls[k[1]] & roster)
        ro, la = contrast_items(p, s, T)
        role = {c0[0]: c0[1] for c0 in s["contrasts"]}
        gold = {c0[0]: LABELS.index(c0[4]) for c0 in s["contrasts"]}
        add("intArm", f, ro, lambda k: int(role[k[0]] == k[1]))
        add("label", f, la, lambda k: gold[k[0]])
    return out, roster


def planted():
    """A learnable toy relation is learned, a shuffled one isn't, and a family on both sides is refused."""
    rng = np.random.default_rng(0)
    fams = [f"F{i // 4}" for i in range(1200)]
    side = {f: "train" if int(f[1:]) < 220 else "new family" for f in fams}
    y = [int(v) for v in rng.integers(0, 2, 1200)]
    noise = [" ".join(f"w{v}" for v in rng.integers(0, 50, 12)) for _ in y]
    good = [((i,), n + (" yes" if t else " no"), {}) for i, (n, t) in enumerate(zip(noise, y))]
    acc = lambda P: np.mean([(p[1] > 0.5) == t for (_, p), t in zip(P, y)])
    a, b = acc(crossfit("toy", good, fams, y, side)[0]), acc(crossfit("toy noise", [((i,), n, {}) for i, n in enumerate(noise)], fams, y, side)[0])
    assert a > 0.97 and 0.42 < b < 0.58, (a, b)
    try:
        Model(good[:40], fams[:40], y[:40]).proba(good[36:44], fams[36:44])
    except AssertionError:
        print(f"planted grounder ok: learnable {a:.3f}, noise {b:.3f}, a shared family is refused")
    else:
        raise SystemExit("leak check did not fire")


def main(pilot, boot=None):
    t = time.time()
    M, S, split, _ = F.load()
    side = dict(split.values())
    assert len({(f, x) for f, x in split.values()}) == len(side), "a family crosses sides"
    data, roster = build(M, S, split, F.lexicon(M))
    print({n: len(v[0]) for n, v in data.items()}, f"items, {time.time() - t:.0f} s", flush=True)
    pred, log = {}, {}
    for n, (items, fams, y) in data.items():
        P, log[n] = crossfit(n, items, fams, y, side, multi=n == "classOf", only=0 if pilot else None, boot=boot)
        if pilot:
            i = [i for i, p in enumerate(P) if p]
            if n == "classOf":
                ks = log[n][0]["classes"]
                hit = [({ks[j] for j in np.flatnonzero(P[x][1] >= HI)}, y[x]) for x in i]
                print("  true class facts found", sum(len(a & b) for a, b in hit), "of", sum(len(b) for _, b in hit),
                      "| wrong ones", sum(len(a - b) for a, b in hit))
            else:
                q = np.array([P[x][1] for x in i]); g = np.array([y[x] for x in i])
                print(f"  argmax accuracy {np.mean(q.argmax(1) == g):.3f}, majority {np.bincount(g).max() / len(g):.3f},",
                      f"no value at 2/3 {np.mean(q.max(1) < HI):.3f}, wrong at 2/3 {np.mean((q.argmax(1) != g) & (q.max(1) >= HI)):.3f}")
            continue
        assert all(p is not None for p in P), "an item without a prediction"
        if n == "classOf":  # probabilities of 1/3 and below are false; a class missing from the part's model is unknown
            ks = [u["classes"] for u in log[n]]
            pred[n] = [[*it[0], k, {ks[k][j]: round(float(p[j]), 6) for j in np.flatnonzero(p > LO)}] for it, (k, p) in zip(items, P)]
        else:
            pred[n] = [[*it[0], k, [round(float(v), 6) for v in p]] for it, (k, p) in zip(items, P)]
    if not pilot:
        fp = EV + ("/pred.json.gz" if boot is None else f"/pred_boot{boot}.json.gz")
        with gzip.GzipFile(fp, "wb", mtime=0) as h:
            h.write(json.dumps({"pred": pred, "log": log, "roster": sorted(roster)}, sort_keys=True).encode())
        os.chmod(fp, 0o664)
    print(f"done, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    planted()
    if sys.argv[1:] != ["planted"]:
        main(sys.argv[1:] == ["pilot"], int(sys.argv[2]) if sys.argv[1:2] == ["boot"] else None)
