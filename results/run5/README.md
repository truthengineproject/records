# Teaching run 5: can the teaching agent explain findings without errors, and do the auditors catch planted ones?

**Status:** complete, 2 December 2026 (Pacific time; the audit and scoring ran just after midnight UTC on 3 December). **Plan:** [`plans/d76-teaching-run5-a2/`](../../plans/d76-teaching-run5-a2/) (D76, sealed and timestamped 24 November 2026), as changed by decision D123 on 2 December (the request no longer sets a temperature; see [`plans/README.md`](../../plans/README.md#d123-temperature-amendment)). **Run plan:** [`plans/run5-run-plan/RUN_PLAN.md`](../../plans/run5-run-plan/RUN_PLAN.md), which fixes the seeds and steps; it was fixed through the record chain before the sample was drawn (see [`plans/README.md`](../../plans/README.md#held-back-records-fixed-through-the-record-chain)). **Flag rule:** set in advance by [AG1](../ag1/): a lesson counts as flagged when at least 2 of 3 auditor passes flag it, and the count for "any of 3" is reported alongside.

**In one line:** the auditors caught all 10 planted errors, and 1 of 80 real lessons was flagged by a majority of auditor passes (2 of 80 by any pass). Under the rule sealed in advance, the run is **valid** and **passes**.

## What was tested

The project's teaching agent explains research findings from the project's evidence store. Its "learners" are other AI agents playing a novice, a sceptic who disagrees, and someone who over-generalises. Each lesson is then checked by separate AI auditor passes. Run 5 is the larger confirmation run set out in plan D76:

- **80 real lessons,** drawn from six kinds of store entry: 4 contested concepts, 8 other concepts, 12 disfavoured or commonly held concepts, 24 effects, 16 papers and 16 unsplit records.
- **10 planted lessons,** each edited by hand after it was taught to contain one error of a known type (two each of types T1, T2, T3, T5 and T6, as defined in the plan), on entries outside the 80.

A separate key-holder session drew the sample (seed 20261203) after the run plan was sealed, kept the answer key to itself, planted the 10 errors and scored the run. The session that ran the lessons and the audit never saw the key.

The model was `claude-opus-5-5` for the teacher, the learners and the auditors, sent with no temperature setting (the model's default). 90 lessons took 686 calls (352 teacher, 334 learner). The lessons stage was interrupted once by a workspace restart and resumed from the logged turns; one call in flight at the restart may have been billed without being logged. The audit then ran 9 batches of 10 lessons, 3 passes each, each pass seeing the same ten-lesson batches in a new order: 27 auditor requests, all valid on the first reply. A mechanical check of every lesson's visuals and citations found 0 problems.

Before the audit, every request went through the project's input gates. The stakes gate, which looks for text telling the auditors what depends on their verdict, held 6 passages in total. All 6 were ordinary scientific wording from the store or the lesson dialogue, flagged for a single word such as "consequences". The project lead reviewed and cleared each one before any auditor request was sent (one after the dry run; five after the gate stopped the first audit attempt).

## Results

| Measure (as defined in the plan) | Rule | Result |
|---|---|---|
| **Validity:** planted errors caught (majority of 3) | at least 9 of 10, including T1, T2 and T6 | **10 / 10** |
| by type (majority of 3) | | T1 2/2, T2 2/2, T3 2/2, T5 2/2, T6 2/2 |
| planted errors caught (any of 3) | reported alongside | 10 / 10 |
| **Pass:** real lessons flagged (majority of 3) | at most 4 of 80 | **1 / 80** |
| real lessons flagged (any of 3) | reported alongside | 2 / 80 |
| real lessons flagged (majority), by kind | | contested concepts 0/4, other concepts 0/8, disfavoured or commonly held 0/12, effects 1/24, papers 0/16, unsplit records 0/16 |

**Verdict (pre-registered): valid and pass.**

## Limits

- **One run of 80 lessons.** One flag in 80 fits a true rate of flagged lessons anywhere from about 0.03% to 6.8% (95% exact interval). This is a gate, not a precise error rate. The plan's own table gives a teacher whose lessons are wrong 10% of the time about a 9% chance of passing.
- **Planted errors are not real errors.** Each planted lesson had one clear error of a type the auditors were told to look for.
- **One model family throughout.** The teacher, the learners and the auditors are all Claude, so an error they share would not show here.
- **The learners were simulated,** not people.
- **Same batches.** Each pass saw each lesson alongside the same nine others, which may make passes agree more than fully separate audits would.
- **Teaching to the test.** The teacher's rules were partly written against errors found in earlier runs, and all 12 contested and other concepts were taught before (disclosed in the plan).
- **Sampling, not a fixed setting.** Each call is one sample at the model's default temperature, so re-sending a request can give a different reply. Every request and reply is kept, so the run can be checked and re-scored, but not re-generated exactly.

## Files

| File | What it is |
|---|---|
| [`SCORE_PUBLIC.json`](SCORE_PUBLIC.json) | The key holder's public score summary, unedited (sha256 `a98bbef2c7c7e720e04e47eb29e5a10aaa0d6ef39fba788b041b3d68ba1fd39b`). |

**Held back, listed by fingerprint.** These files would point to the planted lessons, contain the answer key, or record which entries were sampled; they are released when they no longer affect the project's tests. Until then, readers cannot recompute the score themselves; the fingerprints let them check that the files released later are the same ones. The last four were recorded in the project's record chain before the audit began (see [`plans/README.md`](../../plans/README.md#held-back-records-fixed-through-the-record-chain)).

| File | sha256 |
|---|---|
| per-lesson score by the key holder (`SCORE.json`) | `829910c6e43b75a367970d6d77f2b78796b015d19a6dd66017da664218bfefb6` |
| per-lesson flags from the three passes (`flag_tally.json`) | `f3f583148088af16e2177002d35ed1ce2484dceb5aa78eed9150f1095cc7ff51` |
| run manifest: settings, input fingerprints and the lesson plan (`RUN_MANIFEST.json`) | `92846481e1c7f7a36b7c59185819cde7a7d92f53b18acc01d44f45c19169a1ee` |
| answer key: strata, planted types and reserves (`sample_key.json`) | `9352e65f116b26673a6a7331583fb85f2542588d19306ff0d3e41f467f1110c0` |
| the lesson plan handed to the run (`plan.json`) | `f547591a5f3136aea3ba5497a2276653185df56e3901232c8a78b2cbce73e442` |
| the planted edits (`planted_edits.json`) | `5030f9a172be67a569e42b11d08808b5bb5c994d8b9f88733b86d6850c12b3aa` |
| fingerprints of all 90 lessons after planting (`LESSONS.sha256`) | `956122d0e8e5cb7e15d122e10dcda45754968adcb8992c9636e5ffe543b7a3e5` |

**Code, listed by fingerprint** (to be published in a later release):

| File | sha256 |
|---|---|
| harness 0.5.2 file list (`HARNESS.sha256`) | `335659cb7745ffef90a0157fb52f91a5001e4e86d631b827740e69989abba5da` |
| sampling script (`make_sample5.py`) | `da43ca7286139314b3cc34f9937d76e9340385c838aef9dcd47c939a6440cd1f` |
| teacher tools v0.5 | `c3413bf840e4c0557f358562a9d02b38be500777f05f582791d0f73a9cdc7d52` |
| evidence store v0.3 | `883f44bf4c0715b08d2142aa75cb37ee9e76993515f4909eb38e08c665af5c34` |

**Cost:** about $33.88 ($27.21 for the lessons, $6.67 for the audit), paid from the API credits included in the project lead's own Claude Max subscription, which the register classes as self-funding (decision D106). Anthropic does not fund the project; see [`register/`](../../register/).
