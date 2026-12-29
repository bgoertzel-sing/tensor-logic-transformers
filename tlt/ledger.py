"""Run ledger (protocol A4) and the store that enforces it.

The ledger is an append-only JSON-lines file. Each step of the fixed order
writes one row with the step name, its index, the UTC time, the files it read,
and the SHA-256 of every file it wrote. A step may only follow the step before
it in ORDER; a repeated, skipped or reordered step raises LedgerError and stops
the run. verify() re-hashes every recorded file.

The Store hands out graph files. Until the ledger holds 'open_heldout' (which
can only follow 'freeze_threshold'), a held-out graph cannot be read: that is
the A4 firewall and leak check L6 (calibration and selection read training
files only). Every read is logged against the current step.
"""
import datetime
import hashlib
import json
import os

ORDER = [
    "freeze_sources",     # (1) source records frozen (checksums)
    "assign_families",    # (2) family assignment
    "split",              # (3) split by family
    "publish_split",      # (4) split file checksummed and published
    "leak_checks_ids",    # L1, L2, L4 on the id index (no answers read)
    "vocabulary",         # (5) relation vocabulary and type roster: training only (L3)
    "labels_train",       # gold labels of training questions
    "layout_check",       # L5
    "train",              # F2, F3
    "select",             # init selection by training loss (F2)
    "calibrate",          # A5 threshold on training single-answer questions
    "freeze_threshold",   # weights + thresholds written; nothing later may change them
    "open_heldout",       # held-out graphs become readable
    "evaluate",           # head, export, gold on held-out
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


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Ledger:
    def __init__(self, path, root):
        self.path = path
        self.root = root
        self.rows = []
        self.current = None
        self.reads = []
        if os.path.exists(path):
            os.remove(path)

    def done(self, step):
        return any(r["step"] == step for r in self.rows)

    def begin(self, step):
        if step not in ORDER:
            raise LedgerError("unknown step %r" % step)
        i = ORDER.index(step)
        if self.done(step):
            raise LedgerError("step %r already recorded" % step)
        want = len(self.rows)
        if i != want:
            raise LedgerError("step %r out of order: expected %r" % (step, ORDER[want]))
        self.current = step
        self.reads = []

    def note_read(self, relpath):
        self.reads.append(relpath)

    def end(self, step, written=(), info=None):
        if self.current != step:
            raise LedgerError("end(%r) without begin" % step)
        row = {"index": ORDER.index(step), "step": step, "utc": _now(),
               "read": sorted(set(self.reads)),
               "wrote": {p: sha256_file(os.path.join(self.root, p)) for p in sorted(written)},
               "info": info or {}}
        self.rows.append(row)
        with open(self.path, "a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        self.current = None
        return row

    def verify(self):
        """Every recorded file still has its recorded SHA-256 (last write wins)."""
        latest = {}
        for r in self.rows:
            latest.update(r["wrote"])
        bad = [p for p, h in latest.items() if sha256_file(os.path.join(self.root, p)) != h]
        if bad:
            raise LedgerError("checksum mismatch: %s" % bad)
        return len(latest)


class Store:
    """Graph files by id, behind the A4 firewall."""

    def __init__(self, root, ledger, split):
        self.root = root
        self.ledger = ledger
        self.split = split  # gid -> "train" | "heldout"

    def path(self, gid):
        return os.path.join("data", "graphs", gid + ".json")

    def load(self, gid):
        side = self.split[gid]
        if side == "heldout" and not self.ledger.done("open_heldout"):
            raise LeakError("A4/L6: held-out graph %s read during step %r, before the threshold was frozen"
                            % (gid, self.ledger.current))
        rel = self.path(gid)
        p = os.path.join(self.root, rel)
        self.ledger.note_read(rel)
        with open(p) as f:
            return json.load(f)
