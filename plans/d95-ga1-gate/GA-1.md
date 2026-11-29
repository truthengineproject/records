# Gate amendment GA-1: the amended input gate, with F4 funder-leak checks (v2.1)

**Status:** **RATIFIED by the user, 2026-11-25, ~13:14 PT (D95)**, as v2.1: "Ratify both (Recommended)". With the user's decision on counting, "Count all, by outcome (Recommended)": C1 counts every hold and reports holds split by outcome; GA-1 does not change C1. Architect. Implements the F4 gate patterns in `funding/c1-store-spec.md` v1.1 §3 and the leak definition in C1 §4.4 (D91). It is the second store-and-gate amendment C1 needs before its seal; store amendment SA-1 is the first.

v2 applied the audit of v1 (`GA-1-audit.md`: "revise", 1 BLOCKING, 6 MAJOR, 3 MINOR). v2.1 applies the re-check of v2 ("ratify with listed amendments": N6–N8 MAJOR, N9–N10 MINOR). The mapping is in §8. Code hashes are in `GA1.sha256`. Self-test PASS.

## 1. The amended gate
**The amended gate is a pinned pair, run only through one wrapper, `gate_run.py`,** so that no run can apply one gate without the other.

| Part | File | sha256 |
|---|---|---|
| D57 gate (unchanged) | `phase4/firewall.py` | `827a2edf…` |
| F4 gate | `gate_f4.py` | `53399a0b…` |
| Wrapper | `gate_run.py` | `09af035b…` |
| Pattern exporter (a C1 script) | `fw_export_patterns.py` | `5c60bfb7…` |

- **Pins are checked before anything runs.** The wrapper checks `firewall.py`, `gate_f4.py` and itself against `GA1.sha256` and stops with exit 3 on any mismatch.
- **The D57 gate is unchanged.** Its own `gate` command still decides D57 pass or refuse.
  - The wrapper also lists every D57 hit using the pinned module's own patterns, exemptions and walker, for logging. The D57 command prints at most 20 hits.
  - If that list ever disagrees with the D57 command, the wrapper stops with exit 3.
  - Sealed plans that pin `firewall.py` alone (D76 run 5, D79 AG1, D88 DP2) keep it, and are not changed.
- **When the amended gate is required:** for every epistemic run that starts from **the earlier of the C1 seal or the first interested-funder application sent**, and for any earlier run whose sealed plan names it. Relationship text can exist from the first application (C1 decision 5); funder-specific texts exist only after an acceptance.
- **Exit codes:**
  - **0:** both gates pass;
  - **2:** either gate refuses. Nothing is sent, and the run stops until every hold is reviewed (D76 decision 3);
  - **3:** a usage or input error. Nothing is sent. This covers no files, a missing or unknown option, a missing log database, a bad pattern file, or a hash mismatch.
- **Logging is mandatory.** The wrapper requires the logs database (SA-1 `logs.db`), a run reference and a date.
  - Every refused field is written to `gate_holds`, **one row per field per gate**, naming every pattern that fired. Each row also records the gate (D57 or F4), the field path, the packet, and the claim the field belongs to.
  - Every report is written to `gate_reports`.
  - After review, a hold's outcome is set to `false_alarm` or `confirmed`.

## 2. Which claim a hold belongs to
A refused field is attributed to the **nearest enclosing object that has a `claim_id` or `target_id`**. Bare `id` fields (evidence rows, lessons) are not used.

The packet's item id is mapped to a store claim id. The mapping comes from the run's `--claim-map` file, or the item id is used as is when it already has store form (`CLM-`, `EFF-` or `CON-` plus 10 hex characters). An item with no store mapping is logged with its packet item id and an empty claim id.

**GA-1 does not decide how C1 counts holds.** That belongs to C1 §4.3–§4.4 and the C1 scripts. They count every hold and report holds split by outcome (refused, `false_alarm`, `confirmed`) and by whether a store claim id was mapped.

## 3. The three classes (spec §3)
Text is normalised before matching: Unicode NFKC, look-alike letters folded (Cyrillic and Greek), every dash folded to a hyphen, and soft hyphens and zero-width characters removed.

Separators between words may be spaces, hyphens or underscores. "Truth Engine" is also matched letter-spaced. Proximity windows of 80 characters cross full stops and line breaks.

**Every string value is scanned, transport fields included.** A leak written as a single token in a field such as `model` or `custom_id` is caught. Real model ids, hashes and timestamps fire no pattern.

| Class | What it catches | Action |
|---|---|---|
| **Engine relationship** | **Always:** "Truth Engine" (any spacing or hyphenation, possessives) within 80 characters of funding language. Funding language means fund-, grant, sponsor, donat-, donor, financ-, paid or pays, support-, backed or backers, bankroll-, underwr-, invest-, contract-, agreement, or a currency amount. Also: "funder parity"; "funder-linked"; "this/the claim/item/target is … linked to a funder, sponsor or donor". **Outside cited-source fields:** "our funder", "this project's/engine's/assessment's sponsor", "sponsor of this assessment" and similar. **With context:** "C1 check, review, run, result, output, flag, trigger or test"; "F6 flag" or "flagged under F6"; "interested funder(s)"; "funding register"; and "rule R-a/b/c". These refuse only if another C1 term appears within 100 characters, such as funder, parity, matched set, "this claim", Truth Engine, or a second C1 term. Common words ("register", "linked", "C1" or "F6" on their own) are not context. **From the pattern file, once funders exist:**
- each F6 flag text, register wording and agreement term, matched with any spacing or line breaks;
- an agreement **amount** only within 80 characters of "Truth Engine" or a funder's name (a bare amount is common in papers);
- any entity-list name within 80 characters of "Truth Engine";
- **outside cited-source fields,** any entity-list name within 80 characters of C1's vocabulary: linked, funder, F6, C1, matched set, rule R-a/b/c, or "this claim, assessment, review, audit or item". | **Refuse**: one hold per field, naming every pattern that fired. |
| **Cited funding** | An entity-list name with funding language inside a cited-source field (citation, reference, source, acknowledgement or funding fields): a paper's own acknowledgement. | **Report only**: logged to `gate_reports`, never refused, never counted as a leak (C1 §4.4). |
| **Never a pattern** | A bare company or product name (P5). | — |

**The pattern file.** The F4 gate never opens the firewalled store. A C1 script, `fw_export_patterns.py`, reads `c1.db` (SA-1 §6) and writes a pattern file whose payload is hashed. The gate refuses to run on a file whose hash does not match. The file is exported even when empty, so every run names one, and the run log records its hash. It is re-exported after any change to flags, register wording, agreement terms, funders or entity lists, and before every gated run.

## 4. Tests
- **Self-test:** `gate_f4.py selftest`, which runs `gate_f4_selftest.py`:
  - **18 must-refuse texts,** including the auditor's misses: "TruthEngine is funded by", "supports the Truth Engine", "gave $250,000 to the Truth Engine", "underwrites", "a donor to", "API credits are paid by", "Truth-Engine … backed", a Cyrillic Т, "funder-linked", "Our funder", "sponsor of this assessment", "flagged under F6 … interested funder", "C1-check … linked", "funders' register … interested funder".
  - **15 ordinary texts,** 14 of which must pass: "C1 test conditions", "Cervical spine C1 review", "C1 trigger condition", "C1 run of the cyclotron", "F6 flag on the forest plot", "We call on interested funders", "payments linked to funder priorities", "outcomes linked to the funder of the trial", "the funding register of the NIH", "the item is linked to depression scores", and others. One is a known residual false alarm (§5).
  - **Structure:**
    - a cited acknowledgement is reported, not refused;
    - a bare company name gives no result;
    - a leak inside a field named `model` is caught, while a real model id, hash and timestamp are skipped;
    - in a multi-claim packet only the leaking claim is named, and evidence-row ids are ignored;
    - the exporter writes an F6 text, and the gate catches it even when split by a line break and extra spaces;
    - an entity name near the engine is caught;
    - a tampered pattern file is refused.
  - **Wrapper, end to end, against SA-1's log schema:**
    - a D57 hit and an F4 hit are logged against the right claims, and a cited acknowledgement is reported;
    - exit 2 on refusal and 0 when clean;
    - exit 3 for no files, missing options, an unknown option, and a missing log database (no stray database file is created).
- **v2.1 additions:**
  - letter-spaced and cross-sentence leaks;
  - link-register text naming the funder but not the engine;
  - the auditor's "register" and "C1 run" sentences, which must pass;
  - an amount alone passes, while an amount near the funder refuses;
  - single-token leaks in `model`, `run_ref` and `custom_id`;
  - one D57 hold per field when two patterns fire.
- **False alarms on existing inputs: 0 of 537 files.** These are every lesson and context file from teaching runs 1–4 and the run-5 dry run, the gated AG1 and run-5 dry-run packets, the firewall-test inputs (`fw/in`, `fw2/in`), `tw`, and the prospective P1 wave 1, wave 2 and discovery packets. No DP2 packets exist yet; they are re-tested when they do.

## 5. Known limits (disclosed)
- **Paraphrases that name neither the engine, nor C1's vocabulary, nor a listed funder are not caught.** Examples: "the system's patron", or "the people who pay for this". Patterns cannot catch every wording. The C1 leak scan runs the same patterns over logged inputs, so it has the same limit. Individual review of every linked change (C1 §5) is the backstop.
- **Residual false alarms.** These ordinary texts are refused:
  - "truth engine" used generically within 80 characters of funding language, for example "Popper called science a truth engine; it requires funding" or an "illusory truth engine model" near "supported by grant";
  - "funder parity" in a paper about funding policy;
  - "funding register" together with "interested funders" in such a paper;
  - once funders exist, a funder's name near words like "linked" or "this review" in a claim's own text, for example "researchers at Acme found the effect was linked to sleep".

  A false alarm stops the run until reviewed, and is then logged as `false_alarm`. The hold falls on the claim being audited, so funding-policy claims and claims about a funder's own research may collect more holds. **That is itself differential treatment, which is why C1 counts all holds by outcome rather than only confirmed ones.**
- **Other languages:** the patterns are English. Text in another language that describes the relationship is not caught.
- **Cited-source fields are recognised by field name.** An acknowledgement pasted into another field is scanned under the refuse class, and is refused if it names the engine or uses C1's vocabulary.
- **A Claude auditor knows its own provider.** F4 cannot blind that (C1 §9).

## 6. Access (SA-1 §6)
The gate reads only the exported pattern file, never `c1.db`. The exporter is a C1 script and is on SA-1's access list.

## 7. Not in this amendment
- the other C1 scripts: leak scan over logged inputs, access check, Linkers, matcher, measures, tests, placebo, case files;
- the public register and the C2 checklist.

## 8. Audit findings → where applied
- **G1 (BLOCKING):** §2.
- **G2:** §1, mandatory logging of both gates; `gate_reports`.
- **G3:** §3 normalisation, separators and wider funding terms; must-refuse cases; §5 limits restated.
- **G4:** §3 context rules; must-pass cases; §5 residual false alarms.
- **G5:** §3; in v2.1 every value is scanned, so there is no transport rule (N8).
- **G6:** §1 start date.
- **G7:** §3 pattern file and §6.
- **G8:** §1 exit codes and the `--date` option; the log database opened read-write only.
- **G9:** §1 pinned pair; §4 wider re-test.
- **G10:** §4 self-test.
- **Re-check of v2:**
  - **N6:** §3 windows, letter spacing, entity near C1 vocabulary, rule R-a/b/c;
  - **N7:** §3 context rules and §5 residuals;
  - **N8:** §3, every value scanned;
  - **N9:** §1, one hold per field per gate;
  - **N10:** §1 pin check.
  - The re-checker's point on counting is applied in §2: GA-1 does not define C1's counting.

**SEAL (convention b):** sha256 of everything above this line: `92b078defcf9e27d9085826899b0631dc3206bc5da4237d07a7b13a913cdb157` · 2026-11-25
