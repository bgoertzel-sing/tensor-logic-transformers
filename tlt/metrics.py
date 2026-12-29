"""Metrics of protocol A7 for constructed graphs.

Per query: exact set of the Boolean export (pass metric), export/head
agreement (pass metric), exact set of the thresholded head, per-candidate
binary log loss of the head (p = sigmoid(8 (s - 0.5))) averaged over
candidates in a question, then over questions in a family, then over families
with equal weight, and witness correctness (the export's witness path is a
path in the gold facts that joins the two anchors and reaches the answer).
Intervals: family-clustered bootstrap, 2,000 resamples, seed 0.
"""
import math
import random


def witness_ok(path, facts_set, a1, a2, y):
    """path = 5 steps [op, from, to]; check every non-identity step is a fact,
    identity steps stay put, the branches start at a1 and a2, meet at one
    witness, and the last step ends at y."""
    if len(path) != 5:
        return False
    for op, s, o in path:
        if op == "id":
            if s != o:
                return False
        elif op.endswith("^-1"):
            if (op[:-3], o, s) not in facts_set:
                return False
        elif (op, s, o) not in facts_set:
            return False
    p = path
    return (p[0][1] == a1 and p[0][2] == p[1][1] and p[2][1] == a2 and p[2][2] == p[3][1]
            and p[1][2] == p[3][2] == p[4][1] and p[4][2] == y)


def card(gold):
    return "empty" if not gold else ("single" if len(gold) == 1 else "multiple")


def logloss(scores, gold):
    tot = 0.0
    for c, s in scores.items():
        p = 1.0 / (1.0 + math.exp(-8.0 * (s - 0.5)))
        p = min(max(p, 1e-12), 1 - 1e-12)
        tot += -math.log(p) if c in gold else -math.log(1 - p)
    return tot / len(scores) if scores else 0.0


def family_mean(rows, key):
    fam = {}
    for r in rows:
        fam.setdefault(r["family"], []).append(r[key])
    vals = [sum(v) / len(v) for v in fam.values()]
    return sum(vals) / len(vals) if vals else float("nan")


def summarize(rows):
    n = len(rows)
    if n == 0:
        return {"n": 0}
    return {
        "n": n,
        "export_exact": sum(r["export_exact"] for r in rows),
        "head_exact": sum(r["head_exact"] for r in rows),
        "agree": sum(r["agree"] for r in rows),
        "export_exact_rate": sum(r["export_exact"] for r in rows) / n,
        "head_exact_rate": sum(r["head_exact"] for r in rows) / n,
        "agree_rate": sum(r["agree"] for r in rows) / n,
        "witness_ok": sum(r["witness_ok"] for r in rows),
        "witness_n": sum(r["witness_n"] for r in rows),
        "logloss_family_weighted": family_mean(rows, "logloss"),
    }


def bootstrap(rows, key, n_boot=2000, seed=0):
    fam = {}
    for r in rows:
        fam.setdefault(r["family"], []).append(r[key])
    keys = sorted(fam)
    if not keys:
        return None
    rng = random.Random(seed)
    stats = []
    for _ in range(n_boot):
        tot = cnt = 0
        for _ in keys:
            v = fam[keys[rng.randrange(len(keys))]]
            tot += sum(v)
            cnt += len(v)
        stats.append(tot / cnt)
    stats.sort()
    return [stats[int(0.025 * n_boot)], stats[int(0.975 * n_boot) - 1]]
