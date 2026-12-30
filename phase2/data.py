"""Trial-fact files (protocol B3.1) and the 32 entity slots.

  <data>/train.jsonl, <data>/heldout/<panel>.jsonl, one study per line:
    study, family, panel, passage     panel of a held-out file = its file name; the new-family panel is new_family
    entities   [[id, type, name], ...]                    in file order
    facts      [[relation, subject, object, "true" | "false" | "unknown"], ...]
    questions  [{qid, task, a1, a2, answers: [entity id, ...]}, ...]
A type-valid pair that is not listed is unknown, not false.
"""
import collections
import json
import os

from phase2 import guard
from phase2.schema import CAN_BE_TOTAL, FUNCTIONAL, GIVEN, MAX_SLOTS, PROVENANCE, RELATIONS, TASKS, TYPES, VALUES


class DataError(ValueError):
    pass


def train_path(data):
    return os.path.join(data, "train.jsonl")


def load_train(data, tasks=None):
    guard.install()
    return _load(train_path(data), "train", tasks)


def load_heldout(data, tasks=None):
    """{panel: studies}. guard.py refuses to open these files until the checks have passed."""
    guard.install()
    d = guard.heldout_dir(data)
    return {f[:-6]: _load(os.path.join(d, f), f[:-6], tasks) for f in sorted(os.listdir(d)) if f.endswith(".jsonl")}


def _load(path, panel, tasks):
    with open(path) as f:
        out = [Study(json.loads(line), tasks) for line in f if line.strip()]
    if any(s.panel != panel for s in out):
        raise DataError(f"{path}: a study of another panel")
    return out


class Study:
    """One study with its slots. `facts` holds {(relation, subject, object): 1, -1 or 0} among the slots."""

    def __init__(self, rec, tasks=None):
        self.rec = rec
        self.id, self.family, self.panel, self.passage = rec["study"], rec["family"], rec["panel"], rec["passage"]
        types = {e[0]: e[1] for e in rec["entities"]}
        if len(types) != len(rec["entities"]):
            raise DataError(f"{self.id}: an entity id is used twice")
        ents = [e for t in TYPES for e in rec["entities"] if e[1] == t]
        if len(ents) > MAX_SLOTS:
            raise DataError(f"{self.id}: {len(ents)} entities, at most {MAX_SLOTS}; split the study into records")
        self.entities = [tuple(e) for e in ents]
        self.slot = {e[0]: i for i, e in enumerate(self.entities)}
        self.types = {e[0]: e[1] for e in self.entities}
        self.names = {e[0]: e[2] for e in self.entities}
        self.facts = {}
        for r, s, o, v in rec["facts"]:
            if r in PROVENANCE:
                continue
            if r not in RELATIONS or v not in VALUES or (types.get(s), types.get(o)) != RELATIONS[r]:
                raise DataError(f"{self.id}: bad fact {r}({s}, {o}) = {v}")
            if self.facts.setdefault((r, s, o), VALUES[v]) != VALUES[v]:
                raise DataError(f"{self.id}: {r}({s}, {o}) has two values")
        one = collections.Counter((r, s) for (r, s, _), v in self.facts.items() if v == 1 and r in FUNCTIONAL)
        if [t for t in types.values()].count("Study") != 1 or any(n > 1 for n in one.values()):
            raise DataError(f"{self.id}: needs one Study, and one value at most for {', '.join(FUNCTIONAL)}")
        self.total = {r for r in CAN_BE_TOTAL if all((r, e) in one for e, t in types.items() if t == RELATIONS[r][0])}
        self.questions = []
        for q in rec["questions"]:
            t = TASKS[q["task"]]
            if types.get(q["a1"]) != t["a1"] or types.get(q["a2"]) != t["a2"] \
                    or any(types.get(a) != t["answer"] for a in q["answers"]):
                raise DataError(f"{q['qid']}: wrong type of anchor or answer")
            if tasks is None or q["task"] in tasks:
                self.questions.append(q)

    def candidates(self, q):
        return [e for e, t, _ in self.entities if t == TASKS[q["task"]]["answer"]]

    def pairs(self, relation):
        d, r = RELATIONS[relation]
        return [(s, o) for s, ts, _ in self.entities if ts == d for o, to, _ in self.entities if to == r]

    def with_predicted(self, values):
        """The facts a head reads with predicted facts: given relations from the file, the rest from `values`."""
        return {**{k: v for k, v in self.facts.items() if k[0] in GIVEN}, **values}


def graph(study, facts=None):
    """The graph format of tlt and tlt_export. Only true facts enter: a false or unknown one can't fire a rule."""
    facts = study.facts if facts is None else facts
    return {"graph_id": study.id, "entities": dict(study.types),
            "facts": sorted([r, s, o] for (r, s, o), v in facts.items() if v == 1),
            "queries": [{"task": q["task"], "qid": q["qid"], "a1": q["a1"], "a2": q["a2"],
                         "answer_type": TASKS[q["task"]]["answer"]} for q in study.questions]}


def tasks_of(studies):
    seen = collections.Counter(q["task"] for s in studies for q in s.questions)
    return [t for t in TASKS if seen[t]]


def total_relations(studies):
    """Which of armOf, cI and cC every arm or comparison has in all these studies (schema.query uses it)."""
    return tuple(r for r in CAN_BE_TOTAL if all(r in s.total for s in studies))
