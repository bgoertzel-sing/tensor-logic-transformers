"""P1d step 2: families, scripted exclusions M1-M4, the second-pass sample, and the curators' source packets.

Rules: results_p1d/arm_CURATION_RULES.md. No network. The candidates file holds ids, reasons and counts only.
The packets hold registry and article text, so they are written to the evidence folder and never to the repository.

Usage: python arm_candidates.py --census CENSUS_DIR --ctgov DIR --texts TXT_DIR --packets DIR --out JSON
"""
import argparse
import collections
import glob
import gzip
import hashlib
import json
import math
import os
import re

SEED = hashlib.sha256(b"tlt-p1-split-2026-12-28").hexdigest()
REG = re.compile(r"\b(NCT\d{8}|ISRCTN\d{8}|ACTRN\d{14}|ChiCTR[-A-Z]*\d{6,}|IRCT\d{6,}N?\d*|CTRI/\d{4}/\d{2,3}/\d{4,6}|"
                 r"DRKS\d{8}|NTR\d{3,5}|UMIN\d{9}|EudraCT\s*(?:No\.?|number)?:?\s*\d{4}-\d{6}-\d{2}|PACTR\d{15})\b")
KEY = re.compile(r"random|allocat|assign|receiv|arm\b|arms\b|group|placebo|control|crossover|cross-over|dose", re.I)
EXCERPT = 3000


def h(*parts):
    return hashlib.sha256("|".join((SEED,) + parts).encode()).hexdigest()


def norm_reg(s):
    s = re.sub(r"\s+", "", s)
    return re.sub(r"^EudraCT(No\.?|number)?:?", "EUDRACT", s).upper()


def prim_regs(r):
    """Same rule as the census (census.py prim_regs)."""
    return set(norm_reg(a) for _, a in r["databanks"] if a and REG.fullmatch(a.strip())) | set(r["abstract_regs"])


class DSU:
    def __init__(self):
        self.p = {}

    def f(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        self.p[self.f(a)] = self.f(b)


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def excerpts(text, terms):
    """Title and abstract, then the body paragraphs that best describe the arms, with character offsets."""
    m = re.search(r"(?m)^BODY", text)
    cut = m.start() if m else min(len(text), 3000)
    out = [{"offset": 0, "text": text[:min(cut, 3500)]}]
    paras = []
    for p in re.finditer(r"[^\n]+", text[cut:]):
        t = p.group(0)
        if len(t) < 60:
            continue
        score = len(KEY.findall(t)) + 3 * sum(w in t.lower() for w in terms)
        paras.append((score / math.sqrt(1 + len(t) / 400), cut + p.start(), t))
    used, pick = 0, []
    for s, o, t in sorted(paras, key=lambda x: (-x[0], x[1])):
        if used >= EXCERPT or s <= 0:
            break
        t = t[:1200]
        pick.append({"offset": o, "text": t})
        used += len(t)
    return out + sorted(pick, key=lambda x: x["offset"])


def main():
    ap = argparse.ArgumentParser()
    for k in ("census", "ctgov", "texts", "packets", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    recs = json.load(open(a.census + "/out_rev2/pubmed_records.json"))
    linked = json.load(open(a.census + "/out_rev3/linked_pubmed_uncapped.json"))
    studies, alias = {}, {}
    for f in sorted(glob.glob(a.ctgov + "/batch*.json.gz")):
        for s in json.load(gzip.open(f))["studies"]:
            im = s["protocolSection"]["identificationModule"]
            studies[im["nctId"]] = s
            for x in im.get("nctIdAliases", []):
                alias[x] = im["nctId"]
    canon = lambda x: alias.get(x, x)

    d = DSU()
    arts = collections.defaultdict(set)
    for pm, r in recs.items():
        d.f("P" + pm)
        for x in prim_regs(r):
            d.u("P" + pm, "R" + canon(x))
            arts[canon(x)].add(pm)
    for n, xs in linked.items():
        for x in xs:
            d.u("P" + x, "R" + canon(n))
    pmids = collections.defaultdict(list)
    for x in list(d.p):
        if x[0] == "P":
            pmids[d.f(x)].append(x[1:])

    def arms(n):
        return studies[n]["protocolSection"].get("armsInterventionsModule", {}).get("armGroups", [])

    two = sorted(n for n in studies if len(arms(n)) == 2 and all(x.get("interventionNames") for x in arms(n)))
    fams = collections.defaultdict(list)
    for n in two:
        fams[d.f("R" + n)].append(n)

    def text_path(pm):
        x = str(recs[pm].get("pmcid") or "").replace("PMC", "")
        p = os.path.join(a.texts, "PMC%s.txt" % x)
        return p if x and os.path.exists(p) else None

    rows = []
    for root, ncts in fams.items():
        n, ps = min(ncts), pmids[root]
        withtext = sorted((p for p in arts[n] if text_path(p)), key=int)
        A = arms(n)
        reason = None
        if any("Retracted Publication" in recs[p]["pubtypes"] for p in ps if p in recs):
            reason = "M1"
        elif not withtext:
            reason = "M2"
        elif norm(A[0]["label"]) == norm(A[1]["label"]):
            reason = "M3"
        elif set(map(norm, A[0]["interventionNames"])) == set(map(norm, A[1]["interventionNames"])):
            reason = "M4"
        rows.append({"family": str(min(map(int, ps))) if ps else "none-" + n, "nct": n, "two_arm_ncts": sorted(ncts),
                     "pmid": withtext[0] if withtext else None,
                     "pmcid": recs[withtext[0]]["pmcid"] if withtext else None,
                     "last_update": studies[n]["protocolSection"]["statusModule"].get("lastUpdatePostDateStruct", {}).get("date"),
                     "excluded": reason})
    rows.sort(key=lambda r: r["family"])
    assert len({r["family"] for r in rows}) == len(rows), "family ids collide"
    left = [r for r in rows if not r["excluded"]]
    k = max(12, math.ceil(len(left) / 4))
    sample = {r["family"] for r in sorted(left, key=lambda r: h("second", r["family"]))[:k]}
    os.makedirs(a.packets, exist_ok=True)
    for r in left:
        r["second_pass"] = r["family"] in sample
        p = text_path(r["pmid"])
        text = open(p, encoding="utf-8", errors="replace").read()
        A = arms(r["nct"])
        words = set()
        for arm in A:
            for nm in arm["interventionNames"]:
                words |= {w for w in re.findall(r"[a-z]{5,}", nm.split(":", 1)[-1].lower())}
        ps = studies[r["nct"]]["protocolSection"]
        pk = {"family": r["family"], "nct": r["nct"], "pmid": r["pmid"], "pmcid": r["pmcid"],
              "title": ps["identificationModule"].get("briefTitle"),
              "design": ps.get("designModule", {}).get("designInfo", {}),
              "arms": [{"path": "protocolSection.armsInterventionsModule.armGroups[%d]" % i, "label": x["label"],
                        "type": x.get("type"), "description": x.get("description"),
                        "interventions": x["interventionNames"]} for i, x in enumerate(A)],
              "article_chars": len(text), "article_sha256": hashlib.sha256(text.encode()).hexdigest(),
              "article": excerpts(text, words)}
        json.dump(pk, open(os.path.join(a.packets, r["family"] + ".json"), "w"), indent=1, ensure_ascii=False)
    counts = {"two_arm_records": len(two), "families": len(rows), "records_not_used_same_family": len(two) - len(rows),
              "excluded": dict(sorted(collections.Counter(r["excluded"] for r in rows if r["excluded"]).items())),
              "to_screen": len(left), "second_pass_sample": k}
    json.dump({"seed_sha256": SEED, "counts": counts, "families": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
