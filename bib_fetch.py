"""P1c step (1): fetch only what the frozen census records lack (protocol A4 step 1, A8, B1.1).

The frozen records (/srv/hive-evidence/t-2026-12-28-tlt-p1a-protocol-census/) hold the PubMed records of the EI citing
papers (ReferenceList, History, DataBankList), the esummary of every cited PMID and the linked-report searches. They
lack three things this test needs:
  ctgov    ClinicalTrials.gov API v2 records of the citing papers' primary NCT ids (arm groups: task (i), B1.1)
  linked   esummary db=pubmed v2.0 of the linked reports outside EI (publication type, for A8's retraction rule)
  pmc      PMC Article Datasets metadata (is_retracted) of the EI citing papers' PMCIDs (A8)
Every response is cached (gzip) under <cache>/<host>/ and every request is logged; a rerun with a full cache makes no
request. Requests are sequential with at least 0.34 s between any two (at most 3 per second), with the generic client
name and tool string, no email and no key. Written for this task; the client follows the census net.py.
Usage: python3 bib_fetch.py --census <census dir> --cache <dir> [--offline]
"""
import argparse, gzip, hashlib, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error

UA = "census-client/1.0"
TOOL = "tlt_census"
MIN_GAP = 0.34
_last = [0.0]
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
CTGOV = "https://clinicaltrials.gov/api/v2/studies"
S3 = "https://pmc-oa-opendata.s3.amazonaws.com/"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bib_common import prim_regs  # noqa: E402


class Net:
    def __init__(self, cache, offline):
        self.cache, self.offline = cache, offline
        self.log = os.path.join(cache, "requests.log")
        self.hits = self.requests = 0

    def path(self, host, url, body):
        h = hashlib.sha256((url + "\n" + (body or "")).encode()).hexdigest()[:24]
        return os.path.join(self.cache, host, h + ".gz")

    def fetch(self, url, host, data=None, retries=6):
        body = urllib.parse.urlencode(data) if data else None
        p = self.path(host, url, body)
        if os.path.exists(p):
            self.hits += 1
            with gzip.open(p, "rb") as f:
                return f.read()
        if self.offline:
            raise RuntimeError("offline and not cached: %s" % url[:200])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        err = None
        for a in range(retries):
            gap = MIN_GAP - (time.time() - _last[0])
            if gap > 0:
                time.sleep(gap)
            _last[0] = time.time()
            try:
                req = urllib.request.Request(url, data=body.encode() if body else None, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=120) as r:
                    out = r.read()
                status = 200
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    out, status = b"", 404
                else:
                    err = e
                    time.sleep(2 * (a + 1) + (10 if e.code == 429 else 0))
                    continue
            except Exception as e:
                err = e
                time.sleep(2 * (a + 1))
                continue
            self.requests += 1
            with gzip.open(p + ".tmp", "wb") as f:
                f.write(out)
            os.replace(p + ".tmp", p)
            with open(self.log, "a") as lf:
                lf.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "host": host,
                                     "url": url[:300], "post_bytes": len(body or ""), "status": status,
                                     "bytes": len(out)}) + "\n")
            return out
        raise RuntimeError("fetch failed %s: %s" % (url[:200], err))


def batches(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def primary_ncts(rec):
    return sorted(x for x in prim_regs(rec) if x.startswith("NCT"))


def collect(census, cache, offline=True, verbose=False):
    """Returns (studies {nct: CT.gov v2 record}, linked pubtypes {pmid: [..]}, pmc {pmcid: {..} or None}, stats).
    With offline=True every response must come from the cache (the rebuild never touches the network)."""
    net = Net(cache, offline)
    recs = json.load(open(os.path.join(census, "out_rev2", "pubmed_records.json")))
    linked = json.load(open(os.path.join(census, "out_rev3", "linked_pubmed_uncapped.json")))
    pmcids = json.load(open(os.path.join(census, "out_rev2", "ei_pmcids.json")))
    out = {}
    # 1. CT.gov v2 records of the primary NCT ids (sorted), 20 per request
    ncts = sorted({n for r in recs.values() for n in primary_ncts(r)} | set(linked))
    studies = {}
    for b in batches(ncts, 20):
        url = CTGOV + "?" + urllib.parse.urlencode({"filter.ids": ",".join(b), "pageSize": 50, "format": "json"})
        js = json.loads(net.fetch(url, "ctgov") or b"{}")
        for s in js.get("studies", []):
            studies[s["protocolSection"]["identificationModule"]["nctId"]] = s
    out["ctgov"] = {"requested": len(ncts), "found": len(studies)}
    # 2. esummary of linked reports outside EI (publication types)
    lk = sorted({x for xs in linked.values() for x in xs} - set(recs), key=int)
    summ = {}
    for b in batches(lk, 300):
        js = json.loads(net.fetch(EUTILS + "esummary.fcgi", "ncbi", data={"db": "pubmed", "id": ",".join(b),
                                                                          "retmode": "json", "version": "2.0",
                                                                          "tool": TOOL}))
        res = js.get("result", {})
        for u in res.get("uids", []):
            summ[u] = res[u].get("pubtype", [])
    out["linked_esummary"] = {"requested": len(lk), "found": len(summ)}
    # 3. PMC metadata (is_retracted) of the EI PMCIDs
    pmc = {}
    for i, p in enumerate(sorted(pmcids, key=int)):
        raw = net.fetch(S3 + "metadata/PMC%s.1.json" % p, "s3")
        if raw:
            js = json.loads(raw)
            pmc[p] = {"is_retracted": js.get("is_retracted"), "pmid": js.get("pmid")}
        else:
            pmc[p] = None
        if verbose and i % 500 == 0:
            print("pmc", i, len(pmcids), flush=True)
    out["pmc_metadata"] = {"requested": len(pmcids), "found": sum(1 for v in pmc.values() if v),
                           "retracted": sorted(p for p, v in pmc.items() if v and v["is_retracted"])}
    out["network"] = {"requests": net.requests, "cache_hits": net.hits}
    return studies, summ, pmc, out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--census", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    print(json.dumps(collect(a.census, a.cache, a.offline, verbose=True)[3], indent=1))


if __name__ == "__main__":
    main()
