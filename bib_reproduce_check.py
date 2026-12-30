"""P1c reproduce checks, used by bib_reproduce.sh (no network; writes only into the directories it is given).

  build   COMMITTED REBUILT          the rebuilt ledger rows 0-8 equal the committed rows (utc ignored; this includes
                                     every written file's sha256), every rebuilt file hashes as its row says, and the
                                     same hash is listed in the committed SHA256SUMS
  overlay COMMITTED REBUILT DST [STEP]
                                     DST := copy of COMMITTED with every file the build wrote replaced by the rebuilt
                                     one, the evaluate and report outputs removed, and the ledger cut after STEP
                                     (default freeze_threshold), so evaluate runs on the rebuilt graphs
  cut     LEDGER STEP                keep the ledger rows up to and including STEP
  eval    COMMITTED NEW              rows.json.gz equal field by field (logloss within 1e-9); programs.json and
                                     data/labels_heldout.json byte-equal; every exports/*.json.gz equal as JSON
  report  COMMITTED NEW FILE         FILE byte-equal, except that a rerun's own ledger times (open_heldout, evaluate,
                                     and in the train stage every step from labels_train on) stand where the committed
                                     times stood; any other difference fails
  heads   COMMITTED NEW              (train stage) per head the same kept and continued starts and the max weight
                                     difference; thresholds.json; GCN control weights
"""
import glob, gzip, hashlib, json, os, shutil, sys

BUILD_STEPS = 9          # ledger rows 0-8, freeze_sources .. leak_checks, are written by bib_build.py
EVAL_OUT = ["rows.json.gz", "programs.json", "data/labels_heldout.json", "exports",
            "tables.md", "summary.json", "u1.json", "misses.json"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rows(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def jload(p):
    if p.endswith(".gz"):
        with gzip.open(p, "rb") as f:
            return json.loads(f.read())
    with open(p) as f:
        return json.load(f)


def sums(root):
    out = {}
    with open(os.path.join(root, "SHA256SUMS")) as f:
        for l in f:
            h, p = l.rstrip("\n").split("  ", 1)
            out[p[2:] if p.startswith("./") else p] = h
    return out


def build(committed, rebuilt):
    c = rows(os.path.join(committed, "ledger.jsonl"))[:BUILD_STEPS]
    r = rows(os.path.join(rebuilt, "ledger.jsonl"))
    bad = []
    if len(r) != BUILD_STEPS:
        bad.append("rebuilt ledger has %d rows, expected %d" % (len(r), BUILD_STEPS))
    for a, b in zip(c, r):
        a, b = dict(a), dict(b)
        a.pop("utc"), b.pop("utc")
        if a != b:
            bad.append("ledger row %s (%s) differs" % (a["index"], a["step"]))
    S = sums(committed)
    n = 0
    for row in r:
        for p, h in row["wrote"].items():
            n += 1
            if sha(os.path.join(rebuilt, p)) != h:
                bad.append("rebuilt %s does not hash as its ledger row says" % p)
            if S.get(p) != h:
                bad.append("rebuilt %s differs from the committed SHA256SUMS" % p)
    wrote = {p for row in r for p in row["wrote"]}
    files = [os.path.relpath(p, rebuilt) for p in glob.glob(os.path.join(rebuilt, "data", "**", "*"), recursive=True)
             if os.path.isfile(p)]
    unlisted = [p for p in files if p not in wrote]
    if unlisted:
        bad.append("rebuilt files not in the ledger: %s" % unlisted[:5])
    for b in bad[:20]:
        print("BUILD_DIFF", b)
    print("build: %d files rebuilt from the frozen census and fetch records; ledger rows 0-%d compared: %s"
          % (n, BUILD_STEPS - 1, "SAME" if not bad else "DIFF (%d)" % len(bad)))
    return not bad


def cut(ledger, step):
    keep = []
    with open(ledger) as f:
        for l in f:
            if not l.strip():
                continue
            keep.append(l)
            if json.loads(l)["step"] == step:
                break
        else:
            sys.exit("no %s step in %s" % (step, ledger))
    with open(ledger, "w") as f:
        f.writelines(keep)
    print("ledger cut to %d rows (through %s)" % (len(keep), step))


def overlay(committed, rebuilt, dst, step="freeze_threshold"):
    shutil.copytree(committed, dst, symlinks=True)
    n = 0
    for row in rows(os.path.join(rebuilt, "ledger.jsonl")):
        for p in row["wrote"]:
            os.makedirs(os.path.dirname(os.path.join(dst, p)), exist_ok=True)
            shutil.copy2(os.path.join(rebuilt, p), os.path.join(dst, p))
            n += 1
    for p in EVAL_OUT:
        q = os.path.join(dst, p)
        if os.path.isdir(q):
            shutil.rmtree(q)
        elif os.path.exists(q):
            os.remove(q)
    print("overlay: %d rebuilt files placed in the run copy; evaluate and report outputs removed" % n)
    cut(os.path.join(dst, "ledger.jsonl"), step)


def eval_(committed, new):
    bad = []
    a, b = jload(os.path.join(committed, "rows.json.gz")), jload(os.path.join(new, "rows.json.gz"))
    if len(a) != len(b):
        bad.append("rows: %d vs %d" % (len(a), len(b)))
    worst = 0.0
    for i, (x, y) in enumerate(zip(a, b)):
        if set(x) != set(y):
            bad.append("row %d: fields differ" % i)
            continue
        for k in x:
            if k == "logloss":
                d = abs(x[k] - y[k])
                worst = max(worst, d)
                if d > 1e-9:
                    bad.append("row %d logloss differs by %g" % (i, d))
            elif x[k] != y[k]:
                bad.append("row %d field %s differs" % (i, k))
    for p in ("programs.json", "data/labels_heldout.json"):
        if sha(os.path.join(committed, p)) != sha(os.path.join(new, p)):
            bad.append("%s differs" % p)
    ce = sorted(os.path.relpath(p, committed) for p in glob.glob(os.path.join(committed, "exports/**/*.json.gz"), recursive=True))
    ne = sorted(os.path.relpath(p, new) for p in glob.glob(os.path.join(new, "exports/**/*.json.gz"), recursive=True))
    if ce != ne:
        bad.append("export file lists differ")
    for p in ce:
        if p in ne and jload(os.path.join(committed, p)) != jload(os.path.join(new, p)):
            bad.append("%s differs" % p)
    for x in bad[:20]:
        print("EVAL_DIFF", x)
    print("evaluate: %d rows, %d exports, programs.json and held-out labels compared (max logloss diff %.1e): %s"
          % (len(b), len(ne), worst, "SAME" if not bad else "DIFF (%d)" % len(bad)))
    return not bad


def report(committed, new, name):
    a = open(os.path.join(committed, name), "rb").read()
    b = open(os.path.join(new, name), "rb").read()
    if a == b:
        print("SAME %s" % name)
        return True
    c = {r["step"]: r["utc"] for r in rows(os.path.join(committed, "ledger.jsonl"))}
    n = {r["step"]: r["utc"] for r in rows(os.path.join(new, "ledger.jsonl"))}
    swapped = []
    for step, t in n.items():
        if step in c and c[step] != t and t.encode() in b:
            b = b.replace(t.encode(), c[step].encode())
            swapped.append(step)
    if a == b:
        print("SAME %s (the rerun's own ledger time for %s stands in for the committed one)" % (name, ", ".join(swapped)))
        return True
    print("DIFF %s" % name)
    return False


def _maxdiff(x, y):
    if isinstance(x, dict):
        if set(x) != set(y):
            return float("inf")
        return max([_maxdiff(x[k], y[k]) for k in x] or [0.0])
    if isinstance(x, list):
        if len(x) != len(y):
            return float("inf")
        return max([_maxdiff(u, v) for u, v in zip(x, y)] or [0.0])
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return abs(x - y)
    return 0.0 if x == y else float("inf")


def heads(committed, new):
    bad, worst = [], 0.0
    recs = sorted(glob.glob(os.path.join(committed, "models/*/*/seed*.record.json")))
    for rec in recs:
        rel = os.path.relpath(rec, committed)
        a, b = jload(rec), jload(os.path.join(new, rel))
        if a["kept"] != b["kept"] or a["continued"] != b["continued"]:
            bad.append("%s: kept %s/%s, continued %s/%s" % (rel, a["kept"], b["kept"], a["continued"], b["continued"]))
        w = rel.replace(".record.json", ".json")
        d = _maxdiff(jload(os.path.join(committed, w)), jload(os.path.join(new, w)))
        worst = max(worst, d)
        if d > 1e-6:
            bad.append("%s: weights differ by %g" % (w, d))
    td = _maxdiff(jload(os.path.join(committed, "thresholds.json")), jload(os.path.join(new, "thresholds.json")))
    if td > 1e-9:
        bad.append("thresholds.json differs by %g" % td)
    gd = 0.0
    try:
        import torch
        for p in sorted(glob.glob(os.path.join(committed, "gcn_models/*/*/*.pt"))):
            a = torch.load(p)
            b = torch.load(os.path.join(new, os.path.relpath(p, committed)))
            gd = max(gd, max(float((a[k] - b[k]).abs().max()) for k in a))
    except Exception as e:  # reported, not hidden
        bad.append("GCN comparison failed: %r" % (e,))
    for x in bad[:20]:
        print("TRAIN_DIFF", x)
    print("train: %d heads (max weight diff %.1e), thresholds (diff %.1e), GCN controls (max weight diff %.1e): %s"
          % (len(recs), worst, td, gd, "SAME" if not bad else "DIFF (%d)" % len(bad)))
    return not bad


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "cut":
        cut(*args)
        sys.exit(0)
    if cmd == "overlay":
        overlay(*args)
        sys.exit(0)
    ok = {"build": build, "eval": eval_, "heads": heads, "report": report}[cmd](*args)
    sys.exit(0 if ok else 1)
