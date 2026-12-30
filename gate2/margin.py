"""Which rule does the hard head pick, and by how many training errors? (diagnostic added after the first count)

  python3 margin.py    main grounder and the ten resampled ones -> results/margin.json

The hard head's 0 only says that weakness on and off agree. It doesn't say that the picked rule is the right one, so this
lists the pick with the training errors of the right rule and of the best other rule. Training questions only.
"""
import json
import numpy as np
import disagree as A
import facts as F
import seeds as Z


def main():
    A.planted()
    arts, tr, _, fx, _ = A.setup()
    names = {k: A.names_lengths(*k) for k in A.KINDS}
    right = {k: A.table(tr, fx["verified"], *k).errors() == 0 for k in A.KINDS}  # every rule that is exact on verified facts
    out = []
    for g in ["pred.json.gz"] + [f"pred_boot{b}.json.gz" for b in range(Z.N)]:
        f = A.predicted(Z.load(g), arts)
        for k in A.KINDS:
            t = A.table(tr, f, *k)
            e, length, r = t.errors(), np.array(names[k][1]), right[k]
            w = A.H.hard(e, length)
            pick = np.flatnonzero(w)
            out.append({"grounder": g.split(".")[0], "bank": k[0], "query": k[1], "questions": len(t.sizes),
                        "picked": [names[k][0][i] for i in pick], "picked right": bool(r[pick].all()),
                        "rules left before breadth": len(pick), "errors right": int(e[r].min()),
                        "errors best other": int(e[~r].min())})
        print(g, "done", flush=True)
    json.dump(out, open(F.HERE + "/results/margin.json", "w"), indent=0, sort_keys=True)
    for k in A.KINDS:
        v = [x for x in out if (x["bank"], x["query"]) == k]
        d = [x["errors best other"] - x["errors right"] for x in v]
        print(*k, "right rule picked", sum(x["picked right"] for x in v), "of", len(v), "| margin", min(d), "to", max(d), "of",
              v[0]["questions"], "| most rules left before breadth", max(x["rules left before breadth"] for x in v))


if __name__ == "__main__":
    main()
