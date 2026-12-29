# tlt P1b results (all figures measured by run_all.py)

F3 setting: S1 {"anneal": false, "entropy": 0.0, "init_std": 1.0, "noise": false}; held-out generator seed: tlt-p1b2-heldout-F3b-2026-12-29

## By seed (all held-out questions)

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| all | 0 | 2501 | 2501 (1.000) | 2501 (1.000) | 2501 (1.000) | 1869 / 1869 | 0.0179 |
| all | 1 | 2501 | 2501 (1.000) | 2501 (1.000) | 2501 (1.000) | 1869 / 1869 | 0.0180 |
| all | 2 | 2501 | 2501 (1.000) | 2501 (1.000) | 2501 (1.000) | 1869 / 1869 | 0.0179 |

Family-clustered 95% bootstrap intervals (2,000 resamples, seed 0):

- seed 0: export exact [1.0, 1.0], head exact [1.0, 1.0], agreement [1.0, 1.0]
- seed 1: export exact [1.0, 1.0], head exact [1.0, 1.0], agreement [1.0, 1.0]
- seed 2: export exact [1.0, 1.0], head exact [1.0, 1.0], agreement [1.0, 1.0]

## By depth (premises joined) and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| depth 1 | 0 | 305 | 305 (1.000) | 305 (1.000) | 305 (1.000) | 526 / 526 | 0.0149 |
| depth 1 | 1 | 305 | 305 (1.000) | 305 (1.000) | 305 (1.000) | 526 / 526 | 0.0157 |
| depth 1 | 2 | 305 | 305 (1.000) | 305 (1.000) | 305 (1.000) | 526 / 526 | 0.0149 |
| depth 2 | 0 | 900 | 900 (1.000) | 900 (1.000) | 900 (1.000) | 507 / 507 | 0.0182 |
| depth 2 | 1 | 900 | 900 (1.000) | 900 (1.000) | 900 (1.000) | 507 / 507 | 0.0182 |
| depth 2 | 2 | 900 | 900 (1.000) | 900 (1.000) | 900 (1.000) | 507 / 507 | 0.0182 |
| depth 3 | 0 | 1296 | 1296 (1.000) | 1296 (1.000) | 1296 (1.000) | 836 / 836 | 0.0182 |
| depth 3 | 1 | 1296 | 1296 (1.000) | 1296 (1.000) | 1296 (1.000) | 836 / 836 | 0.0181 |
| depth 3 | 2 | 1296 | 1296 (1.000) | 1296 (1.000) | 1296 (1.000) | 836 / 836 | 0.0181 |

## By gold answer count and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| empty | 0 | 1163 | 1163 (1.000) | 1163 (1.000) | 1163 (1.000) | 0 / 0 | 0.0181 |
| empty | 1 | 1163 | 1163 (1.000) | 1163 (1.000) | 1163 (1.000) | 0 / 0 | 0.0181 |
| empty | 2 | 1163 | 1163 (1.000) | 1163 (1.000) | 1163 (1.000) | 0 / 0 | 0.0181 |
| single | 0 | 976 | 976 (1.000) | 976 (1.000) | 976 (1.000) | 976 / 976 | 0.0182 |
| single | 1 | 976 | 976 (1.000) | 976 (1.000) | 976 (1.000) | 976 / 976 | 0.0182 |
| single | 2 | 976 | 976 (1.000) | 976 (1.000) | 976 (1.000) | 976 / 976 | 0.0182 |
| multiple | 0 | 362 | 362 (1.000) | 362 (1.000) | 362 (1.000) | 893 / 893 | 0.0156 |
| multiple | 1 | 362 | 362 (1.000) | 362 (1.000) | 362 (1.000) | 893 / 893 | 0.0164 |
| multiple | 2 | 362 | 362 (1.000) | 362 (1.000) | 362 (1.000) | 893 / 893 | 0.0156 |

## By task and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| arm_d1 | 0 | 161 | 161 (1.000) | 161 (1.000) | 161 (1.000) | 180 / 180 | 0.0165 |
| arm_d1 | 1 | 161 | 161 (1.000) | 161 (1.000) | 161 (1.000) | 180 / 180 | 0.0183 |
| arm_d1 | 2 | 161 | 161 (1.000) | 161 (1.000) | 161 (1.000) | 180 / 180 | 0.0165 |
| arm_d2 | 0 | 324 | 324 (1.000) | 324 (1.000) | 324 (1.000) | 161 / 161 | 0.0182 |
| arm_d2 | 1 | 324 | 324 (1.000) | 324 (1.000) | 324 (1.000) | 161 / 161 | 0.0182 |
| arm_d2 | 2 | 324 | 324 (1.000) | 324 (1.000) | 324 (1.000) | 161 / 161 | 0.0182 |
| arm_d3 | 0 | 324 | 324 (1.000) | 324 (1.000) | 324 (1.000) | 180 / 180 | 0.0182 |
| arm_d3 | 1 | 324 | 324 (1.000) | 324 (1.000) | 324 (1.000) | 180 / 180 | 0.0182 |
| arm_d3 | 2 | 324 | 324 (1.000) | 324 (1.000) | 324 (1.000) | 180 / 180 | 0.0182 |
| bib_d1 | 0 | 144 | 144 (1.000) | 144 (1.000) | 144 (1.000) | 346 / 346 | 0.0136 |
| bib_d1 | 1 | 144 | 144 (1.000) | 144 (1.000) | 144 (1.000) | 346 / 346 | 0.0137 |
| bib_d1 | 2 | 144 | 144 (1.000) | 144 (1.000) | 144 (1.000) | 346 / 346 | 0.0136 |
| bib_d2 | 0 | 576 | 576 (1.000) | 576 (1.000) | 576 (1.000) | 346 / 346 | 0.0182 |
| bib_d2 | 1 | 576 | 576 (1.000) | 576 (1.000) | 576 (1.000) | 346 / 346 | 0.0182 |
| bib_d2 | 2 | 576 | 576 (1.000) | 576 (1.000) | 576 (1.000) | 346 / 346 | 0.0182 |
| bib_d3 | 0 | 576 | 576 (1.000) | 576 (1.000) | 576 (1.000) | 326 / 326 | 0.0181 |
| bib_d3 | 1 | 576 | 576 (1.000) | 576 (1.000) | 576 (1.000) | 326 / 326 | 0.0181 |
| bib_d3 | 2 | 576 | 576 (1.000) | 576 (1.000) | 576 (1.000) | 326 / 326 | 0.0181 |
| evt_d3 | 0 | 396 | 396 (1.000) | 396 (1.000) | 396 (1.000) | 330 / 330 | 0.0182 |
| evt_d3 | 1 | 396 | 396 (1.000) | 396 (1.000) | 396 (1.000) | 330 / 330 | 0.0182 |
| evt_d3 | 2 | 396 | 396 (1.000) | 396 (1.000) | 396 (1.000) | 330 / 330 | 0.0182 |

## Exported programs and thresholds

| task | gold rule | seed | selected init | exported program | tau |
|---|---|---|---|---|---|
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 0 | 4020 | Ans(Y) <- receives(A1, U) & receives(A2, U) & receives(A2, Y) | 0.4950 |
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 1 | 4121 | Ans(Y) <- receives(A2, Y) | 0.4979 |
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 2 | 4231 | Ans(Y) <- receives(A1, U) & receives(A2, U) & receives(A2, Y) | 0.4952 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 0 | 4008 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 0.4974 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 1 | 4113 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 0.4978 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 2 | 4202 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 0.4976 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 0 | 4008 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4974 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 1 | 4124 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4975 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 2 | 4202 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4975 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 0 | 4003 | Ans(Y) <- cites(A2, V) & cites(A1, V) & cites(A1, Y) | 0.4742 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 1 | 4101 | Ans(Y) <- cites(A1, U) & cites(A2, U) & cites(A2, Y) | 0.4680 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 2 | 4221 | Ans(Y) <- cites(A1, U) & cites(A2, U) & cites(A2, Y) | 0.4723 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 0 | 4004 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 0.4974 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 1 | 4104 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 0.4973 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 2 | 4226 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 0.4970 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 0 | 4004 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4974 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 1 | 4108 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4973 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 2 | 4225 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4968 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 0 | 4031 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4980 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 1 | 4114 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4975 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 2 | 4210 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4975 |

## Near-miss rules: questions that tell them from the gold rule

| task | near-miss rule | held-out questions | held-out questions where it differs | training questions where it differs |
|---|---|---|---|---|
| arm_d1 | trial-level: regimens of any arm of A's trial | 161 | 113 | 259 |
| arm_d2 | drop T: arms with name N in any trial | 324 | 242 | 531 |
| arm_d2 | drop N: every arm of T | 324 | 296 | 674 |
| arm_d2 | layout: T's first-shown arm | 324 | 249 | 564 |
| arm_d3 | split witness: T has an arm named N; regimens of any arm of T | 324 | 102 | 236 |
| arm_d3 | drop T: regimens of any arm named N | 324 | 199 | 440 |
| arm_d3 | layout: regimens of T's first-shown arm | 324 | 218 | 466 |
| bib_d1 | layout: refs printed under P | 144 | 57 | 76 |
| bib_d1 | layout: P's first-printed ref only | 144 | 89 | 142 |
| bib_d2 | layout: printed under P, in J | 576 | 69 | 94 |
| bib_d2 | drop P: any ref in J | 576 | 403 | 701 |
| bib_d2 | drop J: every ref P cites | 576 | 469 | 723 |
| bib_d2 | first-printed ref of P, if in J | 576 | 168 | 295 |
| bib_d3 | split witness (Eq. 3): P cites some ref in J; years of any ref P cites | 576 | 175 | 318 |
| bib_d3 | layout: refs printed under P | 576 | 63 | 85 |
| bib_d3 | drop P: years of any ref in J | 576 | 381 | 650 |
| bib_d3 | drop J: years of every ref P cites | 576 | 440 | 694 |
| evt_d3 | split witness: M has an event of type K; dates of any event of M | 396 | 262 | 458 |
| evt_d3 | drop M: dates of any event of type K | 396 | 380 | 680 |
| evt_d3 | layout: date of M's first-printed event | 396 | 258 | 469 |

## Every type-valid Eq. 12 program (exhaustive)

| task | programs | exact on all held-out | those programs (the gold rule and variants equal to it on these graphs) | other programs: fewest / median held-out questions wrong | equally fitting on training | all of them exact on held-out | nu |
|---|---|---|---|---|---|---|---|
| arm_d1 | 54 | 11 | Ans(Y) <- armName(A1, U) & armName(A2, U) & receives(A2, Y); Ans(Y) <- armName(A2, V) & armName(A1, V) & receives(A1, Y); Ans(Y) <- armOf(A1, U) & armOf(A2, U) & receives(A2, Y); Ans(Y) <- armOf(A2, V) & armOf(A1, V) & receives(A1, Y); Ans(Y) <- receives(A1, U) & receives(A2, U) & receives(A2, Y); Ans(Y) <- receives(A1, Y) & receives(A2, Y); Ans(Y) <- receives(A2, V) & receives(A1, V) & receives(A1, Y); Ans(Y) <- receives(A2, Y) | 10 / 63 | 11 | True | 0.000 |
| arm_d2 | 35 | 4 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 80 / 109 | 4 | True | 0.000 |
| arm_d3 | 11 | 4 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 63 / 63 | 4 | True | 0.000 |
| bib_d1 | 355 | 13 | Ans(Y) <- cites(A1, U) & cites(A2, U) & cites(A2, Y); Ans(Y) <- cites(A1, U) & listedFirst(A2, U) & cites(A2, Y); Ans(Y) <- cites(A1, Y) & cites(A2, Y); Ans(Y) <- cites(A2, V) & cites(A1, V) & cites(A1, Y); Ans(Y) <- cites(A2, V) & listedFirst(A1, V) & cites(A1, Y); Ans(Y) <- cites(A2, Y); Ans(Y) <- listedFirst(A1, U) & cites(A2, U) & cites(A2, Y); Ans(Y) <- listedFirst(A1, U) & listedFirst(A2, U) & cites(A2, Y); Ans(Y) <- listedFirst(A2, V) & cites(A1, V) & cites(A1, Y); Ans(Y) <- listedFirst(A2, V) & listedFirst(A1, V) & cites(A1, Y) | 13 / 61.0 | 13 | True | 0.000 |
| bib_d2 | 112 | 4 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 69 / 215.5 | 4 | True | 0.000 |
| bib_d3 | 16 | 4 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 63 / 161.0 | 4 | True | 0.000 |
| evt_d3 | 11 | 4 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 158 / 185 | 4 | True | 0.000 |

## Gate (protocol A3) per seed

- seed 0: export exact on every held-out question: True; export/head agreement 1.0000; pass: True
- seed 1: export exact on every held-out question: True; export/head agreement 1.0000; pass: True
- seed 2: export exact on every held-out question: True; export/head agreement 1.0000; pass: True

## Original held-out graphs (ALREADY SEEN; not used for the gate)

original held-out panel (generator seed tlt-p1b-constructed-2026-12-29): ALREADY SEEN before F3a; not used for Gate 1.

## Already-seen held-out graphs, by seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| seen: all | 0 | 2343 | 2343 (1.000) | 2343 (1.000) | 2343 (1.000) | 1691 / 1691 | 0.0179 |
| seen: all | 1 | 2343 | 2343 (1.000) | 2343 (1.000) | 2343 (1.000) | 1691 / 1691 | 0.0180 |
| seen: all | 2 | 2343 | 2343 (1.000) | 2343 (1.000) | 2343 (1.000) | 1691 / 1691 | 0.0179 |

## Already-seen held-out graphs, by task and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| seen: arm_d1 | 0 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 195 / 195 | 0.0162 |
| seen: arm_d1 | 1 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 195 / 195 | 0.0183 |
| seen: arm_d1 | 2 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 195 / 195 | 0.0162 |
| seen: arm_d2 | 0 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 171 / 171 | 0.0182 |
| seen: arm_d2 | 1 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 171 / 171 | 0.0182 |
| seen: arm_d2 | 2 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 171 / 171 | 0.0182 |
| seen: arm_d3 | 0 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| seen: arm_d3 | 1 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| seen: arm_d3 | 2 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| seen: bib_d1 | 0 | 124 | 124 (1.000) | 124 (1.000) | 124 (1.000) | 293 / 293 | 0.0133 |
| seen: bib_d1 | 1 | 124 | 124 (1.000) | 124 (1.000) | 124 (1.000) | 293 / 293 | 0.0133 |
| seen: bib_d1 | 2 | 124 | 124 (1.000) | 124 (1.000) | 124 (1.000) | 293 / 293 | 0.0133 |
| seen: bib_d2 | 0 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 293 / 293 | 0.0182 |
| seen: bib_d2 | 1 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 293 / 293 | 0.0182 |
| seen: bib_d2 | 2 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 293 / 293 | 0.0182 |
| seen: bib_d3 | 0 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| seen: bib_d3 | 1 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| seen: bib_d3 | 2 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| seen: evt_d3 | 0 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |
| seen: evt_d3 | 1 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |
| seen: evt_d3 | 2 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |

## Leak and ledger checks

- L2: {"crossing": 0, "family_records": 1347}
- L1: {"heldout_ids": 4189, "shared": 0, "train_ids": 4074}
- L4_ids: {"ids": 7897, "inputs_scanned": 0}
- L3: {"files_read": 180}
- L4_train_inputs: {"ids": 0, "inputs_scanned": 180}
- L5: {"arm": {"hits": 477, "inside_band": true, "n": 942, "randomized": false, "share_first": 0.5064}, "bib": {"hits": 651, "inside_band": false, "n": 1021, "randomized": true, "share_first": 0.6376}, "evt": {"hits": 236, "inside_band": true, "n": 529, "randomized": false, "share_first": 0.4461}}
- L6: {"steps_checked": ["vocabulary", "labels_train", "layout_check", "train", "select", "calibrate", "freeze_threshold"]}
- A5: {"ok": true}
- L4_heldout_inputs: {"ids": 0, "inputs_scanned": 186}

Run: {"peak_rss_kib_children_max": 351312, "peak_rss_kib_self": 412716, "python": "3.10.12", "seconds": 814.8, "threads": 4, "torch": "2.12.1+cpu"}
