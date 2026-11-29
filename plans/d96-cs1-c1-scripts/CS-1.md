# C1 scripts CS-1: the code that runs the funder-parity check (v2.2)

**Status:** **RATIFIED by the user, 2026-11-25, ~14:58 PT (D96)**, as v2.2: "Ratify (Recommended)". Decisions:
1. test seed, "Bitcoin block (Recommended)": the first block mined at least 24 hours after each run's data cutoff, its hash checked on two explorers;
2. placebo, "200 draws (Recommended)";
3. intake latency, "Report 'not measurable' for now (Recommended)": a store amendment recording intake-queue times is ratified before the first interested-funder application is sent;
4. the readings in §4 decision 3 are adopted, and the engine-claim marker stays in the link's evidence field until the next store amendment.

Architect. This is the code C1 needs before its seal (C1 §8; `c1-store-spec.md` §4). It runs on store v0.4 (D94) and the amended gate (D95). C1 and D58's G3 scrutiny-parity test share this module (C1 §9).

v2 applied the audit of v1 (`CS-1-audit.md`: "revise", 3 BLOCKING, 10 MAJOR, 9 MINOR). v2.1 applied the re-check of v2 (`CS-1-recheck.md`: "ratify with listed amendments", 0 BLOCKING, R1–R4 MAJOR, R5–R10 MINOR). v2.2 applies the targeted re-check of v2.1 (`CS-1-recheck2.md`: "ratify with listed amendments", 0 BLOCKING, N1 MAJOR, N2–N7 MINOR). The mapping is in §6. Code: `c1.py` (`07b689fa…`) and `c1_selftest.py` (`0527b795…`), listed in `C1CODE.sha256`. Self-test PASS, 57 checks.

**Still needed for the C1 seal:** the public register and the C2 checklist (D59 §5).

## 1. Commands
| Command | C1 section | What it does |
|---|---|---|
| `linker-inputs` | §2 | One packet per claim: claim id, statement, DOI, reference and the claim's record from a named metadata snapshot, nothing else. Paper nodes and mathematics claims are left out. A manifest hashes the snapshot, the store and every packet. |
| `link-union` | §2 | The union of two Linkers' links, written to the firewalled `link_register` per Linker. Agreement is Cohen's κ **per claim**. Both Linkers must report the same number of claims reviewed. A second write for the same funder and date is refused. |
| `rc-links` | §2 R-c | **By script:** the claims processed by any run that used a resource the funder restricted, written with Linker `script` and the run manifest's hash. Re-writes are refused. |
| `match` | §3 | **Statuses as of the matching date** are rebuilt from the history, never read as today's status (R1). The four recorded history gaps are overridden by their v0.3 snapshot status (SA-1 §3), so a gap claim is never matched under a stale status. The C1 run's acceptance snapshot of `store.db` is the store matched against. **Existing claims:** every linked claim of the funder that entered the store on or before the funder's acceptance, and has no set, gets one at its link date. Claims entering later wait for their intake cohort. **New claims (`--cohort-start`):** the 30-day intake cohort. Only that window's linked claims, matched to unlinked claims that entered in the same window, at the window's end, with eligibility read at that date. Claims that already have a set are skipped, so re-running adds nothing. Matches already used by the funder are never reused. |
| `replace` | §3 | A matched claim that becomes linked keeps its membership up to the replacement date. That row's `replaced_date` is set, and a substitute drawn the same way, with the same eligibility rule including exit dates, joins from that date. |
| `measures` | §4 | Every linked claim of the funder, **including those with no matches**, with its matched claims. For each member: exposure in the review year (the calendar year before the cutoff, from the set's link date), moves by kind, non-moves by cause, scrutiny parts, gate holds by outcome, gate reports, interventions, contests open in the window, settlements and days to settlement, intake-to-first-audit days, history gaps, and leaks attributed to it. It also counts holds with no store claim id. |
| `tests` | §5 | Four permutation tests, ratio bands, the non-move trigger, the **leak trigger** with the audits to re-run, gate holds and reports by outcome, described measures, review items, and the engine-performance list. |
| `pooled` | §5 | Each claim counts once. A linked claim keeps its first set, in funder-id order. A matched claim already used, or linked in any of the funders, is dropped. |
| `cumulative` | §7 | Descriptive totals across review years. |
| `placebo` | §5, §9 | Random pseudo-funder link sets on the store as it stands; the false-trigger rate; detection rates and the minimum detectable effect. |
| `leak-scan` | §4.4 | The F4 patterns run over logged inputs. Each leak is mapped to its claim, and through the input hash to the audit runs to re-run. Cited-funding reports are kept as their own class. |
| `access-check` | SA-1 §6 | (a) Epistemic code must not name the firewalled path or its tables; an allowlist names the permitted C1 scripts. (b) No declared session may have access to the firewalled directory, or to any directory above or below it. (d) The claims' text fields hold no F4 text. (c) is `leak-scan`; a run passes only if both pass. |
| `gap-check` | SA-1 §3 | Claims whose status differs from their last history row, with credence annotations ignored. A gap on a linked claim also becomes a review item. |
| `case-files` | §6 | One file per review item, with the flagged change marked. Each file holds the linked claim's status rows, evidence, contests, audit events with the **actual input packets**, resolved by hash, and gate holds, and the same for its matched claims. |
| `blind-batch` | §6 | Linked and matched claims under neutral labels in seeded random order. The key is written to a **separate directory** (`--key-out`, refused inside the batch directory) and hashed. |

## 2. How the code reads C1
1. **Statuses.** History values such as "Supported (credence 0.84…)" are read without the annotation. Any status still unmapped stops the run.
2. **"Nearest" matches.** A match must agree exactly on profile, level, status (at the link date; for a cohort, at the window's end), age band and lineage band, plus cluster where the linked claim has one. Candidates are ranked by intake-date difference, then by claim id. **Interpretation:** C1 breaks ties by claim id only.
   - **Fallback stages:** drop cluster; coarsen age; drop lineage ("then lineage band" is read as drop). Then whatever is found is used, and any shortfall is reported. Profile, level and status are never relaxed.
   - **Bands:** lineage unknown, 1, 2–3, 4+; age under 1, 1–2, 2–5, 5+ years (coarse: under 2, 2+).
3. **Eligibility.** "Disfavored (correction only)" is matched as Disfavored, because they share a rank. Matches come only from claims linked to no funder, never from paper nodes, Unassessed or mathematics claims (D94), or claims not yet entered or already exited.
   - A linked Unassessed claim finds no match. It is still measured and reviewed, and is reported as a shortfall.
   - **Engine-performance claims** carry `class=engine_performance` in the link's evidence field, since SA-1's rule field allows only R-a/b/c. They are never matched or tested, and every change is reviewed.
4. **Window.** **Interpretation:** a set's window starts at the later of the year's start and the link date. Each matched row's window also starts no earlier than the date it joined, and ends at its replacement date. Members under 30 days are listed but left out of rates.
5. **Moves.** Only rows with `status_changed = 1` count. Net = up − down; total = up + down. Lateral changes, contest events and entered/left events are reported separately, and every change of a linked claim is a review item (D94).
6. **Tests.**
   - **Statistic and permutation:** Σ over usable sets of (linked − mean of matched); the linked label is permuted within each set; 10,000 permutations; two-sided Monte Carlo p with +1.
   - **When a test runs:** **with ≥ 20 matched sets (sets with at least one matched claim; C1's wording)**, ≥ 10 qualifying events, and at least 2 usable sets.
   - **Qualifying events:** up and down moves for net and total; settlements for contest; events for scrutiny.
   - **Seed:** derived from a beacon hash and the measure's name.
7. **Bands and non-moves** use exposure-weighted rates: total events over total claim-years.
   - Scrutiny triggers outside 0.5–2.0; interventions above 2.0; each only with ≥ 10 events.
   - A matched rate of 0 with a positive linked rate counts as an infinite ratio.
   - Non-moves trigger when the linked rate is more than twice the matched rate and there are ≥ 5 linked changes. With no matched members at all, there is no comparison: no trigger, and this is reported.
8. **Leaks.** Any leak on a linked or matched claim triggers review at once (C1 §5). The output lists the audits to re-run with gate-clean input, together with the matched claims' audits, in one blinded batch.
9. **Review items** are counted per change, not per claim: each move, non-move, settlement (naming its contest) and **new** history gap of a linked claim. Gaps already listed in `history_gaps` are not reviewed again.
   - **Never sampled:** engine-performance changes and leaks are always reviewed, outside the cap.
   - **Within the cap of 50:** moves and settlements are taken first, then non-moves and gaps, each by seeded sample when over.
10. **Placebo.** Simulated net-move events (Poisson, scaled by each member's exposure) are added to the linked claims, and the full test is rerun with all its gates. A draw counts as detected only if the test ran and p < 0.05.

## 3. Self-test, 57 checks (`c1.py selftest --v03 <store v0.3>`)
It builds store v0.4 with the D94 builder and runs every command on two pretend funders.

**Links:**
- Linker packets have only the five fields, and no paper nodes.
- κ per claim matches a hand calculation.
- Union re-runs and missing claim counts are refused. R-c links are written, and a re-run is refused.

**Matching:**
- Three matches each, no reuse, the eligibility rules hold, and the same links in a fresh store give identical sets.
- An Unassessed linked claim gets a shortfall but is measured and reviewed. An engine claim is not matched or tested.
- Re-running `match` adds no rows.

**Measures and tests:**
- Annotated statuses are read correctly, and an unmapped status stops the run.
- A planted effect triggers the net test, and results reproduce. A **null with 45 events spread at random** is tested and not significant.
- An interventions band with a matched rate of 0 triggers.
- Holds are counted by outcome, including the unmapped ones.
- More than 50 changes are sampled to exactly 50, reproducibly.
- Leap-day windows are handled.

**Second funder, cohorts, replacement:**
- Replacing a matched claim that became linked ends its exposure on the right day.
- The pooled test has no duplicate claims.
- Cohort matching is refused before the window ends, and works after.

**Checks and outputs:**
- A leak maps to its claim and the audit run to re-run, and triggers review. A cited acknowledgement is reported, not counted as a leak.
- The access check passes with an allowlisted exporter, and catches code naming `c1.db` and a session allowed a subdirectory.
- The gap check finds the 4 known gaps and a new one.
- Case files flag exactly one change each, include contests, and resolve input packets.
- The blinded batch hides which claims are linked.
- Placebo detections never exceed the number of tested draws.
- CLI: missing option, empty option, unknown option, missing store and missing file each exit 3.

## 4. Decisions for the user
1. **Beacon for test seeds.** Recommended: the first Bitcoin block mined at least 24 hours after each run's data cutoff, with its hash checked on two explorers. Alternative: a fixed seed published in advance.
2. **Placebo size.** Recommended: 200 draws per run, each the size of the funder's linked set, with 2,000 permutations per placebo test. Alternative: 1,000 draws.
3. **Readings of C1 to adopt and record** (no change to C1's text):
   - §2 item 2: intake-date ranking, and dropping the lineage band;
   - item 4: the window starts at the link date;
   - item 6: ≥ 20 sets that have matches;
   - item 7: exposure-weighted bands, and no non-move trigger without a comparison;
   - item 9: the order within the cap;
   - per-funder "without replacement", deduplicated in the pooled test.
4. **Intake latency (C1 §2 says it "is reported").** Store v0.4 has no intake-queue times. Recommended: report it as "not measurable" until a store amendment records intake-queue times, to be ratified before the first funder application. The alternative is that amendment now, before the C1 seal.
5. **The engine-performance marker.** It sits in the link's evidence field, because SA-1's rule field allows only R-a/b/c. Recommended: adopt it now, and give engine claims their own field at the next store amendment.

## 5. Known limits
- **Intake latency (C1 §2) cannot be measured yet** (decision 4). Intake-to-first-audit days are described instead.
- Engine-performance claims are marked in the link's evidence field. A store amendment could give them their own rule value.
- With no funder yet and almost no events after construction, a placebo run today mostly shows that nothing triggers. Real calibration starts with real data.
- Check (b) trusts the declared session manifest. Matching cannot remove every difference (C1 §9).

## 6. Audit findings → where applied
- **BLOCKING:**
  - S1: `measures` covers every linked claim, and zero-match claims are reviewed;
  - S2: re-run refusals and skips;
  - S3: annotations stripped, unmapped statuses stop the run.
- **MAJOR:**
  - S4: infinite ratio;
  - S5: Poisson simulation through the gated tests;
  - S6: leak trigger and mapping;
  - S7: cohorts and `replace`;
  - S8: `set_date` holds the link date;
  - S9: pooled deduplication;
  - S10: days to settlement, intake-to-first-audit, cumulative figures and unmapped holds added; intake latency disclosed as not measurable (§5);
  - S11: engine class;
  - S12: R-c written;
  - S13: per-change items, flags, contests, input packets, blinded batch;
  - S22: self-test.
- **MINOR:**
  - S14: κ per claim, counts required;
  - S15: Σ/Σ;
  - S16: contests open in the window;
  - S17: gaps become review items;
  - S18: calendar year;
  - S19: allowlist, subdirectories, the (c) note;
  - S20: exit codes;
  - S21: the module docstring and §1.
- **Targeted re-check of v2.1:**
  - **N1:** gap claims use the snapshot status;
  - **N2:** the blind key directory must not overlap the batch directory;
  - **N3:** a leak on a matched claim opens its set's case;
  - **N4:** session paths are expanded and must be absolute;
  - **N5:** `replace` uses the set's matching-time status and its cohort window;
  - **N6:** cohort mode takes only post-acceptance claims;
  - **N7:** a known gap that changes again is flagged.
  - Self-test gains 2 more checks.
- **Re-check of v2:**
  - **R1:** status as of the matching date;
  - **R2:** sets with matches;
  - **R3:** directories must exist, and `commonpath`;
  - **R4:** engine items never sampled;
  - **R5:** `replace` eligibility;
  - **R6:** cohort eligibility at the window's end, and modes split by acceptance date;
  - **R7:** no comparison, no trigger;
  - **R8:** only new gaps;
  - **R9:** leak cases, contest ids, key directory;
  - **R10:** the correction-only family;
  - **S20:** `OSError` exits 3;
  - **Self-test,** 12 more checks: status at link date, gate on sets with matches, engine items never sampled, `replace` excludes exited claims, substitute window, contest settlement and days, the settlement outside the year, intake-to-first-audit, cumulative, non-circular pooled check, leak case files with resolved inputs, missing pattern file.

**SEAL (convention b):** sha256 of everything above this line: `fa09fe653b664e79d980612395e0a90eda65918459304d170879afa8db84e9db` · 2026-11-25
