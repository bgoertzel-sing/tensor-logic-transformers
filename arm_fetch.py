"""P1d step 1: freeze the ClinicalTrials.gov records of the census's registry ids.

The P1a evidence folder keeps only the counts of the two-arm records (out/ctgov.json), not the arm groups. This
script fetches the same 568 primary NCT ids (from the frozen out_rev2/pubmed_records.json) from the public API v2 and
stores every reply unchanged (gzip) with a request log. A stored batch is never fetched again.

Usage: python arm_fetch.py --records PUBMED_RECORDS_JSON --out DIR
"""
import argparse
import collections
import datetime
import gzip
import json
import os
import re
import time
import urllib.parse
import urllib.request

API = "https://clinicaltrials.gov/api/v2/studies?"
BATCH = 50


def nct_ids(path):
    recs = json.load(open(path))
    ids = set()
    for r in recs.values():
        ids |= set(re.findall(r"NCT\d{8}", json.dumps([r["databanks"], r["abstract_regs"]])))
    return sorted(ids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ids = nct_ids(a.records)
    print("ids", len(ids), flush=True)
    studies = {}
    for i in range(0, len(ids), BATCH):
        b = ids[i:i + BATCH]
        path = os.path.join(a.out, "batch%02d.json.gz" % (i // BATCH))
        if not os.path.exists(path):
            url = API + urllib.parse.urlencode({"filter.ids": ",".join(b), "pageSize": 100, "format": "json"})
            for attempt in range(5):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "census-client/1.0"})
                    raw = urllib.request.urlopen(req, timeout=60).read()
                    json.loads(raw)
                    break
                except Exception as e:
                    print("retry", i, repr(e)[:200], flush=True)
                    time.sleep(2 * (attempt + 1))
            else:
                raise SystemExit("batch %d failed" % i)
            with gzip.open(path + ".tmp", "wb") as f:
                f.write(raw)
            os.replace(path + ".tmp", path)
            with open(os.path.join(a.out, "requests.log"), "a") as f:
                f.write(json.dumps({"t": datetime.datetime.now(datetime.timezone.utc).isoformat(), "url": url,
                                    "bytes": len(raw), "file": os.path.basename(path)}) + "\n")
            time.sleep(0.5)
        for s in json.load(gzip.open(path))["studies"]:
            studies[s["protocolSection"]["identificationModule"]["nctId"]] = s
    hist = collections.Counter()
    two = 0
    for s in studies.values():
        arms = s["protocolSection"].get("armsInterventionsModule", {}).get("armGroups", [])
        hist[min(len(arms), 6)] += 1
        two += len(arms) == 2 and all(x.get("interventionNames") for x in arms)
    print("found", len(studies), "n_arms_hist", dict(sorted(hist.items())), "two_arms_both_with_interventions", two)


if __name__ == "__main__":
    main()
