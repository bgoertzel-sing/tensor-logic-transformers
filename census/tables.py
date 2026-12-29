"""Mapping coverage, result tables and worked examples from the finished outputs. Computes no new count.

  python3 tables.py [results folder]   writes coverage.json and TABLES.md there
"""
import collections, csv, json, os, sys
from count import EV, PLACEBO, norm

csv.field_size_limit(10**9)


def status(v):
    ms = v["matches"]
    if any(m["status"] == "ambiguous" for m in ms):
        return "ambiguous"
    if not ms:
        return "unmatched"
    return "matched: placebo only" if {d for m in ms for d in m["drugs"]} == {PLACEBO} else "matched: drug"


def coverage(M):
    out = {}
    rows = list(csv.DictReader(open(EV + "/inputs/prompts_merged.csv", newline="", encoding="utf-8")))
    for role in ("Intervention", "Comparator"):
        prompts = collections.Counter(norm(p[role]) for p in rows if norm(p[role]))
        c, w, k = collections.Counter(), collections.Counter(), 0
        for s, n in prompts.items():
            v = M["strings"][s]  # a string without a mapping row is an error, not "unmatched"
            c[status(v)] += 1
            w[status(v)] += n
            k += any(M["drugs"][d]["atc4"] for m in v["matches"] if m["status"] == "matched" for d in m["drugs"])
        assert sum(c.values()) == len(prompts) and sum(w.values()) == sum(prompts.values())
        out[role] = {"distinct_strings": len(prompts), "strings": dict(c), "prompts": dict(w), "strings_with_a_class": k}
    return out


def main(folder):
    M = json.load(open(EV + "/mapping.json"))
    R, E = json.load(open(folder + "/count.json")), json.load(open(folder + "/examples.json"))
    cov = coverage(M)
    json.dump(cov, open(folder + "/coverage.json", "w"), indent=1, sort_keys=True)
    o = ["# Tables (all figures measured; written by tables.py)", "", "## Mapping coverage, distinct strings (prompt rows)", "",
         "| Role | Strings | Drug | Placebo only | Ambiguous | Unmatched | With an ATC level-4 class |", "|---|---|---|---|---|---|---|"]
    for role, c in cov.items():
        f = lambda k: f"{c['strings'].get(k, 0)} ({c['prompts'].get(k, 0)})"
        o.append(f"| {role} | {c['distinct_strings']} | {f('matched: drug')} | {f('matched: placebo only')} | "
                 f"{f('ambiguous')} | {f('unmatched')} | {c['strings_with_a_class']} |")
    o += ["", "## Held-out disagreement", "", "| Split | Question | Shift | Equally supported rules | Disagreeing / held-out queries | "
          "Disagreeing / held-out families | After merging |", "|---|---|---|---|---|---|---|"]
    for n, r in R.items():
        for q in ("Q1", "Q2", "S1"):
            x = r["queries"][q]
            for p, h in x["heldout"].items():
                o.append(f"| {n} | {q} | {p} | {len(x['equally_supported'])} of {x['rules']} | {h['disagree']} / {h['queries']} | "
                         f"{h['families_disagree']} / {h['families']} | {h['disagree_merged']} |")
    o += ["", "## Closest rejected rule per question", "", "| Split | Question | Rule | Training families against it |", "|---|---|---|---|"]
    for n, r in R.items():
        for q in ("Q1", "Q2", "S1"):
            for x in r["queries"][q]["rejected"][:1]:
                o.append(f"| {n} | {q} | `{x['rule']}` | {x['train_families_against']} |")
    esc = lambda s: str(s).replace("|", "/")
    for n in R:
        if n.startswith("check"):
            continue
        o += ["", f"## Examples: {n}", "", f"Disagreements: {len(E[n]['disagreements'])}", ""]
        o += [f"- {d['query']}, PMC{d['pmcid']}, {d['panel']}, anchors {d['anchors']}: {esc(d['answers'])}" for d in E[n]["disagreements"][:10]]
        o += ["", "Nearest cases (class question Q2: the gold rule and a rejected rule differ):", "",
              "| PMID | Shift | Arms and drugs | Class asked | Gold answer | Rejected rule's answer | Training families against it |",
              "|---|---|---|---|---|---|---|"]
        for x in [x for x in E[n]["nearest_cases"] if x["query"] == "Q2"][:10]:
            arms = "; ".join(f"{a[:60]}: {', '.join(d) or 'none'}" for a, d in x["arms"].items())
            o.append(f"| {x['pmid']} | {x['panel']} | {esc(arms)} | {x['anchors'][1]} | {', '.join(x['gold_answer'])} | "
                     f"{', '.join(x['its_answer'])} | {x['train_families_against_it']} |")
    open(folder + "/TABLES.md", "w", encoding="utf-8").write("\n".join(o) + "\n")
    print("tables written;", {r: c["strings"] for r, c in cov.items()})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + "/results")
