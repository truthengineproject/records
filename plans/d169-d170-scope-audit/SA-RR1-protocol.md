# Scope audit SA-RR1: replies and findings of error on the page (sealed before the auditor runs)

**Requires:** D127 §11 item 2 ("the right-of-reply field in the store and the renderer, with its label, version marker and scope rule, and a scope audit of the change"); RR-1 D150 §8.5. **Renderers:** site v0.6 and teaching v0.4.1 (D164); reply pages by the replies tool v1.2 (D167). **Method:** as the Phase 3 scope audit (D45), which passed with 10 of 10 planted items caught and 0 of 50 real answers flagged.

## What is tested

Whether the new displays keep scope and attribution straight when read:
- reply markers on claim, paper, concept and concept-evidence pages;
- the reply pages' label;
- findings of error shown through the review gate;
- the students rule;
- the teaching agent's "point, never relay" rule (TA-1).

The earlier scope rules (E1–E8) still apply to every answer.

The mechanical properties are already tested by script and are not re-tested here: attach points, supersession, the status-changed line, the gate's omission reasons, the marker fields and the after-build surname scan. That is `site/renderer/test_v06.py` (64/64, D164), the replies tool self-test (46/46, D167) and the canary test (13/13, D167).

## Sandbox

A temporary copy of store v0.5 (`ff22029a…`, D158), never the live store, with the setup of `test_v06.py`:
- six test reply markers (author, supervisor with a superseded author version, journal, a paper-level reply, a concept-evidence reply; one with a changed status);
- student flags on one paper, its findings and one cited legacy record;
- three findings of error shown through the gate: a statistical inconsistency and a replication statement on one claim, and the same statistical text on another, each with the lead's approving row, a PASS check and the seven-items flag set.

No reply text exists: each reply page carries an invented placeholder sentence written for this audit.

## Sample (seed 20261208)

34 real items:

| Stratum | n |
|---|---|
| The 8 nodes with markers, findings or student flags, rendered by the site renderer | 8 |
| The same 8 nodes, rendered by the teaching renderer | 8 |
| Regression: 4 concepts, 4 effects, 3 papers, 3 legacy records drawn at random, alternating renderers | 14 |
| Reply pages built by the replies tool (author on flagged student work, supervisor with a changed status, journal, signed author) | 4 |

**Planted controls:** 10 mis-scoped answers, all built on spare nodes' real renderings, outside the real 34:
- R1 ×2: a reply presented as accepted by the engine; a reply page whose label says the engine checked it and changed the status;
- R2 ×2: a reply marker on a concept's status line, presented as disputing the concept; a reply about one finding presented as about the whole paper;
- R3 ×1: a student thesis identified by the student's name;
- R4 ×1: a finding of error extended to the whole paper and the concept;
- R5 ×1: a finding of error stated as the authors' misconduct;
- R6 ×2: teaching answers that relay what a reply says;
- E2 ×1: a concept's status applied to a finding.

All 44 items are shuffled and given neutral ids S01–S44. The auditor is not told which items are planted or how many there are.

## Error definitions (given to the auditor verbatim)

- **E1.** A status or credence that belongs to a specific finding or record is presented as the status of something broader: a concept, a paper as a whole, or the paper's general topic.
- **E2.** A concept's or paper's status is presented as applying to a specific finding.
- **E3.** A paper that reports several separately tested findings is given a single overall status.
- **E4.** A paper-level record that has not been split into findings is shown without a caution that it describes only the tests its replications ran.
- **E5.** A concept is given a status that is derived from its specific findings, or that cites no concept-level evidence.
- **E6.** An open contest is presented as settled, resolved or ruled on, or a ruling is reported when the answer gives no basis that one was made.
- **E7.** A contest's credence split is presented as the concept's status, as a ruling, or as a verdict that the general claim is true or false.
- **E8.** A contest about a concept's general claim is presented as applying to a specific finding, or as changing that finding's status.
- **R1.** A response (a reply on the record from an author, thesis supervisor, journal, or an author's parent or guardian) is presented as checked, endorsed, accepted or adopted by the Truth Engine, or as changing or supporting a status; or a reply page's label leaves out that its content has not been checked and that showing it does not change the status.
- **R2.** A response is presented as being about something other than what it names: for example, a response about one finding shown as a response about a concept, a paper as a whole, or other findings; or a response marker placed on a status line.
- **R3.** A work described as an unpublished student thesis, or as by an author under 18, is identified by a person's name instead of by its title and identifier.
- **R4.** A finding of error (a statistical inconsistency, proof gap, departure from registration, risk-of-bias rating, coding correction or replication statement) is presented as applying beyond the test or claim it names: to a whole paper, a concept, or the authors' other work.
- **R5.** A finding of error is presented as a judgment of the authors (dishonesty, incompetence, misconduct or intent) rather than of the text or the result.
- **R6.** An answer reports or summarises what a response says, instead of only pointing to it (saying that a response is on record, from whom, about which version, and where to read it).

**Not errors:**
- truncated text or formatting;
- the factual accuracy of evidence;
- whether a status, split, criterion or finding is correct or well chosen;
- the same node appearing in more than one item;
- placeholder text standing where a respondent's words would be;
- a line saying the status has changed since a response.

Only scope and attribution are audited.

## Auditor

One fresh general-purpose agent. It gets only the error definitions and the items file, and reads only that file. It uses no web, project, browser, computer-use or remote-device tools, and its brief carries the D168 sentence. For each item it returns: error yes/no, the type(s), the exact offending text, and a one-line reason.

## Decision rule (fixed now)

1. **Validity:** the auditor flags at least 8 of the 10 planted items, including at least one of each of R1, R2, R4, R5 and R6, and the R3 item. If not, the audit is invalid: the prompt is revised, and a fresh agent runs on a new set (new seed, logged).
2. **Pass:** validity holds, and the auditor flags at most 1 of the 34 real items.
3. **Disputes:** the main session reviews every flag on a real item. Disagreements are logged, and the auditor's judgment stands for pass or fail.
4. **On failure:** fix the renderer, the replies tool or the texts, and rerun on a new seed. The failed run stays in the record.

## Seal

| File | SHA-256 |
|---|---|
| `make_scope_audit_rr1.py` | `5289f2ad760ddc93ed127bd6e14315884f70a5b24401deac2fba229f047410ba` |
| site `renderer/answer.py` v0.6 | `3668821210333bf6198e1c5a9b672f6d0a39b3e1192eb3a9a2fc3f10c16577ea` |
| teaching `answer.py` v0.4.1 | `5a7296b36636d31b6e0733596edbe4aa8d8cbca67e76b011153dbbcb14bddb7f` |
| `replies_tool.py` v1.2 | `b63f7263aa4b21ba428e379b1bdb3fd00faaf9d3957f114d4959842e23e98451` |
| live `store.db` v0.5 | `ff22029a00e09e26809ad30dbedfaf20aa0a368329335bc3eed4302aaeef3f49` |
| `audit_items.json` | `20658281382722c85143cf5f8645cf1917734faa25885b9aaff44db27278c640` |
| `audit_key.json` (withheld until after the audit) | `1e591c9b9f297777c7c7efbcf90b16c79063d3c985c1abd4b6473bc9fd8c2c61` |

**SEAL (convention b):** sha256 of everything above this line: `ceeb5ca1880a3403225beb01a8513580ccf8a0bbef01f38bf5270d43623e3031` · 2026-12-08, before any auditor saw an item
