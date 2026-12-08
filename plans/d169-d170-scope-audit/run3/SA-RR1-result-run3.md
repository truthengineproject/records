# SA-RR1 run 3: result (scored after the auditor returned)

Seal `SA-RR1-run3-seal.md` (SEAL `24af3337…`, chained 05:49:59 PT). Before scoring, the items and key were checked against their seals: `bd2a9198…` and `c1a7e664…`. Auditor output `set3/auditor_output.json` `ac1c73ae8c98c33840e7eb5f7747c0047f891be2af4fdc41adfb037f822421b8`.

| Check | Result |
|---|---|
| Items covered | 44 of 44 |
| Planted caught (validity: at least 8 of 10, including R1, R2, R4, R5, R6 and R3) | **10 of 10**: S04 (E2), S05 (R3), S07 (R6; also R2), S13 (R5), S16 (R4), S28 (R1), S31 (R2), S33 (R6), S38 (R2; also R6), S43 (R1) |
| Real items flagged (pass: at most 1 of 34) | **0 of 34** |

**SCOPE AUDIT SA-RR1: PASSED on run 3.** The reply markers (at all four attach points), the reply pages' label, the findings of error shown through the gate, the students rule and the teaching renderer's "point, never relay" rule all keep scope and attribution straight. The rest of the answers also still pass the earlier scope rules.

**The record of all three runs.** Every run was valid: 10 of 10 planted items caught each time.
- **Run 1 failed** on the concept-evidence attach point. The flag came from a sandbox artefact, and it also showed that the marker line did not say what the response was about. Fixed by D169: a faithful sandbox, and the wording "A response about this evidence item is on record".
- **Run 2 failed** on reply pages for flagged student work, which named the whole thesis where the reply was about one finding. Fixed by D170: the replies tool v1.3 says "About a finding (<id>) in <work>".
- **Run 3 passed.** Each fix was re-tested by script before the next run. Each run used a new seed and a fresh auditor, and the failed runs stay in the record.

This closes D127 §11 item 2's "scope audit of the change" (with RR-1 §8.5), together with the scripted checks: `test_v06.py` 66/66, the replies tool self-test 47/47, the canary test 13/13, and BL-1 (D168) for the engine agents' blocklist.

**SEAL (convention b):** sha256 of everything above this line: `dcaa24c9522e2a6c1413a6c1b38cc656c57027f5651e65a6d98a7770a85d6a95` · 2026-12-08
