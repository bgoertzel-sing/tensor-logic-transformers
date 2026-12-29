# Do equally supported rules disagree once drug classes are added?

Task t-2026-12-29-tlt-p1e-drug-class-disagreement. A count on public data: no training, no language model calls.
The rules were fixed in `NOTE.md` before counting; its amendments are dated by the commit history.

## Result (measured)

No. On all four splits, equally supported rules never disagree on a held-out query.

| Split | Q1: arm, polarity -> outcomes | Q2: study, class -> drugs |
|---|---|---|
| census seed 0 | 0 of 3,273 queries, 0 of 804 families | 0 of 1,005 queries, 0 of 375 families |
| census seed 1 | 0 of 3,393 queries, 0 of 826 families | 0 of 1,093 queries, 0 of 397 families |
| census seed 2 | 0 of 3,420 queries, 0 of 818 families | 0 of 1,054 queries, 0 of 387 families |
| protocol | 0 of 5,019 queries, 0 of 1,180 families | 0 of 2,296 queries, 0 of 749 families |

No Q1 rule can use a class within five slots. For Q2 there are only two distinct rules, and training families with
combination arms rule one of them out (135 families on the protocol split). All tables and worked examples are in
`results/TABLES.md`; the hand check is in `results/handcheck.tsv`.

Rerun from the cached replies, without network: `census/reproduce.sh`

| File | What it does |
|---|---|
| `NOTE.md` | candidate rules, questions, splits and checks, fixed before the count |
| `rules.py` | lists every type-valid rule; reads no data |
| `segment.py` | cuts intervention and comparator strings into drug-name terms |
| `rxnav.py` | cached client for the public RxNorm and RxClass services |
| `mapping.py`, `map_all.py` | accept or refuse name matches; write `mapping.json` |
| `prepare.py` | copies the census inputs and stores which arm is shown first |
| `count.py` | splits, leak checks, planted case and the count |
| `verify.py` | recomputes the class-level figures with separate set logic and compares them with `count.py` |
| `l8.py` | leak check L8: trials registered under two ids whose reports sit in different families |
| `tables.py` | mapping coverage, result tables and worked examples, from the finished outputs |
| `power.py` | how many disagreeing families an interval needs |
| `sample_check.py` | draws the samples for the hand check |
| `results/` | outputs |

Bulk data (cached replies, inputs, mapping, logs, checksums) is in
`/srv/hive-evidence/t-2026-12-29-tlt-p1e-drug-class-disagreement/`.

## Credit
- Evidence Inference 2.0: the prompts, labels and article texts.
- ClinicalTrials.gov, U.S. National Library of Medicine: secondary registry ids.
- RxNorm and RxClass, U.S. National Library of Medicine: drug names and ATC classes.
- The census of t-2026-12-28-tlt-p1a-protocol-census (worker.protocosmopopos): `lemma1.py`, `census.py` and `net.py`,
  whose method, registry-id rule and client this code follows.

## Designed challenge panel (amendment F32)

An overreach check, not a test of weakness helping, and not a natural frequency. `./reproduce_panel.sh` reruns it offline.

| File | What it does |
|---|---|
| `panel.py` | arm status, panel sides, leak checks, training errors, held-out disagreement, breadth readings, hard and soft picks |
| `panel_verify.py` | second computation by plain set logic; stops on any difference |
| `panel_sheet.py`, `panel_verdicts.tsv`, `panel_hand.py` | hand check: sheet (written outside the repository), verdicts, counts |
| `panel_tables.py` | tables, with the natural result beside the panel |
| `results_panel/` | outputs, removed families, checksums |
