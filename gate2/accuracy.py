"""Grounder accuracy per relation and side (PLAN.md section 3), against verified facts. No rule is run.

  python3 accuracy.py    reads <P2A_EVIDENCE>/pred.json.gz, writes results/accuracy.json

Every relation is scored as three-valued facts: true if p >= 2/3, false if p <= 1/3, otherwise unknown. A verified fact
the grounder was never offered (drug not named, class not in its training) counts as unknown and is also listed.
"""
import collections, gzip, json, os
import facts as F
from grounder import EV, HI, LABELS, LO

tv = lambda p: "T" if p >= HI else "F" if p <= LO else "U"


def main():
    M, S, split, _ = F.load()
    with gzip.open(EV + "/pred.json.gz", "rt") as h:
        D = json.load(h)
    pred, log, roster = D["pred"], D["log"], set(D["roster"])
    cls = {d: {k for k, _ in v["atc4"]} for d, v in M["drugs"].items()}
    owner = {c0[0]: (p, c0) for p in split for c0 in S[p]["contrasts"]}
    side = lambda p: split[p][1]
    n = collections.defaultdict(collections.Counter)
    seen = set()
    for p, a, d, k, q in pred["receives"]:
        seen.add((p, a, d))
        n["receives", side(p)]["T" if d in S[p]["drugs"][a] else "F", tv(q[1])] += 1
    drugs = set()
    for p, d, k, q in pred["classOf"]:
        drugs.add((p, d))
        known = set(log["classOf"][k]["classes"])
        c0 = n["classOf", side(p)]
        for x in cls[d] | roster:
            v = tv(q.get(x, 0.0)) if x in known else "U"
            c0["T" if x in cls[d] else "F", v] += 1
            c0["never offered"] += x in cls[d] and x not in known
    for p in split:
        if S[p]["ambiguous"]:
            continue
        for a, ds in S[p]["drugs"].items():
            for d in ds:
                if (p, a, d) not in seen:
                    n["receives", side(p)]["T", "U"] += 1
                    n["receives", side(p)]["never offered"] += 1
        for d in {d for ds in S[p]["drugs"].values() for d in ds}:
            if (p, d) not in drugs:
                n["classOf", side(p)]["T", "U"] += len(cls[d])
                n["classOf", side(p)]["never offered"] += len(cls[d])
    for pid, a, k, q in pred["intArm"]:
        p, c0 = owner[pid]
        n["intArm/cmpArm", side(p)]["T" if c0[1] == a else "F", tv(q[1])] += 1
    for pid, k, q in pred["label"]:
        p, c0 = owner[pid]
        for l, v in zip(LABELS, q):
            n["label", side(p)]["T" if c0[4] == l else "F", tv(v)] += 1
    out = {}
    for (r, s), c0 in sorted(n.items()):
        g = {t: sum(c0[t, v] for v in "TFU") for t in "TF"}
        N = g["T"] + g["F"]
        out.setdefault(r, {})[s] = {
            "facts": N, "correct": (c0["T", "T"] + c0["F", "F"]) / N, "wrong": (c0["T", "F"] + c0["F", "T"]) / N,
            "unknown": (c0["T", "U"] + c0["F", "U"]) / N, "majority baseline": max(g.values()) / N,
            "true facts": g["T"], "true facts found": c0["T", "T"] / max(1, g["T"]),
            "precision of true": c0["T", "T"] / max(1, c0["T", "T"] + c0["F", "T"]),
            "true facts never offered": c0["never offered"], "confusion": {t + v: c0[t, v] for t in "TF" for v in "TFU"}}
    held = {f for f, x in split.values() if x != "train"}
    train = {f for f, x in split.values() if x == "train"}
    assert not held & train
    # the full-training fit must use training families only: its family list is rebuilt here from the split
    leak = {}
    for r in log:
        ps = [p for p in split if x_is_train(split, p) and (r in ("intArm", "label") or not S[p]["ambiguous"])]
        items = {"receives": {i[0] for i in pred["receives"]}, "classOf": {i[0] for i in pred["classOf"]}}.get(r)
        fams = {split[p][0] for p in ps if items is None or p in items}
        leak[r] = {"fit families": log[r][-1]["fit families"], "same as the training families with items":
                   F.c.sha("\n".join(sorted(fams))) == log[r][-1]["fit families sha256"]}
        assert leak[r]["same as the training families with items"], r
    os.makedirs(F.HERE + "/results", exist_ok=True)
    json.dump({"accuracy": out, "held-out fit": leak}, open(F.HERE + "/results/accuracy.json", "w"), indent=1, sort_keys=True)
    for r, x in out.items():
        for s, v in x.items():
            print(f"{r:14s} {s:17s} facts {v['facts']:8d} correct {v['correct']:.3f} wrong {v['wrong']:.3f} unknown {v['unknown']:.3f}"
                  f" majority {v['majority baseline']:.3f} | true {v['true facts']:6d} found {v['true facts found']:.3f}"
                  f" precision {v['precision of true']:.3f} never offered {v['true facts never offered']}")
    print("held-out fit:", leak)


def x_is_train(split, p):
    return split[p][1] == "train"


if __name__ == "__main__":
    main()
