"""Leak check L8 (protocol B4): is one trial registered under two ids, with its reports in two different families?

Reads ClinicalTrials.gov secondary ids for the census's NCT ids (API v2, cached, generic client name) and lists pairs of
Evidence Inference articles that share a trial this way but are not joined by the registry-id rule of B3.4.
Reports only: it changes no family and no split. Uses no labels and no drug mapping.
"""
import gzip, json, os, re, time, urllib.parse, urllib.request
from count import load, registry_ids
from rxnav import EV, OFFLINE

FOLDER = EV + "/cache/ctgov"


def batch(i, ids):
    fp = f"{FOLDER}/batch{i:02d}.json.gz"
    if not os.path.exists(fp):
        if OFFLINE:
            raise RuntimeError("not in cache (offline): " + fp)
        os.makedirs(FOLDER, exist_ok=True)
        time.sleep(1)
        url = "https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode(
            {"filter.ids": ",".join(ids), "pageSize": 100, "fields": "protocolSection.identificationModule"})
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "census-client/1.0"}), timeout=25) as r:
            reply = json.loads(r.read())
        assert reply["studies"] and "nextPageToken" not in reply
        with gzip.open(fp, "wt", encoding="utf-8") as f:
            json.dump({"ids": ids, "reply": reply}, f)
    with gzip.open(fp, "rt", encoding="utf-8") as f:
        d = json.load(f)
    assert d["ids"] == ids
    return d["reply"]["studies"]


def pairs():
    recs = load("pubmed_records")
    owner = {}
    for pm, r in recs.items():
        for x in registry_ids(r):
            owner.setdefault(re.sub(r"[^A-Z0-9]", "", x.upper()), set()).add(pm)
    nct = sorted(x for x in owner if re.fullmatch(r"NCT\d{8}", x))
    found, out = 0, set()
    for i in range(0, len(nct), 80):
        for s in batch(i // 80, nct[i:i + 80]):
            m = s["protocolSection"]["identificationModule"]
            found += 1
            second = [x.get("id", "") for x in m.get("secondaryIdInfos", [])] + m.get("nctIdAliases", [])
            main = owner.get(m["nctId"], set())
            for x in second:
                x = re.sub(r"[^A-Z0-9]", "", x.upper())
                for k in (x, "EUDRACT" + x, "ISRCTN" + x):
                    for a in main:
                        for b in owner.get(k, set()) - {a}:
                            if not registry_ids(recs[a]) & registry_ids(recs[b]):
                                out.add((*sorted((a, b)), m["nctId"], k))
    return len(nct), found, sorted(out)


if __name__ == "__main__":
    n, found, ps = pairs()
    print(f"L8: {n} NCT ids asked, {found} records found, {len(ps)} article pairs share a trial but no registry id")
    for p in ps:
        print("  ", *p)
