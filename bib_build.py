"""P1c: the bibliography test B1 on real citation records, data steps (protocol A4 steps 1-5, B1.1-B1.6, A6, A8).

Ledger steps written here, in A4's order, each with its files' SHA-256 before the next step starts:
  freeze_sources   input files checked against the census SHA256SUMS and the fetch SHA256SUMS; retracted records
                   excluded (A8); every excluded record type counted with its reason
  assign_families  union-find of B1.3 (revision 3 join) and B3.4; family id = smallest PMID (A4, F30)
  split            sha256(seed + "|" + f) mod 100 < 65 -> source, else test (A4, B1.3)
  publish_split    the split file's SHA-256 in the ledger and in data/split.sha256
  layout_check     L5 on the native source panels; randomization decided before any training
  build_train      120 source panels (4 groups, 4 native queries, tasks rotated), display-feedback copies, the 128
                   calibration questions of B1.4; opaque ids per family
  vocabulary       L3: relation vocabulary, type roster, candidate rule, from training graph files only
  build_heldout    60 test panels with every applicable edit per native query (B1.6), 5.2 pair panels (B1.4)
  leak_checks      L1, L2, L4 assertions
Graph files (model input) hold only opaque ids, relation, type and task names. Keys (PMIDs, journal ids, years,
dates, NCT ids, hashed arm labels) are kept apart in keys_*.json.gz for scoring and tracing; no article text anywhere.
Usage: python3 bib_build.py --census DIR --fetch DIR --out results_p1c
"""
import argparse, collections, glob, gzip, hashlib, json, os, random, re, string, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bib_common import SPLIT_SEED, DSU, prim_regs, hnum, bucket, side  # noqa: E402
from bib_ledger import Ledger, LeakError, write_json, read_json, sha256_file, Store  # noqa: E402
import bib_fetch  # noqa: E402

TASKS = ["arm_d3", "evt_d3", "bib_d3"]          # (i), (ii), (iii) of B1.2, rotation order
SPEC = {
    "arm_d3": {"a1": "Trial", "a2": "ArmName", "answer": "Regimen", "depth": 3,
               "rule": "Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X)",
               "gold_prog": ["armOf^-1", "id", "armName^-1", "id", "receives"]},
    "evt_d3": {"a1": "Paper", "a2": "EventType", "answer": "Date", "depth": 3,
               "rule": "Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D)",
               "gold_prog": ["hasEvent", "id", "eventType^-1", "id", "eventDate"]},
    "bib_d3": {"a1": "Paper", "a2": "Journal", "answer": "Year", "depth": 3,
               "rule": "Ans(Y) <- cites(P, R) & inJournal(R, J) & publicationYear(R, Y)",
               "gold_prog": ["cites", "id", "inJournal^-1", "id", "publicationYear"]},
}
EVENT_TYPES = ["received", "revised", "accepted"]
N_SOURCE_PANELS, N_TEST_PANELS = 120, 60
QUOTA52 = {"empty": 120, "single": 120, "multiple": 30}
CAP52, N_CALIB52 = 40, 128
PREFIX_TYPE = {"P": "Paper", "R": "Ref", "J": "Journal", "Y": "Year", "E": "Event", "K": "EventType", "D": "Date",
               "T": "Trial", "A": "Arm", "N": "ArmName", "X": "Regimen", "S": "Position"}
SEMANTIC = ["cites", "inJournal", "publicationYear", "hasEvent", "eventType", "eventDate", "armOf", "armName", "receives"]
DISPLAY = ["listedUnder", "blockFirst", "position"]
EDITS = {"arm_d3": ["display_reversal", "renaming", "swap_regimens"],
         "evt_d3": ["display_reversal", "renaming"],
         "bib_d3": ["display_reversal", "renaming", "swap_years", "move_ref", "add_ref", "remove_ref"]}
ID_RE = re.compile(r"^[gq]?[a-z]{10}$")
DIGITS4 = re.compile(r"\d{4}")
CENSUS_FILES = ["census/out_rev2/pubmed_records.json", "census/out_rev3/ref_meta.json",
                "census/out_rev3/linked_pubmed_uncapped.json", "census/out_rev2/ei_pmcids.json"]


def h12(s):
    return hashlib.sha256(s.strip().lower().encode()).hexdigest()[:12]


def ktype(k):
    return PREFIX_TYPE[k.split(":", 1)[0]]


def card(s):
    return "empty" if not s else ("single" if len(s) == 1 else "multiple")


# ------------------------------------------------------------------ sources
def read_sums(path):
    out = {}
    for line in open(path):
        line = line.rstrip("\n")
        if line:
            hsh, p = line.split(None, 1)
            out[p.lstrip("*").lstrip("./")] = hsh
    return out


def esummary_pubtypes(cache_dir):
    """Publication types of every cited PMID, from the census esummary responses (no network)."""
    pt = {}
    for p in sorted(glob.glob(os.path.join(cache_dir, "*.gz"))):
        with gzip.open(p, "rb") as f:
            raw = f.read()
        if not raw.startswith(b'{"header":{"type":"esummary"'):
            continue
        res = json.loads(raw.decode("utf-8", "replace"), strict=False).get("result", {})
        for u in res.get("uids", []):
            pt[u] = res[u].get("pubtype", []) or []
    return pt


class Sources:
    def __init__(self, census_root, fetch_root):
        self.census_root, self.fetch_root = census_root, fetch_root
        c = lambda p: os.path.join(census_root, p)
        self.recs = json.load(open(c("census/out_rev2/pubmed_records.json")))
        self.meta = json.load(open(c("census/out_rev3/ref_meta.json")))
        self.linked = json.load(open(c("census/out_rev3/linked_pubmed_uncapped.json")))
        self.pmcids = json.load(open(c("census/out_rev2/ei_pmcids.json")))
        self.ref_pt = esummary_pubtypes(c("census/cache_rev3/ncbi"))
        self.studies, self.linked_pt, self.pmc, self.fetch_stats = bib_fetch.collect(
            c("census"), fetch_root, offline=True)


def freeze_sources(S, root):
    """A4 (1) and A8: checksums of every input; retracted records out; exclusions counted."""
    csums = read_sums(os.path.join(S.census_root, "SHA256SUMS"))
    fsums = read_sums(os.path.join(S.fetch_root, "SHA256SUMS"))
    lines, bad = [], []
    files = CENSUS_FILES + sorted("census/cache_rev3/ncbi/" + os.path.basename(p)
                                  for p in glob.glob(os.path.join(S.census_root, "census/cache_rev3/ncbi/*.gz")))
    for p in files:
        hsh = sha256_file(os.path.join(S.census_root, p))
        if csums.get(p) != hsh:
            bad.append(p)
        lines.append("%s  census:%s" % (hsh, p))
    for p in sorted(fsums):
        hsh = sha256_file(os.path.join(S.fetch_root, p))
        if fsums[p] != hsh:
            bad.append(p)
        lines.append("%s  fetch:%s" % (hsh, p))
    if bad:
        raise LeakError("freeze_sources: checksum mismatch %s" % bad[:5])
    with open(os.path.join(root, "data/sources.sha256"), "w") as f:
        f.write("\n".join(lines) + "\n")
    # A8 retraction rule
    pm_of_pmc = {r["pmcid"]: pm for pm, r in S.recs.items() if r.get("pmcid")}
    ret_ei = sorted({pm for pm, r in S.recs.items() if "Retracted Publication" in r["pubtypes"]} |
                    {pm_of_pmc[p] for p, v in S.pmc.items() if v and v.get("is_retracted") and p in pm_of_pmc}, key=int)
    ret_ref = sorted({u for u, t in S.ref_pt.items() if "Retracted Publication" in t}, key=int)
    ret_linked = sorted({u for u, t in S.linked_pt.items() if "Retracted Publication" in t}, key=int)
    S.retracted = set(ret_ei) | set(ret_ref) | set(ret_linked)
    ex = {"retracted_citing_papers": ret_ei, "retracted_cited_records": ret_ref,
          "retracted_linked_reports": ret_linked,
          "pmc_metadata_missing (not flagged; kept, unknown is not retracted)":
              sorted(p for p, v in S.pmc.items() if not v),
          "ei_pmcids_without_pubmed_record": sorted(set(S.pmcids) - set(pm_of_pmc), key=int)}
    write_json(root, "data/excluded_sources.json", ex)
    return ["data/sources.sha256", "data/excluded_sources.json"], {
        "census_files": len(files), "fetch_files": len(fsums), "checksums": "pass",
        "retracted": {"citing": len(ret_ei), "cited": len(ret_ref), "linked": len(ret_linked)},
        "fetch": S.fetch_stats}


# ------------------------------------------------------------------ families
def resolved_refs(S, pm):
    r = S.recs[pm]
    out, seen = [], set()
    for x in r["ref_pmids"]:
        m = S.meta.get(x)
        if x == pm or x in seen or x in S.retracted or not m or not m["j"] or not m["y"]:
            continue
        seen.add(x)
        out.append(x)
    return out


def eligible(S, pm):
    """F8: >= 90% of references resolved (PMID with journal and year), and >= 5 resolved; counting as the census."""
    r = S.recs[pm]
    if not r["n_refs"]:
        return False, "no reference list"
    ok = lambda x: x in S.meta and S.meta[x]["j"] and S.meta[x]["y"] and x not in S.retracted
    n_ok = sum(1 for x in r["ref_pmids"] if ok(x))
    if n_ok < 5:
        return False, "fewer than 5 resolved references"
    if n_ok / r["n_refs"] < 0.9:
        return False, "under 90% of references resolved"
    return True, ""


def assign_families(S):
    d = DSU()
    ei = [pm for pm in S.recs if pm not in S.retracted]
    for pm in ei:
        d.f("P" + pm)
        for x in prim_regs(S.recs[pm]):
            d.u("P" + pm, "R" + x)
    for n, xs in S.linked.items():
        for x in xs:
            if x not in S.retracted:
                d.u("P" + x, "R" + n)
    ident = {k[1:] for k in d.p if k[0] == "P"}
    for pm in ei:
        for x in S.recs[pm]["ref_pmids"]:
            if x != pm and x in ident:
                d.u("P" + pm, "P" + x)
    members = collections.defaultdict(list)
    for x in ident:
        members[d.f("P" + x)].append(x)
    regs = collections.defaultdict(set)
    for k in d.p:
        if k[0] == "R":
            regs[d.f(k)].add(k[1:])
    fams = {}
    for root, xs in members.items():
        fid = str(min(int(x) for x in xs))
        citing = sorted((x for x in xs if x in S.recs), key=int)
        el = [x for x in citing if eligible(S, x)[0]]
        fams[fid] = {"members": sorted(xs, key=int), "registry_ids": sorted(regs[root]), "citing": citing,
                     "eligible_citing": el}
    fam_of = {x: f for f, v in fams.items() for x in v["members"]}
    return fams, fam_of


# ------------------------------------------------------------------ record content
def trials_of(S, pm):
    out = []
    for n in sorted(x for x in prim_regs(S.recs[pm]) if x.startswith("NCT")):
        st = S.studies.get(n)
        if not st:
            continue
        ps = st["protocolSection"]
        ags = ps.get("armsInterventionsModule", {}).get("armGroups", []) or []
        arms = [(i, a["label"], list(a.get("interventionNames", []) or [])) for i, a in enumerate(ags) if a.get("label")]
        if arms:
            lu = ps.get("statusModule", {}).get("lastUpdatePostDateStruct", {}).get("date", "")
            out.append({"nct": n, "arms": arms, "last_update": lu})
    return out


def content(S, pm):
    """Keys, semantic facts with pointers, and native display blocks of one citing paper and its trials."""
    P = "P:" + pm
    facts, ptr, blocks = set(), {}, []
    refs = resolved_refs(S, pm)
    rkeys = []
    for x in refs:
        R, J, Y = "R:" + x, "J:" + str(S.meta[x]["j"]), "Y:%d" % S.meta[x]["y"]
        for fct, p in [(("cites", P, R), "pmid:%s efetch PubmedData/ReferenceList/Reference/ArticleIdList/ArticleId[@IdType='pubmed']=%s" % (pm, x)),
                       (("inJournal", R, J), "pmid:%s esummary-v2.0 result/%s/nlmuniqueid" % (x, x)),
                       (("publicationYear", R, Y), "pmid:%s esummary-v2.0 result/%s/pubdate" % (x, x))]:
            facts.add(fct)
            ptr[fct] = p
        rkeys.append(R)
    blocks.append([P, "ref", rkeys])
    ekeys = []
    for t, dt in S.recs[pm]["history"].items():
        if t not in EVENT_TYPES:
            continue
        E, K, D = "E:%s:%s" % (pm, t), "K:" + t, "D:" + dt
        p = "pmid:%s efetch PubmedData/History/PubMedPubDate[@PubStatus='%s']" % (pm, t)
        for fct in [("hasEvent", P, E), ("eventType", E, K), ("eventDate", E, D)]:
            facts.add(fct)
            ptr[fct] = p
        ekeys.append(E)
    blocks.append([P, "event", ekeys])
    trials = trials_of(S, pm)
    for tr in trials:
        T = "T:" + tr["nct"]
        akeys = []
        for i, label, ivs in tr["arms"]:
            A, N = "A:%s:%d" % (tr["nct"], i), "N:" + h12(label)
            base = "nct:%s ctgov-v2 protocolSection.armsInterventionsModule.armGroups[%d]" % (tr["nct"], i)
            lu = " lastUpdatePostDate=%s" % tr["last_update"]
            for fct, p in [(("armOf", A, T), base + lu), (("armName", A, N), base + ".label" + lu)]:
                facts.add(fct)
                ptr[fct] = p
            for iv in ivs:
                fct = ("receives", A, "X:" + h12(iv))
                facts.add(fct)
                ptr[fct] = base + ".interventionNames" + lu
            akeys.append(A)
        blocks.append([T, "arm", akeys])
    return {"pm": pm, "P": P, "facts": facts, "ptr": ptr, "blocks": blocks,
            "supports": {"bib_d3": bool(rkeys), "evt_d3": bool(ekeys), "arm_d3": bool(trials)}}


# ------------------------------------------------------------------ panels
def family_keyset(S, fams, f, cache={}):
    if f in cache:
        return cache[f]
    ks, mx = set(), 0
    for pm in fams[f]["eligible_citing"]:
        c = content(S, pm)
        for r, s, o in c["facts"]:
            ks.add(s)
            ks.add(o)
        ks.add(c["P"])
        ks.update(EVENT_TYPES and ["K:" + t for t in EVENT_TYPES])
        for parent, kind, ch in c["blocks"]:
            ks.add(parent)
            mx = max(mx, len(ch))
    ks.update("S:%d" % i for i in range(1, mx + 2))
    cache[f] = sorted(ks)
    return cache[f]


class Ids:
    """Opaque ids (L4): for family f and stream s, a Random seeded by (split seed, f, s) draws ten lowercase letters
    for each key of the family's own records in sorted order. In a panel, an entity takes the id of the panel family
    with the smallest family id among those whose records contain it. Every id is registered globally; one id never
    names two entities."""

    def __init__(self, S, fams):
        self.S, self.fams = S, fams
        self.tab, self.owner_of_id = {}, {}

    def table(self, f, stream):
        k = (f, stream)
        if k not in self.tab:
            rng = random.Random("%s|p1c-ids|%s|%s" % (SPLIT_SEED, stream, f))
            t = {}
            for key in family_keyset(self.S, self.fams, f):
                t[key] = self.draw(rng, (f, stream, key))
            self.tab[k] = t
        return self.tab[k]

    def draw(self, rng, owner):
        i = "".join(rng.choice(string.ascii_lowercase) for _ in range(10))
        if i in self.owner_of_id and self.owner_of_id[i] != owner:
            raise LeakError("L4: id collision %s" % i)
        self.owner_of_id[i] = owner
        return i

    def extra(self, f, stream, key):
        t = self.table(f, stream)
        if key not in t:
            rng = random.Random("%s|p1c-ids-extra|%s|%s|%s" % (SPLIT_SEED, stream, f, key))
            t[key] = self.draw(rng, (f, stream, key))
        return t[key]

    def label(self, tag):
        rng = random.Random("%s|p1c-label|%s" % (SPLIT_SEED, tag))
        return self.draw(rng, ("label", tag))


def owner_family(fams_in_panel, key_families, key):
    fs = key_families.get(key)
    return min(fs, key=int) if fs else None


class PanelState:
    """Semantic facts (keys), display blocks in display order, queries, the families present."""

    def __init__(self, groups, S, fams, randomized):
        self.facts, self.ptr, self.blocks, self.families, self.key_fams = set(), {}, [], [], collections.defaultdict(set)
        for f, pm in groups:
            c = content(S, pm)
            self.families.append(f)
            self.facts |= c["facts"]
            self.ptr.update(c["ptr"])
            for parent, kind, ch in c["blocks"]:
                ch = list(ch)
                if randomized:
                    random.Random("%s|p1c-layout|%s|%s|%s" % (SPLIT_SEED, f, parent, kind)).shuffle(ch)
                self.blocks.append([parent, kind, ch, f])
            for key in family_keyset(S, fams, f):
                self.key_fams[key].add(f)
        self.queries = []

    def copy(self):
        o = PanelState.__new__(PanelState)
        o.facts, o.ptr = set(self.facts), dict(self.ptr)
        o.blocks = [[p, k, list(ch), f] for p, k, ch, f in self.blocks]
        o.families, o.key_fams = list(self.families), self.key_fams
        o.queries = [dict(q) for q in self.queries]
        return o

    def display_facts(self):
        out, shown = set(), set()
        for parent, kind, ch, f in self.blocks:
            disp = []
            for c in ch:
                if kind == "ref" and c in shown:      # a shared reference is printed once, under the first block
                    continue
                shown.add(c)
                disp.append(c)
            for i, c in enumerate(disp):
                out.add(("listedUnder", c, parent))
                out.add(("position", c, "S:%d" % (i + 1)))
            if disp:
                out.add(("blockFirst", parent, disp[0]))
        return out

    def all_facts(self):
        return self.facts | self.display_facts()


def gold_keys(facts, task, a1, a2):
    by = collections.defaultdict(set)
    for r, s, o in facts:
        by[r].add((s, o))
    if task == "bib_d3":
        R = {r for (p, r) in by["cites"] if p == a1 and (r, a2) in by["inJournal"]}
        return {y for (r, y) in by["publicationYear"] if r in R}
    if task == "evt_d3":
        E = {e for (m, e) in by["hasEvent"] if m == a1 and (e, a2) in by["eventType"]}
        return {d for (e, d) in by["eventDate"] if e in E}
    if task == "arm_d3":
        A = {a for (a, t) in by["armOf"] if t == a1 and (a, a2) in by["armName"]}
        return {x for (a, x) in by["receives"] if a in A}
    raise KeyError(task)


def witnesses(facts, task, a1, a2):
    by = collections.defaultdict(set)
    for r, s, o in facts:
        by[r].add((s, o))
    if task == "bib_d3":
        return {r for (p, r) in by["cites"] if p == a1 and (r, a2) in by["inJournal"]}
    if task == "evt_d3":
        return {e for (m, e) in by["hasEvent"] if m == a1 and (e, a2) in by["eventType"]}
    return {a for (a, t) in by["armOf"] if t == a1 and (a, a2) in by["armName"]}


def native_query(S, f, pm, task):
    c = content(S, pm)
    rng = random.Random("%s|p1c-query|%s|%s" % (SPLIT_SEED, f, task))
    if task == "bib_d3":
        js = sorted({o for r, s, o in c["facts"] if r == "inJournal"})
        return {"task": task, "a1": c["P"], "a2": rng.choice(js)}
    if task == "evt_d3":
        ks = sorted({o for r, s, o in c["facts"] if r == "eventType"})
        return {"task": task, "a1": c["P"], "a2": rng.choice(ks)}
    ts = sorted({o for r, s, o in c["facts"] if r == "armOf"})
    T = rng.choice(ts)
    ns = sorted({o for r, s, o in c["facts"] if r == "armName" and ("armOf", s, T) in c["facts"]})
    return {"task": task, "a1": T, "a2": rng.choice(ns)}


def assemble_51(S, fams, fids, n_panels, tag):
    """B1.3: panels of 4 groups in seeded hash order; query slot j of panel k has task TASKS[(4k + j) mod 3] and takes
    the next unused group (hash order) whose displayed citing paper supports that task."""
    order = sorted(fids, key=lambda f: (hnum("%s|p1c-panel|%s" % (SPLIT_SEED, f)), f))
    shown = {f: fams[f]["eligible_citing"][0] for f in order}
    sup = {f: content(S, shown[f])["supports"] for f in order}
    used, panels = set(), []
    for k in range(n_panels):
        slots = []
        for j in range(4):
            t = TASKS[(4 * k + j) % 3]
            f = next((f for f in order if f not in used and sup[f][t]), None)
            if f is None:
                raise LeakError("protocol cannot be followed: no %s group left for %s panel %d task %s" % (tag, tag, k, t))
            used.add(f)
            slots.append({"family": f, "paper": shown[f], "task": t})
        panels.append(slots)
    supply = {t: sum(1 for f in order if sup[f][t]) for t in TASKS}
    return panels, supply


def to_graph(state, ids, gid, stream="native"):
    """Model input: ids only. Returns (graph, keymap id->key)."""
    facts = state.all_facts()
    keys = set()
    for r, s, o in facts:
        keys.add(s)
        keys.add(o)
    for q in state.queries:
        keys.add(q["a1"])
        keys.add(q["a2"])
    idm = {}
    for k in sorted(keys):
        f = owner_family(state.families, state.key_fams, k)
        if f is None:
            f = state.queries[0]["family"]
            idm[k] = ids.extra(f, stream, k)
        else:
            t = ids.table(f, stream)
            idm[k] = t[k] if k in t else ids.extra(f, stream, k)
    g = {"graph_id": gid,
         "entities": {idm[k]: ktype(k) for k in sorted(keys)},
         "facts": sorted([r, idm[s], idm[o]] for r, s, o in facts),
         "queries": [{"qid": q["qid"], "task": q["task"], "a1": idm[q["a1"]], "a2": idm[q["a2"]],
                      "answer_type": SPEC[q["task"]]["answer"]} for q in state.queries]}
    if len(set(idm.values())) != len(idm):
        raise LeakError("L4: two keys share an id in graph %s" % gid)
    return g, {v: k for k, v in idm.items()}


# ------------------------------------------------------------------ edits (B1.6)
def apply_edit(st, q, kind, rng):
    """Returns the edited state (one query) or None when the edit doesn't apply. Gold comes from the edited facts."""
    e = st.copy()
    e.queries = [dict(q)]
    P, J = q["a1"], q["a2"]
    if kind == "display_reversal":
        e.blocks = [[p, k, list(reversed(ch)), f] for p, k, ch, f in reversed(e.blocks)]
        return e
    if kind == "renaming":
        return e
    if kind == "swap_regimens":
        T, N = q["a1"], q["a2"]
        arms = sorted(a for r, a, t in e.facts if r == "armOf" and t == T)
        qa = sorted(a for a in arms if ("armName", a, N) in e.facts)
        reg = lambda a: frozenset(x for r, s, x in e.facts if r == "receives" and s == a)
        cand = [(a, b) for a in qa for b in arms if b not in qa and reg(a) != reg(b)]
        if not cand:
            return None
        a, b = rng.choice(cand)
        ra, rb = reg(a), reg(b)
        e.facts = {fct for fct in e.facts if not (fct[0] == "receives" and fct[1] in (a, b))}
        e.facts |= {("receives", a, x) for x in rb} | {("receives", b, x) for x in ra}
        return e
    W = sorted(witnesses(e.facts, "bib_d3", P, J))
    year = {s: o for r, s, o in e.facts if r == "publicationYear"}
    if kind == "swap_years":
        others = sorted(r for r in year if r not in W)
        cand = [(a, b) for a in W for b in others if year[a] != year[b]]
        if not cand:
            return None
        a, b = rng.choice(cand)
        ya, yb = year[a], year[b]
        e.facts -= {("publicationYear", a, ya), ("publicationYear", b, yb)}
        e.facts |= {("publicationYear", a, yb), ("publicationYear", b, ya)}
        return e
    papers = sorted({p for p, k, ch, f in e.blocks if k == "ref"})
    if kind == "move_ref":
        cand = [(r, p2) for r in W for p2 in papers if p2 != P and ("cites", p2, r) not in e.facts]
        if not cand:
            return None
        r, p2 = rng.choice(cand)
        e.facts.discard(("cites", P, r))
        e.facts.add(("cites", p2, r))
        for blk in e.blocks:
            if blk[1] == "ref" and blk[0] == P and r in blk[2]:
                blk[2].remove(r)
        for blk in e.blocks:
            if blk[1] == "ref" and blk[0] == p2:
                blk[2].append(r)
                break
        return e
    if kind == "add_ref":
        ans = gold_keys(e.facts, "bib_d3", P, J)
        ys = sorted({o for r, s, o in e.facts if r == "publicationYear"} - ans)
        if not ys:
            return None
        y = rng.choice(ys)
        r = "R:added:" + q["qkey"].replace("|", ":")
        e.facts |= {("cites", P, r), ("inJournal", r, J), ("publicationYear", r, y)}
        for blk in e.blocks:
            if blk[1] == "ref" and blk[0] == P:
                blk[2].append(r)
                break
        return e
    if kind == "remove_ref":
        if not W:
            return None
        r = rng.choice(W)
        e.facts.discard(("cites", P, r))
        for blk in e.blocks:
            if blk[1] == "ref" and blk[0] == P and r in blk[2]:
                blk[2].remove(r)
        if not any(x[0] == "cites" and x[2] == r for x in e.facts):
            e.facts = {fct for fct in e.facts if fct[1] != r}
        return e
    raise KeyError(kind)


# ------------------------------------------------------------------ L4 scan
def scan_inputs(graphs, allowed_words):
    """No digit run of 4, and every string in the serialized model input is an opaque id or a schema word."""
    n = 0
    for g in graphs:
        txt = json.dumps(g, sort_keys=True)
        m = DIGITS4.search(txt)
        if m:
            raise LeakError("L4: digit run %r in model input %s" % (m.group(0), g["graph_id"]))
        for s in re.findall(r'"([^"]*)"', txt):
            if s not in allowed_words and not ID_RE.match(s):
                raise LeakError("L4: non-opaque string %r in model input %s" % (s, g["graph_id"]))
        n += 1
    return n


ALLOWED = set(SEMANTIC + DISPLAY + list(PREFIX_TYPE.values()) + TASKS +
              ["graph_id", "entities", "facts", "queries", "qid", "task", "a1", "a2", "answer_type"])


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--census", required=True, help="census evidence root (has SHA256SUMS and census/)")
    ap.add_argument("--fetch", required=True, help="fetch cache root (has SHA256SUMS)")
    ap.add_argument("--out", default="results_p1c")
    a = ap.parse_args(argv)
    root = a.out
    os.makedirs(os.path.join(root, "data"), exist_ok=True)
    L = Ledger(os.path.join(root, "ledger.jsonl"), root)
    S = Sources(a.census, a.fetch)

    L.begin("freeze_sources")
    w, info = freeze_sources(S, root)
    L.end("freeze_sources", w, info)

    L.begin("assign_families")
    fams, fam_of = assign_families(S)
    excl = collections.Counter()
    for pm in S.recs:
        if pm in S.retracted:
            excl["citing paper retracted (A8)"] += 1
            continue
        ok, why = eligible(S, pm)
        if not ok:
            excl["citing paper not eligible (F8): " + why] += 1
    nref = collections.Counter()
    for pm in S.recs:
        if pm in S.retracted:
            continue
        for x in S.recs[pm]["ref_pmids"]:
            m = S.meta.get(x)
            if x == pm:
                nref["self-citation (removed)"] += 1
            elif x in S.retracted:
                nref["cited record retracted (removed, A8)"] += 1
            elif not m:
                nref["cited PMID without esummary (removed)"] += 1
            elif not m["j"] or not m["y"]:
                nref["cited record without journal or year (removed)"] += 1
        nref["references without a PMID (unresolved, removed)"] += S.recs[pm]["n_refs"] - len(S.recs[pm]["ref_pmids"])
    write_json(root, "data/families.json", fams)
    L.end("assign_families", ["data/families.json"], {
        "groups": len(fams), "identity_records": len(fam_of),
        "groups_with_eligible_citing_paper": sum(1 for v in fams.values() if v["eligible_citing"]),
        "eligible_citing_papers": sum(len(v["eligible_citing"]) for v in fams.values()),
        "excluded_citing": dict(excl), "excluded_references": dict(nref)})

    L.begin("split")
    split = {f: {"bucket": bucket(f), "side": side(f)} for f in sorted(fams, key=int)}
    write_json(root, "data/split.json", {"seed_sha256": SPLIT_SEED, "rule": "int(sha256(seed + '|' + f), 16) % 100 < 65 -> source",
                                         "family_id": "smallest PMID among the family's PubMed records", "families": split})
    cnt = collections.Counter(v["side"] for v in split.values())
    cnt_el = collections.Counter(split[f]["side"] for f in fams if fams[f]["eligible_citing"])
    L.end("split", ["data/split.json"], {"families": dict(cnt), "with_eligible_citing_paper": dict(cnt_el)})

    L.begin("publish_split")
    hsh = sha256_file(os.path.join(root, "data/split.json"))
    with open(os.path.join(root, "data/split.sha256"), "w") as f:
        f.write("%s  data/split.json\n" % hsh)
    L.end("publish_split", ["data/split.sha256"], {"split_sha256": hsh})

    side_of = {f: split[f]["side"] for f in fams}
    src = [f for f in fams if side_of[f] == "source" and fams[f]["eligible_citing"]]
    tst = [f for f in fams if side_of[f] == "test" and fams[f]["eligible_citing"]]
    ids = Ids(S, fams)

    # ---- L5 on the native source panels (training only), before any training
    L.begin("layout_check")
    sp, supply_src = assemble_51(S, fams, src, N_SOURCE_PANELS, "source")
    hits = n = 0
    per_task = collections.Counter()
    for slots in sp:
        st = PanelState([(s["family"], s["paper"]) for s in slots], S, fams, randomized=False)
        disp = st.display_facts()
        first = {o for r, s, o in disp if r == "blockFirst"}
        for s in slots:
            q = native_query(S, s["family"], s["paper"], s["task"])
            if gold_keys(st.facts, q["task"], q["a1"], q["a2"]):
                n += 1
                if witnesses(st.facts, q["task"], q["a1"], q["a2"]) & first:
                    hits += 1
                    per_task[q["task"]] += 1
    share = hits / n
    randomized = not (0.4 <= share <= 0.6)
    write_json(root, "data/panels_source.json", sp)
    write_json(root, "data/layout_check.json", {"share_answer_displayed_first": share, "hits": hits, "n": n,
                                                "hits_by_task": dict(per_task), "inside_band": not randomized,
                                                "randomize_native_layout": randomized, "supply_source": supply_src})
    L.end("layout_check", ["data/panels_source.json", "data/layout_check.json"],
          {"L5_share": round(share, 4), "randomized": randomized, "supply_source": supply_src})

    # ---- training panels
    L.begin("build_train")
    written, meta, keys, train_graphs, prov = [], {}, {}, [], {}
    qn = 0

    def emit(state, kind, base, side_name, stream="native"):
        gid = "g" + ids.label("%s|%s|%s" % (side_name, kind, base))
        for q in state.queries:
            q["qid"] = "q" + ids.label("%s|%s|%s|%s" % (side_name, kind, base, q["qkey"]))
        g, km = to_graph(state, ids, gid, stream)
        rel = "data/%s/%s.json.gz" % (side_name, gid)
        write_json(root, rel, g, gz=True)
        written.append(rel)
        meta[gid] = {"kind": kind, "base": base, "families": state.families,
                     "queries": {q["qid"]: {k: q[k] for k in ("qkey", "family", "task", "edit", "source_qid") if k in q}
                                 for q in state.queries}}
        keys[gid] = km
        for fct in state.facts:
            if fct in state.ptr:
                prov["|".join(fct)] = state.ptr[fct]
        return g

    calib_pool = []
    for k, slots in enumerate(sp):
        groups = [(s["family"], s["paper"]) for s in slots]
        st = PanelState(groups, S, fams, randomized)
        for j, s in enumerate(slots):
            q = native_query(S, s["family"], s["paper"], s["task"])
            q.update({"family": s["family"], "qkey": "%s|%s|%s" % (s["task"], q["a1"], q["a2"]), "edit": "native"})
            st.queries.append(q)
        base = "src%03d" % k
        train_graphs.append(emit(st, "src", base, "train"))
        fb = apply_edit(st, st.queries[0], "display_reversal", None)
        fb.queries = [dict(q, edit="display_feedback") for q in st.queries]
        train_graphs.append(emit(fb, "src_fb", base, "train"))
        # B1.4 calibration pool: every (P, J) of the panel's citing papers with exactly one correct year
        for f, pm in groups:
            P = "P:" + pm
            for J in sorted({o for r, s2, o in st.facts if r == "inJournal" and ("cites", P, s2) in st.facts}):
                if len(gold_keys(st.facts, "bib_d3", P, J)) == 1:
                    calib_pool.append((hnum("%s|p1c-calib52|%s|%s" % (SPLIT_SEED, pm, J)), k, f, P, J))
    calib_pool.sort()
    chosen = calib_pool[:N_CALIB52]
    if len(chosen) < N_CALIB52:
        raise LeakError("protocol cannot be followed: %d calibration questions" % len(chosen))
    by_panel = collections.defaultdict(list)
    for hv, k, f, P, J in chosen:
        by_panel[k].append((f, P, J))
    for k in sorted(by_panel):
        slots = sp[k]
        st = PanelState([(s["family"], s["paper"]) for s in slots], S, fams, randomized)
        for f, P, J in by_panel[k]:
            st.queries.append({"task": "bib_d3", "a1": P, "a2": J, "family": f, "qkey": "bib_d3|%s|%s" % (P, J),
                               "edit": "calib52"})
        train_graphs.append(emit(st, "calib52", "src%03d" % k, "train"))
    write_json(root, "data/meta_train.json", meta)
    write_json(root, "data/keys_train.json.gz", keys, gz=True)
    write_json(root, "data/provenance_train.json.gz", prov, gz=True)
    tr_meta_written = ["data/meta_train.json", "data/keys_train.json.gz", "data/provenance_train.json.gz"]
    kinds = collections.Counter(m["kind"] for m in meta.values())
    nq = collections.Counter((m["kind"], q["task"]) for m in meta.values() for q in m["queries"].values())
    L.end("build_train", written + tr_meta_written, {
        "graphs": dict(kinds), "queries": {"%s|%s" % k: v for k, v in sorted(nq.items())},
        "calibration_pool_single_year": len(calib_pool), "randomized_layout": randomized})
    train_meta = meta

    # ---- vocabulary (L3): from the training graph files only, through the store
    L.begin("vocabulary")
    store = Store(root, L)
    rels, roster, types_by_task = set(), set(), collections.defaultdict(set)
    for gid in sorted(train_meta):
        g = store.load("data/train/%s.json.gz" % gid)
        rels |= {r for r, s, o in g["facts"]}
        roster |= set(g["entities"].values())
        for q in g["queries"]:
            types_by_task[q["task"]].add(q["answer_type"])
    vocab = {"relations": sorted(rels), "types": sorted(roster),
             "candidate_rule": "every entity of the query's answer type in the panel (F4)",
             "answer_types": {t: sorted(v) for t, v in types_by_task.items()}}
    write_json(root, "data/vocabulary.json", vocab)
    L.end("vocabulary", ["data/vocabulary.json"], {"relations": len(rels), "types": sorted(roster)})

    # ---- held-out panels: 5.1 test panels + every applicable edit; 5.2 pair panels
    L.begin("build_heldout")
    written, meta, keys, prov = [], {}, {}, {}
    held_graphs = []
    tp, supply_tst = assemble_51(S, fams, tst, N_TEST_PANELS, "test")
    write_json(root, "data/panels_test.json", tp)
    n_edits = collections.Counter()
    for k, slots in enumerate(tp):
        groups = [(s["family"], s["paper"]) for s in slots]
        st = PanelState(groups, S, fams, randomized)
        for s in slots:
            q = native_query(S, s["family"], s["paper"], s["task"])
            q.update({"family": s["family"], "qkey": "%s|%s|%s" % (s["task"], q["a1"], q["a2"]), "edit": "native"})
            st.queries.append(q)
        base = "tst%03d" % k
        held_graphs.append(emit(st, "p51", base, "heldout"))
        for q in st.queries:
            for kind in EDITS[q["task"]]:
                rng = random.Random("%s|p1c-edit|%s|%s|%s" % (SPLIT_SEED, kind, q["family"], q["qkey"]))
                e = apply_edit(st, q, kind, rng)
                if e is None:
                    n_edits["%s|%s|not applicable" % (q["task"], kind)] += 1
                    continue
                e.queries[0]["edit"] = kind
                e.queries[0]["source_qid"] = q["qid"]
                held_graphs.append(emit(e, "p51_edit", "%s|%s|%s" % (base, kind, q["qkey"]), "heldout",
                                        stream="rename" if kind == "renaming" else "native"))
                n_edits["%s|%s" % (q["task"], kind)] += 1
    # 5.2 pairs (B1.4)
    good = sorted({pm for f in tst for pm in fams[f]["eligible_citing"]}, key=int)
    fam_pm = {pm: fam_of[pm] for pm in good}
    owner = collections.defaultdict(set)
    for pm in good:
        for x in resolved_refs(S, pm):
            owner[x].add(pm)
    shared = collections.Counter()
    for x, ps in owner.items():
        ps = sorted(ps, key=int)
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                if fam_pm[ps[i]] != fam_pm[ps[j]]:
                    shared[(ps[i], ps[j])] += 1
    pairs = sorted((p for p, v in shared.items() if v >= 3),
                   key=lambda p: (hnum("%s|p1c-pair|%s|%s" % (SPLIT_SEED, p[0], p[1])), p))
    tot = collections.Counter()
    taken = []
    for pa, pb in pairs:
        if all(tot[c] >= QUOTA52[c] for c in QUOTA52):
            break
        fa, fb_ = fam_pm[pa], fam_pm[pb]
        blocks_order = sorted([(fa, pa), (fb_, pb)], key=lambda x: hnum("%s|p1c-pairblock|%s" % (SPLIT_SEED, x[1])))
        st = PanelState(blocks_order, S, fams, randomized)
        # citation facts only: references, journals, years and their listing
        st.facts = {x for x in st.facts if x[0] in ("cites", "inJournal", "publicationYear")}
        st.blocks = [b for b in st.blocks if b[1] == "ref"]
        js = sorted({o for r, s2, o in st.facts if r == "inJournal"})
        qs = []
        for f, pm in blocks_order:
            P = "P:" + pm
            for J in js:
                if not any(("cites", p_, r_) in st.facts and ("inJournal", r_, J) in st.facts
                           for p_ in ("P:" + pa, "P:" + pb) for r_ in [s2 for r2, s2, o2 in st.facts if r2 == "inJournal" and o2 == J]):
                    continue
                qs.append((hnum("%s|p1c-q52|%s|%s|%s|%s" % (SPLIT_SEED, pa, pb, pm, J)), f, P, J))
        qs.sort()
        qs = qs[:CAP52]
        for hv, f, P, J in qs:
            gk = gold_keys(st.facts, "bib_d3", P, J)
            tot[card(gk)] += 1
            st.queries.append({"task": "bib_d3", "a1": P, "a2": J, "family": f, "qkey": "bib_d3|%s|%s" % (P, J),
                               "edit": "pair52"})
        taken.append({"pair": [pa, pb], "families": [fa, fb_], "shared_refs": shared[(pa, pb)], "queries": len(qs)})
        held_graphs.append(emit(st, "p52", "%s|%s" % (pa, pb), "heldout"))
    quota_met = all(tot[c] >= QUOTA52[c] for c in QUOTA52)
    if not quota_met:
        raise LeakError("protocol cannot be followed: 5.2 quotas not met %s" % dict(tot))
    write_json(root, "data/pairs52.json", {"eligible_test_pairs": len(pairs), "taken": taken, "counts": dict(tot)})
    write_json(root, "data/meta_heldout.json", meta)
    write_json(root, "data/keys_heldout.json.gz", keys, gz=True)
    write_json(root, "data/provenance_heldout.json.gz", prov, gz=True)
    held_meta = meta
    L.end("build_heldout", written + ["data/panels_test.json", "data/pairs52.json", "data/meta_heldout.json",
                                      "data/keys_heldout.json.gz", "data/provenance_heldout.json.gz"],
          {"supply_test": supply_tst, "edits": dict(sorted(n_edits.items())), "pairs52": len(taken),
           "pairs52_eligible": len(pairs), "q52": dict(tot)})

    # ---- L1, L2, L4 (assertions; in memory, from what was just written)
    L.begin("leak_checks")
    def ident_ids(f):
        out = {"fam:" + f}
        for x in fams[f]["members"]:
            out.add("pmid:" + x)
            r = S.recs.get(x)
            if r and r.get("pmcid"):
                out.add("pmcid:" + r["pmcid"])
        for x in fams[f]["registry_ids"]:
            out.add("reg:" + x)
        return out
    ids_doi = json.load(open(os.path.join(a.census, "census/out_rev2/ids.json")))["map"]
    doi_of = {v["pmid"]: v["doi"] for v in ids_doi.values() if v.get("doi")}
    tr_f = {f for m in train_meta.values() for f in m["families"]}
    he_f = {f for m in held_meta.values() for f in m["families"]}
    assert all(side_of[f] == "source" for f in tr_f), "training panel holds a test family"
    assert all(side_of[f] == "test" for f in he_f), "held-out panel holds a source family"
    tr_ids, he_ids = set(), set()
    for f in tr_f:
        tr_ids |= ident_ids(f) | {"doi:" + doi_of[x] for x in fams[f]["members"] if x in doi_of}
    for f in he_f:
        he_ids |= ident_ids(f) | {"doi:" + doi_of[x] for x in fams[f]["members"] if x in doi_of}
    both = tr_ids & he_ids
    if both:
        raise LeakError("L1: %d family-identity ids on both sides, e.g. %s" % (len(both), sorted(both)[:3]))
    l1 = {"train_identity_ids": len(tr_ids), "heldout_identity_ids": len(he_ids), "shared": 0,
          "train_families": len(tr_f), "heldout_families": len(he_f)}
    # L2: no family-identity record of one side is a reference (or linked) record in a panel of the other side
    def ref_pmids(keysets):
        out = set()
        for km in keysets.values():
            out |= {k[2:] for k in km.values() if k.startswith("R:") and not k.startswith("R:added:")}
        return out
    tr_refs, he_refs = ref_pmids(read_json(root, "data/keys_train.json.gz")), ref_pmids(keys)
    tr_members = {x for f in tr_f for x in fams[f]["members"]}
    he_members = {x for f in he_f for x in fams[f]["members"]}
    all_he_identity = {x for f in fams if side_of[f] == "test" for x in fams[f]["members"]}
    all_tr_identity = {x for f in fams if side_of[f] == "source" for x in fams[f]["members"]}
    bad2 = (tr_refs & all_he_identity) | (he_refs & all_tr_identity)
    if bad2:
        raise LeakError("L2: %d family-identity records cross the split as references, e.g. %s" % (len(bad2), sorted(bad2)[:3]))
    l2 = {"train_reference_records": len(tr_refs), "heldout_reference_records": len(he_refs), "crossing": 0,
          "reported_not_gated_shared_cited_works": len(tr_refs & he_refs)}
    # L4: opaque ids, one entity per id, no surface strings in model input
    key_of_id = {}
    for km_all in (read_json(root, "data/keys_train.json.gz"), keys):
        for gid, km in km_all.items():
            for i, k in km.items():
                if not ID_RE.match(i):
                    raise LeakError("L4: id %r is not opaque" % i)
                if i in key_of_id and key_of_id[i] != k:
                    raise LeakError("L4: id %r names two entities" % i)
                key_of_id[i] = k
    n_scan = scan_inputs(train_graphs, ALLOWED) + scan_inputs(held_graphs, ALLOWED)
    tr_idset = {i for km in read_json(root, "data/keys_train.json.gz").values() for i in km}
    he_idset = {i for km in keys.values() for i in km}
    if tr_idset & he_idset:
        raise LeakError("L4/L1: %d id strings on both sides" % len(tr_idset & he_idset))
    l4 = {"ids": len(key_of_id), "inputs_scanned": n_scan, "id_strings_on_both_sides": 0}
    write_json(root, "data/leaks_ids.json", {"L1": l1, "L2": l2, "L4": l4})
    L.end("leak_checks", ["data/leaks_ids.json"], {"L1": l1, "L2": l2, "L4": l4})
    print(json.dumps({"ok": True, "L1": l1, "L2": l2, "L4": l4}, indent=1))


if __name__ == "__main__":
    main()
