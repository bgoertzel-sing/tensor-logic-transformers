"""Shared helpers of the P1c bibliography test (bib_*). Registry-id rules and union-find are copied from the
P1a census (census/census.py: REG, norm_reg, prim_regs, DSU; same author), so families are built by the same rule."""
import hashlib
import re

REG = re.compile(r"\b(NCT\d{8}|ISRCTN\d{8}|ACTRN\d{14}|ChiCTR[-A-Z]*\d{6,}|IRCT\d{6,}N?\d*|CTRI/\d{4}/\d{2,3}/\d{4,6}|"
                 r"DRKS\d{8}|NTR\d{3,5}|UMIN\d{9}|EudraCT\s*(?:No\.?|number)?:?\s*\d{4}-\d{6}-\d{2}|PACTR\d{15})\b")

SPLIT_SEED = hashlib.sha256(b"tlt-p1-split-2026-12-28").hexdigest()


def norm_reg(s):
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"^EudraCT(No\.?|number)?:?", "EUDRACT", s)
    return s.upper()


def prim_regs(r):
    """Primary registry ids (B3.4): DataBank accessions that look like registry ids, plus ids in the abstract."""
    db = set(norm_reg(a) for n, a in r["databanks"] if a and REG.fullmatch(a.strip()))
    return db | set(r["abstract_regs"])


class DSU:
    def __init__(s):
        s.p = {}

    def f(s, x):
        s.p.setdefault(x, x)
        while s.p[x] != x:
            s.p[x] = s.p[s.p[x]]
            x = s.p[x]
        return x

    def u(s, a, b):
        s.p[s.f(a)] = s.f(b)


def hnum(s):
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


def bucket(f):
    """A4: family f goes to bucket int(sha256(seed + '|' + f), 16) mod 100."""
    return hnum(SPLIT_SEED + "|" + f) % 100


def side(f):
    """B1.3: 65% source, 35% test."""
    return "source" if bucket(f) < 65 else "test"
