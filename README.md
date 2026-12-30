# tensor-logic-transformers

ILP heads inside transformer layers: two-branch slot head, exported rules, the matched in-layer experiment (verified vs predicted facts, weakness on vs off), reports

## Gate 1: passed with an exception, by an operator's decision (2026-12-30)

The fixed criterion was not met on every test. An operator decided to record the gate as passed with an exception and to
go on to Gate 2. The facts behind the exception:

- **Arm binding (P1d): passed.** 120 real two-arm trials, all three folds (`results_p1d/`).
- **Bibliography (P1c): missed the fixed criterion.** The criterion asks for every held-out answer set to be exact. All six
  runs (three seeds, two training conditions) were exact on 1,407 of 1,425 questions, with export agreement 1.000. The
  result files keep their verdict, FAIL (`results_p1c/tables.md`).
- **Cause: a layout shortcut.** For the three-premise question the head learned "printed under this paper" instead of
  "cites". The training panels never separated the two rules, so no training loss could prefer the right one. All 18
  misses are references shared by two papers and printed under only one.
- **Trial facts (protocol B3): not yet tested with the head.** Only rule counts exist (`census/`, `gate2/`).

## P1b: the two-branch ILP head, its set readout and the Boolean exporter on constructed graphs

This step asks whether the two-branch head of the paper (Eq. 12, slots as Eq. 4 mixtures) learns the right rule
from examples when the facts are correct, and whether the Boolean program exported from it gives the same answers.
It uses only small constructed graphs whose answers are known in advance. No PubMed, PMC, trial or Evidence
Inference data and no language model are used. Everything runs on a CPU.

### Run

```
pip install -r requirements.txt     # torch (CPU build is enough) and pytest
./reproduce.sh results              # every number: pipeline, diagnostics, tests, SHA256SUMS
```

`reproduce.sh` runs `python3 run_all.py --out results` (the protocol pipeline), then
`python3 diagnose.py --out results` (training-only diagnostics, not part of the gate), then `python3 -m pytest -q`,
under `/usr/bin/time -v` so wall time and peak memory are logged in `results/time_*.txt`. The tests alone:
`python3 -m pytest -q`.

### Layout

| path | what |
|---|---|
| `tlt/worlds.py` | seeded generator: three worlds (bibliography, arms, manuscript events), seven tasks at depth 1, 2 and 3 |
| `tlt/gold.py` | gold answers by plain set operations (one hand-written function per rule) and the named near-miss rules |
| `tlt/head.py` | Eq. 12 head with Eq. 4 slots; training as protocol F2/F3 |
| `tlt/readout.py` | set readout and the A5 threshold rule |
| `tlt/ledger.py` | run ledger (A4 step order, checksums) and the store that keeps held-out graphs closed until the threshold is frozen |
| `tlt/leaks.py` | leak checks L1-L6 and A5's frozen-first rule |
| `tlt/metrics.py` | A7 metrics, family-clustered bootstrap |
| `tlt/enumerate.py` | every type-valid Eq. 12 program, run crisply (the check that the questions separate the right rule from others) |
| `tlt_export/exporter.py` | the Boolean exporter: standard library only, imports nothing from `tlt`; reads only slot weights and facts |
| `run_all.py` | the pipeline in ledger order; `--inject` commits one deliberate violation (tests) |
| `diagnose.py` | training-only diagnostics of a finished run |
| `results/` | the committed run: `tables.md`, `summary.json`, `rows.jsonl`, `diagnostics.md`, `ledger.jsonl`, `run.log`, data, models, exports, `SHA256SUMS` |

### Tasks and gold rules

| task | depth | anchors | answer | gold rule |
|---|---|---|---|---|
| bib_d1 | 1 | paper, paper | references | Ans(R) <- cites(P, R) |
| bib_d2 | 2 | paper, journal | references | Ans(R) <- cites(P, R) & inJournal(R, J) |
| bib_d3 | 3 | paper, journal | years | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) |
| arm_d1 | 1 | arm, arm | regimens | Ans(X) <- receives(A, X) |
| arm_d2 | 2 | trial, arm name | arms | Ans(A) <- armOf(A, T) & armName(A, N) |
| arm_d3 | 3 | trial, arm name | regimens | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) |
| evt_d3 | 3 | manuscript, event type | dates | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) |

Each graph also carries display relations (`listedUnder`, `listedFirst`, `shownFirst`, `firstEvent`), shares
references between papers and arm names between trials, and has empty, single and multiple answers, so layout
shortcuts, dropped premises and split witnesses give other answers (`results/tables.md`, near-miss and enumeration
tables). Depth-1 questions give the same entity as both anchors, because Eq. 12 always has two.

### Choices the protocol leaves open (made before any held-out graph was read)

- One constructed graph is one family and one panel. The split is protocol A4's rule with its seed string and the
  bibliography proportions (65/35, F19).
- Loss (F3): per-candidate binary cross-entropy on sigmoid(8 (s - 0.5)), averaged over every (question, candidate)
  pair of the full batch. Computed in float64 on the CPU with deterministic algorithms, 4 threads.
- Readout: answer = {c : s(c) > tau}. A5 overlap case: candidate thresholds are the scores inside the overlap and the
  point just below the smallest correct score.
- Export: argmax per slot, with ties going to the earlier operation in library order. Witness: the smallest-id path.
  The exporter runs in its own process and receives only the weights file (`{"slots": ...}`; other keys are refused)
  and graph files with facts and queries.
- A7 log loss uses p = sigmoid(8 (s - 0.5)), the same map as training.
- L5 counts a training question as "answer displayed first" when a witness of its gold answer is the record shown
  first in its block. Where the share falls outside [0.4, 0.6], the display-first relation is redrawn (seeded per family)
  in training and held-out graphs, and the redrawn graphs are written to `data/graphs_layout_randomized/`.
- L7-L10 concern real dates and trials and do not apply here. Training uses native questions only (no edits).

## F3a: the one amendment of F3, and the rerun on new held-out graphs

The run above (`results/`, commit c7e8055) failed Gate 1 because the optimizer of F3 stops in worse optima. Answer 1
to the P1b question allowed one amendment of F3, chosen on training data only. The plan was committed before any
trial (`docs/F3a_PLAN.md`, 3e757e5); the chosen setting is recorded as row F3a in `PROTOCOL_AMENDMENTS.md`.

```
./reproduce_f3a.sh        # after ./reproduce.sh results
```

| path | what |
|---|---|
| `select_f3a.py` | trains settings S0-S6 on the training graphs (inits 2000-2011); exact-on-training per init; `--extra` for the six extra tasks |
| `tlt/extra_tasks.py` | six extra constructed training tasks (depth 1-3, not among the seven) |
| `summarize_f3a.py` | applies the plan's selection rule; `results_f3a_select/selection.md` |
| `run_all.py --setting S1 --heldout-seed tlt-p1b-heldout-F3a-2026-12-29` | final run: same training panel, new held-out graphs; the original held-out graphs are evaluated too and reported as already seen |
| `f3a_before_after.py` | per task, inits reaching the right program before and after (`results_f3a/before_after.md`) |
| `analyze_arm_d2.py` | expands a split-slot head into its crisp programs (`results_f3a_select/arm_d2_split_slots.txt`) |
| `results_f3a/`, `results_f3a_select/` | the committed F3a runs, with `SHA256SUMS` |

### Credit

Code written for this task. Eq. 4 and Eq. 12 and the task shapes follow the ILP-heads paper (Sections 2.3 and 5.1),
which is not included here. PyTorch is used for the head only.