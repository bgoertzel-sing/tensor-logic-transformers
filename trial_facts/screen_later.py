"""Later-period panel (protocol B3.7): apply E1 to E6 to the frozen order and stop at 100 trials plus a reserve.

  python3 screen_later.py                 online; every reply is cached, so a rerun fetches nothing twice
  python3 screen_later.py --offline       recompute from the cached replies only
  python3 screen_later.py --pmids 1,2     screen the given PMIDs instead (canary), write nothing

Metadata only. PubMed XML holds abstracts: the code takes registry ids, dates, types and ids from it and prints or
stores nothing else. ClinicalTrials.gov is asked for named protocol fields, never for the results section.
At most 3 requests a second over all hosts, generic client name.
"""
import argparse, collections, gzip, hashlib, json, os, re, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.environ.get("P2B_EV", "/srv/hive-evidence/t-2026-12-30-tlt-p2b-trial-facts-kit")
CENSUS = os.environ.get("P1A_CENSUS", "/srv/hive-evidence/t-2026-12-28-tlt-p1a-protocol-census/census")
CACHE = EV + "/later/cache"
POOL_SHA = "e3f433ca"          # B3.7 prints e3f433ca...d1269
SALT = "tlt-p1-later-2026-12-28|"
N_PANEL, N_RESERVE, START = 100, 30, "2022-01-01"
S3 = "https://pmc-oa-opendata.s3.amazonaws.com/"
EUT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
FIELDS = ["identificationModule", "designModule.studyType", "designModule.designInfo", "armsInterventionsModule",
          "outcomesModule", "conditionsModule.conditions", "statusModule.resultsFirstPostDateStruct",
          "statusModule.lastUpdatePostDateStruct"]
COMM = {"CC0", "CC BY", "CC BY-SA", "CC BY-ND"}
NONCOMM = {"CC BY-NC", "CC BY-NC-SA", "CC BY-NC-ND"}
NCT = re.compile(r"NCT\d{8}")
OFFLINE = False
_last = [0.0]


def fetch(url, data=None):
    body = urllib.parse.urlencode(data) if data else None
    fp = f"{CACHE}/{hashlib.sha256((url + chr(10) + (body or '')).encode()).hexdigest()[:24]}.gz"
    if os.path.exists(fp):
        return gzip.open(fp).read()
    assert not OFFLINE, "not in the cache: " + url[:200]
    for a in range(6):
        time.sleep(max(0, 0.4 - (time.time() - _last[0])))
        _last[0] = time.time()
        try:
            rq = urllib.request.Request(url, body.encode() if body else None, {"User-Agent": "census-client/1.0"})
            out = urllib.request.urlopen(rq, timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                out = b""
                break
            time.sleep(3 * (a + 1))
        except OSError:
            time.sleep(3 * (a + 1))
    else:
        raise RuntimeError("no reply: " + url[:200])
    os.makedirs(CACHE, exist_ok=True)
    with gzip.open(fp + ".tmp", "wb") as f:
        f.write(out)
    os.replace(fp + ".tmp", fp)
    return out


MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def iso(el):
    """Earliest day the element can mean, or None. 2022 without a month is 2022-01-01."""
    if el is None:
        return None
    y = el.findtext("Year")
    if not y:
        m = re.search(r"(19|20)\d\d", el.findtext("MedlineDate") or "")
        return f"{m.group(0)}-01-01" if m else None
    m = el.findtext("Month") or "1"
    m = MON.get(m[:3], None) or int(m)
    return f"{int(y)}-{m:02d}-{int(el.findtext('Day') or 1):02d}"


def pubmed(pmids):
    """{pmid: registry ids, earliest publication or entry date, retraction flag, doi}. No title or abstract is kept."""
    out, pmids = {}, sorted(set(pmids), key=int)
    for i in range(0, len(pmids), 100):
        xs = pmids[i:i + 100]
        x = fetch(EUT + "efetch.fcgi", {"db": "pubmed", "id": ",".join(xs), "retmode": "xml", "tool": "census-client"})
        for pa in ET.fromstring(x).findall("PubmedArticle"):
            art = pa.find("MedlineCitation/Article")
            bank = [a.text.strip().upper() for a in art.iter("AccessionNumber") if a.text]
            abst = " ".join("".join(a.itertext()) for a in art.iter("AbstractText"))
            days = [iso(art.find("Journal/JournalIssue/PubDate")), iso(art.find("ArticleDate"))]
            days += [iso(d) for d in pa.iter("PubMedPubDate") if d.get("PubStatus") in ("entrez", "pubmed")]
            days = [d for d in days if d]
            assert days, "no date"
            types = {t.text for t in art.iter("PublicationType")}
            ids = {a.get("IdType"): a.text for a in pa.findall("PubmedData/ArticleIdList/ArticleId")}
            out[pa.findtext("MedlineCitation/PMID")] = {
                "bank": sorted(set(bank)), "nct": sorted({n for b in bank for n in NCT.findall(b)} | set(NCT.findall(abst.upper()))),
                "first": min(days), "retracted": "Retracted Publication" in types, "doi": (ids.get("doi") or "").lower()}
        for pa in ET.fromstring(x).findall("PubmedBookArticle"):  # reports and chapters filed as books; E4 covers them too
            doc = pa.find("BookDocument")
            own = doc.find("ContributionDate")  # a chapter's own date; the book's date if there is none
            days = [iso(own if own is not None else doc.find("Book/PubDate"))]
            days += [iso(d) for d in pa.iter("PubMedPubDate") if d.get("PubStatus") in ("entrez", "pubmed")]
            days = [d for d in days if d]
            assert days, "no date"
            abst = " ".join("".join(a.itertext()) for a in doc.iter("AbstractText"))
            out[doc.findtext("PMID")] = {"bank": [], "nct": sorted(set(NCT.findall(abst.upper()))), "first": min(days),
                                         "retracted": False, "doi": ""}
    assert set(out) == set(pmids), f"PubMed left out {sorted(set(pmids) - set(out))[:5]}"
    return out


def pmcids(pmids):
    out = {}
    for i in range(0, len(pmids), 100):
        q = urllib.parse.urlencode({"ids": ",".join(pmids[i:i + 100]), "format": "json", "tool": "census-client"})
        for r in json.loads(fetch("https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?" + q))["records"]:
            if r.get("pmcid"):
                out[str(r["pmid"])] = r["pmcid"]
    return out


def oa(pmcid):
    """Metadata of the newest version in the PMC open-access cloud, or None."""
    ks = re.findall(r"<Key>(metadata/[^<]+\.json)</Key>", fetch(S3 + "?" + urllib.parse.urlencode(
        {"list-type": "2", "prefix": f"metadata/{pmcid}."})).decode())
    return json.loads(fetch(S3 + max(ks, key=lambda k: int(k.split(".")[1])))) if ks else None


def ctgov(n):
    x = fetch(f"https://clinicaltrials.gov/api/v2/studies/{n}?fields=" + ",".join("protocolSection." + f for f in FIELDS))
    d = json.loads(x)["protocolSection"] if x else None
    assert d is None or "resultsSection" not in json.loads(x)
    return d


def linked(n):
    r = json.loads(fetch(EUT + "esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": f"{n}[si] OR {n}[tiab]", "retmode": "json", "retmax": 5000, "tool": "census-client"})))
    r = r["esearchresult"]
    assert len(r["idlist"]) == int(r["count"]), n
    return r["idlist"]


def ei_ids():
    """Family-identity ids of Evidence Inference (L1): registry ids, PMIDs, PMCIDs."""
    rec = json.load(open(CENSUS + "/out_rev2/pubmed_records.json"))
    lk = json.load(open(CENSUS + "/out_rev3/linked_pubmed_uncapped.json"))
    ids = json.load(open(CENSUS + "/out_rev2/ids.json"))["map"]
    reg = {re.sub(r"\s+", "", str(a)).upper() for r in rec.values() for _, a in r["databanks"] if a}
    reg |= {a for r in rec.values() for a in r["abstract_regs"]} | set(lk)
    doi = {str(v.get("doi")).lower() for v in ids.values() if v.get("doi")}
    return {"reg": reg, "pmid": set(rec) | {x for v in lk.values() for x in v}, "pmcid": {"PMC" + k for k in ids}, "doi": doi}


def screen(p, rec, pmc, EI, taken):
    """(first failing rule or None, reason, facts)."""
    f = {"pmid": p}
    if not pmc:
        return "E1", "no PMCID", f
    m = oa(pmc)
    if not m or not m.get("is_pmc_openaccess"):
        return "E1", "not in the open-access subset", f
    f.update(pmcid=pmc, version=m["version"], licence=m.get("license_code"), xml_url=m.get("xml_url"), doi=rec["doi"])
    if m.get("license_code") not in COMM | NONCOMM:
        return "E1", f"licence bucket is neither commercial nor non-commercial ({m.get('license_code')})", f
    if m.get("is_retracted") or rec["retracted"]:
        return "E1", "retracted", f
    if not m.get("xml_url"):
        return "E1", "no XML in the open-access cloud", f
    if len(rec["nct"]) != 1:
        return "E2", f"{len(rec['nct'])} NCT ids", f
    n = f["nct"] = rec["nct"][0]
    d = ctgov(n)
    if not d:
        return "E3", "no ClinicalTrials.gov record", f
    n = f["nct_current"] = d["identificationModule"]["nctId"]
    ds, am = d.get("designModule", {}), d.get("armsInterventionsModule", {})
    if ds.get("studyType") != "INTERVENTIONAL":
        return "E3", "not interventional", f
    if ds.get("designInfo", {}).get("allocation") != "RANDOMIZED":
        return "E3", "not randomized", f
    if len(am.get("armGroups", [])) < 2:
        return "E3", "fewer than 2 arm groups", f
    if not {"DRUG", "BIOLOGICAL"} & {i.get("type") for i in am.get("interventions", [])}:
        return "E3", "no drug or biological", f
    ls = f["linked"] = sorted(set(linked(f["nct"])) | set(linked(n)) | {p}, key=int)
    days = {x: r["first"] for x, r in pubmed(ls).items()}
    f["earliest"] = min(days.values())
    if f["earliest"] < START:
        return "E4", "a linked PubMed record is earlier than 2022-01-01", f
    posted = f["results_first_posted"] = d.get("statusModule", {}).get("resultsFirstPostDateStruct", {}).get("date")
    if posted and posted < START:
        return "E4", "results first posted earlier than 2022-01-01", f
    im = d["identificationModule"]
    other = {re.sub(r"\s+", "", str(i.get("id", ""))).upper() for i in im.get("secondaryIdInfos", [])}
    f["registry_ids"] = sorted({f["nct"], n} | other | {b for b in rec["bank"] if re.match(r"NCT|ISRCTN|EUCTR|EUDRACT|ACTRN|CHICTR|DRKS|CTRI|JPRN|UMIN|JRCT|NTR|IRCT|KCT|TCTR|PACTR|RBR", b)})
    if set(f["registry_ids"]) & EI["reg"]:
        return "E5", "a registry id of the trial is in an Evidence Inference family", f
    if set(ls) & EI["pmid"] or pmc in EI["pmcid"] or (rec["doi"] and rec["doi"] in EI["doi"]):
        return "E5", "a report of the trial is in an Evidence Inference family", f
    if {f["nct"], n} & taken["nct"] or set(ls) & taken["pmid"]:
        return "E6", "the trial is already selected", f
    return None, "", f


def order():
    raw = open(CENSUS + "/out_rev2/later_pool_pmids.txt", "rb").read()
    h = hashlib.sha256(raw).hexdigest()
    assert h.startswith(POOL_SHA) and h.endswith("d1269"), h
    ps = raw.decode().split()
    assert len(ps) == len(set(ps)) == 15353
    o = sorted(ps, key=lambda p: hashlib.sha256((SALT + p).encode()).hexdigest())
    assert o == open(CENSUS + "/out_rev2/later_pool_order.txt").read().split()
    return o, h


def main():
    global OFFLINE
    a = argparse.ArgumentParser()
    a.add_argument("--offline", action="store_true")
    a.add_argument("--pmids")
    a.add_argument("--want", type=int, default=N_PANEL + N_RESERVE)
    a = a.parse_args()
    OFFLINE = a.offline
    EI, (o, h) = ei_ids(), order()
    if a.pmids:
        o = a.pmids.split(",")
    taken, rows, got = {"nct": set(), "pmid": set()}, [], []
    for i in range(0, len(o), 100):
        xs = o[i:i + 100]
        rec, pmc = pubmed(xs), pmcids(xs)
        for j, p in enumerate(xs):
            rule, why, f = screen(p, rec[p], pmc.get(p), EI, taken)
            f.update(rank=i + j + 1, fails=rule, reason=why)
            rows.append(f)
            if rule is None:
                got.append(f)
                taken["nct"] |= {f["nct"], f["nct_current"]}
                taken["pmid"] |= set(f["linked"])
            if len(got) == a.want:
                break
        print(f"screened {len(rows)} passed {len(got)}", flush=True)
        if len(got) == a.want:
            break
    print(collections.Counter((r["fails"], r["reason"]) for r in rows).most_common())
    if a.pmids or a.want != N_PANEL + N_RESERVE:
        for r in rows[:12]:
            print(r["rank"], r["pmid"], r["fails"], r["reason"])
        return
    assert len(got) == a.want
    os.makedirs(HERE + "/later", exist_ok=True)
    json.dump({"pool_sha256": h, "salt": SALT, "screened": rows}, open(HERE + "/later/screen.json", "w"), indent=0, sort_keys=True)
    print("wrote later/screen.json")


if __name__ == "__main__":
    main()
