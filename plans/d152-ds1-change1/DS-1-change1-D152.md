# DS-1 change 1: dispute store v0.4 for the reply display

**Status:** draft v2, 2026-12-06, Architect. v1 + the fresh check `records-audit/ds1-v04-check.md` (RATIFY WITH LISTED AMENDMENTS, 0B/6M/9m; V4-1 to V4-15 applied, not re-checked). **RATIFIED (D152, lead, 2026-12-06).** A logged change of the sealed DS-1 (D132, SEAL `7813c9dd…`, code `dispute_store.py` v0.3.6 `0305b07d…`), required by RR-1 (D150) §3 and §8.2. The sealed DS-1 text is not edited; this change, once ratified, is read with it (errata re-seal note).

## 1. What changes

| | v0.3.6 (D132) | v0.4.0 |
|---|---|---|
| Claim ids | `^[A-Z][A-Z0-9-]{1,40}$` | that, or the store's real form `(CON|EFF|CLM)-` + 10 lower-case hex (see §2) |
| `reply` | `--claim-version V`, any text | `--claim-version-file J`: the canonical JSON from `reply-version`, validated (one entry per named claim, the shared format, a 64-hex store hash) |
| `reply-version STORE_DB C1,C2` | — | new, read-only: per claim `claim_version()` and `claims.status`, plus the store file's sha256 (RR-1 §3.1, §4) |
| `replies-export DIR OUT --shown INDEX --store STORE_DB [--signatures SIG]` | — | new (RR-1 §3.3): every screened reply version with exactly `rpl_id`, `ref`, role, signature, version, per-claim claim version and status (the per-claim entries carry the store hash inside them), `screened_date`, `published_text` (the latest takedown text if any), removal grounds, `published_sha256`, `first_received` per claim. Leaves out (does not export) purged versions that were never taken down. Refuses: malformed or inconsistent claim versions (claim not in `--store`, or a history number above the store's); malformed index or signature files; signatures that are not plain names, or any signature on flagged student work; roles not allowed on flagged student work (`--store` is required, so the rule is never skipped); and any shown `rpl_id` whose shown hash has no matching `reply_published` or `reply_takedown` event (RR-1 §3.4) |
| `takedown DIR RESPONDENT VERSION --published-file F --grounds G` | — | new (RR-1 §3.7): only for a published version; the new text must be the shown text with further passages replaced by marks: each removed passage is not blank and lies wholly outside every existing mark, existing marks and all other text unchanged, one new mark per ground (two new marks side by side are refused: mark one passage per removal); dated not before the version's publication or its last takedown; stored in the new append-only table `reply_takedowns`; event `reply_takedown` with the new hash |
| `purge` | any submission | a **published** reply's submission only after a takedown (RR-1 §3.7) |
| `verify` | chain, triggers, store against log | also each takedown row against its event, and the new triggers |
| `upgrade DIR` | — | new: v0.3.6 store → v0.4. Adds `reply_takedowns` and its triggers; widens the log's event-type check to include `reply_takedown` by rebuilding `dispute_events` with every row copied unchanged (the hash chain is checked before and after and must be identical); records the upgrade in both meta tables. Each step checks its own state and runs in one transaction, so a run that fails midway can be re-run |

`claim_version.py` (new, beside the tool) holds the one shared `claim_version()` of RR-1 §4: claim id, the largest history id, and the first 12 hex of the sha256 of the claim's row (every column but `updated_at`), its evidence rows, its concept-evidence rows for a concept, and the SA-2 `paper_notices` and `ma5_gaps` rows once those tables exist (recorded as absent until then).

No command prints reply or submission text; errors name references, respondent ids, versions and hashes only (RR-1 §2). `replies-export` output holds reply text and is handled only by the lead and the lead's scripts.

## 2. A defect in v0.3.6 found while building this

The store's real claim ids are `CON-`, `EFF-` or `CLM-` followed by lower-case hex (e.g. `EFF-f9634b63a6`; all 2,929 claims). v0.3.6 accepts only upper-case letters and digits after the first letter, so **`new` refuses 2,894 of the 2,929 real claim ids** (only the 35 whose hex part is all digits pass): almost no dispute about a real claim can be logged with v0.3.6. The self-test used made-up upper-case ids, so it did not show. v0.4 accepts the real ids. The disputes address has been public since 03:10 UTC on 7 December (D148); until v0.4 is installed, a dispute that arrives is kept in the mailbox with its received date. Once v0.4 is in place, held disputes are logged **in order of receipt** with `new --received <date>`, so reference numbers follow arrival order; every time limit runs from the received date, and if the 7-day acknowledgement (T1, which needs the reference number) is missed, `deadlines` logs the miss and it is published with the quarterly figures.

## 3. Self-test

`dispute_store.py selftest` runs every v0.3.6 check (with v0.4 claim versions) and the v0.4 checks: claim-version validation; `reply-version` on a small store, read-only (file hash unchanged) with real-style ids; export fields exactly as listed, no address or submission text in the output, signatures checked; the shown check before and after `publish` and after each takedown; takedown refusals (no mark, other text changed, wrong ground letter, a mark with nothing removed, an existing mark dropped) and two successive takedowns; the purge rule; append-only `reply_takedowns`; `verify` catching an altered takedown row and a dropped trigger; the student-work role rule; `upgrade` on a v0.3.6-shaped store, chain unchanged, refused a second time. A canary string in the test reply never reaches the export after its takedown. `claim_version.py selftest` checks the format and that each covered field changes the version and `updated_at` does not. Both PASS.

## 4. Installing it (the lead, on the lead's computer, after ratification)

1. **Back up** the store folder: copy `~/TruthEngine-private/disputes` to `~/TruthEngine-private/disputes-backup-<date>`.
2. Keep the old tool as `dispute_store_v0.3.6.py`, copy in `dispute_store.py` v0.4.0 and `claim_version.py`, and check both sha256 against §5. Never run v0.3.6 on the store again.
3. `selftest` (must PASS), then `verify` and note its head (`HEAD@ID`).
4. `upgrade ~/TruthEngine-private/disputes`, then `verify --expect HEAD@ID` with the head from step 3: it must be OK and print the same head. If anything fails, restore the backup and tell the Architect (no text, only the error line).
5. Record the verify head in the record chain.
6. Keep a copy of each released site's `store.db` snapshot on the same computer, by its sha256, so `reply-version` can be run on the snapshot the live site was built from on a reply's received date (RR-1 §3.1).

Every claim version changes once when SA-2 adds the `paper_notices` and `ma5_gaps` tables (they move from "absent" to empty); reply versions recorded before then keep their recorded value, and the status-changed test compares statuses and history numbers, which do not change.

## 5. Files

| File | sha256 |
|---|---|
| `disputes/v04/dispute_store.py` v0.4.0 | `c8118dc9f99db79ce68cc1eb4666cb15be4136987966a8deafc18f725445782a` |
| `disputes/v04/claim_version.py` v1.0 | `c97aaa0536b31627fd130d0b9ff9a64d845730cfce9645bd53671d54eecf8200` |

**SEAL (convention b):** sha256 of everything above this line: `efb4a1c2dd4e30e9616a588d543d34d9d835cd4c3b6c18b4765ac2169df61f55` · 2026-12-06
