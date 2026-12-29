"""First-pass design screen of the filtered registry extract: keeps records with an arm that may combine two drugs.
Deliberately wide; the eligibility decision is made by hand on the design fields and recorded in the design table.
usage: python3 screen.py <extracts dir> <out.tsv>"""
import json, re, sys
PLC = re.compile(r"placebo|sham|vehicle|saline|matching|dummy", re.I)
COMBO = re.compile(r"\+|/|\bplus\b|\band\b|\bwith\b|combin|co-?admin|fixed|adjunct|add-?on", re.I)
PF = re.compile(r"pain[- ]?free|pain freedom|headache[- ]?free|freedom from (headache |migraine )?pain|"
                r"no (headache |migraine )?pain|absence of (headache |migraine )?pain", re.I)
SUS = re.compile(r"sustain|2\s*(-|to|through|\u2013)\s*24|24[- ]?h", re.I)
DRUGT = {"DRUG", "COMBINATION_PRODUCT", "DIETARY_SUPPLEMENT", "BIOLOGICAL", "OTHER"}


def main(ext, out):
    rows, n = [], 0
    for l in open(ext + "/ctgov.jsonl"):
        r = json.loads(l)
        n += 1
        types = {i["name"]: i["type"] for i in r["ints"]}
        multi = False
        for a in r["arms"]:
            names = [x.split(": ", 1)[-1] for x in a["ints"]]
            act = [x for x in names if not PLC.search(x) and types.get(x, "DRUG") in DRUGT]
            if len(act) >= 2 or COMBO.search(a["label"] or "") or any(COMBO.search(x) for x in act):
                multi = True
        if not multi or len(r["arms"]) < 2:
            continue
        m = [o["m"] + " @" + o["t"] for o in r["outcomes"]]
        early = any(PF.search(x) for x in m)
        sus = any(PF.search(x) and SUS.search(x) for x in m)
        rows.append([r["id"], str(r["enrollment"].get("count", "")), "PF" if early else "-", "SPF" if sus else "-",
                     r["title"][:140], " || ".join(f"{a['label']} <{'; '.join(a['ints'])}>" for a in r["arms"])])
    open(out, "w").write("\n".join("\t".join(re.sub(r"\s+", " ", c) for c in x) for x in rows) + "\n")
    print("records", n, "possible combination", len(rows), "with PF", sum(x[2] == "PF" for x in rows),
          "with sustained", sum(x[3] == "SPF" for x in rows))


main(sys.argv[1], sys.argv[2])
