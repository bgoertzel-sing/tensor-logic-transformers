# F3a selection (training graphs only; inits 2000-2011; measured)

Cells: inits of 12 whose argmax program is exact on every training question of the task.

| setting | arm_d1 | arm_d2 | arm_d3 | bib_d1 | bib_d2 | bib_d3 | evt_d3 | score (of 84) | triples kept exact under lowest-BCE (of 28) |
|---|---|---|---|---|---|---|---|---|---|
| S0 F3 as first fixed | 0 | 0 | 11 | 0 | 0 | 3 | 9 | 23 | 10 |
| S1 wide init | 5 | 1 | 9 | 1 | 0 | 7 | 9 | 32 | 18 |
| S2 anneal | 0 | 0 | 11 | 0 | 0 | 3 | 9 | 23 | 10 |
| S3 entropy | 0 | 0 | 11 | 0 | 0 | 3 | 9 | 23 | 10 |
| S4 slot noise | 1 | 0 | 11 | 0 | 0 | 9 | 10 | 31 | 13 |
| S5 wide init + anneal | 5 | 1 | 9 | 1 | 0 | 7 | 9 | 32 | 18 |
| S6 anneal + entropy | 0 | 0 | 11 | 0 | 0 | 3 | 9 | 23 | 10 |

Rule (docs/F3a_PLAN.md): highest score; tie to the simplest (S1 < ... < S6); must beat S0.

Result: best candidate S1 (wide init) with 32 of 84 against S0's 23; adopted as F3a: True.

