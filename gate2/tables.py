"""results/TABLES.md from the finished result files. Computes no new count.

  python3 tables.py          refuses if the error range has fewer than 20 seeds or a file is missing
  python3 tables.py draft    the same from whatever is there, marked as a draft, printed only
"""
import json, os, sys
import facts as F

R = F.HERE + "/results/"
SIDES = ("new family", "unseen drug pair", "unseen class", "all")
VV, PP = "train verified, held-out verified", "train predicted, held-out predicted"
load = lambda n: json.load(open(R + n)) if os.path.exists(R + n) else None
rng = lambda v, f="{}": f.format(min(v)) if min(v) == max(v) else f"{f.format(min(v))} to {f.format(max(v))}"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows] + [""]


def accuracy(o):
    o += ["## 1. Grounder accuracy (measured)", ""]
    rows = [[r, s, v["facts"], *(f"{v[k]:.3f}" for k in ("correct", "wrong", "unknown", "majority baseline", "true facts found",
                                                         "precision of true"))]
            for r, x in load("accuracy.json")["accuracy"].items() for s, v in x.items()]
    o += table(["relation", "families", "facts", "correct", "wrong", "unknown", "majority", "true facts found", "precision"], rows)


def counts(o):
    D, T = load("count.json"), load("threshold.json")
    o += ["## 2. The count (measured)", "", "Ranges run over the breadth readings. Soft: over readings, both losses, at each tau.", ""]
    for bank, b in D.items():
        kind, q = bank.split(" ")
        rows = []
        for s in SIDES:
            for name, pick in (("hard", lambda x: x["head"] == "hard"), ("soft, tau 0.1", lambda x: x["tau"] == 0.1),
                               ("soft, tau 1", lambda x: x["tau"] == 1.0)):
                c = [s, name]
                for cond, w in ((VV, "verified"), (PP, "predicted")):
                    v = [x["side"][s] for x in b["conditions"][cond]["rows"] if pick(x)]
                    c[1:1] = [] if cond == PP else [f"{v[0]['questions']} / {v[0]['families']}"]
                    c.append(f"{rng([x['differ'] for x in v])} / {rng([x['families differ'] for x in v])}")
                    if name != "hard":
                        z = [x["side"]["top rule"][s] for x in T if (x["bank"], x["query"], x["facts"]) == (kind, q, w)
                             and pick({"head": "soft", **x})]
                        c.append(f"{rng([x['differ'] for x in z])} / {rng([x['families differ'] for x in z])}")
                    else:
                        c.append("same")
                rows.append(c)
        o += [f"### {bank}: questions / families", ""]
        o += table(["families", "asked", "head", "verified: answers differ", "verified: top rule's answers differ",
                    "predicted: answers differ", "predicted: top rule's answers differ"], rows)
    o += ["### Each setting where answers differ with predicted facts, long Q2 and new families of the others", ""]
    rows = []
    for bank, b in D.items():
        V = {(x["head"], x["loss"], x["tau"], x["reading"]): x for x in b["conditions"][VV]["rows"]}
        for x in b["conditions"][PP]["rows"]:
            v = V[x["head"], x["loss"], x["tau"], x["reading"]]
            for s in SIDES if bank == "long Q2" else SIDES[:1]:
                p, g = x["side"][s], v["side"][s]
                if p["differ"] or g["differ"]:
                    rows.append([bank, f"{x['loss']}, {x['tau']}", x["reading"], s, f"{g['differ']} / {g['families differ']}",
                                 f"{g['on right']} / {g['off right']}", f"{p['differ']} / {p['families differ']}",
                                 f"{p['on right']} / {p['off right']} / {p['both wrong']}", f"{p['log loss on - off']:+.4f}"])
    o += table(["bank", "loss, tau", "reading", "families", "verified q / fam", "on / off right", "predicted q / fam",
                "on / off / neither right", "log loss on - off"], rows)


def errors(o, draft):
    E = load("error_range.json")
    if E is None:
        assert draft, "no error range"
        return
    assert draft or all(x["seeds"] == (1 if x["factor"] == 0 else 20) for x in E["rows"]) and \
        {x["factor"] for x in E["rows"]} == {0, .25, .5, 1, 1.5, 2, 3}, "error range not finished"
    fs = sorted({x["factor"] for x in E["rows"]})
    o += ["## 3. The count over the range of error rates (measured on verified facts with random errors)", "",
          "Mean number of held-out questions that differ (all shifts), lowest to highest over settings; 20 seeds, factor 0 one.", ""]
    rows = []
    for kind, q in dict.fromkeys((x["bank"], x["query"]) for x in E["rows"]):
        for name, pick in (("hard", lambda x: x["head"] == "hard"), ("soft, tau 0.1", lambda x: x["tau"] == 0.1),
                           ("soft, tau 1", lambda x: x["tau"] == 1.0)):
            c = [f"{kind} {q}", name]
            for f in fs:
                v = [x["differ"] for x in E["rows"] if (x["factor"], x["bank"], x["query"], x["side"]) == (f, kind, q, "all") and pick(x)]
                c.append(rng([round(x[0], 1) for x in v]) + (f" (max {max(x[2] for x in v):.0f})" if name == "hard" else ""))
            rows.append(c)
    o += table(["bank", "head", *(f"x {f:g}" for f in fs)], rows)
    o += ["Share of facts wrong / unknown at each factor:", ""]
    S = E["share wrong, unknown"]
    rel = sorted({k.split(" ", 1)[1] for k in S})
    o += table(["relation", *(f"x {f:g}" for f in fs)],
               [[r, *(" / ".join(f"{v:.3f}" for v in S[f"{f} {r}"]) if f"{f} {r}" in S else "" for f in fs)] for r in rel])


def seeds(o, draft):
    D = load("seeds.json")
    if D is None:
        assert draft, "no seeds"
        return
    o += ["## 4. Smallest detectable difference in log loss, 10 paired seeds (measured on resampled grounders; that it carries "
          "over to Phase 2 is assumed)", ""]
    rows = []
    for x in D["rows"]:
        if x["side"] == "new family" and (x["head"] == "soft" or x["reading"].startswith("(a) training")):
            rows.append([f"{x['bank']} {x['query']}", x["head"] if x["head"] == "hard" else f"{x['loss']}, {x['tau']}", x["reading"],
                         f"{x['mean']:+.4f}", f"{x['smallest detectable, grounders']:.4f}",
                         f"{x['family interval'][0]:+.4f} to {x['family interval'][1]:+.4f}",
                         f"{x['smallest detectable, families']:.4f}", rng(x["questions differ"])])
    o += table(["bank", "head", "reading", "mean on - off", "detectable (seeds)", "family interval", "detectable (families)",
                "questions differ"], rows)


def margin(o, draft):
    D = load("margin.json")
    if D is None:
        assert draft, "no margin"
        return
    o += ["## 5. Which rule the hard head picks with predicted facts (measured; main grounder and ten resampled ones)", "",
          "Lead = training errors of the best other rule minus those of the right rule. Below 0 a wrong rule is picked.", ""]
    rows = []
    for k in dict.fromkeys((x["bank"], x["query"]) for x in D):
        v = [x for x in D if (x["bank"], x["query"]) == k]
        rows.append([" ".join(k), f"{sum(x['picked right'] for x in v)} of {len(v)}",
                     rng([x["errors best other"] - x["errors right"] for x in v]), v[0]["questions"],
                     max(x["rules left before breadth"] for x in v)])
    o += table(["bank", "right rule picked", "lead", "training questions", "most rules left before breadth"], rows)


def main(draft):
    o = ["# P2a tables", "", "Generated by tables.py. Weakness on against weakness off, on held-out families.", ""]
    accuracy(o)
    counts(o)
    errors(o, draft)
    seeds(o, draft)
    margin(o, draft)
    if draft:
        print("\n".join(["DRAFT"] + o))
    else:
        open(R + "TABLES.md", "w").write("\n".join(o))
        print("tables written", len(o), "lines")


if __name__ == "__main__":
    main(sys.argv[1:] == ["draft"])
