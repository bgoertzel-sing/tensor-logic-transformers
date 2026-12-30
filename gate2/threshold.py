"""Why the soft head's answers differ (added after the first count, see PLAN.md, Deviations). Offline.

  python3 threshold.py    -> results/threshold.json

For every soft setting: the weight of the right rule with weakness off and on, whether the top rule changes, and how many
held-out questions differ (a) on the soft answers, score > 0.5, as counted in run.py, and (b) on the answers of the top
rule alone, the way Gate 1 reads answers out through the exported rule. (b) = 0 with (a) > 0 means that no other rule was
selected: spread-out weights only moved scores across 0.5. Tied top rules answer by an equal share, as in the hard head.
"""
import json
import numpy as np
import bank as B
import disagree as A
import facts as F
import heads as H


def top(w):
    t = (w > w.max() - 1e-9).astype(float)
    return t / t.sum()


def by_side(y, w, w0):
    """Per shift: questions and families whose answers differ, and which side is exactly right there."""
    a, r, _ = A.score(y, w)
    a0, r0, _ = A.score(y, w0)
    d, pan, fam = y.any_(a != a0), np.array(y.panel), np.array(y.fam)
    out = {}
    for s in sorted(set(y.panel)) + ["all"]:
        m = np.ones(len(pan), bool) if s == "all" else pan == s
        e = d & m
        out[s] = {"questions": int(m.sum()), "families": len(set(fam[m])), "differ": int(e.sum()),
                  "families differ": len(set(fam[e])), "on right": int((e & r).sum()), "off right": int((e & r0).sum()),
                  "both wrong": int((e & ~r & ~r0).sum())}
    return out


def main():
    A.planted()
    _, tr, he, fx, classes = A.setup()
    out = []
    for kind, q in A.KINDS:
        names, length = A.names_lengths(kind, q)
        for cond in ("verified", "predicted"):
            x, y = A.table(tr, fx[cond], kind, q), A.table(he, fx[cond], kind, q)
            err, rows = x.errors(), x.loss_rows()
            right = [int(e == 0) for e in A.table(tr, fx["verified"], kind, q).errors()] if cond == "predicted" else [int(e == 0) for e in err]
            right = np.array(right, bool)
            assert right.any()
            for loss in H.LOSSES:
                for tau in H.TAUS:
                    w0 = H.soft(rows, H.prior(length), tau, loss)
                    for name, (cov, U) in A.readings(kind, q, x, y, classes).items():
                        w = H.soft(rows, H.prior(length, cov, U), tau, loss)
                        side = {"soft answers": by_side(y, w, w0), "top rule": by_side(y, top(w), top(w0))}
                        d = [side[k]["all"]["differ"] for k in ("soft answers", "top rule")]
                        out.append({"bank": kind, "query": q, "facts": cond, "loss": loss, "tau": tau, "reading": name,
                                    "questions": len(y.sizes), "side": side, "right weight off": float(w0[right].sum()),
                                    "right weight on": float(w[right].sum()), "top off": names[int(w0.argmax())],
                                    "top on": names[int(w.argmax())], "top right off": bool(right[w0.argmax()]),
                                    "top right on": bool(right[w.argmax()]), "differ, soft answers": d[0],
                                    "differ, top rule": d[1]})
    json.dump(out, open(F.HERE + "/results/threshold.json", "w"), indent=0, sort_keys=True)
    for kind, q in A.KINDS:
        for cond in ("verified", "predicted"):
            for tau in H.TAUS:
                r = [z for z in out if (z["bank"], z["query"], z["facts"], z["tau"]) == (kind, q, cond, tau)]
                f = lambda k: f"{min(z[k] for z in r):.2f}-{max(z[k] for z in r):.2f}"
                g = lambda k: f"{sum(z[k] > 0 for z in r)}/{len(r)} settings, max {max(z[k] for z in r)}"
                print(f"{kind} {q} {cond:9s} tau {tau}: right weight off {f('right weight off')} on {f('right weight on')} | top right "
                      f"off {sum(z['top right off'] for z in r)} on {sum(z['top right on'] for z in r)} of {len(r)} | soft answers "
                      f"{g('differ, soft answers')} | top rule {g('differ, top rule')} | of {r[0]['questions']}")


if __name__ == "__main__":
    main()
