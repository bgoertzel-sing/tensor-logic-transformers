# P2c design: a rule head inside a language model, for the Gate 2 runs

Written before the code (e2821fb); revised while coding, before any result: rows 2 and 9, the cache size, the soft head's Phi, the manifest. `gate2/PROPOSAL.md` parts (b) to (f) and (h) bind it. Nothing here is trained yet, and P2a's
results were known when it was written. "Open" marks a choice the paper or the proposal leaves to us.

**Data path.** Text -> frozen layers 1 to 18 -> states at layer 18 -> grounder -> facts (true / false / unknown) -> one
rule -> write-back into layer 18 -> frozen layers 19 to 24 -> yes or no for each candidate.

**Prompt.** Passage (at most 512 tokens), then a roster line for each entity, then the question and its candidates (at
most 128 per part). A decoder reads only backwards, so a roster line's last token has seen the whole passage. The passage and
roster are shared by all questions of a study. With verified facts, the ordinary transformer gets the facts as
sentences in place of the passage.

**Grounder.** At most 32 slots per study, one per roster line, each read at its line's last token. Two projections (head
and tail) and one scorer per relation give P(true), P(false), P(unknown) for every type-valid pair. Predicted:
`receives`, `classOf`, `cI`, `cC`, `polarity`, `timeOf`. Given with the entities, as in P2a: `armOf`, `endpointOf`,
`reportOf` and the display relations. A pair the facts file doesn't list is unknown, not false.

**Rule head.** The bank is every type-valid program of the verified Eq. 12 head. It is scored by `tlt.head` with one
operation per slot and exported by `tlt_export`, both unchanged. Hard order: fewest inexact training answer sets, then
fewest steps, then greatest breadth (returned candidates over training questions). F3b is run beside it as a cross-check
on the same facts, not inside the timed runs.

**Write-back.** For candidate y, Phi(y) = (the rule fired, y was returned), squashed as in Eq. 19 with beta 8 and
kappa 0.5. A small network W maps Phi to the model width and adds it to the layer-18 state of a **fixed answer prompt
that contains no passage, question or candidate name**. The frozen upper layers then say yes or no. So the only thing
that reaches the answer is Phi, and Phi has three possible values, which are exported with the rule. W is trained to
repeat what the rule returned, not the gold answer: otherwise it could learn "say yes when no rule fires".

**What this costs.** Eq. 18 adds the update to the passage's own state. That state could carry the answer past the rule,
which is what the order calls useless. The price: the upper layers can't add anything to the rule, so rule head
against output-only adapter only tests whether the write-back works.

**The other systems.** All answer by the same frozen yes-minus-no score, cut at 0.
- *Soft head* (secondary): Eq. 7 over the same bank, weakness off or on. A candidate is returned if its mixed score is
  above 0.5; the log loss is read from the mixed score, as in P2a.
- *Output-only adapter:* same facts and rule; a small network turns Phi into a number added to the fixed prompt's score.
- *Dense head:* same grounder; for each candidate, a network over all slots sees each slot's relation probabilities to
  the two anchors and the candidate, sums over slots, and writes into the same fixed prompt.
- *Ordinary transformer:* low-rank updates on the attention inputs of layers 19 to 24, reading the cached states of the
  whole prompt; the score is read at each candidate's last token.

**Trainable parameters.** Low-rank updates come in the coarsest steps, so they set the budget: rank 8 with verified
facts (196,608), rank 16 with predicted facts (393,216). The grounder takes about half of the second. The width of W, of
the adapter's network or of the dense network is then solved to land within 2%; the code refuses a run outside that.

**Cache.** Layer-18 states in 16-bit: 896 tokens per study, 128 per question. Upper bound for training: 3,446 studies
and 11,755 questions, 9.4 GB per base (proposal: 13.0). Held-out states are made only after the checks pass, in place of
the training cache. The code computes the size first and refuses above the cap or beside another cache.

**Before held-out data.** Part (f) as one command. It writes a pass file with the checksums of the config and every
run. Without a valid one, the process itself refuses to open any held-out file. After the first held-out read,
training and the checks refuse to run again for that base. The makers of the files run `manifest.py` once when they put
them in place: it records checksums and entity counts, so an oversized held-out record is known before training.

| # | Open choice | Taken | Reason |
|---|---|---|---|
| 1 | layer | 18 of 24 | the paper reads an upper layer; three quarters leaves six layers to read the write-back; same for both bases |
| 2 | rule bank | all Eq. 12 programs, positive literals, without `reportOf` and `evidenceSpan` (where a fact came from, not a premise) | the only bank the verified head and exporter can express; the gold rules have three literals. 15 outcome, 14 class and 57 arm rules; the paper's 32 to 128 would need made-up relations |
| 3 | what the answer may depend on | Phi only | the order's first "useless if" |
| 4 | gradient from answers to the grounder | none; relation labels only | it could otherwise store answers in a relation no curator stated |
| 5 | true / false / unknown | at least 2/3 for true or false, else unknown | P2a's cut |
| 6 | facts for selecting a rule | 5-fold, out of fold by family | P2a's method; facts from a model that saw the family look too good |
| 7 | loss, soft head | cross-entropy, tau 0.1 | the F3 loss; at tau 1 the prior can outweigh a mean loss |
| 8 | training length | fixed epochs, last step kept, no early stop | nothing is left to choose later |
| 9 | more than 32 entities | the file is refused; its makers split the study into records | an entity dropped here would make mark (b) 1 fail for a reason that isn't the head's |
| 10 | same meaning (part f, 1) | equal as logical queries, given that some relations have one value | identity steps and repeated literals are not new rules |
| 11 | display reorder with predicted facts | the rule's answers on fixed facts must not change; the flip rate after re-reading a reordered roster is reported | grounder noise is not a display rule |
| 12 | interval in (b) 3 | difference averaged over the 10 seeds, 10,000 family resamples | one test per base, as written |
| 13 | questions | outcome, class and arm; time questions only if `timeOf` is gold | protocol B3.3 and P2a |
