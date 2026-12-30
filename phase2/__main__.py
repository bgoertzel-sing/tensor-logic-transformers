"""python3 -m phase2 <command> --config C --data D --work W [--base B] [--source verified|predicted]

  plan         parameters, disk and memory per base; needs no data and no model
  time         one run of each kind (seed 0), then the total for all runs
  run          the other seeds; finished runs are skipped, a stopped one resumes
  drop-cache   delete the cached states
  check        the checks before held-out data; writes the pass file
  evaluate     held-out answers; refuses before `check` has passed
  passmark     pass or fail per base
  f3b          cross-check: the F3b-trained head on the verified training facts exports the same rule (CPU, slow)
"""
import argparse
import hashlib
import json
import os
import sys

from phase2 import cache as C, guard

HERE = os.path.dirname(os.path.abspath(__file__))


def load_config(path):
    with open(path) as f:
        raw = f.read()
    cfg = json.loads(raw)
    # The GPU-hour limits decide no result, so they stay out of the checksum: raising one after a limit stop lets
    # `time` continue and keeps finished runs valid (review 1, finding 1).
    decides = {k: v for k, v in cfg.items() if k != "limit_gpu_hours"}
    cfg["sha"] = hashlib.sha256(json.dumps(decides, sort_keys=True).encode()).hexdigest()
    h = hashlib.sha256()
    for n in sorted(x for x in os.listdir(HERE) if x.endswith(".py")):
        with open(os.path.join(HERE, n), "rb") as f:
            h.update(f.read())
    cfg["code_sha"] = h.hexdigest()
    return cfg


def plan(cfg, say=print):
    from phase2.nets import budget
    e, lim = cfg["expected"], cfg["limits"]
    for name, spec in cfg["bases"].items():
        d = spec["config"]["width"]
        say(f"{name}: states after layer {cfg['layer']} of {spec['config']['layers']}")
        for (system, source), b in budget(spec, cfg["layer"], cfg["rank"]).items():
            if source == "verified" and system.startswith("soft"):
                continue
            say(f"  {source:9s} {system:12s} {b['params']:>8,} trainable parameters")
        for split in ("train", "heldout"):
            p = C.disk_plan(spec, lim, e["studies"], e[split + "_questions"], cfg)
            say(f"  disk, {split}: " + ", ".join(f"{k} {v / 1e9:.1f} GB" for k, v in p.items())
                + f" (upper bound, one part per question; cap {cfg['disk_cap_gb']} GB)")
            if p["total"] > cfg["disk_cap_gb"] * 1e9:
                raise C.CacheRefused("the plan passes the cap")
        n = e["studies"]
        up = spec["config"]["layers"] - cfg["layer"]
        tokens = cfg["ordinary"]["batch"] * sum(lim.values())
        mem = {"host: slot states and dense inputs": n * 32 * d * 4 + n * 10 * 32 * 32 * 3 * 4,
               "GPU: weights in 32-bit": 4 * (spec["config"]["layers"] * 12 * d * d + 2 * spec["config"]["vocab"] * d),
               "GPU: ordinary transformer, kept activations": tokens * up * 4 * (12 * d + 2 * spec["config"]["heads"] * sum(lim.values()))}
        say("  memory: " + ", ".join(f"{k} {v / 1e9:.1f} GB" for k, v in mem.items()) + " (estimates)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="phase2", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["plan", "time", "run", "drop-cache", "check", "evaluate", "passmark", "f3b"])
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--data")
    ap.add_argument("--work")
    ap.add_argument("--base")
    ap.add_argument("--source", choices=["verified", "predicted"])
    a = ap.parse_args(argv)
    guard.install()
    cfg = load_config(a.config)
    need = {"time": "data work base source", "run": "data work base source", "drop-cache": "work", "check": "data work base",
            "evaluate": "data work base source", "passmark": "work", "f3b": "data work"}.get(a.command, "").split()
    missing = [n for n in need if getattr(a, n) is None]
    if missing or (a.base and a.base not in cfg["bases"]):
        ap.error("needs " + ", ".join("--" + n for n in missing) if missing else f"unknown base {a.base}")
    if a.work:
        os.makedirs(a.work, exist_ok=True)
    if a.command == "plan":
        plan(cfg)
        return 0
    if a.command == "drop-cache":
        C.drop(a.work)
        return 0
    from phase2 import train as T

    def load_base(name):
        from phase2.bases import Base
        return Base(name, cfg["bases"][name], cfg["layer"], cfg["device"])
    try:
        if a.command == "passmark":
            from phase2.passmark import report
            text, passed = report(a.work, cfg)
            print(text)
            return 0 if all(passed.values()) else 1
        if a.command == "f3b":
            from phase2.f3b import cross_check
            return 0 if cross_check(a.data, a.work, cfg) else 1
        if a.command == "check":
            from phase2.check import check
            g = check(a.work, a.base, a.data, cfg)
            for key, x in g["report"].items():
                best = x["best_display_rule"]
                print(f"{key}\n  errors {x['errors']} of {x['questions']}, right rule {x['right_rule_errors']}, best display rule "
                      f"{best['errors'] if best else 'none'}; rules within 1%: {len(x['within_1_percent'])}, of another meaning: "
                      f"{sum(not y['same_meaning'] for y in x['within_1_percent'])}")
            print(f"{a.base}: {g['status'].upper()}")
            for s in g["stops"]:
                print("  stop " + s)
            return 0 if g["status"] == "pass" else 1
        if a.command == "evaluate":
            from phase2.evaluate import evaluate
            print(f"{len(evaluate(a.work, a.base, a.source, a.data, cfg, load_base))} runs answered the held-out questions")
            return 0
        from phase2 import timing
        guard.refuse_after_heldout(a.work, a.base)
        if a.command == "time":
            timing.timing(a.work, a.base, a.source, a.data, cfg, load_base)
            return 0
        timing.allow_runs(a.work, cfg)
        from phase2.data import load_train
        from phase2.nets import budget
        base, studies = load_base(a.base), load_train(a.data, cfg["tasks"])
        cached = C.build(base, studies, a.source, "train", a.work, cfg)
        bud = budget(base.spec, cfg["layer"], cfg["rank"])
        for seed in cfg["seeds"]:
            for system, source in T.SYSTEMS:
                if source == a.source:
                    d = T.train_run(a.work, base, system, source, seed, studies, cfg, cached, bud, T.Clock(), lambda: load_base(a.base))
                    print("done", os.path.basename(d), flush=True)
        return 0
    except (T.Stopped, C.CacheRefused, guard.HeldoutClosed) as e:
        print(e)
        return 3


if __name__ == "__main__":
    sys.exit(main())
