"""Verified facts, split and article text for the P2a count (PLAN.md sections 1 and 3). Offline.

  python3 facts.py     checks the pinned inputs and prints how many verified facts the text can support (no rule is run)
"""
import collections, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("P1E_OFFLINE", "1")
sys.path.insert(0, os.path.join(HERE, "..", "census"))
import count as c  # noqa: E402  (P1e's facts, questions, split and rules, unchanged)

TEXT = os.environ.get("P2A_TEXT", "/home/openclaw/research-agent/projects/tensor-logic-transformers/artifacts/p1e/tlt/data/"
                                  "evidence-inference/annotations/txt_files")
MAPPING_SHA = "555c0d57e52f7e9b61e446085184a4187419b39dcd4aa0fece44e0de19ef8e72"  # the file census/count.py reads
TOKEN = re.compile(r"[a-z0-9]+")
toks = lambda s: TOKEN.findall(s.lower())


def mapping():
    raw = open(c.EV + "/mapping.json", "rb").read()
    assert hashlib.sha256(raw).hexdigest() == MAPPING_SHA, "mapping.json is not the file P1e counted with"
    return json.loads(raw)


def text(pmc):
    fp = f"{TEXT}/PMC{pmc}.txt"
    return open(fp, encoding="utf-8", errors="replace").read() if os.path.exists(fp) else ""


def lexicon(M):
    """Drug names only: {first token: [(name tokens, drug)]}, longest first. No arm string and no matched term is used."""
    L = collections.defaultdict(list)
    for d, v in M["drugs"].items():
        t = tuple(toks(v["name"]))
        if t:
            L[t[0]].append((t, d))
    for xs in L.values():
        xs.sort(key=lambda x: (-len(x[0]), x))
    return dict(L)


def mentions(tokens, L):
    """[(start, end, drug)], left to right, longest name first, no overlaps. Two drugs with one name are both returned."""
    out, i, n = [], 0, len(tokens)
    while i < n:
        hit = 0
        for t, d in L.get(tokens[i], ()):
            if hit and len(t) < hit:
                break
            if tuple(tokens[i:i + len(t)]) == t:
                out.append((i, i + len(t), d))
                hit = len(t)
        i += hit or 1
    return out


def load():
    M = mapping()
    S = c.studies(M)
    split, info = c.protocol_split(S)
    return M, S, split, info


def main():
    M, S, split, info = load()
    L = lexicon(M)
    assert mentions(toks("Low dose aspirin, or placebo."), {"aspirin": [(("aspirin",), "A")], "placebo": [(("placebo",), "B")]}) \
        == [(2, 3, "A"), (4, 5, "B")]
    n = collections.defaultdict(collections.Counter)
    for p in sorted(split):
        s, side = S[p], split[p][1]
        if s["ambiguous"]:
            n[side]["articles with an ambiguous name (no class question)"] += 1
            continue
        T = text(p)
        found = {d for *_, d in mentions(toks(T), L)}
        n[side]["articles"] += 1
        n[side]["articles without text"] += not T
        n[side]["drugs named in the text"] += len(found)
        for a, ds in s["drugs"].items():
            arm = {d for *_, d in mentions(toks(a), L)}
            n[side]["arms"] += 1
            n[side]["arm-drug facts"] += len(ds)
            n[side]["  drug's name in the arm string"] += len(set(ds) & arm)
            n[side]["  only in the text"] += len(set(ds) & found - arm)
            n[side]["  in neither"] += len(set(ds) - found - arm)
            n[side]["drug named in the arm string but not a verified fact"] += len(arm - set(ds))
    for side, k in sorted(n.items()):
        print(side)
        for x, v in k.items():
            print(f"  {x}: {v}")


if __name__ == "__main__":
    main()
