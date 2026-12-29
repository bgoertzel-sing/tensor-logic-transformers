"""Hand check of amendment F32: which disagreeing held-out queries rest on a real combined treatment.

  python3 panel_hand.py      reads panel_verdicts.tsv, writes results_panel/handcheck.json

A query stays when one real regimen itself holds a drug of the class asked and a drug without it. That is slightly
stricter than F32's wording (an arm that separates the rules and holds some real combination) and never keeps more.
"""
import collections, json, math, os
from panel_sheet import sheet

HERE = os.path.dirname(os.path.abspath(__file__))


def verdicts(rows, M):
    V, names = {}, {i: {M["drugs"][d]["name"]: d for d in ds} for i, _, _, _, ds, _, _ in rows}
    for line in open(HERE + "/panel_verdicts.tsv", encoding="utf-8"):
        if line.startswith("#"):
            continue
        ids, v, reg, why = line.rstrip("\n").split("\t")
        assert v in ("real", "no", "unclear") and why and (v == "real" or not reg), line
        for i in ids.split():
            assert i not in V and i in names, i
            V[i] = (v, [[names[i][x] for x in g.split(" & ")] for g in reg.split(" / ")] if reg else [list(names[i].values())], why)
    assert set(V) == set(names), sorted(set(names) - set(V))
    return V


def wilson(k, n, z=1.96):
    m, h = (k / n + z * z / 2 / n), z * math.sqrt(k / n * (1 - k / n) / n + z * z / 4 / n / n)
    return [round((m - h) / (1 + z * z / n), 3), round((m + h) / (1 + z * z / n), 3)]


def main():
    rows, M, S, D = sheet()
    V = verdicts(rows, M)
    arms = collections.defaultdict(list)
    for i, f, p, x, ds, sep, a in rows:
        arms[p].append(i)
    fams = {f for _, f, *_ in rows}
    T = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, set()]))
    for q in D["queries"]:
        if q["family"] not in fams:
            continue
        p, k = q["pmcid"], q["anchors"][1]
        K = S[p]["classes"]

        def holds(kind, classed):
            return any(any(k in K[d] for d in g) and any(k not in K[d] and (K[d] or not classed) for d in g)
                       for i in arms[p] if V[i][0] == kind for g in V[i][1])
        tags = ["checked"]
        if holds("real", False):
            tags += ["real"] + (["real, both drugs classed"] if holds("real", True) else ["real, only through an unclassed active drug"])
        elif holds("unclear", False):
            tags.append("unclear")
        else:
            tags.append("not real")
        for t in tags:
            for x in (q["panel"], "all"):
                T[x][t][0] += 1
                T[x][t][1].add(q["family"])
    out = {"arms": dict(collections.Counter(v for v, _, _ in V.values())),
           "arm_reasons": dict(collections.Counter(f"{v}: {w}" for v, _, w in V.values())),
           "by_shift": {x: {t: {"queries": n, "families": len(fs)} for t, (n, fs) in sorted(r.items())} for x, r in sorted(T.items())}}
    k, n = len(T["all"]["real"][1]), len(fams)
    out["families_kept_share"] = {"kept": k, "checked": n, "wilson95": wilson(k, n)}
    json.dump(out, open(HERE + "/results_panel/handcheck.json", "w"), indent=1, sort_keys=True)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
