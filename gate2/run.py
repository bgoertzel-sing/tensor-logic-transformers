"""The full count (PLAN.md sections 5 and 6). Every stage runs the planted cases first.

  python3 run.py main               all banks and queries, two by two -> results/count.json
  python3 run.py errors [N]         verified facts corrupted at 0 to 3 times the measured confusion, N seeds (20)
                                    -> results/error_range.json
"""
import collections, json, sys, time
import numpy as np
import bank as B
import disagree as A
import facts as F

FACTORS = [0, 0.25, 0.5, 1, 1.5, 2, 3]
CAP = 0.9
OUT = F.HERE + "/results"
KEEP = ("differ", "families differ", "on right", "off right", "both wrong", "exact on", "exact off", "log loss on - off")


def save(x, name):
    json.dump(x, open(f"{OUT}/{name}", "w"), sort_keys=True, separators=(",", ":"))


def stage_main():
    _, tr, he, fx, classes = A.setup()
    out = {}
    for kind, q in A.KINDS:
        t = time.time()
        out[f"{kind} {q}"] = {"rules": A.names_lengths(kind, q)[0], "conditions": A.two_by_two(tr, he, fx, classes, kind, q)}
        for cond, r in out[f"{kind} {q}"]["conditions"].items():
            for h in ("hard", "soft"):
                v = [x["side"]["all"] for x in r["rows"] if x["head"] == h]
                d = [x["differ"] for x in v]
                print(f"{kind} {q} | {cond} | {h}: differ {min(d)} to {max(d)} of {v[0]['questions']} questions, families "
                      f"{min(x['families differ'] for x in v)} to {max(x['families differ'] for x in v)} of {v[0]['families']}; "
                      f"settings with any {sum(x > 0 for x in d)}/{len(d)}", flush=True)
        print(f"  {time.time() - t:.1f} s", flush=True)
    save(out, "count.json")


def rates():
    """{relation: {side: {true or false: (P wrong, P unknown)}}} from accuracy.py's confusion counts."""
    acc = json.load(open(OUT + "/accuracy.json"))["accuracy"]
    f = lambda k, t: (k[t + ("F" if t == "T" else "T")] / sum(k[t + v] for v in "TFU"), k[t + "U"] / sum(k[t + v] for v in "TFU"))
    return {r: {s: {1: f(v["confusion"], "T"), -1: f(v["confusion"], "F")} for s, v in x.items()} for r, x in acc.items()}


def corrupt(arts, fx, rate, factor, seed, cls):
    """Independent errors, one draw per fact. The same seed uses the same draws at every factor."""
    rng = np.random.default_rng([20261230, seed])
    out, n = {}, collections.Counter()
    for p, a in arts.items():
        s, v = a["s"], fx[p]
        D, own = a["lay"]["drugs"], {k for d in a["lay"]["drugs"] for k in cls[d]}
        keys = {"rec": [(x, d) for x in sorted(s["drugs"]) for d in D],
                "cls": [(d, k) for d in D for k in sorted(own | {k for _, k in a["qs"]["Q2"]})],
                "role": [(x[0], y) for x in s["contrasts"] for y in x[1:3]],
                "lab": [(x[0], l) for x in s["contrasts"] for l in A.LABELS]}
        new = {}
        for t, r in (("rec", "receives"), ("cls", "classOf"), ("role", "intArm/cmpArm"), ("lab", "label")):
            z = {}
            for key, u in zip(keys[t], rng.random(len(keys[t]))):
                g = v[t][key]
                w, k = (factor * y for y in rate[r][a["side"]][g])
                c = min(1.0, CAP / (w + k)) if w + k else 1.0
                z[key] = -g if u < w * c else 0 if u < (w + k) * c else g
                n[r, "facts"] += 1
                n[r, "wrong"] += z[key] == -g
                n[r, "unknown"] += z[key] == 0
            new[t] = B.Facts(z, -1)
        out[p] = new
    return out, n


def stage_errors(seeds):
    arts, tr, he, fx, classes = A.setup()
    cls = {d: [k for k, _ in v["atc4"]] for d, v in F.mapping()["drugs"].items()}
    rate, got, share, base = rates(), collections.defaultdict(list), collections.defaultdict(list), {}
    for factor in FACTORS:
        for seed in range(1 if factor == 0 else seeds):
            t = time.time()
            bad, n = corrupt(arts, fx["verified"], rate, factor, seed, cls)
            for r in rate:
                share[factor, r].append([n[r, "wrong"] / n[r, "facts"], n[r, "unknown"] / n[r, "facts"]])
            for kind, q in A.KINDS:
                x, y = A.table(tr, bad, kind, q), A.table(he, bad, kind, q)
                rows = A.compare(x, y, kind, q, A.readings(kind, q, x, y, classes))
                if factor == 0:
                    a, b = A.table(tr, fx["verified"], kind, q), A.table(he, fx["verified"], kind, q)
                    assert rows == A.compare(a, b, kind, q, A.readings(kind, q, a, b, classes)), "factor 0 is not the verified count"
                for z in rows:
                    for s, v in z["side"].items():
                        got[factor, kind, q, z["head"], z["loss"], z["tau"], z["reading"], s].append([v[k] for k in KEEP])
            print(f"factor {factor} seed {seed}: {time.time() - t:.1f} s", flush=True)
        out = [dict(zip(("factor", "bank", "query", "head", "loss", "tau", "reading", "side"), k)) |
               {"seeds": len(v)} | {m: [float(np.mean(c)), float(min(c)), float(max(c))] for m, c in zip(KEEP, zip(*v))}
               for k, v in got.items()]
        save({"fields": "mean, min, max over seeds", "rows": out,
              "share wrong, unknown": {f"{f} {r}": np.mean(v, 0).tolist() for (f, r), v in share.items()}}, "error_range.json")
    print("errors done")


if __name__ == "__main__":
    A.planted()
    stage_main() if sys.argv[1] == "main" else stage_errors(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
