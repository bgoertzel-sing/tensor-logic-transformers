"""Agreement, kappa, the 0.8 rule and gold for the trial facts (protocol B3.2, B3.7). Standard library only.

  python3 trial_score.py ei    --a DIR --b DIR --families ei/articles.tsv --out gold.json
  python3 trial_score.py later --a DIR --b DIR --out gold.json
  python3 trial_score.py check DIR      for readers: is this filled packet complete and in the fixed form? Compares nothing.

A DIR holds one reader pass: arms*.tsv and prompts*.tsv. In `ei`, pass A covers everything and pass B the sample. In
`later`, both cover everything. Items must match exactly, otherwise the script stops.

Kappa = (Po - Pe) / (1 - Pe). Po is the share of items on which the readers agree. Pe is the share of agreements when
A's value of one item is set against B's value of every item. For plain categories this is Cohen's kappa. The same
formula also works where agreement is not plain equality (receives, evidenceSpan). `unknown` counts as a value.
If Pe is 1 (both readers gave one and the same value everywhere) kappa is undefined, and the relation does not pass.

Units: arm identity is scored on pairs of strings of one article (same / different / overlap / none / unknown),
because a reader's arm numbers carry no meaning. In `later` the numbers are the registry's, so each string's arm is
compared directly. receives: one string. All others: one prompt.
"""
import argparse, collections, csv, glob, itertools, json, re, sys

LIMIT = 0.8
REL = ["arm", "receives", "contrast", "endpoint", "time", "polarity", "evidence"]  # later adds registry_outcome
TRI = {"true", "false", "unknown"}
POL = {"increased", "decreased", "no difference", "unknown"}
UNIT = {"min": ("min", 1), "h": ("min", 60), "d": ("min", 1440), "wk": ("min", 10080), "mo": ("mo", 1), "y": ("mo", 12)}
TIME = re.compile(r"(\d+(?:\.\d+)?)(?:-(\d+(?:\.\d+)?))? (min|h|d|wk|mo|y) after ([a-z][a-z-]*)")
SPAN = re.compile(r"\d+-\d+(;\d+-\d+){0,2}")
ARM = re.compile(r"A[1-9]\d*(\+A[1-9]\d*)*")
parts = lambda s: [x.strip() for x in s.split(";") if x.strip()]


def spans(s):
    out = [tuple(map(int, x.split("-"))) for x in parts(s)]
    assert all(a < b for a, b in out), f"empty or reversed span {s!r}"
    return out


def time_value(s):
    """Canonical form: 'unknown', 'none', or a frozenset of times."""
    if s in ("unknown", "none"):
        return s
    out = set()
    for x in parts(s):
        if x in ("baseline", "end of treatment"):
            out.add(x)
            continue
        m = TIME.fullmatch(x)
        assert m, f"time not in the fixed form: {x!r}"
        base, k = UNIT[m[3]]
        lo, hi = float(m[1]) * k, float(m[2]) * k if m[2] else None
        assert hi is None or lo < hi, f"reversed window {x!r}"
        out.add((lo, hi, base, m[4]))
    assert out, "empty time"
    return frozenset(out)


def receives_value(s):
    if s in ("unknown", "none"):
        return s
    v = frozenset(" ".join(re.findall(r"[^\W_]+", x.lower())) for x in parts(s))
    assert v and "" not in v, f"empty list of interventions {s!r}"
    return v


def same_receives(a, b):
    """Equal lists, or a one-to-one match in which the words of one name are all in the other ('drug x', 'oral drug x')."""
    if isinstance(a, str) or isinstance(b, str) or len(a) != len(b):
        return a == b
    fits = lambda x, y: set(x.split()) <= set(y.split()) or set(y.split()) <= set(x.split())
    return any(all(map(fits, a, p)) for p in itertools.permutations(b)) if len(a) <= 6 else a == b


def same_evidence(a, b):
    if a[1] is None or b[1] is None:
        return a[1] is b[1]
    return a[0] == b[0] and any(x < v and u < y for x, y in a[1] for u, v in b[1])


def pair_value(x, y):
    if "unknown" in (x, y):
        return "unknown"
    if "none" in (x, y):
        return "none"
    x, y = set(x.split("+")), set(y.split("+"))
    return "same" if x == y else "overlap" if x & y else "different"


def read(folder):
    """One pass as {'arms': {(pmcid, string_id): row}, 'prompts': {(pmcid, prompt): row}}, checked row by row."""
    out = {}
    for kind, key in (("arms", "string_id"), ("prompts", "prompt")):
        out[kind] = {}
        files = sorted(glob.glob(f"{folder}/**/{kind}*.tsv", recursive=True))
        assert files, f"no {kind} sheet in {folder}"
        for fp in files:
            for r in csv.DictReader(open(fp, newline="", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
                if not r[{"arms": "string", "prompts": "outcome"}[kind]]:  # unused row of a later-period sheet
                    assert not any(v for c, v in r.items() if c not in ("pmcid", key)), f"{fp}: half-filled row {r}"
                    continue
                k = (r["pmcid"], r[key])
                assert k not in out[kind], f"{k} is in two sheets"
                try:
                    check(kind, r)
                except (AssertionError, KeyError, ValueError) as e:
                    raise AssertionError(f"{fp} {k}: {e}") from None
                out[kind][k] = r
    ids = set(out["arms"])
    for (p, _), r in out["prompts"].items():
        assert {(p, r["int"]), (p, r["cmp"])} <= ids, f"{p}: a prompt names a string that is not in the arms sheet"
        for c in ("int", "cmp"):
            if out["arms"][p, r[c]]["arm"] in ("none", "unknown"):
                assert r["contrast"] == "unknown", f"{p} {r['prompt']}: contrast given, but an arm is none or unknown"
    return out


def check(kind, r):
    def pointer(col, at):
        if r[col] not in ("none", "unknown"):
            assert SPAN.fullmatch(r[at]), f"{col} has a value but no pointer"
            spans(r[at])
    if kind == "arms":
        assert r["arm"] in ("none", "unknown") or ARM.fullmatch(r["arm"]), f"arm {r['arm']!r}"
        receives_value(r["receives"])
        pointer("arm", "arm_at")
        pointer("receives", "receives_at")
        return
    assert r["contrast"] in TRI and r["endpoint"] in TRI, "contrast or endpoint is not true, false or unknown"
    time_value(r["time"])
    for c in ("contrast", "endpoint", "time"):
        pointer(c, c + "_at")
    if r["contrast"] == "false":
        assert r["endpoint"] == r["time"] == "unknown", "contrast is false, so endpoint and time must be unknown"
    if "polarity" not in r:  # pass A of Evidence Inference: added later from the EI annotators
        return
    assert r["polarity"] in POL, f"polarity {r['polarity']!r}"
    if "registry_outcome" in r:
        assert re.fullmatch(r"O[1-9]\d*|none|unknown", r["registry_outcome"]), f"registry_outcome {r['registry_outcome']!r}"
    if r["polarity"] == "unknown":
        assert not r["evidence"], "evidence without polarity"
    elif not (r.get("from_ei") and not r["evidence"]):
        assert SPAN.fullmatch(r["evidence"]) or r.get("from_ei"), "polarity without evidence"
        spans(r["evidence"])


def values(P, registry_arms=False):
    """{relation: {item: value}}"""
    V = {k: {} for k in REL}
    by = collections.defaultdict(list)
    for (p, s), r in P["arms"].items():
        by[p].append((s, r["arm"]))
        V["receives"][p, s] = receives_value(r["receives"])
    if registry_arms:
        V["arm"] = {(p, s): "+".join(sorted(x.split("+"))) for p, xs in by.items() for s, x in xs}
        by = {}
    for p, xs in by.items():
        for (s, x), (t, y) in itertools.combinations(sorted(xs), 2):
            V["arm"][p, s, t] = pair_value(x, y)
    for k, r in P["prompts"].items():
        V["contrast"][k], V["endpoint"][k], V["polarity"][k] = r["contrast"], r["endpoint"], r["polarity"]
        V["time"][k] = time_value(r["time"])
        if registry_arms:
            V.setdefault("registry_outcome", {})[k] = r["registry_outcome"]
        V["evidence"][k] = (k[0], tuple(spans(r["evidence"])) if r["evidence"] else None)
    return V


AGREE = {"receives": same_receives, "evidence": same_evidence}


def kappa(a, b, agree=lambda x, y: x == y):
    """(n, Po, Pe, kappa or None) for two equally long lists."""
    n = len(a)
    assert n == len(b) and n, "no items"
    po = sum(agree(x, y) for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    hits = sum(i * j for x, i in ca.items() for y, j in cb.items() if agree(x, y))
    return n, po, hits / n**2, None if hits == n * n else (po - hits / n**2) / (1 - hits / n**2)


def score(A, B, sample=None, registry_arms=False):
    """sample: set of PMCIDs both read (ei), or None if both read everything (later). Returns (report, gold)."""
    a, b, rep, gold = values(A, registry_arms), values(B, registry_arms), {}, {}
    for r in a:
        want = {k for k in a[r] if sample is None or k[0] in sample}
        assert want == set(b[r]), f"{r}: the readers have different items, e.g. {sorted(want ^ set(b[r]))[:3]}"
        ks, eq = sorted(want), AGREE.get(r, lambda x, y: x == y)
        n, po, pe, k = kappa([a[r][x] for x in ks], [b[r][x] for x in ks], eq)
        ok = k is not None and k >= LIMIT
        top = collections.Counter(str(a[r][x]) for x in ks).most_common(1)[0][1] / n
        rep[r] = {"items": n, "agreement": po, "chance": pe, "kappa": k, "largest_share_A": top, "usable": ok}
        gold[r] = {x: v if ok and (x not in want or eq(v, b[r][x])) else "unknown" for x, v in a[r].items()}
        if r == "evidence":
            gold[r] = {x: "unknown" if v == "unknown" or v[1] is None else v[1] for x, v in gold[r].items()}
        rep[r]["gold_known"] = sum(v != "unknown" for v in gold[r].values())
    return rep, gold


def check_folder(d):
    """Every row in the fixed form, and every pointer inside its text."""
    P, size = read(d), {}
    for kind, cols in (("arms", ("arm_at", "receives_at")), ("prompts", ("contrast_at", "endpoint_at", "time_at", "evidence"))):
        for (p, i), r in P[kind].items():
            if p not in size:
                fp = glob.glob(f"{d}/texts/PMC{p}.*")
                assert len(fp) == 1, f"no text for PMC{p}"
                size[p] = len(open(fp[0], encoding="utf-8", newline="").read())
            for c in cols:
                assert all(e <= size[p] for _, e in spans(r.get(c) or "")), f"PMC{p} {i}: {c} points outside the text"
    print(len(P["arms"]), "strings and", len(P["prompts"]), "prompts are complete and in the fixed form")


def main():
    if sys.argv[1:2] == ["check"]:
        return check_folder(sys.argv[2])
    p = argparse.ArgumentParser()
    p.add_argument("scope", choices=["ei", "later"])
    for x in ("--a", "--b", "--out"):
        p.add_argument(x, required=True)
    p.add_argument("--families")
    p = p.parse_args()
    s = None
    if p.scope == "ei":
        s = {r["pmcid"] for r in csv.DictReader(open(p.families), delimiter="\t")
             if r["in_sample"] == "1" and r["status"] == "read"}
    rep, gold = score(read(p.a), read(p.b), s, p.scope == "later")
    plain = lambda v: sorted(map(str, v)) if isinstance(v, frozenset) else v
    json.dump({"report": rep, "gold": {r: {"|".join(k): plain(v) for k, v in g.items()} for r, g in gold.items()}},
              open(p.out, "w"), indent=1, sort_keys=True)
    for r, x in rep.items():
        k = "undefined" if x["kappa"] is None else f"{x['kappa']:.3f}"
        print(f"{r:16} items {x['items']:5} agreement {x['agreement']:.3f} kappa {k} "
              f"{'usable' if x['usable'] else 'NOT USED: all unknown'}  gold known {x['gold_known']}")


if __name__ == "__main__":
    main()
