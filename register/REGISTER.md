# Truth Engine: Public Funding Register

**Version:** v2.1, ratified by the project lead on 2026-11-29 (D107). **Governs:** D59 (seal `a71dbc34…`) F3, F5, F6, F7, Q1, Q2, Q4; D106 (classification and definitions); C1 (D91) §§2, 6, 7, 8, 9. **Where it lives:** `register/REGISTER.md` in the public records repository. It is ratified and hashed now, and **published in the same release as the C1 seal** (the earliest point at which the GA-1 gate is required), under the D92 release rule. Every change is a commit; the history is the change log, and §10 summarises it.

> **Status note, 2026-11-29 (live copy; the sealed v2.1 text is in [`plans/d107-funding-register-c2/`](../plans/d107-funding-register-c2/)):** C1, the funder-parity check, was **sealed on 2026-11-29 (D108)**. The AI for Science application in §5 is **deferred by the project lead until the system has been tested further; nothing has been sent.**

> **Rule:** money can fund the engine, never a result (D59). This page lists every source of money, credits or in-kind support, and every agreement decision, and is updated within 30 days of any agreement, change, decline or threat (F5, F7).

## 1. Current position (as of 2026-11-29)
- **Outside funders: none.** No grant, contract, donation, sponsorship or in-kind support from any outside organization has been offered to, accepted by or applied for by the project. Classification under D106 and C2 §1.
- **Interested funders (F6): none.** No claim in the store carries a funder flag.
- **C1, the funder-parity check:** text ratified (D91), seal pending. **No interested funder is accepted, and no application to one is sent, until C1 is sealed** (D59 Q3, Q4; C1 decision 5).
- **Individuals:** the project accepts no donations, paid subscriptions or sponsorships from individuals until a numbered rule allows them (D106).
- **Applications in preparation:** one (§5), not sent.

## 2. Self-funding by the project lead (no amounts shown, D106)
The project is run and paid for by its lead. Under D106 this is self-funding, not outside funding, and it is not counted in "total funding" for the D59 caps. It is listed for transparency.

| Item | What it pays for | Basis |
|---|---|---|
| A Claude Max subscription | The Claude sessions that draft, audit and run the project, and the monthly API credits included in that plan, which pay for the pinned API runs (D60) | Bought by the lead at the public price. The included API credits are a standard part of the plan for every subscriber, so D106 classes them as self-funding, **not** model-provider credits under D59 Q4. |
| The lead's own Gemini account | The second forecaster in Test M1 (run by the lead) | Gemini's free tier, used on the public terms available to anyone. |
| Free public services | GitHub (free organization plan), Substack (free, no paid subscriptions), FreeTSA, OpenTimestamps calendars, zbMATH Open and OpenAlex APIs | Used on the same terms as any member of the public. |
| Project spending (if any) | e.g. a platform fee for Test M1, under a budget line the lead approves | Listed here if incurred. None so far. |

## 3. Dependence on model providers (disclosed whatever the funding)
The engine's agents, auditors and one forecaster currently run on Anthropic's Claude models; each run's record names the pinned model id. The second M1 forecaster is Google's Gemini. This dependency is disclosed even though neither company funds the project (C1 §9). If either **offers the project** credits, compute or money (an application, award or program, as distinct from the standard plans in §2), it becomes an **interested funder** for C1's link rules (D59 Q4, D106): its entity list goes in §4, F6 flags apply, and C1 runs on its schedule.

## 4. Funders and agreements
*(Empty. Each agreement decision gets an entry within 30 days, including declines and renegotiations. Fields:)*

| Field | Content |
|---|---|
| Funder | Organization's legal name (no individuals; D106), for accepted, renegotiated and declined offers alike |
| Interested? | Yes/no and the grounds (C2 item A0) |
| Entity list | Parent, subsidiaries, affiliated foundations, name variants; compiled under C2 A0, confirmed by the funder, fixed at acceptance, extended only by logged amendment (C1 §2) |
| Kind | Grant / contract / donation / credits / compute / data / staff time / other in-kind |
| Amount | Exact, or a range where the agreement limits disclosure to a range (F5); credits and compute at list price (D106) |
| Period | Start and end dates |
| Restriction | None, or the workstream, defined by engine function, never by claims or topics (F1, F3). Restricted share of the calendar year's outside funding (cap 50%; Q1, D106) |
| Terms | A plain summary of every term is always published (F5). The full text is linked; if the funder refuses its publication, that refusal is noted here |
| C2 review | D-number, date, outcome (accepted / renegotiated / declined) |
| Signed | Date; by the project lead (role) and the funder (role). No personal names |
| Changes | Each later change of terms as a dated sub-entry, with its own C2 review |
| Independence note | For an agreement with a model provider whose models ran the C2 review: disclosed (C2 §2) |

## 5. Applications
| Program | Status | Notes |
|---|---|---|
| Anthropic AI for Science (API credits) | **Not sent.** Waits for the C1 seal (D59 Q3/Q4; C1 decision 5) and a C2 review of the program terms | Asks for support of the whole engine, with no domain or workstream restriction (lead's decision, 2026-11-21). If awarded: listed in §4, Anthropic is an interested funder under C1's link rules, F6 flags apply, C1 runs yearly. |

## 6. Concentration and restriction caps (Q1, Q2; D106)
- **Funding year:** the calendar year. **Total funding:** outside funding only; self-funding (§2) is reported separately. Credits and compute count at list price, other in-kind support at its stated value. Both caps are re-tested at every agreement change.
- **Restricted money:** at most 50% of the year's total (Q1).
- **Single funder:** goal of at most 50% of the year's total; a sole or majority funder is allowed while the project is small and is disclosed, with each funder's share reported yearly, and each year states why the project still counts as small (Q2).
- **Multi-year agreements** are spread pro rata over their period by calendar year, and tested on committed funds at signing.
- **A breach after a change** (e.g. other funding falls): reported here, and no new restricted money (Q1), or no new money from that funder (Q2), until the share is back under 50%.
- **2026:** no outside funding; not applicable.

## 7. Scrutiny requests by funders (F3; D58 G2)
*(None.)* Any request by a funder, or on its behalf, for a claim, topic or product to be examined is published here under the funder's name, with the date and what was asked. Funding never makes anything examined sooner, more often or differently (F3).

## 8. Threats and withdrawals (F7)
*(None.)* Any reduction, threatened reduction or withdrawal of funding is logged here within 30 days, with the date and what was said. It changes no status or ruling, and it starts a C1 run comparing the 12 months after it (C1 §7).

## 9. F6 flags and C1 results
- **F6 flags:** for each interested funder, the count of linked claims and the rules that linked them: R-a (author affiliation or funding acknowledgement naming an entity on the list), R-b (for AI providers: claims about the provider's own models, and the engine's own performance claims, the latter descriptive only), R-c (claims processed with resources the funder restricted to a workstream). Each flagged claim's public record shows the flag text. *(None yet.)*
- **C1 runs:** yearly on the anniversary of the first acceptance; at the end of any agreement; and at a withdrawal or threat (C1 §7). Each run is published within 60 days of its data cutoff and publishes (C1 §§2, 3, 6, 8, 9): counts; the tests and p-values; the placebo calibration and the minimum detectable effect; Linker agreement; intake latency for linked and matched claims; matching shortfalls; review outcomes with their D-numbers, including any finding of influence; the reviewer-independence note (the lead is applicant and reviewer, with a fresh agent checking each outcome; decision 4); the scripts and their hashes; and the known limits, including that the rules were chosen while the store's two AI-related claims were both Disfavored. Funders see results when the public does (F8). *(None yet.)*

## 10. Change log
- 2026-11-29: v2.1 ratified (D107); held unpublished until the C1 seal release.
- 2026-11-29: published with the C1 seal (D108); status note added (C1 sealed; AI for Science application deferred, nothing sent).

---
**SEAL (convention b):** sha256 of everything above this line: `bf5242d098545daed21c654a17284bf214234707e3c6cc80776ac7c6904a1115` · ratified D107, 2026-11-29
