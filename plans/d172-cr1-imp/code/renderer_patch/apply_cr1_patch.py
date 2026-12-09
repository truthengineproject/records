#!/usr/bin/env python3
"""Apply CR-1 §2 to the site renderer answer.py (v0.6 -> v0.6.1). Patch version 1.7, 2026-12-08 (v1.0 plus the fresh
check records-audit/cr1-imp-check.md: I-7, I-8, I-9, I-13; v1.2 plus the re-check cr1-imp-recheck.md: J-10, J-11, J-15;
v1.3 plus the second re-check cr1-imp-recheck2.md: K-7, K-12; v1.4 plus the third re-check cr1-imp-recheck3.md:
L-8, L-9; v1.5 plus the fourth re-check cr1-imp-recheck4.md: M-4, M-5, M-7; v1.6 plus the fifth: N-5; v1.7 plus the sixth: P-5). Only a store with `concept_display` (store v0.6, SA-3)
changes the output; on v0.5 the output is unchanged.
  apply_cr1_patch.py PATH/answer.py"""
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()


def R(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)


R('''VERSION = "0.6"''', '''VERSION = "0.6.1"


def cr1_display(con, cid):
    """CR-1 (D159) §2: the concept_display row of store v0.6 (SA-3), or None on an older store."""
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='concept_display'").fetchone() is None:
        return None
    r = con.execute("SELECT displayed, basis, rule, lines_json FROM concept_display WHERE claim_id=?", (cid,)).fetchone()
    if r is None:
        return None
    import json as _j
    return {"displayed": r[0], "basis": r[1], "rule": r[2], **_j.loads(r[3])}


CR1_STATE = {"provisionally_settled_for": "settlement pending (for)", "provisionally_settled_against": "settlement pending (against)",
             "settled_for": "finally settled for", "settled_against": "finally settled against",
             "remains_contested": "no criterion met", "remains_contested_conflict": "criteria met on both sides",
             "dissolve": "dissolved", "permanently_contested": "permanently contested"}             # J-15''')

# I-7: one block per contest (was fetchone); I-8: header and state label; I-13: CR-1's value-laden wording only
R('''        row = con.execute("SELECT record_json, criteria_sha256 FROM contests WHERE claim_id = ?", (cid,)).fetchone()
    except Exception:
        return []
    if not row:
        return []
    import json as _j
    r, h = _j.loads(row[0]), row[1] or ""''', '''        cr1 = cr1_display(con, cid)
        if cr1 is None:                                   # J-11: an older store keeps the v0.6 query unchanged
            row = con.execute("SELECT record_json, criteria_sha256 FROM contests WHERE claim_id = ?", (cid,)).fetchone()
            return _contest_one(con, row, None) if row else []
        rows = con.execute("SELECT record_json, criteria_sha256 FROM contests WHERE claim_id = ? ORDER BY id", (cid,)).fetchall()
    except Exception:
        return []
    if not rows:
        return []
    out = []
    for row in rows:
        out += _contest_one(con, row, cr1)
    return out


def _contest_one(con, row, cr1):
    import json as _j
    r, h = _j.loads(row[0]), row[1] or ""''')
R('''    out = [f"Open contest {r['contest_id']} about the general claim ({r['type']}; registered {r['registered_at']}; settlement criteria sealed {h[:12]}…):"]
    if r["type"] == "value-laden":
        out.append("  Permanently contested: this turns on how to weigh values, so no study can settle it. The tradeoffs are reported, not a verdict.")
        return out''', '''    head = "Open contest" if (cr1 is None or r.get("status") in ("open", "dormant", "provisionally_settled")
                              or r["contest_id"] in cr1.get("open_as_of", cr1["open_empirical"])) else "Contest"  # K-7, L-8
    out = [f"{head} {r['contest_id']} about the general claim ({r['type']}; registered {r['registered_at']}; settlement criteria sealed {h[:12]}…):"]
    if r["type"] == "value-laden":
        if cr1 is None:
            out.append("  Permanently contested: this turns on how to weigh values, so no study can settle it. The tradeoffs are reported, not a verdict.")
        out += [f"  {l.split(': ', 1)[1]}" for l in cr1["lines"] if l.startswith(r["contest_id"] + ": ")] if cr1 else []
        return out''')
R('''    out.append("  Ruling so far: none; no qualifying evidence has appeared." if not rulings else f"  Rulings: {len(rulings)} (latest: {rulings[-1].get('ruling')}).")''',
  '''    if cr1 is None:
        out.append("  Ruling so far: none; no qualifying evidence has appeared." if not rulings else f"  Rulings: {len(rulings)} (latest: {rulings[-1].get('ruling')}).")
    else:
        k = (cr1.get("counts") or {}).get(r["contest_id"]) or {"count": len(rulings),
                                                               "latest": rulings[-1].get("ruling") if rulings else None}
        out.append("  Ruling so far: none; no qualifying evidence has appeared." if not k["count"] else
                   f"  Rulings: {k['count']} (latest: {CR1_STATE.get(k['latest'], k['latest'])}).")      # K-7: as of the build
        out += [f"  {l.split(': ', 1)[1]}" for l in cr1["lines"] if l.startswith(r["contest_id"] + ": ")]''')

# I-8: the Status line on an R1 page; the caution line belongs to the D31 status, not to a ruled status
R('''            out.append(f"Status: {status} — from concept-level evidence only:" if status != "Unassessed" else
                       "Status: Unassessed — concept-level evidence has been coded, but none of it counts toward the status:")''',
  '''            cr1 = cr1_display(con, cid)
            if cr1 is not None and cr1["basis"] == "R1":
                out.append(f"Status: {status} — set by the final contest ruling under the published rule; from concept-level "
                           f"evidence alone it would be {cr1['d31']}:")
            else:
                out.append(f"Status: {status} — from concept-level evidence only:" if status != "Unassessed" else
                           "Status: Unassessed — concept-level evidence has been coded, but none of it counts toward the status:")''')
R('''            if snote:
                out.append(f"  Caution — {snote}.")''', '''            if snote and not (cr1 is not None and cr1["basis"] == "R1"):
                out.append(f"  Caution — {snote}.")''')

R('''            out.append("Status: unassessed at the concept level. "
                       + (''', '''            cr1 = cr1_display(con, cid)
            out.append((f"Status: {status} — set by the final contest ruling under the published rule; from concept-level "
                        f"evidence alone it would be {cr1['d31']}. " if cr1 is not None and cr1["basis"] == "R1" else
                        "Status: unassessed at the concept level. ")
                       + (''')

# §2 sentences; I-9: the locked line keeps the replaced sentence; I-13: the R1 line names every route back
R('''        contest_note = (" The open contest below concerns the general claim; how a final ruling would set this status "
                        "has not yet been decided.") if has_contest else ""''', '''        cr1 = cr1_display(con, cid)
        if cr1 is None:
            contest_note = (" The open contest below concerns the general claim; how a final ruling would set this status "
                            "has not yet been decided.") if has_contest else ""
        else:
            promise = bool(len(cr1["open_empirical"]) == 1 and cr1["basis"] != "R1" and not cr1.get("held_definitional")
                           and not cr1.get("open_definitional")                                  # M-4
                           and not any(x["state"] == "counting" for x in cr1["rulings"]))      # J-10, K-12
            contest_note = (" If the contest is finally settled under its pre-registered criteria (90 days after the criteria "
                            "are met, unless an appeal shows a coding error), this concept will show Supported (settled for) or "
                            "Disfavored (settled against), unless later evidence or a coding correction undoes that under the "
                            "published rule.") if promise else ""''')
R('''        if locked:''', '''        if cr1 is not None and cr1["basis"] == "R1":
            ids = cr1["rule"].split(" ", 2)[2].replace(",", ", ")
            out.append(f"What would change it: this status follows the final ruling of {ids}. It returns to the status computed "
                       "from concept-level evidence if a coding correction means the ruling no longer follows from its coding, "
                       "if later evidence meets the other side's pre-registered criteria, if a new empirical contest on the general "
                       "claim is opened, if a contest on the concept's definition dissolves it, or if another contest's final ruling "
                       "goes the other way.")
        elif locked and cr1 is not None and promise:
            out.append("What would change it: under the current concept rules, new concept-level evidence cannot move this "
                       "status. It stays Contested while the strongest evidence both supports and fails to support the claim, "
                       "until the open contest below is finally settled." + contest_note)
        elif locked and cr1 is not None:                     # K-12: CR-1 §2's locked line, without the open-contest clause
            out.append("What would change it: under the current concept rules, new concept-level evidence cannot move this "
                       "status. It stays Contested while the strongest evidence both supports and fails to support the claim.")
        elif locked:''')
# J-15, M-5: on store v0.6 the finding-page note follows the concept's contests open as of the build; on v0.5 the
# v0.6 query runs unchanged
R('''            ct = con.execute("SELECT c.id FROM contests c JOIN depends d ON d.depends_on = c.claim_id "
                             "WHERE d.claim_id = ? AND d.relation = 'instance-of' AND c.status = 'open'", (cid,)).fetchone()''',
  '''            dcs = [x[0] for x in con.execute("SELECT depends_on FROM depends WHERE claim_id = ? AND relation = 'instance-of' "
                                             "ORDER BY depends_on", (cid,))]
            c1s = [cr1_display(con, x) for x in dcs]
            c1 = next((x for x in c1s if x is not None), None)
            if c1 is not None:                           # N-5, P-5: every instance-of link
                opens = []
                for x, d in zip(c1s, dcs):
                    if x is not None:
                        opens += x.get("open_as_of") or []
                    else:                                # a linked concept outside concept_display: its stored status
                        opens += [y[0] for y in con.execute("SELECT id FROM contests WHERE claim_id = ? AND status IN "
                                                            "('open','dormant','provisionally_settled') ORDER BY id", (d,))]
                ct = (opens[0],) if opens else None
            else:
                ct = con.execute("SELECT c.id FROM contests c JOIN depends d ON d.depends_on = c.claim_id "
                             "WHERE d.claim_id = ? AND d.relation = 'instance-of' AND c.status = 'open'", (cid,)).fetchone()''')
open(p, "w", encoding="utf-8").write(s)
print("patched", p)
