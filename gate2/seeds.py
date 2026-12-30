"""Smallest detectable difference for 10 paired seeds (PLAN.md section 7). Ten resampled grounders stand in for seeds.

  python3 seeds.py check    the main grounder through this path gives count.json's log-loss differences back
  python3 seeds.py          the check, then pred_boot0..9 -> results/seeds.json

Difference = log loss with weakness on minus off (below 0: weakness helps), families weighted equally. Two spreads:
over grounders (paired t, 9 degrees of freedom) and over held-out families (family bootstrap of the mean over grounders).
That either spread carries over to Phase 2 is assumed.
"""
import collections, gzip, json, math, sys, time
import numpy as np
from scipy.stats import t as T
import disagree as A
import facts as F
import heads as H
from grounder import EV

N = 10
SIDES = ("new family", "all")
MULT = T.ppf(0.975, N - 1) + T.ppf(0.80, N - 1)


def load(name):
    with gzip.open(f"{EV}/{name}", "rt") as h:
        return json.load(h)


def one(D, arts, tr, he, classes):
    """{(bank, query, head, loss, tau, reading, side): (family names, family differences, questions that differ)}"""
    fx, out = A.predicted(D, arts), {}
    for kind, q in A.KINDS:
        _, length = A.names_lengths(kind, q)
        x, y = A.table(tr, fx, kind, q), A.table(he, fx, kind, q)
        err, rows, R = x.errors(), x.loss_rows(), A.readings(kind, q, x, y, classes)
        pan, groups = np.array(y.panel), {}
        for s in SIDES:
            m = np.ones(len(pan), bool) if s == "all" else pan == s
            names, ix = np.unique(np.array(y.fam)[m], return_inverse=True)
            groups[s] = (m, names, ix, np.bincount(ix))
        for head, loss, tau in A.SETTINGS:
            fit = lambda c, U: H.hard(err, length, c) if head == "hard" else H.soft(rows, H.prior(length, c, U), tau, loss)
            A0, _, l0 = A.score(y, fit(None, None))
            for r, (cov, U) in R.items():
                a, _, l = A.score(y, fit(cov, U))
                d = y.any_(a != A0)
                for s, (m, names, ix, n) in groups.items():
                    out[kind, q, head, loss, tau, r, s] = (names, np.bincount(ix, (l - l0)[m]) / n, int((d & m).sum()))
    return out


def check(ctx):
    got, n = one(load("pred.json.gz"), *ctx), 0
    want = json.load(open(F.HERE + "/results/count.json"))
    for b in want.values():
        for x in b["conditions"]["train predicted, held-out predicted"]["rows"]:
            for s in SIDES:
                g, v = got[x["bank"], x["query"], x["head"], x["loss"], x["tau"], x["reading"], s], x["side"][s]
                assert abs(g[1].mean() - v["log loss on - off"]) < 1e-9 and g[2] == v["differ"], (x["reading"], s)
                n += 1
    assert n == len(got)
    print(f"check ok: {n} differences equal to count.json", flush=True)


def main():
    arts, tr, he, _, classes = A.setup()
    ctx = (arts, tr, he, classes)
    check(ctx)
    if sys.argv[1:] == ["check"]:
        return
    runs = []
    for b in range(N):
        t = time.time()
        runs.append(one(load(f"pred_boot{b}.json.gz"), *ctx))
        print(f"grounder {b}: {time.time() - t:.1f} s", flush=True)
    rng, draws, out = np.random.default_rng(20261230), {}, []
    for k in runs[0]:
        assert all((r[k][0] == runs[0][k][0]).all() for r in runs), "families differ between grounders"
        M = np.array([r[k][1] for r in runs])
        per, fam = M.mean(1), M.mean(0)
        n = len(fam)
        if n not in draws:
            draws[n] = rng.multinomial(n, np.full(n, 1 / n), 2000) / n
        boot = draws[n] @ fam
        sd = float(per.std(ddof=1))
        out.append(dict(zip(("bank", "query", "head", "loss", "tau", "reading", "side"), k)) | {
            "mean": float(per.mean()), "per grounder": [round(float(v), 7) for v in per], "sd over grounders": sd,
            "smallest detectable, grounders": float(MULT * sd / math.sqrt(N)), "families": n,
            "family interval": [float(v) for v in np.percentile(boot, [2.5, 97.5])],
            "smallest detectable, families": float(2.8 * boot.std(ddof=1)),
            "questions differ": [r[k][2] for r in runs]})
    json.dump({"multiplier": MULT, "rows": out}, open(F.HERE + "/results/seeds.json", "w"), sort_keys=True, separators=(",", ":"))
    print("seeds done", len(out), "rows")


if __name__ == "__main__":
    main()
