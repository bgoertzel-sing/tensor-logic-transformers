"""Cached states of one layer: one base, one fact source and one split at a time, in 16-bit floats.

  <work>/cache/<base>-<source>-<split>/  study.f16, question.f16 (all tokens in a row), index.json, answer.pt
The size is computed from token counts before anything is written, and refused above the cap.
"""
import json
import os
import shutil

import numpy as np
import torch

from phase2 import guard, prompts
from phase2.schema import MAX_SLOTS

GB = 1e9


class CacheRefused(RuntimeError):
    pass


def folder(work, base, source, split):
    return os.path.join(work, "cache", f"{base}-{source}-{split}")


def used_bytes(work):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(work) for f in fs)


def disk_plan(spec, limits, studies, parts, cfg):
    """Upper bound in bytes, if every study and question part is as long as allowed."""
    w = spec["config"]["width"] * 2
    states = studies * (limits["passage"] + limits["roster"]) * w + parts * limits["question"] * w
    return {"states": states, "weights": spec["weights_bytes"], "source data": cfg["source_bytes"],
            "outputs": cfg["output_bytes"],
            "total": states + spec["weights_bytes"] + cfg["source_bytes"] + cfg["output_bytes"]}


def drop(work):
    shutil.rmtree(os.path.join(work, "cache"), ignore_errors=True)


def build(base, studies, source, split, work, cfg, tick=lambda: None):
    d = folder(work, base.name, source, split)
    if os.path.exists(os.path.join(d, "index.json")):
        return Cache(d)
    root = os.path.join(work, "cache")
    others = [x for x in (os.listdir(root) if os.path.isdir(root) else []) if x != os.path.basename(d)]
    if others:
        raise CacheRefused(f"another cache is on disk: {others}; run drop-cache first")
    shutil.rmtree(d, ignore_errors=True)
    lim, tok = cfg["limits"], base.tok
    if lim["passage"] + lim["roster"] + lim["question"] > base.context:
        raise CacheRefused("the prompt is longer than the model's context")
    S, Q, cut = [], [], [0, 0]
    for k, s in enumerate(studies):
        ids, at, c1, c2 = prompts.study_part(tok, s, source, lim)
        cut[0] += c1 > 0
        cut[1] += c2 > 0
        S.append((s.id, ids, at))
        for q in s.questions:
            Q += [(q["qid"], k, ids2, at2) for ids2, at2 in prompts.question_parts(tok, s, q, lim["question"])]
    # a sample with the roster in reverse order, for the display check (design, choice 11)
    R = [(s.id,) + prompts.study_part(tok, s, source, lim, reverse=True)[:2] for s in studies[:cfg["reorder_sample"]]] \
        if source == "predicted" and split == "train" else []
    width = base.width
    need = (sum(len(x[1]) for x in S) + sum(len(x[2]) for x in Q)) * width * 2
    total = need + used_bytes(work) + base.spec["weights_bytes"] + cfg["source_bytes"] + cfg["output_bytes"]
    if total > cfg["disk_cap_gb"] * GB:
        raise CacheRefused(f"{total / GB:.1f} GB would pass the cap of {cfg['disk_cap_gb']} GB")
    os.makedirs(d)
    bs = cfg["cache_batch"]

    def run(rows):
        """States of token lists, batched by length to keep padding small."""
        order = sorted(range(len(rows)), key=lambda i: len(rows[i]))
        for i in range(0, len(order), bs):
            ix = order[i:i + bs]
            t = torch.zeros(len(ix), max(len(rows[j]) for j in ix), dtype=torch.long)
            for a, j in enumerate(ix):
                t[a, :len(rows[j])] = torch.tensor(rows[j])
            tick()
            h = base.states(t).cpu().numpy()
            for a, j in enumerate(ix):
                yield j, h[a, :len(rows[j])].astype(np.float16)

    def write(name, rows, skip):
        off = np.concatenate([[0], np.cumsum([len(r) - k for r, k in zip(rows, skip)])]).astype(int)
        mm = np.memmap(os.path.join(d, name), np.float16, "w+", shape=(max(int(off[-1]), 1), width))
        for j, h in run(rows):
            if not np.isfinite(h).all():
                raise CacheRefused("a state does not fit 16-bit floats")
            mm[off[j]:off[j + 1]] = h[skip[j]:]
        mm.flush()
        return off.tolist()
    index = {"width": width, "cut_passages": cut[0], "cut_rosters": cut[1],
             "study_off": write("study.f16", [x[1] for x in S], [0] * len(S)),
             "question_off": write("question.f16", [S[k][1] + ids for _, k, ids, _ in Q], [len(S[k][1]) for _, k, _, _ in Q]),
             "studies": [x[0] for x in S], "slots": [x[2] for x in S],
             "questions": [[qid, k, at] for qid, k, _, at in Q]}
    rev = np.zeros((len(R), MAX_SLOTS, width), np.float16)
    for j, h in run([x[1] for x in R]):
        rev[j, :len(R[j][2])] = h[R[j][2]]
    np.save(os.path.join(d, "reversed.npy"), rev)
    index["bytes"] = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d))
    with open(os.path.join(d, "index.tmp"), "w") as f:
        json.dump(index, f)
    os.replace(os.path.join(d, "index.tmp"), os.path.join(d, "index.json"))
    return Cache(d)


def answer_state(base):
    """States of the fixed answer prompt. No passage, question or candidate is in it."""
    return base.states(torch.tensor([base.tok.encode(prompts.ANSWER)])).float()


class Cache:
    def __init__(self, d):
        with open(os.path.join(d, "index.json")) as f:
            self.ix = json.load(f)
        w = self.ix["width"]
        self.study = np.memmap(os.path.join(d, "study.f16"), np.float16, "r").reshape(-1, w)
        self.question = np.memmap(os.path.join(d, "question.f16"), np.float16, "r").reshape(-1, w)
        self.reversed = np.load(os.path.join(d, "reversed.npy"))

    def slots(self):
        """[study, 32, width]: the state at the last token of every slot's roster line."""
        out = np.zeros((len(self.ix["studies"]), MAX_SLOTS, self.ix["width"]), np.float16)
        for k, at in enumerate(self.ix["slots"]):
            out[k, :len(at)] = self.study[self.ix["study_off"][k] + np.array(at, int)]
        return torch.from_numpy(out).float()

    def batch(self, parts):
        """Whole prompts of question parts: states [B, T, width], and (row, column) of every candidate."""
        rows, cols, seqs = [], [], []
        for b, p in enumerate(parts):
            _, k, at = self.ix["questions"][p]
            so, qo = self.ix["study_off"], self.ix["question_off"]
            s = self.study[so[k]:so[k + 1]]
            seqs.append(np.concatenate([s, self.question[qo[p]:qo[p + 1]]]))
            rows += [b] * len(at)
            cols += [len(s) + c for _, c in at]
        h = np.zeros((len(seqs), max(map(len, seqs)), self.ix["width"]), np.float32)
        for b, s in enumerate(seqs):
            h[b, :len(s)] = s
        return torch.from_numpy(h), torch.tensor(rows), torch.tensor(cols)


assert guard.HELDOUT != "cache"
