"""PubMed metadata of the searched records, without title or abstract (deviation D10, review 1 finding 1).

  python3 pubmeta.py fetch <pubmed.jsonl>   publication types, MeSH headings and chemicals of every record -> cache/pubmeta.json
  python3 pubmeta.py check                  offline: every randomised or controlled trial with two or more drugs, or
                                            MeSH "Drug Therapy, Combination", must have a row in design_table.tsv
"""
import csv, json, os, re, sys, urllib.parse
import xml.etree.ElementTree as ET
from search import get

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = HERE + "/cache/pubmeta.json"
TRIAL = {"Randomized Controlled Trial", "Controlled Clinical Trial", "Clinical Trial", "Multicenter Study",
         "Clinical Trial, Phase II", "Clinical Trial, Phase III", "Clinical Trial, Phase IV", "Comparative Study"}


def fetch(path):
    ids = sorted({json.loads(l)["pmid"] for l in open(path) if l.strip()})
    out = {}
    for k in range(0, len(ids), 100):
        x = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi", urllib.parse.urlencode(
            {"db": "pubmed", "retmode": "xml", "id": ",".join(ids[k:k + 100])}).encode())
        for a in ET.fromstring(x).findall(".//PubmedArticle"):    # only these three fields are kept
            out[a.findtext(".//PMID")] = {
                "pubtypes": sorted({p.text for p in a.findall(".//PublicationType")}),
                "mesh": sorted({m.text for m in a.findall(".//MeshHeading/DescriptorName")}),
                "chemicals": sorted({c.text for c in a.findall(".//Chemical/NameOfSubstance")})}
    json.dump(out, open(CACHE, "w"), indent=1, sort_keys=True)
    print("records", len(ids), "with metadata", len(out))


def in_table():
    s = set()
    for r in csv.DictReader(open(HERE + "/design_table.tsv"), delimiter="\t"):
        s |= set(re.findall(r"\b\d{7,8}\b", r["id"] + " " + r["linked"]))
    return s


def candidates(meta):
    """Trials that may hold a combination contrast, by metadata alone."""
    return sorted(p for p, m in meta.items() if set(m["pubtypes"]) & TRIAL and
                  ("Drug Therapy, Combination" in m["mesh"] or len(m["chemicals"]) >= 2))


def check():
    meta = json.load(open(CACHE))
    miss = [p for p in candidates(meta) if p not in in_table()]
    print("pubmed records", len(meta), "trial candidates by metadata", len(candidates(meta)), "without a row", len(miss), miss)
    return miss


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    else:
        sys.exit(1 if check() else 0)
