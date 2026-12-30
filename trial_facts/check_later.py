"""Assertions on the selected later-period trials (E1 to E6, L1, L7, L8, L10). Offline; reads later/screen.json and the
cached replies. The Evidence Inference ids are collected here again, by a plain text search of the census files, so that
a mistake in screen_later.ei_ids() would show.

  python3 check_later.py
"""
import collections, json, re
import screen_later as s

s.OFFLINE = True


def main():
    o, h = s.order()
    d = json.load(open(s.HERE + "/later/screen.json"))
    R = d["screened"]
    assert d["pool_sha256"] == h and [r["pmid"] for r in R] == o[:len(R)], "not the frozen order, or a PMID was skipped"
    assert all(r["reason"] for r in R if r["fails"]), "a rejection without a reason"
    G = [r for r in R if r["fails"] is None]
    assert len(G) == s.N_PANEL + s.N_RESERVE and R[-1] is G[-1]
    raw = "".join(open(s.CENSUS + f).read() for f in ("/out_rev2/pubmed_records.json", "/out_rev3/linked_pubmed_uncapped.json"))
    ei_nct = set(re.findall(r"NCT\d{8}", raw))
    ei_pmid = set(json.load(open(s.CENSUS + "/out_rev3/groups_rev3.json")))
    for xs in json.load(open(s.CENSUS + "/out_rev3/linked_pubmed_uncapped.json")).values():
        ei_pmid |= set(xs)
    ei_pmc = {"PMC" + k for k in json.load(open(s.CENSUS + "/out_rev2/ids.json"))["map"]}
    nct, pm = collections.Counter(), collections.Counter()
    for r in G:
        m, c = s.oa(r["pmcid"]), s.ctgov(r["nct"])
        assert m["is_pmc_openaccess"] and not m["is_retracted"] and m["license_code"] in s.COMM | s.NONCOMM, "E1"
        assert str(m["pmid"]) == r["pmid"], "E1: the article is another PMID"
        ds, am = c["designModule"], c["armsInterventionsModule"]
        assert ds["studyType"] == "INTERVENTIONAL" and ds["designInfo"]["allocation"] == "RANDOMIZED", "E3"
        assert len(am["armGroups"]) >= 2 and {"DRUG", "BIOLOGICAL"} & {i["type"] for i in am["interventions"]}, "E3"
        rec = s.pubmed(r["linked"])
        assert rec[r["pmid"]]["nct"] == [r["nct"]] and not rec[r["pmid"]]["retracted"], "E2 or E1"
        assert all(x["first"] >= s.START for x in rec.values()), "E4 / L7"
        assert (r["results_first_posted"] or s.START) >= s.START, "E4"
        ids = {r["nct"], r["nct_current"]} | set(re.findall(r"NCT\d{8}", " ".join(r["registry_ids"])))
        assert not ids & ei_nct and not set(r["linked"]) & ei_pmid and r["pmcid"] not in ei_pmc, "E5 / L1"
        nct.update(ids)
        pm.update(r["linked"])
    assert max(nct.values()) == 1 and max(pm.values()) == 1, "E6 / L10: two selected reports share a trial or a record"
    n = G[s.N_PANEL - 1]["rank"]
    print(f"{s.N_PANEL} trials from the first {n} PMIDs, reserve {s.N_RESERVE} up to PMID {len(R)}; E1 to E6, L1, L7, L10 hold")
    print("rejected before the 100th:", dict(sorted(collections.Counter(r["fails"] for r in R[:n] if r["fails"]).items())))


if __name__ == "__main__":
    main()
