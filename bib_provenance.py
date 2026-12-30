"""P1c: which machine ran each ledger step, head and GCN control, with library versions (results_p1c/provenance.json).

Written after the run, from records that were made during it, and cross-checked against them (raises on any mismatch):
  - ledger.jsonl                   step times (UTC)
  - train_log_run1.txt             pop-os bib_run.py log (copied from pop-os by the memory-cut watchdog). Its first line
                                   is 'date' in UTC (19:44:25 UTC, ledger freeze_sources 19:44:29Z); the per-job lines are
                                   time.strftime in pop-os local time, MST = UTC-7 (head lines end 14:07:57 local, the
                                   ledger 'train' step closed 21:07:57Z)
  - train_log_run2.txt             the pop-os resume after the 01:21Z memory cut: it kept 19 finished controls and trained
                                   nothing before the run moved to the pod
  - gcn_models.json                host and versions per control (bib_run.machine() on the pod; for the 19 pop-os controls
                                   stamped at the move, from the pop-os interpreter)
  - models/*/*/seed*.record.json   kept start and final loss per head (the frozen files carry no host field and are not
                                   changed here: frozen.json hashes them)
Usage: python3 bib_provenance.py [--out results_p1c]
"""
import argparse, datetime, json, os, re

POPOS = {"host": "pop-os", "python": "3.10.12", "torch": "2.12.1+cpu", "numpy": "2.2.6",
         "versions_evidence": "torch-2.12.1+cpu and numpy-2.2.6 dist-info in ~/.local (python3.10) installed 2026-07-07, "
                              "unchanged through the run; python3 --version 3.10.12; the same values bib_run.machine() "
                              "stamped for the pop-os controls in gcn_models.json"}
LOCAL_UTC_OFFSET_H = -7   # pop-os local time (MST)


def load(root, rel):
    with open(os.path.join(root, rel)) as f:
        return json.load(f)


def utc(s):
    return datetime.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_p1c")
    a = ap.parse_args(argv)
    root = a.out
    L = [json.loads(l) for l in open(os.path.join(root, "ledger.jsonl")) if l.strip()]
    step = {r["step"]: r for r in L}
    gcn = load(root, "gcn_models.json")
    pod_hosts = {v["host"] for v in gcn.values() if v["host"] != "pop-os"}
    assert len(pod_hosts) == 1, pod_hosts
    pod_host = pod_hosts.pop()
    pv = {(v["python"], v["torch"], v["numpy"]) for v in gcn.values() if v["host"] == pod_host}
    assert len(pv) == 1, pv
    py, to, nu = pv.pop()
    POD = {"host": pod_host, "python": py, "torch": to, "numpy": nu,
           "versions_evidence": "bib_run.machine() stamps of the pod controls in gcn_models.json"}

    # heads: every head's log line on pop-os matches the ledger and its record file, and ends before the train step
    day0 = utc(step["freeze_sources"]["utc"]).date()
    log1 = open(os.path.join(root, "train_log_run1.txt")).read().splitlines()
    first = log1[0]
    assert re.match(r"\w{3} Dec 29 07:44:\d\d PM UTC 2026", first), first
    train_end = utc(step["train"]["utc"])
    runs = step["train"]["info"]["runs"]
    heads, last = {}, None
    for line in log1:
        m = re.match(r"(\d\d):(\d\d):(\d\d) head (\S+) (\S+) (\d) (\{.*\})$", line)
        if not m:
            continue
        hh, mm, ss, cond, task, seed, js = m.groups()
        t = datetime.datetime.combine(day0, datetime.time(int(hh), int(mm), int(ss))) - datetime.timedelta(hours=LOCAL_UTC_OFFSET_H)
        d = json.loads(js)
        k = "%s|%s|%s" % (cond, task, seed)
        rec = load(root, "models/%s/%s/seed%s.record.json" % (cond, task, seed))
        assert runs[k]["kept"] == d["kept"] == rec["kept"], k
        assert runs[k]["final_plain_bce"] == d["final_plain_bce"], k
        assert runs[k]["seconds"] == d["seconds"], k
        assert t <= train_end, (k, t, train_end)
        heads[k] = {"host": "pop-os", "finished_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "kept": d["kept"],
                    "seconds": d["seconds"], "evidence": "train_log_run1.txt line '%s:%s:%s head %s %s %s'" % (hh, mm, ss, cond, task, seed)}
        last = max(last or t, t)
    assert len(heads) == 18 and set(heads) == set(runs), sorted(set(runs) - set(heads))
    assert (train_end - last).total_seconds() < 5, (last, train_end)

    # controls: 19 on pop-os (log1), all kept at the pop-os resume (log2); the rest stamped by the pod
    log2 = open(os.path.join(root, "train_log_run2.txt")).read()
    kept = set(re.findall(r"resume: kept gcn (\S+) (\S+) (\d) (sum|mean)", log2))
    ctrl = {}
    for k, v in sorted(gcn.items()):
        cond, task, agg, seed = k.split("|")
        e = {"host": v["host"], "python": v["python"], "torch": v["torch"], "numpy": v["numpy"], "seconds": v["seconds"]}
        if v["host"] == "pop-os":
            m = re.search(r"^(\d\d:\d\d:\d\d) gcn %s %s %s %s .*\"final_bce\": ([0-9.e-]+)" % (cond, task, seed, agg), "\n".join(log1), re.M)
            assert m and float(m.group(2)) == v["final_bce"], k
            assert (cond, task, seed, agg) in kept, k
            hh, mm, ss = map(int, m.group(1).split(":"))
            t = datetime.datetime.combine(day0, datetime.time(hh, mm, ss)) - datetime.timedelta(hours=LOCAL_UTC_OFFSET_H)
            if t < datetime.datetime.combine(day0, datetime.time(19, 0)):
                t += datetime.timedelta(days=1)
            e["finished_utc"] = t.strftime("%Y-%m-%dT%H:%M:%SZ")
            e["evidence"] = "train_log_run1.txt (finished on pop-os) and train_log_run2.txt (kept at the pop-os resume)"
        else:
            assert (cond, task, seed, agg) not in kept, k
            e["evidence"] = "gcn_models.json host stamp written by bib_run.machine() on the pod"
        ctrl[k] = e
    n_pop = sum(1 for e in ctrl.values() if e["host"] == "pop-os")
    assert n_pop == len(kept) == 19 and len(ctrl) == 36, (n_pop, len(kept), len(ctrl))
    memcut = "2026-12-30T01:21:00Z"
    assert all(e["finished_utc"] < memcut for e in ctrl.values() if e["host"] == "pop-os")

    steps = []
    for r in L:
        s = r["step"]
        if s in ("freeze_sources", "assign_families", "split", "publish_split", "layout_check", "build_train",
                 "vocabulary", "build_heldout", "leak_checks", "labels_train", "train", "select"):
            h, ev = "pop-os", "train_log_run1.txt (pop-os) covers bib_build and bib_run --phase train through 'select'"
        elif s == "train_controls":
            h, ev = "pop-os (19 controls) and %s (17 controls)" % pod_host, "see controls below"
        elif s in ("calibrate", "freeze_threshold", "open_heldout", "evaluate"):
            h, ev = pod_host, "pod run after the move (TRAIN_DONE 02:41Z, EVAL_DONE 03:44Z); outputs copied back and verified against the pod manifest"
        elif s == "report":
            h, ev = "pop-os", "bib_report.py run on pop-os from the copied evaluate output (commit 37f1629)"
        steps.append({"index": r["index"], "step": s, "utc": r["utc"], "host": h, "evidence": ev})

    out = {"machines": {"pop-os": POPOS, "pod": POD},
           "note": "All 18 F3b heads were trained on pop-os; the pod ran 17 of the 36 GCN controls, calibration, "
                   "the threshold freeze and the single evaluation. Commit e860f31's message calls the frozen state "
                   "'from the pod run': the pod run finished it, but the heads in it were trained on pop-os.",
           "memory_cut_utc": memcut, "steps": steps, "heads": heads, "gcn_controls": ctrl}
    with open(os.path.join(root, "provenance.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print("provenance.json: 18 heads on pop-os (last %s); controls: %d pop-os, %d pod" % (last.strftime("%H:%M:%SZ"), n_pop, 36 - n_pop))


if __name__ == "__main__":
    main()
