"""Class-level disagreement count (rules in NOTE.md). Offline; reads <evidence>/inputs and mapping.json.

  python3 count.py            all splits and declared checks -> results/count.json, results/examples.json
"""
import collections, csv, hashlib, json, os, re, sys
from rules import ID, QUERIES, programs, show
from rxnav import EV

csv.field_size_limit(10**9)
norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
LAB = {"significantly increased": "inc", "significantly decreased": "dec", "no significant difference": "nsd"}
SEED = sha("tlt-p1-split-2026-12-28")
PLACEBO = "8375"
PROGS = {q: programs(q) for q in QUERIES}
load = lambda n: json.load(open(f"{EV}/inputs/{n}.json"))


# ---------------------------------------------------------------- facts, one table per study
def studies(mapping, how=("exact", "subset", "fuzzy")):
    maj, first = load("ei_prompt_majority"), load("first_shown")
    S = {}
    for p in csv.DictReader(open(EV + "/inputs/prompts_merged.csv", newline="", encoding="utf-8")):
        l, ai, ac = LAB.get(maj.get(p["PromptID"])), norm(p["Intervention"]), norm(p["Comparator"])
        if not l or ai == ac:
            continue
        s = S.setdefault(p["PMCID"], {"contrasts": [], "drugs": {}, "ambiguous": False})
        s["contrasts"].append((p["PromptID"], ai, ac, norm(p["Outcome"]), l, first[p["PromptID"]]))
        for a in (ai, ac):
            ms = [m for m in mapping["strings"].get(a, {"matches": []})["matches"] if m["how"] in how]
            s["ambiguous"] |= any(m["status"] == "ambiguous" for m in ms)
            s["drugs"][a] = sorted({d for m in ms if m["status"] == "matched" for d in m["drugs"]})
    cls = {d: [k for k, _ in v["atc4"]] for d, v in mapping["drugs"].items()}
    for s in S.values():
        s["classes"] = {d: cls[d] for ds in s["drugs"].values() for d in ds}
        s["adj"] = tables(s)
    return S


def tables(s):
    R = collections.defaultdict(set)
    R["reportOf"].add(("P", "S"))
    for c, ai, ac, o, l, f in s["contrasts"]:
        R["armOf"] |= {(ai, "S"), (ac, "S")}
        R["intArm"].add((c, ai)); R["cmpArm"].add((c, ac)); R["outcomeOf"].add((c, o)); R["label"].add((c, l))
        R["evidenceSpan"].add((c, "P"))
        if f:
            R["firstShown"].add((c, ai if f == "int" else ac))
    R["receives"] = {(a, d) for a, ds in s["drugs"].items() for d in ds}
    R["classOf"] = {(d, k) for d, ks in s["classes"].items() for k in ks}
    adj = {}
    for r, xs in R.items():
        for x, y in xs:
            adj.setdefault((r, 1), {}).setdefault(x, set()).add(y)
            adj.setdefault((r, -1), {}).setdefault(y, set()).add(x)
    return adj


def run(prog, adj, a1, a2):
    def step(op, xs):
        return xs if op == ID else set().union(*(adj.get(op, {}).get(x, ()) for x in xs))
    return frozenset(step(prog[4], step(prog[1], step(prog[0], {a1})) & step(prog[3], step(prog[2], {a2}))))


def queries(q, pmc, s, roster):
    if q == "Q1":
        return [(a, l) for a in sorted({c[1] for c in s["contrasts"]}) for l in ("inc", "dec", "nsd")]
    if s["ambiguous"] or not s["classes"]:
        return []
    if q == "S1":
        return [("S", d) for d in sorted(s["classes"])]
    present = {k for ks in s["classes"].values() for k in ks}
    absent = sorted((sha(f"{SEED}|absent|{pmc}|{k}"), k) for k in roster - present)
    return [("S", k) for k in sorted(present)] + [("S", k) for _, k in absent[:1]]


# ---------------------------------------------------------------- choice of rules: sees training studies only
def fit(q, train):
    """train: {pmc: (study, family)}. Returns the class roster, equally supported rules and what separates the rest."""
    roster = {k for s, _ in train.values() for ks in s["classes"].values() for k in ks}
    P, gold = PROGS[q], PROGS[q].index(QUERIES[q][3])
    err, sep, n, vec = [0] * len(P), [set() for _ in P], 0, [hashlib.sha256() for _ in P]
    for pmc in sorted(train):
        s, f = train[pmc]
        for a in queries(q, pmc, s, roster):
            n += 1
            A = [run(p, s["adj"], *a) for p in P]
            for i, x in enumerate(A):
                vec[i].update(repr(sorted(x)).encode())
                if x != A[gold]:
                    err[i] += 1
                    sep[i].add(f)
    best = min(err)
    eq = [i for i, e in enumerate(err) if e == best]
    reps = {}
    for i in sorted(eq, key=lambda i: (sum(o != ID for o in P[i]), show(P[i]))):
        reps.setdefault(vec[i].hexdigest(), i)
    return {"roster": roster, "eq": eq, "merged": sorted(reps.values()), "err": err, "sep": [len(x) for x in sep],
            "queries": n, "gold": gold}


def heldout(q, fitted, test):
    """test: {pmc: (study, family, panel)}"""
    P, rows, near = PROGS[q], collections.defaultdict(lambda: collections.Counter()), []
    fams, dfams, dis = collections.defaultdict(set), collections.defaultdict(set), []
    rejected = [i for i in range(len(P)) if i not in fitted["eq"]]
    for pmc in sorted(test):
        s, f, panel = test[pmc]
        for a in queries(q, pmc, s, fitted["roster"]):
            A = [run(p, s["adj"], *a) for p in P]
            g = A[fitted["gold"]]
            c = rows[panel]
            c["queries"] += 1
            c["gold_" + ("empty" if not g else "single" if len(g) == 1 else "multiple")] += 1
            fams[panel].add(f)
            if len({A[i] for i in fitted["eq"]}) > 1:
                c["disagree"] += 1
                dfams[panel].add(f)
                dis.append({"pmcid": pmc, "family": f, "panel": panel, "anchors": a,
                            "answers": {show(P[i]): sorted(A[i]) for i in fitted["eq"]}})
            c["disagree_merged"] += len({A[i] for i in fitted["merged"]}) > 1
            for i in rejected:
                if A[i] != g:
                    near.append((fitted["sep"][i], i, pmc, panel, a, sorted(g), sorted(A[i])))
    out = {p: {**{k: c[k] for k in ("queries", "disagree", "disagree_merged", "gold_empty", "gold_single", "gold_multiple")},
               "families": len(fams[p]), "families_disagree": len(dfams[p])} for p, c in sorted(rows.items())}
    return out, dis, near


# ---------------------------------------------------------------- splits
def census_split(S, seed):
    ids, fam = load("ids")["map"], load("families_primary")
    out = {}
    for pmc in S:
        pm = ids.get(pmc, {}).get("pmid")
        f = fam.get(pm, "PMC" + pmc)
        out[pmc] = (f, "train" if int(sha(f"{seed}|{f}"), 16) % 100 < 75 else "new family")
    return out, {}


def pairs_of(s, placebo):
    out = set()
    for _, ai, ac, *_ in s["contrasts"]:
        x, y = (tuple(d for d in s["drugs"][a] if placebo or d != PLACEBO) for a in (ai, ac))
        if x and y:
            out.add("+".join(x) + "|" + "+".join(y))
    return out


# REGISTRY and registry_ids follow census.py (REG, norm_reg, prim_regs; worker.protocosmopopos) exactly
REGISTRY = re.compile(r"\b(NCT\d{8}|ISRCTN\d{8}|ACTRN\d{14}|ChiCTR[-A-Z]*\d{6,}|IRCT\d{6,}N?\d*|CTRI/\d{4}/\d{2,3}/\d{4,6}|"
                      r"DRKS\d{8}|NTR\d{3,5}|UMIN\d{9}|EudraCT\s*(?:No\.?|number)?:?\s*\d{4}-\d{6}-\d{2}|PACTR\d{15})\b")


def registry_ids(r):
    n = lambda x: re.sub(r"^EudraCT(No\.?|number)?:?", "EUDRACT", re.sub(r"\s+", "", x)).upper()
    return {n(a) for _, a in r["databanks"] if a and REGISTRY.fullmatch(a.strip())} | set(r["abstract_regs"])


def protocol_split(S, placebo=True):
    ids, recs, linked = load("ids")["map"], load("pubmed_records"), load("linked_pubmed_uncapped")
    par = {}

    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    regs = {pm: registry_ids(r) for pm, r in recs.items()}
    for pm in recs:
        find("P" + pm)
        for x in regs[pm]:
            par[find("P" + pm)] = find("R" + x)
    for n, xs in linked.items():
        for x in xs:
            par[find("P" + x)] = find("R" + n)
    members = collections.defaultdict(set)
    for x in list(par):
        members[find(x)].add(x)
    fid = {r: str(min(int(x[1:]) for x in m if x[0] == "P")) for r, m in members.items() if any(x[0] == "P" for x in m)}
    famof, drop = {}, collections.Counter()
    for pmc in S:
        pm = ids.get(pmc, {}).get("pmid")
        if pm not in recs:
            drop["no PubMed record"] += 1
        elif "Retracted Publication" in recs[pm]["pubtypes"]:
            drop["retracted"] += 1
        else:
            famof[pmc] = fid[find("P" + pm)]
    byfam = collections.defaultdict(list)
    for pmc, f in famof.items():
        byfam[f].append(pmc)
    assert max(r["year"] or 0 for r in recs.values()) < 2022  # step 1 is empty
    fp = {f: set().union(*(pairs_of(S[p], placebo) for p in ps)) for f, ps in byfam.items()}
    fk = {f: {k for p in ps for ks in S[p]["classes"].values() for k in ks} for f, ps in byfam.items()}
    owner = collections.defaultdict(set)
    for f, ps in fp.items():
        for x in ps:
            owner[x].add(f)
    panel, held = {}, []
    for x in sorted(owner, key=lambda x: sha(SEED + "|" + x)):
        if len(panel) >= 0.15 * len(byfam):
            break
        held.append(x)
        for f in owner[x]:
            panel[f] = "unseen drug pair"
    left = sorted({k for f in byfam if f not in panel for k in fk[f]}, key=lambda k: sha(SEED + "|" + k))
    hk = left[0]
    for f in byfam:
        if f not in panel:
            panel[f] = ("unseen class" if hk in fk[f] else
                        "train" if int(sha(SEED + "|" + f), 16) % 100 < 75 else "new family")
    # leak checks
    ident = {side: set().union(*({f} | members[find("P" + f)] for f in byfam if (panel[f] == "train") == side))
             for side in (True, False)}
    pmcs = {side: {p for p, f in famof.items() if (panel[f] == "train") == side} for side in (True, False)}
    assert not ident[True] & ident[False] and not pmcs[True] & pmcs[False], "L1/L2"
    trn = [f for f in byfam if panel[f] == "train"]
    assert not any(hk in fk[f] for f in trn), "L3: held-out class in training"
    assert not any(fp[f] & set(held) for f in trn), "L9: held-out pair in training"
    info = {"families": len(byfam), "dropped_articles": dict(drop), "distinct_pairs": len(owner),
            "pairs_held_out": len(held), "families_with_a_pair": sum(bool(x) for x in fp.values()),
            "class_held_out": hk, "panel_families": dict(collections.Counter(panel.values()))}
    return {p: (f, panel[f]) for p, f in famof.items()}, info


# ---------------------------------------------------------------- one split
def count(S, split, info, keep_near=False):
    train = {p: (S[p], f) for p, (f, side) in split.items() if side == "train"}
    test = {p: (S[p], f, side) for p, (f, side) in split.items() if side != "train"}
    assert not {f for _, f in train.values()} & {f for _, f, _ in test.values()}, "L1"
    res = {"split": info, "train_families": len({f for _, f in train.values()}), "queries": {}}
    dis_all, near_all = [], {}
    for q in QUERIES:
        ft = fit(q, train)
        assert info.get("class_held_out") not in ft["roster"], "L3"
        out, dis, near = heldout(q, ft, test)
        P = PROGS[q]
        res["queries"][q] = {
            "train_queries": ft["queries"], "rules": len(P), "min_train_errors": min(ft["err"]),
            "equally_supported": [show(P[i]) for i in ft["eq"]], "after_merging": [show(P[i]) for i in ft["merged"]],
            "gold_among_them": ft["gold"] in ft["eq"], "class_roster": len(ft["roster"]), "heldout": out,
            "rejected": sorted(({"rule": show(P[i]), "train_errors": ft["err"][i], "train_families_against": ft["sep"][i]}
                                for i in range(len(P)) if i not in ft["eq"]), key=lambda r: (r["train_families_against"], r["rule"]))}
        dis_all += [{"query": q, **d} for d in dis]
        near_all[q] = near
    return res, dis_all, near_all


def planted():
    """Two rules that agree on every training study and must differ on one held-out study with a combination arm."""
    def st(arms, classes):
        a = list(arms)
        s = {"contrasts": [("c", a[0], a[1], "o", "inc", "int")], "drugs": arms, "ambiguous": False, "classes": classes}
        s["adj"] = tables(s)
        return s
    single = lambda i: st({"x": ["d1"], "y": ["d2"]}, {"d1": ["K1"], "d2": ["K2"]})
    train = {f"t{i}": (single(i), f"T{i}") for i in range(5)}
    combo = st({"x": ["d1", "d2"], "y": ["d2"]}, {"d1": ["K1"], "d2": ["K2"]})
    ft = fit("Q2", train)
    out, dis, _ = heldout("Q2", ft, {"h1": (combo, "H1", "p"), "h2": (single(0), "H2", "p")})
    # K1 -> gold {d1}; the co-arm rule gives {d1, d2}. K2 -> gold {d2}; the co-arm rule gives {d1, d2}.
    assert len(ft["eq"]) == 4 and out["p"]["queries"] == 4 and out["p"]["disagree"] == 2, (ft["eq"], out)
    assert {d["pmcid"] for d in dis} == {"h1"} and out["p"]["families_disagree"] == 1 and out["p"]["disagree_merged"] == 0
    # with one combination study in training, the co-arm rule is ruled out and the disagreement disappears
    ft = fit("Q2", {**train, "t9": (combo, "T9")})
    assert len(ft["eq"]) == 2 and heldout("Q2", ft, {"h1": (combo, "H1", "p")})[0]["p"]["disagree"] == 0
    print("planted case ok: found 2 of 2 planted disagreements, 0 after a separating training study")


def main():
    planted()
    M = json.load(open(EV + "/mapping.json"))
    S = studies(M)
    ids, recs = load("ids")["map"], load("pubmed_records")
    pm = lambda p: ids.get(p, {}).get("pmid")
    name = lambda x: M["drugs"].get(x, {}).get("name", x)
    known = load("lemma1_train75")
    R, EX = {}, {}
    splits = [(f"census seed {s}", S, census_split(S, s)) for s in (0, 1, 2)] + [("protocol", S, protocol_split(S))]
    Sx = studies(M, how=("exact",))
    splits += [("check: exact names only, protocol", Sx, protocol_split(Sx)),
               ("check: placebo not in pairs, protocol", S, protocol_split(S, placebo=False))]
    for n, SS, (sp, info) in splits:
        R[n], dis, near = count(SS, sp, info)
        if n.startswith("census"):  # the census's own Q1 numbers must come back
            k, q = known["seeds"][n[-1]], R[n]["queries"]["Q1"]
            h = q["heldout"]["new family"]
            assert (q["train_queries"], h["queries"], h["families"], len(q["equally_supported"]), h["disagree"]) == (
                k["train_queries"], k["newfam_queries"], k["newfam_families"], k["equally_fitting_programs"],
                k["disagreement_queries"]), n
        ex = []
        for q in ("Q2", "S1", "Q1"):
            seen = set()
            for sep, i, pmc, panel, a, g, w in sorted(near[q], key=lambda x: (x[0], sha(x[2]))):
                if pmc in seen or len(seen) == 10:
                    continue
                seen.add(pmc)
                ex.append({"query": q, "pmid": pm(pmc), "pmcid": pmc, "panel": panel,
                           "arms": {x: [name(d) for d in ds] for x, ds in SS[pmc]["drugs"].items()},
                           "anchors": [name(x) for x in a], "gold_answer": [name(x) for x in g],
                           "rejected_rule": show(PROGS[q][i]), "its_answer": [name(x) for x in w],
                           "train_families_against_it": sep})
        EX[n] = {"disagreements": dis, "nearest_cases": ex}
        for q, r in R[n]["queries"].items():
            print(n, q, "equally supported", len(r["equally_supported"]), "min errors", r["min_train_errors"], r["heldout"])
    here = os.path.dirname(os.path.abspath(__file__)) + "/results"
    os.makedirs(here, exist_ok=True)
    json.dump(R, open(here + "/count.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    json.dump(EX, open(here + "/examples.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)


if __name__ == "__main__":
    planted() if sys.argv[1:] == ["planted"] else main()
