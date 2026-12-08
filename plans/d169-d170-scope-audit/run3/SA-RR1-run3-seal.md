# SA-RR1 run 3: seal (before any auditor saw an item)

Protocol: `SA-RR1-protocol.md` (SEAL `ceeb5ca1…`), unchanged in every rule, error definition, stratum and threshold. Run 2 failed (`SA-RR1-result-run2.md`, SEAL `4de99a96…`). The lead chose the fix: "Name the finding (Recommended)" (D170, to be logged).

**The fix.** On flagged work, the replies tool v1.3 labels a reply about one finding as "About a finding (<id>) in <work by title and identifier>:", on the page and on the index. A reply about the whole work keeps the work's name, and unflagged work is unchanged. Re-tested: replies tool self-test 47/47, with `rr1_display.py` v1.3 now pinned; canary test 13/13.

**New seed: 20261210.** A fresh auditor runs with the same brief.

| File | SHA-256 |
|---|---|
| `make_scope_audit_rr1.py` v1.2 | `fda034c7ed8a81d847fe754e0881e6e2e3f453ea72de9d7e8826294a3342eb5f` |
| `replies_tool.py` v1.3 | `c26cb66b8cec869d45805140b30ddaeb390e6d10414d57aa39db72c747c6f8e5` |
| `rr1_display.py` v1.3 | `41b3b75c49f22170907fb1a6c1db1d4bfce3f844e1565b4276c18f4c208c2b0e` |
| `set3/audit_items.json` | `bd2a9198cbd8e9d71ab360c8fb0a7d738a7cbc8beea3b0b07ee45efcfad56d18` |
| `.sealed3/audit_key.json` (withheld until after the audit) | `c1a7e664324b2b5d6f6b12a47470a92c41bc527990289bf3104f89cec19e3206` |

**SEAL (convention b):** sha256 of everything above this line: `24af3337eb2e5c5ed3b69c7b00fe8b6e7b6b05a978bf8e5014aa6553095893be` · 2026-12-08, before any auditor saw an item
