# Rules for the class-level count, fixed before counting

Task t-2026-12-29-tlt-p1e-drug-class-disagreement. Written before any class-level answer was computed. At this point
only the census's own count had been rerun (0 disagreements on seeds 0, 1 and 2, same as published), and the drug-name
lookups were still running. "Protocol" is result 3 of t-2026-12-28-tlt-p1a-protocol-census. **[chosen]** marks what the
protocol leaves open and I decided here.

## Facts
- Contrasts, arms, outcomes, polarity and firstShown are the census's (lemma1.py), unchanged. A study is one article,
  and an arm is one normalized intervention or comparator string in it.
- receives(arm, drug): the drug names found in the arm's string (segment.py), matched to RxNorm by approximate match and
  accepted by the rule in mapping.py, then reduced to ingredients. **[chosen]** The acceptance rule is needed because
  the service also returns drugs for plain words ("control" gives Afeditab CR).
- classOf(drug, class): every ATC level-4 class RxClass gives for that ingredient itself. Classes of combination products
  are not passed on to their ingredients **[chosen]**.
- Unmatched text is non-drug (protocol F17). Placebo has an RxNorm entry, so it counts as a match; it has no class.
  Sham and dummy are read as placebo **[chosen]**.
- An ambiguous match is unknown, not false. A study with one is left out of Q2 and S1, in training and held-out data
  alike **[chosen]**.
- reportOf links an article to its study, and evidenceSpan links a contrast to its article.

## Questions asked
- **Q1** (protocol B3.3): arm and polarity -> outcomes. Same 13,665 queries as the census.
- **Q2** (protocol B3.3): study and class -> drugs in the study with that class. One query per class present in the
  study, plus one class from the training roster that is absent from it, picked by seeded hash **[chosen]**, so that
  empty answers occur.
- **S1** **[chosen, secondary]**: study and drug -> arms that receive it, one query per drug in the study. It is not a
  protocol question. It is here because it is the simplest one where a drug-level and a class-level rule compete. It is
  reported separately and never added to the protocol's counts.
- Q3 needs endpoint times, which are not adjudicated yet, so it can't be counted.

## Candidate rules
Every type-valid filling of the five slots of Eq. 12 with the relations above, their inverses and the identity
(protocol C1), listed by `python3 rules.py`: 15 for Q1, 4 for Q2, 46 for S1. Answers are restricted to the queried
study. The list depends only on the types, and it will not change after the count.

Known from the types alone, before any data:
- None of the 15 Q1 rules can use receives or classOf: five slots leave no room to go from arm to drug and back. Adding
  classes therefore cannot change the census's 0 for Q1.
- All 4 Q2 rules use the class. No drug-level rule competes there.

## Equally supported
The rules with the fewest inexact answer sets on the training families, exact ties only (protocol C2).

Protocol C1 also says to merge rules with identical answers on the training queries before counting. Read literally,
that forces a zero: the gold answers come from a rule in the list, so the best rules make 0 errors, all have the same
training answers, and merge into one. The census script did not merge. The main count here does not merge either
**[chosen]**, because that is the only version that could show a disagreement. The merged figure is reported beside it.

## Disagreement
A held-out query counts when the equally supported rules return at least two different answer sets (protocol C2). A
family counts when it has at least one such query. Each disagreeing query is then checked: if it rests on a wrong match
or a missing fact, it is listed separately and not counted as real.

If there are none, the ten worked examples show the nearest cases instead: held-out queries where the gold rule and a
rejected rule differ, with the training families that ruled the other one out. For every rejected rule I also report
how many training families separate it from the gold rule.

## Splits
- **Census splits:** seeds 0, 1 and 2, 75/25, with lemma1.py's own hash and families.
- **Protocol split:** families joined over registry ids and uncapped linked reports (B3.4), with the smallest PMID as
  family id and the hash of A4. The 8 retracted articles are excluded (A8), and so are articles without a PubMed record,
  which have no family id **[chosen]**. The later-period panel does not exist yet.
  1. Drug pairs (drugs of the intervention string, drugs of the comparator string, both non-empty) are taken in seeded
     hash order until they cover at least 15% of families. Placebo counts as one side of a pair **[chosen]**.
  2. The first ATC level-4 class in seeded hash order among the families left is held out **[chosen]**.
  3. The rest is split 75/25 by family hash.
- If pairs run out before 15%, that is reported and the rule stays as it is.

## Leak checks, asserted in code
- L1: no family id, PMID, PMCID or registry id on both sides.
- L2: no held-out record among the linked records of a training family, and the reverse.
- L3: the class roster and the choice of rules are computed by a function that is given the training families only. The
  held-out class is not in the roster.

## Checks on the result, declared now
- Repeat with exact name matches only.
- Repeat the protocol split with placebo not counted as a drug in pairs.
- Hand check of 50 random mappings, drawn with a fixed seed.
- Planted case: a small made-up data set where two equally supported rules must disagree on a known query. The counter
  has to find it, so that a zero can't come from a broken counter.

## What the count will be compared with
The number of held-out families with a real disagreement is the most that can show any effect. Ten paired seeds reuse
the same held-out families, so they do not add any. I will compute how many such families a family-clustered bootstrap
(2,000 resamples, protocol A7) needs before its 95% interval can exclude 0, first if every one of them favours the
same side, then for weaker effects.

## Amendment 1, before any real mapping or count

Made after reading a sample of the first 1,745 cached name lookups. No real mapping file existed, and the counting
script had only been run on made-up drugs and classes, so no count could guide these changes. The candidate rules,
queries, splits and definitions above are unchanged. Only the drug-name matching changed (mapping.py):
- After a match, the unused words of the term are looked up again. Before, "cyclophosphamide methotrexate
  flourouracil" gave one drug, which would have been a missing fact.
- In a spelling match, words shorter than 4 letters must be the same. Before, "coenzyme q" gave coenzyme A.
- Terms about blood, serum, monitoring, intake or consumption are refused ("blood glucose" is a measurement).

## Amendment 2, before any real mapping or count

Made after reading the non-exact matches among the first 2,122 cached lookups. Still no real mapping file and no real
count. Only mapping.py changed; the candidate rules, queries, splits and definitions are unchanged.
- Terms about devices and materials are refused ("carbon fiber post", "diode laser", "cotton-wool"), and so is "body
  water".
- A salt, element or material name alone no longer matches part of a longer term ("dermatan sulfate" gave sulfate).

## Amendment 3, before any real mapping or count

Made after reading frequent strings that got no drug in the first 2,000 or so cached lookups. Still no real mapping file
and no real count. Only segment.py and mapping.py changed; the candidate rules, queries, splits and definitions are
unchanged.
- A number joined to a name is kept ("coenzyme q10", "vitamin b12", "alfa-2b"). Before, it was cut off as a dose, which
  lost the drug or made it less specific. A dose glued to a long word ("simvastatin40 mg") is still removed.
- Letters and digits are compared as separate words, so "q10" equals "Q 10".
- No synonym list is added: a drug that approximate match doesn't find (for example "normal saline") stays unmatched, as
  protocol F17 says, and shows up in the hand check of unmatched strings.

## Amendment 4, before any real mapping or count

Made after reading the spelling, brand, short and partial matches among the first 2,909 cached lookups. Still no real
mapping file and no real count. Only segment.py and mapping.py changed; the candidate rules, queries, splits and
definitions are unchanged. This is the last change to the matching: errors found later are reported as the error rate
of the hand check and by checking each disagreeing query, not fixed by changing the rule.
- In a spelling match, every word must be close to a word of the name. Before, "elaeagnus angustifolia flower extract"
  gave lavender.
- HTML codes in the source text are decoded. Before, "&amp;nbsp;" gave the drug AMP.
- More measurement and procedure words are refused (such as "exhaled", "lowering", "surgery"), and "lead" and
  "ethylene" alone no longer match part of a longer term.
