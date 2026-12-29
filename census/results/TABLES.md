# Tables (all figures measured; written by tables.py)

## Mapping coverage, distinct strings (prompt rows)

| Role | Strings | Drug | Placebo only | Ambiguous | Unmatched | With an ATC level-4 class |
|---|---|---|---|---|---|---|
| Intervention | 4488 | 1655 (4935) | 18 (52) | 35 (110) | 2780 (7768) | 1347 |
| Comparator | 3026 | 866 (2465) | 139 (2087) | 20 (39) | 2001 (8274) | 730 |

## Held-out disagreement

| Split | Question | Shift | Equally supported rules | Disagreeing / held-out queries | Disagreeing / held-out families | After merging |
|---|---|---|---|---|---|---|
| census seed 0 | Q1 | new family | 4 of 15 | 0 / 3273 | 0 / 804 | 0 |
| census seed 0 | Q2 | new family | 2 of 4 | 0 / 1005 | 0 / 375 | 0 |
| census seed 0 | S1 | new family | 5 of 46 | 0 / 680 | 0 / 375 | 0 |
| census seed 1 | Q1 | new family | 4 of 15 | 0 / 3393 | 0 / 826 | 0 |
| census seed 1 | Q2 | new family | 2 of 4 | 0 / 1093 | 0 / 397 | 0 |
| census seed 1 | S1 | new family | 5 of 46 | 0 / 695 | 0 / 397 | 0 |
| census seed 2 | Q1 | new family | 4 of 15 | 0 / 3420 | 0 / 818 | 0 |
| census seed 2 | Q2 | new family | 2 of 4 | 0 / 1054 | 0 / 387 | 0 |
| census seed 2 | S1 | new family | 5 of 46 | 0 / 687 | 0 / 387 | 0 |
| check: exact names only, protocol | Q1 | new family | 4 of 15 | 0 / 2526 | 0 / 660 | 0 |
| check: exact names only, protocol | Q1 | unseen class | 4 of 15 | 0 / 60 | 0 / 18 | 0 |
| check: exact names only, protocol | Q1 | unseen drug pair | 4 of 15 | 0 / 2346 | 0 / 493 | 0 |
| check: exact names only, protocol | Q2 | new family | 2 of 4 | 0 / 427 | 0 / 205 | 0 |
| check: exact names only, protocol | Q2 | unseen class | 2 of 4 | 0 / 168 | 0 / 18 | 0 |
| check: exact names only, protocol | Q2 | unseen drug pair | 2 of 4 | 0 / 1572 | 0 / 491 | 0 |
| check: exact names only, protocol | S1 | new family | 5 of 46 | 0 / 277 | 0 / 205 | 0 |
| check: exact names only, protocol | S1 | unseen class | 5 of 46 | 0 / 31 | 0 / 18 | 0 |
| check: exact names only, protocol | S1 | unseen drug pair | 5 of 46 | 0 / 1108 | 0 / 491 | 0 |
| check: placebo not in pairs, protocol | Q1 | new family | 4 of 15 | 0 / 2601 | 0 / 677 | 0 |
| check: placebo not in pairs, protocol | Q1 | unseen class | 4 of 15 | 0 / 63 | 0 / 18 | 0 |
| check: placebo not in pairs, protocol | Q1 | unseen drug pair | 4 of 15 | 0 / 2340 | 0 / 493 | 0 |
| check: placebo not in pairs, protocol | Q2 | new family | 2 of 4 | 0 / 545 | 0 / 250 | 0 |
| check: placebo not in pairs, protocol | Q2 | unseen class | 2 of 4 | 0 / 167 | 0 / 18 | 0 |
| check: placebo not in pairs, protocol | Q2 | unseen drug pair | 2 of 4 | 0 / 1792 | 0 / 490 | 0 |
| check: placebo not in pairs, protocol | S1 | new family | 5 of 46 | 0 / 387 | 0 / 250 | 0 |
| check: placebo not in pairs, protocol | S1 | unseen class | 5 of 46 | 0 / 30 | 0 / 18 | 0 |
| check: placebo not in pairs, protocol | S1 | unseen drug pair | 5 of 46 | 0 / 1101 | 0 / 490 | 0 |
| protocol | Q1 | new family | 4 of 15 | 0 / 2559 | 0 / 668 | 0 |
| protocol | Q1 | unseen class | 4 of 15 | 0 / 66 | 0 / 19 | 0 |
| protocol | Q1 | unseen drug pair | 4 of 15 | 0 / 2394 | 0 / 493 | 0 |
| protocol | Q2 | new family | 2 of 4 | 0 / 534 | 0 / 241 | 0 |
| protocol | Q2 | unseen class | 2 of 4 | 0 / 182 | 0 / 19 | 0 |
| protocol | Q2 | unseen drug pair | 2 of 4 | 0 / 1580 | 0 / 489 | 0 |
| protocol | S1 | new family | 5 of 46 | 0 / 361 | 0 / 241 | 0 |
| protocol | S1 | unseen class | 5 of 46 | 0 / 33 | 0 / 19 | 0 |
| protocol | S1 | unseen drug pair | 5 of 46 | 0 / 1119 | 0 / 489 | 0 |

## Closest rejected rule per question

| Split | Question | Rule | Training families against it |
|---|---|---|---|
| census seed 0 | Q1 | `intArm^-1 ; outcomeOf ; label^-1 ; outcomeOf ; id` | 186 |
| census seed 0 | Q2 | `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | 266 |
| census seed 0 | S1 | `armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1` | 176 |
| census seed 1 | Q1 | `intArm^-1 ; outcomeOf ; label^-1 ; outcomeOf ; id` | 181 |
| census seed 1 | Q2 | `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | 262 |
| census seed 1 | S1 | `armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1` | 176 |
| census seed 2 | Q1 | `intArm^-1 ; outcomeOf ; label^-1 ; outcomeOf ; id` | 182 |
| census seed 2 | Q2 | `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | 269 |
| census seed 2 | S1 | `armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1` | 174 |
| check: exact names only, protocol | Q1 | `intArm^-1 ; outcomeOf ; label^-1 ; outcomeOf ; id` | 141 |
| check: exact names only, protocol | Q2 | `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | 105 |
| check: exact names only, protocol | S1 | `armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1` | 44 |
| check: placebo not in pairs, protocol | Q1 | `intArm^-1 ; outcomeOf ; label^-1 ; outcomeOf ; id` | 138 |
| check: placebo not in pairs, protocol | Q2 | `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | 105 |
| check: placebo not in pairs, protocol | S1 | `armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1` | 40 |
| protocol | Q1 | `intArm^-1 ; outcomeOf ; label^-1 ; outcomeOf ; id` | 142 |
| protocol | Q2 | `armOf^-1 ; id ; classOf^-1 ; receives^-1 ; receives` | 135 |
| protocol | S1 | `armOf^-1 ; receives ; receives^-1 ; receives ; receives^-1` | 73 |

## Examples: census seed 0

Disagreements: 0


Nearest cases (class question Q2: the gold rule and a rejected rule differ):

| PMID | Shift | Arms and drugs | Class asked | Gold answer | Rejected rule's answer | Training families against it |
|---|---|---|---|---|---|---|
| 28298754 | new family | levobupivacaine + normal saline: levobupivacaine; levobupivacaine + saline: levobupivacaine; nalbuphine + levobupivacaine: levobupivacaine, nalbuphine; nalbuphine hydrochloride: nalbuphine; nalbuphine hydrochloride in addition to levobupivacaine: levobupivacaine, nalbuphine; normal saline in addition to levobupivacaine: levobupivacaine | N01BB | levobupivacaine | levobupivacaine, nalbuphine | 266 |
| 26602173 | new family | control: none; placebo analgesic + haloperidol: haloperidol, placebo; placebo analgesic + naloxone: naloxone, placebo; placebo analgesic alone: placebo | A06AH | naloxone | naloxone, placebo | 266 |
| 25729623 | new family | ciclesonide + levocetirizine: ciclesonide, levocetirizine; levocetirizine: levocetirizine | R01AD | ciclesonide | ciclesonide, levocetirizine | 266 |
| 19709418 | new family | artemether-lumefantrine (al): artemether, lumefantrine; chlorproguanil-dapsone (cpd): dapsone; sulphadoxine-pyrimethamine (sp): sulfadoxine, pyrimethamine; sulphadoxine-pyrimethamine (sp) or chlorproguanil-dapsone (c: sulfadoxine, dapsone, pyrimethamine | D10AX | dapsone | sulfadoxine, dapsone, pyrimethamine | 266 |
| 26330717 | new family | ropivacaine + diluted clonidine with saline: clonidine, ropivacaine; ropivacaine + saline: ropivacaine | C02AC | clonidine | clonidine, ropivacaine | 266 |
| 29371927 | new family | adjuvant dose-dense doxorubicin-cyclophosphamide (ddac): cyclophosphamide, doxorubicin; docetaxel-doxorubicin-cyclophosphamide (tac): cyclophosphamide, doxorubicin, docetaxel | L01AA | cyclophosphamide | cyclophosphamide, doxorubicin, docetaxel | 266 |
| 28824854 | new family | combination of pregabalin, acetaminophen, and naproxen (pan): acetaminophen, pregabalin, naproxen; no pan administered before the surgery: none | G02CC | naproxen | acetaminophen, pregabalin, naproxen | 266 |
| 23440904 | new family | brinzolamide/timolol: timolol, brinzolamide; dorzolamide/timolol: timolol, dorzolamide | C07AA | timolol | timolol, brinzolamide, dorzolamide | 266 |
| 26229753 | new family | mf (500 mg bd) + gp (2 mg bd) metfromin-glimepiride (mf-gp): glimepiride; mf (500 mg bd) + vg (50 mg bd) metformin-vidagliptin: vildagliptin, metformin | A10BA | metformin | vildagliptin, metformin | 266 |
| 25519680 | new family | high dose (baclofen, naltrexone, sorbitol): baclofen, naltrexone, sorbitol; intermediate dose (baclofen, naltrexone, sorbitol): baclofen, naltrexone, sorbitol; low dose (baclofen, naltrexone, sorbitol): baclofen, naltrexone, sorbitol; placebo: placebo | A06AD | sorbitol | baclofen, naltrexone, sorbitol | 266 |

## Examples: census seed 1

Disagreements: 0


Nearest cases (class question Q2: the gold rule and a rejected rule differ):

| PMID | Shift | Arms and drugs | Class asked | Gold answer | Rejected rule's answer | Training families against it |
|---|---|---|---|---|---|---|
| 24660155 | new family | group i - alfentanil, group ii - fentanyl: fentanyl, alfentanil; group iii - sufentanil: sufentanil | N02AB | fentanyl | fentanyl, alfentanil | 262 |
| 29486797 | new family | bth1677 arm ( intravenous [iv] bth1677, 4&amp;nbsp;mg/kg, we: bevacizumab, carboplatin, paclitaxel; bth1677 arm ( intravenous [iv] bth1677, 4&nbsp;mg/kg, weekly: bevacizumab, carboplatin, paclitaxel; control arm ( bevacizumab/carboplatin/paclitaxel as above): bevacizumab, carboplatin, paclitaxel | L01CD | paclitaxel | bevacizumab, carboplatin, paclitaxel | 262 |
| 26602173 | new family | control: none; placebo analgesic + haloperidol: haloperidol, placebo; placebo analgesic + naloxone: naloxone, placebo; placebo analgesic alone: placebo | A06AH | naloxone | naloxone, placebo | 262 |
| 12033987 | new family | etoricoxib 90 mg once daily: etoricoxib; etoricoxib 90 mg once daily, naproxen 500 mg twice daily: etoricoxib, naproxen; naproxen 500 mg twice daily: naproxen; placebo: placebo | G02CC | naproxen | etoricoxib, naproxen | 262 |
| 17147808 | new family | docetaxel, cisplatin, 5 fu (tcf): cisplatin, docetaxel; epirubicin, cisplatin, 5-fu (ecf): cisplatin, epirubicin | L01CD | docetaxel | cisplatin, docetaxel | 262 |
| 29334491 | new family | azl-m/ctd 20/12.5 mg once daily or azl-m/ctd 40/12.5 mg once: none; olmesartan medoxomil (olm)-hydrochlorothiazide (hctz) 20/12.: olmesartan, hydrochlorothiazide | C03AA | hydrochlorothiazide | olmesartan, hydrochlorothiazide | 262 |
| 25591391 | new family | control: none; sulphadoxine-pyrimethamine + azithromycin: sulfadoxine, azithromycin, pyrimethamine | J01FA | azithromycin | sulfadoxine, azithromycin, pyrimethamine | 262 |
| 26330717 | new family | ropivacaine + diluted clonidine with saline: clonidine, ropivacaine; ropivacaine + saline: ropivacaine | C02AC | clonidine | clonidine, ropivacaine | 262 |
| 29422651 | new family | adequately categorized breakfast with a dual-hormone (insuli: insulin, regular, human, glucagon; overestimated breakfast with a dual-hormone (insulin and glu: insulin, regular, human, glucagon | A10AB | insulin, regular, human | insulin, regular, human, glucagon | 262 |
| 28824854 | new family | combination of pregabalin, acetaminophen, and naproxen (pan): acetaminophen, pregabalin, naproxen; no pan administered before the surgery: none | G02CC | naproxen | acetaminophen, pregabalin, naproxen | 262 |

## Examples: census seed 2

Disagreements: 0


Nearest cases (class question Q2: the gold rule and a rejected rule differ):

| PMID | Shift | Arms and drugs | Class asked | Gold answer | Rejected rule's answer | Training families against it |
|---|---|---|---|---|---|---|
| 29507561 | new family | 1 week with clemastine and levocetirizine: clemastine, levocetirizine; placebo: placebo | D04AA | clemastine | clemastine, levocetirizine | 269 |
| 25729623 | new family | ciclesonide + levocetirizine: ciclesonide, levocetirizine; levocetirizine: levocetirizine | R01AD | ciclesonide | ciclesonide, levocetirizine | 269 |
| 19709418 | new family | artemether-lumefantrine (al): artemether, lumefantrine; chlorproguanil-dapsone (cpd): dapsone; sulphadoxine-pyrimethamine (sp): sulfadoxine, pyrimethamine; sulphadoxine-pyrimethamine (sp) or chlorproguanil-dapsone (c: sulfadoxine, dapsone, pyrimethamine | D10AX | dapsone | sulfadoxine, dapsone, pyrimethamine | 269 |
| 17593956 | new family | 1250 iu of vitamin a; vitamin a and 10 mg of zinc;: zinc; vitamin a, zinc, vitamins b1, b2, b6, b12, c, d, e, and k an: thiamine, zinc, copper, iodine, niacin, iron | A11DA | thiamine | thiamine, zinc, copper, iodine, niacin, iron | 269 |
| 23440904 | new family | brinzolamide/timolol: timolol, brinzolamide; dorzolamide/timolol: timolol, dorzolamide | C07AA | timolol | timolol, brinzolamide, dorzolamide | 269 |
| 26229753 | new family | mf (500 mg bd) + gp (2 mg bd) metfromin-glimepiride (mf-gp): glimepiride; mf (500 mg bd) + vg (50 mg bd) metformin-vidagliptin: vildagliptin, metformin | A10BA | metformin | vildagliptin, metformin | 269 |
| 23741991 | new family | baseline: none; efavirenz 600mg (efv group): efavirenz; efavirenz 600mg (efv group), fosamprenavir/ritonavir 1400/10: efavirenz, fosamprenavir, ritonavir; fosamprenavir/ritonavir 1400/100 mg (fpv/r group): fosamprenavir, ritonavir; fosamprenavir/ritonavir 1400/100 mg (fpv/r group) , efaviren: efavirenz, fosamprenavir, ritonavir; fosamprenavir/ritonavir 1400/100 mg (fpv/r group), efavirenz: efavirenz, fosamprenavir, ritonavir | J05AE | fosamprenavir, ritonavir | efavirenz, fosamprenavir, ritonavir | 269 |
| 29340293 | new family | combination of propofol (pf) and dexmedetomidine (dex) (comb: dexmedetomidine, propofol; pf alone (pf group): none | N01AX | propofol | dexmedetomidine, propofol | 269 |
| 25785441 | new family | 10 mg rosuvastatin over 4 months: rosuvastatin; 10 mg rosuvastatin over 4 months with selenium (150 î1⁄4g/d: rosuvastatin, selenium; 10 mg rosuvastatin over 4 months with zinc (30 mg/d) and sel: zinc, rosuvastatin, selenium; 10 mg rosuvastatin over 4 months with zinc (30 mg/d) supplem: zinc, rosuvastatin | C10AA | rosuvastatin | zinc, rosuvastatin, selenium | 269 |
| 25328799 | new family | pentoxifylline alone (group 1): pentoxifylline; pentoxifylline plus prednisolone (group 2): pentoxifylline, prednisolone | A01AC | prednisolone | pentoxifylline, prednisolone | 269 |

## Examples: protocol

Disagreements: 0


Nearest cases (class question Q2: the gold rule and a rejected rule differ):

| PMID | Shift | Arms and drugs | Class asked | Gold answer | Rejected rule's answer | Training families against it |
|---|---|---|---|---|---|---|
| 24660155 | unseen drug pair | group i - alfentanil, group ii - fentanyl: fentanyl, alfentanil; group iii - sufentanil: sufentanil | N02AB | fentanyl | fentanyl, alfentanil | 135 |
| 28298754 | unseen drug pair | levobupivacaine + normal saline: levobupivacaine; levobupivacaine + saline: levobupivacaine; nalbuphine + levobupivacaine: levobupivacaine, nalbuphine; nalbuphine hydrochloride: nalbuphine; nalbuphine hydrochloride in addition to levobupivacaine: levobupivacaine, nalbuphine; normal saline in addition to levobupivacaine: levobupivacaine | N01BB | levobupivacaine | levobupivacaine, nalbuphine | 135 |
| 29486797 | unseen drug pair | bth1677 arm ( intravenous [iv] bth1677, 4&amp;nbsp;mg/kg, we: bevacizumab, carboplatin, paclitaxel; bth1677 arm ( intravenous [iv] bth1677, 4&nbsp;mg/kg, weekly: bevacizumab, carboplatin, paclitaxel; control arm ( bevacizumab/carboplatin/paclitaxel as above): bevacizumab, carboplatin, paclitaxel | L01CD | paclitaxel | bevacizumab, carboplatin, paclitaxel | 135 |
| 26602173 | unseen drug pair | control: none; placebo analgesic + haloperidol: haloperidol, placebo; placebo analgesic + naloxone: naloxone, placebo; placebo analgesic alone: placebo | A06AH | naloxone | naloxone, placebo | 135 |
| 29434802 | new family | dexmedetomidine: dexmedetomidine; propofol + remifentanil: remifentanil, propofol | N01AH | remifentanil | remifentanil, propofol | 135 |
| 29507561 | unseen drug pair | 1 week with clemastine and levocetirizine: clemastine, levocetirizine; placebo: placebo | D04AA | clemastine | clemastine, levocetirizine | 135 |
| 12033987 | unseen drug pair | etoricoxib 90 mg once daily: etoricoxib; etoricoxib 90 mg once daily, naproxen 500 mg twice daily: etoricoxib, naproxen; naproxen 500 mg twice daily: naproxen; placebo: placebo | G02CC | naproxen | etoricoxib, naproxen | 135 |
| 25729623 | unseen drug pair | ciclesonide + levocetirizine: ciclesonide, levocetirizine; levocetirizine: levocetirizine | R01AD | ciclesonide | ciclesonide, levocetirizine | 135 |
| 27274520 | unseen drug pair | fentanyl/midazolam: fentanyl, midazolam; remifentanil: remifentanil | N01AH | fentanyl, remifentanil | fentanyl, midazolam, remifentanil | 135 |
| 17593956 | new family | 1250 iu of vitamin a; vitamin a and 10 mg of zinc;: zinc; vitamin a, zinc, vitamins b1, b2, b6, b12, c, d, e, and k an: thiamine, zinc, copper, iodine, niacin, iron | A11DA | thiamine | thiamine, zinc, copper, iodine, niacin, iron | 135 |
