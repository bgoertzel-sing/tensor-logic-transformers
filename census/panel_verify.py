"""Second computation of the panel's figures by plain set logic. Does not use panel.py, the rule runner, fit or heldout.

  python3 panel_verify.py      compares with results_panel/panel.json and stops on any difference

Shared with the first computation: the facts table and the protocol split of count.py.
"""
import collections, itertools, json, os, random
import count as c

HERE = os.path.dirname(os.path.abspath(__file__)) + "/results_panel"
R = json.load(open(HERE + "/panel.json"))
M = json.load(open(c.EV + "/mapping.json"))
S = c.studies(M)
split, _ = c.protocol_split(S)
K = {d: frozenset(k for k, _ in v["atc4"]) for d, v in M["drugs"].items()}

# removed families: an arm holds two drugs with unequal class sets
mixed = {f for p, (f, x) in split.items() if x == "train"
         and any(K[a] != K[b] for ds in S[p]["drugs"].values() for a in ds for b in ds)}
assert mixed == set(open(HERE + "/removed_families.txt").read().split()) and len(mixed) == R["removed"]["families"]


def questions(p):
    """(right answer, broader answer) for each class present in the article."""
    s = S[p]
    if s["ambiguous"]:
        return
    arms = [set(ds) for ds in s["drugs"].values()]
    drugs = set().union(*arms)
    for k in set().union(*(K[d] for d in drugs)) if drugs else ():
        right = {d for d in drugs if k in K[d]}
        yield right, set().union(*(a for a in arms if a & right))


for name, gone in (("panel", mixed), ("natural", set())):
    r = R[name]
    size, fams, wrong, against = collections.Counter(), set(), 0, set()
    for p, (f, x) in split.items():
        if x != "train" or f in gone or S[p]["ambiguous"] or not any(S[p]["drugs"].values()):
            continue
        fams.add(f)
        size["gold_empty"] += 1  # one absent class per article that is asked anything
        for a, b in questions(p):
            size["gold_single" if len(a) == 1 else "gold_multiple"] += 1
            if a != b:
                wrong += 1
                against.add(f)
    q = r["class_question"]
    assert len(fams) == q["families"] and all(size[k] == q[k] for k in ("gold_empty", "gold_single", "gold_multiple")), (name, size)
    for e in r["errors"].values():
        assert (e["inexact"], e["families"]) == ((0, 0) if e["rule"] == "right" else (wrong, len(against))), (name, e)
    print(name, "training side:", len(fams), "families,", dict(size), "| broader rule wrong on", wrong, "queries in", len(against), "families")
    held = collections.defaultdict(lambda: [0, set()])
    for p, (f, x) in split.items():
        if x != "train":
            for a, b in questions(p):
                if a != b:
                    held[x][0] += 1
                    held[x][1].add(f)
    got = {x: {"queries": n, "families": len(fs)} for x, (n, fs) in held.items()}
    assert got == r["rules_differ"], (got, r["rules_differ"])
    print("  held-out queries on which the rules differ:", got)

# breadth of the designed arms: build them (up to 3 drugs), or sample them (4 drugs)
cl = {d: K[d] for p, (f, x) in split.items() if x == "train" and f not in mixed and not S[p]["ambiguous"]
      for ds in S[p]["drugs"].values() for d in ds if K[d]}
bit = {k: 1 << i for i, k in enumerate(sorted(set().union(*cl.values())))}
V = [(sum(bit[k] for k in ks), len(ks)) for _, ks in sorted(cl.items())]
right = broad = 0
row = {x["weakness"]: x for x in R["panel"]["picks"]}
for m in (1, 2, 3):
    for ds in itertools.combinations(V, m):
        u = 0
        for b, n in ds:
            u |= b
            right += n
        broad += m * bin(u).count("1")
    if m > 1:
        w = row[f"on (a), arms of up to {m} drugs"]
        assert (w["breadth"]["right"], w["breadth"]["broader"]) == (right, broad), (m, right, broad)
        print(f"designed arms of up to {m} drugs, built one by one: right {right}, broader {broad}, ratio {broad / right:.4f}")
rnd, a, b = random.Random(0), 0, 0
for _ in range(200000):
    ds = rnd.sample(V, 4)
    u = 0
    for x, n in ds:
        u |= x
        a += n
    b += 4 * bin(u).count("1")
w4, w3 = row["on (a), arms of up to 4 drugs"]["breadth"], row["on (a), arms of up to 3 drugs"]["breadth"]
exact = (w4["broader"] - w3["broader"]) / (w4["right"] - w3["right"])
assert abs(b / a - exact) < 0.01, (b / a, exact)
print(f"arms of exactly 4 drugs: ratio {exact:.4f} by formula, {b / a:.4f} in 200,000 sampled arms")

# picks on the panel: the rules tie, so the soft weights equal the prior (Proposition 2)
for x in R["panel"]["picks"]:
    g, h = (1, 1) if x["breadth"] is None else (1 + x["breadth"]["right"], 1 + x["breadth"]["broader"])
    share = 2 * g / (2 * g + h)
    pick = "right" if share > 0.5 else "broader"
    assert x["hard"] == "right" and all(s["pick"] == pick and abs(s["weight"]["right"] - share) < 1e-5 for s in x["soft"]), x
    print(f"{x['weakness']}: hard right, soft {pick}, weight of the right rule {share:.6f}")
print("second computation agrees")
