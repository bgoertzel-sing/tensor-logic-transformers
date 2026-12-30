"""Checks the article texts against the pinned digest (they stay outside the repository). Offline, runs no rule.

  python3 inputs.py write    writes inputs.json (done once)
  python3 inputs.py          refuses if a text or P1e's mapping has changed
"""
import hashlib, json, os, sys
import facts as F


def digest():
    _, _, split, _ = F.load()  # also checks the mapping's own checksum
    h, n, missing = hashlib.sha256(), 0, []
    for p in sorted(split):
        fp = f"{F.TEXT}/PMC{p}.txt"
        if not os.path.exists(fp):
            missing.append(p)
            continue
        h.update(f"PMC{p} {hashlib.sha256(open(fp, 'rb').read()).hexdigest()}\n".encode())
        n += 1
    return {"articles in the split": len(split), "texts": n, "no text": missing, "sha256 of the sorted text checksums": h.hexdigest(),
            "mapping.json sha256": F.MAPPING_SHA}


if __name__ == "__main__":
    fp, d = F.HERE + "/inputs.json", digest()
    if sys.argv[1:] == ["write"]:
        json.dump(d, open(fp, "w"), indent=1, sort_keys=True)
    assert d == json.load(open(fp)), "article texts differ from the pinned ones"
    print("inputs ok:", d["texts"], "texts,", d["sha256 of the sorted text checksums"][:16])
