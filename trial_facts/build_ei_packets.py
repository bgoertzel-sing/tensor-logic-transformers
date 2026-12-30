"""Blind Evidence Inference packets for pass A (all readable items) and pass B (the 20% sample). Offline.

  python3 build_ei_packets.py            writes <evidence>/packets/EI-A-nn and EI-B-nn, and ei/packets.tsv (counts, no text)

A packet: RULES.md, view.py, trial_score.py (format check), arms.tsv, prompts.tsv (blank) and texts/. Only article ids, prompt texts and article texts
go in. Evidence Inference labels, evidence offsets, P1d and P1e values are never opened here. Articles are put in
order by a seeded hash with a different salt per pass, so neither order nor packet number says anything about pass A,
and pass A packets don't say which articles are in the sample.
Pass A sheets have no polarity and evidence columns: for those two, pass A is the Evidence Inference majority (B3.2).
"""
import collections, csv, hashlib, html, os, re, shutil
import sample

EV = os.environ.get("P2B_EV", "/srv/hive-evidence/t-2026-12-30-tlt-p2b-trial-facts-kit")
SIZE = 500  # prompts per packet, before the last article is added
SALT = "tlt-p2b-packets-2026-12-30|"
ARMS = ["pmcid", "string_id", "string", "arm", "arm_at", "receives", "receives_at", "note"]
PROMPTS = ["pmcid", "prompt", "outcome", "int", "cmp", "contrast", "contrast_at", "endpoint", "endpoint_at", "time",
           "time_at", "polarity", "evidence", "note"]
show = lambda s: " ".join(html.unescape(html.unescape(s)).split())


def sheets(ps):
    """Blank rows of one article. Strings are numbered in alphabetical order, not by role."""
    k = ps[0]["PMCID"]
    text = {show(p[c]).lower(): show(p[c]) for p in ps for c in ("Intervention", "Comparator")}
    sid = {s: f"S{i + 1}" for i, s in enumerate(sorted(text))}
    arms = [{"pmcid": k, "string_id": sid[s], "string": text[s]} for s in sorted(text)]
    pr = [{"pmcid": k, "prompt": p["PromptID"], "outcome": show(p["Outcome"]), "int": sid[show(p["Intervention"]).lower()],
           "cmp": sid[show(p["Comparator"]).lower()]} for p in sorted(ps, key=lambda p: int(p["PromptID"]))]
    return arms, pr


def write(fp, cols, rows):
    with open(fp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, restval="", delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        w.writeheader()
        w.writerows(rows)


def main():
    arts, _ = sample.articles()
    by = collections.defaultdict(list)
    for p in sample.table("prompts_merged.csv"):
        by[p["PMCID"]].append(p)
    out, seen = [], collections.Counter()
    for pas in "AB":
        ks = [r["pmcid"] for r in arts if r["status"] == "read" and (pas == "A" or r["in_sample"])]
        ks.sort(key=lambda k: hashlib.sha256(f"{SALT}{pas}|{k}".encode()).hexdigest())
        packs, n = [[]], 0
        for k in ks:
            if n >= SIZE:
                packs.append([])
                n = 0
            packs[-1].append(k)
            n += len(by[k])
        cols = [c for c in PROMPTS if pas == "B" or c not in ("polarity", "evidence")]
        for i, pk in enumerate(packs):
            name = f"EI-{pas}-{i + 1:02d}"
            d = f"{EV}/packets/{name}"
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d + "/texts")
            A, P = [], []
            for k in pk:
                a, p = sheets(by[k])
                A += a
                P += p
                shutil.copyfile(sample.text_path(k), f"{d}/texts/PMC{k}.txt")
            write(d + "/arms.tsv", ARMS, A)
            write(d + "/prompts.tsv", cols, P)
            for f in ("RULES.md", "view.py", "trial_score.py"):
                shutil.copyfile(f"{sample.HERE}/{f}", f"{d}/{f}")
            seen[pas, "articles"] += len(pk)
            seen[pas, "prompts"] += len(P)
            out.append({"packet": name, "articles": len(pk), "strings": len(A), "prompts": len(P),
                        "text_bytes": sum(os.path.getsize(f"{d}/texts/PMC{k}.txt") for k in pk)})
    assert (seen["A", "articles"], seen["A", "prompts"]) == (3331, 12735)
    assert (seen["B", "articles"], seen["B", "prompts"]) == (660, 2523)
    write(sample.HERE + "/ei/packets.tsv", list(out[0]), out)
    for pas in "AB":
        x = [r for r in out if r["packet"][3] == pas]
        print(pas, len(x), "packets", {c: sum(r[c] for r in x) for c in ("articles", "strings", "prompts", "text_bytes")})


if __name__ == "__main__":
    main()
