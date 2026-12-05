# Disputes and right of reply (policy, D127)

Dec 4, 2026 · @Steve

**Ratified by the project lead, 2026-12-04 (D127): "Ratify (Recommended)".** Sealed text. The working copy is the Claude Doc "Disputes and right of reply (draft policy)" at rev 34; this file is authoritative. Checks: `records-audit/disputes-policy-check.md` (REVISE, 1B/14M/13m, all applied) and `records-audit/disputes-policy-recheck.md` (RATIFY WITH LISTED AMENDMENTS, 0B/2M/6m, all applied).

## 1. Purpose and scope

Anyone whose work the engine rates, especially an author who disagrees, gets a clear way in, a visible reply and a fair hearing, while statuses still move only on evidence. This policy says how.

**It covers:**

- an author, a thesis supervisor, a publishing journal or anyone else disputing a status, a coding or a description of their work;
- an author who talks to the system (the answer layer or the teaching agent) to defend their work;
- a dispute that becomes public, including in the press or on social media.

**It does not cover:**

- research misconduct. The engine rates claims on evidence and never finds misconduct; allegations go to the author's institution or journal, not to us. (A journal's own retraction or expression of concern may still be reported, as section 6 says.)
- legal claims against the project. Those go to the project lead and, where section 9 says so, a lawyer;
- disputes between users of a decision layer, which concern their own settings. A user who disputes a status uses this process like anyone else (decision-layers design, §6).

**Status:** ratified (D127). It applies existing rules (section 2) and adds new ones, each marked **New rule**. A mark on a section's opening sentence covers everything in that section except paragraphs marked as existing rules and the gates and rules cited there by number. It changes no existing rule. Where it touches a sealed design (the teaching agent's, Phase 5), the change takes effect only by a logged amendment of that design.

## 2. Principles it rests on

These are existing rules; the policy applies them to disputes.

- **Claims, not people.** A status belongs to a claim or finding at a stated scope, never to a paper or a person. A paper has no status of its own.
- **Content is scored blind to source (P5).** No claim is rejected on source alone, and no one's reputation, including ours, is a reason for a status.
- **The stakes firewall (P4).** What is at stake (a thesis, a career, public attention) may change how soon something is examined and how an answer is framed, never a status or credence.
- **No forced consensus (P3).** If evidence cannot settle a disagreement, the claim stays Contested and both positions are shown.
- **One way in for everyone (decision-layers design, §6).** An author uses the same intake and contest process as anyone else. No private channel can change a status.
- **Requests never decide rulings (G2, G4).** Who asked for scrutiny is logged and reported in aggregate; how many times anyone asks never affects a ruling.
- **Our errors are public.** Mistakes by the project go into the corrections log (and, for a sealed text, the errata register), dated.

## 3. How an author submits a dispute

One published role address takes disputes, and every one is acknowledged within 7 days and logged. **New rule.**

1. **Channel.** Until a web form exists, a published role address for disputes (never a personal one), linked from every rated claim and from the records repository. A dispute names the claim, what is said to be wrong, and any evidence or argument.
2. **Who has standing.** Any listed author of the work behind the claim, a thesis supervisor of the work, and the journal that published it; each has the right of reply (section 5). Others may submit too; they are logged as third parties, and the process is the same.
3. **Confirming identity.** We confirm a respondent before a reply is published or a submission is logged as theirs, by sending a code to an address we find independently: the paper's corresponding address, the author's current institutional directory, or an address on their ORCID record; never the address the message came from unless it matches one of those. A supervisor is confirmed through the thesis or the institution's directory, and a journal through the editorial office address on its own website. Until confirmed, a submission is handled as a third party's; its substance is still routed. A reply is never published unconfirmed. A parent or guardian replying for an author under 18 is confirmed through the supervisor or the school, by the same code method.
4. **Acknowledgement.** Within 7 days, with a reference number, a plain account of what happens next (section 4) and the offer of a reply on the record (section 5).
5. **Logging.** Each dispute gets a row in a new dispute log (to be built: section 11): reference number, date received, the claims named, the submitter's role (author, supervisor, journal or third party) and the route. The submission text is kept as received in a separate restricted submission store, not in the store or the append-only logs, so that unlawful or third-party private content can be removed there (section 5). When a dispute leads to a re-audit, a contest opening or a ruling, that step writes its own `audit_events` row, as SA-1 already requires.
6. **Funders.** A dispute from a funder, or made on its behalf, is handled identically and changes nothing about when or how a claim is examined (D59 F3). It is published under the funder's name, with the date and what was asked, in section 7 of the public funding register (D107), and the per-dispute record names the funder. Any link between the funder and the claims is held only in the firewalled C1 store (c1.db, D94) and never reaches an epistemic agent. A dispute from a party linked to a funder (for example, an author whose paper acknowledges that funder) is handled identically, and any F6 flag on the claim shows as usual.
7. **What we never ask for.** Payment, an apology, agreement, or a promise not to speak publicly.

## 4. What happens to a submission

Every dispute is sorted into one of four routes within 14 days. A status changes only through the evidence rules: a corrected coding, new evidence, or a ruling under sealed criteria. **New rule.**

| Route | What the submitter brings | What happens | Can it change the status? |
| --- | --- | --- | --- |
| A. Coding error | A field we coded wrongly (a sample size, a direction, a scope, a "preregistered" flag), or a misreading of the paper | Blind recoding under the route A rule below. The correction is applied at the next store build with a logged decision, and recorded in the claim's history | Yes, by the existing rules, and the correction is public |
| B. New evidence | A study, data or result not yet in the store | Normal intake: checked against the claim's scope, coded, entered in the next evidence pass (in mathematics, coded under MA5 and the profile) | Yes, if it meets the evidence rules |
| C. A case that a claim is genuinely in dispute | Credible evidence on both sides that the current status doesn't reflect | The type gate classifies the dispute first. Empirical and methodological disputes about a concept's general claim can open a contest: a Contesting Agent writes both sides' best case, the crux and the cheapest decisive test, and settlement criteria are audited and sealed before any new evidence is sought. Definitional disputes are dissolved by splitting the claim; value-laden ones stay permanently contested. A dispute about one finding is handled by routes A and B | A contest closes only by a ruling under its sealed criteria, which count only evidence first public after registration, so this can take years. The claim's status still follows concept-level evidence meanwhile (D111), and the answer shows both |
| D. Disagreement without new evidence | Argument about interpretation, importance or tone | Recorded as the submitter's position and shown with the claim (section 5) | No (in mathematics, see below: an author's objection to a fatal coding makes it fatal-disputed). It stays visible |

- **Timelines:** sorted within 14 days; route A answered within 30 days; routes B and C follow the next evidence pass or the contest's own schedule.
- **Appeals:** a provisional contest settlement becomes final only after its 90-day rebuttal window passes with no successful appeal; an appeal succeeds only by showing a field coded "yes" that should be "no" or "unknown". There is no appeal against a contest remaining open. Until a review body exists, the fresh-agent check in section 7 is the only review of a dispute outcome.
- **No route** lets volume, persistence or publicity change an outcome.

**Route A decision rule.**

- One blind recode per disputed field. If it matches the original coding, the coding stands.
- If it differs, a second blind recode by a fresh agent decides. If the second recode matches the original coding, the coding stands. If it matches the first recode, the coding changes to that value.
- If it matches neither, the field is recorded as "unresolved" in the claim's history. A science field is then treated as "unknown" (which counts as not met, as in the contest definitions) wherever the field allows it, and otherwise keeps its original value with the dispute shown. A mathematical gap follows MA5.
- The human reviewer checks that this rule was followed, never the answer.
- A recoded field is not recoded again on resubmission unless the submission cites something in the source that the earlier recodes were not given. Repeat submissions get the earlier result and reference number. No claim, status or evidence item is removed on request; claims are never deleted.

**Sealed tests.** A correction changes the live store and what we display. It never changes a sealed test's frozen inputs. If a corrected item is in a sealed test, the correction is handled as that test's registration says or, if it is silent, recorded against the test in the errata register and reported with its results.

**Mathematics (existing rules, Mathematics Profile v1.6).** Until MA9's go-live conditions (profile §3.3a) are met, no mathematical contest is opened: route C does not apply, and a dispute about a proof step is handled by MA5 gap coding. An author's objection matters directly here. A gap coded fatal that the authors contest and no one has independently confirmed (formally or by a second coder) is **fatal-disputed**, and the link shows "Proof with a disputed fatal gap", not "Failed proof". A withdrawal by the authors, or their acceptance of a fatal gap, shows Failed proof. Every documented objection is coded before any status is displayed (MA5 rule A3). New mathematical evidence (an erratum, a correction, a formalization or a counterexample) is coded under MA5 and the profile, not in an evidence pass.

**Firewall.** No submission or reply text reaches any epistemic agent (vetters, auditors, recoders, the Foundations Agent, Contesting Agents, the Judge). From a submission, only these enter intake: the evidence items it cites, as bibliographic references, and, for route A, the name of the field said to be wrong. Each packet passes the D57 and F4 gates under GA-1, with holds logged. The route A recoder is given the item and the coding fields only: it is not told which field is disputed, what value is proposed, who disputed it or why. The dispute log and submission store are never an input to an epistemic agent.

**Overload and absence.** Disputes from one submitter about one claim are merged into one. Messages that repeat an answered point get the earlier answer and reference number. A missed time limit is logged and reported in the quarterly figures; it never changes a status, a coding or a route. If the reviewer is unavailable for more than 14 days, a notice on the disputes page says so and the limits restart on return; replies already confirmed and screened still go up within 7 days; the identity check and the section 5 screen of new replies wait for the reviewer's return, and the limit for them restarts then.

## 5. Right of reply

An author, a thesis supervisor of the work, or the journal that published it may put a response on the record, and it is shown next to the claims it names. **New rule.**

- **Where it shows:** a reply attaches to the claims it names, at their scope, in every answer and lesson that shows those claims' status, as a link: "A response is on record." On a concept's page it appears only as a link beside that paper's evidence item. The teaching agent says that a response exists and gives its link; it never reads, quotes or summarizes the reply, and the reply never enters any agent's context.
- **Label:** "Response from [the author / the thesis supervisor / the journal], in their words. The Truth Engine has not checked its content; showing it does not change the status. Disputes go through section 4. Written about version [claim version]." After any status change, the label adds "The status has changed since this response", and the respondent is invited to update it.
- **Length:** up to 1,000 words, plus links. A respondent may replace their reply at any time; earlier published versions stay in the public log.
- **What we never edit:** the wording, the argument or the tone, including any criticism of the engine, its methods or the project. **We remove, and mark "[removed under section 5: reason]", only:** (a) personal data about anyone other than the respondent; (b) allegations of misconduct, fraud or dishonesty against a named person (these go to that person's institution or journal, section 1); (c) threats, harassment or slurs; (d) material plainly unlawful to publish. Removed text is kept only in the restricted submission store, never in a public log.
- **Others named:** the authors of any work a reply criticizes by name may add a reply under the same rules.
- **Several respondents:** each author may reply separately; replies are shown side by side, signed, in the order received. Where authors disagree about a fatal gap in a proof, MA5 coding treats it as contested by the authors. If an author has died, their co-authors, supervisor and journal keep the right, and a reply already on record stays.
- **Students:** each reply is labelled with who wrote it. A supervisor's reply never replaces the student's own, and the student may reply separately. For an unpublished student thesis, or work by an author we know to be under 18, rendered text names the work by title and repository identifier, not the student's name, and every finding is human-reviewed before display. Only the student (or their parent or guardian, if under 18) and the supervisor may reply.
- **Timing:** shown within 7 days of identity confirmation (section 3) and the screen above, whatever route the dispute takes.
- **Notice:** when a finding of error (section 7) about a specific paper is first shown, we email the corresponding author (or, for a thesis, the author and the supervisor) at an independently found address, with the finding, the reasons, the reply offer and the disputes address. We do not wait for consent, and the notice does not delay the finding.
- **Our answer:** where we have one, it sits under theirs, signed by the project, and is limited to the evidence and the process. It never characterises the respondent.

## 6. Wording rules for findings of error

We describe the specific step that fails and what follows for the claim; we never describe the author. **New rule**, enforced by a renderer check and the scope audit before it goes live.

| Kind of finding | Say | Never say |
| --- | --- | --- |
| A reported statistic doesn't add up | "The reported t(38) = 2.10 gives p = .042, not p < .01 as stated (Table 2)." | "The authors misreported" |
| A step in an argument or proof fails | "The step from Lemma 3 to Theorem 1 appears to need a hypothesis the paper does not state (p. 12)." | "The proof is wrong" |
| A departure from the registered plan | "The registered primary outcome was X; the paper reports Y as primary (registration §2)." | "The authors switched outcomes to get a result" |
| Risk of bias | "Rated high risk of bias on randomisation under [named tool], because [reason]." | "The study is biased", or any claim about motive |
| Failed replication | "Three preregistered replications (total N = …) estimated d = …; each 95% CI included zero. This alone does not show the effect is zero." | "The finding was debunked" |
| A coding corrected after a dispute | "We had coded the sample size as 40; the paper reports 80 (Table 1). Corrected on [date]; the status changed from X to Y." | "After complaints", or anything implying the change was conceded rather than found |

- **Always:** cite the page, table or section; name the scope ("this finding as stated", not the whole paper or thesis); say what would change the conclusion.
- **Never:** intent, honesty, competence, motive, misconduct, or the person's career or thesis. We may state, with a link, that a paper was retracted, corrected or given an expression of concern, and quote the notice's own stated reason verbatim, attributed to the journal; we add no characterisation. Authors of retracted work keep the right of reply.
- **Uncertain findings say so:** "appears to", with the reason, until a second independent check agrees.

**Mathematics:** until MA9's go-live conditions are met (profile §3.3a), the text describing a disputed mathematical finding says "appears to", with the reason, and the author's reply is shown beside it. This governs our wording only: the status label is the one `math_status_v16.py` computes, and this policy never changes it. This holds even where the computed label is Failed proof because a second coder confirmed the gap; label and text are shown together, and this paragraph takes precedence over "Uncertain findings say so".

## 7. Human review

A person reviews any finding of error the engine makes about a specific paper before it is shown, and a fresh agent checks every dispute outcome. **New rule.**

- **Scope of pre-display review:** "finding of error" means a finding the engine itself makes about a specific paper (a statistical inconsistency, a proof gap, a departure from registration, a risk-of-bias rating). It does not mean a status computed mechanically from replication records, which the existing scope audits cover. Each such finding is checked by a fresh agent against the source, then read by a human for wording and scope. **Fail closed:** an unreviewed finding is not shown.
- **During a dispute:** a human reads the submission, the triage, any respondent's reply (the section 5 screen) and any answer we post.
- **Who, for now:** the project lead, as the sole human reviewer until Stakeholder Committees are formed. The lead records each review, and any conflict of interest (for example, knowing the author), in a `human_interventions` row (P8: who, what, which claim, when, why), linked from the dispute log.
- **Independent check of outcomes:** until a review body exists, a fresh agent checks each dispute outcome against this policy and the evidence rules, and its report is published with the outcome. This also covers disputes about the project's own errors, which the lead would otherwise be reviewing alone.
- **What the human may not do:** change a status, coding or ruling outside the rules. The review is about accuracy of wording, scope and process; the outcome still comes from the evidence rules.
- **Later:** when a review body is formed, it reviews wording, scope and process only; the accuracy of a coding stays with fresh agents under the evidence rules.

## 8. When an author talks to the system

The system explains, listens and routes; it neither gives way under argument nor argues the author down. **New rule:** most of this is already in the teaching agent's design; extending it to the answer layer, and the teaching agent's pointer to replies (section 5), take effect only by a logged amendment of that sealed design.

- **It explains the status and the reasons,** with the evidence items, and says what would change it.
- **It does not change a status in conversation.** No agent that talks to users can write a status, credence or contest record.
- **It does not try to win.** No persuasion loop: it doesn't repeat a point after disagreement without something new, and agreement is never the goal.
- **It routes substance.** A well-founded objection or new evidence becomes an intake referral (route A, B or C), logged, with the reference number given to the author. The referral is treated as a submission under the section 4 firewall: only the evidence items cited and, for route A, the field named pass to intake, never the conversation.
- **It tells the author about the right of reply and the disputes address** and how to use it.
- **It stays on the claim.** It doesn't discuss the author's motives, reputation or career, and it doesn't speculate about outcomes of a pending dispute.
- **It records nothing about who is asking** that could reach a status: the stakes firewall applies to the asker's identity too.

## 9. Public communication during an open dispute

Only the project lead speaks for the project; we state the status, the reasons and the process, point to the record, and do not argue in public. **New rule.**

- **What we say:** the claim and its scope, its status and the evidence behind it, that a dispute is open and which route it is on, and when it is expected to conclude. A link to the record and to any reply on record.
- **What we don't say:** anything about the author as a person, predictions of how the dispute will end, or anything not already on the record.
- **No public back-and-forth.** One factual statement, updated when the record changes. Further points go through section 4.
- **AI-drafted statements** are disclosed as such, as on the blog, and approved by the lead before posting.
- **If we were wrong,** we say so promptly and publicly, correct the record, and log it in the corrections log, whatever the dispute's tone.
- **Get legal advice before saying more when:** the author or anyone threatens legal action or alleges defamation; a statement would name a person in connection with an error not already on the record; or a journal, institution or regulator becomes involved.

**Abuse and safety.** Disputes go to a role address, never a personal one. Abusive or threatening messages are still read for substance and routed; abuse never changes an outcome either way. Threats are reported to the police, and the message may be shared with them. The project does not reply on social media beyond the one factual statement. The lead may pause public statements; the record and the reply page stay up.

## 10. Records and transparency

Every dispute leaves a public trail: what was raised, which route it took, what changed and why. **New rule.**

- **Per dispute:** the reference number, date, claim, route, outcome, the fresh-agent check (section 7) and any correction, in the public records repository once the submitter has been told the outcome. The record names the submitter's role, not the person, unless they published a reply, consent, or are a funder or act on a funder's behalf (section 3). Submission text is published only as a reply (section 5) or with consent.
- **In aggregate, each quarter:** disputes received, by route and outcome; how many changed a status; median time to each step; missed time limits; how many came from authors, supervisors, journals and third parties.
- **Scrutiny parity:** disputed claims are to be compared with matched undisputed claims (decision-layers design, G3), so that attention alone isn't moving statuses. That comparison needs its own pre-registered, sealed test (section 11); until it exists, the quarterly report gives the counts without a parity conclusion.
- **Our mistakes:** in the corrections log (and, for a sealed text, the errata register), linked from the claim.

## 11. Not built yet, and open questions

The policy can be ratified now, but these pieces must exist before the engine shows any finding of error about a specific paper to the public.

**To build before it applies:**

- [ ] A published role address for disputes (or a form), the identity-confirmation step (section 3), and the acknowledgement and notice templates.
- [ ] The right-of-reply field in the store and the renderer, with its label, version marker and scope rule, and a scope audit of the change.
- [ ] The section 6 wording check in the renderer, tested against planted bad wording.
- [ ] A dispute log table and the restricted submission store, built with (or as part of) the pending intake-queue store amendment, and the quarterly aggregate report.
- [ ] A pre-registered, sealed scrutiny-parity test for disputed claims (G3): the matching rule, the measure, the threshold that triggers review, and a power statement.
- [ ] The logged amendment of the teaching agent's design for section 8.
- [ ] The fresh-agent check procedures for section 7 (the pre-display check of each finding and the check of each dispute outcome), with the published report format.

**Decided by the lead (4 December 2026):**

1. **Human reviewer:** the project lead, alone, until Stakeholder Committees are formed (section 7).
2. **Time limits:** 7, 14 and 30 days stand as written, for now.
3. **Mathematics:** until MA9's go-live conditions are met, disputed maths findings stay at "appears to", with the author's reply shown (section 6).
4. **Legal review:** not now; perhaps in the future. Section 9's triggers for legal advice still apply.
5. **Right of reply:** thesis supervisors and publishing journals have it too (sections 3 and 5).

**SEAL (convention b):** sha256 of everything above this line: `0ca976552fd93bc0500d647a9d7c86cef2379b634a6d9cece55af00da952ec08` · 2026-12-04
