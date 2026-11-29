# C2: Agreement review checklist (D59 C2)

**Version:** v2.1, ratified by the project lead on 2026-11-29 (D107). **Governs:** D59 (seal `a71dbc34…`) C2, F1–F8, Q1–Q4, §5; D106; C1 (D91); GA-1 (D95). Changes after ratification need a logged amendment (D59 §5).

## 1. Scope
- **Agreements:** any grant, contract, donation, sponsorship, credit or compute award, data access deal or in-kind support **offered to the project specifically**, including click-through program terms, **any application to such a program (whether or not its terms bind on award)**, and any later change, renewal or side letter.
- **Not agreements under C2 (a rule of this checklist, adopted at its ratification; D106 decided the Max-plan API credits under it):** goods, services and free tiers the lead buys or uses at public prices and terms, including benefits included in them for every customer. They are listed in register §2. Any offer from such a provider to the project specifically is an agreement.
- **Not accepted at all (D106):** money from individuals (donations, paid subscriptions, sponsorships), until a numbered rule allows it.
- **When:** before the lead signs, clicks "accept" or **sends an application**. Nothing is signed or sent with any item open or failed.

## 2. Who
1. **The Architect** fills in the checklist from the full agreement or program text, archived (PDF or page capture) and hashed on the review date, quoting the clause for each item.
2. **A fresh agent** that did not draft it checks every item against the text and reports disagreements. For an agreement with a model provider whose models run both sessions (e.g. Anthropic), this is disclosed on the register entry; a non-Claude reviewer or an outside adviser checks it too where one is available.
3. **The lead decides** under §4, with a D-number (D74) and the lead's words.
4. The archived terms, the filled checklist, the check report and the decision are hashed and chained. The outcome, **including a decline or renegotiation**, goes on the register within 30 days.

## 3. Items (each PASS / FAIL / N/A, with the clause quoted)
**A. D59 rules**
- **A0 (interested? entity list).** The Architect compiles the funder's entity list (parent, subsidiaries, affiliated foundations, name variants) from public sources and asks the funder to confirm it in writing. The fresh agent applies C1's R-a to a dated store snapshot with that list. The funder is **interested** if R-a finds any claim, if it is a model provider, if its products are or may be the subject of claims, **if it supplies data the store may use**, **or if in doubt**. The entity list (with the funder's written confirmation) and the R-a output are archived with the review.
- **A1 (F1).** The money is not tied to, or conditional on, any claim, finding, contest, conclusion or result. A workstream restriction is defined by engine function (infrastructure, a profile build, tooling), never by a set of claims, a funder-chosen topic or the funder's products.
- **A2 (Q1, D106).** If restricted: with this agreement, restricted money is at most 50% of the calendar year's outside funding (credits at list price). → *Show the arithmetic; re-test at every change.*
- **A3 (F2).** The funder gets no role in status rules, credence, contests, rulings or profile ratification beyond any member of the public.
- **A3a (F2, F4; in-kind staff).** Funder staff, and anyone paid by the funder, take no auditor, Judge, contest-agent (filing a public contest stays open, F2), Linker, case-file, C1-reviewer, adviser or committee role. In-kind staff time is limited to non-epistemic work (engineering, hosting).
- **A3b (in-kind data).** Data supplied in kind is a **FAIL** until C1 is amended, by a numbered decision, to link claims that use funder-supplied data (C1's R-c covers only workstream-restricted resources). Supplying data makes the funder interested (A0).
- **A4 (F3).** Nothing requires examining any claim sooner, more often or differently, and no reporting or usage condition implies it. A restriction or usage limit that would raise the examination rate of any claim class relative to others is a FAIL. **The funder accepts that its scrutiny requests are published under its name** (register §7).
- **A5 (F4; GA-1).** Nothing requires the funder's name, amounts or terms in any auditor, Judge or contest-agent input, or prevents the F4 gate patterns from covering them. Before the next gated run, the register wording, terms, flag text and acknowledgement wording are exported to the pattern file.
- **A6 (F5).** The project may publish the funder's name, the terms (at least a summary of every term) and any in-kind support. Limiting the amount to a range is a PASS; any limit on the name, the terms, in-kind support or the range is a FAIL.
- **A7 (F6).** If interested: the project may flag the linked claims in public. The entity list (A0) is fixed at acceptance.
- **A8 (F7).** No clause makes funding depend on any status, ruling or outcome, or allows withdrawal because of one. The funder is told that any threat is logged publicly.
- **A9 (F8).** No clause delays, suppresses, or requires advance notice, preview, courtesy copy, comment, review or approval of any status, ruling, sealed record, test result or publication. Embargoes on results and non-disparagement clauses are FAILs.
- **A10 (Q3/Q4, §5; C1 decision 5; GA-1).** If interested: C1 is sealed (seal hash, date) **before the application is sent and before acceptance**. If C1 is not sealed by then: FAIL; nothing is sent. From the seal date, every epistemic run uses the GA-1 gate with a freshly exported pattern file.
- **A11 (Q2, D106).** The funder's share of the calendar year's outside funding after this agreement (multi-year agreements pro rata by year, committed funds at signing) is computed, re-tested at every change and reported; above 50% only while the project is small, with the reason stated, and disclosed.

**B. Other terms that can reach a result (each FAIL unless consistent with A1–A9)**
- **B1 Publicity and branding:** name or logo use; acknowledgement wording, which goes only on the register and outward publications, never in claim pages, lessons, store records or other material that can reach epistemic inputs. Any limit on how the project describes the funder or its products is a FAIL (F8).
- **B2 Data and IP:** output ownership, required licences, data sent to the funder, rights over code, store contents or sealed records. The records repository's CC BY 4.0 and MIT licences (D92) stay unaffected.
- **B3 Usage conditions:** acceptable-use or usage policies; whether any bars a planned use (e.g. a test about the funder's own models). A usage limit that confines resources to part of the work is a workstream restriction (A1, A2, A4).
- **B4 Reporting:** nothing beyond what is public, nothing before the public (F8).
- **B5 Termination and clawback:** no trigger may turn on a status, ruling or result (F7).
- **B6 Eligibility and representations:** every statement the project makes about itself is true as written; accuracy claims match what is established.
- **B7 Changes:** unilateral changes by the funder each need a new C2 review and a register sub-entry.

## 4. Outcome
- **Accept:** only if every item is PASS or N/A. **The lead cannot accept over a FAIL.**
- **Disputed items:** an item on which the Architect and the fresh agent disagree is a FAIL until resolved in writing under the stricter reading, or by renegotiation.
- **Renegotiate:** any FAIL a change of terms could fix; list the changes asked for. **Decline:** any FAIL the funder will not change.
- A decision departing from this needs a logged amendment of C2 (D59 §5).

## 5. Record format
`funding/c2/reviews/<YYYY-MM-DD>-<funder>/`: `terms/` (archived, hashed), `entity-list.md` (with the funder's confirmation) and the R-a output, `checklist.md`, `check-report.md`, `DECISION.md` (D-number, the lead's words), `SHA256SUMS`; all chained. **Published:** the register entry and, under the D92 release rule (fresh-agent screen), the checklist and the terms where the funder permits. Names of individuals, contact details and account identifiers are redacted from anything published.

---
**SEAL (convention b):** sha256 of everything above this line: `e05a77abf82bbf02c196d058f4509022412f7301a70594fcfcc7a12b77920337` · ratified D107, 2026-11-29
