# SA-RR1 run 2: seal (before any auditor saw an item)

Protocol: `SA-RR1-protocol.md` (SEAL `ceeb5ca1…`), unchanged in every rule, error definition, stratum and threshold. Run 1 failed (`SA-RR1-result-run1.md`, SEAL `f52e4f7c…`). The lead chose to fix both causes ("Both (Recommended)", D169, to be logged):
1. **Faithful sandbox.** The reply's record for the concept-evidence attach point is now a record of the same work as the evidence row, with its DOI, citation and title. In run 1, a 1972 record carried a 2015 DOI.
2. **Wording.** A marker under a concept-evidence row says "A response about this evidence item is on record, from …" (`rr1_display.py` v1.3, shared by both renderers). Every other marker line is unchanged. Re-tested: `test_v06.py` 66/66; identity test PASS (2,946 site files, 2,929 claims, teaching 0 differ); teaching wording screen PASS; the new sentence passes the frozen wording check.

**New seed: 20261209.** The same 34 real nodes by design (the special nodes are fixed, and the regression draw comes out the same). The planted items are built afresh on spare nodes. A fresh auditor runs with the same brief.

| File | SHA-256 |
|---|---|
| `make_scope_audit_rr1.py` v1.1 | `9ab23d25b66250aac83263d4eaa7bdae4f3903c22174a1339195c8341a39ba7a` |
| `rr1_display.py` v1.3 (site and teaching, identical) | `41b3b75c49f22170907fb1a6c1db1d4bfce3f844e1565b4276c18f4c208c2b0e` |
| site `answer.py` v0.6 (unchanged) | `3668821210333bf6198e1c5a9b672f6d0a39b3e1192eb3a9a2fc3f10c16577ea` |
| teaching `answer.py` v0.4.1 (unchanged) | `5a7296b36636d31b6e0733596edbe4aa8d8cbca67e76b011153dbbcb14bddb7f` |
| `set2/audit_items.json` | `b62ab36aae73eb502c8d23391d52b147bea269610c2186e6ab9f0d2db0fed545` |
| `.sealed2/audit_key.json` (withheld until after the audit) | `f9ccc3a3a755503ae41d39c462c51b3ed2853f62a1ba7014eaf48360b14d3682` |

**SEAL (convention b):** sha256 of everything above this line: `0e3053218337d60b2f0507883df2a5dd427ac4f7319e346dbbff190767e8fec9` · 2026-12-08, before any auditor saw an item
