"""Run ledger and held-out firewall of the P1c bibliography test (protocol A4, A6 L6).

Same rules as tlt.ledger (append-only JSON lines; each step in a fixed order records the UTC time, the files it read
and the SHA-256 of every file it wrote; a repeated, skipped or reordered step stops the run), with the step list of
this test and one addition: the run has two processes (training up to freeze_threshold, then a commit, then
evaluation), so the second one resumes the ledger instead of starting it again. It verifies every recorded checksum
when it resumes.
"""
import datetime
import gzip
import hashlib
import json
import os

ORDER = [
    "freeze_sources",     # A4 (1): source records frozen (checksums), retracted records excluded (A8)
    "assign_families",    # A4 (2): groups by union-find (B1.3, B3.4)
    "split",              # A4 (3): split by family (65/35)
    "publish_split",      # A4 (4): split file checksummed and published
    "layout_check",       # A6 L5 on native training panels; randomization decided before any training
    "build_train",        # A4 (5): training panels, opaque ids, layout, display-feedback copies (training families only)
    "vocabulary",         # L3: relation vocabulary, type roster and candidate rule from training files only
    "build_heldout",      # held-out panels, ids and edits from each family's own records (A4 exception)
    "leak_checks",        # L1, L2, L4 (assertions)
    "labels_train",       # gold labels of training questions
    "train",              # F3b head training
    "select",             # F3b selection among starts by training loss
    "train_controls",     # B1.7 GCN controls (training files only)
    "calibrate",          # A5 thresholds on training single-answer questions
    "freeze_threshold",   # weights and thresholds written; nothing later may change them
    "open_heldout",       # held-out graphs become readable
    "evaluate",           # head, export, gold, controls on held-out
    "report",
]


class LedgerError(RuntimeError):
    pass


class LeakError(RuntimeError):
    pass


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Ledger:
    def __init__(self, path, root, resume=False):
        self.path, self.root = path, root
        self.rows, self.current, self.reads = [], None, []
        if resume:
            with open(path) as f:
                self.rows = [json.loads(l) for l in f if l.strip()]
            self.verify()
        elif os.path.exists(path):
            os.remove(path)

    def done(self, step):
        return any(r["step"] == step for r in self.rows)

    def begin(self, step):
        if step not in ORDER:
            raise LedgerError("unknown step %r" % step)
        if self.done(step):
            raise LedgerError("step %r already recorded" % step)
        if ORDER.index(step) != len(self.rows):
            raise LedgerError("step %r out of order: expected %r" % (step, ORDER[len(self.rows)]))
        self.current, self.reads = step, []

    def note_read(self, rel):
        self.reads.append(rel)

    def end(self, step, written=(), info=None):
        if self.current != step:
            raise LedgerError("end(%r) without begin" % step)
        row = {"index": ORDER.index(step), "step": step, "utc": now(), "read": sorted(set(self.reads)),
               "wrote": {p: sha256_file(os.path.join(self.root, p)) for p in sorted(set(written))},
               "info": info or {}}
        self.rows.append(row)
        with open(self.path, "a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        self.current = None
        return row

    def verify(self):
        latest = {}
        for r in self.rows:
            latest.update(r["wrote"])
        bad = [p for p, h in latest.items() if sha256_file(os.path.join(self.root, p)) != h]
        if bad:
            raise LedgerError("checksum mismatch: %s" % bad[:5])
        return len(latest)


def write_json(root, rel, obj, gz=False):
    """Deterministic JSON (sorted keys; gzip with mtime 0 when gz)."""
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    txt = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    if gz:
        with open(p, "wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as g:
                g.write(txt)
    else:
        with open(p, "wb") as f:
            f.write(txt)
    return rel


def read_json(root, rel):
    p = os.path.join(root, rel)
    if rel.endswith(".gz"):
        with gzip.open(p, "rb") as f:
            return json.loads(f.read())
    with open(p) as f:
        return json.load(f)


class Store:
    """Graph files by side, behind the A4 firewall: a held-out file cannot be read before open_heldout."""

    def __init__(self, root, ledger):
        self.root, self.ledger = root, ledger

    def load(self, rel):
        if "/heldout/" in rel and not self.ledger.done("open_heldout"):
            raise LeakError("A4/L6: held-out file %s read during step %r, before the threshold was frozen"
                            % (rel, self.ledger.current))
        self.ledger.note_read(rel)
        return read_json(self.root, rel)
