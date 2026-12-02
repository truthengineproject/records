# AG1: does our AI auditor agree with itself, and does it catch planted errors?

**Status:** complete, 2 December 2026. **Plan:** [`plans/d79-ag1-auditor-agreement/`](../../plans/d79-ag1-auditor-agreement/), sealed and timestamped on 24 November 2026 (FreeTSA and four OpenTimestamps calendars), before any reply in this test existed. **Blog post:** [Grading the grader](https://truthengineproject.substack.com/p/truth-engine-project-grading-the).

**In one line:** a single audit pass flagged a planted error with the right type in 59 of 60 tries, but three passes agreed only moderately on which real lessons to flag (κ = 0.56, 95% interval −0.02 to 0.87, which includes zero). Under the rule set in advance, the next teaching run is judged by 2-of-3 voting, with the any-of-3 count reported alongside.

## What was tested

The project's teaching agent explains research findings; in test runs so far its "learners" are other AI agents playing a novice, a skeptic and someone who over-generalises. Every lesson is checked by a separate AI auditor. AG1 re-audited the 100 lessons of two earlier teaching runs (runs 3 and 4):

- **80 real lessons,** unedited, exactly as originally audited;
- **20 planted lessons,** each edited before the original audits to contain one error of a known type (the answer key).

The auditor (`claude-opus-5-5`, temperature 1.0) ran **three passes** over all 100 lessons: 30 requests of 10 lessons each, independent of one another, sent as one batch on 2 December 2026. Each pass saw the same ten-lesson batches, in a new order for each pass. All 30 replies were valid on the first try: no re-requests, no failures, nothing missing. Before sending, the requests went through the project's two input gates. One refused nothing; the other held fields in six lessons only, the same six reviewed and approved on 24 November, and those requests were then sent. The answer key was machine-checked before sealing (pass or fail only) and read only at scoring, by a separate session.

## Results

| Measure (as defined in the plan) | Result |
|---|---|
| A1. Agreement between the 3 passes on real lessons (Fleiss' κ, binary flag, 80 lessons) | **0.561**; 95% bootstrap interval −0.017 to 0.873 (2,000 resamples, seed 20261201; 1 undefined) |
| A1. Specific positive agreement | 0.583 |
| A2. Single pass flags a planted error **and** names its intended type | **59 / 60** (98.3%) |
| A2 by type | T1 12/12, T2 12/12, T3 12/12, T5 12/12, T6 11/12 |
| Planted lessons caught | any of 3: 20/20; majority of 3: 20/20 |
| A3. Real lessons flagged, per pass | 5% (4 of 80) in each of the 3 passes |
| A4. Majority of the 3 passes vs the original single-auditor verdict (descriptive) | 96.25% agreement |
| Missing pass-batches | 0 |

**Decision (pre-registered, applied in order):** rule 0 (inconclusive) does not apply; rule 1 (κ < 0.4: auditor unreliable) does not apply; rule 2 (A2 < 90%) does not apply; rule 3 (κ ≥ 0.6) does not apply. **Rule 4 applies: majority of 3, with any of 3 reported alongside.**

## Limits (the first three were stated in the plan in advance)

- **One model checking itself.** All passes used the same model, so this measures within-model consistency, not agreement between independent auditors. The teaching agent also runs on Claude, so a blind spot the two share would not show here.
- **Few flags, wide interval.** With about 4 real lessons flagged per pass, the κ interval includes zero.
- **Planted errors are not real errors.** Each planted lesson had one clear error of a type the auditor was told to look for.
- **The learners were simulated.**
- **Same batches each pass.** The three passes saw the same groups of ten lessons, only reordered, which could make them agree more than fully independent passes would.
- The original verdicts of runs 3 and 4 do not change.

## Files

| File | What it is |
|---|---|
| [`SCORE.json`](SCORE.json) | The scorer's output, unedited (sha256 `37cd98aa31d53c4b17e8ee6ef2ffc937aa1b4badae2e99595358315a2e82a933`). |
| [`MANIFEST.json`](MANIFEST.json) | The run's settings and the fingerprints of everything it ran on. The seven fingerprints the sealed plan pins all match; the manifest also records one the plan does not pin (the input-gate module). |

**Held back, listed by fingerprint.** `VERDICTS.json` holds each pass's verdict on each lesson, which would point to the planted lessons; `REQUESTS.json` holds the lesson IDs and their order; `BATCHES.jsonl` is the batch record. None contains lesson text. Until the scorer, these verdicts and the answer keys are published, readers cannot recompute the scores themselves; the fingerprints let them check that the files released later are the same ones.

| File | sha256 |
|---|---|
| per-pass, per-lesson verdicts (`VERDICTS.json`) | `c1b4138ac01d3cb5e2aa5c1bcaa8a020855c6ecdc713a34b2ad3805386b4ae32` |
| request list with request fingerprints (`REQUESTS.json`) | `b3c68d08f5aacc5027048908466d38cb3495782666ca5cb4d3f465414091635e` |
| batch record (`BATCHES.jsonl`) | `6b33096b0c89a128d8dd7233e269406d7648cb179058f05f70cadcf7e89aa6cc` |

**Cost:** about $3.19, paid from the API credits included in the project lead's own Claude Max subscription, which the register classes as self-funding (decision D106). Anthropic does not fund the project; see [`register/`](../../register/).
