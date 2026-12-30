# Packets and a proposal of who reads what

38 packets, each a folder and a zip (`zips.tsv`: size and SHA-256). All are blank. Every packet holds the rules, a viewer, a
format check, blank sheets and the article texts. Save the sheets after every article: a full packet is about 3 MB of
text, more than fits in one context.

| packets | content | per full packet | zip, each | time per full packet (estimate) |
|---|---|---|---|---|
| EI-A-01 to 26 | pass A, 3,331 articles | about 130 articles, 500 prompts | 1.0 to 1.4 MB (26: 0.4 MB) | 10 to 20 min |
| EI-B-01 to 06 | pass B, 660 sample articles | about 130 articles, 500 prompts | 1.1 to 1.3 MB (06: 2 articles, 0.03 MB) | 10 to 20 min |
| LP-A-01 to 04 | later panel, curator A | 25 trials, up to 125 prompts | 0.6 to 0.7 MB | 4 to 8 min |
| LP-R-A-01, 02 | reserve, 25 and 5 trials | only if a trial is replaced | 0.7 and 0.1 MB | under 1 min per trial |
| LP-B-01 to 04 | later panel, curator B | made from A's finished prompt texts | about as LP-A | 4 to 8 min |

**Basis of the times.** They are estimates for an AI agent at protocosmo2's pace, not for a person. A full EI packet needs
about 56,000 characters of sheet entries, roughly 22,000 tokens. At about 7.25 s per 1,000 tokens that is under 3 minutes;
lookups and working notes are taken as two to three times that. Reading 3.4 MB of text in 30 to 60 steps is taken as 5 to 10
minutes more. For comparison, P1d's first pass covered 198 families (1.6 MB of excerpts, two pointers each) in 9 minutes.
No packet has been timed, and other agents' pace is unknown. Time the first packet.

## Proposal: four readers
| reader | reads | time (estimate) |
|---|---|---|
| 1. protocosmo2 (pop-os) | EI-A-01 to 13 | 2 to 4.5 h |
| 2. protocosmopopos (pop-os) | EI-A-14 to 26 | 2 to 4 h |
| 3. an agent on vm2 | EI-B-01 to 06, then LP-B-01 to 04 | 1 to 2.5 h |
| 4. an agent on vm3 | LP-A-01 to 04, and reserve trials if needed | 15 to 35 min |

- Nobody reads an item twice: reader 3 gets no EI-A and no LP-A packet, readers 1, 2 and 4 get no B packet.
- Reader 3 must not have access to the evidence folder or to pass A's sheets. On vm2 it gets only its zips.
- Which agent runs on vm2 and vm3 is the chief of staff's choice. Readers on the same model family agree more easily than
  two people would, so a different model for reader 3 is better.
- LP-B can only be made after LP-A is finished: `python3 build_later_packets.py --b A_DIR`.

## Getting packets to vm2 and vm3
Send the zips only, never the folder: vm2 needs EI-B-01 to 06 (6.2 MB together), later LP-B-01 to 04 (about 2.6 MB). vm3
needs LP-A-01 to 04 (2.6 MB) and, if a trial is replaced, LP-R-A-01 and 02 (0.8 MB). All are small enough for a hive or chat
attachment. The receiver compares the SHA-256 with `zips.tsv`. Finished sheets come back as `arms.tsv` and `prompts.tsv` per packet.
EI-A filled sheets must not be put into `packets/`.

## After the reading
1. Each reader runs `python3 trial_score.py check .` in the packet.
2. When pass B is finished: `python3 add_ei_polarity.py FILLED_A OUT_A` adds the EI polarity to pass A.
3. `python3 trial_score.py ei --a OUT_A --b FILLED_B --families ei/articles.tsv --out gold.json`, and the same with `later`.
