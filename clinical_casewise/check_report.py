"""Checks on the last step of P1h, offline.

  python3 check_report.py [reader-R1.md reader-R2.md]

1. Every file in FIXED_SHA256SUMS and LOCK_SHA256SUMS is unchanged, and both lists are the ones committed at the lock.
2. late_values.tsv equals the readers' tables row by row (only if the two reports are given; they aren't in this repository).
3. check_no_outcomes.py, unchanged, finds the late values now: by design. Every hit must lie in a file of this last step.
"""
import hashlib, os, re, subprocess, sys
import model as M
LOCK = "e104351"
LISTS = ["FIXED_SHA256SUMS", "LOCK_SHA256SUMS"]
LAST_STEP = {"late_values.tsv", "REPORT.md", "late_checks.py", "test_late_checks.py", "results/SCORES.md", "results/LATE_CHECKS.md"}
COLS = "trial arm reader percent events n definition analysis_set note".split()


def locked_files():
    bad, names = [], []
    for name in LISTS:
        for l in open(f"{M.HERE}/{name}", encoding="utf-8"):
            want, f = l.rstrip("\n").split("  ", 1)
            names.append(f)
            if hashlib.sha256(open(f"{M.HERE}/{f}", "rb").read()).hexdigest() != want:
                bad.append(f)
        old = subprocess.run(["git", "-C", M.HERE, "show", f"{LOCK}:./{name}"], capture_output=True)
        if old.returncode or old.stdout != open(f"{M.HERE}/{name}", "rb").read():
            bad.append(f"{name} (against commit {LOCK})")
    print(f"locked files: {len(names)} checked, {len(bad)} changed; late_values.tsv in a list: {'late_values.tsv' in names}")
    return bad


def reader_table(path):
    block = open(path, encoding="utf-8").read().split("## Table", 1)[1].split("```")[1].strip("\n").split("\n")
    assert block[0].split("\t") == COLS, path
    out = {}
    for l in block[1:]:
        r = dict(zip(COLS, l.split("\t"), strict=True))
        r["percent"] = r["percent"].rstrip("%")          # R1 prints a % sign, the file holds plain numbers
        out[r["trial"], r["arm"], r["reader"]] = r
    return out


def late_values(paths):
    given = {k: r for p in paths for k, r in reader_table(p).items()}
    have = {(r["trial"], r["arm"], r["reader"]): r for r in M.read(M.HERE + "/late_values.tsv")}
    bad = [k for k, r in given.items() if have.get(k) != r]
    filled_only_here = [k for k, r in have.items() if k not in given and any(r[c] for c in COLS[3:])]
    a, b = ({k[:2]: tuple(r[c] for c in ("percent", "events", "n", "definition")) for k, r in given.items() if k[2] == rd} for rd in M.READERS)
    print(f"late values: {len(given)} reader rows, {len(bad)} differ from the file, {len(filled_only_here)} filled without a reader row; "
          f"readers agree on percent, events, n and definition in {sum(a[k] == b.get(k) for k in a)} of {len(a)} arms")
    return bad + filled_only_here + [k for k in a if a[k] != b.get(k)]


def outcome_hits():
    p = subprocess.run([sys.executable, M.HERE + "/../clinical_census/check_no_outcomes.py", M.HERE], capture_output=True, text=True)
    head, *hits = p.stdout.strip().split("\n")
    n = int(re.search(r"hits: (\d+)", head).group(1))
    where = {}
    for h in hits:
        f = os.path.relpath(h.rsplit(":", 1)[0], M.HERE)
        where[f] = where.get(f, 0) + 1
    print(head)
    print(f"by design, exit {p.returncode}: hits per file {where}" + ("" if n == len(hits) else f"; only {len(hits)} of {n} printed"))
    bad = [f for f in where if f not in LAST_STEP]
    if "canary caught: True" not in head or not where.get("late_values.tsv") or n != len(hits):
        bad.append("the check did not run as expected")
    return bad


if __name__ == "__main__":
    bad = locked_files()
    if len(sys.argv) == 3:
        bad += late_values(sys.argv[1:])
    else:
        print("late values against the readers' reports: not run (give the two reports as arguments)")
    bad += outcome_hits()
    print("PROBLEMS: " + "; ".join(map(str, bad)) if bad else "check ok")
    sys.exit(1 if bad else 0)
