# CR-1-IMP: implementation of CR-1 (D159 §3), with store amendment SA-3

**Status:** DRAFT v12, 2026-12-08, Architect. v1 had a fresh check, `records-audit/cr1-imp-check.md`: REVISE, 2 blocking, 8 major, 7 minor (I-1 to I-17); v2 applied every finding (§8). v2 had a re-check, `records-audit/cr1-imp-recheck.md`: REVISE, 0 blocking, 10 major, 8 minor (J-1 to J-18); v3 applied every finding (§9). v3 had a second re-check, `records-audit/cr1-imp-recheck2.md`: REVISE, 0 blocking, 6 major, 7 minor (K-1 to K-13); v4 applied every finding (§10), with the lead's answers of 2026-12-08 08:47 PT on K-1, K-2, K-10 and K-11 (§6 (7)). v4 had a third re-check, `records-audit/cr1-imp-recheck3.md`: REVISE, 0 blocking, 3 major, 7 minor (L-1 to L-10); v5 applied every finding (§11), with the lead's answers on L-1 and L-2 (§6 (7)). v5 had a fourth re-check, `records-audit/cr1-imp-recheck4.md`: REVISE, 0 blocking, 2 major, 5 minor (M-1 to M-7); v6 applied every finding (§12), with the lead's answers on M-1 and M-2 (§6 (7)). v6 had a fifth re-check, `records-audit/cr1-imp-recheck5.md`: REVISE, 0 blocking, 2 major, 2 minor, 1 nit (N-1 to N-5); v7 applied every finding (§13), with the lead's answers on N-1, N-2 and N-3 (§6 (7)). v7 had a sixth re-check, `records-audit/cr1-imp-recheck6.md`: REVISE, 0 blocking, 1 major, 2 minor, 2 nits (P-1 to P-5); v8 applied every finding (§14), within the lead's answers already given. v8 had a seventh re-check, `records-audit/cr1-imp-recheck7.md`: REVISE, 0 blocking, 2 major, 1 minor, 2 nits (Q-1 to Q-5); v9 applied every finding (§15), within the lead's answers already given. v9 had an eighth re-check, `records-audit/cr1-imp-recheck8.md`: REVISE, 0 blocking, 1 major, 0 minor, 2 nits (R-1 to R-3), with random tests of over 51,000 mixed chains finding no broken rule; v10 applied every finding (§16), with the lead's answer on R-1 (§6 (7)). v10 had a ninth re-check, `records-audit/cr1-imp-recheck9.md`: REVISE, 0 blocking, 1 major, 0 minor, 2 nits (S-1 to S-3); v11 applied every finding (§17), within the lead's answers already given. v11 had a tenth re-check, `records-audit/cr1-imp-recheck10.md`: **ACCEPT WITH NITS**, 0 blocking, 0 major, 1 minor, 1 nit (T-1, T-2), with a whole-chain random test of 51,560 chains finding no broken rule; v12 applies both (§18). Next: the lead's D-row (CR-1 §3: "The implementation gets its own fresh check and D-row."). It changes no rule of CR-1 and writes no ruling. v1 to v11 are kept as `CR-1-IMP-v1.md` to `CR-1-IMP-v11.md`; the v1.1 code as `*_v1.1.py`, the v1.2 to v1.10 code in `phase3/cr1/v1.2/` to `v1.10/`.

## 1. What it adds

| File | What | sha256 |
|---|---|---|
| `phase3/cr1/cr1_status.py` v1.11 | `ruled_status(d31, contests, build_date)` and `history_cause(prev, new)`: R1–R5 as pure functions over the contest records and the stored Judge runs. It uses the sealed ruling rule (`phase3/ruling_engine.py`, Machinery v1.5), pinned by hash. Self-test: every R1–R4 case, the check's probes P1–P13, dates and record consistency, and the R5 causes. | `486aac65…` |
| `phase3/cr1/cr1_apply.py` v1.5 | `upgrade`, `set-d31` (the concept pipeline's write), `apply STORE --date D REPORT [--prev-report P]` (one build step), and a self-test on a copy of the live store. | `7f56dc89…` |
| `phase3/cr1/renderer_patch/apply_cr1_patch.py` v1.7 | site renderer v0.6 → v0.6.1: CR-1 §2's sentences, the ruled-status line, one block per contest, every contest's state | `d28c9119…` |
| `phase3/cr1/tests/render_tests.py` v1.8 | identity, the six changed pages, ruled, pending, superseded, methodological-only, ruled-plus-open, pending-final and dissolved pages, the finding-page note | `647bd13b…` |
| `phase3/ruling_engine.py` (Machinery v1.5, unchanged; pinned) | | `dc02d1c6…` |

## 2. Store amendment SA-3

`upgrade SRC NEW` copies the store and never writes over an existing file. It adds five tables.

**`concept_d31(claim_id, d31_status, d31_cause, d31_cause_rule, d31_changed_at, d31_after_build)`: the D31 status of each concept in scope.**
- It is seeded from today's `claims.status`, which equals D31 for every concept because no ruling exists.
- A concept entered after the upgrade gets its row from its first `set-d31` (normally cause `intake`). `apply` refuses a build while a concept in scope has no row, rather than skip it (K-5).
- From switch-on, the concept pipeline writes a concept's D31 status **only** here, with the cause it would have written as history, through `cr1_apply.py set-d31`. It no longer writes `claims.status` or a history row for concepts (CR-1 §3: "`concept_status.py`'s history write is redirected to the displayed status").
- `set-d31` requires a known status, one of SA-1's causes (intake, evidence, contest, rebuild, correction, amendment), a cause rule and an ISO date (J-17).
- `apply` then writes `claims.status` (the displayed status) and the one history row. A D31 change with no ruling involved keeps D31's own cause (R5), but only if that cause is current: set after the last build (`d31_after_build` records the build count when `set-d31` ran), dated no earlier than the last build's date and no later than this one, with D31 actually changed (J-9). A change dated the same day as the last build is accepted (K-4).
- `apply` refuses a build if `claims.status` differs from the last displayed status, since that means something wrote it outside `apply` (J-9).
- D31 changes are logged in the build report, not as their own history rows (CR-1 §3).

**`contest_runs(run_id, contest_id, kind, for_run, run_date, trigger, route_a_ref, route_a_result, codings_json, codings_sha256, deciding_studies_json, pooled_new_majority_json, extras_sha256, recorded_by)`: the Judge runs CR-1 needs.** There are three kinds:
- `deciding`: the run that gave a provisional ruling (`trigger` = `judge`). Its deciding studies must equal those derived from its codings (CR-1 Terms).
- `deciding_corrected`: the deciding run's items with the coding after a route A correction (R3). Corrections build in order: each is checked against the coding current before it, the last applied correction or the deciding run (K-2). `trigger` = `route_a`, with the dispute reference and its result: `corrected`, `unresolved` or `no_change`. Only a `corrected` result counts. It must code exactly the deciding run's items with the same criteria, keep each item's lineage and `independent_of` (J-5), and change fields only from "yes" to "no" or "unknown".
- `r4_check`: CR-1's watch (R4), with `trigger` = `watch` for the monthly watch, or `route_a` for a correction of an item coded in the base, and the Judge's `pooled_new_majority` per item. A `route_a` run is applied only when its result is `corrected` (J-3), re-codes only items already in the base, and follows the same limits as a correction of the deciding run (§3 (4), K-11). A `pooled_new_majority` entry is accepted only for an item the same run codes, and a watch run may not change one already set, except from "unknown" (J-4).

The table is append-only: no update, delete or replace. `for_run` must name a deciding run of the same contest. The hash of the codings, and `extras_sha256` over the deciding studies and `pooled_new_majority` (J-4), are checked at every `apply`.

**One chain, in a fixed order (M-1, M-2, the lead's answers).** All runs that check one deciding run, corrections and watch runs alike, are replayed as a single chain. The order is fixed once a run has counted: first by the build at which it first counted, logged in **`cr1_run_seen(run_id, build_seq)`** (append-only, written in the build's transaction), then by recorded order. A run's date decides only whether it counts yet at a build (L-1). So neither a run recorded late but dated early, nor one recorded early but dated after a build, can be replayed ahead of runs a build already applied. Each correction is checked against the coding as it then stands, including what watch runs added. **R3 runs on the deciding run's coding with only the corrections' own changes (N-1, the lead's answer: R3 = corrections only)**; R4 runs on the whole chain. So R3 is only ever set or lifted by a correction, its page line ("…has since been corrected…") is always true, and its cause is always `correction`.

**A run that breaks these rules does not stop the build (J-7).** That includes a run whose stored shape is unusable, such as an item without `item_id` (K-8), and watch items that would end supersession (§3 (4), K-1). A run-level problem (its shape, route A result or trigger) refuses the whole run; an item rule refuses only that item, and the run's other items still count (M-1). The refused run or item is not applied, and it is listed with its reason (an item refusal also carries `item_id`, N-4; an applied correction whose unheld fields were kept is listed once, marked `partial`, Q-4, R-2) in the record's `refused_runs` and in the build report, for the lead to act on. Problems with the record itself (its rulings, its deciding run, its store columns) still stop the build.

**`concept_display(claim_id, displayed, basis, rule, lines_json)`: derived, and rewritten by `apply` at every build.** The renderer reads it. `lines_json` also keeps the D31 status, the supersession state of each final ruling, the open empirical contests, the dissolved or split definitional contests, and each contest's rulings count as of the build date.

**`cr1_builds(seq, build_date, report_sha256, prev_report_sha256)`: an append-only log of builds (J-8).** `apply` writes the report to a temporary file, logs it in the same transaction as the build, commits, and only then renames the file into place, so a failed commit leaves no report (K-9). It refuses a build dated before the last one, a report path that exists, whose `.tmp` exists, or that equals `--prev-report`, and a `.tmp` file named as either report (K-9, L-6). If the rename fails after the commit, the temporary file is kept and `apply` says so: it is the report of record, and the operator renames it by hand before the next build (L-6). When a `REPORT.tmp` is found at the next build, `apply` compares it with the last build's report hash and says which it is: the committed report (rename it) or a leftover of a build that did not commit (delete it) (M-6). `set-d31` reads the build count and writes in one transaction. `apply` and after the first build it requires `--prev-report` to be the last build's report.

**The R4 check base** is the deciding run's items (as validly corrected) plus every item in every applied `r4_check` run, each at its latest coding. The deciding studies are never in it. An item that pools a deciding study counts only when the Judge coded `pooled_new_majority` "yes".

**The R4 trigger** (the run named in the R4 reason) is found by replaying the applied runs in order: it is the run from which the other side's criteria stay met (J-1).

**History.** `claims.status` stays the displayed status. `history` gets a row only when the displayed status changes (R5). The cause is `contest`, `evidence` or `correction`, with cause rule `CR-1 R<n> <contest id>`, or D31's own cause for a D31-only change. The cause is that of the ruling-state change behind the displayed change, looked for over **every** contest, not only those in the R1 rule (K-3, §3 (8)). Following R5's text literally (J-2): a return to D31 under R3 is `correction`; under R4 it is `evidence`, whatever run triggered it; a lift of supersession is `correction`.

**The build report** lists every concept with:
- its previous and current D31 status, and its previous and current displayed status;
- the history row written, if any;
- each final ruling's supersession state and reasons, with their previous values, counting a first appearance as a change (J-14);
- every refused or not-applied run, with its reason, including a `deciding_corrected` run whose result is `unresolved` or `no_change` (J-7, L-10);
- the codings hash and extras hash of every run read.

It also carries the sha256 of the previous report, so the reports form a chain (`--prev-report`).

**Scope (R6).** Concept claims only, never profile `mathematics`. A concept that has exited after a split is still processed, so its page keeps the D31 status and the split line.

## 3. Readings this needs (binding on the future Machinery procedure and CR-1's watch)

1. **The `rulings` entry format.** Machinery v1.5 fixes no format, and no ruling exists. Each entry must be `{"stage": "provisional" | "final", "ruling", "date": "YYYY-MM-DD", "run": <contest_runs id>}`. The final entry names the same run as its provisional entry (the deciding run). `apply` refuses a non-empty `rulings` without these keys, so a procedure writing another shape stops the build instead of being silently ignored.
2. **Judge runs live in `contest_runs`**, beside the record, never in its `rulings`. R4 requires this ("not in its `rulings`").
3. **Final rulings are checked against the record.** A final ruling counts only if:
   - it is dated at least the rebuttal window (90 days) after its provisional ruling;
   - it is dated on or before the build date;
   - it sits in a record whose status is `settled`;
   - the store's `status`, `settled_at` and `outcome` columns agree with it (SA-1 §4);
   - no other ruling lies between it and its provisional ruling, and no successful appeal is recorded between them (J-13).

   Runs dated after the build date are ignored. A `settled` record whose final ruling is dated after the build date is shown as pending (J-12).

   **The `appeals` format** (a reading, J-13): each entry is `{"date": "YYYY-MM-DD", "result": "successful" | "unsuccessful", …}`. An entry without these keys stops the build.
4. **What a watch run may do, and what a correction may do.**
   - A watch run may code new items. For an item already in the base, it may only fill in a field from "unknown" to "yes" or "no" (new information, such as a pending study's result arriving); it never changes a "yes" or "no", the item's lineage or its `independent_of` (J-6).
   - **Watch items that would end supersession are refused and reported (K-1, the lead's answer), judged against the state before the watch run (N-2, the lead's answer).** The order in which a run lists its items never matters. Only items that can lower an opposite-side count are candidates for this refusal: a re-coding that sets a base item's field to "no", or an opposite-side item whose lineages (own plus `independent_of`) overlap another base or run item's (P-2, Q-3). Items that only add a fresh lineage group, or code no opposite-side criterion, can never end supersession and are always applied (P-2). Each candidate whose addition alone to the pre-run state would end supersession is refused; if the run's other items together would still end it, the remaining candidates are refused too. The sealed ruling rule counts overlapping lineages once, so a new item (a meta pooling two counted studies, or a second report of one) can lower a count; v3's claim that new evidence "can only add support" was false. Supersession therefore lifts only through a correction, and its cause is `correction` (R5). A refused run is for the lead to route through a route A dispute if it should count.
   - **Corrections build in order (K-2, the lead's answer).** Each route A correction is checked against the coding current before it, not against the deciding run, so a later correction cannot silently undo an earlier one.
   - **Corrections of items in the R4 base follow the same limits as corrections of the deciding run (K-11, the lead's answer):** only "yes" to "no" or "unknown", the same criteria, no change to lineage or `independent_of`, and only items already in the base. So a deciding study cannot be relabelled back into R4's count. Route A may not raise `pooled_new_majority` to "yes" from any other value or from none, and a watch run that codes an item pooling a deciding study on an opposite-side criterion must record its `pooled_new_majority` (L-4; same-side items need none, M-3).
   - **A correction of one of the deciding run's own items must be recorded as a `deciding_corrected` run (L-2, the lead's answer).** A route A `r4_check` run that re-codes one is refused. With the single chain (M-1), that correction is checked against the items as watch runs left them, so R3 and R4 work from the same coding.
   - **A watch run may add a coding for a criterion an item was not coded on before** (new information), as well as fill in "unknown" (M-7, now disclosed). Its items are refused one by one for the item rules, so one conflicting item does not drop the run's other evidence (M-1).
   - **New information on a report of a deciding study is not applied** (a fill or a new criterion on the deciding study or a second report of it, or a new item with such a lineage; N-1, P-4). It changes neither R3 (corrections only) nor R4 (deciding studies excluded, CR-1 R4), so it is reported as not applied. No dispute can carry it either, since route A only moves "yes" to "no" or "unknown". An unchanged re-statement is not refused (`independent_of` compared as a set, P-4).
   - **A correction may code any deciding-run item as the Judge now knows it (P-1, Q-2).** Where it holds information the chain does not (an "unknown" the chain keeps, because a watch fill was refused; or a field or criterion the chain lacks), those fields keep the chain's coding and are reported ("applied, except: …"); the correction's real changes apply as usual. So a correction is never lost because the Judge's view moved on. **A field a dispute set to "unknown":** a correction that codes it "yes" would undo the dispute and is refused whole, as K-2 requires (Q-1); one that codes it "no" leaves the dispute standing, so the field stays "unknown", is reported, and the correction's real changes apply (R-1, the lead's answer). **The same keep-and-report rule applies to route A corrections of items in the R4 base** (`r4_check` runs with `trigger` = `route_a`), as K-11's "same limits" requires (S-1): each kept item is listed once, marked `partial`, with its `item_id`. There, a disputed field coded "yes" refuses that item only, not the run (T-2). Their `pooled_new_majority` follows the same rule (T-1): moving it from "yes" is a ground; raising it to "yes" refuses the item; a change between "no" and "unknown" keeps the chain's value and is reported; a first entry other than "yes" is recorded. An applied correction with such fields is listed once, marked `partial`; a correction refused whole is listed once (Q-4).
   - **A watch run may not change a field a dispute set to "unknown"** (N-3, the lead's answer). The field stays "unknown": no dispute can set it back either, since route A never moves a field away from "unknown" (P-3). Any further step is the lead's.
   - **New information on a ruling-side deciding item counts nowhere** (P-3, now disclosed): it is outside R4's count, and R3 is for corrections only.
   - **R3 is for corrections only (N-1).** R3 runs the ruling rule on the deciding run's coding with the changes each applied correction made, not on watch runs' additions. New information on the deciding run's other items (a losing-side study's pending result, say) counts through R4, which then shows its own line. This departs from a literal reading of R3's "current coding of the deciding run's items" only in treating "coding" as the coded record as corrected, not new results; §6 (9).
   - **The K-1 refusal is judged on supersession as a whole (L-5).** While R3 holds, no watch run can end supersession, so none is refused on that ground; if R3 later lifts, the correction that lifts it is the cause.
   - **Run shapes are checked before use (K-8, L-7):** `item_id` and `lineage` are strings, `independent_of` is a list of strings, every coded field and `pooled_new_majority` value is "yes", "no" or "unknown". A run that fails is refused and reported.
5. **`pooled_new_majority`** is "yes" only when strictly more than half of the pooled analyzed N is new (CR-1 R4: "most").
6. **Definitional splits** are read from the store, not from the record: the concept's `exit_date`, and the narrower claims linked to it by `depends` relation `split-from`. **This is a new store convention (J-16):** SA-1 §4 defines `exit_date` for merged or withdrawn claims only, and `depends.relation` has no `split-from` value today. The D-row adopts both, and the future split procedure must write them. `apply` refuses an exited definitional concept with no links, and a linked claim not entered as Unassessed (CR-1 R2). "Entered as" is read as this store records it (K-6): the `old_value` of the claim's first status history row (the store's intake rows carry the entry status there), or `claims.status` when the claim has no status history.
7. **A dissolved definitional contest keeps the D31 status shown (K-10, the lead's answer).** CR-1 R2 says "the D31 status shows until the split is recorded"; R1's text alone would let a final empirical ruling set the status meanwhile. v4 follows R2: while a definitional contest is dissolved, and after its split, the concept shows D31, and the contest gets the line "Dissolved: the concept is to be split into narrower claims, each assessed on its own." until the split line replaces it.
8. **History causes (K-3, L-3).** If the concept shows its D31 status both before and after the change (R2 both times), the change is D31's own and keeps D31's cause, whatever else changed among its contests in the same build (R5: "a D31 change with no ruling involved keeps D31's own cause"). Otherwise the cause is that of the ruling-state change behind it, wherever it is, counting only changes of state (counting ↔ superseded), not changes of reasons alone: a new final ruling, a new open empirical contest or a dissolution → `contest`; superseded with R3, or lifted from R3 → `correction`; superseded by R4 alone → `evidence`; lifted from R4 alone → `correction`. When several apply in one build, `contest` wins over `correction`, and `correction` over `evidence`. The cause rule names the contests of the winning cause only, grouped by rule (`CR-1 R3 <ids>; CR-1 R4 <ids>`); the others appear in the build report's supersession list. R5 names no cause for one case: a disagreeing ruling superseded by evidence, which lets the other ruling set the status. v4 gives it `evidence`, the cause of the change behind it. This is a reading (§6 (8)).
9. **A `settled` record whose final ruling is after the build date** is shown as pending, with the "Open contest" header and the rulings count as of the build date. This holds for every contest type: a methodological record likewise, and a `dissolved` definitional record whose `dissolve` ruling is after the build date is still open (L-8). Its store columns are compared with the record's own status. A `settled` empirical or methodological record with no final settlement entry is refused (K-7).

## 4. The renderer (v0.6.1)

**On a store with `concept_display` (store v0.6):**
- the "has not yet been decided" sentence becomes CR-1 §2's sentence on the six concept pages with a contest, **but only while exactly one empirical contest is open, no final ruling is counting, and no definitional contest is open or dissolved** (J-10, K-12, L-9, M-4). With two open, one settling while the other stays open leaves the D31 status shown, so the sentence could prove false. Otherwise no sentence about a final ruling is shown, because it could prove false: with a counting ruling, a new contest settled the other way leaves the concept Contested (R2), not Disfavored;
- the "locked" line changes as CR-1 §2 says, and keeps CR-1 §2's sentence after it, so the four locked pages still say what a final ruling would do (I-9; CR-1 §2 makes both changes). When that sentence is not shown, the locked line is CR-1 §2's locked line without its last clause ("…both supports and fails to support the claim."), not the v0.5 line, which wrongly said only a coding correction could change the status (K-12);
- every contest gets its own block (not only the first), each followed by its state line from `concept_display`: "Open.", the pending line, "No pre-registered criterion has been met.", the conflict line, "Finally settled [for / against] on [date].", and any R3 or R4 line;
- the block header says "Contest", not "Open contest", once a contest of any type is settled as of the build date (K-7, L-8). The rulings count is as of the build date and names the state in words ("settlement pending (for)", "finally settled for"), never "provisional";
- on a ruled concept (R1), the Status line reads "Status: [status] — set by the final contest ruling under the published rule; from concept-level evidence alone it would be [D31]:". The D31 caution about unverified items is not shown, because it describes the D31 status, not the displayed one. "What would change it" names every route back to the D31 status (I-13), including "a new empirical contest" (J-15) and, since K-10, "if a contest on the concept's definition dissolves it" (L-9). A ruled concept with no concept-level evidence gets the same Status line (J-15);
- value-laden contests show CR-1's label and each side's tradeoffs (or best case) from the record, not the older duplicate label.

- a finding page notes the concept's contest while it is open as of the build date (any of open, dormant or provisionally settled, including a `settled` record whose final is still to come), taken from the concept's `concept_display` (J-15, M-5).

**On a store without `concept_display` (v0.5):** output is unchanged, and the contest query and the finding-page note's query are the v0.6 queries, byte for byte (J-11, M-5).

**New sentences** (all go through the RR-1 wording check, W1, W4 and W6, and the release screen; all checked against the frozen check v2 as `project_answer` and `status_line`, with no hits):
- the two CR-1 §2 sentences;
- the R1 Status line;
- the R1 "What would change it" line;
- "Open.";
- "Finally settled [for / against] on [date].";
- "No pre-registered criterion has been met.";
- "Pre-registered criteria were met on both sides; that conflict is itself a finding.";
- "Contest" as a header word;
- the state words in the rulings count, including "dissolved" and "permanently contested" (J-15).

v3 adds no new sentence: the no-evidence R1 Status line reuses the R1 Status line, and "a new empirical contest" changes one word. The changed line and the two labels give no hits on the renderer's copy of check v2.

v5 adds one clause to the R1 "What would change it" line: "if a contest on the concept's definition dissolves it" (L-9). The whole line gives no hits on the renderer's copy of check v2, for `project_answer` and `status_line`.

v4 adds one sentence, "Dissolved: the concept is to be split into narrower claims, each assessed on its own." (K-10), and one shortened line, CR-1 §2's locked line ending at "…fails to support the claim." (K-12). Both give no hits on the renderer's copy of check v2, for `project_answer` and `status_line`.

## 5. Tests (2026-12-08)

| Test | Result |
|---|---|
| `cr1_status.py` v1.11 self-test | PASS (all cases). New in v1.11: T-1, a route A run recording `pooled_new_majority` "no" where the chain holds "unknown" applies its real change (R4 lifts) and is listed as `partial`; raising it to "yes" refuses the item. L1 re-run against v1.11 (seed 1, 5,132 chains): every invariant holds except L1b/L1c, which flag exactly the T-1 cases its expected-outcome model still scores under v1.10's stricter rule (31 items, each a "no"/"unknown" `pooled_new_majority` change now kept and reported). Earlier in v1.10: New in v1.10: <ul><li>S-1: a route A run on an R4-base item coding a disputed "unknown", or an "unknown" the chain keeps, as "no" alongside a real change applies the change; the field stays "unknown"; one `partial` entry;</li><li>S-3: R-1 J1 now asserts the disputed field stays "unknown"; a correction mixing a restored disputed "yes" with a real change is refused whole; a correction that changes nothing reads "nothing to apply".</li></ul> The tenth check's whole-chain random test L1 (51,560 chains, route A runs coding disputed and unheld fields alongside real changes) found no broken rule in v1.10; K3r on the real CT-SCA-001 record matches its control (Disfavored → Supported, `correction`, `CR-1 R4`). (§5 of v11 cited K1 here, which never reaches the S-1 branch, T-2.) New in v1.9: R-1 J1, a correction coding a disputed "unknown" as "no" applies its real change (R3 with its line) and lists one `partial` entry. (The J9 re-run cited for v1.9 excluded exactly these corrections from its I9, so it did not confirm R-1; the ninth check's K1 does.) New in v1.8, from the seventh re-check's probes: <ul><li>Q-1 H1: a stale correction undoing a dispute's yes → unknown (or → no) on a deciding study is refused whole;</li><li>Q-2 H2: a correction coding a losing-side item whose watch fill was refused applies its real change, R3 shows with its line, and a later route A lift of R4 leaves R3 (no row), whether it codes the item "yes" or "unknown";</li><li>Q-3 H4: a fill that only adds a fresh lineage group is applied alongside refused merging items;</li><li>Q-4 H3: a correction refused whole gets one entry.</li></ul> The seventh check's probe file (H1–H6) was re-run against v1.8 with the intended results, H5 (a field the deciding run never coded) included. New in v1.7, from the sixth re-check's probes: <ul><li>P-2 G1, in two item orders: only items that can lower a count are refused; a fresh study and a ruling-side study in the same run count, and a later route A correction then leaves R4 holding;</li><li>P-4 G5b: an unchanged re-statement of a deciding study with an empty `independent_of` is not refused;</li><li>P-1 G5f (the fifth check's F5 sequence, G9's pattern): a correction coding a deciding-study report as the Judge now knows it applies its real change, with R3's line.</li></ul> The sixth check's apply and page probes (G8 and G9 on the real CT-SCA-001 record) were re-run against v1.7: G9 writes Supported → Disfavored, `correction`, `CR-1 R3`, with the R3 line, in both variants. New in v1.6, from the fifth re-check's probes: <ul><li>N-1 F1, F1b: new information on a report of a deciding study, or a new criterion on the deciding study, is refused by item; R3 is not set by a watch run;</li><li>N-1 (a variant of the check's F5, on a losing-side item P): a correction after a watch fill sets R3 itself, with its line and a `correction` cause; the check's own F5 sequence is the v1.7 test P-1 G5f;</li><li>N-2 F2: one watch run gives the same page whatever the order of its items; with supersession holding, the item that would end it is refused and the others applied, in either order;</li><li>N-3 F4b: a watch run may not set back a field a dispute made "unknown".</li></ul> The v1.5 test D1b's R3 part changed meaning: a watch fill no longer sets R3, so "no R3 line" now holds because R3 is not set. The round-4 probe D4 lifts to Supported under the L-5 reading (a correction that lifts R3 while the watch run was applied); this is the decided behaviour (N-4). New in v1.5, from the fourth re-check's probes: <ul><li>M-1 D1: a correction recorded after a watch run is replayed after it, and the watch run's other evidence still counts;</li><li>M-1 D1b: a watch fill of a deciding item shows R4's line, not R3's; a later correction is checked against the item as the watch run left it, and applied;</li><li>M-1 D9: a watch run's new criterion on a deciding item can be corrected;</li><li>M-1, M-3 D7: a same-side meta needs no `pooled_new_majority`; an opposite-side one without it is refused by item, and the run's other evidence counts;</li><li>M-2 D2, D3: a run first counted at a later build is replayed after the runs already counted, so K-1 and K-2 hold.</li></ul> New in v1.4, from the third re-check's probes: <ul><li>L-1 B1, B2: a watch run and a correction recorded late but dated early are replayed in recorded order, so K-1 and K-2 hold;</li><li>L-2 B3: a route A `r4_check` run on a deciding-run item is refused, naming `deciding_corrected`;</li><li>L-3 B5a–B5d: a D31 change in the same build as a contest opening (or the first contest), or as R3 behind an open contest, keeps D31's cause; a change of reasons alone moves nothing;</li><li>L-4 B4: a watch run coding a meta that pools a deciding study without `pooled_new_majority` is refused; route A may not raise it to "yes";</li><li>L-5 B7: while R3 holds, a watch run is not refused on the K-1 ground;</li><li>L-7 B8: `independent_of` an int, a string or nested; `lineage` a list; a field not yes/no/unknown; a list `pooled_new_majority` value: each refused;</li><li>L-8 B9a, B9b: a methodological contest pending as of the build, and a dissolve ruling after the build, are open as of the build;</li><li>L-10 B10: an unresolved correction is listed as not applied.</li></ul> New in v1.3, from the second re-check's probes: <ul><li>K-1 Q1 and Q1b: a watch run that would end supersession (a meta pooling the two counted studies; a second report of one) is refused and reported, and the display does not move;</li><li>K-2 Q2: a later correction that would restore a field an earlier one removed is refused; one that builds on it is applied;</li><li>K-3 Q3a–Q3c: the other, disagreeing ruling superseded by R4 (`evidence`), by R3 (`correction`), and lifted by route A (`correction`), each naming that contest;</li><li>K-7 Q5 and Q5b: J-12 with the store columns filled shows pending with the count as of the build; a settled record with no final entry is refused;</li><li>K-8 Q7: malformed runs (no `item_id`, empty codings, codings a list) and a malformed correction are refused, and the build goes on;</li><li>K-10 Q4 and Q4c: a dissolved definitional contest, unsplit and split, keeps D31 shown, with its line; the dissolution is a `contest` cause;</li><li>K-11 Q6a, Q6b: a route A no → yes re-code, a lineage relabel of a deciding study, and new items in a route A run are refused.</li></ul> The v1.2 test "N3b" (a route A no → yes re-code as the R4 trigger) now checks that such a run is refused (K-11); "a correction that makes R4 hold gives `evidence`" is now checked on a constructed state, since under K-11 no fixture correction can make R4 hold. New in v1.2 (J-18): <ul><li>J-1 trigger by replay: N3 (the watch run that added the support), N3b (a route A run), N3c (a run whose item is excluded is not named);</li><li>J-3 a route A run not "corrected" is not applied;</li><li>J-4 a `pooled_new_majority` for an uncoded item, and a watch run changing one, refused;</li><li>J-5 a correction changing lineage or `independent_of` refused;</li><li>J-6 a watch run filling in "unknown" for a losing-side deciding item makes R4 hold, and names that run;</li><li>J-7 refused runs listed, the build goes on;</li><li>J-2 a correction that makes R4 hold gives `evidence`;</li><li>J-12 a settled record with a later final shows pending (in the pure function only; with store columns, see v1.3's K-7 tests);</li><li>J-13 a final after a successful appeal, or with a ruling between, refused;</li><li>J-16 an exited split with no links refused;</li><li>R4 with both sides satisfied.</li></ul> Kept from v1.1: <ul><li>R1 for and against, from Robust;</li><li>R2 open, pending (no word "provisional"), `remains_contested`, conflict, each listed;</li><li>methodological shown with CR-1's wording only;</li><li>value-laden with sides; definitional split from the store;</li><li>agreeing, disagreeing, and ruled-plus-open contests, all listed;</li><li>R3: valid correction, "unresolved", no → yes refused, wrong item set refused;</li><li>R4: losing-side deciding items count (P2), watch runs of new items do not lift (P1), a watch re-coding is refused, a route A re-coding lifts, same side, grouped criteria (one member alone, then both);</li><li>deciding studies derived (P5) and never readmitted (P4); pooled meta with a strict new majority;</li><li>§6 (e) later contest;</li><li>dates: final inside the window refused (P7), final after the build date not counted, final in a non-settled record refused (P8), store columns checked, final names its provisional's run, same-day order by store order (P10);</li><li>malformed entries refused (I-11), two finals refused;</li><li>R5 causes: contest, correction (R3), evidence (R4 watch), correction when a correction lifts or creates R4 (P3), the contest that changed it (P9), a new contest, a D31-only change.</li></ul> |
| `cr1_apply.py` v1.5 self-test, on a copy of the live store (the live store's sha256 is unchanged, `81bce9a3…`) | PASS. New in v1.5: <ul><li>M-2: each run's first counting build is logged in `cr1_run_seen` and carried into the replay; the table is append-only;</li><li>M-6: a leftover `REPORT.tmp` of a build that did not commit is named as such ("delete it").</li></ul> The fourth check's apply probes (E1 and E2 on the real CT-SCA-001 record, E3) were re-run against v1.5 with the intended results. New in v1.4: <ul><li>L-3 C2: a D31 change and a first contest opened in the same build: the row keeps D31's cause and rule;</li><li>L-6 C3: a failed rename after COMMIT keeps `REPORT.tmp`, says so, and refuses a `.tmp` as either report until it is renamed; the chain then continues.</li></ul> The third check's own apply probes (C1 on the real CT-SCA-001 record, C2, C2b, C3a, C3b, C4) were re-run against v1.4 with the intended results. New in v1.3: <ul><li>K-4 A1: a D31 change dated the same day as the last build is accepted with its own cause;</li><li>K-5 A2: a concept entered after the upgrade stops the build until `set-d31` enters it, and is then processed; `set-d31` refuses a claim not in scope;</li><li>K-6 A3a, A3b: narrower claims entered as this store enters concepts (intake `old_value` Unassessed, or no history) pass, and still pass once assessed; one entered as Supported is refused;</li><li>K-7 A4: a settled record with a later final and filled columns shows pending in `apply`, and counts from the final's date;</li><li>K-9 A6: a failed commit (a reader holding the store) leaves no report and no build row; an existing report path, and a report path equal to the previous report, are refused;</li><li>K-13: an existing but wrong previous report is refused (v1.2 tested only a missing file).</li></ul> New in v1.2: <ul><li>J-8 a build without `--prev-report`, with a wrong one, or back-dated is refused; `cr1_builds` logs only committed builds and refuses DELETE; r6 runs on its own copy;</li><li>J-9 `claims.status` written outside `apply` refused; a D31 cause dated before the last build refused;</li><li>J-17 `set-d31` refuses an unknown status, a non-SA-1 cause, no cause rule and a non-ISO date.</li></ul> Kept from v1.1: <ul><li>no rulings: every status unchanged, no history row;</li><li>the report covers every concept, and each open contest is listed;</li><li>the history gaps are all effect claims, so CR-1 §3's gap test does not apply to concepts;</li><li>a rebuild writes no row, and the reports chain;</li><li>**a D31 change after switch-on writes one row with D31's own cause** (I-1), and one without a recorded cause is refused;</li><li>a ruling and new evidence in one build: Supported, one `contest` row;</li><li>INSERT OR REPLACE and a non-route-A correction refused;</li><li>R4 by a watch run: back to D31 with cause `evidence`, the supersession change in the report;</li><li>a run after the build date is ignored;</li><li>disagreeing store columns refused;</li><li>a mathematics concept is out of scope.</li></ul> |
| `tests/render_tests.py` v1.8 (`WORK_DIR` must be new or empty) | PASS. New in v1.8: P-5, a finding linked to two concepts, one outside `concept_display`, notes that one's open contest. Earlier (unchanged tests; the renderer's v1.6 change is the finding-page note reading every `instance-of` link, N-5, and v1.7 reads a linked concept outside `concept_display` by its stored status, P-5). The fifth check's page probes (F7 and F8 on the real CT-SCA-001 record, F9) were re-run against v1.6: F7 refuses the second report's fill and the page stays Supported (R1); F8 gives the same page for both item orders; F9's order survives a rolled-back build. New in v1.5: <ul><li>M-4: one open empirical contest beside an open definitional contest: no §2 promise;</li><li>M-5: a finding page notes its concept's contest while it is pending as of the build (stored as `settled`).</li></ul> New in v1.4: <ul><li>L-9: two open empirical contests on a locked page: no §2 promise, the shortened locked line;</li><li>L-9: the R1 line names a dissolution;</li><li>L-8: a methodological contest pending as of the build shows "Open contest" and "settlement pending (for)".</li></ul> New in v1.3: <ul><li>K-12: a ruled concept (CT-EGO-001 settled against) with a new open contest: both blocks, no §2 promise, no "until" line, CR-1 §2's shortened locked line;</li><li>K-12: a locked page with only a methodological contest shows the shortened line, not the v0.5 line;</li><li>K-7: a settled record before its final's date shows "Open contest" and "settlement pending (for)", not "Finally settled";</li><li>K-10: a dissolved definitional contest on a ruled concept shows its line, and the status is not set by the ruling.</li></ul> New in v1.2: <ul><li>J-10 superseded page (CT-SCA-001 settled for, then R4): the R4 line, no §2 promise, no "until the open contest" line;</li><li>J-10 a methodological-only open contest: no §2 promise (its locked line changed in v1.3, K-12);</li><li>J-15 "a new empirical contest"; a finding page notes a provisionally settled contest;</li><li>J-11 the identity test on store v0.5 (all 2,929 claims).</li></ul> Kept from v1.1: <ul><li>v0.6.1 on store v0.5 = v0.6 on v0.5 for all 2,929 claims;</li><li>on an upgraded copy, exactly the six contested concepts differ, each by the replaced sentence and its "Open." state line, with every status unchanged;</li><li>the four locked pages keep CR-1 §2's sentence;</li><li>a ruled page (CT-SCA-001 finally settled for) has the R1 Status line, no "from concept-level evidence only", no caution, "Contest" header, the ruling line and every route back;</li><li>a pending page (CT-EGO-001) has the pending line and no word "provisional" in its contest block.</li></ul> |
| New sentences against the frozen wording check v2 | no hits |

## 6. For the lead to decide

1. **Where the D31 status is kept.** In its own table, `concept_d31` (recommended), not as a `claims.d31_status` column. `claim_version()` hashes every column of a claim row, so a new column would change every claim's version string, and with it every recorded reply's version. **This departs from CR-1 §3's column wording.** The D-row says so.
2. **Switch-on.** SA-3 is switched on only together with the concept pipeline change: the pipeline writes D31 for concepts only through `set-d31`, and never writes `claims.status` or history for concepts.
   - The pipeline that exists today, `concept_status.py`, is an early script that predates SA-1's history causes, so it needs rewriting in any case.
   - Recommended: ratify the implementation now, and switch on with the pipeline rewrite, a new build-queue item. Until then, nothing a reader sees changes.
3. **The readings in §3 (4) and (5):**
   - a watch run codes new items and may fill in "unknown" fields, but never changes a "yes" or "no"; a watch run that would end supersession is refused, so supersession lifts only through a correction;
   - "most" means strictly more than half.

   Recommended. The alternative for (4) is to let a watch run re-code items, or lift supersession. CR-1 does not say what cause such a lift would get.
4. **The locked pages (I-9).** They carry both of CR-1 §2's changes: the new locked line, followed by the new sentence. Recommended. The alternative is that the new locked line replaces both, so the four locked pages would not say what a final ruling does.
5. **The R5 cause when a correction makes R4 hold (J-2).** `evidence`, following R5's text literally: R5 says a return to D31 under R4 has cause `evidence`, and names `correction` only for R3 and for lifts. Recommended. The alternative is `correction`, on the ground that the change came through a correction; that would need a CR-1 amendment, since it departs from R5's text.
6. **The `split-from` convention and the `appeals` format (§3 (3), (6)).** New store conventions, adopted by the D-row. Recommended.
7. **Already answered by the lead (2026-12-08, 08:47 PT), to be logged in the D-row with these words:** "Refuse and report (Recommended)" (K-1: a watch run that would end supersession); "Build in order (Recommended)" (K-2: successive corrections); "D31, per R2 (Recommended)" (K-10: a dissolved definitional contest on a ruled concept); "Same limits (Recommended)" (K-11: corrections of items added after the ruling). After the third check, also 2026-12-08: "Recorded order (Recommended)" (L-1: runs replayed in the order they were recorded) and "One kind only (Recommended)" (L-2: a correction of a deciding-run item must be a `deciding_corrected` run). After the fourth check, also 2026-12-08: "One shared chain (Recommended)" (M-1: corrections and watch runs replayed together, refusals by item) and "Fix order when first used (Recommended)" (M-2: replay by the build at which each run first counted). After the fifth check, also 2026-12-08: "R3 = corrections only (Recommended)" (N-1), "Against the pre-run state (Recommended)" (N-2: the K-1 test inside one watch run) and "Refuse such fills (Recommended)" (N-3: a field a dispute set to "unknown"). After the eighth check, also 2026-12-08: "Narrow fix (Recommended)" (R-1: a correction coding a disputed "unknown" as "no" keeps "unknown" and applies its real changes). §2 and §3 (4) and (7) carry them.
8. **The cause when a disagreeing ruling is superseded by evidence (§3 (8), K-3 Q3a).** `evidence`, the cause of the change behind it. Recommended. The alternative is `contest`, since the other ruling then sets the status; R5 names neither.
9. **R3 is for corrections only (§3 (4), N-1): already answered by the lead.** v6's reading (R3 on all current coding, shown as R4's line) is withdrawn: the fifth check showed R3 could then hold without R4, leaving a page with no reason and a history row naming R4. The D-row should state the reading of "current coding" as "the coding as corrected".

## 7. Not in this change

- the Judge procedure that writes runs and rulings (Machinery v1.5's own);
- the monthly R4 watch's schedule, which records `r4_check` runs once a contest is settled;
- the concept pipeline rewrite that writes D31 through `set-d31` (§6 (2));
- the split procedure that writes `split-from` links (§3 (6));
- acting on refused runs: the build report lists them, and the lead decides.

## 8. The fresh check's findings and what was done

| Finding | Done |
|---|---|
| I-1 (blocking) D31 change aborts the build | `concept_d31` carries the cause; `set-d31`; `apply` writes the row with D31's cause; switch-on tied to the pipeline change (§6 (2)); tested |
| I-2 (blocking) R4 base = latest run only | the base is the union, latest coding wins; watch runs may not re-code (§3 (4)); P1 and P2 tested |
| I-3 deciding studies trusted; pooled exception readmits them | derived and checked; a deciding study never re-enters; P4 and P5 tested |
| I-4 R3 accepts any corrected run | route A only, `corrected` only, the same items, yes → no/unknown only; store CHECKs; tested |
| I-5 R5 causes | correction for lifts and route A R4; the contest that changed it (P9); tested |
| I-6 build report | every concept, previous and current D31 and display, supersession state changes, run hashes, report chain |
| I-7 contests not all listed | a state line for every contest; one renderer block per contest |
| I-8 false Status line, "provisional", header | R1 Status line; "Contest" header; state words; caution hidden on R1; page tests |
| I-9 locked pages lose the sentence | kept after the new locked line (§6 (4)); tested |
| I-10 dates, order, consistency | window, build date, settled status, store columns, same run, store order; tested |
| I-11 rulings format | stated as binding; malformed entries refused; splits read from the store (§3 (6)) |
| I-12 R6 scope | mathematics excluded; exited concepts processed (stated) |
| I-13 wording not in the ratified text | method variant and "It does not set the status." removed; R1 line names all routes back; value-laden duplicate label removed and sides shown; new sentences listed (§4) |
| I-14 engine not pinned | pinned; `apply` refuses a mismatch |
| I-15 "most" | strictly more than half (§3 (5)) |
| I-16 test gaps | each gap has a test (§5); the history-gap test does not apply to concepts, as stated |
| I-17 §6 choices | §6 keeps only real choices; the format and run storage are readings (§3) |

## 9. The re-check's findings and what was done (v3)

| Finding | Done |
|---|---|
| J-1 R4 trigger attribution | replay: the run from which the other side's criteria stay met (`r4_trigger`); N3, N3b, N3c tested |
| J-2 cause of a correction that creates R4 | `evidence`, R5's literal text (§2 History, §6 (5)); tested |
| J-3 route A runs not "corrected" applied | applied only when `corrected`; others refused and reported; tested |
| J-4 `pooled_new_majority` loose and unhashed | same-run items only; a watch run may not change it; `extras_sha256` column, checked every build; tested |
| J-5 corrections could change lineage or `independent_of` | refused; tested |
| J-6 watch runs and new information | a watch run may fill "unknown" → yes/no only (§3 (4)); tested |
| J-7 one bad run stops every build | run-level refusals are non-fatal, listed in `refused_runs` and the report; record-level problems still stop it; tested |
| J-8 back-dated builds; report chain optional | `cr1_builds` (append-only, in order); `--prev-report` required and checked; report written atomically before commit; r6 on its own copy; tested |
| J-9 status drift; stale D31 cause | drift refused; D31 cause must be current; `set-d31` requires a cause; tested |
| J-10 §2 sentence where false | shown only while an empirical contest is open; otherwise the v0.5 locked line; superseded and methodological-only pages tested |
| J-11 v0.5 query changed | the v0.6 query kept, byte for byte, without `concept_display`; identity tested |
| J-12 settled record with a future final | shown as pending; tested |
| J-13 appeals and intervening rulings | refused; `appeals` format stated (§3 (3)); tested |
| J-14 report change counting | a first appearance counts; reason changes counted; extras hashes in the report |
| J-15 wording accuracy | "a new empirical contest"; R1 Status line in the no-evidence branch; `dissolve` and `permanently_contested` labels; finding-page note counts dormant and provisionally settled contests; tested |
| J-16 `split-from` convention; empty split | stated as a new convention (§3 (6), §6 (6)); an exited split with no links refused; narrower claims checked as entered Unassessed |
| J-17 `set-d31` validation | status, SA-1 cause, cause rule, ISO date; tested |
| J-18 tests | a case for each finding (above), and R4 with both sides satisfied |

## 10. The second re-check's findings and what was done (v4)

| Finding | Done |
|---|---|
| K-1 a watch run of new items can lift supersession | refused and reported (the lead's answer); §3 (4) corrected; Q1, Q1b tested |
| K-2 corrections checked against the deciding run | built in order, each against the coding current before it (the lead's answer); Q2 tested |
| K-3 causes only from the R1 rule's contests | causes from every contest's state change, named; Q3a–Q3c tested; the Q3a reading in §3 (8), §6 (8) |
| K-4 same-day D31 change refused, then every build stops | `d31_after_build` (build count at `set-d31`); same day accepted; A1 tested |
| K-5 new concepts outside `concept_d31` | `set-d31` inserts a row; `apply` refuses a missing row; A2 tested |
| K-6 "entered as Unassessed" read from the wrong column | the first status row's `old_value`, or `claims.status` with no history; A3a, A3b and a refusal tested |
| K-7 J-12 aborts with columns; settled with no final | columns compared with the record's own status; no-final refused; renderer header and count as of the build; tested in all three layers |
| K-8 malformed runs stop every build | shape checked; such runs refused and reported; Q7 cases and a malformed correction tested |
| K-9 report before COMMIT; overwrite | temp file, commit, rename; existing or previous report path refused; A6 tested |
| K-10 dissolved definitional on a ruled concept | D31 shown per R2 (the lead's answer); a "Dissolved" line; Q4, Q4c and a page tested |
| K-11 route A R4-base runs unrestricted | the same limits as corrections (the lead's answer); only items in the base; Q6a, Q6b tested |
| K-12 §2 promise on ruled-plus-open; reverted locked line | promise only with no counting ruling and no dissolved definitional contest; CR-1 §2's shortened locked line; pages tested |
| K-13 note accuracy | §5 J-12 claim scoped; J-16 Unassessed check now tested (K-6); wrong-file previous report tested; §6 renumbered; `cr1_apply.py` docstring lists `extras_sha256` |

## 11. The third re-check's findings and what was done (v5)

| Finding | Done |
|---|---|
| L-1 runs replayed by date, not recorded order | recorded (store) order; the date only gates a build (the lead's answer); B1, B2 tested; the real-record probe C1 re-run |
| L-2 R3 blind to route A `r4_check` corrections of deciding items | such runs refused: record them as `deciding_corrected` (the lead's answer); B3 tested |
| L-3 contest causes for changes the contest did not make | D31 shown before and after → D31's cause; only state changes count; B5a–B5d and C2 tested |
| L-4 route A raises `pooled_new_majority` to "yes" | refused; a watch run pooling a deciding study must record it; B4 tested |
| L-5 K-1 refusal judged on R4 alone | judged on supersession as a whole; B7 tested |
| L-6 crash between COMMIT and rename | the temp report is kept after COMMIT; `.tmp` paths refused; manual rename stated (§2); C3 tested |
| L-7 ill-typed run fields | types and values checked in `_shape`; B8 cases tested |
| L-8 as-of state for empirical records only | every type; `open_as_of` drives the header; B9a, B9b and a page tested |
| L-9 promise with two open contests; R1 line omits dissolution | promise only with exactly one open; the R1 line names a dissolution; pages tested; wording check clean |
| L-10 note accuracy | store order stated; the cause rule's scope stated (§3 (8)); not-applied corrections listed; `render_tests.py` versioned in §1 |

## 12. The fourth re-check's findings and what was done (v6)

| Finding | Done |
|---|---|
| M-1 corrections and watch runs in two chains | one chain over both kinds, each correction checked against the coding as it then stands; watch items refused one by one (the lead's answer); R3 from new information read in §3 (4), §6 (9); D1, D1b, D9 tested; E1 re-run |
| M-2 a run recorded early, dated after a build, replayed ahead | `cr1_run_seen`: replay by first counting build, then recorded order (the lead's answer); D2, D3 tested; E2 re-run |
| M-3 the L-4 rule on same-side items, whole run refused | opposite-side items only; refused by item; D7 tested |
| M-4 §2 promise beside an open definitional contest | not shown while a definitional contest is open; page tested |
| M-5 finding note from the raw status; v0.5 query changed | from `concept_display` on v0.6; the v0.6 query kept on v0.5; page tested; identity test passes |
| M-6 the message for an uncommitted `REPORT.tmp` | compared with the last build's hash: rename or delete, as the case is; tested |
| M-7 note and code accuracy | §2 and §3 (4) rewritten for the single chain; the new-criterion rule disclosed; the patch's version line is 1.5 |

## 13. The fifth re-check's findings and what was done (v7)

| Finding | Done |
|---|---|
| N-1 R3 from new information without R4; a correction masked | R3 = corrections only (the lead's answer): R3 runs on the deciding coding with the corrections' changes; new information on a deciding study's reports refused by item; F1, F1b and a variant of F5 tested (the exact F5 sequence is the v1.7 test P-1 G5f); F7 re-run |
| N-2 K-1 inside one run depends on item order | judged against the pre-run state (the lead's answer); F2 and a superseded case tested in both orders; F8 re-run |
| N-3 a watch fill reverses a dispute's "unknown" | refused (the lead's answer); F4b tested |
| N-4 note and code accuracy | §2 and §3 (4) describe item refusals and the pre-run K-1 test; `item_id` in `refused_runs` stated; `_of` removed; D4's changed outcome stated in §5 |
| N-5 the finding note reads one `instance-of` link | reads every link |

## 14. The sixth re-check's findings and what was done (v8)

| Finding | Done |
|---|---|
| P-1 a correction lost after a refused deciding-study fill | the correction's fields for such reports keep the chain's coding and are reported; its real changes apply; the reason text now says why the information is not applied; G5f tested; G9 re-run (both variants) |
| P-2 "refuse the rest" refuses items that cannot end supersession | only items that can lower an opposite-side count are candidates; fresh and ruling-side items always apply; G1 tested in two orders; G8 re-run |
| P-3 note and docstring accuracy | "only another dispute can" corrected (it stays "unknown"); ruling-side new information on deciding items disclosed; §5 and §13 name the F5 variant correctly |
| P-4 re-statements compared as whole dicts | `independent_of` compared as a set, empty treated as absent; a new item with a deciding lineage is refused too, consistently; G5b tested |
| P-5 a linked concept outside `concept_display` ignored by the finding note | read by its stored status |

## 15. The seventh re-check's findings and what was done (v9)

| Finding | Done |
|---|---|
| Q-1 the P-1 rule undid a dispute's "unknown" | disputed fields are never kept; such a correction is refused whole (K-2); H1 tested |
| Q-2 the P-1 pattern on other deciding-run items, and fields the chain lacks | the keep-and-report rule covers every deciding-run item and fields or criteria the chain lacks, except disputed fields; H2 tested in both variants; H5 re-run |
| Q-3 every re-coding a K-1 candidate | a re-coding is a candidate only if it sets a field to "no" (or its lineages overlap); H4 tested |
| Q-4 two entries for a refused correction; applied corrections shown as refused | the entry is written only for an applied correction, once, marked `partial`; H3 tested |
| Q-5 the `replay` docstring; no P-5 render test | docstring updated; P-5 render test added |

## 16. The eighth re-check's findings and what was done (v10)

| Finding | Done |
|---|---|
| R-1 a correction coding a disputed field "no" refused whole | "no" keeps "unknown" and is reported; only "yes" refuses the correction (the lead's answer); J1 tested; J9 re-run with no violation |
| R-2 the `partial` entry | reason text tidied; a correction that changes nothing reads "nothing to apply"; §2 and the docstring describe `partial` entries |
| R-3 stale K-1 candidate wording | docstring and inline comment match `_can_lower` |

## 17. The ninth re-check's findings and what was done (v11)

| Finding | Done |
|---|---|
| S-1 route A corrections of R4-base items lacked the keep-and-report rule | `_keep_unheld` shared by both kinds of route A correction; kept items listed as `partial`; tested; K3r re-run on the real record |
| S-2 stale docstrings | `_keep_unheld`, `_drop_new_info` and `replay` docstrings cite R-1 and S-1 |
| S-3 weak R-1 test evidence | the self-test asserts the field stays "unknown"; mixed and "nothing to apply" cases tested; §5 says what J9 did and did not confirm |

## 18. The tenth re-check's findings and what was done (v12)

| Finding | Done |
|---|---|
| T-1 route A `pooled_new_majority` stricter than stated; real change lost | keep-and-report for a "no"/"unknown" change; "yes" still refuses the item; tested; L1 re-run |
| T-2 note and docstring accuracy | §3 (4) states the item-only refusal in route A `r4_check` runs; module docstring re-wrapped; §5 cites L1 for S-1. (The overwritten `/tmp/cr1re9/out/k3_apply_render.txt` was a scratch output; the tenth check's own copies are in `/tmp/cr1re10/`.) |

---
**Ratified as D172** (the lead, 2026-12-08: "Ratify as recommended (Recommended)"). §6 (1)–(6) and (8) take the recommended options; §6 (7) and (9) record the lead's earlier answers. Switch-on waits for the concept pipeline rewrite (§6 (2)).

**SEAL (convention b):** sha256 of everything above this line: `abfaf4613d321f073889029e4aade1bb667f9933a144df827414a193207e0d1e` · 2026-12-08
