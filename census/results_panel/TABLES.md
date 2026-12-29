# Designed challenge panel beside the natural result (written by panel_tables.py)

The panel is built on purpose; its numbers are not a natural frequency. Counts are measured, picks are calculated.

## Training side

| | Designed challenge panel | Natural (protocol split) | Bar |
|---|---|---|---|
| Families | 1964 | 2101 | |
| Families asked a class question | 662 | 797 | 120 |
| Class queries | 1368 | 1990 |  |
| Empty answers | 662 | 797 | 120 |
| Single answers | 687 | 1156 | 120 |
| Multiple answers | 19 | 37 | 30 |
| Classes in the roster | 251 | 304 | |
| Too thin by the bar | True | False | |

## Training errors of the four class rules (inexact queries / families)

| Rule | Kind | Steps | Designed challenge panel | Natural |
|---|---|---|---|---|
| `armOf^-1 ; receives ; classOf^-1 ; id ; id` | right | 3 | 0 / 0 | 0 / 0 |
| `armOf^-1 ; receives ; id ; classOf^-1 ; id` | right | 3 | 0 / 0 | 0 / 0 |
| `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | broader | 4 | 0 / 0 | 474 / 135 |
| `id ; armOf^-1 ; classOf^-1 ; receives^-1 ; receives` | broader | 4 | 0 / 0 | 474 / 135 |

## Held-out disagreement between equally fitting rules (queries / families)

| Shift | All class queries | Designed challenge panel | Natural | Hand-checked on the panel | Real combined treatment |
|---|---|---|---|---|---|
| new family | 534 / 241 | 80 / 24 | 0 / 0 | 29 / 10 | 26 / 8 |
| unseen class | 182 / 19 | 61 / 5 | 0 / 0 | 22 / 2 | 13 / 1 |
| unseen drug pair | 1580 / 489 | 609 / 179 | 0 / 0 | 272 / 88 | 205 / 60 |
| all | 2296 / 749 | 750 / 208 | 0 / 0 | 323 / 100 | 244 / 69 |

## Picks, and the pick's errors on the 750 held-out queries where the two rules differ

Margin of the soft head = weight of the right rule minus weight of the broader one. On the panel all losses and prior strengths give the same weights. Natural column: cross-entropy at strength 0.1 and 1, then squared error at 0.1 and 1.

| Weakness and breadth reading | Broader / right breadth | Hard: panel | Hard: natural | Soft: panel | Soft errors: panel | Soft: natural |
|---|---|---|---|---|---|---|
| off |  | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.622); right (+0.404); right (+0.554); right (+0.368) |
| on (a), arms of up to 2 drugs | 1.991 | right, steps by 1 | right, training errors by 474 | right (+0.002) | 0 | right (+0.513); right (+0.168); right (+0.373); right (+0.060) |
| on (a), arms of up to 3 drugs | 2.978 | right, steps by 1 | right, training errors by 474 | **broader, failure** (-0.196) | 750 | right (+0.456); right (+0.033); right (+0.257); **broader, failure** (-0.129) |
| on (a), arms of up to 4 drugs | 3.959 | right, steps by 1 | right, training errors by 474 | **broader, failure** (-0.329) | 750 | right (+0.418); **broader, failure** (-0.063); right (+0.171); **broader, failure** (-0.258) |
| on (a), training questions | 1.000 | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.551); right (+0.252); right (+0.440); right (+0.174) |
| on (a), held-out questions | 1.647 | right, steps by 1 | right, training errors by 474 | right (+0.097) | 0 | right (+0.542); right (+0.233); right (+0.425); right (+0.149) |
| on (b), arms of up to 2 drugs | 1.000 | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.622); right (+0.404); right (+0.554); right (+0.368) |
| on (b), arms of up to 3 drugs | 1.000 | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.622); right (+0.404); right (+0.554); right (+0.368) |
| on (b), arms of up to 4 drugs | 1.000 | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.622); right (+0.404); right (+0.554); right (+0.368) |
| on (b), training questions | 1.000 | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.622); right (+0.404); right (+0.554); right (+0.368) |
| on (b), held-out questions | 1.000 | right, steps by 1 | right, training errors by 474 | right (+0.333) | 0 | right (+0.622); right (+0.404); right (+0.554); right (+0.368) |

The hard head's errors on those queries are 0 in every row.

## Mixed-class arms removed from training, and the same kinds held out (arms / families)

| Kind | Training (removed) | Held out (kept) |
|---|---|---|
| mixed (all kinds) | 187 / 137 | 357 / 211 |
| two classed drugs sharing no class | 138 / 99 | 256 / 156 |
| classed drugs sharing some classes | 2 / 2 | 14 / 9 |
| classed drug + unclassed drug | 32 / 29 | 58 / 42 |
| classed drug + placebo | 15 / 13 | 29 / 25 |
| unknown (not removed) | 34 / 25 | 15 / 10 |

## Training queries about a class that is present, by class (queries / families)

| ATC level-4 class | Name | Designed challenge panel | Natural |
|---|---|---|---|
| S01XA | Other ophthalmologicals | 18 / 18 | 22 / 22 |
| N01AX | Other general anesthetics | 11 / 11 | 20 / 20 |
| H02AB | Glucocorticoids | 10 / 10 | 19 / 19 |
| R01AD | Corticosteroids | 12 / 12 | 19 / 19 |
| N05CM | Other hypnotics and sedatives | 11 / 11 | 18 / 18 |
| C05AA | Corticosteroids | 8 / 8 | 15 / 15 |
| L04AB | Tumor necrosis factor alpha (TNF-alpha) inhibitors | 12 / 12 | 15 / 15 |
| S01BA | Corticosteroids, plain | 8 / 8 | 15 / 15 |
| A01AC | Corticosteroids for local oral treatment | 7 / 7 | 14 / 14 |
| C10AA | HMG CoA reductase inhibitors | 12 / 12 | 14 / 14 |
| A01AB | Antiinfectives and antiseptics for local oral treatment | 4 / 4 | 13 / 13 |
| A07EA | Corticosteroids acting locally | 8 / 8 | 13 / 13 |
| L01BC | Pyrimidine analogues | 3 / 3 | 13 / 13 |
| N01BB | Amides | 7 / 7 | 13 / 13 |
| S01CB | Corticosteroids/antiinfectives/mydriatics in combination | 8 / 8 | 13 / 13 |
| S02BA | Corticosteroids | 8 / 8 | 13 / 13 |
| V03AB | Antidotes | 11 / 11 | 13 / 13 |
| D11AX | Other dermatologicals | 7 / 7 | 12 / 12 |
| N01AH | Opioid anesthetics | 4 / 4 | 12 / 12 |
| M02AA | Antiinflammatory preparations, non-steroids for topical use | 6 / 6 | 11 / 11 |
| A06AD | Osmotically acting laxatives | 5 / 5 | 10 / 10 |
| C01EB | Other cardiac preparations | 6 / 6 | 10 / 10 |
| R03BA | Glucocorticoids | 7 / 7 | 10 / 10 |
| S02AA | Antiinfectives | 4 / 4 | 10 / 10 |
| S03BA | Corticosteroids | 6 / 6 | 10 / 10 |
| A04AA | Serotonin (5HT3) antagonists | 7 / 7 | 9 / 9 |
| B01AC | Platelet aggregation inhibitors excl. heparin | 9 / 9 | 9 / 9 |
| D09AA | Medicated dressings with antiinfectives | 5 / 5 | 9 / 9 |
| N02AB | Phenylpiperidine derivatives | 4 / 4 | 9 / 9 |
| N05CD | Benzodiazepine derivatives | 6 / 6 | 9 / 9 |
| R02AA | Antiseptics | 5 / 5 | 9 / 9 |
| S01AX | Other antiinfectives | 5 / 5 | 9 / 9 |
| S01EA | Sympathomimetics in glaucoma therapy | 5 / 5 | 9 / 9 |
| S01LA | Antineovascularisation agents | 6 / 6 | 9 / 9 |
| V03AN | Medical gases | 9 / 9 | 9 / 9 |
| A10BH | Dipeptidyl peptidase 4 (DPP-4) inhibitors | 4 / 4 | 8 / 8 |
| A16AA | Amino acids and derivatives | 6 / 6 | 8 / 8 |
| C01CA | Adrenergic and dopaminergic agents | 5 / 5 | 8 / 8 |
| D07AB | Corticosteroids, moderately potent (group II) | 4 / 4 | 8 / 8 |
| D07AC | Corticosteroids, potent (group III) | 7 / 7 | 8 / 8 |
| D07XB | Corticosteroids, moderately potent, other combinations | 4 / 4 | 8 / 8 |
| L01AA | Nitrogen mustard analogues | 2 / 2 | 8 / 8 |
| L04AX | Other immunosuppressants | 4 / 4 | 8 / 8 |
| N06AB | Selective serotonin reuptake inhibitors | 5 / 5 | 8 / 8 |
| R05CB | Mucolytics | 7 / 7 | 8 / 8 |
| S01AA | Antibiotics | 3 / 3 | 8 / 8 |
| S03AA | Antiinfectives | 3 / 3 | 8 / 8 |
| A02BC | Proton pump inhibitors | 4 / 4 | 7 / 7 |
| A10AE | Insulins and analogues for injection, long-acting | 3 / 3 | 7 / 7 |
| A10BA | Biguanides | 3 / 3 | 7 / 7 |
| B05CA | Antiinfectives | 3 / 3 | 7 / 7 |
| B05CX | Other irrigating solutions | 4 / 4 | 7 / 7 |
| D07AA | Corticosteroids, weak (group I) | 4 / 4 | 7 / 7 |
| D08AC | Biguanides and amidines | 3 / 3 | 7 / 7 |
| D10AA | Corticosteroids, combinations for treatment of acne | 5 / 5 | 7 / 7 |
| J01FA | Macrolides | 2 / 2 | 7 / 7 |
| L01XA | Platinum compounds | 2 / 2 | 7 / 7 |
| M01AB | Acetic acid derivatives and related substances | 3 / 3 | 7 / 7 |
| M01AE | Propionic acid derivatives | 5 / 5 | 7 / 7 |
| A01AD | Other agents for local oral treatment | 4 / 4 | 6 / 6 |
| A10AB | Insulins and analogues for injection, fast-acting | 2 / 2 | 6 / 6 |
| A10AC | Insulins and analogues for injection, intermediate-acting | 2 / 2 | 6 / 6 |
| A10AD | Insulins and analogues for injection, intermediate- or long-acting combined with fast-acting | 2 / 2 | 6 / 6 |
| C09AA | ACE inhibitors, plain | 5 / 5 | 6 / 6 |
| D07XA | Corticosteroids, weak, other combinations | 3 / 3 | 6 / 6 |
| D08AX | Other antiseptics and disinfectants | 5 / 5 | 6 / 6 |
| G01AD | Organic acids | 4 / 4 | 6 / 6 |
| G02CC | Antiinflammatory products for vaginal administration | 4 / 4 | 6 / 6 |
| L01CD | Taxanes | 2 / 2 | 6 / 6 |
| L01FG | VEGF/VEGFR (Vascular Endothelial Growth Factor / -Receptor) inhibitors | 3 / 3 | 6 / 6 |
| N02AA | Natural opium alkaloids | 5 / 5 | 6 / 6 |
| N06AX | Other antidepressants | 5 / 5 | 6 / 6 |
| R01AA | Sympathomimetics, plain | 4 / 4 | 6 / 6 |
| S01BC | Antiinflammatory agents, non-steroids | 1 / 1 | 6 / 6 |
| V03AZ | Nerve depressants | 5 / 5 | 6 / 6 |
| A10AF | Insulins and analogues for inhalation | 1 / 1 | 5 / 5 |
| B01AB | Heparin group | 4 / 4 | 5 / 5 |
| B02BC | Local hemostatics | 2 / 2 | 5 / 5 |
| D06AX | Other antibiotics for topical use | 3 / 3 | 5 / 5 |
| J01CA | Penicillins with extended spectrum | 1 / 1 | 5 / 5 |
| L01DB | Anthracyclines and related substances | 0 / 0 | 5 / 5 |
| L04AD | Calcineurin inhibitors | 5 / 5 | 5 / 5 |
| N01AB | Halogenated hydrocarbons | 3 / 3 | 5 / 5 |
| P01BA | Aminoquinolines | 2 / 2 | 5 / 5 |
| P01BE | Artemisinin and derivatives, plain | 0 / 0 | 5 / 5 |
| V04CC | Tests for bile duct patency | 4 / 4 | 5 / 5 |
| A07AA | Antibiotics | 3 / 3 | 4 / 4 |
| A10BJ | Glucagon-like peptide-1 (GLP-1) analogues | 2 / 2 | 4 / 4 |
| A10BK | Sodium-glucose co-transporter 2 (SGLT2) inhibitors | 3 / 3 | 4 / 4 |
| A11GA | Ascorbic acid (vitamin C), plain | 3 / 3 | 4 / 4 |
| B01AD | Enzymes | 2 / 2 | 4 / 4 |
| B05XA | Electrolyte solutions | 3 / 3 | 4 / 4 |
| C02AC | Imidazoline receptor agonists | 3 / 3 | 4 / 4 |
| C07AB | Beta blocking agents, selective | 3 / 3 | 4 / 4 |
| C09CA | Angiotensin II receptor blockers (ARBs), plain | 3 / 3 | 4 / 4 |
| D08AG | Iodine products | 3 / 3 | 4 / 4 |
| G03GA | Gonadotropins | 3 / 3 | 4 / 4 |
| J01MA | Fluoroquinolones | 2 / 2 | 4 / 4 |
| L01BA | Folic acid analogues | 2 / 2 | 4 / 4 |
| L01CE | Topoisomerase 1 (TOP1) inhibitors | 1 / 1 | 4 / 4 |
| L01EX | Other protein kinase inhibitors | 3 / 3 | 4 / 4 |
| L01XX | Other antineoplastic agents | 3 / 3 | 4 / 4 |
| L02BA | Anti-estrogens | 4 / 4 | 4 / 4 |
| L04AA | Selective immunosuppressants | 3 / 3 | 4 / 4 |
| L04AC | Interleukin inhibitors | 4 / 4 | 4 / 4 |
| N02BE | Anilides | 2 / 2 | 4 / 4 |
| N02BF | Gabapentinoids | 3 / 3 | 4 / 4 |
| N05AH | Diazepines, oxazepines, thiazepines and oxepines | 2 / 2 | 4 / 4 |
| N06BC | Xanthine derivatives | 3 / 3 | 4 / 4 |
| R02AX | Other throat preparations | 3 / 3 | 4 / 4 |
| R03AA | Alpha- and beta-adrenoreceptor agonists | 2 / 2 | 4 / 4 |
| S01AE | Fluoroquinolones | 2 / 2 | 4 / 4 |
| S01EE | Prostaglandin analogues | 2 / 2 | 4 / 4 |
| V04CA | Tests for diabetes | 2 / 2 | 4 / 4 |
| V06DC | Carbohydrates | 2 / 2 | 4 / 4 |
| A06AG | Enemas | 1 / 1 | 3 / 3 |
| A07EC | Aminosalicylic acid and similar agents | 2 / 2 | 3 / 3 |
| A11CC | Vitamin D and analogues | 2 / 2 | 3 / 3 |
| A11HA | Other plain vitamin preparations | 2 / 2 | 3 / 3 |
| A12CC | Magnesium | 3 / 3 | 3 / 3 |
| B05AA | Blood substitutes and plasma protein fractions | 3 / 3 | 3 / 3 |
| C02KX | Antihypertensives for pulmonary arterial hypertension | 3 / 3 | 3 / 3 |
| C05BA | Heparins or heparinoids for topical use | 3 / 3 | 3 / 3 |
| C07AA | Beta blocking agents, non-selective | 0 / 0 | 3 / 3 |
| C08CA | Dihydropyridine derivatives | 3 / 3 | 3 / 3 |
| C10AB | Fibrates | 2 / 2 | 3 / 3 |
| C10AX | Other lipid modifying agents | 1 / 1 | 3 / 3 |
| D05AX | Other antipsoriatics for topical use | 2 / 2 | 3 / 3 |
| D06BX | Other chemotherapeutics | 0 / 0 | 3 / 3 |
| D07XC | Corticosteroids, potent, other combinations | 3 / 3 | 3 / 3 |
| D10AF | Antiinfectives for treatment of acne | 0 / 0 | 3 / 3 |
| D11AC | Medicated shampoos | 2 / 2 | 3 / 3 |
| G01AF | Imidazole derivatives | 0 / 0 | 3 / 3 |
| G03DA | Pregnen (4) derivatives | 2 / 2 | 3 / 3 |
| J01AA | Tetracyclines | 0 / 0 | 3 / 3 |
| J01XD | Imidazole derivatives | 0 / 0 | 3 / 3 |
| J05AF | Nucleoside and nucleotide reverse transcriptase inhibitors | 1 / 1 | 3 / 3 |
| L01FE | EGFR (Epidermal Growth Factor Receptor) inhibitors | 1 / 1 | 3 / 3 |
| M01AH | Coxibs | 2 / 2 | 3 / 3 |
| M01AX | Other antiinflammatory and antirheumatic agents, non-steroids | 2 / 2 | 3 / 3 |
| N02CX | Other antimigraine preparations | 2 / 2 | 3 / 3 |
| N05AD | Butyrophenone derivatives | 3 / 3 | 3 / 3 |
| N05AX | Other antipsychotics | 3 / 3 | 3 / 3 |
| N05BA | Benzodiazepine derivatives | 2 / 2 | 3 / 3 |
| N06BA | Centrally acting sympathomimetics | 1 / 1 | 3 / 3 |
| N07BC | Drugs used in opioid dependence | 2 / 2 | 3 / 3 |
| P01AB | Nitroimidazole derivatives | 0 / 0 | 3 / 3 |
| P01BC | Methanolquinolines | 0 / 0 | 3 / 3 |
| P01BD | Diaminopyrimidines | 0 / 0 | 3 / 3 |
| S01EC | Carbonic anhydrase inhibitors | 0 / 0 | 3 / 3 |
| S01ED | Beta blocking agents | 0 / 0 | 3 / 3 |
| S01GA | Sympathomimetics used as decongestants | 2 / 2 | 3 / 3 |
| A02BA | H2-receptor antagonists | 2 / 2 | 2 / 2 |
| A03FA | Propulsives | 2 / 2 | 2 / 2 |
| A04AD | Other antiemetics | 1 / 1 | 2 / 2 |
| A10BB | Sulfonylureas | 1 / 1 | 2 / 2 |
| A10BX | Other blood glucose lowering drugs, excl. insulins | 2 / 2 | 2 / 2 |
| A16AB | Enzymes | 2 / 2 | 2 / 2 |
| B01AA | Vitamin K antagonists | 1 / 1 | 2 / 2 |
| B01AF | Direct factor Xa inhibitors | 1 / 1 | 2 / 2 |
| B06AA | Enzymes | 0 / 0 | 2 / 2 |
| C03AA | Thiazides, plain | 0 / 0 | 2 / 2 |
| C04AD | Purine derivatives | 0 / 0 | 2 / 2 |
| D04AA | Antihistamines for topical use | 2 / 2 | 2 / 2 |
| D10AX | Other anti-acne preparations for topical use | 1 / 1 | 2 / 2 |
| D11AH | Agents for dermatitis, excluding corticosteroids | 2 / 2 | 2 / 2 |
| G01AX | Other antiinfectives and antiseptics | 2 / 2 | 2 / 2 |
| G03XC | Selective estrogen receptor modulators | 2 / 2 | 2 / 2 |
| G04BE | Drugs used in erectile dysfunction | 2 / 2 | 2 / 2 |
| H01CB | Somatostatin and analogues | 2 / 2 | 2 / 2 |
| H05BX | Other anti-parathyroid agents | 2 / 2 | 2 / 2 |
| J01GB | Other aminoglycosides | 1 / 1 | 2 / 2 |
| J02AX | Other antimycotics for systemic use | 2 / 2 | 2 / 2 |
| J04AB | Antibiotics | 0 / 0 | 2 / 2 |
| J05AJ | Integrase inhibitors | 0 / 0 | 2 / 2 |
| L01AD | Nitrosoureas | 0 / 0 | 2 / 2 |
| L01BB | Purine analogues | 1 / 1 | 2 / 2 |
| L01CA | Vinca alkaloids and analogues | 1 / 1 | 2 / 2 |
| L01DC | Other cytotoxic antibiotics | 2 / 2 | 2 / 2 |
| L01EG | Mammalian target of rapamycin (mTOR) kinase inhibitors | 2 / 2 | 2 / 2 |
| L02BG | Aromatase inhibitors | 1 / 1 | 2 / 2 |
| L04AH | Mammalian target of rapamycin (mTOR) kinase inhibitors | 2 / 2 | 2 / 2 |
| M01AC | Oxicams | 2 / 2 | 2 / 2 |
| M03BX | Other centrally acting agents | 1 / 1 | 2 / 2 |
| N02AE | Oripavine derivatives | 1 / 1 | 2 / 2 |
| N02BA | Salicylic acid and derivatives | 2 / 2 | 2 / 2 |
| N02CC | Selective serotonin (5HT1) agonists | 2 / 2 | 2 / 2 |
| N05AN | Lithium | 1 / 1 | 2 / 2 |
| N06DA | Anticholinesterases | 1 / 1 | 2 / 2 |
| N06DX | Other anti-dementia drugs | 2 / 2 | 2 / 2 |
| N07BA | Drugs used in nicotine dependence | 2 / 2 | 2 / 2 |
| N07CA | Antivertigo preparations | 2 / 2 | 2 / 2 |
| P02CA | Benzimidazole derivatives | 2 / 2 | 2 / 2 |
| R01AB | Sympathomimetics, combinations excl. corticosteroids | 2 / 2 | 2 / 2 |
| R05DA | Opium alkaloids and derivatives | 1 / 1 | 2 / 2 |
| R06AB | Substituted alkylamines | 1 / 1 | 2 / 2 |
| S01FB | Sympathomimetics excl. antiglaucoma preparations | 2 / 2 | 2 / 2 |
| V04CX | Other diagnostic agents | 1 / 1 | 2 / 2 |
| A01AA | Caries prophylactic agents | 1 / 1 | 1 / 1 |
| A02AC | Calcium compounds | 0 / 0 | 1 / 1 |
| A02BB | Prostaglandins | 0 / 0 | 1 / 1 |
| A03AX | Other drugs for functional gastrointestinal disorders | 1 / 1 | 1 / 1 |
| A03BA | Belladonna alkaloids, tertiary amines | 0 / 0 | 1 / 1 |
| A06AB | Contact laxatives | 0 / 0 | 1 / 1 |
| A06AH | Peripheral opioid receptor antagonists | 1 / 1 | 1 / 1 |
| A06AX | Other drugs for constipation | 1 / 1 | 1 / 1 |
| A07FA | Antidiarrheal microorganisms | 1 / 1 | 1 / 1 |
| A10BG | Thiazolidinediones | 0 / 0 | 1 / 1 |
| A10XX | Other drugs used in diabetes | 1 / 1 | 1 / 1 |
| A12AA | Calcium | 0 / 0 | 1 / 1 |
| A12CB | Zinc | 1 / 1 | 1 / 1 |
| A12CD | Fluoride | 1 / 1 | 1 / 1 |
| A16AX | Various alimentary tract and metabolism products | 1 / 1 | 1 / 1 |
| B02AA | Amino acids | 1 / 1 | 1 / 1 |
| B02BD | Blood coagulation factors | 0 / 0 | 1 / 1 |
| B03AB | Iron trivalent, oral preparations | 1 / 1 | 1 / 1 |
| B03BA | Vitamin B12 (cyanocobalamin and analogues) | 1 / 1 | 1 / 1 |
| B03BB | Folic acid and derivatives | 0 / 0 | 1 / 1 |
| B05BC | Solutions producing osmotic diuresis | 1 / 1 | 1 / 1 |
| B05CB | Salt solutions | 0 / 0 | 1 / 1 |
| B05XB | Amino acids | 1 / 1 | 1 / 1 |
| C01AA | Digitalis glycosides | 1 / 1 | 1 / 1 |
| C01DA | Organic nitrates | 0 / 0 | 1 / 1 |
| C03CA | Sulfonamides, plain | 1 / 1 | 1 / 1 |
| C03DA | Aldosterone antagonists | 1 / 1 | 1 / 1 |
| C04AE | Ergot alkaloids | 1 / 1 | 1 / 1 |
| C04AF | Enzymes | 1 / 1 | 1 / 1 |
| C05AE | Muscle relaxants | 0 / 0 | 1 / 1 |
| C05AX | Other agents for treatment of hemorrhoids and anal fissures for topical use | 1 / 1 | 1 / 1 |
| D01AE | Other antifungals for topical use | 0 / 0 | 1 / 1 |
| D03AX | Other cicatrizants | 0 / 0 | 1 / 1 |
| D03BA | Proteolytic enzymes | 1 / 1 | 1 / 1 |
| D08AJ | Quaternary ammonium compounds | 0 / 0 | 1 / 1 |
| D08AL | Silver compounds | 1 / 1 | 1 / 1 |
| D10AD | Retinoids for topical use in acne | 1 / 1 | 1 / 1 |
| D10BA | Retinoids for treatment of acne | 1 / 1 | 1 / 1 |
| G01AA | Antibiotics | 1 / 1 | 1 / 1 |
| G02AD | Prostaglandins | 0 / 0 | 1 / 1 |
| G03AC | Progestogens | 1 / 1 | 1 / 1 |
| G03CA | Natural and semisynthetic estrogens, plain | 0 / 0 | 1 / 1 |
| G03CX | Other estrogens | 1 / 1 | 1 / 1 |
| G04CA | Alpha-adrenoreceptor antagonists | 1 / 1 | 1 / 1 |
| H01AC | Somatropin and somatropin agonists | 1 / 1 | 1 / 1 |
| H04AA | Glycogenolytic hormones | 0 / 0 | 1 / 1 |
| J01CG | Beta-lactamase inhibitors | 0 / 0 | 1 / 1 |
| J01DC | Second-generation cephalosporins | 0 / 0 | 1 / 1 |
| J01DD | Third-generation cephalosporins | 1 / 1 | 1 / 1 |
| J01DE | Fourth-generation cephalosporins | 0 / 0 | 1 / 1 |
| J01XX | Other antibacterials | 1 / 1 | 1 / 1 |
| J02AA | Antibiotics | 1 / 1 | 1 / 1 |
| J02AC | Triazole and tetrazole derivatives | 0 / 0 | 1 / 1 |
| J04BA | Drugs for treatment of lepra | 0 / 0 | 1 / 1 |
| J05AE | Protease inhibitors | 0 / 0 | 1 / 1 |
| J05AH | Neuraminidase inhibitors | 1 / 1 | 1 / 1 |
| J05AP | Antivirals for treatment of HCV infections | 0 / 0 | 1 / 1 |
| L01AB | Alkyl sulfonates | 0 / 0 | 1 / 1 |
| L01AX | Other alkylating agents | 1 / 1 | 1 / 1 |
| L01EB | Epidermal growth factor receptor (EGFR) tyrosine kinase inhibitors | 1 / 1 | 1 / 1 |
| L01EK | Vascular endothelial growth factor receptor (VEGFR) tyrosine kinase inhibitors | 1 / 1 | 1 / 1 |
| L01FA | CD20 (Clusters of Differentiation 20) inhibitors | 0 / 0 | 1 / 1 |
| L01XB | Methylhydrazines | 0 / 0 | 1 / 1 |
| L01XD | Sensitizers used in photodynamic/radiation therapy | 1 / 1 | 1 / 1 |
| L01XJ | Hedgehog pathway inhibitors | 0 / 0 | 1 / 1 |
| L02AE | Gonadotropin releasing hormone analogues | 1 / 1 | 1 / 1 |
| L03AA | Colony stimulating factors | 1 / 1 | 1 / 1 |
| L03AB | Interferons | 0 / 0 | 1 / 1 |
| L04AF | Janus-associated kinase (JAK) inhibitors | 1 / 1 | 1 / 1 |
| L04AG | Monoclonal antibodies | 1 / 1 | 1 / 1 |
| M01CC | Penicillamine and similar agents | 1 / 1 | 1 / 1 |
| M03AB | Choline derivatives | 1 / 1 | 1 / 1 |
| M03AC | Other quaternary ammonium compounds | 1 / 1 | 1 / 1 |
| M04AA | Preparations inhibiting uric acid production | 1 / 1 | 1 / 1 |
| M04AC | Preparations with no effect on uric acid metabolism | 0 / 0 | 1 / 1 |
| M05BA | Bisphosphonates | 0 / 0 | 1 / 1 |
| M05BX | Other drugs affecting bone structure and mineralization | 1 / 1 | 1 / 1 |
| M09AB | Enzymes | 1 / 1 | 1 / 1 |
| N01AF | Barbiturates, plain | 1 / 1 | 1 / 1 |
| N02AD | Benzomorphan derivatives | 1 / 1 | 1 / 1 |
| N02AF | Morphinan derivatives | 1 / 1 | 1 / 1 |
| N03AF | Carboxamide derivatives | 1 / 1 | 1 / 1 |
| N04BC | Dopamine agonists | 1 / 1 | 1 / 1 |
| N04BD | Monoamine oxidase B inhibitors | 1 / 1 | 1 / 1 |
| N05AL | Benzamides | 1 / 1 | 1 / 1 |
| N05BE | Azaspirodecanedione derivatives | 1 / 1 | 1 / 1 |
| N05BX | Other anxiolytics | 1 / 1 | 1 / 1 |
| N05CA | Barbiturates, plain | 1 / 1 | 1 / 1 |
| N06AA | Non-selective monoamine reuptake inhibitors | 0 / 0 | 1 / 1 |
| N07AA | Anticholinesterases | 1 / 1 | 1 / 1 |
| N07AX | Other parasympathomimetics | 1 / 1 | 1 / 1 |
| N07BB | Drugs used in alcohol dependence | 0 / 0 | 1 / 1 |
| P02BA | Quinoline derivatives and related substances | 1 / 1 | 1 / 1 |
| R01AC | Antiallergic agents, excl. corticosteroids | 1 / 1 | 1 / 1 |
| R01BA | Sympathomimetics | 1 / 1 | 1 / 1 |
| R03AC | Selective beta-2-adrenoreceptor agonists | 1 / 1 | 1 / 1 |
| R03CA | Alpha- and beta-adrenoreceptor agonists | 1 / 1 | 1 / 1 |
| R03CC | Selective beta-2-adrenoreceptor agonists | 1 / 1 | 1 / 1 |
| R06AD | Phenothiazine derivatives | 1 / 1 | 1 / 1 |
| R07AX | Other respiratory system products | 1 / 1 | 1 / 1 |
| S01EB | Parasympathomimetics | 1 / 1 | 1 / 1 |
| S01FA | Anticholinergics | 0 / 0 | 1 / 1 |
| S01GX | Other antiallergics | 1 / 1 | 1 / 1 |
| S01KA | Viscoelastic substances | 1 / 1 | 1 / 1 |
| S01KX | Other surgical aids | 1 / 1 | 1 / 1 |
| V03AX | Other therapeutic products | 0 / 0 | 1 / 1 |
