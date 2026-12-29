# Trials (generated from design_table.tsv; ATC level-3 classes from classes.py)

## eligible (3 rows)

| identifier | linked | drugs | classes | design | arm sizes | 2 h pain freedom | 2-24 h sustained | source | reason or note |
|---|---|---|---|---|---|---|---|---|---|
| NCT00471952 | - | rizatriptan; caffeine | caffeine: N06B; rizatriptan: N02C | add-on (plus placebo arm), crossover | total 50 (attacks per arm not in design fields) | yes | yes | ClinicalTrials.gov | randomised crossover; rizatriptan + caffeine vs rizatriptan + placebo (and placebo); 2 h pain free and 24 h pain free without re-treatment registered |
| NCT01596166 | - | metoclopramide; ketorolac | ketorolac: M01A; metoclopramide: A03F | add-on | total 56 | yes | yes | ClinicalTrials.gov | randomised; metoclopramide + ketorolac vs metoclopramide + placebo; pain freedom 2 h and sustained pain-free 25 h registered |
| NCT04360044 | PMID 41469488 | dronabinol (THC); cannabidiol (CBD) | cannabidiol: N03A; dronabinol: A04A | four-arm, crossover | total 92 (attacks per arm not in design fields) | yes | yes | ClinicalTrials.gov | randomised crossover; THC, THC + CBD, CBD, sham; pain freedom 2 h and sustained pain freedom 24 h registered; neither drug is in N02C, so both orientations |

## unclear (10 rows)

| identifier | linked | drugs | classes | design | arm sizes | 2 h pain freedom | 2-24 h sustained | source | reason or note |
|---|---|---|---|---|---|---|---|---|---|
| NCT01814189 | - | sumatriptan; promethazine | promethazine: R06A; sumatriptan: N02C | add-on | total 350 | yes | unclear | ClinicalTrials.gov | randomised; sumatriptan + promethazine vs sumatriptan + placebo; complete headache relief at 2 h registered, but sustained outcomes cover 2-48 h (recurrence, second dose, rescue): 2-24 h sustained pain freedom not named |
| NCT01090050 | PMID 24020994 | naproxen; sumatriptan | naproxen: M01A; sumatriptan: N02C | add-on | total 56 | unclear | unclear | ClinicalTrials.gov; PubMed | randomised; sumatriptan/naproxen vs naproxen in chronic migraine, one month daily use then two months acute use; three registered outcome titles withheld by the filter, endpoints not readable |
| NCT01300546 | - | naproxen; sumatriptan | naproxen: M01A; sumatriptan: N02C | add-on | total 40 | unclear | unclear | ClinicalTrials.gov | randomised; sumatriptan/naproxen vs naproxen (same sponsor design as NCT01090050, different enrolment); outcome titles partly withheld, endpoints not readable |
| NCT04384367 | - | rizatriptan; naproxen | naproxen: M01A; rizatriptan: N02C | four-arm | total 2068 | yes | unclear | ClinicalTrials.gov | randomised four-arm rizatriptan + naproxen; only 2 h pain free and most bothersome symptom registered (no secondary outcomes listed), sustained endpoint not readable |
| PMID 15222892 | PMC open access | rizatriptan; rofecoxib; tolfenamic acid | rizatriptan: N02C; rofecoxib: M01A; tolfenamic acid: M01A | add-on (two adjuncts, shared control), crossover | total 45 | yes | unclear | PubMed; PMC methods | randomised crossover; rizatriptan alone, + rofecoxib, + tolfenamic acid; pain free at 2 h and 24 h recurrence after 2 h pain freedom measured: sustained pain freedom derivable but not named |
| PMID 12100094 | - | rizatriptan; rofecoxib | rizatriptan: N02C; rofecoxib: M01A | add-on | not readable | unclear | unclear | PubMed | rizatriptan + rofecoxib vs rizatriptan, open-label pilot; abstract has no design text before a result cue, randomisation and endpoints not readable |
| PMID 35670115 | - | metoclopramide; ketorolac | ketorolac: M01A; metoclopramide: A03F | add-on | not readable | unclear | unclear | PubMed | randomised; children in two EDs; metoclopramide + ketorolac vs metoclopramide + placebo; primary VAS change, 24 h follow-up; 2 h pain freedom and sustained pain freedom not named |
| PMID 41100185 | - | standard ED treatment; bupivacaine (assumed) | bupivacaine: N01B | add-on | not readable | unclear | unclear | PubMed | adjunctive occipital nerve block in the ED, randomised controlled per title; no design text survives the filter; base regimen, block drug and endpoints not readable (block drug taken as bupivacaine for the gate check: ours) |
| NCT00758836 | PMID 21457238 | telcagepant; ibuprofen; acetaminophen | acetaminophen: N02B; ibuprofen: C01E/M01A; telcagepant: none | add-on (two adjuncts, shared control) | 171/171/170/171 | yes | unclear | ClinicalTrials.gov; PubMed | randomised; telcagepant + ibuprofen, telcagepant + acetaminophen, telcagepant, placebo; 2 h pain freedom registered, sustained endpoint not registered and not named in the readable design text (D9: was excluded) |
| PMID 18644036 | - | almotriptan; aceclofenac | aceclofenac: M01A; almotriptan: N02C | not readable | not readable | unclear | unclear | PubMed metadata (D10) | publication types Randomized Controlled Trial and Multicenter Study, MeSH Drug Therapy, Combination, chemicals almotriptan and aceclofenac; title withheld by the cue filter and no design text before a result cue: control arm, randomised contrast and endpoints not readable; control unknown, so both orientations (section 5); interaction not listed, nothing indicates adjunct-alone and placebo arms |

## open (8 rows)

| identifier | linked | drugs | classes | design | arm sizes | 2 h pain freedom | 2-24 h sustained | source | reason or note |
|---|---|---|---|---|---|---|---|---|---|
| NCT00433732; NCT00434083 | PMID 17405970; 21179523 | sumatriptan; naproxen | - | four-arm | - | - | - | paper (open) | Brandes studies 1 and 2, development trials |
| PMID 16109111 | - | sumatriptan; naproxen | - | four-arm | - | - | - | paper (open) | Smith, development trial |
| NCT03896009 | - | rizatriptan; meloxicam | - | four-arm | - | - | - | paper (open) | MOMENTUM, development trial |
| NCT00300924 | PMID 18572432 | rizatriptan; acetaminophen | - | four-arm | - | - | - | paper (open) | Merck protocol 075 rizatriptan + acetaminophen coadministration, taken to be Freitag (development trial); linked report |
| PMID 24363238 | PMID 25053749; 26017535; 24867846 (subanalyses) | frovatriptan; dexketoprofen | - | add-on | - | - | - | paper (open) | Tullo, external test of 7.3; subanalyses are linked reports |
| PMID 19031496 | - | rizatriptan; dexamethasone | - | three regimens, crossover | - | - | - | paper (open) | Bigal, external test of 7.3 |
| NCT03061734 | NCT06245902 (same ANODYNE-1 trial) | naltrexone; acetaminophen | - | four-arm | - | - | - | paper (open) | naltrexone + acetaminophen, used by the paper (two further trials) |
| GSK A2290316 | - | acetaminophen; domperidone | - | add-on | - | - | - | paper (open) | acetaminophen + domperidone, used by the paper (two further trials); not returned by the searches |

## excluded (30 rows)

| identifier | linked | drugs | classes | design | arm sizes | 2 h pain freedom | 2-24 h sustained | source | reason or note |
|---|---|---|---|---|---|---|---|---|---|
| NCT01390324 | - | naratriptan; naproxen | - | three-arm | 0 | - | - | ClinicalTrials.gov | enrolment 0: never ran |
| NCT01726920 | - | naratriptan; naproxen | - | three-arm | 0 | - | - | ClinicalTrials.gov | enrolment 0: never ran |
| NCT05685225 | - | naltrexone; acetaminophen | - | four-arm | 0 | - | - | ClinicalTrials.gov | enrolment 0: never ran |
| NCT00557544 | - | ketoprofen; metoclopramide | - | three-arm | 0 | - | - | ClinicalTrials.gov | enrolment 0: never ran |
| NCT01426971 | - | ibuprofen; caffeine | - | add-on | 0 | - | - | ClinicalTrials.gov | enrolment 0: never ran |
| NCT00792636 | PMID 22142350 | sumatriptan; naproxen | - | three-arm | 407 | no | no | ClinicalTrials.gov | 6-month blood pressure safety study; no 2 h or sustained pain-freedom outcome |
| NCT03076970 | - | lasmiditan; sumatriptan | - | three-period crossover | 42 | no | no | ClinicalTrials.gov | pharmacodynamic study (vital signs); no pain endpoint |
| NCT00701389 | - | telcagepant; sumatriptan | - | crossover | 24 | no | no | ClinicalTrials.gov | blood pressure study; no pain endpoint |
| NCT04252521 | - | metoclopramide; dexketoprofen | - | three-arm | 150 | no | no | ClinicalTrials.gov | pain intensity change at 15 and 30 min only |
| NCT01825941 | - | metoclopramide; diphenhydramine | - | add-on | 208 | no | no | ClinicalTrials.gov | sustained headache relief only; no pain-freedom endpoint |
| NCT01756209 | - | acetaminophen; ibuprofen; magnesium | - | add-on | 160 | no | no | ClinicalTrials.gov | pain relief only |
| NCT02582996 | - | acetaminophen; caffeine; dihydroergotamine; metoclopramide | - | add-on | 336 | no | no | ClinicalTrials.gov | pain relief endpoints only |
| NCT04726592 | - | ketoprofen; metoclopramide; clorazepate | - | add-on | 323 | no | no | ClinicalTrials.gov | pain relief only |
| NCT02183688 | - | aspirin; acetaminophen; caffeine | - | factorial | 1889 | no | no | ClinicalTrials.gov | pain intensity and headache duration only (registry lists full outcome set) |
| NCT01172405 | - | ibuprofen; caffeine | - | add-on | 144 (estimated) | no | no | ClinicalTrials.gov | condition headache, not migraine; outcomes not pain freedom |
| NCT06182098 | - | ketorolac; diphenhydramine; prochlorperazine; IV fluid bolus | - | add-on | 134 (estimated) | no | no | ClinicalTrials.gov | pain change at 1 and 2 h, resolution of pain; no 2 h pain freedom or sustained endpoint |
| NCT03526874 | - | lidocaine | - | add-on | 63 | yes | yes | ClinicalTrials.gov | adjunct is the same ingredient as the base (lidocaine injection added to topical lidocaine): ours |
| NCT00210496; NCT00236561; NCT00772031; NCT01060111; NCT06347497; NCT06361446; NCT07743255; NCT04404439 | - | topiramate; propranolol; others | - | - | - | - | - | ClinicalTrials.gov | prevention, not acute treatment |
| NCT00382993; NCT00383162; NCT00387881; NCT00240617; NCT01016678; NCT00329355; NCT00893594; NCT00843024; NCT04163185 | PMID 22585767; 19546766; 19486178; 18606965 | sumatriptan/naproxen or rizatriptan/meloxicam | - | - | - | - | - | ClinicalTrials.gov; PubMed | combination against placebo only: no arm with the base drug alone |
| NCT01450995; NCT00573170; NCT00875784; NCT03185143; NCT00662818 | PMID 22103635 | various | - | - | - | - | - | ClinicalTrials.gov; PubMed | combination against another drug or sequence: no arm with the same base drug alone |
| PMID 17627707; 12940804; 23054063; 16618262; 9482363; 11844897; 17355546; 34447267 | - | various | - | - | - | - | - | PubMed | combination against a different drug, or single drug against placebo: no combination-vs-base contrast |
| NCT03877718 | - | sumatriptan; promethazine | - | factorial with placebo | total 475 | yes | unclear | ClinicalTrials.gov | base dose differs: sumatriptan 90 mg in the combination (CL-H1T, + promethazine 18.75 or 37.5 mg) against sumatriptan 100 mg alone, and section 5 requires the same base dose; six-arm factorial; 2 h pain freedom registered, sustained endpoint not registered (found in D9) |
| NCT00203294 | - | lidocaine + bupivacaine; triamcinolone | - | add-on | total 45 | no | no | ClinicalTrials.gov | nerve block with triamcinolone added; pain measured at 20 minutes only (found in D9) |
| NCT02568644 | - | ketoprofen; ginger | - | add-on | total 60 | no | no | ClinicalTrials.gov | ginger added to ketoprofen; headache severity change only (found in D9) |
| NCT07022496 | - | triptans, NSAIDs or acetaminophen; caffeine | - | add-on | 120 (estimated) | no | no | ClinicalTrials.gov | caffeine added to mixed standard treatment; severity only (found in D9) |
| NCT06243692; NCT06248931; NCT05748483; NCT05759845; NCT07655700; NCT07956260; NCT00910689; NCT02643719 | - | various | - | - | - | - | - | ClinicalTrials.gov | prevention or behavioural study, not an acute add-on (screen hits of D9) |
| NCT05427630; NCT01248468; NCT03885154; NCT00385008 | - | various | - | - | - | - | - | ClinicalTrials.gov | false screen hits: no arm combines a base drug with an adjunct tested against the same base |
| PMID 12921494; 15701219; 15836571; 1653141; 8164015; 21227540; 21383045; 25355310; 31340760; 31744319 | - | various | - | - | - | - | - | PubMed metadata (D10) | one drug against placebo, or doses or formulations of one drug (metadata chemicals include classes, excipients or background drugs): no combination-vs-base contrast |
| PMID 15482357; 15697326; 17156263; 17914062; 20937606; 25941016; 28497569 | - | various | - | - | - | - | - | PubMed metadata (D10) | drug against drug (with or without placebo), no combination arm: no combination-vs-base contrast |
| PMID 19418289; 42812259 | - | various | - | - | - | - | - | PubMed metadata (D10) | not a trial report: cost analysis; network meta-analysis |
