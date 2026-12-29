# tlt P1b results (all figures measured by run_all.py)

## By seed (all held-out questions)

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| all | 0 | 2343 | 2062 (0.880) | 2185 (0.933) | 2129 (0.909) | 1728 / 1728 | 0.0531 |
| all | 1 | 2343 | 1956 (0.835) | 2151 (0.918) | 2048 (0.874) | 1853 / 1853 | 0.0705 |
| all | 2 | 2343 | 1956 (0.835) | 2152 (0.918) | 2049 (0.875) | 1853 / 1853 | 0.0705 |

Family-clustered 95% bootstrap intervals (2,000 resamples, seed 0):

- seed 0: export exact [0.8636557307200682, 0.8951501154734411], head exact [0.9164388910581804, 0.9480122324159022], agreement [0.8946004319654428, 0.9222988505747126]
- seed 1: export exact [0.8098765432098766, 0.8604651162790697], head exact [0.8954302181967888, 0.9400590966652596], agreement [0.8560575769692124, 0.8916631400761743]
- seed 2: export exact [0.8098765432098766, 0.8604651162790697], head exact [0.8958419102511321, 0.9403732362312244], agreement [0.8564574170331867, 0.8922180607573866]

## By depth (premises joined) and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| depth 1 | 0 | 295 | 268 (0.908) | 270 (0.915) | 284 (0.963) | 505 / 505 | 0.0427 |
| depth 1 | 1 | 295 | 268 (0.908) | 270 (0.915) | 284 (0.963) | 505 / 505 | 0.0427 |
| depth 1 | 2 | 295 | 268 (0.908) | 271 (0.919) | 285 (0.966) | 505 / 505 | 0.0427 |
| depth 2 | 0 | 844 | 590 (0.699) | 711 (0.842) | 641 (0.759) | 484 / 484 | 0.1316 |
| depth 2 | 1 | 844 | 590 (0.699) | 711 (0.842) | 641 (0.759) | 484 / 484 | 0.1316 |
| depth 2 | 2 | 844 | 590 (0.699) | 711 (0.842) | 641 (0.759) | 484 / 484 | 0.1316 |
| depth 3 | 0 | 1204 | 1204 (1.000) | 1204 (1.000) | 1204 (1.000) | 739 / 739 | 0.0181 |
| depth 3 | 1 | 1204 | 1098 (0.912) | 1170 (0.972) | 1123 (0.933) | 864 / 864 | 0.0573 |
| depth 3 | 2 | 1204 | 1098 (0.912) | 1170 (0.972) | 1123 (0.933) | 864 / 864 | 0.0573 |

## By gold answer count and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| empty | 0 | 1149 | 1149 (1.000) | 1145 (0.997) | 1145 (0.997) | 0 / 0 | 0.0191 |
| empty | 1 | 1149 | 1086 (0.945) | 1122 (0.977) | 1096 (0.954) | 77 / 77 | 0.0280 |
| empty | 2 | 1149 | 1086 (0.945) | 1122 (0.977) | 1096 (0.954) | 77 / 77 | 0.0280 |
| single | 0 | 847 | 645 (0.762) | 771 (0.910) | 702 (0.829) | 963 / 963 | 0.0983 |
| single | 1 | 847 | 612 (0.723) | 763 (0.901) | 677 (0.799) | 999 / 999 | 0.1232 |
| single | 2 | 847 | 612 (0.723) | 763 (0.901) | 677 (0.799) | 999 / 999 | 0.1232 |
| multiple | 0 | 347 | 268 (0.772) | 269 (0.775) | 282 (0.813) | 765 / 765 | 0.0838 |
| multiple | 1 | 347 | 258 (0.744) | 266 (0.767) | 275 (0.793) | 777 / 777 | 0.1264 |
| multiple | 2 | 347 | 258 (0.744) | 267 (0.769) | 276 (0.795) | 777 / 777 | 0.1264 |

## By task and seed

| group | seed | questions | export exact | head exact | export = head | witnesses valid | log loss (family-weighted) |
|---|---|---|---|---|---|---|---|
| arm_d1 | 0 | 171 | 149 (0.871) | 151 (0.883) | 169 (0.988) | 217 / 217 | 0.0540 |
| arm_d1 | 1 | 171 | 149 (0.871) | 151 (0.883) | 169 (0.988) | 217 / 217 | 0.0540 |
| arm_d1 | 2 | 171 | 149 (0.871) | 151 (0.883) | 169 (0.988) | 217 / 217 | 0.0540 |
| arm_d2 | 0 | 348 | 216 (0.621) | 344 (0.989) | 220 (0.632) | 349 / 349 | 0.1215 |
| arm_d2 | 1 | 348 | 216 (0.621) | 344 (0.989) | 220 (0.632) | 349 / 349 | 0.1215 |
| arm_d2 | 2 | 348 | 216 (0.621) | 344 (0.989) | 220 (0.632) | 349 / 349 | 0.1215 |
| arm_d3 | 0 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| arm_d3 | 1 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| arm_d3 | 2 | 348 | 348 (1.000) | 348 (1.000) | 348 (1.000) | 192 / 192 | 0.0182 |
| bib_d1 | 0 | 124 | 119 (0.960) | 119 (0.960) | 115 (0.927) | 288 / 288 | 0.0320 |
| bib_d1 | 1 | 124 | 119 (0.960) | 119 (0.960) | 115 (0.927) | 288 / 288 | 0.0320 |
| bib_d1 | 2 | 124 | 119 (0.960) | 120 (0.968) | 116 (0.935) | 288 / 288 | 0.0320 |
| bib_d2 | 0 | 496 | 374 (0.754) | 367 (0.740) | 421 (0.849) | 135 / 135 | 0.1411 |
| bib_d2 | 1 | 496 | 374 (0.754) | 367 (0.740) | 421 (0.849) | 135 / 135 | 0.1411 |
| bib_d2 | 2 | 496 | 374 (0.754) | 367 (0.740) | 421 (0.849) | 135 / 135 | 0.1411 |
| bib_d3 | 0 | 496 | 496 (1.000) | 496 (1.000) | 496 (1.000) | 275 / 275 | 0.0181 |
| bib_d3 | 1 | 496 | 390 (0.786) | 462 (0.931) | 415 (0.837) | 400 / 400 | 0.1318 |
| bib_d3 | 2 | 496 | 390 (0.786) | 462 (0.931) | 415 (0.837) | 400 / 400 | 0.1318 |
| evt_d3 | 0 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |
| evt_d3 | 1 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |
| evt_d3 | 2 | 360 | 360 (1.000) | 360 (1.000) | 360 (1.000) | 272 / 272 | 0.0182 |

## Exported programs and thresholds

| task | gold rule | seed | selected init | exported program | tau |
|---|---|---|---|---|---|
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 0 | 0 | Ans(Y) <- receives(A1, U) & receives(W, U) & armOf(A2, V) & armOf(W, V) & receives(W, Y) | 0.5221 |
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 1 | 11 | Ans(Y) <- receives(A1, U) & receives(W, U) & armOf(A2, V) & armOf(W, V) & receives(W, Y) | 0.5221 |
| arm_d1 | Ans(X) <- receives(A, X)   [anchors a1 = a2 = A] | 2 | 20 | Ans(Y) <- armOf(A1, U) & armOf(W, U) & receives(A2, V) & receives(W, V) & receives(W, Y) | 0.5220 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 0 | 2 | Ans(Y) <- armOf(U, A1) & shownFirst(W, U) & armName(V, A2) & armOf(V, W) & armOf(Y, W) | 0.4332 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 1 | 11 | Ans(Y) <- armOf(U, A1) & shownFirst(W, U) & armName(V, A2) & armOf(V, W) & armOf(Y, W) | 0.4333 |
| arm_d2 | Ans(A) <- armOf(A, T) & armName(A, N) | 2 | 20 | Ans(Y) <- armOf(U, A1) & shownFirst(W, U) & armName(V, A2) & armOf(V, W) & armOf(Y, W) | 0.4331 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 0 | 0 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4980 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 1 | 10 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4980 |
| arm_d3 | Ans(X) <- armOf(A, T) & armName(A, N) & receives(A, X) | 2 | 21 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0.4980 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 0 | 2 | Ans(Y) <- listedUnder(U, A1) & listedUnder(U, W) & listedFirst(A2, V) & cites(W, V) & cites(W, Y) | 0.2018 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 1 | 12 | Ans(Y) <- listedUnder(U, A1) & listedUnder(U, W) & listedFirst(A2, V) & cites(W, V) & cites(W, Y) | 0.2006 |
| bib_d1 | Ans(R) <- cites(P, R)   [anchors a1 = a2 = P] | 2 | 22 | Ans(Y) <- listedFirst(A1, U) & cites(W, U) & listedUnder(V, A2) & listedUnder(V, W) & cites(W, Y) | 0.2031 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 0 | 2 | Ans(Y) <- cites(A1, U) & listedFirst(W, U) & inJournal(V, A2) & listedFirst(W, V) & listedFirst(W, Y) | 0.3598 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 1 | 10 | Ans(Y) <- cites(A1, U) & listedFirst(W, U) & inJournal(V, A2) & listedFirst(W, V) & listedFirst(W, Y) | 0.3598 |
| bib_d2 | Ans(R) <- cites(P, R) & inJournal(R, J) | 2 | 21 | Ans(Y) <- cites(A1, U) & listedFirst(W, U) & inJournal(V, A2) & listedFirst(W, V) & listedFirst(W, Y) | 0.3598 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 0 | 0 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0.4971 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 1 | 11 | Ans(Y) <- cites(A1, U) & year(U, Y) & inJournal(V, A2) & year(V, Y) | 0.3558 |
| bib_d3 | Ans(Y) <- cites(P, R) & inJournal(R, J) & year(R, Y) | 2 | 20 | Ans(Y) <- cites(A1, U) & year(U, Y) & inJournal(V, A2) & year(V, Y) | 0.3558 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 0 | 1 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4980 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 1 | 12 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4981 |
| evt_d3 | Ans(D) <- hasEvent(M, E) & eventType(E, K) & eventDate(E, D) | 2 | 22 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0.4979 |

## Near-miss rules: questions that tell them from the gold rule

| task | near-miss rule | held-out questions | held-out questions where it differs | training questions where it differs |
|---|---|---|---|---|
| arm_d1 | trial-level: regimens of any arm of A's trial | 171 | 112 | 259 |
| arm_d2 | drop T: arms with name N in any trial | 348 | 245 | 531 |
| arm_d2 | drop N: every arm of T | 348 | 320 | 674 |
| arm_d2 | layout: T's first-shown arm | 348 | 272 | 564 |
| arm_d3 | split witness: T has an arm named N; regimens of any arm of T | 348 | 96 | 236 |
| arm_d3 | drop T: regimens of any arm named N | 348 | 201 | 440 |
| arm_d3 | layout: regimens of T's first-shown arm | 348 | 228 | 466 |
| bib_d1 | layout: refs printed under P | 124 | 40 | 76 |
| bib_d1 | layout: P's first-printed ref only | 124 | 75 | 142 |
| bib_d2 | layout: printed under P, in J | 496 | 46 | 94 |
| bib_d2 | drop P: any ref in J | 496 | 349 | 701 |
| bib_d2 | drop J: every ref P cites | 496 | 378 | 723 |
| bib_d2 | first-printed ref of P, if in J | 496 | 139 | 295 |
| bib_d3 | split witness (Eq. 3): P cites some ref in J; years of any ref P cites | 496 | 149 | 318 |
| bib_d3 | layout: refs printed under P | 496 | 43 | 85 |
| bib_d3 | drop P: years of any ref in J | 496 | 325 | 650 |
| bib_d3 | drop J: years of every ref P cites | 496 | 354 | 694 |
| evt_d3 | split witness: M has an event of type K; dates of any event of M | 360 | 206 | 458 |
| evt_d3 | drop M: dates of any event of type K | 360 | 335 | 680 |
| evt_d3 | layout: date of M's first-printed event | 360 | 228 | 469 |

## Every type-valid Eq. 12 program (exhaustive)

| task | programs | exact on all held-out | those programs (the gold rule and variants equal to it on these graphs) | other programs: fewest / median held-out questions wrong | equally fitting on training | all of them exact on held-out | nu |
|---|---|---|---|---|---|---|---|
| arm_d1 | 54 | 11 | Ans(Y) <- armName(A1, U) & armName(A2, U) & receives(A2, Y); Ans(Y) <- armName(A2, V) & armName(A1, V) & receives(A1, Y); Ans(Y) <- armOf(A1, U) & armOf(A2, U) & receives(A2, Y); Ans(Y) <- armOf(A2, V) & armOf(A1, V) & receives(A1, Y); Ans(Y) <- receives(A1, U) & receives(A2, U) & receives(A2, Y); Ans(Y) <- receives(A1, Y) & receives(A2, Y); Ans(Y) <- receives(A2, V) & receives(A1, V) & receives(A1, Y); Ans(Y) <- receives(A2, Y) | 16 / 65 | 11 | True | 0.000 |
| arm_d2 | 35 | 4 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 84 / 120 | 4 | True | 0.000 |
| arm_d3 | 11 | 4 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 65 / 65 | 4 | True | 0.000 |
| bib_d1 | 355 | 13 | Ans(Y) <- cites(A1, U) & cites(A2, U) & cites(A2, Y); Ans(Y) <- cites(A1, U) & listedFirst(A2, U) & cites(A2, Y); Ans(Y) <- cites(A1, Y) & cites(A2, Y); Ans(Y) <- cites(A2, V) & cites(A1, V) & cites(A1, Y); Ans(Y) <- cites(A2, V) & listedFirst(A1, V) & cites(A1, Y); Ans(Y) <- cites(A2, Y); Ans(Y) <- listedFirst(A1, U) & cites(A2, U) & cites(A2, Y); Ans(Y) <- listedFirst(A1, U) & listedFirst(A2, U) & cites(A2, Y); Ans(Y) <- listedFirst(A2, V) & cites(A1, V) & cites(A1, Y); Ans(Y) <- listedFirst(A2, V) & listedFirst(A1, V) & cites(A1, Y) | 5 / 45.0 | 13 | True | 0.000 |
| bib_d2 | 112 | 4 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 46 / 180.5 | 4 | True | 0.000 |
| bib_d3 | 16 | 4 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 43 / 126.5 | 4 | True | 0.000 |
| evt_d3 | 11 | 4 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 99 / 142 | 4 | True | 0.000 |

## Gate (protocol A3) per seed

- seed 0: export exact on every held-out question: False; export/head agreement 0.9087; pass: False
- seed 1: export exact on every held-out question: False; export/head agreement 0.8741; pass: False
- seed 2: export exact on every held-out question: False; export/head agreement 0.8745; pass: False

## Leak and ledger checks

- L2: {"crossing": 0, "family_records": 990}
- L1: {"heldout_ids": 2006, "shared": 0, "train_ids": 4074}
- L4_ids: {"ids": 5810, "inputs_scanned": 0}
- L3: {"files_read": 180}
- L4_train_inputs: {"ids": 0, "inputs_scanned": 180}
- L5: {"arm": {"hits": 477, "inside_band": true, "n": 942, "randomized": false, "share_first": 0.5064}, "bib": {"hits": 651, "inside_band": false, "n": 1021, "randomized": true, "share_first": 0.6376}, "evt": {"hits": 236, "inside_band": true, "n": 529, "randomized": false, "share_first": 0.4461}}
- L6: {"steps_checked": ["vocabulary", "labels_train", "layout_check", "train", "select", "calibrate", "freeze_threshold"]}
- A5: {"ok": true}
- L4_heldout_inputs: {"ids": 0, "inputs_scanned": 90}

Run: {"peak_rss_kib_children_max": 332076, "peak_rss_kib_self": 389456, "python": "3.10.12", "seconds": 504.9, "threads": 4, "torch": "2.12.1+cpu"}
