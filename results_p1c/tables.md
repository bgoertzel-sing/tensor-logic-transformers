# P1c: bibliography test B1 on real citation records (Gate 1)

All numbers below are measured from the files of this run unless marked [A] (assumed or chosen) or [P] (protocol plan).

## 1. Counts against the plan (A1)

Excluded record types and reasons:

| record type | reason | count |
|---|---|---|
| citing paper | retracted (PubMed publication type or PMC is_retracted; A8) | 8 |
| citing paper | F8: fewer than 5 resolved references | 21 |
| citing paper | F8: no reference list | 4 |
| citing paper | F8: under 90% of references resolved | 1460 |
| cited record | retracted (esummary publication type; A8) | 73 distinct records |
| reference | cited record retracted (removed, A8) | 79 |
| reference | cited record without journal or year (removed) | 131 |
| reference | references without a PMID (unresolved, removed) | 14501 |
| reference | self-citation (removed) | 6 |
| linked report | retracted (esummary publication type; A8) | 3 |
| EI PMCID | no PubMed record in the frozen census | 25 |
| EI PMCID | no PMC metadata file (not flagged, kept: unknown is not retracted) | 7 |
| registry id | not an NCT id, or NCT record without labelled arm groups: no arm block (the group can't take an arm slot) | see supply below |
| History date | PubStatus other than received/revised/accepted (not a manuscript event) | not used |

Groups: 3080 (1739 with an eligible citing paper); identity records 4888; eligible citing papers 1854. Split (65/35): {'source': 2016, 'test': 1064}; with an eligible citing paper {'source': 1142, 'test': 597}.

Groups able to take a slot, by task (source / test): arm_d3 170 / 96, evt_d3 829 / 430, bib_d3 1142 / 597.

| panel set | planned [P/A] | built | native queries planned | built, by task |
|---|---|---|---|---|
| 5.1 source | 120 panels | 120 | 480 | arm_d3 160, evt_d3 160, bib_d3 160 |
| 5.1 test | 60 panels | 60 | 240 | arm_d3 80, evt_d3 80, bib_d3 80 |
| 5.2 pairs | until >= 120 empty, 120 single, 30 multiple; <= 40 per pair | 8 of 33 eligible test-test pairs | quotas | empty 126, single 137, multiple 57 |
| calibration (B1.4) | 128 single-year source questions | 128 | | from a pool of 7166 |

Held-out questions by panel, task and answer size (each training condition and seed is scored on these same questions):

| panel / edit | task | empty | single | multiple | total |
|---|---|---|---|---|---|
| 5.1 edit: add_ref | bib_d3 | 0 | 0 | 80 | 80 |
| 5.1 edit: display_reversal | arm_d3 | 7 | 58 | 15 | 80 |
| 5.1 edit: display_reversal | bib_d3 | 0 | 56 | 24 | 80 |
| 5.1 edit: display_reversal | evt_d3 | 0 | 80 | 0 | 80 |
| 5.1 edit: move_ref | bib_d3 | 55 | 13 | 12 | 80 |
| 5.1 edit: remove_ref | bib_d3 | 55 | 13 | 12 | 80 |
| 5.1 edit: renaming | arm_d3 | 7 | 58 | 15 | 80 |
| 5.1 edit: renaming | bib_d3 | 0 | 56 | 24 | 80 |
| 5.1 edit: renaming | evt_d3 | 0 | 80 | 0 | 80 |
| 5.1 edit: swap_regimens | arm_d3 | 5 | 47 | 13 | 65 |
| 5.1 edit: swap_years | bib_d3 | 0 | 57 | 23 | 80 |
| 5.1 native | arm_d3 | 7 | 58 | 15 | 80 |
| 5.1 native | bib_d3 | 0 | 56 | 24 | 80 |
| 5.1 native | evt_d3 | 0 | 80 | 0 | 80 |
| 5.2 pair | bib_d3 | 126 | 137 | 57 | 320 |
| **all** | | 262 | 849 | 314 | 1425 |

Edits not applicable (no second arm of the trial with a different regimen): {'arm_d3|swap_regimens|not applicable': 15}.

## 2. Leak checks (A2): script assertions, one ledger row each

| check | result | evidence |
|---|---|---|
| L1 family disjointness | pass | 3074 training / 1628 held-out family-identity ids (family id, PMIDs, PMCIDs, DOIs, registry ids), shared 0 (ledger leak_checks) |
| L2 no held-out record in a training panel | pass | reference records 14713 training / 7730 held-out; family-identity records crossing 0 (ledger leak_checks) |
| L3 vocabulary and candidates from training only | pass | vocabulary step read 313 files, all data/train/ (ledger vocabulary) |
| L4 opaque ids | pass | 74933 ids, each one entity; 1246 model-input files scanned (no 4-digit run, every string an id or schema word); id strings on both sides 0 |
| L5 layout | share 0.326 outside [0.4, 0.6] -> native layout randomized within families before training | ledger layout_check |
| L6 calibration and selection on training only | pass | 0 held-out reads in steps vocabulary, labels_train, train, select, train_controls, calibrate (frozen.json) |
| A5 threshold frozen before held-out opened | pass | ledger order freeze_threshold (2026-12-30T02:41:13.199129Z) < open_heldout (2026-12-30T03:42:07.949281Z) |

Reported, not gated: 321 cited works occur in both training and held-out panels (each with its own opaque id per family). 48 of 880 held-out bibliography questions have a gold witness reference that also occurs in a training panel.

## 3. Gate 1 (A3): per seed and training condition

Pass on a seed iff the Boolean export is exact on every held-out question (5.1 test panels with all edits, plus 5.2 pairs, pooled) and export/head agreement >= 0.99. The display-feedback condition is the one gated (B1.8); native-only is reported.

| condition | seed | export exact | agreement | head exact (thresholded) | Gate 1 |
|---|---|---|---|---|---|
| native | 0 | 1407/1425 [0.978, 0.995] | 1.0000 | 1407/1425 | **FAIL** |
| native | 1 | 1407/1425 [0.978, 0.995] | 1.0000 | 1407/1425 | **FAIL** |
| native | 2 | 1407/1425 [0.978, 0.995] | 1.0000 | 1407/1425 | **FAIL** |
| display_feedback | 0 | 1407/1425 [0.978, 0.995] | 1.0000 | 1407/1425 | **FAIL** |
| display_feedback | 1 | 1407/1425 [0.978, 0.995] | 1.0000 | 1407/1425 | **FAIL** |
| display_feedback | 2 | 1407/1425 [0.978, 0.995] | 1.0000 | 1407/1425 | **FAIL** |

**Test B1 (display feedback, all three seeds): FAIL.**

### native: breakdowns (export exact, family-clustered 95% interval; head exact; agreement)

By task:

| task | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| arm_d3 | 0 | 305/305 | [1.000, 1.000] | 305/305 | 1.000 |
| arm_d3 | 1 | 305/305 | [1.000, 1.000] | 305/305 | 1.000 |
| arm_d3 | 2 | 305/305 | [1.000, 1.000] | 305/305 | 1.000 |
| bib_d3 | 0 | 862/880 | [0.966, 0.992] | 862/880 | 1.000 |
| bib_d3 | 1 | 862/880 | [0.966, 0.992] | 862/880 | 1.000 |
| bib_d3 | 2 | 862/880 | [0.966, 0.992] | 862/880 | 1.000 |
| evt_d3 | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |

By panel and kind of edit:

| panel and kind of edit | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| 5.1 edit: add_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: add_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: add_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: display_reversal | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: display_reversal | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: display_reversal | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: move_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: move_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: move_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: remove_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: remove_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: remove_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: renaming | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: renaming | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: renaming | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: swap_regimens | 0 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| 5.1 edit: swap_regimens | 1 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| 5.1 edit: swap_regimens | 2 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| 5.1 edit: swap_years | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: swap_years | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: swap_years | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 native | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 native | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 native | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.2 pair | 0 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| 5.2 pair | 1 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| 5.2 pair | 2 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |

By answer size:

| answer size | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| empty | 0 | 262/262 | [1.000, 1.000] | 262/262 | 1.000 |
| empty | 1 | 262/262 | [1.000, 1.000] | 262/262 | 1.000 |
| empty | 2 | 262/262 | [1.000, 1.000] | 262/262 | 1.000 |
| multiple | 0 | 300/314 | [0.923, 0.983] | 300/314 | 1.000 |
| multiple | 1 | 300/314 | [0.923, 0.983] | 300/314 | 1.000 |
| multiple | 2 | 300/314 | [0.923, 0.983] | 300/314 | 1.000 |
| single | 0 | 845/849 | [0.989, 1.000] | 845/849 | 1.000 |
| single | 1 | 845/849 | [0.989, 1.000] | 845/849 | 1.000 |
| single | 2 | 845/849 | [0.989, 1.000] | 845/849 | 1.000 |

By depth:

| depth | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| depth 3 | 0 | 1407/1425 | [0.978, 0.995] | 1407/1425 | 1.000 |
| depth 3 | 1 | 1407/1425 | [0.978, 0.995] | 1407/1425 | 1.000 |
| depth 3 | 2 | 1407/1425 | [0.978, 0.995] | 1407/1425 | 1.000 |

By task x answer size:

| task x answer size | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| arm_d3 empty | 0 | 26/26 | [1.000, 1.000] | 26/26 | 1.000 |
| arm_d3 empty | 1 | 26/26 | [1.000, 1.000] | 26/26 | 1.000 |
| arm_d3 empty | 2 | 26/26 | [1.000, 1.000] | 26/26 | 1.000 |
| arm_d3 multiple | 0 | 58/58 | [1.000, 1.000] | 58/58 | 1.000 |
| arm_d3 multiple | 1 | 58/58 | [1.000, 1.000] | 58/58 | 1.000 |
| arm_d3 multiple | 2 | 58/58 | [1.000, 1.000] | 58/58 | 1.000 |
| arm_d3 single | 0 | 221/221 | [1.000, 1.000] | 221/221 | 1.000 |
| arm_d3 single | 1 | 221/221 | [1.000, 1.000] | 221/221 | 1.000 |
| arm_d3 single | 2 | 221/221 | [1.000, 1.000] | 221/221 | 1.000 |
| bib_d3 empty | 0 | 236/236 | [1.000, 1.000] | 236/236 | 1.000 |
| bib_d3 empty | 1 | 236/236 | [1.000, 1.000] | 236/236 | 1.000 |
| bib_d3 empty | 2 | 236/236 | [1.000, 1.000] | 236/236 | 1.000 |
| bib_d3 multiple | 0 | 242/256 | [0.905, 0.980] | 242/256 | 1.000 |
| bib_d3 multiple | 1 | 242/256 | [0.905, 0.980] | 242/256 | 1.000 |
| bib_d3 multiple | 2 | 242/256 | [0.905, 0.980] | 242/256 | 1.000 |
| bib_d3 single | 0 | 384/388 | [0.975, 1.000] | 384/388 | 1.000 |
| bib_d3 single | 1 | 384/388 | [0.975, 1.000] | 384/388 | 1.000 |
| bib_d3 single | 2 | 384/388 | [0.975, 1.000] | 384/388 | 1.000 |
| evt_d3 single | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 single | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 single | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |

By task x panel/edit:

| task x panel/edit | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| arm_d3 | 5.1 edit: display_reversal | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: display_reversal | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: display_reversal | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: renaming | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: renaming | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: renaming | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: swap_regimens | 0 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| arm_d3 | 5.1 edit: swap_regimens | 1 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| arm_d3 | 5.1 edit: swap_regimens | 2 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| arm_d3 | 5.1 native | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 native | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 native | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: add_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: add_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: add_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: display_reversal | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: display_reversal | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: display_reversal | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: move_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: move_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: move_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: remove_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: remove_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: remove_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: renaming | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: renaming | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: renaming | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: swap_years | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: swap_years | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: swap_years | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 native | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 native | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 native | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.2 pair | 0 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| bib_d3 | 5.2 pair | 1 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| bib_d3 | 5.2 pair | 2 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| evt_d3 | 5.1 edit: display_reversal | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: display_reversal | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: display_reversal | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: renaming | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: renaming | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: renaming | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 native | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 native | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 native | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |

### display_feedback: breakdowns (export exact, family-clustered 95% interval; head exact; agreement)

By task:

| task | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| arm_d3 | 0 | 305/305 | [1.000, 1.000] | 305/305 | 1.000 |
| arm_d3 | 1 | 305/305 | [1.000, 1.000] | 305/305 | 1.000 |
| arm_d3 | 2 | 305/305 | [1.000, 1.000] | 305/305 | 1.000 |
| bib_d3 | 0 | 862/880 | [0.966, 0.992] | 862/880 | 1.000 |
| bib_d3 | 1 | 862/880 | [0.966, 0.992] | 862/880 | 1.000 |
| bib_d3 | 2 | 862/880 | [0.966, 0.992] | 862/880 | 1.000 |
| evt_d3 | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |

By panel and kind of edit:

| panel and kind of edit | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| 5.1 edit: add_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: add_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: add_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: display_reversal | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: display_reversal | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: display_reversal | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: move_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: move_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: move_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: remove_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: remove_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: remove_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: renaming | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: renaming | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: renaming | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 edit: swap_regimens | 0 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| 5.1 edit: swap_regimens | 1 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| 5.1 edit: swap_regimens | 2 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| 5.1 edit: swap_years | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: swap_years | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 edit: swap_years | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| 5.1 native | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 native | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.1 native | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| 5.2 pair | 0 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| 5.2 pair | 1 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| 5.2 pair | 2 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |

By answer size:

| answer size | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| empty | 0 | 262/262 | [1.000, 1.000] | 262/262 | 1.000 |
| empty | 1 | 262/262 | [1.000, 1.000] | 262/262 | 1.000 |
| empty | 2 | 262/262 | [1.000, 1.000] | 262/262 | 1.000 |
| multiple | 0 | 300/314 | [0.923, 0.983] | 300/314 | 1.000 |
| multiple | 1 | 300/314 | [0.923, 0.983] | 300/314 | 1.000 |
| multiple | 2 | 300/314 | [0.923, 0.983] | 300/314 | 1.000 |
| single | 0 | 845/849 | [0.989, 1.000] | 845/849 | 1.000 |
| single | 1 | 845/849 | [0.989, 1.000] | 845/849 | 1.000 |
| single | 2 | 845/849 | [0.989, 1.000] | 845/849 | 1.000 |

By depth:

| depth | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| depth 3 | 0 | 1407/1425 | [0.978, 0.995] | 1407/1425 | 1.000 |
| depth 3 | 1 | 1407/1425 | [0.978, 0.995] | 1407/1425 | 1.000 |
| depth 3 | 2 | 1407/1425 | [0.978, 0.995] | 1407/1425 | 1.000 |

By task x answer size:

| task x answer size | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| arm_d3 empty | 0 | 26/26 | [1.000, 1.000] | 26/26 | 1.000 |
| arm_d3 empty | 1 | 26/26 | [1.000, 1.000] | 26/26 | 1.000 |
| arm_d3 empty | 2 | 26/26 | [1.000, 1.000] | 26/26 | 1.000 |
| arm_d3 multiple | 0 | 58/58 | [1.000, 1.000] | 58/58 | 1.000 |
| arm_d3 multiple | 1 | 58/58 | [1.000, 1.000] | 58/58 | 1.000 |
| arm_d3 multiple | 2 | 58/58 | [1.000, 1.000] | 58/58 | 1.000 |
| arm_d3 single | 0 | 221/221 | [1.000, 1.000] | 221/221 | 1.000 |
| arm_d3 single | 1 | 221/221 | [1.000, 1.000] | 221/221 | 1.000 |
| arm_d3 single | 2 | 221/221 | [1.000, 1.000] | 221/221 | 1.000 |
| bib_d3 empty | 0 | 236/236 | [1.000, 1.000] | 236/236 | 1.000 |
| bib_d3 empty | 1 | 236/236 | [1.000, 1.000] | 236/236 | 1.000 |
| bib_d3 empty | 2 | 236/236 | [1.000, 1.000] | 236/236 | 1.000 |
| bib_d3 multiple | 0 | 242/256 | [0.905, 0.980] | 242/256 | 1.000 |
| bib_d3 multiple | 1 | 242/256 | [0.905, 0.980] | 242/256 | 1.000 |
| bib_d3 multiple | 2 | 242/256 | [0.905, 0.980] | 242/256 | 1.000 |
| bib_d3 single | 0 | 384/388 | [0.975, 1.000] | 384/388 | 1.000 |
| bib_d3 single | 1 | 384/388 | [0.975, 1.000] | 384/388 | 1.000 |
| bib_d3 single | 2 | 384/388 | [0.975, 1.000] | 384/388 | 1.000 |
| evt_d3 single | 0 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 single | 1 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |
| evt_d3 single | 2 | 240/240 | [1.000, 1.000] | 240/240 | 1.000 |

By task x panel/edit:

| task x panel/edit | seed | export exact | interval | head exact | agreement |
|---|---|---|---|---|---|
| arm_d3 | 5.1 edit: display_reversal | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: display_reversal | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: display_reversal | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: renaming | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: renaming | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: renaming | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 edit: swap_regimens | 0 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| arm_d3 | 5.1 edit: swap_regimens | 1 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| arm_d3 | 5.1 edit: swap_regimens | 2 | 65/65 | [1.000, 1.000] | 65/65 | 1.000 |
| arm_d3 | 5.1 native | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 native | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| arm_d3 | 5.1 native | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: add_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: add_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: add_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: display_reversal | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: display_reversal | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: display_reversal | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: move_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: move_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: move_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: remove_ref | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: remove_ref | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: remove_ref | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: renaming | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: renaming | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: renaming | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: swap_years | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: swap_years | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 edit: swap_years | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 native | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 native | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.1 native | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| bib_d3 | 5.2 pair | 0 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| bib_d3 | 5.2 pair | 1 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| bib_d3 | 5.2 pair | 2 | 302/320 | [0.911, 0.974] | 302/320 | 1.000 |
| evt_d3 | 5.1 edit: display_reversal | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: display_reversal | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: display_reversal | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: renaming | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: renaming | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 edit: renaming | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 native | 0 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 native | 1 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |
| evt_d3 | 5.1 native | 2 | 80/80 | [1.000, 1.000] | 80/80 | 1.000 |

## 4. Misses of the Boolean export (A4)

108 (condition, seed, question) misses in all; each is listed in misses.json with its family, edit and gold/export answers. Source records of the facts are in data/provenance_heldout.json.gz.

| condition | seed | task | panel/edit | misses |
|---|---|---|---|---|
| display_feedback | 0 | bib_d3 | 5.2 pair | 18 |
| display_feedback | 1 | bib_d3 | 5.2 pair | 18 |
| display_feedback | 2 | bib_d3 | 5.2 pair | 18 |
| native | 0 | bib_d3 | 5.2 pair | 18 |
| native | 1 | bib_d3 | 5.2 pair | 18 |
| native | 2 | bib_d3 | 5.2 pair | 18 |

## 5. Exported programs (A5), compared with the gold rule

| condition | task | seed | exported slots | clause | gold clause | same clause | non-identity steps (gold has 3) |
|---|---|---|---|---|---|---|---|
| native | arm_d3 | 0 | armOf^-1 receives armName^-1 receives id | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y) | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | **no** | 4 |
| native | arm_d3 | 1 | armOf^-1 receives armName^-1 receives id | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y) | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | **no** | 4 |
| native | arm_d3 | 2 | armOf^-1 receives armName^-1 receives id | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y) | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | **no** | 4 |
| native | evt_d3 | 0 | hasEvent id eventType^-1 id eventDate | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | yes | 3 |
| native | evt_d3 | 1 | hasEvent eventDate eventType^-1 eventDate id | Ans(Y) <- hasEvent(A1, U) & eventDate(U, Y) & eventType(V, A2) & eventDate(V, Y) | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | **no** | 4 |
| native | evt_d3 | 2 | listedUnder^-1 eventDate eventType^-1 eventDate id | Ans(Y) <- listedUnder(U, A1) & eventDate(U, Y) & eventType(V, A2) & eventDate(V, Y) | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | **no** | 4 |
| native | bib_d3 | 0 | id listedUnder^-1 inJournal^-1 id publicationYear | Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y) | **no** | 3 |
| native | bib_d3 | 1 | id listedUnder^-1 id inJournal^-1 publicationYear | Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y) | **no** | 3 |
| native | bib_d3 | 2 | listedUnder^-1 id id inJournal^-1 publicationYear | Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y) | **no** | 3 |
| display_feedback | arm_d3 | 0 | armOf^-1 receives armName^-1 receives id | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y) | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | **no** | 4 |
| display_feedback | arm_d3 | 1 | armOf^-1 receives armName^-1 receives id | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y) | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | **no** | 4 |
| display_feedback | arm_d3 | 2 | armOf^-1 receives armName^-1 receives id | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y) | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | **no** | 4 |
| display_feedback | evt_d3 | 0 | hasEvent id eventType^-1 id eventDate | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | yes | 3 |
| display_feedback | evt_d3 | 1 | hasEvent eventDate eventType^-1 eventDate id | Ans(Y) <- hasEvent(A1, U) & eventDate(U, Y) & eventType(V, A2) & eventDate(V, Y) | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | **no** | 4 |
| display_feedback | evt_d3 | 2 | listedUnder^-1 eventDate eventType^-1 eventDate id | Ans(Y) <- listedUnder(U, A1) & eventDate(U, Y) & eventType(V, A2) & eventDate(V, Y) | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | **no** | 4 |
| display_feedback | bib_d3 | 0 | id listedUnder^-1 inJournal^-1 id publicationYear | Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y) | **no** | 3 |
| display_feedback | bib_d3 | 1 | id listedUnder^-1 id inJournal^-1 publicationYear | Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y) | **no** | 3 |
| display_feedback | bib_d3 | 2 | listedUnder^-1 id id inJournal^-1 publicationYear | Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y) | **no** | 3 |

## 6. Training (F3b) and the initial identity weight

| condition | task | seed | kept start | kept head plain BCE | gold program crisp BCE | gold lower than kept? | initial identity weight mean / median (25 steps per slot) | s |
|---|---|---|---|---|---|---|---|---|
| native | arm_d3 | 0 | 4023 | 0.016122 | 0.018150 | no | 0.291 / 0.242 | 510 |
| native | arm_d3 | 1 | 4108 | 0.016116 | 0.018150 | no | 0.279 / 0.223 | 502 |
| native | arm_d3 | 2 | 4231 | 0.016113 | 0.018150 | no | 0.278 / 0.240 | 506 |
| native | evt_d3 | 0 | 4007 | 0.018242 | 0.018150 | yes | 0.291 / 0.242 | 502 |
| native | evt_d3 | 1 | 4104 | 0.018230 | 0.018150 | yes | 0.279 / 0.223 | 511 |
| native | evt_d3 | 2 | 4201 | 0.018233 | 0.018150 | yes | 0.278 / 0.240 | 494 |
| native | bib_d3 | 0 | 4027 | 0.018132 | 0.018100 | yes | 0.291 / 0.242 | 501 |
| native | bib_d3 | 1 | 4131 | 0.018129 | 0.018100 | yes | 0.279 / 0.223 | 510 |
| native | bib_d3 | 2 | 4214 | 0.018131 | 0.018100 | yes | 0.278 / 0.240 | 513 |
| display_feedback | arm_d3 | 0 | 4023 | 0.016122 | 0.018150 | no | 0.291 / 0.242 | 1206 |
| display_feedback | arm_d3 | 1 | 4108 | 0.016116 | 0.018150 | no | 0.279 / 0.223 | 1119 |
| display_feedback | arm_d3 | 2 | 4231 | 0.016113 | 0.018150 | no | 0.278 / 0.240 | 1109 |
| display_feedback | evt_d3 | 0 | 4007 | 0.018242 | 0.018150 | yes | 0.291 / 0.242 | 1222 |
| display_feedback | evt_d3 | 1 | 4104 | 0.018230 | 0.018150 | yes | 0.279 / 0.223 | 1204 |
| display_feedback | evt_d3 | 2 | 4201 | 0.018233 | 0.018150 | yes | 0.278 / 0.240 | 1251 |
| display_feedback | bib_d3 | 0 | 4027 | 0.018132 | 0.018100 | yes | 0.291 / 0.242 | 1059 |
| display_feedback | bib_d3 | 1 | 4131 | 0.018129 | 0.018100 | yes | 0.279 / 0.223 | 1063 |
| display_feedback | bib_d3 | 2 | 4214 | 0.018131 | 0.018100 | yes | 0.278 / 0.240 | 1028 |

## 7. Controls (A6), on the same held-out questions

Layout heuristic (bibliography questions only, as declared in B1.7 (a)); GCN sum (primary) and mean (secondary), source-calibrated thresholds as the head; the head's categorical readout (argmax with ties) with its ceiling (nonempty questions).

| condition | seed | panel set | n | Boolean export | head (threshold) | layout heuristic (bib) | GCN sum | GCN mean | categorical (ceiling) |
|---|---|---|---|---|---|---|---|---|---|
| native | 0 | all | 1425 | 1407 | 1407 | 862/880 | 950 | 1168 | 1036 (1163) |
| native | 0 | bib all | 880 | 862 | 862 | 862/880 | 413 | 631 | 564 (644) |
| native | 0 | 5.1 native | 240 | 240 | 240 | 80/80 | 222 | 231 | 213 (233) |
| native | 0 | 5.1 edits | 865 | 865 | 865 | 480/480 | 704 | 777 | 657 (736) |
| native | 0 | 5.2 pairs | 320 | 302 | 302 | 302/320 | 24 | 160 | 166 (194) |
| native | 1 | all | 1425 | 1407 | 1407 | 862/880 | 1078 | 1167 | 1036 (1163) |
| native | 1 | bib all | 880 | 862 | 862 | 862/880 | 544 | 630 | 564 (644) |
| native | 1 | 5.1 native | 240 | 240 | 240 | 80/80 | 228 | 231 | 213 (233) |
| native | 1 | 5.1 edits | 865 | 865 | 865 | 480/480 | 731 | 784 | 657 (736) |
| native | 1 | 5.2 pairs | 320 | 302 | 302 | 302/320 | 119 | 152 | 166 (194) |
| native | 2 | all | 1425 | 1407 | 1407 | 862/880 | 1003 | 1150 | 1036 (1163) |
| native | 2 | bib all | 880 | 862 | 862 | 862/880 | 469 | 616 | 564 (644) |
| native | 2 | 5.1 native | 240 | 240 | 240 | 80/80 | 224 | 229 | 213 (233) |
| native | 2 | 5.1 edits | 865 | 865 | 865 | 480/480 | 726 | 773 | 657 (736) |
| native | 2 | 5.2 pairs | 320 | 302 | 302 | 302/320 | 53 | 148 | 166 (194) |
| display_feedback | 0 | all | 1425 | 1407 | 1407 | 862/880 | 747 | 1190 | 1036 (1163) |
| display_feedback | 0 | bib all | 880 | 862 | 862 | 862/880 | 210 | 653 | 564 (644) |
| display_feedback | 0 | 5.1 native | 240 | 240 | 240 | 80/80 | 171 | 232 | 213 (233) |
| display_feedback | 0 | 5.1 edits | 865 | 865 | 865 | 480/480 | 509 | 788 | 657 (736) |
| display_feedback | 0 | 5.2 pairs | 320 | 302 | 302 | 302/320 | 67 | 170 | 166 (194) |
| display_feedback | 1 | all | 1425 | 1407 | 1407 | 862/880 | 1018 | 1163 | 1036 (1163) |
| display_feedback | 1 | bib all | 880 | 862 | 862 | 862/880 | 481 | 626 | 564 (644) |
| display_feedback | 1 | 5.1 native | 240 | 240 | 240 | 80/80 | 230 | 232 | 213 (233) |
| display_feedback | 1 | 5.1 edits | 865 | 865 | 865 | 480/480 | 757 | 783 | 657 (736) |
| display_feedback | 1 | 5.2 pairs | 320 | 302 | 302 | 302/320 | 31 | 148 | 166 (194) |
| display_feedback | 2 | all | 1425 | 1407 | 1407 | 862/880 | 969 | 1132 | 1036 (1163) |
| display_feedback | 2 | bib all | 880 | 862 | 862 | 862/880 | 435 | 595 | 564 (644) |
| display_feedback | 2 | 5.1 native | 240 | 240 | 240 | 80/80 | 224 | 230 | 213 (233) |
| display_feedback | 2 | 5.1 edits | 865 | 865 | 865 | 480/480 | 716 | 762 | 657 (736) |
| display_feedback | 2 | 5.2 pairs | 320 | 302 | 302 | 302/320 | 29 | 140 | 166 (194) |

## 8. Can ids, layout or candidate sets answer without the citation facts? (U1)

| task | type-valid programs | exact on training | of which use no semantic relation | clauses exact on training | best display-only program (train / held-out exact) | all-candidates readout exact (held-out) | single-candidate questions |
|---|---|---|---|---|---|---|---|
| arm_d3 | 15 | 10 | 0 | Ans(Y) <- armOf(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y); Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y); Ans(Y) <- listedUnder(U, A1) & receives(U, Y) & armName(V, A2) & receives(V, Y); Ans(Y) <- listedUnder(W, A1) & armName(W, A2) & receives(W, Y) | None (-1/160, -1/305) | 33/305 | 38 |
| evt_d3 | 15 | 10 | 0 | Ans(Y) <- hasEvent(A1, U) & eventDate(U, Y) & eventType(V, A2) & eventDate(V, Y); Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y); Ans(Y) <- listedUnder(U, A1) & eventDate(U, Y) & eventType(V, A2) & eventDate(V, Y); Ans(Y) <- listedUnder(W, A1) & eventType(W, A2) & eventDate(W, Y) | None (-1/160, -1/240) | 0/240 | 0 |
| bib_d3 | 15 | 8 | 0 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & publicationYear(W, Y); Ans(Y) <- listedUnder(W, A1) & inJournal(W, A2) & publicationYear(W, Y) | None (-1/160, -1/880) | 0/880 | 0 |

Ids are opaque and drawn per family (L4); neither the head nor the GCN sees an id string (the head sees relations only, the GCN sees anchors and types). Programs exact on training and their held-out scores are in u1.json.

