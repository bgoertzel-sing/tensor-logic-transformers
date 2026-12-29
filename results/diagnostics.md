# Training-only diagnostics (not part of the gate; measured)

| task | gold program | gold: training errors / loss | selected inits: training errors | lowest protocol-init loss | extra inits exact on training |
|---|---|---|---|---|---|
| arm_d1 | Ans(Y) <- receives(A2, Y) | 0 / 0.0181 | [54, 54, 54] | 0.0626 | 0 of 10 |
| arm_d2 | Ans(Y) <- armOf(Y, A1) & armName(Y, A2) | 0 / 0.0181 | [293, 293, 293] | 0.1289 | 0 of 10 |
| arm_d3 | Ans(Y) <- armOf(W, A1) & armName(W, A2) & receives(W, Y) | 0 / 0.0181 | [0, 0, 0] | 0.0182 | not run (selected exact) |
| bib_d1 | Ans(Y) <- cites(A2, Y) | 0 / 0.0181 | [9, 9, 9] | 0.0298 | 0 of 10 |
| bib_d2 | Ans(Y) <- cites(A1, Y) & inJournal(Y, A2) | 0 / 0.0181 | [267, 267, 267] | 0.1499 | 0 of 10 |
| bib_d3 | Ans(Y) <- cites(A1, W) & inJournal(W, A2) & year(W, Y) | 0 / 0.0180 | [0, 264, 264] | 0.0181 | 2 of 10 |
| evt_d3 | Ans(Y) <- hasEvent(A1, W) & eventType(W, A2) & eventDate(W, Y) | 0 / 0.0181 | [0, 0, 0] | 0.0182 | not run (selected exact) |

Top two operations per slot of each selected head (weight):

- arm_d1 seed 0: receives 0.999, armOf 0.001 | receives^-1 0.999, armOf^-1 0.001 | armOf 0.648, receives 0.348 | armOf^-1 0.622, receives^-1 0.348 | receives 0.999, armOf^-1 0.000
- arm_d1 seed 1: receives 0.999, armOf 0.001 | receives^-1 0.999, armOf^-1 0.001 | armOf 0.648, receives 0.348 | armOf^-1 0.622, receives^-1 0.348 | receives 0.999, shownFirst 0.000
- arm_d1 seed 2: armOf 0.647, receives 0.348 | armOf^-1 0.622, receives^-1 0.348 | receives 0.999, armOf 0.001 | receives^-1 0.999, armOf^-1 0.001 | receives 0.999, receives^-1 0.000
- arm_d2 seed 0: armOf^-1 0.998, shownFirst 0.002 | shownFirst^-1 0.755, armName 0.244 | armName^-1 0.999, id 0.000 | armOf 0.750, armName 0.244 | armOf^-1 0.744, armName^-1 0.244
- arm_d2 seed 1: armOf^-1 0.997, shownFirst 0.002 | shownFirst^-1 0.755, armName 0.243 | armName^-1 0.999, id 0.000 | armOf 0.750, armName 0.243 | armOf^-1 0.744, armName^-1 0.243
- arm_d2 seed 2: armOf^-1 0.999, shownFirst 0.001 | shownFirst^-1 0.753, armName 0.246 | armName^-1 1.000, id 0.000 | armOf 0.751, armName 0.246 | armOf^-1 0.747, armName^-1 0.246
- arm_d3 seed 0: id 0.999, armOf^-1 0.000 | armOf^-1 0.999, id 0.001 | id 0.999, armName^-1 0.001 | armName^-1 0.999, id 0.001 | receives 0.999, id 0.000
- arm_d3 seed 1: id 0.999, armOf^-1 0.001 | armOf^-1 0.999, id 0.001 | id 0.999, armName^-1 0.001 | armName^-1 0.999, id 0.001 | receives 0.999, id 0.000
- arm_d3 seed 2: armOf^-1 0.999, id 0.001 | id 0.999, armOf^-1 0.001 | armName^-1 0.999, id 0.001 | id 0.999, armName^-1 0.001 | receives 0.999, id 0.000
- bib_d1 seed 0: listedUnder^-1 0.786, listedFirst 0.211 | listedUnder 0.988, cites^-1 0.006 | listedFirst 0.805, cites 0.163 | cites^-1 0.961, listedUnder 0.030 | cites 0.971, listedUnder^-1 0.017
- bib_d1 seed 1: listedUnder^-1 0.787, listedFirst 0.210 | listedUnder 0.989, cites^-1 0.007 | listedFirst 0.793, cites 0.170 | cites^-1 0.944, listedUnder 0.047 | cites 0.976, listedUnder^-1 0.014
- bib_d1 seed 2: listedFirst 0.813, cites 0.156 | cites^-1 0.968, listedUnder 0.023 | listedUnder^-1 0.785, listedFirst 0.211 | listedUnder 0.986, cites^-1 0.006 | cites 0.975, listedUnder^-1 0.016
- bib_d2 seed 0: cites 0.482, listedFirst 0.340 | listedFirst^-1 0.968, listedUnder 0.019 | inJournal^-1 0.791, cites 0.023 | listedFirst^-1 0.505, cites^-1 0.274 | listedFirst 0.382, cites 0.376
- bib_d2 seed 1: cites 0.482, listedFirst 0.339 | listedFirst^-1 0.970, listedUnder 0.019 | inJournal^-1 0.777, listedFirst 0.025 | listedFirst^-1 0.507, cites^-1 0.275 | listedFirst 0.387, cites 0.381
- bib_d2 seed 2: cites 0.485, listedFirst 0.341 | listedFirst^-1 0.967, listedUnder 0.019 | inJournal^-1 0.779, inJournal 0.024 | listedFirst^-1 0.509, cites^-1 0.276 | listedFirst 0.384, cites 0.377
- bib_d3 seed 0: cites 0.998, listedUnder^-1 0.001 | id 0.999, year 0.001 | inJournal^-1 0.999, id 0.000 | id 0.999, inJournal^-1 0.001 | year 0.999, id 0.000
- bib_d3 seed 1: cites 0.999, listedUnder^-1 0.000 | year 0.688, id 0.311 | inJournal^-1 1.000, id 0.000 | year 0.688, id 0.311 | id 0.688, year 0.312
- bib_d3 seed 2: cites 0.999, listedUnder^-1 0.000 | year 0.688, id 0.311 | inJournal^-1 1.000, id 0.000 | year 0.688, id 0.311 | id 0.688, year 0.312
- evt_d3 seed 0: id 0.999, hasEvent 0.000 | hasEvent 0.999, id 0.001 | id 0.999, eventType^-1 0.001 | eventType^-1 0.999, id 0.001 | eventDate 0.999, id 0.000
- evt_d3 seed 1: id 0.999, hasEvent 0.001 | hasEvent 0.999, id 0.001 | id 0.999, eventType^-1 0.001 | eventType^-1 0.999, id 0.001 | eventDate 0.999, id 0.000
- evt_d3 seed 2: id 0.999, hasEvent 0.001 | hasEvent 0.999, id 0.001 | eventType^-1 0.999, id 0.001 | id 0.999, eventType^-1 0.001 | eventDate 0.999, id 0.000

Run time: 531.8 s
