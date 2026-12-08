# RR-1 change 1: the wording check is a first filter; the lead's review decides (WC-2)

**Status:** RATIFIED (D163, the lead, 2026-12-07): "Ratify, as recommended" (§4 Q1–Q5 as recommended). Text v2 = v1 plus the fresh check `records-audit/rr1-change1-check.md` (RATIFY WITH LISTED AMENDMENTS, 0B/8M/5m; W-1 to W-13 applied, not re-checked; see §5).

**How it came about:** the lead chose this direction on 2026-12-07 ("Amend RR-1: human review (Recommended)") after two blind corpora failed.

**What it amends:** sealed RR-1 (D150, SEAL `ff990efa…`):
- §7.1, the scope and the open kinds;
- §7.3, the pass rule and the published limit;
- §7.4, the approving row;
- §9 Q3.

The sealed text is not edited: this change is read with it (an errata re-seal note, as D152).

## 1. Why

RR-1 §7.3 required that "every bad item is caught by the rule it breaks" on a corpus written by a fresh agent that has not seen the list. Two such corpora were written. Each was sealed and timestamped before its run, and both failed.

| Corpus | List | Part (i) sentences: bad caught / good flagged | Part (ii) whole texts: bad caught / good flagged |
|---|---|---|---|
| v1 (`46e2eae2…`, 15:15:36 PT) | v1 `5183c54e…` (D161) | 50/78, 2/67 | 33/36, 2/36 |
| v2 (`0f5d3348…`, 15:36:04 PT) | v2 `68435165…` (D162) | 62/98, 9/83 | 35/38, 1/37 |

**What the misses are:** most carry no word that marks them, for example:
- "One wonders whether anyone on the team actually ran the numbers";
- "Nice try, but…";
- "Theorem 1 is false";
- "An honest report of Table 2 would have given p = .042".

**What the false flags are:** mostly research topics, such as misconduct reporting, dishonesty or plagiarism detection.

**What follows:** patching the list after each corpus fits that corpus and raises false flags. RR-1 §7.3 already says the check "cannot catch every characterisation. Human review (D127 §7) and FC-F (FC-1) remain the main defence." This change makes that the rule.

**v2's detailed run record** (`phase2_corpus_blind_v2/RUN-v2-detail.json`, `b8ad5e03…`, chained; written by `run_detail.py`, `3b7af9f2…`):

| Set | Part (i) by rule | Part (ii) by rule | D127 §6 items in it |
|---|---|---|---|
| corpus v2 (blind to v2) | W1 51/82, W6 11/16; good 74/83 pass | W1 6/8, W6 5/6, W2 7/7, W3 6/6, W4 6/6, W5 5/5; good 36/37 pass | "Never say" 9/9 caught. "Say"-based items: 15/16 pass; the one flagged (T001, W1-01) says "the p-value appears to be misstated" |
| corpus v1 (a regression set for v2; not blind to it) | W1 65/65, W6 13/13; good 65/67 | W1 7/7, W6 6/6, W2–W5 23/23; good 34/36 | "Never say" 11/11; "Say" 15/15 |
| red-team sets (regression) | W1 103/103, W6 16/16; good 126/128 | W2–W5 62/62; good 18/18 | "Never say" 3/3; "Say" 13/13 |
| D127 §6's own examples alone | "Never say" 6/6 caught | "Say" 6/6, no W1 or W6 hit | — |

## 2. Changes

### C1. The decision is the lead's (amends §7.1, §7.4)

- **Findings of every kind:** no text of the six D127 §6 kinds is shown without the lead's approving review row for that exact text and the claim's current version. This covers the open kinds (replication statements and coding-correction notices) as well as the four D127 §7 kinds. Those four still also need the latest FC-F PASS for the finding and the seven-items flag (§7.4 (c), (d), unchanged).
- **The approving row (W-4)** has:
  - `who = 'lead'` and `what = 'approve finding <id>'`;
  - a D-number;
  - the text's sha256 and the current `claim_version`;
  - a reason (`why`) stating (i) that the wording-check result and, for the D127 §7 kinds, the latest FC-F report were read, and (ii) any conflict of interest, or "none".

  The lead's review script runs the wording check on the text and shows its hits before the row is written.
- **A refusal** is a row with `what = 'refuse finding <id>'` and a reason.
- **Publication:** for each finding first shown, the approving row's id and D-number are published with its FC-F report (FC-1 §5).
- **Audit:** each quarter, a fresh agent re-reads a random sample of at least 10 approved texts (or all, if fewer) against D127 §6, and its report is published. A wording defect it finds goes into the corrections log and withdraws the text until it is reworded and approved again.
- **An open-kind text with no approving row (W-3)** is omitted, not a build stop:
  - It is listed in `BUILD.json` `findings_omitted` with reason `review`, and the builder names it for the lead.
  - A wording hit in an open-kind text still stops the build (C2).
  - The corrections-log entry for a coding correction is published in the records repository whatever the review state, so the correction stays public (D127 §4).
  - The lead approves or rewords each such text within the route A limit (30 days, D127 §4). A missed limit is logged and reported in the quarterly figures.
  - **While the lead is away** (D127 §4), such texts stay omitted, builds continue, and the disputes-page absence notice says so.
  - The teaching renderer omits only the unapproved text and shows no line for it.

  This replaces RR-1 §7.1's "A failure in a non-gated text fails the build, never omits the text" **for a missing approval only**.
- **Fixed renderer texts:** status-line templates and other fixed renderer texts change only by a listed, screened renderer change that the lead reads and approves by its D-row.
- **Project answers** stay written and reviewed by the lead (§7.2), and are never allow-listed (C2).
- **Teaching and answer-layer prose about a finding (W-13)** is not reviewed by the lead. It is governed by TA-1 §4a, the T6 audit type and the scope audit of v0.4.1 (RR-1 §6), and C4 says so.

### C2. The pattern check stays, as a first filter that blocks (amends §7.1)

- W1–W6 still run on every text of the six kinds and on the claim-page texts RV-6 §5 lists, as now (D161 reading 4). The methods text in C4 is screened as a listed site change (W-9).
- A hit still withholds a gated finding, and still stops the build for any other text.
- **The only exception is the allow-list** (`wording_allow_v1.json` and its successors), and **only for project-written page text**: status lines, scope, history, notes and contest text (W-2).
  - Each entry names one claim, one rule, the sha256 of the exact matched words, and the number of such hits on that page, with a reason.
  - An entry is added only by a lead D-row after the Architect proposes it.
  - **No entry ever applies to a text of the six D127 §6 kinds or to a project answer.** A finding or answer that the check flags is reworded. (The renderer's gate does not consult the allow-list.)
  - The list is published in the records repository with its reasons, and its hash is in `BUILD.json`.
  - v1 (5 entries) takes effect only when the lead approves it (RV-6 §7 Q5).
- The lead may approve wording the check misses. The check never approves wording.

### C3. The pass rule (replaces §7.3's pass rule and the D150 answer to §9 Q3)

For each frozen list, on each blind corpus written as §7.3 says, scored as errata §27 says (a W6 item caught by W1 counts as caught):

- **(a)** D127 §6's own "Never say" sentences are all caught and its own "Say" sentences all pass, each alone and wherever a corpus uses one verbatim. Variants written in their style are good or bad items under (c).
- **(b)** W2–W5 catch every bad item that breaks them. These are presence rules, so the check can be complete.
- **(c)** For W1 and W6, the share of bad items caught and of good items flagged, by part, is published in the records repository, together with:
  - the corpus itself;
  - its detailed run record;
  - the list's hash and the corpus's hash;
  - the ids of missed and flagged items.

  Each flagged good item is reviewed, and the review is recorded. There is no floor. If W1's share caught falls below the last published figure, the lead is told and decides by a D-row whether to keep the list (W-8).
- **(d)** A changed list must still catch every bad item that the list it replaces caught, in every earlier corpus and red-team set (no regression), and every D127 §6 "Never say" example. It may catch more. Each change, with any good items newly flagged in those sets, is published with the change's D-row. After any change, a new blind corpus is written and measured as in (a)–(c) (W-5).

### C4. The published limit (replaces §7.3's published limit; W-1, W-11)

The public methods text says:

> Every finding of error about a specific paper, every replication statement the project writes about a finding, and every notice that we corrected a coding is read and approved by the project lead, currently the only human reviewer, before it is shown on this site. A finding of error is also checked against its source by a separate AI session. Statuses computed from replication records, and the teaching assistant's own wording, are not individually reviewed. An automatic check for wording that describes a person, rather than the finding, runs on all of these texts. Its hits stop publication, except on a few lines of our own page text where the lead has recorded a reviewed exception (listed in the records repository). On 98 unacceptable test sentences written by a separate AI agent that had not seen the check, it caught 62 (63%), and it wrongly flagged 9 of 83 acceptable ones (11%). On 38 flawed test findings it caught 35; every one that lacked a page reference, a scope, "what would change it" or "appears to" was caught. It cannot catch every characterisation, and the lead's review is the safeguard.

## 3. Effect now

- **v2 meets the amended rule:**
  - (a): D127 §6's own sentences, alone and verbatim in every set (the detailed record gives the ids);
  - (b): W2–W5 on corpus v2 (blind) 24/24, and on the regression sets;
  - (c): published as in §1;
  - (d): no earlier list to regress from; v2 catches every bad item in corpus v1 and the red-team sets.
- **Item 3 can proceed** with v2 frozen (D162). Any later change follows (d).
- **The renderer (W-7):** the C1 change was coded on 2026-12-07 (15:40 PT, then revised for W-3 and W-4) in the build folders only, ahead of this D-row. It is not live. It covers `rr1_display.py` (site and teaching copies, byte-identical) and `test_v06.py`. RV-6 v3 records the change, its tests and the new hashes. RV-6 is ratified only after this change's D-row.
- **FC-1** is unchanged.
- **Nothing is exposed meanwhile:** the store holds no findings, and the seven-items flag is 0.

## 4. For the lead to decide

1. **Ratify C1–C4** as amended (recommended). Or keep RR-1 §9 Q3, and commission list v3 and a third blind corpus.
2. **An open-kind text awaiting approval:** omitted and logged, and builds continue (recommended). Or the build stops until it is approved.
3. **The allow-list:** project-written page text only, never the six kinds or project answers, each entry carrying its hit count (recommended). Approve `wording_allow_v1.json`'s 5 entries at the same time (RV-6 Q5).
4. **The public methods sentence (C4)** as written, with corpus v2's figures (recommended). Or report the figures only in the records repository.
5. **The quarterly sample audit (C1):** at least 10 approved texts each quarter, re-read by a fresh agent (recommended). Or no audit.

## 5. Fresh-check findings and where they are answered

| Finding | Where |
|---|---|
| W-1 C4 overstates | C4 rewritten |
| W-2 allow-list scope and governance | C2 |
| W-3 open kind awaiting approval | C1; §4 Q2; code changed (omit and log) |
| W-4 approving row fields, refusal, audit | C1; code requires `why` |
| W-5 regression rule | C3 (d) |
| W-6 counts not in a record | §1 table; `RUN-v2-detail.json` chained |
| W-7 code already changed | §3 |
| W-8 false-flag review, publication, trigger | C3 (c) |
| W-9 "every rendered page" | C2 |
| W-10 header | status paragraph |
| W-11 C4 template | C4 |
| W-12 choices | §4 |
| W-13 teaching prose and project answers | C1 |

**SEAL (convention b):** sha256 of everything above this line: `8f8128b6f4fa3b3d01deccecf722d70e35885d26bcc6f84174927f9fcab577c9` · 2026-12-07
