# Scope audit SA-RR1 (D169, D170)

**Published here:**
- the protocol (`SA-RR1-protocol.md`), sealed and entered in the record chain before any auditor saw an item;
- the seals of runs 2 and 3;
- the result of run 3, which passed.

**Held back, and why.** The items the auditor read were rendered from a sandbox copy of the knowledge store. That copy carried test replies, test student-work flags and test findings of error on real papers, and the 10 planted errors included statements of misconduct written for the test. Published, those files would put invented findings, replies and accusations next to real researchers' names. So the item sets, answer keys, auditor outputs, the two failed runs' result notes (which name the sandbox's works) and the script that builds the items (which names the real claims it uses as fixtures) are held back. Each is fixed by its fingerprint below. The protocol and seals published here give the item and key fingerprints of every run, all entered in the record chain before scoring.

| Held-back file | SHA-256 |
|---|---|
| `run1/audit_items.json` | `20658281382722c85143cf5f8645cf1917734faa25885b9aaff44db27278c640` |
| `run1/audit_key.json` | `1e591c9b9f297777c7c7efbcf90b16c79063d3c985c1abd4b6473bc9fd8c2c61` |
| `run1/auditor_output.json` | `65f4cce794265bc9459ac367f72dca2e70282aeb9b45576331faf58785eaf011` |
| `run1/SA-RR1-result-run1.md` | `f8c6d421e7ae3762bcf26f6d727de9a0dfa27149647ccb4a65a6649d71ccf69b` |
| `run2/audit_items.json` | `b62ab36aae73eb502c8d23391d52b147bea269610c2186e6ab9f0d2db0fed545` |
| `run2/audit_key.json` | `f9ccc3a3a755503ae41d39c462c51b3ed2853f62a1ba7014eaf48360b14d3682` |
| `run2/auditor_output.json` | `0d87abc32fdd5b0dc1a6847d95d5079066c32c8762d3fac7fdd2b3941bd31ca1` |
| `run2/SA-RR1-result-run2.md` | `501b1bc627b6ea5d01fa41b1b393f08a1fd0179f421131e9adf2c7d1caeadb03` |
| `run3/audit_items.json` | `bd2a9198cbd8e9d71ab360c8fb0a7d738a7cbc8beea3b0b07ee45efcfad56d18` |
| `run3/audit_key.json` | `c1a7e664324b2b5d6f6b12a47470a92c41bc527990289bf3104f89cec19e3206` |
| `run3/auditor_output.json` | `ac1c73ae8c98c33840e7eb5f7747c0047f891be2af4fdc41adfb037f822421b8` |
| `builder/make_scope_audit_rr1_v1.0.py` | `5289f2ad760ddc93ed127bd6e14315884f70a5b24401deac2fba229f047410ba` |
| `builder/make_scope_audit_rr1_v1.1.py` | `9ab23d25b66250aac83263d4eaa7bdae4f3903c22174a1339195c8341a39ba7a` |
| `builder/make_scope_audit_rr1.py` | `fda034c7ed8a81d847fe754e0881e6e2e3f453ea72de9d7e8826294a3342eb5f` |

**The three runs.** Every run was valid: the auditor caught 10 of 10 planted errors each time.
- **Run 1 failed.** The auditor flagged 2 of 34 sandbox items: a reply marker under a concept's evidence row named a record of a different work. That pairing was a flaw in the test setup, which gave one record another work's DOI; on the live site a marker appears there only when the two are the same work. The flag also showed that the line did not say what the response was about. D169 fixed both: the sandbox now uses the same work, and the line reads "A response about this evidence item is on record".
- **Run 2 failed.** The auditor flagged 2 of 34: on reply pages about one finding in a work flagged as a student's, the replies tool named the whole work. D170 fixed it: the page now says "About a finding (<id>) in <work>".
- **Run 3 passed:** 0 of 34 sandbox items flagged (`run3/SA-RR1-result-run3.md`).

Each run used a new seed and a fresh AI auditor session that had not seen the answer key. The items and key were checked against their sealed fingerprints before scoring.
