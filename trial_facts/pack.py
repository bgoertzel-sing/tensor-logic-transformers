"""Check that every packet is blank and blind, then zip it. Offline.

  python3 pack.py            checks, writes <evidence>/zips/NAME.zip and zips.tsv (sizes, SHA-256)

Checks: only the expected files; every value column empty; no article twice in one pass; pass B is exactly the sample;
the rules and the viewer are the committed ones; no Evidence Inference label or offset column, and no note.
"""
import collections, csv, glob, hashlib, os, zipfile
import sample
from build_ei_packets import ARMS, EV, PROMPTS, write

GIVEN = {"pmcid", "string_id", "string", "prompt", "outcome", "int", "cmp"}
rows = lambda fp: list(csv.DictReader(open(fp, newline="", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
sha = lambda b: hashlib.sha256(b).hexdigest()


def check(d):
    """The article ids of one packet, after the checks."""
    name = os.path.basename(d)
    later = name.startswith("LP")
    assert set(os.listdir(d)) == {"RULES.md", "view.py", "trial_score.py", "arms.tsv", "prompts.tsv", "texts"} | ({"registry.tsv"} if later else set()), d
    for f in ("RULES.md", "view.py", "trial_score.py"):
        assert open(f"{d}/{f}", "rb").read() == open(f"{sample.HERE}/{f}", "rb").read(), f"{name}: old {f}"
    a, p = rows(d + "/arms.tsv"), rows(d + "/prompts.tsv")
    want = PROMPTS if name.startswith("EI-B") else [c for c in PROMPTS if c not in ("polarity", "evidence")]
    want = PROMPTS[:-1] + ["registry_outcome", "note"] if later else want
    assert list(a[0]) == ARMS and list(p[0]) == want, f"{name}: columns"
    given = {"pmcid", "string_id", "prompt"} if later else GIVEN
    for r in a + p:
        assert all(bool(v) == (c in given) for c, v in r.items()), f"{name}: a filled value or an empty text: {r}"
    ids = {r["pmcid"] for r in p}
    ext = ".xml" if later else ".txt"
    assert ids == {r["pmcid"] for r in a} and {f"PMC{k}{ext}" for k in ids} == set(os.listdir(d + "/texts")), name
    return ids


def main():
    art = {r["pmcid"]: r for r in sample.articles()[0] if r["status"] == "read"}
    seen, out = collections.defaultdict(list), []
    os.makedirs(EV + "/zips", exist_ok=True)
    for d in sorted(glob.glob(EV + "/packets/*") + glob.glob(EV + "/reserve/*")):
        name = os.path.basename(d)
        seen[name.rsplit("-", 1)[0]] += check(d)
        fp = f"{EV}/zips/{name}.zip"
        with zipfile.ZipFile(fp, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(glob.glob(d + "/**/*", recursive=True)):
                if os.path.isfile(f):
                    i = zipfile.ZipInfo(name + f[len(d):], (2026, 12, 30, 0, 0, 0))
                    i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                    z.writestr(i, open(f, "rb").read())
        b = open(fp, "rb").read()
        out.append({"zip": name + ".zip", "bytes": len(b), "sha256": sha(b)})
    for k, v in seen.items():
        assert len(v) == len(set(v)), f"{k}: an article is in two packets"
    assert set(seen["EI-A"]) == set(art) and set(seen["EI-B"]) == {k for k, r in art.items() if r["in_sample"]}
    assert len(seen["LP-A"]) == 100 and len(seen["LP-R-A"]) == 30 and not set(seen["LP-A"]) & set(seen["LP-R-A"])
    write(sample.HERE + "/zips.tsv", list(out[0]), out)
    print(len(out), "packets blank, blind and zipped:", {k: len(v) for k, v in seen.items()}, sum(r["bytes"] for r in out), "bytes")


if __name__ == "__main__":
    main()
