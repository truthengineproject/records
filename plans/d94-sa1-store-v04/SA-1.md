# Store amendment SA-1: store v0.4, the fields and logs C1 needs (v2.1)

**Status:** **RATIFIED by the user, 2026-11-25, ~13:14 PT (D94)**, as v2.1: "Ratify both (Recommended)". With the user's decision on the mathematics order, "Defer it (Recommended)": **mathematics claims are outside C1 until a separate numbered amendment fixes their status order, before the first mathematics claim enters the store.** Architect. Implements `funding/c1-store-spec.md` v1.1 §1–§3: status order and move causes, matching fields, logs, and the firewalled store. It is the first of the store and gate amendments C1 (D91) needs before its seal. The gate amendment GA-1 and the C1 scripts (spec §4) are separate pieces, each with its own number.

v2 applied the audit of v1 (`SA-1-audit.md`: "revise", 1 BLOCKING, 5 MAJOR, 6 MINOR). v2.1 applies the re-check of v2 ("ratify with listed amendments": N1 BLOCKING, N2 MAJOR, N3–N5 MINOR). The mapping is in §9.

**Pinned (`SA1.sha256`):**
- builder `build_store_v04.py` `2c4a194f…`;
- build outputs `store.db` `ba9e280b…`, `logs.db` `ad6d6d47…` (before any log row) and `c1.db` `1ab1c2bc…` (empty).

Self-test PASS.

## 1. What changes, and what does not
- **Store v0.4 is a new copy.** It is built from store v0.3 (`store.db` `883f44bf…`, checked by hash before building) by a deterministic script: a byte copy, then additions.
- **Store v0.3 is not touched.** Run 5 (D76), teacher tools v0.5 and every frozen test keep using it.
- **No existing value changes.** Every v0.3 table, column and row is identical in v0.4, including every status, credence, evidence row and history row. The self-test compares them all. v0.4 only adds tables, columns and triggers.
- **Three files:**
  - `store.db`: the store. Its build hash identifies v0.4.
  - `logs.db`: append-only logs, beside it. They grow after the build, so they are outside the build hash.
  - `firewalled/c1.db`: in a directory **outside the store tree**. The builder refuses to place it inside.
- **Who uses v0.4:** C1 and D58's G3 scrutiny-parity test (neither built yet). Nothing else switches until a later decision says so.

## 2. Status order (spec §1)
New table `status_order (profile, status, rank, outside_kind)`, sealed with this amendment.

**Science:**

| In the order, lowest to highest | Outside the order |
|---|---|
| Disfavored = 0, Disfavored (correction only) = 0, Commonly held = 1, Supported = 2, Robust = 3 | Contested (`contest`); Pending, Unassessed, Foundational assumption, Convention (`entered_left`) |

**Rules for counting changes:**
- **Up or down move:** a change between two ranked statuses with different ranks.
- **Lateral change:** a change between two statuses of **equal rank**. "Disfavored" and "Disfavored (correction only)" are both rank 0, but the change is real. "Disfavored (correction only)" means the claim is disfavored on bias-corrected meta-analyses only, with no multi-site null (`concept_status.py`). Lateral changes are reported but are neither up nor down.
- **Contest event:** a change into or out of Contested.
- **Entered/left event:** a change into or out of the other outside statuses.
- **The total move rate counts up and down moves only** (C1 §4.1). Lateral changes, contest events and entered/left events are reported in their own rows.
- **This split never narrows review.** C1 §5's individual review covers every status change of a linked claim, whatever its kind.
- **Consequence:** a change from Pending or Contested to an assessed status never enters the move rate.
- Paper nodes carry no status (D73) and are excluded. The self-test fails on any status in `claims` that is not mapped.

**Mathematics: not sealed here.** A store claim in mathematics is a statement, and its displayed status comes from `statement_status` in `math_status_v16.py`. Those statuses run both for and against (proved, disproved, open), so they are not one linear order. The proof-link `RANK` table orders proofs, not statements, and is not a substitute.

No mathematics claim is in the store (D56). The mathematics order is fixed by its own numbered amendment **before the first mathematics claim enters**. It needs a decision on how the for and against directions are counted.

## 3. Why a status changed (spec §1)
New columns on `history`: **`cause`**, **`cause_rule`** and **`status_changed`**. `status_changed` is 1 if old ≠ new, 0 if equal, and NULL for rows about other fields.

**Causes:**
- `intake`: the first status a claim receives;
- `evidence`: from new evidence, including an evidence pass that leaves the status unchanged;
- `contest`: a contest ruling;
- `rebuild`: a recomputation under the same rules;
- `correction`: a data-error fix;
- `amendment`: a rule change.

**What counts:** only rows with `status_changed = 1` count. Among them, `evidence` and `contest` rows are **moves** (§2 decides up, down, lateral or event). `rebuild`, `correction` and `amendment` rows are **non-moves**, reported by cause (C1 §4.1, §5). `intake` is neither: a claim's first status is not a change. `intake` is the one cause added to spec §1's five.

**Enforcement:** triggers reject any new or updated `history` row whose cause is missing or not one of the six. They also reject a new status row whose `status_changed` is missing or does not equal (old ≠ new). A status can still be changed in `claims` without a history row, which is how the four gaps below arose. So **every C1 run checks for new gaps**: any claim whose current status differs from its last history row is listed, and a linked claim with a gap goes to individual review.

**Backfill of the 3,064 existing rows,** by fixed rules applied in order, first match wins:

| Rule | Rows | Cause |
|---|---|---|
| R1: the store's construction on 2026-11-18. Claims and concepts were created at 02:51 UTC; the 32 assessed concepts first received a status at 03:37 UTC. | 2,911 | intake |
| R2: the first status row of a claim added later | 0 | intake |
| R3a: store review issue 1, evidence-ID collisions (D73) | 1 | correction |
| R3b: store review issue 2, paper nodes carry no status (D73) | 119 | amendment |
| R4: concept-claim amendment A1 (a scope note) | 1 | amendment |
| R5: evidence pass 3 (D44), the concept re-assessment of 2026-11-18 at 18:08 UTC | 32 | evidence |

Any row no rule matches stops the build.

**R5 in detail:**
- 30 of its rows leave the status unchanged (`status_changed = 0`), so they count as neither moves nor non-moves.
- The 2 that change it are real moves from new evidence:
  - scarcity: Contested → Disfavored;
  - smartphone presence: Contested → Disfavored (correction only).
- These are the only status changes after construction, apart from R3b's 119 paper nodes.
- **Both are contest events under §2** (Contested → a ranked status), not up or down moves.
- **Their contests are still recorded as open.** CT-SCA-001 and CT-SMP-001 have `status = 'open'`, but their concepts left Contested at evidence pass 3. The concept status and the contest record now disagree. C1 §4.2 reads contest outcomes from rulings only (`contests.outcome`), so these changes count as contest events in measure 1, not as settlements in measure 2. Reconciling the two records is an open item for the contest machinery, outside SA-1.

**Gaps in the history** (new table `history_gaps`). Four claims have a current status that differs from their last history row: the change happened in v0.2 or v0.3 without a history row.

| Claim | Last history row | Status in v0.3 |
|---|---|---|
| EFF-39927ecc95 | Supported | Robust |
| EFF-9ceed5e2aa | Supported | Robust |
| EFF-e18dd62224 | Supported | Robust |
| EFF-99801e841e | Disfavored | Contested |

Their cause is not recorded and is not guessed. The self-test checks that no other claim has such a gap. For C1, **a claim's status at the link date is read from `claims.status` in the snapshot taken at acceptance, never reconstructed from history.**

## 4. Fields for matching (spec §2)
New columns on `claims`:

| Column | Filled with |
|---|---|
| `profile` | `science` for all 2,929 claims |
| `level` | `finding_paper`: 2,492 paper-level records, one per original study, counted per report; `finding_effect`: 203 effect-level findings, counted per experiment (D39); `finding_paradigm`: 5; `concept`: 110; `paper`: 119 nodes with no status |
| `domain_cluster` | NULL for all; spec §3.1 clusters are not assigned yet |
| `lineage_count` | NULL for all; the `lineages` table is empty, so the band is "unknown" |
| `intake_date` | the date of the claim's first history row; for the 78 concepts with no history row, the construction date 2026-11-18 |
| `exit_date` | NULL; set if a claim is merged or withdrawn, for exposure weighting. Claims are never deleted. |

**Matching level:** `finding_paper` and `finding_effect` are different levels, counted under different rules (D39, D53), and are never matched to each other.

**Disclosed:** every existing claim has the same intake date, so the age band cannot separate existing claims. Until lineages are recorded, matching of existing claims rests on profile, level and status. C1 §3's fallback order allows for this.

**Contests** gain `settled_at`, `outcome` and `direction`, so C1 §4.2 can be computed. `direction` is read against the contest's `sign_convention`. All six contests are open, so these are NULL.

## 5. Logs (spec §3), in `logs.db`
- **The logs are append-only, enforced by triggers.** Rows cannot be deleted. An audit event or report cannot be changed. A hold can change only one way: its outcome, set once, from `refused` to `false_alarm` or `confirmed`.
- **`audit_events`:** one row per audit, re-audit, contest opening, contest ruling or Teaching-Agent challenge routed to intake.
  - Each row records the claim, event type, date, run reference, sha256 of the inputs the deciding agent saw, and the outcome for a ruling.
  - A row must carry a run reference and an input hash unless it is backfilled. A ruling must carry an outcome.
  - **Backfill:** only the six contest openings, from `contests.registered_at`, with run reference `contest:<contest id>` and `backfilled = 1`. Earlier audits are in documents, not in the store, so they are not backfilled; C1's scrutiny counts start at the first acceptance.
  - **From v0.4 on:** every new process that audits, re-audits, opens or rules on a contest, or routes a challenge writes a row. Existing sealed harnesses are not changed.
- **`gate_holds`:** one row per refusal by **either input gate**, the D57 gate or the F4 gate (GA-1). Both are run, and their holds logged, by GA-1's wrapper.
  - Each row records the claim the refused field belongs to, the packet, date, gate hash, pattern class, run reference and outcome. After review, the outcome is `refused`, then `false_alarm` or `confirmed`.
  - C1 compares holds on linked and matched claims (C1 §4.4).
- **`gate_reports`:** the F4 gate's report-only class (a cited paper's funding acknowledgement), logged and never refused (C1 §4.4).
- **`human_interventions` (P8)** stays in `store.db`, where it already was. It gains `why` and `decision_ref`, so a row records who, what, which claim, when, why and the D-number. Empty at build. Rule-level user decisions are in the decision log; a decision about one claim gets a row here.

## 6. The firewalled store (spec §3, spec §7.3)
- **`c1.db`, outside the store tree,** holds:
  - `funders` and `entity_lists`;
  - `link_register`: claim, funder, rule R-a/R-b/R-c, Linker, date, snapshot hash, evidence;
  - `matched_sets`: the features matched on and any fallback used;
  - `f6_flags`;
  - `register_wording`;
  - `agreement_terms`, including amounts;
  - a `meta` table stating its access rule.

  None of these tables exists in `store.db`, and `store.db` does not name the firewalled path. The self-test checks both.
- **Access:** only the C1 scripts may open it. One of them is the **pattern exporter**, which writes the F4 gate's hashed pattern file. The other readers are the public-register publisher and the case-file builder. No vetter, Foundations Agent, Contesting Agent, Judge, gate or harness opens it directly; the F4 gate reads only the exported pattern file (GA-1).
- **Enforcement:**
  1. Separate file, outside the store tree. Where the machine allows, the directory is readable only by the account that runs the C1 scripts.
  2. **An access check at every C1 run** (part of the C1 scripts), which must:
     - (a) search every epistemic-role script, packet builder and sealed harness for the firewalled path and its table names;
     - (b) confirm that each epistemic session's file and tool permissions exclude the firewalled directory;
     - (c) scan every logged packet for content from `c1.db`. This is the C1 leak scan (C1 §4.4).
     - (d) verify that `claims` and `credence_basis` contain no register, link or flag text.
  3. The F4 gate refuses relationship text in any epistemic input.
- **Disclosed:** a session given general file tools could read `c1.db` if pointed at it; the auditor of v1 could. Protection comes from permissions, from never giving epistemic sessions general file access to that directory, and from checks (b)–(d). It is not a guarantee against a session that has broad file access.

## 7. Code
`build_store_v04.py`, with two commands: `build <v03> <out_dir> <firewalled_dir>` and `selftest <v03>`.

**Self-test:**
- v0.3 is unchanged on disk, and every v0.3 table, column and row is identical in v0.4;
- no NULL cause or profile;
- no unmapped status, and no paper node with a status;
- the four history gaps are listed and no other exists;
- the cause trigger rejects a row with no cause, and the status trigger rejects a status row without a matching `status_changed`;
- the logs refuse a delete, and a hold's outcome can be set only once;
- there are 6 backfilled audit events, and the log rejects an unreferenced audit event;
- no firewalled table is in `store.db`, and `store.db` does not name the firewalled path;
- the builder refuses a firewalled directory inside the store tree;
- two builds give byte-identical files.

**Result: PASS.**

## 8. Not in this amendment
- the mathematics status order (its own amendment, before mathematics intake);
- the F4 gate and the two-gate wrapper (GA-1);
- the C1 scripts: Linker input builder, link union, matcher, measures, tests, placebo, leak scan, access check, pattern exporter, case files;
- the public register and the C2 checklist (D59 §5);
- filling `lineages` and `domain_cluster`.

## 9. Audit findings → where applied
- **A1 (BLOCKING):** §3 R5; smartphone is `evidence`; the meaning of "correction only" is in §2.
- **A2:** §3 R5 and `status_changed`.
- **A3:** §3, the gaps table, and status at link date read from the snapshot.
- **A4:** §2, mathematics not sealed. The earlier draft's renumbering of `RANK` without "Contested proof" is withdrawn.
- **A5:** §4 levels.
- **A6:** §4 contest settlement fields.
- **A7:** §1 and §6.
- **A8:** §5 constraints and run references; holds from both gates; `gate_reports`.
- **A9:** §3 triggers.
- **A10:** §1, `logs.db`.
- **A11:** §2 counting rules.
- **Re-check of v2:**
  - **N1:** pinned hashes and `SA1.sha256`;
  - **N2:** the `status_changed` trigger and the gap check at every C1 run;
  - **N3:** append-only triggers;
  - **N4:** the R5 note on contest events and the two open contests;
  - **N5:** §2, the split never narrows review.
- **A12:** §2 outside statuses; §4 `exit_date`. §3's construction wording is corrected. History status strings with annotations are not mapped: the order applies to `claims.status`.

**SEAL (convention b):** sha256 of everything above this line: `c4aa30390eb688ba553638489a3b1be6fbdbfe3e0eca7f96d79d3e0f1034d396` · 2026-11-25
