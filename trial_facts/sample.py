"""Evidence Inference items and the 20% second-pass sample (protocol B3.2). Offline.

  python3 sample.py     recomputes the sample, checks it, writes ei/articles.tsv and ei/sample_families.txt

Families are the 3,086 groups of B1.3/B3.4 (smallest PMID as id). Sample: the lowest 20% of families by
sha256("tlt-p1-adj-2026-12-28|" + family id), that is round(0.2 * 3086) = 617 families.
Articles without a PubMed record have no family id and retracted articles are excluded (A8), both as in P1e. They are
listed with that status and nobody reads them. An article without a text file can't be read either.
"""
import collections, csv, hashlib, json, os

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
CENSUS = os.environ.get("P1A_CENSUS", "/srv/hive-evidence/t-2026-12-28-tlt-p1a-protocol-census/census")
EI = os.environ.get("EI_ANNOTATIONS", "/home/openclaw/research-agent/projects/tensor-logic-transformers/artifacts/p1e/tlt/"
                                      "data/evidence-inference/annotations")
SHA = {"prompts_merged.csv": "0d70d9e1e78d113fdbbd4919310eab7768d6a328368f7d8f9d5a3b48f99c25d3",
       "annotations_merged.csv": "a5dd1a3583e5105a0f77d3e1c695008879859425c9a93dfbc07054ef462e0255"}
SALT = "tlt-p1-adj-2026-12-28|"
key = lambda f: hashlib.sha256((SALT + f).encode()).hexdigest()


def table(name):
    assert hashlib.sha256(open(f"{EI}/{name}", "rb").read()).hexdigest() == SHA[name], name
    return list(csv.DictReader(open(f"{EI}/{name}", newline="", encoding="utf-8")))


def text_path(pmc):
    return f"{EI}/txt_files/PMC{pmc}.txt"


def sample():
    fam = json.load(open(CENSUS + "/out_rev3/groups_rev3.json"))
    fs = sorted(set(fam.values()), key=key)
    assert len(fs) == 3086
    s = fs[:round(0.2 * len(fs))]
    assert len(s) == 617
    return fam, s


def articles():
    """[{pmcid, pmid, family, prompts, in_sample, status}] in PMCID order."""
    fam, s = sample()
    ids = json.load(open(CENSUS + "/out_rev2/ids.json"))["map"]
    rec = json.load(open(CENSUS + "/out_rev2/pubmed_records.json"))
    n, S, out = collections.Counter(p["PMCID"] for p in table("prompts_merged.csv")), set(s), []
    for k in sorted(n, key=int):
        pm = ids.get(k, {}).get("pmid")
        f = fam.get(pm)
        status = ("no family id" if f is None else "retracted" if "Retracted Publication" in rec[pm]["pubtypes"]
                  else "no text" if not os.path.exists(text_path(k)) else "read")
        out.append({"pmcid": k, "pmid": pm or "", "family": f or "", "prompts": n[k],
                    "in_sample": int(f in S), "status": status})
    return out, s


def main():
    a, s = articles()
    os.makedirs(HERE + "/ei", exist_ok=True)
    with open(HERE + "/ei/articles.tsv", "w", newline="") as f:
        w = csv.DictWriter(f, list(a[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(a)
    open(HERE + "/ei/sample_families.txt", "w").write("".join(x + "\n" for x in s))
    for name, rows in (("all", a), ("sample", [r for r in a if r["in_sample"]])):
        c, q = collections.Counter(), collections.Counter()
        for r in rows:
            c[r["status"]] += 1
            q[r["status"]] += r["prompts"]
        print(name, "articles", dict(c), "prompts", dict(q), "families", len({r["family"] for r in rows} - {""}))


if __name__ == "__main__":
    main()
