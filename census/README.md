# Do equally supported rules disagree once drug classes are added?

Task t-2026-12-29-tlt-p1e-drug-class-disagreement. A count on public data: no training, no language model calls.
The rules were fixed in `NOTE.md` before counting; its amendments are dated by the commit history.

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
