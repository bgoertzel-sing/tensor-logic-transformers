"""Gate language, amplitude fit and selection of paper sections 7.1-7.3 (design note section 1).

A drug pair is (base, adjunct), drug names in lower case. Literals:
  ("id", role, X)    role drug is X
  ("cls", role, C)   role drug has ATC level-3 class C          (None = unknown if the drug has no class)
  ("nid", "adjunct", X)  identified adjunct is not X             (only with negation, as in 7.3)
A gate is a sorted tuple of at most two literals; () with const=True/False are the constant gates (length 0).
Every literal depends only on the drug pair, so all trials of one pair fire together: with equal pair weights the
loss of a gate depends on the data only through the pair-mean residuals (plus a term common to all gates).
"""
from itertools import combinations
import classes as _classes

B = 0.72622            # persistence slope of paper 7.1
TOL = 1e-9

BASES = ["sumatriptan", "rizatriptan", "zolmitriptan", "naratriptan", "almotriptan", "eletriptan", "frovatriptan",
         "naltrexone"]
ADJUNCTS = ["naproxen", "meloxicam", "dexketoprofen", "ibuprofen", "diclofenac", "acetaminophen", "metoclopramide",
            "domperidone"]
ROSTER = [(b, a) for b in BASES for a in ADJUNCTS]


class Gate:
    def __init__(self, lits=(), const=None):
        self.lits = tuple(sorted(lits))
        self.const = const          # True/False for constant gates, else None

    @property
    def length(self):
        return 0 if self.const is not None else len(self.lits)

    def __repr__(self):
        if self.const is not None:
            return "always on" if self.const else "always off"
        sym = {"id": "=", "cls": "in", "nid": "!="}
        return " and ".join(f"{r} {sym[k]} {v}" for k, r, v in self.lits)

    def __call__(self, pair, cls=None):
        """1, 0, or None (unknown: a class literal on a drug with no ATC class)."""
        if self.const is not None:
            return int(self.const)
        cls = cls or _classes.classes
        val = 1
        for kind, role, v in self.lits:
            drug = pair[0] if role == "base" else pair[1]
            if drug in (None, "unknown"):      # drug not identified: no literal about it can be evaluated
                t = None
            elif kind == "id":
                t = drug == v
            elif kind == "nid":
                t = drug != v
            else:
                c = cls(drug)
                if not c:
                    t = None
                else:
                    t = v in c
            if t is None:
                val = None if val != 0 else 0
            elif not t:
                return 0
        return val


def literals(source_pairs, negation, cls=None):
    cls = cls or _classes.classes
    lits = set()
    for b, a in source_pairs:
        for role, d in (("base", b), ("adjunct", a)):
            lits.add(("id", role, d))
            for c in cls(d):
                lits.add(("cls", role, c))
        if negation:
            lits.add(("nid", "adjunct", a))
    return sorted(lits)


def all_gates(source_pairs, negation, cls=None):
    L = literals(source_pairs, negation, cls)
    gs = [Gate(const=True), Gate(const=False)]
    gs += [Gate((l,)) for l in L]
    gs += [Gate(c) for c in combinations(L, 2)]
    return gs


def fit(gate, pair_resid, cls=None):
    """pair_resid: {pair: mean residual}; each pair weight 1. Returns (delta, loss) of Eq. 16."""
    fired = [r for p, r in pair_resid.items() if gate(p, cls) == 1]
    delta = max(0.0, sum(fired) / len(fired)) if fired else 0.0
    loss = sum((r - delta * (gate(p, cls) == 1)) ** 2 for p, r in pair_resid.items())
    return delta, loss


def coverage(gate, cls=None):
    return sum(gate(p, cls) == 1 for p in ROSTER)


def select(pair_resid, negation, cls=None):
    """Returns dict: S (shortest minimizers), selected (max coverage), delta, loss, all fits."""
    gs = all_gates(list(pair_resid), negation, cls)
    fits = [(g, *fit(g, pair_resid, cls)) for g in gs]
    best = min(l for _, _, l in fits)
    mins = [(g, d, l) for g, d, l in fits if l <= best + TOL * max(1.0, abs(best))]
    short = min(g.length for g, _, _ in mins)
    S = [(g, d) for g, d, l in mins if g.length == short]
    covs = {repr(g): coverage(g, cls) for g, _ in S}
    top = max(covs.values())
    sel = [g for g, _ in S if covs[repr(g)] == top]
    return {"S": S, "coverage": covs, "selected": sel, "loss": best, "fits": fits}


def pattern(gate, pairs, cls=None):
    return tuple(gate(p, cls) for p in pairs)
