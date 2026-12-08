# WC-1: the wording check's pattern list, ready to freeze (RR-1 §7.2, §7.3)

**Status:** FROZEN (D161, the lead, 2026-12-07): "Adopt all (Recommended)" (§3 readings 1–3), "Yes, mask source text (Recommended)" (reading 4), "Leave them (Recommended)" (reading 5). `patterns_v1.json` `5183c54e…` is pinned in `wording_check.py` (now `33d6dad8…`, the only change being the pin); `WORDING-CHECK-v1.sha256`. Next: the blind corpus (§4).

## 1. Files

| File | sha256 (first 16) | Role |
|---|---|---|
| `wording_check.py` v1.0 | `33d6dad8cc33599a` (with the pin; `32e99be6…` before it) | checker; pins the list's hash at the freeze; reports rule ids and offsets only, never text |
| `patterns_v1.json` | `5183c54ed9c19408` | W1 (22 patterns), W2 locators, W3, W4, W5, W6, and the kinds with the rules each gets (RR-1 §7.1) |
| `regression.py` and `regression_sets_v1.json` | `bcfdee5c0aff4862`, `ba08f07f2101211e` | the red-team's sets: a regression set, **not** the blind corpus |

Byte copies sit in `site/renderer/` and `profiles/teaching_v041/`.

## 2. How it was tested before the freeze

**The draft list.** W1 is split two ways:
- words that only describe conduct, such as "fraud", "misreported" or "dishonest", fail anywhere;
- topic-ambiguous words fail only when they are attributed to a person in the same clause, or applied to the data or results. The site's claims include research on motivation, deliberate practice, cheating, misleading information, careless responding and device fabrication.

**Red-team (`records-audit/wording-redteam-v1.md`).** A separate agent that saw the list wrote its own 119 bad and 128 good sentences, and 62 bad and 18 good whole texts.

| Part | v1 | After its 24 changes (all applied) |
|---|---|---|
| Sentences: bad caught | 72/119 | 119/119 |
| Sentences: good flagged | 18/128 | 2/128 (limit 3) |
| Texts: bad caught | 60/62 | 62/62 |
| Texts: good flagged | 3/18 | 0/18 |

**Main v1 problems it found:**
- a typographic apostrophe escaped the rules;
- "team" and "lead author" were not recognised as persons;
- some verdicts ("the argument in Section 3 is flawed"), error verbs and idioms were missed, as were conceded corrections and several retraction-reason forms;
- normal research wording was flagged ("failed to replicate", "manipulated perceived control", "tax fraud", "fake news").

These after-change figures are on sets the red-team tuned against. On its own held-out probe, the first round caught 12/15. **Only the blind corpus measures recall.**

**On the site:**
- all 2,929 claim pages pass in the v0.6 build, with text from sources masked (RV-6 §5);
- the whole-site identity test still passes;
- `test_v06.py` passes 31/31;
- every hit in the teaching renderer's output lies inside text quoted from sources.

## 3. Readings for the lead (they change RR-1 §7.2 as written)

1. **`Section 5`.** RR-1 lists `section\s+\d+`, with tokens case-sensitive. Read it as also accepting "Section 5" with a capital S (red-team C17). *Recommended.*
2. **W5 wording** (C15, C16, K2):
   - "appears not to" counts as "appears to";
   - the reason may come anywhere in the sentence, before or after "appears to";
   - a locator alone, or a parenthesis holding only a locator, is **not** a reason. This makes W5 stricter: "appears to fail (p. 12)" now fails;
   - "but" and "as noted / as above" are not reasons.

   *Recommended.*
3. **W6 link** (K1). The link may be anywhere in the same text, not only in the sentence that mentions the retraction. This fixes "retracted (link). The notice states …". *Recommended.*
4. **What W1 and W6 read on renderer output** (RV-6 §5). The check reads the project's own words. Text taken from sources (paper titles, references, statements, citations, estimates) is masked. Six real paper titles begin "RETRACTED:", and many titles name research topics such as "Faking", "Dishonesty" and "Election Fraud". This is the reading under which "the wording check passes on all current renderer output" (RR-1 §6). *Recommended,* logged as a reading of RR-1 §7.1.
5. **Two good sentences stay flagged** (within the allowance of 3):
   - "the prevalence of questionable research practices" (a meta-science topic);
   - "Participants were told to deliberately misreport…" (a paradigm description).

   Fixing either would weaken a catch. *Recommended:* leave them.

## 4. The blind corpus (RR-1 §7.3), after the freeze

**Who writes it:** a fresh agent that has never seen the list, the checker, the red-team report or its sets. It is given only:
- D127 §6;
- the eight kinds and which rules each gets (RR-1 §7.1, rules described in words);
- the counts.

**What it writes:**
- **Part (i), sentences:** at least 60 bad and 60 good, including every D127 §6 "Never say" and "Say".
- **Part (ii), whole finding texts:** at least 30 bad, each breaking exactly one rule, and at least 30 good, each built around its kind's "Say".

**Before the run:** the corpus is sealed and timestamped.

**Pass rule (D150, §9 Q3):** in each part, every bad item is caught by the rule it breaks, and at most 3 good items are flagged, each reviewed.

**If it fails:** the list is changed, re-frozen, and a **new** held-out corpus is written the same way. The failed corpus joins the regression set.

## 5. Published limit (RR-1 §7.3)

A pass shows recall only on that corpus's wording. A pattern check cannot catch every characterisation. Human review (D127 §7) and FC-F (FC-1) remain the main defence.
