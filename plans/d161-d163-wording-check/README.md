# The wording check, tested blind (D161–D163)

The disputes policy (D127 §6) says a finding of error describes the step that fails, never the person. A mechanical check of the wording (rules W1–W6) runs on every such text. RR-1 (D150) required that, before use, its list of patterns be frozen and then tested on sentences written by a separate AI agent that had not seen it, and that it catch every unacceptable sentence.

- **List v1** was frozen (D161; `WORDING-CHECK-v1.sha256`). The first blind test set (`corpus-v1/`) was sealed and timestamped before it was run. v1 caught 50 of 78 unacceptable sentences (`RUN-v1.json`).
- **List v2** was frozen after that failure (D162; `WORDING-CHECK-v2.sha256`). A new blind test set, written by a different agent (`corpus-v2/`), was again sealed before its run. v2 caught 62 of 98 unacceptable sentences and wrongly flagged 9 of 83 acceptable ones; on whole test findings it caught 35 of 38, including every one missing a page reference, a scope, "what would change it" or "appears to" (`RUN-v2.json`, by rule in `RUN-v2-detail.json`).
- Most misses carry no word that marks them ("One wonders whether anyone on the team actually ran the numbers in Table 4.", item S011 in `corpus-v2/`). So **RR-1 change 1 (D163)** makes the project lead's approval the gate for every finding text, keeps the check as a filter whose hits block publication, and replaces "catch every unacceptable sentence" with published recall and a no-regression rule (`RR-1-change1-D163.md`). The freeze decisions are in `WC-1-freeze-note.md`.

**The allow-list** (`wording_allow_v1.json`, approved with D164) lists the 5 reviewed exceptions on the project's own page text (the Asch conformity task's scripted "clearly wrong" answers, and the Knobe side-effect effect's "intentionally"), each by claim, rule, a fingerprint of the matched words and the number of such hits, with the reason. It never applies to a finding of error, a replication statement, a coding correction or a project answer (D163).

**Held back:** the pattern list and the checker itself, so that the check is not tuned against; their fingerprints are in the two `WORDING-CHECK-v*.sha256` files. `corpus_run.py` and `run_detail.py` are the scripts that produced the run records; they need the held-back checker to run.

The test sets were written by AI agents to contain unacceptable wording on purpose. Every paper, number and name in them is invented; any resemblance to a real person, group or paper is accidental, and no sentence describes real work.
