"""Text the base models read. A study's part (passage, then one roster line per slot) is shared by its questions."""
import hashlib

from phase2.schema import TASKS

ANSWER = "Is this one of the answers? Answer:"
ORDER_KEY = "tlt-p2c-arm-order-2026-12-30|"


def _pair(study, c):
    """The two arms of a comparison in an order that doesn't show which one is the intervention."""
    arms = sorted({o for (r, s, o), v in study.facts.items() if s == c and r in ("cI", "cC") and v == 1},
                  key=lambda a: hashlib.sha256((ORDER_KEY + c + a).encode()).hexdigest())
    ends = [o for (r, s, o), v in study.facts.items() if s == c and r == "endpointOf" and v == 1]
    return [study.names[a] for a in arms], [study.names[e] for e in sorted(ends)]


def label(study, e):
    if study.types[e] == "Contrast":
        arms, ends = _pair(study, e)
        return f"{' and '.join(arms)} on {' and '.join(ends)}"
    return study.names[e]


def fact_text(study):
    """Verified facts as sentences, for the ordinary transformer. True and false ones; an unknown one is not mentioned."""
    n = {e: f"{study.types[e]} {i} ({label(study, e)})" for i, (e, _, _) in enumerate(study.entities)}
    rows = sorted(study.facts.items(), key=lambda kv: (-kv[1], kv[0]))
    return " ".join(f"{'' if v == 1 else 'not '}{r} {n[s]}, {n[o]}." for (r, s, o), v in rows if v)


def _cut(parts, limit):
    """Shorten the longest lines until the total fits; the last token of every line stays."""
    cap = max(map(len, parts), default=0)
    while sum(min(len(p), cap) for p in parts) > limit:
        cap -= 1
    return [p if len(p) <= cap else p[:cap - 1] + p[-1:] for p in parts], sum(len(p) > cap for p in parts)


def study_part(tok, study, source, limits, reverse=False):
    """(token ids, position of each slot's last token, number of tokens cut)."""
    body = tok.encode("Passage: " + (fact_text(study) if source == "verified" else study.passage))
    ids = body[:limits["passage"]]
    lines = [tok.encode(f" {t} {i}: {label(study, e)}.") for i, (e, t, _) in enumerate(study.entities)]
    lines, cut = _cut(lines, limits["roster"])
    at = [0] * len(lines)
    for i in (reversed(range(len(lines))) if reverse else range(len(lines))):
        ids = ids + lines[i]
        at[i] = len(ids) - 1
    return ids, at, max(0, len(body) - limits["passage"]), cut


ASK = {"outcome": "On which outcomes was {a1} {a2} against its comparator?",
       "class": "Which drugs given in {a1} belong to {a2}?", "arm": "Which groups of {a1} received {a2}?",
       "time": "Which outcomes of {a1} were measured at {a2}?"}


def question_parts(tok, study, q, limit):
    """[(token ids, [(candidate, position), ...]), ...]: the question and as many candidates as fit, again until all are in."""
    head = tok.encode(" Question: " + ASK[q["task"]].format(a1=label(study, q["a1"]), a2=label(study, q["a2"])) + " Candidates:")
    head = head[:limit // 2]
    parts, ids, at = [], list(head), []
    for c in study.candidates(q):
        line = _cut([tok.encode(f" {label(study, c)};")], limit // 4)[0][0]
        if at and len(ids) + len(line) > limit:
            parts.append((ids, at))
            ids, at = list(head), []
        ids = ids + line
        at.append((c, len(ids) - 1))
    return parts + [(ids, at)] if at else parts


assert set(ASK) == set(TASKS)
