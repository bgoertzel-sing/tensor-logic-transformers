"""Times one real run of each kind on training data, then recomputes the hours of all runs before the rest may start.

The timed runs are the seed-0 runs themselves, so nothing is thrown away. Answering is timed on training questions and
scaled to the expected number of held-out questions. Above limit_gpu_hours.timing the command stops where it is (finished
stages are kept); a total above limit_gpu_hours.total is printed and the other runs refuse to start. The timing hours
add up over all bases and both fact sources (spent_s). After a stop, raise limit_gpu_hours.timing and repeat the command:
it continues, and finished runs stay valid because the limits are not part of the config checksum.
"""
import json
import os
import time

from phase2 import cache as C, train as T
from phase2.data import load_train
from phase2.evaluate import answers_of_run
from phase2.nets import budget


def timing_path(work):
    return os.path.join(work, "timing.json")


def read(work):
    if not os.path.exists(timing_path(work)):
        return {"spent_s": 0.0, "cache_s": {}, "kinds": {}}
    with open(timing_path(work)) as f:
        return json.load(f)


def total_hours(t, cfg):
    """Every kind times the seeds, plus the caches (training and held-out). A base not timed yet counts as the slowest one."""
    exp, per = cfg["expected"], {}
    for key, k in t["kinds"].items():
        base = key.split(":")[0]
        per.setdefault(base, 0.0)
        per[base] += len(cfg["seeds"]) * (k["train_s"] + k["answer_s"] * exp["heldout_questions"] / k["answered"])
    for key, s in t["cache_s"].items():
        base = key.split(":")[0]
        per[base] = per.get(base, 0.0) + s * (1 + exp["heldout_questions"] / exp["train_questions"])
    n = {b: sum(k.startswith(b + ":") for k in t["kinds"]) for b in per}
    whole = {b: s / 3600 for b, s in per.items() if n[b] == len(T.SYSTEMS)}
    if not whole:
        return None, {}
    return sum(whole.get(b, max(whole.values())) for b in cfg["bases"]), whole


def timing(work, base_name, source, data, cfg, load_base, say=lambda x: print(x, flush=True)):
    t, limit = read(work), cfg["limit_gpu_hours"]["timing"] * 3600
    clock = T.Clock(limit, t["spent_s"])

    def note():
        t["spent_s"], t["config_sha"] = clock.total(), cfg["sha"]
        t["total_hours"], t["hours_per_base"] = total_hours(t, cfg)
        T.write_json(timing_path(work), t)
    try:
        clock.check()
        studies, base = load_train(data, cfg["tasks"]), load_base(base_name)
        bud, t0 = budget(base.spec, cfg["layer"], cfg["rank"]), time.monotonic()
        key = f"{base_name}:{source}"
        cached = C.build(base, studies, source, "train", work, cfg, clock.check)
        t["cache_s"].setdefault(key, time.monotonic() - t0)
        note()
        seed = cfg["seeds"][0]
        for system, src in T.SYSTEMS:
            if src != source:
                continue
            d = T.train_run(work, base, system, src, seed, studies, cfg, cached, bud, clock, lambda: load_base(base_name))
            with open(f"{d}/done.json") as f:
                train_s = json.load(f)["seconds"]
            t1 = time.monotonic()
            z, _, _ = answers_of_run(d, system, src, seed, base, studies, cfg, cached, bud, lambda: load_base(base_name))
            t["kinds"][f"{key}:{system}"] = {"train_s": train_s, "answer_s": time.monotonic() - t1, "answered": len(z)}
            note()
            say(f"{base_name}, {system}, {source}: {train_s / 60:.2f} min to train, {t['kinds'][f'{key}:{system}']['answer_s'] / 60:.2f} min "
                f"to answer {len(z)} questions")
            clock.check()
    finally:
        note()
    if t["total_hours"] is None:
        say(f"timed {len(t['kinds'])} kinds; the total needs every kind of at least one base")
    else:
        lim = cfg["limit_gpu_hours"]["total"]
        n = len(T.SYSTEMS) * len(cfg["seeds"]) * len(cfg["bases"])
        say(f"recomputed total for all {n} runs: {t['total_hours']:.2f} GPU-hours, limit {lim}: "
            + ("within the limit" if t["total_hours"] <= lim else "ABOVE THE LIMIT, the other runs will not start"))
        missing = [b for b in cfg["bases"] if b not in t["hours_per_base"]]
        if missing:
            say(f"not timed yet, counted as the slowest timed base: {', '.join(missing)}")
    return t


def allow_runs(work, cfg):
    t = read(work)
    if t.get("total_hours") is None:
        raise T.Stopped("no recomputed total yet: run `time` for both fact sources first")
    if t["config_sha"] != cfg["sha"]:
        raise T.Stopped("the config changed after the timing: time again")
    if t["total_hours"] > cfg["limit_gpu_hours"]["total"]:
        raise T.Stopped(f"stopped: {t['total_hours']:.2f} GPU-hours is above the limit of {cfg['limit_gpu_hours']['total']}")
