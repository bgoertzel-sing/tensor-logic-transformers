"""Run once by whoever puts the files in place, before any training:  python3 phase2/manifest.py <data>

Writes <data>/manifest.json: checksum, number of records and questions, and the largest number of entities per file. It
prints counts only, no answer and no text. The checks refuse to pass without it or if a record has more than 32 entities.
"""
import hashlib
import json
import os
import sys

COUNTED = {"Study", "Polarity", "Arm", "Contrast", "Endpoint", "Intervention", "DrugClass", "Time"}


def main(data):
    out = {}
    files = ["train.jsonl"] + sorted(os.path.join("heldout", f) for f in os.listdir(os.path.join(data, "heldout")))
    for rel in files:
        with open(os.path.join(data, rel), "rb") as f:
            raw = f.read()
        recs = [json.loads(x) for x in raw.splitlines() if x.strip()]
        out[rel] = {"sha256": hashlib.sha256(raw).hexdigest(), "records": len(recs),
                    "questions": sum(len(r["questions"]) for r in recs),
                    "most_entities": max((sum(e[1] in COUNTED for e in r["entities"]) for r in recs), default=0)}
    with open(os.path.join(data, "manifest.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return out


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1, sort_keys=True))
