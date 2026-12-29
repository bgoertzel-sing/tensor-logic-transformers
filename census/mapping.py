"""Accept or refuse RxNorm approximate matches for the segmented terms. Reads no labels, splits or outcomes.

Rule: only candidates that are an RxNorm ingredient (IN), precise ingredient (PIN) or brand (BN) are considered.
  exact   the candidate's name equals the term
  subset  IN or PIN only: every word of the name is in the term, and the name has at least 4 letters and isn't only
          words from GENERIC
  fuzzy   IN or PIN only: spelling similarity of at least 0.88, both have at least 7 letters, and words shorter than
          4 letters are the same in both (so "coenzyme q" is not coenzyme A), and every word of the term is close to
          a word of the name (so Elaeagnus angustifolia is not Lavandula angustifolia)
The candidate most similar to the term wins. A tie between different ingredient sets is ambiguous (treated as unknown).
After a match, the words of the term it did not use are looked up again, so "cyclophosphamide methotrexate" gives both.
A term with a word from BLOCK names a class, a target or a measurement, not a drug, and is refused.
"""
import difflib, re
from rxnav import candidates, get

BLOCK = set("""antagonist antagonists inhibitor inhibitors blocker blockers agonist agonists receptor receptors antibody
antibodies deficiency deficient level levels free placebo sham dummy vehicle diet dietary meal meals food foods rich
analogue analogues analog analogs naive resistant resistance induced concentration concentrations status
blood serum monitor monitors monitoring intake consumption drinkers impressions
laser diode post posts bur burs mask masks wool seton cement cements body
surgery exhaled algorithm regulation lowering creatinine lipopolysaccharide""".split())
# too general to identify a drug when they are only part of a longer term
GENERIC = set("""sulfate phosphate chloride sodium potassium acetate citrate fiber cotton cellulose diamond aluminum
barium lead ethylene""".split())
PLACEBO = re.compile(r"\b(placebo|placebos|sham|dummy)\b")


def words(s):
    """Letters and digits are separate words, so "q10" and "Q 10" are the same."""
    return re.findall(r"[a-z]+|[0-9]+", s.lower())


def short(ws):
    return {w for w in ws if len(w) < 4}


def alike(tw, nw):
    """Every word of the term is close to a word of the name, or the two differ only in spacing."""
    return "".join(tw) == "".join(nw) or all(
        max(difflib.SequenceMatcher(None, a, b).ratio() for b in nw) >= 0.8 for a in tw)


def concepts():
    r = get("allconcepts.json", "minConceptGroup", tty="IN PIN BN")
    return {c["rxcui"]: (c["name"], c["tty"]) for c in r["minConceptGroup"]["minConcept"]}


def ingredients(rxcui, tty):
    if tty == "IN":
        return (rxcui,)
    r = get(f"rxcui/{rxcui}/related.json", "relatedGroup", tty="IN")
    return tuple(sorted(p["rxcui"] for g in r["relatedGroup"].get("conceptGroup") or []
                        for p in g.get("conceptProperties") or []))


def accepted(term, C):
    """[(similarity, how, rxcui, matched name)], best first. No network beyond the cached approximate match."""
    tw = words(term)
    if not tw or set(tw) & BLOCK:
        return []
    t, out = " ".join(tw), {}
    for c in candidates(term):
        if c["rxcui"] not in C:
            continue
        name, tty = C[c["rxcui"]]
        for nm in sorted({name, c.get("name") or name}):  # sorted: same recorded spelling on every run
            nw = words(nm)
            n = " ".join(nw)
            if not n:
                continue
            sim = difflib.SequenceMatcher(None, t, n).ratio()
            how = None
            if n == t:
                how = "exact"
            elif tty != "BN" and set(nw) <= set(tw) and not set(nw) <= GENERIC and len(re.sub("[^a-z]", "", n)) >= 4:
                how = "subset"
            elif tty != "BN" and sim >= 0.88 and min(len(t), len(n)) >= 7 and short(tw) == short(nw) and alike(tw, nw):
                how = "fuzzy"
            if how and (c["rxcui"] not in out or sim > out[c["rxcui"]][0]):
                out[c["rxcui"]] = (sim, how, c["rxcui"], nm)
    return sorted(out.values(), key=lambda x: (-x[0], x[2]))


def map_term(term, C):
    """('matched', ingredient rxcuis, how, name) | ('ambiguous', ...) | ('unmatched', (), '', '')"""
    a = accepted(term, C)
    if not a:
        return ("unmatched", (), "", "")
    top = [x for x in a if x[0] >= a[0][0] - 1e-9]
    ing = {ingredients(x[2], C[x[2]][1]) for x in top} - {()}
    if not ing:
        return ("unmatched", (), "", "")
    if len(ing) > 1:
        return ("ambiguous", tuple(sorted({i for s in ing for i in s})), a[0][1], a[0][3])
    return ("matched", ing.pop(), a[0][1], a[0][3])


def map_all_drugs(term, C):
    """Every (looked-up term, status, drugs, how, name) in a term: match, remove the matched words, look up the rest."""
    out = []
    while len(re.sub("[^a-z]", "", term)) >= 4:
        m = map_term(term, C)
        if m[0] == "unmatched":
            break
        out.append((term,) + m)
        if m[2] != "subset":
            break
        used = set(words(m[3]))
        term = " ".join(w for w in words(term) if w not in used)
    return out


def atc4(rxcui):
    r = get("rxclass/class/byRxcui.json", None, rxcui=rxcui, relaSource="ATC")
    return sorted({(d["rxclassMinConceptItem"]["classId"], d["rxclassMinConceptItem"]["className"])
                   for d in (r.get("rxclassDrugInfoList") or {}).get("rxclassDrugInfo") or []
                   if d["minConcept"]["rxcui"] == rxcui and len(d["rxclassMinConceptItem"]["classId"]) == 5})
