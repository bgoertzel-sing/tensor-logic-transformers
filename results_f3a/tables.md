# tlt P1b results (all figures measured by run_all.py)

F3 setting: S1 {"anneal": false, "entropy": 0.0, "init_std": 1.0, "noise": false}; held-out generator seed: tlt-p1b-heldout-F3a-2026-12-29

## By seed (all held-out questions)

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| all | 0 | 2523 | 2322 (0.920) | 2360 (0.935) | 2335 (0.925) | 2332 / 2332 | 0.0368 |
| all | 1 | 2523 | 2343 (0.929) | 2386 (0.946) | 2424 (0.961) | 1818 / 1818 | 0.0356 |
| all | 2 | 2523 | 2180 (0.864) | 2336 (0.926) | 2304 (0.913) | 1647 / 1647 | 0.0476 |

Family-clustered 95% bootstrap intervals (2,000 resamples, seed 0):

- seed 0: export exact [0.8978217821782178, 0.9425734024179621], head exact [0.9163621599675192, 0.9547123623011016], agreement [0.9038461538461539, 0.9474535165723524]
- seed 1: export exact [0.9080854309687262, 0.9493670886075949], head exact [0.9287608942781357, 0.9628114540721457], agreement [0.9475931677018633, 0.9733646690168429]
- seed 2: export exact [0.8468132687290346, 0.8825726141078838], head exact [0.9110863095238095, 0.9414109206855321], agreement [0.8973977695167287, 0.9283582089552239]

## By depth (premises joined) and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| depth 1 | 0 | 299 | 289 (0.967) | 283 (0.946) | 284 (0.950) | 477 / 477 | 0.0385 |
| depth 1 | 1 | 299 | 289 (0.967) | 294 (0.983) | 284 (0.950) | 477 / 477 | 0.0370 |
| depth 1 | 2 | 299 | 289 (0.967) | 294 (0.983) | 284 (0.950) | 477 / 477 | 0.0367 |
| depth 2 | 0 | 872 | 681 (0.781) | 725 (0.831) | 699 (0.802) | 1033 / 1033 | 0.0822 |
| depth 2 | 1 | 872 | 702 (0.805) | 740 (0.849) | 788 (0.904) | 519 / 519 | 0.0779 |
| depth 2 | 2 | 872 | 539 (0.618) | 690 (0.791) | 668 (0.766) | 348 / 348 | 0.1267 |
| depth 3 | 0 | 1352 | 1352 (1.000) | 1352 (1.000) | 1352 (1.000) | 822 / 822 | 0.0182 |
| depth 3 | 1 | 1352 | 1352 (1.000) | 1352 (1.000) | 1352 (1.000) | 822 / 822 | 0.0182 |
| depth 3 | 2 | 1352 | 1352 (1.000) | 1352 (1.000) | 1352 (1.000) | 822 / 822 | 0.0182 |

## By gold answer count and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| empty | 0 | 1219 | 1205 (0.989) | 1219 (1.000) | 1205 (0.989) | 58 / 58 | 0.0184 |
| empty | 1 | 1219 | 1219 (1.000) | 1219 (1.000) | 1219 (1.000) | 0 / 0 | 0.0183 |
| empty | 2 | 1219 | 1219 (1.000) | 1219 (1.000) | 1219 (1.000) | 0 / 0 | 0.0183 |
| single | 0 | 980 | 844 (0.861) | 875 (0.893) | 840 (0.857) | 1363 / 1363 | 0.0640 |
| single | 1 | 980 | 851 (0.868) | 894 (0.912) | 919 (0.938) | 986 / 986 | 0.0638 |
| single | 2 | 980 | 696 (0.710) | 849 (0.866) | 809 (0.826) | 831 / 831 | 0.1024 |
| multiple | 0 | 324 | 273 (0.843) | 266 (0.821) | 290 (0.895) | 911 / 911 | 0.0494 |
| multiple | 1 | 324 | 273 (0.843) | 273 (0.843) | 286 (0.883) | 832 / 832 | 0.0430 |
| multiple | 2 | 324 | 265 (0.818) | 268 (0.827) | 276 (0.852) | 816 / 816 | 0.0473 |

## By task and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| arm_d1 | 0 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 203 / 203 | 0.0183 |
| arm_d1 | 1 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 203 / 203 | 0.0183 |
| arm_d1 | 2 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 203 / 203 | 0.0183 |
| arm_d2 | 0 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 171 / 171 | 0.0182 |
| arm_d2 | 1 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 171 / 171 | 0.0182 |
| arm_d2 | 2 | 360 | 197 (0.547) | 309 (0.858) | 242 (0.672) | 0 / 0 | 0.1190 |
| arm_d3 | 0 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 203 / 203 | 0.0182 |
| arm_d3 | 1 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 203 / 203 | 0.0182 |
| arm_d3 | 2 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 203 / 203 | 0.0182 |
| bib_d1 | 0 | 128 | 118 (0.922) | 112 (0.875) | 113 (0.883) | 274 / 274 | 0.0576 |
| bib_d1 | 1 | 128 | 118 (0.922) | 123 (0.961) | 113 (0.883) | 274 / 274 | 0.0546 |
| bib_d1 | 2 | 128 | 118 (0.922) | 123 (0.961) | 113 (0.883) | 274 / 274 | 0.0540 |
| bib_d2 | 0 | 512 | 321 (0.627) | 365 (0.713) | 339 (0.662) | 862 / 862 | 0.1422 |
| bib_d2 | 1 | 512 | 342 (0.668) | 380 (0.742) | 428 (0.836) | 348 / 348 | 0.1338 |
| bib_d2 | 2 | 512 | 342 (0.668) | 381 (0.744) | 426 (0.832) | 348 / 348 | 0.1340 |
| bib_d3 | 0 | 512 | 512 (1.000) | 512 (1.000) | 512 (1.000) | 264 / 264 | 0.0181 |
| bib_d3 | 1 | 512 | 512 (1.000) | 512 (1.000) | 512 (1.000) | 264 / 264 | 0.0181 |
| bib_d3 | 2 | 512 | 512 (1.000) | 512 (1.000) | 512 (1.000) | 264 / 264 | 0.0181 |
| evt_d3 | 0 | 480 | 480 (1.000) | 480 (1.000) | 480 (1.000) | 355 / 355 | 0.0182 |
| evt_d3 | 1 | 480 | 480 (1.000) | 480 (1.000) | 480 (1.000) | 355 / 355 | 0.0182 |
| evt_d3 | 2 | 480 | 480 (1.000) | 480 (1.000) | 480 (1.000) | 355 / 355 | 0.0182 |

## Exported programs and thresholds

| task | gold rule | seed | selected init | exported program | tau |
|---|---|---|---|---|---|
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 0 | 1 | Ans(Y) <- armOf(A1, U) & armOf(A2, U) & receives(A2, Y) | 0.4973 |
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 1 | 10 | Ans(Y) <- receives(A1, Y) & receives(A2, Y) | 0.4979 |
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 2 | 22 | Ans(Y) <- armOf(A2, V) & armOf(A1, V) & receives(A1, Y) | 0.4974 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 0 | 2 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 0.4972 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 1 | 10 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 0.4977 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 2 | 22 | Ans(Y) <- armOf(U, A1) & armName(U, W) & armName(V, A2) & armOf(V, W) & armOf(Y, W) | 0.3917 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 0 | 2 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4975 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 1 | 11 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4973 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 2 | 21 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4976 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 0 | 2 | Ans(Y) <- listedUnder(U, A1) & listedUnder(U, W) & cites(A2, V) & cites(W, V) & cites(W, Y) | 0.1313 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 1 | 10 | Ans(Y) <- listedFirst(A1, U) & cites(W, U) & listedUnder(V, A2) & listedUnder(V, W) & cites(W, Y) | 0.1993 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 2 | 22 | Ans(Y) <- listedFirst(A1, U) & cites(W, U) & listedUnder(V, A2) & listedUnder(V, W) & cites(W, Y) | 0.2090 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 0 | 1 | Ans(Y) <- cites(A1, U) & listedFirst(W, U) & inJournal(V, A2) & cites(W, V) & cites(W, Y) | 0.3559 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 1 | 11 | Ans(Y) <- cites(A1, U) & listedFirst(W, U) & inJournal(V, A2) & listedFirst(W, V) & cites(W, Y) | 0.3287 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 2 | 20 | Ans(Y) <- cites(A1, U) & listedFirst(W, U) & inJournal(V, A2) & listedFirst(W, V) & cites(W, Y) | 0.3309 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 0 | 0 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4974 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 1 | 11 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4974 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 2 | 22 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4976 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 0 | 2 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4977 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 1 | 10 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4978 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 2 | 21 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4974 |

## Near-miss rules: questions that tell them from the gold rule

| task | near-miss rule | held-out questions | held-out questions where it differs | training questions where it differs |
|---|---|---|---|---|
| arm_d1 | trial-level: regimens of any arm of A's trial | 171 | 113 | 259 |
| arm_d2 | drop T: arms with name N in any trial | 360 | 249 | 531 |
| arm_d2 | drop N: every arm of T | 360 | 327 | 674 |
| arm_d2 | layout: T's first-shown arm | 360 | 278 | 564 |
| arm_d3 | split witness: T has an arm named N; regimens of any arm of T | 360 | 103 | 236 |
| arm_d3 | drop T: regimens of any arm named N | 360 | 217 | 440 |
| arm_d3 | layout: regimens of T's first-shown arm | 360 | 233 | 466 |
| bib_d1 | layout: refs printed under P | 128 | 38 | 76 |
| bib_d1 | layout: P's first-printed ref only | 128 | 66 | 142 |
| bib_d2 | layout: printed under P, in J | 512 | 45 | 94 |
| bib_d2 | drop P: any ref in J | 512 | 374 | 701 |
| bib_d2 | drop J: every ref P cites | 512 | 377 | 723 |
| bib_d2 | first-printed ref of P, if in J | 512 | 145 | 295 |
| bib_d3 | split witness (Eq. 3): P cites some ref in J; years of any ref P cites | 512 | 162 | 318 |
| bib_d3 | layout: refs printed under P | 512 | 38 | 85 |
| bib_d3 | drop P: years of any ref in J | 512 | 355 | 650 |
| bib_d3 | drop J: years of every ref P cites | 512 | 366 | 694 |
| evt_d3 | split witness: M has an event of type K; dates of any event of M | 480 | 259 | 458 |
| evt_d3 | drop M: dates of any event of type K | 480 | 447 | 680 |
| evt_d3 | layout: date of M's first-printed event | 480 | 320 | 469 |

## Every type-valid Eq. 12 program (exhaustive)

| task | programs | exact on all held-out | those programs (the gold rule and variants equal to it on these graphs) | other programs: fewest / median held-out questions wrong | equally fitting on training | all of them exact on held-out | nu |
|---|---|---|---|---|---|---|---|
| arm_d1 | 54 | 11 | Ans(Y) <- armName(A1, U) & armName(A2, U) & receives(A2, Y); Ans(Y) <- armName(A2, V) & armName(A1, V) & receives(A1, Y); Ans(Y) <- armOf(A1, U) & armOf(A2, U) & receives(A2, Y); Ans(Y) <- armOf(A2, V) & armOf(A1, V) & receives(A1, Y); Ans(Y) <- receives(A1, U) & receives(A2, U) & receives(A2, Y); Ans(Y) <- receives(A1, Y) & receives(A2, Y); Ans(Y) <- receives(A2, V) & receives(A1, V) & receives(A1, Y); Ans(Y) <- receives(A2, Y) | 10 / 69 | 11 | True | 0.000 |
| arm_d2 | 35 | 4 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 81 / 118 | 4 | True | 0.000 |
| arm_d3 | 11 | 4 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 69 / 69 | 4 | True | 0.000 |
| bib_d1 | 355 | 13 | Ans(Y) <- cites(A1, U) & cites(A2, U) & cites(A2, Y); Ans(Y) <- cites(A1, U) & listedFirst(A2, U) & cites(A2, Y); Ans(Y) <- cites(A1, Y) & cites(A2, Y); Ans(Y) <- cites(A2, V) & cites(A1, V) & cites(A1, Y); Ans(Y) <- cites(A2, V) & listedFirst(A1, V) & cites(A1, Y); Ans(Y) <- cites(A2, Y); Ans(Y) <- listedFirst(A1, U) & cites(A2, U) & cites(A2, Y); Ans(Y) <- listedFirst(A1, U) & listedFirst(A2, U) & cites(A2, Y); Ans(Y) <- listedFirst(A2, V) & cites(A1, V) & cites(A1, Y); Ans(Y) <- listedFirst(A2, V) & listedFirst(A1, V) & cites(A1, Y) | 6 / 39.0 | 13 | True | 0.000 |
| bib_d2 | 112 | 4 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 45 / 184.0 | 4 | True | 0.000 |
| bib_d3 | 16 | 4 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 38 / 139.0 | 4 | True | 0.000 |
| evt_d3 | 11 | 4 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 162 / 190 | 4 | True | 0.000 |

## Gate (protocol A3) per seed

- seed 0: export exact on every held-out question: False; export/head agreement 0.9255; pass: False
- seed 1: export exact on every held-out question: False; export/head agreement 0.9608; pass: False
- seed 2: export exact on every held-out question: False; export/head agreement 0.9132; pass: False

## Original held-out graphs (ALREADY SEEN; not used for the gate)

original held-out panel (generator seed tlt-p1b-constructed-2026-12-29): ALREADY SEEN before F3a; not used for Gate 1.

## Already-seen held-out graphs, by seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| seen: all | 0 | 2343 | 2136 (0.912) | 2185 (0.933) | 2148 (0.917) | 2306 / 2306 | 0.0377 |
| seen: all | 1 | 2343 | 2162 (0.923) | 2210 (0.943) | 2225 (0.950) | 1787 / 1787 | 0.0348 |
| seen: all | 2 | 2343 | 2002 (0.854) | 2166 (0.924) | 2100 (0.896) | 1616 / 1616 | 0.0473 |

## Already-seen held-out graphs, by task and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| seen: arm_d1 | 0 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 195 / 195 | 0.0182 |
| seen: arm_d1 | 1 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 195 / 195 | 0.0183 |
| seen: arm_d1 | 2 | 171 | 171 (1.000) | 171 (1.000) | 171 (1.000) | 195 / 195 | 0.0183 |
| seen: arm_d2 | 0 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 171 / 171 | 0.0182 |
| seen: arm_d2 | 1 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 171 / 171 | 0.0182 |
| seen: arm_d2 | 2 | 348 | 188 (0.540) | 304 (0.874) | 223 (0.641) | 0 / 0 | 0.1150 |
| seen: arm_d3 | 0 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| seen: arm_d3 | 1 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| seen: arm_d3 | 2 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| seen: bib_d1 | 0 | 124 | 119 (0.960) | 107 (0.863) | 108 (0.871) | 288 / 288 | 0.0317 |
| seen: bib_d1 | 1 | 124 | 119 (0.960) | 117 (0.944) | 114 (0.919) | 288 / 288 | 0.0316 |
| seen: bib_d1 | 2 | 124 | 119 (0.960) | 117 (0.944) | 114 (0.919) | 288 / 288 | 0.0315 |
| seen: bib_d2 | 0 | 496 | 294 (0.593) | 355 (0.716) | 317 (0.639) | 913 / 913 | 0.1423 |
| seen: bib_d2 | 1 | 496 | 320 (0.645) | 370 (0.746) | 388 (0.782) | 394 / 394 | 0.1234 |
| seen: bib_d2 | 2 | 496 | 320 (0.645) | 370 (0.746) | 388 (0.782) | 394 / 394 | 0.1235 |
| seen: bib_d3 | 0 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| seen: bib_d3 | 1 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| seen: bib_d3 | 2 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| seen: evt_d3 | 0 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |
| seen: evt_d3 | 1 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |
| seen: evt_d3 | 2 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |

## Leak and ledger checks

- L2: {"crossing": 0, "family_records": 1368}
- L1: {"heldout_ids": 4279, "shared": 0, "train_ids": 4074}
- L4_ids: {"ids": 7981, "inputs_scanned": 0}
- L3: {"files_read": 180}
- L4_train_inputs: {"ids": 0, "inputs_scanned": 180}
- L5: {"arm": {"hits": 477, "inside_band": true, "n": 942, "randomized": false, "share_first": 0.5064}, "bib": {"hits": 651, "inside_band": false, "n": 1021, "randomized": true, "share_first": 0.6376}, "evt": {"hits": 236, "inside_band": true, "n": 529, "randomized": false, "share_first": 0.4461}}
- L6: {"steps_checked": ["vocabulary", "labels_train", "layout_check", "train", "select", "calibrate", "freeze_threshold"]}
- A5: {"ok": true}
- L4_heldout_inputs: {"ids": 0, "inputs_scanned": 192}

Run: {"peak_rss_kib_children_max": 342856, "peak_rss_kib_self": 401232, "python": "3.10.12", "seconds": 1476.7, "threads": 4, "torch": "2.12.1+cpu"}
