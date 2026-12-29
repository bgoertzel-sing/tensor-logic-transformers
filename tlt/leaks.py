"""Leak checks of protocol A6 that apply to constructed graphs.

L1 family disjointness, L2 no held-out family record inside a training panel,
L3 vocabulary and candidate roster from training only, L4 opaque identifiers,
L5 display layout not correlated with the answer, L6 calibration and selection
read training files only (enforced by tlt.ledger.Store and checked here from
the ledger), and A5's frozen-before-held-out rule. L7-L10 concern real dates
and trials and do not apply to constructed graphs.
Each check raises LeakError on failure.
"""
import os
import re

from .ledger import LeakError

ID_RE = re.compile(r"^g?[a-z]{10}$")
DIGITS4 = re.compile(r"\d{4}")
ROOT_TYPES = {"Paper", "Trial", "Manuscript"}   # family-identity records


def l1_disjoint(id_index, split):
    """No entity id or family id occurs in both training and held-out graphs."""
    train, held = set(), set()
    for gid, ids in id_index.items():
        (train if split[gid] == "train" else held).update(ids + [gid])
    both = train & held
    if both:
        raise LeakError("L1: %d ids in both training and held-out, e.g. %s" % (len(both), sorted(both)[:3]))
    return {"train_ids": len(train), "heldout_ids": len(held), "shared": 0}


def l2_records(id_index, root_index, split):
    """No family-identity record (paper, trial, manuscript) of a held-out family
    occurs in any training graph, and the reverse."""
    bad = []
    owner = {}
    for gid, roots in root_index.items():
        for r in roots:
            owner[r] = gid
    for gid, ids in id_index.items():
        for e in ids:
            o = owner.get(e)
            if o is not None and o != gid and split[o] != split[gid]:
                bad.append((e, o, gid))
    if bad:
        raise LeakError("L2: %d family-identity records cross the split, e.g. %s" % (len(bad), bad[:3]))
    return {"family_records": len(owner), "crossing": 0}


def l3_vocabulary(vocab_reads, split, vocab, heldout_relations=None):
    """The vocabulary was built from training files only; report relations of
    held-out graphs that the head cannot use (not a leak, just reported)."""
    bad = [p for p in vocab_reads if split.get(os.path.basename(p)[:-5]) != "train"]
    if bad:
        raise LeakError("L3: vocabulary or roster built from non-training files: %s" % bad[:3])
    out = {"files_read": len(vocab_reads)}
    if heldout_relations is not None:
        out["heldout_relations_outside_vocab"] = sorted(set(heldout_relations) - set(vocab))
    return out


def l4_identifiers(id_index, entity_types, serialized_inputs, value_strings):
    """Opaque ids: every id is ten lowercase letters, maps to one entity (and
    one type), and no surface string (year digits, names) is in the model input."""
    seen = {}
    for gid, ids in id_index.items():
        if not ID_RE.match(gid):
            raise LeakError("L4: graph id %r is not opaque" % gid)
        for e in ids:
            if not ID_RE.match(e):
                raise LeakError("L4: id %r is not opaque" % e)
            if e in seen and seen[e] != gid:
                raise LeakError("L4: id %r names entities in two graphs" % e)
            seen[e] = gid
    for gid, types in entity_types.items():
        if len(types) != len(set(types)):
            raise LeakError("L4: duplicate id inside graph %s" % gid)
    for name, text in serialized_inputs:
        m = DIGITS4.search(text)
        if m:
            raise LeakError("L4: digit run %r in model input %s" % (m.group(0), name))
        for v in value_strings:
            if v and v in text:
                raise LeakError("L4: surface string %r in model input %s" % (v, name))
    return {"ids": len(seen), "inputs_scanned": len(serialized_inputs)}


DISPLAY_FIRST = {"bib": "listedFirst", "arm": "shownFirst", "evt": "firstEvent"}


def layout_share(graphs_with_gold):
    """Share of training queries (nonempty gold) for which a witness of the
    answer is the record displayed first in its block (the first reference
    printed under a paper, the first arm shown for a trial, the first event
    printed for a manuscript)."""
    hits = n = 0
    for g, gold in graphs_with_gold:
        rel = DISPLAY_FIRST[g["world"]]
        shown_first = {o for r, s, o in g["facts"] if r == rel}   # each record belongs to one parent block
        wit = _witnesses(g)
        for q in g["queries"]:
            ans = gold[q["qid"]]
            if not ans:
                continue
            n += 1
            if wit(q) & shown_first:
                hits += 1
    return hits, n


def _witnesses(g):
    """Witness records of a query under the gold rule (plain sets)."""
    f = [tuple(x) for x in g["facts"]]
    by = {}
    for r, s, o in f:
        by.setdefault(r, set()).add((s, o))

    def wit(q):
        t, a1, a2 = q["task"], q["a1"], q["a2"]
        if t == "bib_d1":
            return {r for (p, r) in by.get("cites", ()) if p == a1}
        if t in ("bib_d2", "bib_d3"):
            return {r for (p, r) in by.get("cites", ()) if p == a1 and (r, a2) in by.get("inJournal", ())}
        if t == "arm_d1":
            return {a1}
        if t in ("arm_d2", "arm_d3"):
            return {a for (a, tt) in by.get("armOf", ()) if tt == a1 and (a, a2) in by.get("armName", ())}
        if t == "evt_d3":
            return {e for (m, e) in by.get("hasEvent", ()) if m == a1 and (e, a2) in by.get("eventType", ())}
        raise KeyError(t)
    return wit


def l5_check(hits, n, randomized):
    share = hits / n if n else 0.5
    inside = 0.4 <= share <= 0.6
    if not inside and not randomized:
        raise LeakError("L5: answer displayed first in %.3f of training queries and layout not randomized" % share)
    return {"share_first": round(share, 4), "hits": hits, "n": n, "inside_band": inside, "randomized": randomized}


def l6_reads(ledger_rows, split, steps=("vocabulary", "labels_train", "layout_check", "train", "select", "calibrate", "freeze_threshold")):
    """Calibration, selection and every step before open_heldout read training files only."""
    for r in ledger_rows:
        if r["step"] in steps:
            for p in r["read"]:
                gid = os.path.basename(p)[:-5]
                if gid in split and split[gid] != "train":
                    raise LeakError("L6: step %s read held-out file %s" % (r["step"], p))
    return {"steps_checked": list(steps)}


def a5_frozen_first(ledger_rows, threshold_mtime, first_heldout_read_mtime):
    """The threshold file was written before any held-out file was opened
    (ledger order and file timestamps)."""
    steps = [r["step"] for r in ledger_rows]
    if "freeze_threshold" not in steps or "open_heldout" not in steps or \
            steps.index("freeze_threshold") > steps.index("open_heldout"):
        raise LeakError("A5: threshold not frozen before held-out opened (ledger order)")
    if first_heldout_read_mtime is not None and threshold_mtime > first_heldout_read_mtime:
        raise LeakError("A5: threshold file written after held-out read (timestamps)")
    return {"ok": True}
