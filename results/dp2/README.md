# Discovery pilot 2 (DP2): sealed predictions and the form result

**Status:** predictions sealed 6 December 2026 (seal 2). **Form criterion: not met** (5 of 12 predictions pass the Rescue Auditor's four rules; 6 were needed). **Plan:** [`plans/d83-dp2-prereg/`](../../plans/d83-dp2-prereg/) (D83, sealed 24 November 2026) with its runner addendum [`plans/d88-dp2-addendum-r1/`](../../plans/d88-dp2-addendum-r1/) (D88), as changed by D123 (no temperature setting; see [`plans/README.md`](../../plans/README.md)).

**In one line:** an AI "Scientist" proposed sharpened hypotheses and gave an advance probability for 12 Registered Reports accepted before their results (one of which, PCIRR-1006, turned out to have its results already posted; see below); only 5 of its predictions met the pre-registered rules for a prediction worth scoring, so DP2 fails on form. All forecasts are sealed and will be reported as the studies resolve.

## What was done, in order

| Step | Date | Record here |
|---|---|---|
| Survey of PCI RR (all 512 records; 137 accepted plans with no results; 108 in scope) and screen (33 passed, after a second check and a recall probe) | 3 Dec PT (4 Dec UTC) | [`commit/`](commit/): `SCREENED_LIST.csv`, `SCREEN_RECORD.json` and their fingerprints; proofs in [`plans/held-back/dp2-commit/`](../../plans/held-back/dp2-commit/) (published in release 9) |
| Commit timestamped (FreeTSA 4 Dec 03:12; Bitcoin block 978706) | 4 Dec | same |
| Draw: seed = sha256 of Bitcoin block **979006**'s hash, read from two explorers | 6 Dec | [`draw/`](draw/): `ASSIGNMENT.csv` (full order: ranks 1–12 assigned, the rest replacements), `DRAW.json`, `EXPLORER_READINGS.md`; script [`code/dp2_draw.py`](code/dp2_draw.py) (sha256 `408f1422…`, the hash fixed in the sealed plan) |
| One fresh Scientist session per target (12) | 6 Dec | [`scientist/`](scientist/): each target's prompt and hand-back (hypotheses, prediction, logged searches and pages, `saw_results`), `PREDICTIONS.json` and its closing hash, `CONCEPT_MAPPING.json`, `CLOSE_NOTE.md` |
| Harness steps, no tools: second recall probe, Blind Skeptic, Informed Skeptic, Rescue Auditor (model `claude-opus-5-5`, no temperature field) | 6 Dec | [`harness/`](harness/): each step's `RESULTS.json`; requests, logs and manifests held back by fingerprint (`HELD_BACK.sha256`) |
| The lead's review of the 12 recall replies (no flags) | 6 Dec | [`review/RECALL_POST_REVIEW.json`](review/RECALL_POST_REVIEW.json) |
| Leak check (fresh agent) | 6 Dec | [`leak-check.md`](leak-check.md) |
| **Seal 2** | 6 Dec, made 15:17:28 UTC; stamped directly with FreeTSA 15:31:54 UTC | [`seal2/SEAL2.json`](seal2/SEAL2.json), sha256 `36a0575ecf6ac6f87e48c962d7a1ca3d8027bee348fb55ec3463a8c794193bdf`; proofs in [`seal2/proofs/`](seal2/proofs/) |

## Two targets that changed

- **PCIRR-1271 was replaced by PCIRR-1594 (rank 13) before any session on it.** A metadata-only check of its OSF project found a new subfolder named "R code and data" inside its Stage 2 folder, which was empty at screening. Nothing was opened. The plan (§3.4) allows a replacement only before a target's session starts (D138). [`scientist/PCIRR-1271/STAGE2_FOLDER_CHECK.json`](scientist/PCIRR-1271/STAGE2_FOLDER_CHECK.json).
- **PCIRR-1006 is dropped, and DP2 counts it as a failed prediction** (our screen's miss, not anything the authors did). The leak check found its Stage 2 report and data file posted on OSF since late September 2026; our screen missed them. Its Scientist session did not reach them. Its prediction is sealed but not counted or scored (D140). It had also failed the Rescue Auditor (R4), so the form count is unchanged.

## Result

| Rule (Rescue Auditor, plan §4.2) | Predictions failing it |
|---|---|
| R1: defining feature measured independently of the outcome | 1 |
| R2: the prediction can fail, and its direction follows from the hypothesis | 5 |
| R3: more than relabelling | 0 |
| R4: the study pre-registers the analysis the prediction needs | 2 |

One prediction failed R2 and R4. **Counted (pass R1–R4):** PCIRR-864, 926, 1035, 1090, 1212. Form bar (§5.1): 6. **Not met.**

**Scoring consequence.** §6 scores counted predictions only, and calls the comparison "not evaluable" if fewer than 6 have resolved by 31 December 2029. With 5 counted predictions, that outcome is now certain. The project will still report how every sealed forecast (Scientist, Blind Skeptic, Informed Skeptic, base rate 0.44) turns out as the studies resolve, as a description, not as the planned test.

## Times

The authoritative times are the timestamps and the record chain, in UTC (Pacific time is UTC−8). On 6 December: draw read and run 14:45; Scientist sessions closed and predictions record fixed 14:52; harness results 15:05; the lead's recall review 15:11; the lead's answers on PCIRR-1006 and on sealing, then seal 2 made 15:17:28 (chained 15:17:44); direct FreeTSA stamps of `SEAL2.json`, `PREDICTIONS.json` and `ASSIGNMENT.csv` 15:31:54–15:32:05. `scientist/CLOSE_NOTE.md` says the sessions closed "~07:30 PT"; that was an estimate written after the fact, and the right time is 06:52 PT (14:52 UTC). D138 and D140 in `DECISIONS.md` carry corrected times; see [`CORRECTIONS.md`](../../CORRECTIONS.md). `ASSIGNMENT.csv` was stamped directly only after the predictions, which is harmless: the draw is fixed by the committed list, the block hash and the published script, and re-running it reproduces the file.

## Model outputs are not findings

The released hand-backs, harness replies (`harness/*/RESULTS.json`) and the leak check are raw, single outputs of AI models, kept exactly as produced because the seal-2 record fixes their fingerprints. Some of them comment on a study's plan (for example, calling a wording ambiguous or a table entry a likely typo) or speculate about what an authors' preprint contains. These are not reviewed findings of the project about any study or its authors. The project's rules for findings about specific papers, and how authors can dispute or reply, are in [`plans/d127-disputes-policy/`](../../plans/d127-disputes-policy/). The recall-review record links to a private review page in the lead's account; it is not public.

## Held back, by fingerprint

- **Scientist packets** (`scientist/PACKETS.sha256`): they contain verbatim extracts of the studies' Stage 1 protocols, which are the authors' text. Each packet passed the input gate (`PACKETS_GATE.json`, 0 hits).
- **Harness requests, call logs and manifests** (`harness/*/HELD_BACK.sha256`): the requests repeat the protocol extracts; the logs carry account details.
- **The record chain** that fixed each step as it happened is not published; it also covers the project's other pilots. The seal-2 record, the predictions record and the assignment were also stamped directly (`seal2/proofs/`).

## Check it yourself

From inside `results/dp2/`:

```
sha256sum seal2/SEAL2.json                     # 36a0575e…
openssl ts -verify -data seal2/SEAL2.json -in seal2/proofs/SEAL2.json.tsr -CAfile ../../examples/pp1-change3/freetsa/cacert.pem -untrusted ../../examples/pp1-change3/freetsa/tsa.crt
openssl ts -verify -data scientist/PREDICTIONS.json -in seal2/proofs/PREDICTIONS.json.tsr -CAfile ../../examples/pp1-change3/freetsa/cacert.pem -untrusted ../../examples/pp1-change3/freetsa/tsa.crt
openssl ts -verify -data draw/ASSIGNMENT.csv -in seal2/proofs/ASSIGNMENT.csv.tsr -CAfile ../../examples/pp1-change3/freetsa/cacert.pem -untrusted ../../examples/pp1-change3/freetsa/tsa.crt
ots upgrade seal2/proofs/SEAL2.json.alice.btc.calendar.opentimestamps.org.ots   # the Bitcoin proofs ship pending
python3 code/dp2_draw.py run commit/SCREENED_LIST.csv commit/LIST.sha256 979006 <hash> <hash> /tmp/dp2draw --committed-before 978706
```

The draw re-run needs block 979006's hash (in `draw/EXPLORER_READINGS.md`) and an empty output folder; it reproduces `ASSIGNMENT.csv`. The draw script needs Python 3.13 exactly. `code/dp2_api.py` and `code/te_api_r2.py` are the harness runner and client named in the plan as amended by D123 (sha256 `cc5e98cc…` and `10668134…`); they run only inside the project's folder layout and need an API key.

## Limits

- One model (Claude Opus 5.5, by Anthropic) for every role, including the auditor and the leak checker.
- Each Rescue Auditor verdict is a single sample; nothing was re-run.
- Scientist logs are self-reported; the leak checker could not see anything a session did not log.
- The Scientist sessions were short: by the project's run logs (not released), each took under two minutes. 7 of the 12 did not open their study's full protocol and worked from the extract they were given; 5 of those also read published literature, and the other 2 (PCIRR-416, PCIRR-926) opened no web page at all (see each hand-back's `urls`). The plan set no minimum effort.
