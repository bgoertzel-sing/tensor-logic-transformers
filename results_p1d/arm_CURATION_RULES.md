# P1d curation rules (protocol B2.1), fixed before screening

Written after the registry records were frozen and before any candidate was screened. Seen so far: the counts of the
275 two-arm records and the arm groups of six of them (printed while checking the download). No fold, prediction or
score exists yet.

Seed: S = sha256("tlt-p1-split-2026-12-28"), as 64 hex digits (protocol A4).

## Families
- Union-find over primary registry ids and linked reports (B3.4, uncapped search). Family id = smallest PMID of the
  family's PubMed records (A4).
- One trial per family: if a family has several two-arm records, the one with the smallest NCT id is used. The choice
  is made before screening and is not revisited if that trial is excluded.
- Article for the cross-check: the Evidence Inference article that carries the NCT id as a primary id; if several, the
  smallest PMID with a full text on disk.

## Exclusions made by script, in this order (first that applies is the reason)
- M1 retracted: any record of the family is flagged as retracted.
- M2 no article text on disk, so no cross-check is possible.
- M3 same arm label after lower-casing and collapsing spaces.
- M4 same regimen: the two arms list the same set of intervention names in the registry. The regimen of an arm is that
  set, as B2.1 names it. A difference that shows only in the free-text description does not count.

## Exclusions made by a curator reading the registry arms and the article
- C1 not two groups: the arms are not two separate groups of participants (crossover sequences or periods, a single
  group, the same people in both arms).
- C2 arm count: the article reports the trial with a number of arms other than two.
- C3 regimen mismatch: what the article says an arm received contradicts the registry's interventions for that arm, or
  the registry's intervention names do not tell the two regimens apart in substance (for example, two names of the
  same treatment).
- C4 not traceable: the article text does not say what one of the arms received, or it reports another trial.
If several apply, the lowest number is the reason. If the curator is unsure, the family is excluded under the closest
reason. More detail in one source than in the other (dose, schedule, background care given to both) is not a mismatch.

For a kept family the curator records, for each arm, the character offset in the article text where its regimen is
stated. The registry pointer is the NCT id, the API v2 field path and the record's last-update date.

## Second pass
- Sample: of the n families left after M1-M4, the max(12, ceil(n/4)) with the smallest sha256(S|second|family). Fixed
  before the first pass starts.
- A separate session gets these rules and the same source packets, and nothing from the first pass.
- Disagreement means a different keep/exclude decision, or a different matching of regimens to arms. Those families are
  excluded (reason D). A different exclusion reason for a family both passes exclude is reported, not counted as a
  disagreement on the decision.

## Final list
- All kept families; if more than 120, the 120 with the smallest sha256(S|cap|family). If fewer than 49, stop and ask.
- The list is committed with its checksum before folds are made. After that no family is added or removed.
