"""Offline count from design_table.tsv (DESIGN.md sections 6 and 7). Main count and upper bound are kept apart.
Writes results/count.json and results/COUNT.md. No outcome of a new trial is an input."""
import csv, json, os
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
import classes, dev_data as DD, gates as G

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = [DD.SN, DD.MO, DD.FR]
DEV_KEYS = {tuple(sorted(p)) for p in DEV}   # a new trial of a development pair is not a new case (paper 7.2, note 6; review 1 F2)
NEED = 71
R_FR = (-1.0, 1.0)       # direct residual of rizatriptan + acetaminophen is unknown; valid range is r <= 1.386 (D4)


def load():
    out = []
    for r in csv.DictReader(open(HERE + "/design_table.tsv"), delimiter="\t"):
        if r["status"] not in ("eligible", "unclear"):
            continue
        for c in filter(None, r["contrasts"].split(";")):
            kind, o = c.split(":")
            orient = [tuple(x.split(">")) for x in o.split("|")]
            out.append({"trial": r["id"], "status": r["status"], "kind": kind, "orient": orient,
                        "dev_pair": key(orient[0]) in DEV_KEYS})
    return out


def key(pair):
    return tuple(sorted(pair))


def split(gs, pair):
    """True if the tied gates disagree on the pair, None if a class is unknown."""
    v = {g(pair) for g in gs}
    return None if None in v else len(v) > 1


def new_class(pair):
    """True, False, or None when a drug has no ATC class or is not identified."""
    ans = []
    for i, d in enumerate(pair):
        if d == "unknown" or not classes.classes(d):
            ans.append(None)
        else:
            ans.append(not classes.classes(d) & set().union(*(classes.classes(p[i]) for p in DEV)))
    return True if True in ans else (None if None in ans else False)


def tied_dev():
    r, _ = DD.residuals()
    S = {"I": [g for g, _ in G.select(r["I"], True)["S"]]}
    d = [[g for g, _ in G.select({**r["D"], DD.FR: x}, True)["S"]] for x in R_FR]
    assert sorted(map(repr, d[0])) == sorted(map(repr, d[1]))
    S["D"] = d[0]
    return S


def source_sets(target, pair, pool, subsets):
    """Source pair sets: development + eligible trials; with subsets=True, also + every subset of the unclear trials.
    A trial without a fixed orientation (design note 5) gives one set per orientation."""
    use = [c for c in pool if c["kind"] == target["kind"] and key(c["orient"][0]) != key(pair)
           and all("unknown" not in p and all(classes.classes(d) for d in p) for p in c["orient"])]
    unclear = sorted({c["trial"] for c in use if c["status"] == "unclear"})
    choice = [t for n in range(len(unclear) + 1) for t in combinations(unclear, n)] if subsets else [()]
    out = set()
    for t in choice:
        cs = [c for c in use if c["status"] == "eligible" or c["trial"] in t]
        for o in product(*(c["orient"] for c in cs)):
            out.add(tuple(sorted({d for d in DEV if key(d) != key(pair)} | set(o))))   # note 7: not the target pair's trials
    return sorted(out)


@lru_cache(maxsize=None)
def groups(src):
    """Per firing pattern over the sources: the shortest gates (equal loss whatever the outcomes, paper 7.1)."""
    by = defaultdict(list)
    for g in G.all_gates(list(src), True):
        by[G.pattern(g, src)].append(g)
    return {pat: [g for g in gs if g.length == min(x.length for x in gs)] for pat, gs in by.items()}


def upper(src, pair, unknown_counts):
    ties = []
    for pat, gs in sorted(groups(src).items()):
        d = split(gs, pair)
        if len(gs) > 1 and (d or (d is None and unknown_counts)):
            ties.append({"fires_on": ["+".join(p) for p, v in zip(src, pat) if v], "on": [repr(g) for g in gs if g(pair)],
                         "off": [repr(g) for g in gs if g(pair) == 0],
                         "unknown": [repr(g) for g in gs if g(pair) is None]})
    return ties


def summary(rows):
    pairs, seen = defaultdict(set), set()
    for r in rows:                       # contrasts of one trial share its control arm: counted once
        if r["trial"] not in seen:
            seen.add(r["trial"])
            pairs[r["pair"]].add(r["trial"])
    m = [len(t) for t in pairs.values()]
    eff = {str(rho): round(sum(k / (1 + (k - 1) * rho) for k in m), 2) for rho in (0, 0.5, 1)}
    cl = {c for r in rows for c in r["adjunct_classes"]}
    return {"contrasts": len(seen), "trials": len(seen), "pairs": len(pairs),
            "change_class": len({r["trial"] for r in rows if r["class_change"] is True}),
            "class_change_unknown": len({r["trial"] for r in rows if r["class_change"] is None}),
            "adjunct_classes": sorted(cl), "effective_n_by_rho": eff}


def main():
    ALL, S = load(), tied_dev()
    C = [c for c in ALL if not c["dev_pair"]]
    devrows = [c for c in ALL if c["dev_pair"]]
    res = {"tied_gates": {k: [repr(g) for g in v] for k, v in S.items()}, "need": NEED, "main": {}, "upper": {},
           "development_pair_trials": sorted({f"{c['trial']} ({' + '.join(key(c['orient'][0]))}, {c['status']})" for c in devrows})}
    for kind in "ID":
        rows = []
        for c in (x for x in C if x["kind"] == kind):
            v = [split(S[kind], p) for p in c["orient"]]
            p = c["orient"][0]
            cc = [new_class(o) for o in c["orient"]]
            rows.append({"trial": c["trial"], "status": c["status"], "pair": " + ".join(key(p)), "disagree": all(v),
                         "disagree_any": any(v), "class_change": cc[0] if len(set(cc)) == 1 else None,
                         "adjunct_classes": sorted({"/".join(sorted(classes.classes(o[1]))) for o in c["orient"]})})
        el = [r for r in rows if r["status"] == "eligible"]
        res["main"][kind] = {"rows": rows, "eligible": len(el), "unclear": len(rows) - len(el),
                             "low": summary([r for r in el if r["disagree"]]),
                             "high": summary([r for r in rows if r["disagree_any"]]),
                             "ceiling_all_candidates": summary(rows)}
        u = {}
        for name, pool in (("low", [c for c in C if c["status"] == "eligible"]), ("high", C)):
            hit, ties = [], []
            for c in (x for x in pool if x["kind"] == kind):
                t = [[(src, upper(src, p, name == "high")) for src in source_sets(c, p, pool, name == "high")] for p in c["orient"]]
                ok = [[bool(x) for _, x in y] for y in t]
                if all(all(y) for y in ok) if name == "low" else any(any(y) for y in ok):
                    hit.append(next(r for r in rows if r["trial"] == c["trial"] and r["pair"] == " + ".join(key(c["orient"][0]))))
                    for p, y in zip(c["orient"], t):
                        first = next(((src, x) for src, x in y if x), None)
                        if first:
                            ties.append({"trial": c["trial"], "target": " + ".join(p), "source_sets": len(y), "source_sets_with_a_tie":
                                         sum(bool(x) for _, x in y), "example_sources": ["+".join(q) for q in first[0]], "ties": first[1]})
            u[name] = {**summary(hit), "ties": ties}
        res["upper"][kind] = u
    os.makedirs(HERE + "/results", exist_ok=True)
    json.dump(res, open(HERE + "/results/count.json", "w"), indent=1, sort_keys=True)
    L = ["# Count (generated by census_count.py)", "", "Tied gates from the five development trials: " +
         "; ".join(f"{k}: {', '.join(v)}" for k, v in res["tied_gates"].items()), "",
         "## New contrasts under the main count", "", "| type | trial | status | pair | gates disagree | class change |", "|---|---|---|---|---|---|"]
    for kind in "ID":
        for r in res["main"][kind]["rows"]:
            L.append(f"| {kind} | {r['trial']} | {r['status']} | {r['pair']} | {'yes' if r['disagree'] else ('one orientation' if r['disagree_any'] else 'no')} | "
                     f"{ {True: 'yes', False: 'no', None: 'unknown or orientation-dependent'}[r['class_change']]} |")
    L += ["", "Trials of a development pair (same unordered drug pair as a development trial): not new cases, never counted "
          "(paper 7.2; design note 6): " + ("; ".join(res["development_pair_trials"]) or "none")]
    for sec, title in (("main", "Main count: gates from the five development trials only"),
                       ("upper", "Upper bound: new trials may also be sources; possible ties, never added to the main count")):
        L += ["", "## " + title, "", "| type | range end | contrasts | trials | drug pairs | change class | class change unknown | adjunct classes | effective n at rho 0 / 0.5 / 1 | needed |", "|---|---|---|---|---|---|---|---|---|---|"]
        for kind in "ID":
            for end in ("low", "high"):
                s = res[sec][kind][end]
                L.append(f"| {kind} | {'eligible only' if end == 'low' else 'with unclear'} | {s['contrasts']} | {s['trials']} | {s['pairs']} | {s['change_class']} | {s['class_change_unknown']} | "
                         f"{', '.join(s['adjunct_classes']) or '-'} | {' / '.join(str(x) for x in s['effective_n_by_rho'].values())} | {NEED} |")
    L += ["", "## Ceiling: every eligible or unclear contrast, whether or not the gates disagree", ""]
    for kind in "ID":
        s = res["main"][kind]["ceiling_all_candidates"]
        L.append(f"- {kind}: {s['contrasts']} contrasts from {s['trials']} trials and {s['pairs']} drug pairs; needed {NEED}")
    L += ["", "## Power (paper 9.4: 1 point, SD 3 points, independence, 80% power, two-sided 5%)", "",
          f"Needed: (1.96 + 0.84)^2 x 3^2 / 1^2 = {2.8 ** 2 * 9:.1f}, so {NEED}. If contrasts of one drug pair correlate at rho, m of "
          "them count as m / (1 + (m - 1) rho).", ""]
    r_, _ = DD.residuals()
    cap = {"I": (r_["I"][DD.SN] + r_["I"][DD.MO]) / 4, "D": 3.0835 / 2}
    for kind in "ID":
        for end in ("low", "high"):
            n = res["main"][kind][end]["contrasts"]
            L.append(f"- {kind}, main count, {'eligible only' if end == 'low' else 'with unclear'}: n = {n}, smallest detectable mean "
                     f"difference {2.8 * 3 / n ** 0.5:.1f} points; the selected and neutral forecasts differ by {cap[kind]:.2f} points, so "
                     "their errors cannot differ by more")
    open(HERE + "/results/COUNT.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def tables():
    """results/TRIALS.md (every trial, with ATC classes) and results/TIES.md (upper-bound ties)."""
    rows = list(csv.DictReader(open(HERE + "/design_table.tsv"), delimiter="\t"))
    L = ["# Trials (generated from design_table.tsv; ATC level-3 classes from classes.py)"]
    for st in ("eligible", "unclear", "open", "excluded"):
        L += ["", f"## {st} ({sum(r['status'] == st for r in rows)} rows)", "",
              "| identifier | linked | drugs | classes | design | arm sizes | 2 h pain freedom | 2-24 h sustained | source | reason or note |", "|" + "---|" * 10]
        for r in (r for r in rows if r["status"] == st):
            ds = sorted({d for c in filter(None, r["contrasts"].split(";")) for p in c.split(":")[1].split("|") for d in p.split(">")})
            cl = "; ".join(f"{d}: {'/'.join(sorted(classes.classes(d))) or 'none'}" for d in ds if d != "unknown") or "-"
            L.append("| " + " | ".join(x.replace("|", "/") or "-" for x in (r["id"], r["linked"], r["drugs"], cl, r["design"], r["arm_sizes"],
                                                                           r["pf2h"], r["spf"], r["source"], r["reason"])) + " |")
    open(HERE + "/results/TRIALS.md", "w").write("\n".join(L) + "\n")
    res = json.load(open(HERE + "/results/count.json"))
    L = ["# Upper-bound ties (possible ties only: whether a tie would be the best fit is unknown without outcomes)", "",
         "Each block: one target, the first source set with a splitting tie, and that set's ties. 'on' and 'off': value on the target."]
    for kind in "ID":
        for end in ("low", "high"):
            for t in res["upper"][kind][end]["ties"]:
                L += ["", f"## {kind}, {'eligible only' if end == 'low' else 'with unclear'}: {t['trial']}, {t['target']}", "",
                      f"Source sets with a splitting tie: {t['source_sets_with_a_tie']} of {t['source_sets']}. Example sources: {', '.join(t['example_sources'])}.", ""]
                for x in t["ties"]:
                    L.append(f"- fires on {', '.join(x['fires_on'])}: on = {len(x['on'])} gates ({'; '.join(x['on'][:3])}), off = {len(x['off'])} "
                             f"({'; '.join(x['off'][:3])}), unknown = {len(x['unknown'])}")
    open(HERE + "/results/TIES.md", "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
    tables()
