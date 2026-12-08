# Store amendment SA-2: store v0.5, the reply markers and the review gate's tables (DRAFT for the lead)

**Status:** v3.1, 2026-12-07, Architect. **Ratified D158** (the lead, 2026-12-07): "Ratify, as recommended" (§8 (a), (b), (c), (e) as drafted); replies base URL (§8 (d)): "truthengineproject.github.io/replies".
- v1 (`SA-2-v1.md`, builder v1.0 `build_store_v05-v1.0.py`) was audited fresh: REVISE, 1B/10M/12m (`records-audit/sa2-audit.md`).
- v2 (`SA-2-v2.md`, builder v1.1 `build_store_v05-v1.1.py`) was re-audited: RATIFY WITH LISTED AMENDMENTS, 0B/4M/9m (`records-audit/sa2-reaudit.md`).
- v3 (builder v1.2) applied A1–A4 and the minors and was confirmed: RATIFY WITH LISTED AMENDMENTS, 0B/0M/6m (`records-audit/sa2-confirm.md`).
- v3.1 (builder v1.3) applies c1–c6 (end of §11); not re-checked.

SA-2 implements the store part of RR-1 (D150): §3.5, §4, §5 ("Students" and `PROC-DSP-1`), §7.4 and §8.2 "SA-2". The renderers (v0.6 and v0.4.1), the lead's scripts, the wording check and the kit amendment are separate pieces, each with its own D-row.

**Pinned (`SA2.sha256`, written at ratification):**
- builder `build_store_v05.py` v1.3 (`434b100f…`);
- build output `store.db` (`ff22029a…`), built with no markers and no blocks, and with the replies base URL `https://truthengineproject.github.io/replies/` (§8 (d), as decided).

The self-test passes. It requires `claim_version.py` v1.0 (`c97aaa05…`, DS-1 change 1, D152) and checks its hash.

## 1. What changes, and what does not

- **Store v0.5 is a new copy.** It is built once from store v0.4 (`store.db` `ba9e280b…`, checked by hash) by a deterministic script: a byte copy, then additions. No clock is read.
- **The pinned build and the live store are two files.**
  - `phase2/store_v0.5/build/store.db` is the pinned build output, never written to again.
  - At ratification it is copied to `phase2/store_v0.5/live/store.db`. That **live** store is the one in use for everything RR-1 adds. It is updated in place only by the lead's rows (§4, §5) and by `markers` and `add-blocks` (§2, §3).
  - `build` refuses to write over an existing file, so a live store can never be rebuilt over by mistake.
  - The live store's file hash is chained at every release.
- **Store v0.4 is not touched.** C1, GA-1 and every frozen test stay on v0.4 (§8 (b)). The live site stays on v0.4 until renderer v0.6 is ratified and its identity test (RR-1 §6) passes on v0.5.
- **No existing value changes.** Every v0.4 table, column and row is identical in v0.5, `history.id` values are unchanged, and v0.4's indexes and triggers are kept. The self-test compares them all. v0.5 adds tables, two columns and triggers. In `store_meta`, the version keys and the `logs` line change, and two keys are added.
- **`human_interventions` becomes append-only** from v0.5 (it has no rows today), so the review rows the gate relies on cannot be edited or re-pointed.
- **Logs.** `logs.db` (SA-1 §5) stays beside v0.4 and is not copied; `store_meta.logs` says so. v0.5's first users, the renderers, do not read the logs. A later switch of C1 to v0.5 would say how they move.
- **Which store each dispute-store command uses.**
  - `reply-version` uses the store the live site was built from (v0.4 now, v0.5 after the switch), as RR-1 §3.1 says.
  - `replies-export --store` is **always given v0.5**. Given v0.4, it would silently skip the students check, because v0.4 has no `work_flags`.
- **Disclosed: every claim's version string changes from v0.4 to v0.5.** `claim_version()` records the SA-2 tables as "absent" in v0.4 and as empty lists in v0.5. All 2,929 claims are affected; this was checked.
  - Replies recorded before the switch carry v0.4 strings.
  - This is harmless because the "status changed" test uses the status and the history number, never the hash, and no renderer may compare a reply's hash with the current one.

## 2. Reply markers (RR-1 §2, §3.5, §4, §5)

**The input** is `reply_markers.json`, written on the lead's computer from the reply export. It holds only versions listed in the `--shown` index, in the lead's chosen order (respondent order, RR-1 §5: by first `reply_received` date). Each entry holds **exactly** these keys:
- `rpl_id`, `claim_id` and `role`;
- `claim_version`;
- `status_at_writing`.

The link is not taken from the input (§8 (d)).

**Refused.** `check-markers` (also run by `build` and `markers`) refuses the whole file if:
- an entry has extra or missing keys;
- a value is not a string (`status_at_writing` may be null, below);
- an `rpl_id` is not exactly the dispute store's form `RPL-YYYY-NNNN-<8 hex>-v<n>`;
- a role is not author, supervisor, journal or parent_guardian;
- a `claim_version` does not name the entry's claim, or its history number is above the store's;
- the claim is unknown;
- the claim is a **concept** (§8 (c));
- an (`rpl_id`, `claim_id`) pair appears twice;
- `status_at_writing` is not null exactly when the claim has no status (paper nodes, D73), or is otherwise not a status the store uses.

All patterns are ASCII and must match the whole value (so no trailing newline). Errors give the entry position, the reply id and counts, **never values or key names**. The self-test plants text both as a value and as a key name and checks that neither appears in any error.

**The table** `reply_markers(rpl_id, claim_id, attach_kind, attach_id, role, claim_version, status_changed, link, ord)`:
- **Fields.** It has exactly the RR-1 §3.5 fields, the attach point as kind and id, and `ord`, the entry's position in the file. `ord` is an ordinal, not a date.
- **Nothing else.** No text, signature, date or supersession field. The renderer works out supersession from the respondent and version inside `rpl_id`.
- **`link`.** It is always `<replies base URL> + rpl_id + ".html"`, enforced by a `CHECK` on the table. The base is fixed in `store_meta` at build, and a trigger forbids changing it.
- **`status_changed`** (RR-1 §4) is 1 if `claims.status` now differs from `status_at_writing`, or if a history row for the claim with `status_changed = 1` is newer than the version's history number. A paper node is always 0. `history_gaps` rows all predate any reply, so they need no handling.
- **Attach points,** one row each (RR-1 §5; §9 Q8):
  - `claim`: the named claim's own page;
  - `paper_listing`: each paper the claim is `reported-in`;
  - `concept_finding`: each concept the claim is an `instance-of`, beside that finding's line;
  - `concept_evidence`: each `concept_evidence` row whose normalised DOI equals the claim's `orig_doi`, or else its `paper_doi`.

  Never a concept's status line, lists, the search index or home. On the real store this gives 208 paper-page and 208 concept-page placements across 119 paper pages and 109 concept pages, and no `concept_evidence` match today.

**Later releases: `markers STORE reply_markers.json`.** It replaces the markers in place, in one transaction, and recomputes `status_changed`. It prints the (`rpl_id`, `claim_id`) pairs that went from 0 to 1, which is the list for the T9 invitations (RR-1 §4). It touches no other table (self-tested). The lead's site build runs it before rendering.

**Packet builders never read `reply_markers`** (RR-1 §3.5). `scan-readers FILE …` is a text lint run on every packet builder at each release screen. **The RR-1 §8.4 canary test is the real check.**

## 3. Blocks (TA-1 C2; RR-1 §5)

- **The table** `blocks(block_id, sha12, text, introduced_by)`. `add-blocks` adds new versions, and triggers forbid editing or deleting one, so a citation such as `PROC-DSP-1@<sha12>` always resolves.
- **Empty at build.** The first live version is the kit step 13 text.

## 4. Students (RR-1 §5)

- **The table** `work_flags(claim_id, flag, human_interventions_id)`. The flag is `student_unpublished` or `author_under_18`.
- **Lead only.** A trigger requires a `human_interventions` row for that claim with `who = 'lead'`, `what = 'set work_flag <flag>'` and a D-number (`D` followed by digits only).
- **The whole work.** A flag is recorded on the paper node and on every claim reported in it, or on a legacy paper-level claim alone. `check` fails otherwise. This is needed because DS-1's export looks up flags only for the claims a reply names.
- **Append-only.** A flag cannot be updated or deleted. Removing a flag would expose a student's name, so it needs a logged amendment.

## 5. The review gate's tables (RR-1 §4, §7.4)

**`paper_notices`:** retraction, correction or expression of concern.
- **Contents:** a link (`https://` only, no spaces or newlines), the quoted reason and its attribution (W6), a date, and a `notice_group`.
- **Lead only.** Each insert needs the lead's D-numbered row `notice <group>`. The table is append-only.
- **Every covered claim gets a row.** A notice is recorded on every claim the work covers: the paper node, every claim `reported-in` it, or the legacy paper-level claim. All of those rows share one `notice_group`.
- **Effect on findings.** Because `claim_version()` reads notices per claim, every finding on those claims changes version and is withdrawn until it is reviewed again (FC-1 §2). This is self-tested.
- **Checked.** `check` fails unless each notice group's claims are exactly one work's claims, checked both downward (the paper's effects) and upward (an effect's paper node and its sibling effects), and share one kind, link and lead row.

**`ma5_gaps`:** a mathematics claim's MA5 gap code, with its profile version and the lead's row.
- A trigger refuses any claim whose `profile` is not `mathematics`. There are none today; the order is still to be fixed (SA-1 §2).
- The table is append-only.

**`findings` and `finding_checks`.**
- **`findings`** holds one row per finding text (kinds as RR-1 §7.1). It is never updated or deleted: a changed text is a new finding.
- **`finding_checks`** holds the FC-F reports. It is append-only, and a trigger requires each check to name an existing finding with that finding's own text hash and claim version.
- **`check`** fails on any finding whose `text_sha256` is not the sha256 of its text.
- **The gate never trusts the stored hash.** Renderer v0.6 must recompute the sha256 of the text it renders and match it to the review row and the latest PASS. That requirement is carried into v0.6's tests.

**`human_interventions`** gains `text_sha256` and `claim_version`, so the lead's review binds to one text and one version (RR-1 §7.4 (b)). It is append-only (§1).

**The seven-items flag** (RR-1 §7.4 (d)) is `store_meta.all_seven_d127_items`, value `<0|1>:<row id>`, set to `0:0` at build (D146).
- **Changing it.** A change, in either direction, needs a **new** `human_interventions` row (an id above the last one used) with `who = 'lead'`, `what = 'set all_seven_d127_items=<value>'` and a D-number.
- **Bypasses refused.** Triggers refuse inserting, deleting or renaming the key and reusing a row. Each bypass the audit tried is self-tested.

**No row is ever replaced.** SQLite fires no delete trigger for `INSERT OR REPLACE`, so every append-only table also has a trigger that refuses an insert whose key already exists: `human_interventions`, `findings`, `finding_checks`, `paper_notices`, `ma5_gaps`, `work_flags` and `blocks`. `human_interventions` ids cannot jump above the next id, so a row with an inflated id cannot freeze the flag (ids at or below zero are accepted and harmless).

**What `check` cannot see.** It checks that every SA-2 trigger exists by name, and that the seven-items flag names a qualifying lead row. It does not compare a trigger's body, so a trigger replaced under the same name by someone with SQL access passes. The live store's hash, chained at each release, is the guard against that.

**What the triggers are for.** `who = 'lead'` is a convention the lead's scripts write. The triggers catch mistakes and stray agent writes; they cannot stop someone with direct SQL access to the live file. That access is limited by keeping the live store on the lead's computer and the Architect's build folders, and every release chains its hash.

All of these tables are empty at build. **The store has no findings of error today.**

## 6. Checks

**`check STORE`** runs at every build and release screen. It verifies:
- that every SA-2 trigger exists (a dropped trigger is reported);
- every block's `sha12` against its text;
- that work flags cover whole works;
- every finding's hash;
- notice coverage;
- foreign keys for the SA-2 tables;
- that no marker sits on a concept's own page.

**The self-test** covers:
- determinism, and every v0.4 table, row, index and trigger unchanged;
- each trigger and bypass;
- a valid notice path that changes the effects' versions;
- a mathematics-only refusal;
- a DS-1-format id;
- attach points, including a `paper_doi` match on a sandbox `concept_evidence` row;
- `status_changed` by status, by history, and for a paper node;
- concept refusal;
- the in-place `markers` update and its 0→1 list;
- every refusal, with no text in its error;
- the lint.

## 7. Files and order

- **New:** `phase2/store_v0.5/build_store_v05.py` v1.3, `SA-2.md`, `SA2.sha256` and `build/store.db`. They are chained and stamped on ratification.
- **Next pieces (RR-1 §8.2–8.3):**
  - the kit amendment;
  - renderer v0.6 and teaching renderer v0.4.1, including the "… and N more" case: a reply-named finding beyond the first 8 on a page must still show, a note from the audit;
  - the lead's scripts, including the one that writes `reply_markers.json` in respondent order;
  - the wording check and its corpus;
  - the canary test;
  - the scope audit.
- **DS-1 note.** `claim_version.py`'s format pattern also accepts a trailing newline and non-ASCII digits (audit m1). The builder's own checks are strict. Tightening `claim_version.py` is a separate logged change.

## 8. For the lead to decide

- **(a) Ratify SA-2** (this text, v3.1) as above. *Draft:* yes.
- **(b) Stores.** C1, GA-1 and the frozen tests stay on v0.4; the site switches to v0.5 only with renderer v0.6. *Draft:* yes.
- **(c) A reply that names a concept claim.** The lead's script drops such entries before writing the file, because a single one refuses the whole file. RR-1 gives no placement for one (§5, §9 Q8: never the status line), so the builder **refuses** it with an id-only error. *Draft:* refuse, logged as a reading of D127 §5. A respondent's reply about a concept's general claim is shown through the findings it names, if any. **Alternative:** a separate line on the concept page, below the status line, which needs a renderer rule.
- **(d) The replies base URL** (RR-1 §9 Q1's separate replies repository; reply pages named `<rpl_id>.html`). **Decided: `https://truthengineproject.github.io/replies/`** (GitHub's own address; no DNS step). The draft had proposed `https://replies.truthengineproject.com/`. It is fixed in the build, and changing it needs a new build. The `replies` repository under the `truthengineproject` account must exist before any reply is published.
- **(e) Respondent order.** *Draft:* the order of the lead's file, which the lead's script sorts by first received date, stored as `ord` (an ordinal, not a date). **Alternative:** the renderer orders by `rpl_id`, which is in reference-number order.

## 9. Not changed

The dispute store (DS-1 v0.4), `claim_version.py`, the v0.4 store and its builder, `logs.db`, and the live site.

## 10. Answers to the audit of v1

| Finding | Fix |
|---|---|
| B1 the dispute store's reply ids refused | The exact DS-1 format, whole-value, ASCII (§2) |
| M1 no in-place markers; stale `status_changed`; no 0→1 list | `markers` command, in place; the 0→1 list printed; other tables untouched (tested) (§2) |
| M2 the link as free text | The link is derived from a fixed base plus `rpl_id`, with a `CHECK`; the base is fixed by a trigger (§2, §8 (d)) |
| M3 key names in errors | Counts only; text planted in a key name is tested |
| M4 paper nodes refuse the file | Null allowed exactly when the claim has no status (§2) |
| M5 a concept gets a `claim` marker | Refused with an id-only error; `check` also refuses one; decision §8 (c) |
| M6 the concept_evidence match uses `orig_doi` only | `COALESCE(orig_doi, paper_doi)`; tested |
| M7 the flag can be bypassed | Insert, delete, rename and reuse refused; a new lead D-numbered row is needed both ways (tested) |
| M8 work flags: any row, and removable | Lead row with `what` and a D-number; append-only |
| M9 the gate binding fails open | `findings` and `finding_checks` never edited or deleted; checks bound to the hash and version; `check` verifies hashes; `human_interventions` append-only; the renderer recomputes hashes (§5) |
| M10 a paper notice misses its effects; links unchecked | Notice groups over every covered claim, checked; `https://` only; a version change is tested (§5) |
| m1 anchors and digits | `fullmatch`, ASCII; `claim_version.py` noted (§7) |
| m2 `status_at_writing` garbage | Must be a store status, or null for a paper node |
| m3 `logs` line | Reworded, with a `compare()` exemption |
| m4 respondent order | `ord`; §8 (e) |
| m5 shown versions only; supersession | §2 |
| m6 version disclosure | §1 |
| m7 foreign keys, gap codes, blocks, CHECKs | `check` foreign keys; mathematics-only gaps; append-only blocks; `CHECK`s on the markers |
| m8 the lint | Stated; the canary test is the real check (§2) |
| m9 self-test gaps | All covered (§6) |
| m10 "and N more" | Carried to renderer v0.6 (§7) |
| m11 `history_gaps` and the 0→1 list | §2 |
| m12 the flag off also needs a row | §5 |

## 11. Answers to the re-audit of v2

| Finding | Fix |
|---|---|
| N1 `INSERT OR REPLACE` gets round every append-only trigger | A no-replace trigger on each append-only table; tested for every table the re-audit tried (§5) |
| N2 the students rule fails open on a sibling claim | Flags cover the whole work; `check` enforces it (§4) |
| N3 notice coverage checked downward only | Both directions, plus one kind, link and lead row per group (§5) |
| N4 `build` deletes a live store; live file not named | `build` refuses an existing output; pinned and live files named (§1) |
| m1 dropped triggers | `check` lists missing triggers (tested) |
| m2 loose lead rows; id freeze; convention | D-number digits only; sequential ids; §5 states what triggers can and cannot do |
| m3 `rpl_id` and `claim_version` CHECKs | Tightened on the table |
| m4 `v0`, `v0001` | Refused (`v[1-9]…`) |
| m5 a list or dict `status_at_writing` | An id-only error (tested) |
| m6 a pair already 1 when first shown | Not on the 0→1 list, literally per RR-1 §4: there was no earlier version to compare. The lead's script may list first-shown changed pairs separately |
| m7 carriage return; group row reuse | Refused; `check` requires one lead row per group and one work per group |
| m8 `sha12` | Checked by `check` |
| m9 a concept entry refuses the file | §8 (c): the script drops them first |
| For renderer v0.6 | The seven-items flag value is `0:0` / `<0|1>:<id>`; v0.6 reads the first character |

**Confirm check of v3** (`records-audit/sa2-confirm.md`, RATIFY WITH LISTED AMENDMENTS 0B/0M/6m), applied in v3.1 and builder v1.3, not re-checked:
- **c1 stale text and pins:** fixed; `SA2-draft.sha256` now pins this text too.
- **c2 `check` limits:** stated, and `check` now verifies the flag's lead row.
- **c3:** the `claim_version` CHECK ties the value to its own claim.
- **c4:** notice links must be printable ASCII.
- **c5:** the id wording is corrected.
- **c6:** group labels are printed as a hash.

Self-test PASS.

**SEAL (convention b):** sha256 of everything above this line: `0e2b917db2d03cabdae35729ca9f2595f971025e7b7da41a7b7699c47000f703` · 2026-12-07
