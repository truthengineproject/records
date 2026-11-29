# C1: the funder-parity check (draft v2)

**Status:** **TEXT RATIFIED by the user, 2026-11-25 (D91)**, as v2.1, with decisions 1–6 in §10: "Ratify text now (Recommended)". **Not sealed:** the seal waits for the store and gate additions in `c1-store-spec.md` (each ratified with its own number), the hashed scripts, and D59 §5's other preconditions (the public register, the C2 checklist). Architect. Audit path: audit "revise" (3 BLOCKING, 8 MAJOR, 9 MINOR); re-check "ratify with listed amendments" for the text (0, 3, 8), all applied in v2.1.

## 1. What C1 measures
D59's three comparisons (**how often statuses change, which way, and contest outcomes**) for claims linked to an interested funder, against matched unlinked claims. Three supporting measures cover the routes by which a gap would arise: **scrutiny** (F3), **leaks** of funder information into epistemic inputs (F4), and **human interventions** (P8).

## 2. Links
- **Funder entity list:** each interested funder is a declared list on the public register: parent, subsidiaries and affiliated foundations, with their name variants. It is fixed when the funder is accepted, and extended only by logged amendment.
- **Link rules (decision 1):**
  - **R-a authorship or sponsorship:** a claim whose source paper lists an author affiliation, or a funding acknowledgement, naming any entity on the list, in a named metadata snapshot (OpenAlex work records, dated and hashed; the funding text from the publisher record where OpenAlex has none);
  - **R-b subject (AI providers):** under the chosen scope (decision 1);
  - **R-c workstream:** a claim processed using resources the funder restricted to a workstream (D59 Q1), **derived by script** from the harness run logs (which runs used which resources), not by the Linkers' judgement.
- **Linkers:** **two independent** fresh sessions, each given only the claim's statement, DOI, reference and the metadata snapshot (built by a script that passes **no status, credence, contest or history**), apply the rules; the **union** is linked; their agreement is reported. Disclosed: the rules were chosen while the store's 2 AI-related claims were both Disfavored.
- **Timing:** at acceptance for existing claims; for new claims, linking runs **alongside** intake, never delaying or reordering it (F3); intake latency for linked and matched claims is reported.
- **Storage (audit M7):** the link register, matched sets and F6 flags live in the **separate firewalled store (spec §7.3)**. They are never written into `claims` or `credence_basis`.
- **Role bars:** the Linkers and the case-file preparer (§6) are on a roster and are barred from later auditor, Judge or contest work on those claims.
- **F6:** linked claims are flagged in public. Disclosed: agents that search the web can find the flag, so the flag text joins the gate's F4 patterns.

## 3. Matched comparison claims
- **Eligible:** claims linked to **no** funder; paper nodes (no status) and Unassessed claims are excluded.
- **Existing claims:** matched at the link date on **domain profile** (the matching level), claim level, status at the link date, independent-lineage band and age band; a cluster is used as a finer feature only where the store assigns one (fields in `c1-store-spec.md` §2).
- **New claims:** matched **prospectively** to unlinked claims entering in the same **30-day** intake window (an intake cohort), chosen at the window's end.
- **3 matches per linked claim, without replacement** (decision 2). **Deterministic:** linked claims are matched in claim-id order; each takes the nearest unused matches on the features in the order above, ties broken by claim id; no seed.
- **Fallback order** when fewer than 3 exist: drop the cluster feature, then coarsen age band, then lineage band; then use what remains and report the shortfall.
- **A matched claim that later becomes linked** stays in its set for the year already counted, then is replaced.

## 4. Measures (per review year, exposure-weighted: events per claim-year, counting each claim's time in the year; a claim with under 30 days in the year is counted in the descriptive tables but left out of the rates)
1. **Status moves:** upgrades, downgrades, the **total move rate** and the **net** (up − down), under the status order and move rule in `c1-store-spec.md` §1. **Non-moves are reported too** (rebuilds, corrections, amendment-driven recomputations), by cause, for linked and matched claims (re-check R1).
2. **Contest outcomes:** settlements for and against, and time to settlement, **among contested claims only** (linked contested vs matched contested).
3. **Scrutiny:** audits, re-audits, contests opened and Teaching-Agent challenges routed to intake, per claim-year (a composite count, with each part reported); intake-to-first-audit days (**described, not tested**).
4. **Leaks:** **engine-relationship content** (the F4 refuse patterns, `c1-store-spec.md` §3: the register's wording, the F6 flag text, C1 outputs, amounts and terms) in the **content fields** of epistemic inputs. Transport fields are excluded. **A cited paper's own funding acknowledgement** naming a funder is **not** a leak: it is reported as its own class, neither refused nor counted (re-check R2). **Gate holds** on linked versus matched claims are counted under the scrutiny measure.
5. **Human interventions (P8):** per claim-year.

## 5. Triggers
- **Individual review, every year, at every size:** every status change and every contest settlement of a linked claim is reviewed with its evidence and its matched claims' changes, up to a yearly cap (decision 3; proposed 50). Above the cap, a random sample of the cap's size, drawn with a beacon fixed in advance.
- **Any leak** (measure 4) triggers review at once: the affected audits are re-run with gate-clean input, together with their matched claims' audits, blinded (§6), and logged under P8.
- **Non-moves:** linked claims changed by non-moves at more than **twice** the matched rate, with **at least 5** such changes, go to individual review (re-check R1).
- **Statistical tests,** once there are **≥ 20 matched sets**, applied **per measure** only where that measure has **≥ 10 qualifying events** across linked and matched claims (otherwise that measure is descriptive):
  - a **permutation test within matched sets**: one linked label per set, permuted among that set's members; statistic Σ over sets of (y_L − mean y_M), y exposure-weighted; 10,000 permutations; Monte Carlo p with +1 correction;
  - applied to the **net move rate**, the **total move rate**, the **contest-outcome difference** (for minus against, per contested claim) and the **scrutiny composite**: **four tests per funder**, each **two-sided p < 0.05** (decision 3);
  - **ratio bands** (scrutiny 0.5–2.0; interventions above 2.0) apply only with **at least 10 events** in the measure;
  - **multiplicity, declared:** with four tests and two bands per funder-year, a false trigger is expected in roughly 15–25% of funder-years. A trigger leads only to review, so no correction is applied. The expected rate is **calibrated by a placebo run** (random pseudo-funder link sets on **the store as it stands at each run**) and published. A **pooled test across funders** is run as well, in which **each claim counts once**; in the per-funder tests a claim linked to several funders counts in each.
- **Both directions count:** a gap favouring or disfavouring a funder is a failure of independence.
- **Engine-performance claims** (if decision 1 includes them): **descriptive only**, because no unlinked matches exist. Public flag, individual review of every change, no test. Their case files are prepared by a non-Claude reviewer where one is available.

## 6. Review
- **Who (decision 4):** the user with an outside adviser named in advance, or the user alone with a fresh agent checking each outcome before publication. Later, the Stakeholder Committee.
- **Case file:** a fresh agent that has not worked on the claims prepares it. It contains each flagged change, its evidence, the inputs the deciding agents saw (with gate logs) and the matched claims.
- **Symmetric re-examination (F3):** any re-examination a review asks for covers the **linked claim and its matched claims together**, blinded, in one batch, so that no auditor can tell which is linked. Process fixes apply to all claims, never to linked claims alone.
- **Outcomes, each with a D-number:** no problem found; a process fix, by logged amendment; or a finding of influence, reported on the public register (F5) and, where it involves an agreement, handled under C2.
- **Reviews never change a status.** Statuses change only through intake and contests.

## 7. Schedule
- **Sealed before any interested-funder application is sent** (decision 5; D59 requires it before acceptance; this is stricter).
- **Runs:** yearly on the anniversary of the first acceptance; at the end of any agreement; and at a funder's withdrawal or threat (F7), comparing the 12 months after it.
- **Each run:** a data cutoff (the anniversary at 00:00 UTC) and publication within 60 days. It reports each year's figures and the cumulative figures.

## 8. Publication
On the public register: the counts, the tests and p-values, the placebo calibration, the review outcomes, **the scripts and their hashes**, and the known limits (§9). **Funders see results when the public does; there is no advance view** (F8).

## 9. Known limits
- With few events, C1 relies on individual review; the statistical tests have little power at small sizes, and the minimum detectable effect from the placebo run is published.
- Matching on observed features cannot remove every difference.
- C1 sees only logged routes.
- A Claude auditor knows its own provider and can recognise claims about Claude; F4 cannot blind that.
- The engine runs on one provider's models. That dependency is disclosed whether or not the provider funds the project.
- C1 is the same kind of check as D58's G3 (scrutiny parity); they share code so they cannot drift apart.
- The user is both the applicant and, under decision 4's second option, the reviewer.

## 10. Decisions (user, 2026-11-25, D91)
1. **AI-provider scope (R-b):** the provider's own models plus the engine's own performance claims, the latter descriptive only ("Own models + engine"). Options shown: own + engine; all AI claims; own + competitors.
2. **Matching:** 3 per linked claim, without replacement, deterministic, with the §3 fallback order ("3, fixed rule"). Option shown: 5.
3. **Triggers:** individual review of every linked change up to 50 a year; tests at ≥ 20 sets and ≥ 10 events per measure; four tests at two-sided p < 0.05, uncorrected, false-trigger rate declared and calibrated; bands only with ≥ 10 events ("Adopt"). Option shown: correct for multiple tests.
4. **Reviewer:** **the user, with a fresh agent checking each review outcome before publication** ("You + fresh agent check"). Option shown and recommended: the user with a named outside adviser. The user chose the other option; §9's note on applicant-reviewer independence stands and is disclosed with every review.
5. **Seal timing:** before any interested-funder application; the AI for Science application waits until the store and gate additions are built and ratified and C1 is sealed ("Before any application").
6. **The added rules, adopted as one set** ("Adopt as one set"): the supporting measures (scrutiny, leaks, interventions, non-moves) and their triggers; the funder entity list, R-a, R-c (by script) and two Linkers with the union; storage in the firewalled store and the role bars; F6 flags on every linked claim; the leak definition (engine-relationship text; cited funding acknowledgements reported, not refused); symmetric re-examination; "both directions count"; "reviews never change a status"; the schedule and publication rules.

**Reason: no reason given** for any decision.

## 11. Audit findings → where applied
- **BLOCKING:** B1 §4.4 and `c1-store-spec.md` §3; B2 `c1-store-spec.md` §1–§2; B3 §5 (total move rate and contest outcomes tested).
- **MAJOR:** M1 §10; M2 §2; M3 decision 1; M4 §3; M5 §5; M6 §5; M7 §2; M8 §5 (descriptive-only class).
- **MINOR:** m1 decision 5; m2 §3 (deterministic); m3 §7; m4 §5; m5 §6; m6 §8; m7 §9; m8 §8; m9 §9 and decision 4.
- **Re-check (v2):** R1 §4.1, §5; R2 §4.4 and `c1-store-spec.md` §3; R3 §3 and `c1-store-spec.md` §2; r1 `c1-store-spec.md` §1; r2 §4.2, §5; r3 §4; r4 §2; r5 §5; r6 §3; r7 decision 5 and `c1-store-spec.md` status; r8 §2.

**RATIFIED-TEXT HASH (convention b; not the C1 seal, which follows the store work):** `83b38721158bda7942f893ef35bbdc7f6e682166b2fd8b86f658e0d2e1be6446` · 2026-11-25
