"""P1c report: tables and summary from the frozen run files (ledger step 'report'), and the U1 analysis.

Reads results_p1c/{ledger.jsonl, rows.json.gz, programs.json, models/*/*.record.json, thresholds.json, data/*}.
Writes tables.md, summary.json, u1.json. No network, no training.
U1 (order: identifiers, layout or candidate sets must not let a program answer without the citation facts):
every type-valid Eq. 12 program over the training vocabulary is run crisply on the training questions (native
source panels) of each task; the programs exact on training are listed with the relations they use, and every
program that uses no semantic relation (display relations and identity only) is scored on the held-out questions.
Trivial readouts that look only at the candidate set (all candidates, none, a single candidate) are scored too.
"""
import argparse, collections, itertools, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bib_ledger import Ledger, read_json, write_json, sha256_file  # noqa: E402
from bib_build import SPEC, TASKS, SEMANTIC, DISPLAY, EDITS, QUOTA52, N_SOURCE_PANELS, N_TEST_PANELS, gold_keys  # noqa: E402
from tlt import metrics as MT  # noqa: E402
from tlt_export.exporter import Facts, run_program, readable  # noqa: E402

CONDS = ["native", "display_feedback"]
SEEDS = [0, 1, 2]


def pct(a, n):
    return "%d/%d" % (a, n) if n else "0/0"


def ci(rows, key):
    b = MT.bootstrap(rows, key) if rows else None
    return "[%.3f, %.3f]" % tuple(b) if b else "n/a"


def kind_of(r):
    if r["kind"] == "p52":
        return "5.2 pair"
    if r["kind"] == "p51":
        return "5.1 native"
    return "5.1 edit: " + r["edit"]


def signatures(graphs):
    sig = set()
    for g in graphs:
        ent = g["entities"]
        for r, s, o in g["facts"]:
            sig.add((r, ent[s], ent[o]))
    return sig


def programs_for(task, sig):
    a1, a2, ans = SPEC[task]["a1"], SPEC[task]["a2"], SPEC[task]["answer"]

    def steps(t):
        out = [("id", t)]
        for r, d, rg in sorted(sig):
            if d == t:
                out.append((r, rg))
            if rg == t:
                out.append((r + "^-1", d))
        return out
    progs = []
    for o1, t1 in steps(a1):
        for o2, t2 in steps(t1):
            for o3, t3 in steps(a2):
                for o4, t4 in steps(t3):
                    if t4 != t2:
                        continue
                    for o5, t5 in steps(t2):
                        if t5 == ans:
                            progs.append((o1, o2, o3, o4, o5))
    return sorted(set(progs))


def run_set(prog, items):
    out = {}
    for g, fx, q in items:
        out[q["qid"]] = set(run_program(list(prog), fx, g["entities"], q["a1"], q["a2"], q["answer_type"]))
    return out


def u1_analysis(root):
    meta_t = read_json(root, "data/meta_train.json")
    meta_h = read_json(root, "data/meta_heldout.json")
    tr = [read_json(root, "data/train/%s.json.gz" % gid) for gid in sorted(meta_t) if meta_t[gid]["kind"] == "src"]
    he = [read_json(root, "data/heldout/%s.json.gz" % gid) for gid in sorted(meta_h)]
    lt = {k: set(v) for k, v in read_json(root, "data/labels_train.json").items()}
    lh = {k: set(v) for k, v in read_json(root, "data/labels_heldout.json").items()}
    sig = signatures(tr)
    out = {}
    for task in TASKS:
        it_tr = [(g, Facts(g["facts"]), q) for g in tr for q in g["queries"] if q["task"] == task]
        it_he = [(g, Facts(g["facts"]), q) for g in he for q in g["queries"] if q["task"] == task]
        progs = programs_for(task, sig)
        exact_tr = []
        best_display = (None, -1, -1)
        for p in progs:
            ans = run_set(p, it_tr)
            n_ok = sum(1 for q in ans if ans[q] == lt[q])
            uses_sem = any(op.replace("^-1", "") in SEMANTIC for op in p)
            if n_ok == len(it_tr):
                exact_tr.append(p)
            if not uses_sem:
                ah = run_set(p, it_he)
                nh = sum(1 for q in ah if ah[q] == lh[q])
                if (n_ok, nh) > best_display[1:]:
                    best_display = (p, n_ok, nh)
        # programs exact on training: held-out agreement among them (do equally fitting rules disagree?)
        ex_he = {}
        for p in exact_tr:
            ah = run_set(p, it_he)
            ex_he[" ".join(p)] = {"heldout_exact": sum(1 for q in ah if ah[q] == lh[q]),
                                  "uses_only": sorted({op.replace("^-1", "") for op in p if op != "id"}),
                                  "clause": readable(list(p))}
        clauses = sorted({v["clause"] for v in ex_he.values()})
        triv = {"all_candidates": 0, "empty": 0, "single_candidate_questions": 0}
        for g, fx, q in it_he:
            c = {e for e, t in g["entities"].items() if t == q["answer_type"]}
            triv["all_candidates"] += c == lh[q["qid"]]
            triv["empty"] += not lh[q["qid"]]
            triv["single_candidate_questions"] += len(c) == 1
        out[task] = {"type_valid_programs": len(progs), "train_questions": len(it_tr), "heldout_questions": len(it_he),
                     "exact_on_training": len(exact_tr), "exact_on_training_clauses": clauses,
                     "exact_on_training_without_a_semantic_relation": sum(
                         1 for p in exact_tr if not any(op.replace("^-1", "") in SEMANTIC for op in p)),
                     "exact_on_training_programs": ex_he,
                     "best_display_only_program": {"program": " ".join(best_display[0]) if best_display[0] else None,
                                                   "train_exact": best_display[1], "heldout_exact": best_display[2]},
                     "trivial_readouts_heldout": triv}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_p1c")
    a = ap.parse_args(argv)
    root = a.out
    L = Ledger(os.path.join(root, "ledger.jsonl"), root, resume=True)
    L.begin("report")
    led = {r["step"]: r for r in L.rows}
    rows = read_json(root, "rows.json.gz")
    progs = read_json(root, "programs.json")
    th = read_json(root, "thresholds.json")
    recs = {"%s|%s|%d" % (c, t, s): read_json(root, "models/%s/%s/seed%d.record.json" % (c, t, s))
            for c in CONDS for t in TASKS for s in SEEDS}
    u1 = u1_analysis(root)
    write_json(root, "u1.json", u1)
    md, S = [], {"gate": {}, "measured": True}
    w = md.append
    w("# P1c: bibliography test B1 on real citation records (Gate 1)\n")
    w("All numbers below are measured from the files of this run unless marked [A] (assumed or chosen) or [P] (protocol plan).\n")
    # ---------------- A1 counts
    w("## 1. Counts against the plan (A1)\n")
    af = led["assign_families"]["info"]
    ex = read_json(root, "data/excluded_sources.json")
    w("Excluded record types and reasons:\n")
    w("| record type | reason | count |\n|---|---|---|")
    w("| citing paper | retracted (PubMed publication type or PMC is_retracted; A8) | %d |" % len(ex["retracted_citing_papers"]))
    for k, v in sorted(af["excluded_citing"].items()):
        if "retracted" not in k:
            w("| citing paper | %s | %d |" % (k.replace("citing paper not eligible (F8): ", "F8: "), v))
    w("| cited record | retracted (esummary publication type; A8) | %d distinct records |" % len(ex["retracted_cited_records"]))
    for k, v in sorted(af["excluded_references"].items()):
        w("| reference | %s | %d |" % (k, v))
    w("| linked report | retracted (esummary publication type; A8) | %d |" % len(ex["retracted_linked_reports"]))
    w("| EI PMCID | no PubMed record in the frozen census | %d |" % len(ex["ei_pmcids_without_pubmed_record"]))
    w("| EI PMCID | no PMC metadata file (not flagged, kept: unknown is not retracted) | %d |" % len(ex["pmc_metadata_missing (not flagged; kept, unknown is not retracted)"]))
    w("| registry id | not an NCT id, or NCT record without labelled arm groups: no arm block (the group can't take an arm slot) | see supply below |")
    w("| History date | PubStatus other than received/revised/accepted (not a manuscript event) | not used |")
    w("")
    sp = led["split"]["info"]
    w("Groups: %d (%d with an eligible citing paper); identity records %d; eligible citing papers %d. Split (65/35): %s; with an eligible citing paper %s.\n"
      % (af["groups"], af["groups_with_eligible_citing_paper"], af["identity_records"], af["eligible_citing_papers"],
         sp["families"], sp["with_eligible_citing_paper"]))
    lc = led["layout_check"]["info"]
    bh = led["build_heldout"]["info"]
    w("Groups able to take a slot, by task (source / test): " + ", ".join(
        "%s %d / %d" % (t, lc["supply_source"][t], bh["supply_test"][t]) for t in TASKS) + ".\n")
    bt = led["build_train"]["info"]
    w("| panel set | planned [P/A] | built | native queries planned | built, by task |\n|---|---|---|---|---|")
    w("| 5.1 source | %d panels | %d | %d | %s |" % (N_SOURCE_PANELS, bt["graphs"]["src"], 4 * N_SOURCE_PANELS,
                                                   ", ".join("%s %d" % (t, bt["queries"].get("src|" + t, 0)) for t in TASKS)))
    nat = collections.Counter(r["task"] for r in rows if r["cond"] == "native" and r["seed"] == 0 and r["kind"] == "p51")
    w("| 5.1 test | %d panels | %d | %d | %s |" % (N_TEST_PANELS, N_TEST_PANELS, 4 * N_TEST_PANELS, ", ".join("%s %d" % (t, nat[t]) for t in TASKS)))
    p52 = read_json(root, "data/pairs52.json")
    w("| 5.2 pairs | until >= 120 empty, 120 single, 30 multiple; <= 40 per pair | %d of %d eligible test-test pairs | quotas | empty %d, single %d, multiple %d |"
      % (len(p52["taken"]), p52["eligible_test_pairs"], p52["counts"].get("empty", 0), p52["counts"].get("single", 0), p52["counts"].get("multiple", 0)))
    w("| calibration (B1.4) | 128 single-year source questions | %d | | from a pool of %d |" % (bt["queries"].get("calib52|bib_d3", 0), bt["calibration_pool_single_year"]))
    w("")
    w("Held-out questions by panel, task and answer size (each training condition and seed is scored on these same questions):\n")
    r0 = [r for r in rows if r["cond"] == "display_feedback" and r["seed"] == 0]
    cnt = collections.Counter((kind_of(r), r["task"], r["card"]) for r in r0)
    w("| panel / edit | task | empty | single | multiple | total |\n|---|---|---|---|---|---|")
    for kd, t in sorted({(k, t) for k, t, c in cnt}):
        e, s1, m = cnt[(kd, t, "empty")], cnt[(kd, t, "single")], cnt[(kd, t, "multiple")]
        w("| %s | %s | %d | %d | %d | %d |" % (kd, t, e, s1, m, e + s1 + m))
    w("| **all** | | %d | %d | %d | %d |" % (tuple(sum(1 for r in r0 if r["card"] == c) for c in ("empty", "single", "multiple")) + (len(r0),)))
    na = {k: v for k, v in bh["edits"].items() if k.endswith("not applicable")}
    w("\nEdits not applicable (no second arm of the trial with a different regimen): %s.\n" % (na or "none"))
    # ---------------- A2 leaks
    w("## 2. Leak checks (A2): script assertions, one ledger row each\n")
    lk = led["leak_checks"]["info"]
    fr = read_json(root, "frozen.json")
    w("| check | result | evidence |\n|---|---|---|")
    w("| L1 family disjointness | pass | %d training / %d held-out family-identity ids (family id, PMIDs, PMCIDs, DOIs, registry ids), shared 0 (ledger leak_checks) |" % (lk["L1"]["train_identity_ids"], lk["L1"]["heldout_identity_ids"]))
    w("| L2 no held-out record in a training panel | pass | reference records %d training / %d held-out; family-identity records crossing 0 (ledger leak_checks) |" % (lk["L2"]["train_reference_records"], lk["L2"]["heldout_reference_records"]))
    w("| L3 vocabulary and candidates from training only | pass | vocabulary step read %d files, all data/train/ (ledger vocabulary) |" % len(led["vocabulary"]["read"]))
    w("| L4 opaque ids | pass | %d ids, each one entity; %d model-input files scanned (no 4-digit run, every string an id or schema word); id strings on both sides 0 |" % (lk["L4"]["ids"], lk["L4"]["inputs_scanned"]))
    w("| L5 layout | share %.3f outside [0.4, 0.6] -> native layout randomized within families before training | ledger layout_check |" % lc["L5_share"] if lc["randomized"] else "| L5 layout | share %.3f inside band | ledger layout_check |" % lc["L5_share"])
    w("| L6 calibration and selection on training only | pass | %s held-out reads in steps %s (frozen.json) |" % (fr["L6"]["heldout_reads"], ", ".join(fr["L6"]["steps_checked"])))
    w("| A5 threshold frozen before held-out opened | pass | ledger order freeze_threshold (%s) < open_heldout (%s) |" % (led["freeze_threshold"]["utc"], led["open_heldout"]["utc"]))
    ov = [r for r in r0 if r["task"] == "bib_d3"]
    n_ov = sum(1 for r in ov if r["uses_training_ref"])
    w("\nReported, not gated: %d cited works occur in both training and held-out panels (each with its own opaque id per family). "
      "%d of %d held-out bibliography questions have a gold witness reference that also occurs in a training panel.\n"
      % (lk["L2"]["reported_not_gated_shared_cited_works"], n_ov, len(ov)))
    # ---------------- A3 gate
    w("## 3. Gate 1 (A3): per seed and training condition\n")
    w("Pass on a seed iff the Boolean export is exact on every held-out question (5.1 test panels with all edits, plus 5.2 pairs, pooled) and export/head agreement >= 0.99. The display-feedback condition is the one gated (B1.8); native-only is reported.\n")
    w("| condition | seed | export exact | agreement | head exact (thresholded) | Gate 1 |\n|---|---|---|---|---|---|")
    for c in CONDS:
        for s in SEEDS:
            rr = [r for r in rows if r["cond"] == c and r["seed"] == s]
            ee, ag, he = sum(r["export_exact"] for r in rr), sum(r["agree"] for r in rr), sum(r["head_exact"] for r in rr)
            ok = ee == len(rr) and ag / len(rr) >= 0.99
            S["gate"]["%s|%d" % (c, s)] = {"pass": ok, "export_exact": ee, "n": len(rr), "agree": ag / len(rr), "head_exact": he}
            w("| %s | %d | %s %s | %.4f | %s | **%s** |" % (c, s, pct(ee, len(rr)), ci(rr, "export_exact"), ag / len(rr), pct(he, len(rr)), "PASS" if ok else "FAIL"))
    gated = all(S["gate"]["display_feedback|%d" % s]["pass"] for s in SEEDS)
    S["gate_B1"] = "PASS" if gated else "FAIL"
    w("\n**Test B1 (display feedback, all three seeds): %s.**\n" % S["gate_B1"])
    for c in CONDS:
        w("### %s: breakdowns (export exact, family-clustered 95%% interval; head exact; agreement)\n" % c)
        for title, keyf in [("task", lambda r: r["task"]), ("panel and kind of edit", kind_of), ("answer size", lambda r: r["card"]),
                            ("depth", lambda r: "depth %d" % r["depth"]), ("task x answer size", lambda r: "%s %s" % (r["task"], r["card"])),
                            ("task x panel/edit", lambda r: "%s | %s" % (r["task"], kind_of(r)))]:
            w("By %s:\n" % title)
            w("| %s | seed | export exact | interval | head exact | agreement |\n|---|---|---|---|---|---|" % title)
            for key in sorted({keyf(r) for r in rows if r["cond"] == c}):
                for s in SEEDS:
                    rr = [r for r in rows if r["cond"] == c and r["seed"] == s and keyf(r) == key]
                    w("| %s | %d | %s | %s | %s | %.3f |" % (key, s, pct(sum(r["export_exact"] for r in rr), len(rr)), ci(rr, "export_exact"),
                                                           pct(sum(r["head_exact"] for r in rr), len(rr)), sum(r["agree"] for r in rr) / len(rr)))
            w("")
    # ---------------- A4 misses
    w("## 4. Misses of the Boolean export (A4)\n")
    miss = [r for r in rows if not r["export_exact"]]
    w("%d (condition, seed, question) misses in all; each is listed in misses.json with its family, edit and gold/export answers. Source records of the facts are in data/provenance_heldout.json.gz.\n" % len(miss))
    mc = collections.Counter((r["cond"], r["seed"], r["task"], kind_of(r)) for r in miss)
    if mc:
        w("| condition | seed | task | panel/edit | misses |\n|---|---|---|---|---|")
        for k, v in sorted(mc.items()):
            w("| %s | %d | %s | %s | %d |" % (k + (v,)))
    write_json(root, "misses.json", [{k: r[k] for k in ("cond", "seed", "qid", "task", "family", "kind", "edit", "card", "export_answers", "head_answers")} for r in miss])
    # ---------------- A5 programs
    w("\n## 5. Exported programs (A5), compared with the gold rule\n")
    w("| condition | task | seed | exported slots | clause | gold clause | same clause | non-identity steps (gold has 3) |\n|---|---|---|---|---|---|---|---|")
    S["programs"] = {}
    for c in CONDS:
        for t in TASKS:
            for s in SEEDS:
                p = progs["%s|%s|%d" % (c, t, s)]
                same = p["program"] == p["gold_program"]
                nid = sum(1 for o in p["slots"] if o != "id")
                S["programs"]["%s|%s|%d" % (c, t, s)] = {"slots": p["slots"], "clause": p["program"], "same_as_gold": same}
                w("| %s | %s | %d | %s | %s | %s | %s | %d |" % (c, t, s, " ".join(p["slots"]), p["program"], p["gold_program"], "yes" if same else "**no**", nid))
    # ---------------- training
    w("\n## 6. Training (F3b) and the initial identity weight\n")
    w("| condition | task | seed | kept start | kept head plain BCE | gold program crisp BCE | gold lower than kept? | initial identity weight mean / median (25 steps per slot) | s |\n|---|---|---|---|---|---|---|---|---|")
    for c in CONDS:
        for t in TASKS:
            for s in SEEDS:
                r = recs["%s|%s|%d" % (c, t, s)]
                kl = r["final_plain_bce"][str(r["kept"])] if str(r["kept"]) in r["final_plain_bce"] else r["final_plain_bce"][r["kept"]]
                iw = r["initial_identity_weight"]
                w("| %s | %s | %d | %s | %.6f | %.6f | %s | %.3f / %.3f | %.0f |" % (c, t, s, r["kept"], kl, r["gold_program_crisp_plain_bce"],
                                                                         "yes" if r["gold_program_crisp_plain_bce"] < kl else "no", iw["mean"], iw["median"], r["seconds"]))
    # ---------------- A6 controls
    w("\n## 7. Controls (A6), on the same held-out questions\n")
    w("Layout heuristic (bibliography questions only, as declared in B1.7 (a)); GCN sum (primary) and mean (secondary), source-calibrated thresholds as the head; the head's categorical readout (argmax with ties) with its ceiling (nonempty questions).\n")
    w("| condition | seed | panel set | n | Boolean export | head (threshold) | layout heuristic (bib) | GCN sum | GCN mean | categorical (ceiling) |\n|---|---|---|---|---|---|---|---|---|---|")
    S["controls"] = {}
    for c in CONDS:
        for s in SEEDS:
            for name, sel in [("all", lambda r: True), ("bib all", lambda r: r["task"] == "bib_d3"), ("5.1 native", lambda r: r["kind"] == "p51"),
                              ("5.1 edits", lambda r: r["kind"] == "p51_edit"), ("5.2 pairs", lambda r: r["kind"] == "p52")]:
                rr = [r for r in rows if r["cond"] == c and r["seed"] == s and sel(r)]
                bib = [r for r in rr if r["task"] == "bib_d3"]
                d = {"n": len(rr), "export": sum(r["export_exact"] for r in rr), "head": sum(r["head_exact"] for r in rr),
                     "layout_bib": sum(r["layout_exact"] for r in bib), "n_bib": len(bib),
                     "gcn_sum": sum(r["gcn_sum_exact"] for r in rr), "gcn_mean": sum(r["gcn_mean_exact"] for r in rr),
                     "categorical": sum(r["categorical_exact"] for r in rr), "ceiling": sum(1 for r in rr if r["card"] != "empty")}
                S["controls"]["%s|%d|%s" % (c, s, name)] = d
                w("| %s | %d | %s | %d | %d | %d | %s | %d | %d | %d (%d) |" % (c, s, name, d["n"], d["export"], d["head"], pct(d["layout_bib"], d["n_bib"]),
                                                                          d["gcn_sum"], d["gcn_mean"], d["categorical"], d["ceiling"]))
    # ---------------- U1
    w("\n## 8. Can ids, layout or candidate sets answer without the citation facts? (U1)\n")
    w("| task | type-valid programs | exact on training | of which use no semantic relation | clauses exact on training | best display-only program (train / held-out exact) | all-candidates readout exact (held-out) | single-candidate questions |\n|---|---|---|---|---|---|---|---|")
    for t in TASKS:
        u = u1[t]
        bd = u["best_display_only_program"]
        w("| %s | %d | %d | %d | %s | %s (%d/%d, %d/%d) | %d/%d | %d |" % (t, u["type_valid_programs"], u["exact_on_training"], u["exact_on_training_without_a_semantic_relation"],
                                                                     "; ".join(u["exact_on_training_clauses"]), bd["program"], bd["train_exact"], u["train_questions"],
                                                                     bd["heldout_exact"], u["heldout_questions"], u["trivial_readouts_heldout"]["all_candidates"], u["heldout_questions"],
                                                                     u["trivial_readouts_heldout"]["single_candidate_questions"]))
    w("\nIds are opaque and drawn per family (L4); neither the head nor the GCN sees an id string (the head sees relations only, the GCN sees anchors and types). Programs exact on training and their held-out scores are in u1.json.\n")
    S["u1"] = {t: {k: u1[t][k] for k in ("type_valid_programs", "exact_on_training", "exact_on_training_without_a_semantic_relation", "best_display_only_program")} for t in TASKS}
    with open(os.path.join(root, "tables.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    write_json(root, "summary.json", S)
    L.end("report", ["tables.md", "summary.json", "u1.json", "misses.json"], {"gate_B1": S["gate_B1"]})
    n = L.verify()
    print("report written; ledger verified %d files; Gate 1 B1: %s" % (n, S["gate_B1"]))


if __name__ == "__main__":
    main()
