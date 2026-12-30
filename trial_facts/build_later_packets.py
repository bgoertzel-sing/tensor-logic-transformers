"""Later-period packets for curators A and B (protocol B3.7). Offline. Run after fetch_xml.py.

  python3 build_later_packets.py             <evidence>/packets/LP-A-01..04 (panel), <evidence>/reserve/LP-R-A-01..02
  python3 build_later_packets.py --b A_DIR   checks A's filled sheets, writes <evidence>/packets_b/LP-B-nn

A writes the prompts, so B's sheets can only be made after A has finished. B's sheets carry the prompt texts and arm
strings, renumbered in seeded hash order, and none of A's values, notes or order. A_DIR has one folder per packet
(LP-A-nn). A run with --b stops if a trial has no prompt: it is then replaced from the reserve by hand and logged.
"""
import csv, hashlib, os, shutil, sys
import trial_score as score, screen_later as s
from build_ei_packets import ARMS, PROMPTS, write

PER, MAXP, MAXS = 25, 5, 10
LATER = PROMPTS[:-1] + ["registry_outcome", "note"]
h = lambda x: hashlib.sha256(("tlt-p2b-later-b-2026-12-30|" + x).encode()).hexdigest()
flat = lambda x: " ".join(str(x or "").split())
rows = lambda fp: list(csv.DictReader(open(fp, newline="", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))


def registry(r):
    p = s.ctgov(r["nct"])
    out = [{"pmcid": r["pmcid"][3:], "id": f"A{i + 1}", "name": flat(a.get("label")), "time_frame": "",
            "detail": flat("; ".join(a.get("interventionNames", [])) + ". " + a.get("description", ""))}
           for i, a in enumerate(p["armsInterventionsModule"]["armGroups"])]
    om = p.get("outcomesModule", {})
    xs = [x for k in ("primaryOutcomes", "secondaryOutcomes", "otherOutcomes") for x in om.get(k, [])]
    return out + [{"pmcid": r["pmcid"][3:], "id": f"O{i + 1}", "name": flat(x.get("measure")),
                   "time_frame": flat(x.get("timeFrame")), "detail": flat(x.get("description"))} for i, x in enumerate(xs)]


def packet(d, rs, arms, prompts):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d + "/texts")
    for r in rs:
        shutil.copyfile(f"{s.EV}/later/xml/{r['file']}", f"{d}/texts/{r['pmcid']}.xml")
    for f in ("RULES.md", "view.py", "trial_score.py"):
        shutil.copyfile(f"{s.HERE}/{f}", f"{d}/{f}")
    write(d + "/registry.tsv", ["pmcid", "id", "name", "time_frame", "detail"], [x for r in rs for x in registry(r)])
    write(d + "/arms.tsv", ARMS, arms)
    write(d + "/prompts.tsv", LATER, prompts)


def blind(A, P):
    """B's rows of one trial from A's filled rows: texts only, renumbered."""
    ar = sorted((a for a in A if a["string"]), key=lambda a: h(a["pmcid"] + a["string"]))
    sid = {a["string_id"]: f"S{i + 1}" for i, a in enumerate(ar)}
    pr = sorted((p for p in P if p["outcome"]), key=lambda p: h(p["pmcid"] + p["prompt"] + p["outcome"]))
    return ([{"pmcid": a["pmcid"], "string_id": sid[a["string_id"]], "string": a["string"]} for a in ar],
            [{"pmcid": p["pmcid"], "prompt": p["prompt"], "outcome": p["outcome"], "int": sid[p["int"]], "cmp": sid[p["cmp"]]}
             for p in pr])


def main():
    s.OFFLINE = True
    X = rows(s.HERE + "/later/xml.tsv")
    if sys.argv[1:2] == ["--b"]:
        src = sys.argv[2]
        score.read(src)  # every row is well formed
        for i in range(0, s.N_PANEL, PER):
            n = i // PER + 1
            A, P = rows(f"{src}/LP-A-{n:02d}/arms.tsv"), rows(f"{src}/LP-A-{n:02d}/prompts.tsv")
            oa, op = [], []
            for k in sorted({a["pmcid"] for a in A}, key=h):
                a, p = blind([x for x in A if x["pmcid"] == k], [x for x in P if x["pmcid"] == k])
                assert p, f"PMC{k} has no prompt: replace it from the reserve"
                oa, op = oa + a, op + p
            rs = [r for r in X if r["pmcid"][3:] in {a["pmcid"] for a in oa}]
            packet(f"{s.EV}/packets_b/LP-B-{n:02d}", rs, oa, op)
        return
    out = []
    for use, base in (("panel", "packets/LP-A"), ("reserve", "reserve/LP-R-A")):
        R = [r for r in X if r["use"] == use]
        for i in range(0, len(R), PER):
            rs, d = R[i:i + PER], f"{s.EV}/{base}-{i // PER + 1:02d}"
            ks = [r["pmcid"][3:] for r in rs]
            packet(d, rs, [{"pmcid": k, "string_id": f"S{j + 1}"} for k in ks for j in range(MAXS)],
                   [{"pmcid": k, "prompt": f"{k}-{j + 1}"} for k in ks for j in range(MAXP)])
            out.append({"packet": os.path.basename(d), "trials": len(rs), "max_prompts": len(rs) * MAXP,
                        "xml_bytes": sum(int(r["bytes"]) for r in rs)})
    write(s.HERE + "/later/packets.tsv", list(out[0]), out)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
