"""Blinded, design-only search (DESIGN.md sections 3 and 4). Unfiltered replies stay in memory: never saved or shown.

  python3 search.py selftest        known-answer check of the filters on synthetic text (no network)
  python3 search.py run <outdir>    writes ctgov.jsonl, pubmed.jsonl, pmc.jsonl, flags.tsv, manifest.json to <outdir>,
                                    which must be outside the repository (filtered article text is not committed)
"""
import hashlib, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

CT = "https://clinicaltrials.gov/api/v2/studies?"
EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
CTQ = {"query.cond": "migraine",
       "filter.advanced": "AREA[StudyType]INTERVENTIONAL AND AREA[DesignAllocation]RANDOMIZED",
       "fields": "IdentificationModule,ConditionsModule,DesignModule,ArmsInterventionsModule,OutcomesModule,"
                 "ReferencesModule,StartDateStruct,CompletionDateStruct", "pageSize": "100"}
PMQ = ('("migraine disorders"[MeSH Terms] OR migraine[tiab]) AND (randomized controlled trial[pt] OR randomized[tiab] '
       'OR randomised[tiab]) AND (combination[tiab] OR combined[tiab] OR coadministration[tiab] OR '
       'co-administration[tiab] OR coadministered[tiab] OR co-administered[tiab] OR plus[tiab] OR adjunct*[tiab] OR '
       'add-on[tiab] OR "fixed-dose"[tiab] OR "fixed dose"[tiab]) AND ("pain free"[tiab] OR pain-free[tiab] OR '
       '"pain freedom"[tiab])')
CUE = re.compile(r"%|\bper ?cent\b|\bp\s*[<>=\u2264\u2265]|\bconfidence interval|\b95 ?% ?CI|\bCI\b|\bodds ratio|\brisk ratio|"
                 r"\brelative risk|\bhazard ratio|\bsignifican|\bsuperior|\binferior|\bbetter\b|\bworse\b|\beffective|"
                 r"\befficac|\bimprov|\bconclu|\bresult", re.I)
BADSEC = re.compile(r"result|finding|conclusion|interpretation|discussion|significance|summary|comment", re.I)
GOODSEC = re.compile(r"method|design|patient|participant|subject|intervention|treatment|outcome|endpoint|end point|"
                     r"procedure|setting|assessment|measure", re.I)
SCAN = re.compile(r"\d\s*%|\bp\s*[<>=\u2264\u2265]\s*0?\.\d|\bodds ratio|\brisk ratio|\bsignificantly\b|"
                  r"\b(more|less) effective\b|\bsuperior to\b", re.I)
_last = 0.0


def get(url, data=None):
    global _last
    for a in range(5):
        time.sleep(max(0.0, 0.4 - (time.time() - _last)))
        _last = time.time()
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "census-client/1.0"})
            return urllib.request.urlopen(req, timeout=60).read()
        except OSError:
            if a == 4:
                raise
            time.sleep(2 * (a + 1))


def txt(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip() if e is not None else ""


def title(t):
    return "[withheld: result cue]" if CUE.search(t or "") else (t or "")


def until_cue(t):
    """Sentences before the first one that carries a result cue."""
    keep = []
    for s in re.split(r"(?<=[.;?!])\s+", t):
        if CUE.search(s):
            break
        keep.append(s)
    return " ".join(keep)


def without_cue(t):
    """Methods text: drops each sentence that carries a result cue, keeps the rest."""
    return " ".join(s for s in re.split(r"(?<=[.;?!])\s+", t) if not CUE.search(s))


def abstract(parts):
    """parts: [(label or None, text)] -> filtered design text."""
    out = []
    for lab, t in parts:
        if lab and BADSEC.search(lab):
            continue
        t = without_cue(t) if lab and GOODSEC.search(lab) else until_cue(t)
        if t:
            out.append((lab + ": " if lab else "") + t)
    return " ".join(out)


def ct_record(s):
    p = s["protocolSection"]
    i, d, a, o = (p.get(k, {}) for k in ("identificationModule", "designModule", "armsInterventionsModule",
                                          "outcomesModule"))
    return {"id": i.get("nctId"), "org_id": i.get("orgStudyIdInfo", {}).get("id"),
            "title": title(i.get("officialTitle") or i.get("briefTitle")),
            "conditions": p.get("conditionsModule", {}).get("conditions", []), "phases": d.get("phases"),
            "model": d.get("designInfo", {}).get("interventionModel"), "enrollment": d.get("enrollmentInfo", {}),
            "arms": [{"label": g.get("label"), "type": g.get("type"), "desc": without_cue(g.get("description", "")),
                      "ints": g.get("interventionNames", [])} for g in a.get("armGroups", [])],
            "ints": [{"type": x.get("type"), "name": x.get("name"), "other": x.get("otherNames", [])}
                     for x in a.get("interventions", [])],
            "outcomes": [{"m": without_cue(x.get("measure", "")) or "[withheld: result cue]", "t": x.get("timeFrame", "")}
                         for k in ("primaryOutcomes", "secondaryOutcomes", "otherOutcomes") for x in o.get(k, [])],
            "pmids": [x["pmid"] for x in p.get("referencesModule", {}).get("references", []) if x.get("pmid")]}


def pm_record(a):
    parts = [(x.get("Label"), txt(x)) for x in a.findall(".//Abstract/AbstractText")]
    ids = {x.get("IdType"): x.text for x in a.findall("./PubmedData/ArticleIdList/ArticleId")}
    return {"pmid": txt(a.find(".//PMID")), "pmc": ids.get("pmc"), "title": title(txt(a.find(".//ArticleTitle"))),
            "year": txt(a.find(".//JournalIssue/PubDate/Year")), "design": abstract(parts),
            "nct": sorted({x for x in re.findall(r"NCT\d{8}", " ".join(txt(y) for y in a.findall(".//AccessionNumber"))
                                                 + " " + " ".join(t for _, t in parts))})}


def pmc_record(pmc, root):
    out = []
    for sec in root.findall(".//body/sec"):
        t = txt(sec.find("title"))
        if BADSEC.search(t) or not GOODSEC.search(t):
            continue
        for par in sec.iter("sec"):
            st = txt(par.find("title"))
            if par is not sec and BADSEC.search(st):
                continue
            body = " ".join(without_cue(txt(q)) for q in par.findall("p"))   # tables and figures are not read
            if body.strip():
                out.append(f"[{st}] {body}")
    return {"pmc": pmc, "methods": " ".join(out)}


def selftest():
    a = abstract([("METHODS", "Patients (n = 50) got A plus B or A. Response was 40% on A."), ("RESULTS", "SECRET 1"),
                  ("CONCLUSIONS", "SECRET 2")])
    b = abstract([(None, "Patients were randomised to A plus B or A alone. At 2 h, 30% were pain free. SECRET 3.")])
    x = ET.fromstring("<a><body><sec><title>Methods</title><p>Arms were A and B. SECRET 4 was 12%.</p><sec><title>"
                      "Results of pilot</title><p>SECRET 5</p></sec></sec><sec><title>Results</title><p>SECRET 6</p>"
                      "</sec></body></a>")
    c = pmc_record("x", x)["methods"]
    ok = ("SECRET" not in a + b + c and "40" not in a and "A plus B or A." in a and "A alone." in b
          and "Arms were A and B." in c and title("Drug A is superior to B").startswith("[withheld"))
    print("selftest", "ok" if ok else "FAIL", "|", a, "|", b, "|", c)
    return ok


def run(out):
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.commonpath([repo, os.path.abspath(out)]) == repo:
        sys.exit("outdir must be outside the repository")
    if not selftest():
        sys.exit("filter selftest failed; nothing searched")
    os.makedirs(out, exist_ok=True)
    man = {"start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ct_query": CTQ, "pubmed_query": PMQ}
    ct, tok = [], None
    while True:
        d = json.loads(get(CT + urllib.parse.urlencode({**CTQ, "countTotal": "true",
                                                        **({"pageToken": tok} if tok else {})})))
        man.setdefault("ct_total", d.get("totalCount"))
        ct += [ct_record(s) for s in d["studies"]]
        tok = d.get("nextPageToken")
        if not tok:
            break
    r = json.loads(get(EU + "esearch.fcgi", urllib.parse.urlencode(
        {"db": "pubmed", "retmode": "json", "retmax": 5000, "term": PMQ}).encode()))["esearchresult"]
    ids, pm = r["idlist"], []
    man["pubmed_total"] = int(r["count"])
    for k in range(0, len(ids), 100):
        root = ET.fromstring(get(EU + "efetch.fcgi", urllib.parse.urlencode(
            {"db": "pubmed", "retmode": "xml", "id": ",".join(ids[k:k + 100])}).encode()))
        pm += [pm_record(a) for a in root.findall("PubmedArticle")]
        print("pubmed", len(pm), flush=True)
    pmc = []
    for x in pm:
        if x["pmc"]:
            root = ET.fromstring(get(EU + "efetch.fcgi?db=pmc&id=" + x["pmc"][3:]))
            pmc.append({"pmid": x["pmid"], **pmc_record(x["pmc"], root)})
    flags, n = ["file\tid\ttoken_class"], {}
    for name, recs in (("ctgov", ct), ("pubmed", pm), ("pmc", pmc)):
        with open(f"{out}/{name}.jsonl", "w") as f:
            f.writelines(json.dumps(x, sort_keys=True) + "\n" for x in recs)
        n[name] = len(recs)
        man[name + "_sha256"] = hashlib.sha256(open(f"{out}/{name}.jsonl", "rb").read()).hexdigest()
        for x in recs:
            if SCAN.search(json.dumps(x, ensure_ascii=False)):
                flags.append(f"{name}\t{x.get('id') or x.get('pmid')}\tresult-like token (value not shown)")
    open(out + "/flags.tsv", "w").write("\n".join(flags) + "\n")
    man.update(saved=n, flags=len(flags) - 1, end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    json.dump(man, open(out + "/manifest.json", "w"), indent=1)
    print("saved", n, "ct_total", man["ct_total"], "pubmed_total", man["pubmed_total"], "flags", len(flags) - 1)


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        sys.exit(0 if selftest() else 1)
    run(sys.argv[2])
