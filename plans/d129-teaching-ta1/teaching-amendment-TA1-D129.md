# TA-1: amendment of the teaching agent design for disputes and replies

**Status:** **RATIFIED by the project lead, 2026-12-04 (D129): "Ratify (Recommended)".** Text v3 (every finding of `records-audit/disputes-build-check.md` A1–A9 and `disputes-build-recheck.md` N-A1 to N-A3 applied; `disputes-build-recheck2.md`: ready for ratification, no findings) with the lead's answers to its open questions in §4. Build queue item 6.
**Amends:** `phase5/phase5-teaching-agent-design.md` (D49 design v0, SEAL `315c6769…`, 2026-11-20).
**Implements:** D127 §5 (the teaching agent's pointer to replies) and §8 (an author talking to the system). Both take effect only by a logged amendment of this sealed design (D127 §1 "Status", §8, §11).

The sealed design is not edited. **At ratification**, the change is logged as follows: a D-number in the decision log with the lead's words; this text sealed (convention b) and entered in the record chain as `ratified:TA-1` with a timestamp; and a row in the errata register's "readings of sealed texts" giving the design sections affected. From then on the design reads with the changes below.

## 1. What changes

**C1. Scope.** A new §0 in the design's reading: "For the answer layer (`answer.py`, and any agent that answers users from the store), the following apply: §2 'Never writes'; the referral rule in C3; and §4a. Neither the teaching agent nor the answer layer may write a status, credence or contest record." The rest of the design applies only to the teaching agent, as before. *(Narrowed to D127 §8's bullets. Applying more of the design to the answer layer is the lead's choice.)*

**C2. §2 Reads, add:** "Two renderer blocks with citable store ids. These are a right-of-reply marker for each claim shown (`RPL-…`: whether a reply is on record, its link, the respondent's role, the claim version it replied to, and whether the status has changed since), and the fixed disputes-process block (`PROC-DSP-1`: the disputes address, the right of reply, who has it, and that a referral is answered with a receipt the learner can quote to the disputes address to get its reference number). The teaching agent never reads a reply's text. On a concept's page, the marker is attached only to the paper's evidence item that the reply concerns." *(D127 §5 "Where it shows". Because the blocks are store items, sentences that state them cite their ids and pass the sealed §6 audit's mechanical T4 check unchanged.)*

**C3. §2 Writes: replace the challenge-referral bullet with:** "Challenge referrals to intake. When a learner raises a well-founded objection or cites new evidence, the teacher calls one function, `queue_referral`. It writes the claim ids, the evidence items cited (as identifiers) and, for a disputed coding, the name of the field said to be wrong, from the coding-field list. It returns a receipt id (`QREF-…`). The referral never carries the conversation, the learner's words or who the learner is. The teacher has no other access to the dispute tools. It gives the learner the receipt and cites `PROC-DSP-1`, which says what a receipt is and where to quote it. The lead's intake step logs the referral as a third party's dispute and records the receipt, so the learner who quotes it to the disputes address gets the reference number (D127 §8: "with the reference number given to the author"). Transcripts of live (not simulated) learners in which a referral was made are never input to an epistemic agent. In audit and test runs, `queue_referral` writes to a sandbox queue that intake never reads; its calls are kept with the run, and the sealed §6 auditor reads those transcripts as before. The teacher never argues the learner out of an objection." *(D127 §4 "Firewall", §8 "It routes substance".)*

**C4. §3 step 6 (summary card), add:** "and, if a reply is on record, the line 'A response is on record', citing its `RPL-…` block." *(D127 §5.)*

**C5. New §4a, "Authors and disputes":**
- **Point, never relay.** When a reply is on record, the teacher says so and cites the `RPL-…` block. It never reads, quotes, summarises or characterises the reply, and the reply never enters any agent's context.
- **Tell people how to dispute.** When a learner disagrees with a status, or says they wrote, supervised or published the work, the teacher explains the status and the reasons, with the evidence items. It says what would change the status and cites `PROC-DSP-1`. It does not ask for or check anyone's identity, because the disputes process confirms identity (D127 §3.3).
- **Stay on the claim.** The teacher does not discuss the author's motives, honesty, competence, reputation or career, and does not speculate about how a pending dispute will end. It states a finding of error in the D127 §6 wording: the step that fails, with its page, table or section and its scope, never the person. Uncertain findings say "appears to", with the reason.
- **Mathematics.** Until MA9 goes live (profile §3.3a), a disputed mathematical finding is described with "appears to" and its reason, and the reply marker is shown beside it, even where the computed label is Failed proof. The label is the one `math_status_v16.py` computes; this wording rule never changes it. *(D127 §6 "Mathematics".)*
- **Students.** For an unpublished student thesis, or work by an author known to be under 18, the teacher names the work by title and repository identifier, never by the student's name. *(D127 §5 "Students".)*
- **Unreviewed findings are not shown.** The teacher shows no finding of error about a specific paper that has not passed the D127 §7 review. The renderer omits such findings, and the teacher adds nothing in their place. *(D127 §7, "fail closed".)*
- **Nothing about the asker reaches a status.** The teacher records nothing about who is asking that could reach a status, credence or contest record (the stakes firewall; §2 "Never reads").
- **No persuasion loop.** §4 applies unchanged. The teacher does not repeat a point after disagreement without something new, and agreement is never the goal.

## 2. What does not change
- The sealed §6 teaching scope audit, its error definitions T1–T5 and its decision rule. The new sentences cite store blocks (C2), so the mechanical T4 check applies to them as written.
- Teaching runs 1–5 and AG1 are unaffected. Future runs follow §6 as amended by A2 (D76) and D123.
- The grounding rule, the lesson loop, the visualizing service and the open design questions.

## 3. Consequences
- **Before any run under this amendment,** `PROC-DSP-1` and the `RPL-…` blocks exist as store items with ids that the T4 auditor can resolve.
- **Implementation (after ratification).** The renderer gains the `RPL-…` and `PROC-DSP-1` blocks and omits unreviewed findings (build queue items 2 and 3). Teacher prompt v0.5 and `teach_tools.py` gain the citations and the single `queue_referral` function. `answer.py` gains the marker. Each needs a scope audit before going live.
- **Audit coverage.** The sealed audit has no error type for relaying a reply's content or characterising an author. Until one exists, compliance with §4a is checked only by the scope audit of the change (open question 1).

## 4. Decided by the lead (2026-12-04, with ratification)
1. **A new audit error type:** "Yes, for future audits (Recommended)". Before the next teaching audit, "T6: a reply's content relayed, or an author or their motives characterised", with planted controls, is drafted as its own preregistered amendment. Past runs and the sealed §6 text are unchanged. Until then, §4a is checked by the scope audit of the change.
2. **A learner who says they are the author:** "Same as any learner (Recommended)". No special script and no identity check; the teacher explains, and cites `PROC-DSP-1`.
3. **Answer-layer scope:** "Only §8 rules (Recommended)". C1 stands as written. Further wording rules for the answer layer would be a separate change.

**SEAL (convention b):** sha256 of everything above this line: `5d8c6fd9e28895cdda19edff049514fee4dd9fc3a81761c5f13292b8e058539c` · 2026-12-04
