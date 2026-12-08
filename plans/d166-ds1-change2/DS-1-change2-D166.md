# DS-1 change 2 (D166): dispute store v0.4.1 for invitations to update and version confirmations (KA-1 §7, §8 Q1)

**Status:** RATIFIED, D166 (user, 2026-12-08: "Ratify, as recommended": C1–C7, the DS-1 §2 reading line, the kit step 14 line, and the window from the previous version's receipt). v1 had a fresh check (`records-audit/ds1-change2-check.md`): no blocking findings, 2 major, 9 minor; every finding applied (§5).

**What it amends:** sealed DS-1 (D132), as already changed by change 1 (D152). Read with both (errata re-seal note, as D152).

**Why:** KA-1 (D160) needs two things the store cannot yet do:
- **§7:** record that T9, the invitation to update, was sent. RR-1 §4 calls this "a manual event", and v0.4.0 has no such event type. KA-1 §7 lists this event, `confirm` and a self-test.
- **§8 Q1:** confirm every new reply version by a new code. The lead chose "New code each time". v0.4.0 refuses any second code from a respondent already confirmed on the dispute ("already confirmed (M3)"), and lets a later version be recorded without one. **C3 and C4 (enforcement in `reply` and `verify`) come from §8 Q1**, not §7: without them, "every new version is confirmed by a new code" would be a promise the store does not keep.

## 1. Changes

**C1. The manual event `update_invited`**, with detail `{"rpl_id": "RPL-YYYY-NNNN-<8 hex>-v<n>"}` in canonical form (no leading zero in the version). It is accepted only when all of these hold:
- the id names a reply of **this** dispute;
- that version **has been published**;
- the event is dated no earlier than that publication.

It is a manual event like the others: the lead writes it with `event` after sending T9 (KA-1 §6 step 14).

**C2. Version confirmations.** A fresh code confirmed by a **respondent** (author, supervisor, journal, parent or guardian) who is already confirmed on the dispute **and already has a reply on it** is no longer refused. Instead:
- the code is marked used;
- one row is added to a new append-only store table, `version_confirmations`: code id, dispute, role, respondent, date, the version it follows (`after_version`), and the version it was used for;
- the log gets an `identity_confirmed` event with `"update": true`.

Anyone else who is already confirmed is refused a second code as before (M3): a funder, or a respondent with no reply on the dispute yet. A version confirmation never adds a second confirmation row, so the respondent is still counted once. Codes are made and sent exactly as before (`code`, T2), within the same 30-day life and 5-try lock.

**Reading of sealed DS-1 §2** ("a respondent cannot be confirmed twice on one dispute"): read from this change's D-row as *never a second confirmation row; a later code confirms only a new reply version.*

**C3. A new reply version needs one.** A respondent's first reply on a dispute rests on their confirmation on that dispute. Every later reply by them on that dispute needs one unused version confirmation:
- made on that dispute after the previous version was recorded (it names that version);
- dated no earlier than the previous version's receipt and no later than the new version;
- used once (enforced by a trigger), then marked with the version it confirmed.

Version numbers still count across a respondent's disputes, as in v0.4.0; the rule above is per dispute.

**C4. `verify`** also checks:
- the version-confirmation rows and the `identity_confirmed` (update) events match one for one;
- every later reply on a dispute, logged after the store's v0.4.1 upgrade, used one.

Versions logged before the upgrade are not judged by a rule that did not exist yet. None exists: no reply has been received.

**C5. `upgrade`** takes a v0.3.6 **or** v0.4.0 store to v0.4.1, and refuses a store already at v0.4.1, including one made fresh by v0.4.1. Each step checks its own state, so a failed run can be re-run:
1. the log's event-type check is widened to every event type of this version, by rebuilding `dispute_events` in one transaction, every row copied unchanged, with the hash chain checked before and after;
2. `reply_takedowns` is added if missing;
3. `version_confirmations` is added if missing;
4. the meta tables record `upgrade_0.4` (only when it was needed) and `upgrade_0.4.1`.

**C6.** v0.4.1 commands on a store that has not been upgraded stop with "run `upgrade DIR` first", not a database error.

**C7.** `code --person` is accepted only for forwarded codes (editorial office, school, supervisor), as M5 meant. A T9 code with a name added would otherwise make a second respondent, who would need no version confirmation. Kit step 14 gains one line: *make T9's code with exactly the role, address and source kind of the first confirmation.*

## 2. Self-test and upgrade test (both PASS)

The v0.4.0 self-test still passes, with these cases changed on purpose:
- an already-confirmed author's second code is refused while the author has no reply on the dispute, and confirms a version once they have one;
- author A's and author B's second replies now need version confirmations first.

**New cases:**
- **Versions:** version 2 is refused without a version confirmation and accepted with one, which is then marked used; a third version cannot reuse it; a confirmation dated before the previous version was received cannot be used; a code confirmed before version 1 existed cannot confirm version 2; a respondent's first reply on a second dispute rests on that dispute's confirmation, and a later update on the first dispute needs its own code there.
- **M3/M5:** the same person through the editorial office makes a version confirmation, and the respondent list is unchanged; a funder's second code is refused; `--person` on a direct code is refused.
- **`update_invited`:** a bad or non-canonical id, an unpublished version, a date before publication and another dispute's reply are all refused; a correct one is accepted.
- **Tamper checks:** INSERT OR REPLACE on a used confirmation is refused; an extra confirmation row without its event fails `verify`.
- **Upgrades:** a v0.3.6 store gains every new type, chain unchanged, verify passing. A v0.4.1 store with the new table removed regains it. A store made fresh at v0.4.1 is refused. A second `upgrade` is refused. An un-upgraded store gets the instruction (C6).

**The real upgrade test** (`upgrade_test_v040.py`, run once at install): a sandbox store written by the **actual v0.4.0 code**, with a version 2 recorded under v0.4.0, is refused by v0.4.1 until upgraded, then upgrades with `verify` passing; version 3 then needs a fresh code; a second upgrade is refused. PASS here. The fresh check also ran the real v0.3.6 → v0.4.0 → v0.4.1 path, chain identical.

The replies tool's self-test and the RR-1 §8.4 canary test pass on this v0.4.1.

## 3. Installing it (the lead, on the lead's computer, after ratification; before KA-1 stage A, as KA-1 §7 requires)

1. **Back up** the store folder: copy `~/TruthEngine-private/disputes` to `~/TruthEngine-private/disputes-backup-<date>`.
2. Keep the old tool as `dispute_store_v0.4.0.py`, copy in `dispute_store.py` v0.4.1 and `upgrade_test_v040.py`, and check every sha256 against §4. Never run v0.4.0 on the store again.
3. `selftest` (must PASS), then `upgrade_test_v040.py` with the two folders (must PASS; sandbox only).
4. `verify` the live store and note its head (`HEAD@ID`). Record no reply on that day before step 5.
5. `upgrade ~/TruthEngine-private/disputes`, then `verify --expect HEAD@ID` with the head from step 4: it must be OK and print the same head (the upgrade writes no event). If anything fails, restore the backup and tell the Architect only the error line.
6. Record the verify head in the record chain.

One command per block, as usual. I will give the exact commands with the D-row.

## 4. Files

| File | sha256 |
|---|---|
| `disputes/v041/dispute_store.py` v0.4.1 | `5890e0c591e1a4dd65a883545e52fc6b60fd9423b41a0cc2fa8188207029c87c` |
| `disputes/v041/upgrade_test_v040.py` | `fe7c91d497b014f78c523e082c9832e3e2aedb8cc86e53bd101b9d637006bc3e` |
| `disputes/v041/claim_version.py` v1.0 (unchanged) | `c97aaa0536b31627fd130d0b9ff9a64d845730cfce9645bd53671d54eecf8200` |
| `disputes/v04/dispute_store.py` v0.4.0 (kept, for the record) | `c8118dc9f99db79ce68cc1eb4666cb15be4136987966a8deafc18f725445782a` |

## 5. Fresh check findings and what was done

| Finding | Done |
|---|---|
| V2-1 (major) versions counted across disputes | C3 is now per dispute (`after_version`); tested |
| V2-2 (major) a stale same-day code; M3 lost for others | C2 needs a reply on the dispute and respondent role; `after_version`; tested |
| V2-3 upgrade on a fresh v0.4.1 store | refused (C5) |
| V2-4 the `verify` date check | compares log times with the upgrade time; per-dispute rule |
| V2-5 counts in `verify` | one-for-one match |
| V2-6 no `no_replace` trigger | added; tested |
| V2-7 non-canonical ids | refused |
| V2-8 raw errors before upgrade | C6 |
| V2-9 a second respondent through T9 | C7 (option a) plus the kit line |
| V2-10 test gaps | added, including the real upgrade test |
| V2-11 this note | rewritten: C3 wording, §2 reading line, §8 Q1 source, real upgrade test, D152 install safeguards, KA-1 timing, files table, §4 choice below |

## 6. For the lead to decide

1. **Ratify C1–C7** (recommended), with the DS-1 §2 reading line and the kit step 14 line.
2. **A version confirmation's window**: from the previous version's receipt up to the new version, tied to that previous version (recommended). D127 §5 lets a respondent "replace their reply at any time", so this accepts an update sent while the earlier version is still in screening. Or from the previous version's publication: stricter, but it would refuse such an update.

**SEAL (convention b):** sha256 of everything above this line: `6f0166f868d43e7dd3592ea7522acc734b7d2a31cd47c679328b1e01a7d67dee` · 2026-12-08
