"""Rebuilds the rule head's answers from the export alone: the rule, the true facts and the write-back's table.

  python3 -m phase2.replay <run>.export.json.gz <run>.jsonl
Standard library and tlt_export only: no model, no network weights, no text. The answer and the score of every candidate
must come back. The soft head exports its weights over the bank; a candidate is returned if they add up to more than 0.5.
"""
import gzip
import json
import sys

from tlt_export import exporter


def replay(record, rows, tol=1e-3):
    table = {(t["fired"], t["returned"]): t["score"] for t in record["write_back"]}
    want, n, bad = {r["qid"]: r for r in rows}, 0, []
    for g in record["graphs"]:
        fx = exporter.Facts(g["facts"])
        for q in g["queries"]:
            rule, row = record["rules"][q["task"]], want[q["qid"]]
            cands = [e for e, t in g["entities"].items() if t == q["answer_type"]]
            run = lambda ops: exporter.run_program(ops, fx, g["entities"], q["a1"], q["a2"], q["answer_type"])
            n += 1
            if "mixture" in rule:
                sets = [(w, run(p)) for p, w in rule["mixture"]]
                back = {c for c in cands if sum(w for w, a in sets if c in a) > 0.5}
            else:
                back = set(run(exporter.choose_ops(rule["weights"])))
            score = {c: table[float(bool(back)), float(c in back)] for c in cands}
            ok = sorted(c for c in cands if score[c] > 0) == row["answer"] and set(score) == set(row["scores"]) \
                and all(abs(score[c] - row["scores"][c]) < tol * (1 + abs(score[c])) for c in cands)
            if not ok:
                bad.append(q["qid"])
    return {"questions": n, "not_reproduced": bad}


def main(export, rows):
    with gzip.open(export, "rt") as f:
        record = json.load(f)
    with open(rows) as f:
        r = replay(record, [json.loads(x) for x in f])
    print(f"{r['questions'] - len(r['not_reproduced'])} of {r['questions']} questions reproduced")
    return 1 if r["not_reproduced"] else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
