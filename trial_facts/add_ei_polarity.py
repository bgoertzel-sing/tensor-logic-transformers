"""Complete a filled pass A for Evidence Inference: polarity and evidenceSpan come from the EI annotators (B3.2).

  python3 add_ei_polarity.py --check          counts under the protocol rule must equal the published ones
  python3 add_ei_polarity.py IN_DIR OUT_DIR   copies the arms sheets, adds polarity, evidence and from_ei to the prompts

Run it only after pass B is finished, and never write into a packet folder: OUT_DIR holds pass A values.
Polarity: majority over rows with Valid Label = True; tie, no valid row or no row = unknown. Evidence: the offsets of the
valid rows that gave the majority label, empty if none has offsets.
"""
import collections, csv, glob, os, shutil, sys
import sample
from build_ei_packets import PROMPTS, write

NAME = {"significantly increased": "increased", "significantly decreased": "decreased",
        "no significant difference": "no difference"}


def offsets(a):
    try:
        s, e = int(a["Evidence Start"]), int(a["Evidence End"])
    except ValueError:
        return None
    return (s, e) if 0 <= s < e else None


def ei():
    """{prompt: (polarity, evidence)} for all 12,865 prompts."""
    rows = collections.defaultdict(list)
    for a in sample.table("annotations_merged.csv"):
        if a["Valid Label"] == "True":
            rows[a["PromptID"]].append(a)
    out = {}
    for p in sample.table("prompts_merged.csv"):
        v = rows[p["PromptID"]]
        c = collections.Counter(a["Label"] for a in v).most_common()
        if not c or (len(c) > 1 and c[0][1] == c[1][1]):
            out[p["PromptID"]] = ("unknown", "")
            continue
        at = sorted({offsets(a) for a in v if a["Label"] == c[0][0]} - {None})
        out[p["PromptID"]] = (NAME[c[0][0]], ";".join(f"{s}-{e}" for s, e in at))
    return out


def main():
    E = ei()
    n = collections.Counter(p for p, _ in E.values())
    assert n == {"no difference": 5620, "increased": 3889, "decreased": 3048, "unknown": 308}, n  # B3.2
    if sys.argv[1:] == ["--check"]:
        print(dict(n), "with a pointer:", sum(bool(e) for _, e in E.values()))
        ok = {r["pmcid"] for r in sample.articles()[0] if r["status"] == "read"}
        ids = [p["PromptID"] for p in sample.table("prompts_merged.csv") if p["PMCID"] in ok]
        print("readable:", dict(collections.Counter(E[i][0] for i in ids)), "with a pointer:", sum(bool(E[i][1]) for i in ids))
        return
    src, dst = sys.argv[1:]
    assert "/packets" not in os.path.abspath(dst), "never into a packet folder"
    os.makedirs(dst)
    for fp in sorted(glob.glob(src + "/**/*.tsv", recursive=True)):
        name = os.path.relpath(fp, src).replace("/", "_")
        if "prompts" not in os.path.basename(fp):
            name = "arms_" + name
            shutil.copyfile(fp, f"{dst}/{name}")
            continue
        rows = list(csv.DictReader(open(fp, newline="", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
        for r in rows:
            r["polarity"], r["evidence"] = E[r["prompt"]]
            r["from_ei"] = "1"
        write(f"{dst}/prompts_{name}", PROMPTS + ["from_ei"], rows)


if __name__ == "__main__":
    main()
