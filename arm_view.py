"""P1d step 3 helper: print source packets for a curator, a range at a time.

Both passes read the same packets through this script. --sample shows only the second-pass sample.
Without --full, long excerpts are shortened around the words that describe the arms; --full prints a whole packet.

Usage: python arm_view.py --packets DIR --candidates JSON [--sample] [--full] START END | --family ID
"""
import argparse
import json
import os
import re

KEY = re.compile(r"random|allocat|assign|receiv|\barms?\b|crossover|cross-over|placebo|versus|groups?\b", re.I)


def short(text, n):
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= n:
        return text
    best = max(range(0, len(text) - n + 1, 40), key=lambda i: (len(KEY.findall(text[i:i + n])), -i))
    return "..." + text[best:best + n] + "..."


def show(p, full):
    print("## %s %s PMC%s model=%s alloc=%s" % (p["family"], p["nct"], str(p["pmcid"]).replace("PMC", ""),
          p["design"].get("interventionModel"), p["design"].get("allocation")))
    print("T:", p["title"])
    for i, a in enumerate(p["arms"]):
        d = a["description"] or ""
        print("A%d [%s] %s | %s | %s" % (i, a["type"], a["label"], "; ".join(a["interventions"]),
                                        d if full else short(d, 220)))
    for k, e in enumerate(p["article"]):
        print("@%d %s" % (e["offset"], e["text"] if full else short(e["text"], 700 if k == 0 else 380)))
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--packets", required=True)
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--family")
    ap.add_argument("range", nargs="*", type=int)
    a = ap.parse_args()
    fams = [r["family"] for r in json.load(open(a.candidates))["families"]
            if not r["excluded"] and (r["second_pass"] or not a.sample)]
    if a.family:
        fams = [a.family]
    else:
        fams = fams[a.range[0]:a.range[1]]
    for f in fams:
        show(json.load(open(os.path.join(a.packets, f + ".json"))), a.full or bool(a.family))


if __name__ == "__main__":
    main()
