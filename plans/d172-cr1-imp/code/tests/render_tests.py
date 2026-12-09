"""CR-1-IMP v1.8 renderer tests (P-5; M-4, M-5; I-7, I-8, I-9, I-16; J-10, J-11, J-15, J-18; K-7, K-10, K-12; L-8, L-9). WORK_DIR must be new or empty. Usage: render_tests.py LIVE_STORE V06_DIR V061_DIR WORK_DIR"""
import difflib, hashlib, json, os, shutil, sqlite3, subprocess, sys
live, v06, v061, work = sys.argv[1:5]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cr1_apply as A, cr1_status as S
fails = []
ok = lambda c, n: c or fails.append(n)
RENDER = '''
import json, sqlite3, sys
sys.path.insert(0, sys.argv[1]); import answer
con = sqlite3.connect("file:" + sys.argv[2] + "?mode=ro", uri=True)
ids = json.loads(sys.argv[3]) if sys.argv[3] != "ALL" else [r[0] for r in con.execute("SELECT id FROM claims ORDER BY id")]
print(json.dumps({c: answer.render(con, c) for c in ids}))
'''
def render(rdir, db, ids="ALL"):
    r = subprocess.run([sys.executable, "-I", "-c", RENDER, rdir, db, ids if ids == "ALL" else json.dumps(ids)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-800:])
    return json.loads(r.stdout)
os.makedirs(work, exist_ok=True)
if os.listdir(work):
    sys.exit("render tests: WORK_DIR must be new or empty (build reports are never written over)")
a = render(v06, live); b = render(v061, live)
ok(a == b, f"identity: v0.6.1 on store v0.5 = v0.6 on v0.5 ({sum(a[k] != b[k] for k in a)} of {len(a)} differ)")
db6 = os.path.join(work, "v06.db")
if os.path.exists(db6): os.remove(db6)
A.upgrade(live, db6); A.apply(db6, "2027-01-01", os.path.join(work, "r.json"))
c = render(v061, db6)
diff = [k for k in a if a[k] != c[k]]
con = sqlite3.connect(db6)
six = sorted(r[0] for r in con.execute("SELECT DISTINCT claim_id FROM contests"))
ok(sorted(diff) == six, f"only the six contested concepts differ ({len(diff)})")
ok(all(con.execute("SELECT status FROM claims WHERE id=?", (k,)).fetchone()[0] == sqlite3.connect(live).execute("SELECT status FROM claims WHERE id=?", (k,)).fetchone()[0] for k in six), "every status unchanged")
NEW_SENT = ("If the contest is finally settled under its pre-registered criteria (90 days after the criteria are met, unless an appeal "
            "shows a coding error), this concept will show Supported (settled for) or Disfavored (settled against), unless later evidence "
            "or a coding correction undoes that under the published rule.")
OLD_SENT = "how a final ruling would set this status has not yet been decided."
LOCKED_NEW = "until the open contest below is finally settled."
changed = {}
for k in six:
    d = [l for l in difflib.ndiff(a[k].split("\n"), c[k].split("\n")) if l[:2] in ("- ", "+ ")]
    changed[k] = d
    ok(OLD_SENT not in c[k] and NEW_SENT in c[k], f"{k}: §2 sentence replaced")
    ok(sum(1 for l in d if l.startswith("+ ")) == 2 and any("Open." in l for l in d), f"{k}: one changed line plus the state line 'Open.'")
locked = [k for k in six if LOCKED_NEW in c[k]]
ok(len(locked) == 4 and all(NEW_SENT in c[k].split(LOCKED_NEW, 1)[1][:len(NEW_SENT) + 2] for k in locked),
   f"four locked pages keep the §2 sentence after the new locked line (I-9): {len(locked)}")
json.dump({k: v for k, v in changed.items()}, open(os.path.join(work, "six_diffs.json"), "w"), indent=1)
# ruled pages: CT-SCA-001 finally settled for (R1), CT-EGO-001 pending against (I-8)
dbr = os.path.join(work, "ruled.db")
shutil.copyfile(db6, dbr)
con = sqlite3.connect(dbr)
def settle(cid, side, final):
    rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id=?", (cid,)).fetchone()[0])
    crit = [x for x in rec["settlement_criteria"] if x["outcome"] == side]
    items = [{"item_id": f"{cid}-{x['id']}", "lineage": f"L-{cid}-{x['id']}",
              "codings": {x["id"]: dict({f: "yes" for f in S.RE.FIELDS}, features_ok="yes", new_data_majority="yes")}} for x in crit]
    ruling = S.RE.rule(rec, {"items": items})["ruling"]
    assert ruling == f"provisionally_settled_{side}", (cid, ruling)
    A._run(con, f"{cid}-J1", cid, "deciding", None, "2027-01-10", items, "judge", ds=sorted(S.deciding_lineages(rec, {"items": items}, side)))
    rec["rulings"] = [{"stage": "provisional", "ruling": ruling, "date": "2027-01-10", "run": f"{cid}-J1"}]
    if final:
        rec["rulings"].append({"stage": "final", "ruling": f"settled_{side}", "date": "2027-04-10", "run": f"{cid}-J1"})
        rec["status"] = "settled"
        con.execute("UPDATE contests SET record_json=?, status='settled', settled_at='2027-04-10', outcome=? WHERE id=?", (json.dumps(rec), side, cid))
    else:
        rec["status"] = "provisionally_settled"
        con.execute("UPDATE contests SET record_json=?, status='provisionally_settled' WHERE id=?", (json.dumps(rec), cid))
settle("CT-SCA-001", "for", True); settle("CT-EGO-001", "against", False)
con.commit(); con.close()
A.apply(dbr, "2027-04-11", os.path.join(work, "r2.json"), os.path.join(work, "r.json"))
con = sqlite3.connect(dbr)
sca = con.execute("SELECT claim_id FROM contests WHERE id='CT-SCA-001'").fetchone()[0]
ego = con.execute("SELECT claim_id FROM contests WHERE id='CT-EGO-001'").fetchone()[0]
d = render(v061, dbr, [sca, ego])
ok("Status: Supported — set by the final contest ruling under the published rule; from concept-level evidence alone it would be" in d[sca],
   "R1 page: the Status line says the ruling sets it (I-8)")
ok("from concept-level evidence only" not in d[sca] and "Caution —" not in d[sca], "R1 page: no false evidence-only line, no D31 caution")
ok("Contest CT-SCA-001 about the general claim" in d[sca] and "Open contest CT-SCA-001" not in d[sca], "settled contest header (I-8)")
ok("Finally settled for on 2027-04-10." in d[sca] and "if another contest's final ruling goes the other way" in d[sca], "R1 lines (I-13)")
ok("if a new empirical contest on the general claim is opened" in d[sca], "R1 line: 'a new empirical contest' (J-15)")
ok("if a contest on the concept's definition dissolves it" in d[sca], "R1 line names a dissolution as a route back (L-9)")
ok("provisional" not in d[ego].lower().split("open contest ct-ego-001", 1)[1], "pending page: no word 'provisional' in the contest block (I-8)")
ok("Settlement pending: the pre-registered criteria were met against on 2027-01-10" in d[ego] and "becomes final on 2027-04-10" in d[ego],
   "pending page: the R2 pending line")
open(os.path.join(work, "ruled_pages.txt"), "w").write(d[sca] + "\n\n=====\n\n" + d[ego])
# J-15: a finding page notes a contest that is provisionally settled (was: only status 'open')
con = sqlite3.connect(dbr)
kid = con.execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='instance-of' ORDER BY claim_id", (ego,)).fetchone()
con.close()
if kid:
    k = render(v061, dbr, [kid[0]])[kid[0]]
    ok("Note: the concept's general claim is under open contest CT-EGO-001" in k, "finding page notes a pending contest (J-15)")
else:
    fails.append("J-15: no instance-of finding for the CT-EGO-001 concept")
# J-10 (N8): superseded by R4 -> no §2 promise, no 'until the open contest' line
con = sqlite3.connect(dbr)
rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id='CT-SCA-001'").fetchone()[0])
opp = [x for x in rec["settlement_criteria"] if x["outcome"] == "against"]
items = [{"item_id": f"W-{x['id']}", "lineage": f"L-W-{x['id']}",
          "codings": {x["id"]: dict({f: "yes" for f in S.RE.FIELDS}, features_ok="yes", new_data_majority="yes")}} for x in opp]
A._run(con, "CT-SCA-001-W1", "CT-SCA-001", "r4_check", "CT-SCA-001-J1", "2027-05-01", items, "watch")
con.commit(); con.close()
A.apply(dbr, "2027-05-02", os.path.join(work, "r3.json"), os.path.join(work, "r2.json"))
sup = render(v061, dbr, [sca])[sca]
con = sqlite3.connect(dbr)
oe = json.loads(con.execute("SELECT lines_json FROM concept_display WHERE claim_id=?", (sca,)).fetchone()[0])["open_empirical"]
con.close()
ok("Evidence after this ruling meets the other side's pre-registered criteria." in sup and "set by the final contest ruling" not in sup,
   "superseded page: the R4 line, and the status no longer set by the ruling")
if not oe:
    ok(NEW_SENT not in sup and LOCKED_NEW not in sup, "superseded page with no open empirical contest: no §2 promise, no locked contest line (J-10)")
else:
    fails.append(f"superseded test set-up: {sca} still has an open empirical contest {oe}")
# J-10: a methodological-only open contest -> no §2 promise
dbm = os.path.join(work, "meth.db")
shutil.copyfile(db6, dbm)
con = sqlite3.connect(dbm)
mid, mcon = con.execute("SELECT id, claim_id FROM contests WHERE claim_id NOT IN (?, ?) ORDER BY id", (sca, ego)).fetchone()
rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id=?", (mid,)).fetchone()[0])
rec["type"] = "methodological"
con.execute("UPDATE contests SET record_json=? WHERE id=?", (json.dumps(rec), mid)); con.commit(); con.close()
A.apply(dbm, "2027-01-02", os.path.join(work, "rm.json"), os.path.join(work, "r.json"))
m = render(v061, dbm, [mcon])[mcon]
ok(NEW_SENT not in m and LOCKED_NEW not in m, f"{mid} methodological only: no §2 promise, no locked contest line (J-10)")
LOCKED_CR1 = ("What would change it: under the current concept rules, new concept-level evidence cannot move this status. "
              "It stays Contested while the strongest evidence both supports and fails to support the claim.")
if mcon in locked:
    ok(LOCKED_CR1 in m and "only a corrected coding" not in m, "K-12: a locked page with no open empirical contest: CR-1 §2's locked line without the open-contest clause")
else:
    fails.append(f"K-12 set-up: {mcon} is not a locked page")
open(os.path.join(work, "j10_pages.txt"), "w").write(sup + "\n\n=====\n\n" + m)

def add_contest(con, src, new_id, **rec_over):
    cols = [r[1] for r in con.execute("PRAGMA table_info(contests)")]
    row = dict(zip(cols, con.execute("SELECT * FROM contests WHERE id=?", (src,)).fetchone()))
    rec = json.loads(row["record_json"]); rec.update(dict(dict(contest_id=new_id, rulings=[], status="open"), **rec_over))
    row.update(id=new_id, record_json=json.dumps(rec), status=rec["status"], settled_at=None, outcome=None,
               type=rec.get("type", row["type"]))
    con.execute(f"INSERT INTO contests ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [row[c] for c in cols])

# K-12: a ruled concept with a new open empirical contest -> no §2 promise (it could prove false)
dbo = os.path.join(work, "ruled_open.db")
shutil.copyfile(dbr, dbo)
con = sqlite3.connect(dbo)
add_contest(con, "CT-EGO-001", "CT-EGO-002")
rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id='CT-EGO-001'").fetchone()[0])
rec["rulings"].append({"stage": "final", "ruling": "settled_against", "date": "2027-04-10", "run": "CT-EGO-001-J1"})
rec["status"] = "settled"
con.execute("UPDATE contests SET record_json=?, status='settled', settled_at='2027-04-10', outcome='against' WHERE id='CT-EGO-001'",
            (json.dumps(rec),))
con.commit(); con.close()
A.apply(dbo, "2027-05-02", os.path.join(work, "ro.json"), os.path.join(work, "r3.json"))
eo = render(v061, dbo, [ego])[ego]
ok("Open contest CT-EGO-002" in eo and "Finally settled against on 2027-04-10." in eo and NEW_SENT not in eo
   and LOCKED_NEW not in eo and LOCKED_CR1 in eo, "K-12: ruled concept plus a new open contest: both listed, no §2 promise, no 'until' line")
# K-7: a settled record whose final is after the build date: "Open contest" header and the pending count
dbp = os.path.join(work, "pending_final.db")
shutil.copyfile(db6, dbp)
con = sqlite3.connect(dbp)
settle("CT-SCA-001", "for", True)
con.commit(); con.close()
A.apply(dbp, "2027-02-01", os.path.join(work, "rp.json"), os.path.join(work, "r.json"))
pf = render(v061, dbp, [sca])[sca]
ok("Open contest CT-SCA-001" in pf and "Rulings: 1 (latest: settlement pending (for))." in pf and "Finally settled" not in pf,
   "K-7: before the final's date the page shows the contest as open and pending")
# K-10: a dissolved definitional contest keeps D31, with its line
dbd = os.path.join(work, "dissolved.db")
shutil.copyfile(dbp, dbd)
con = sqlite3.connect(dbd)
add_contest(con, "CT-SCA-001", "CT-SCA-D01", type="definitional", status="dissolved")
con.commit(); con.close()
A.apply(dbd, "2027-04-11", os.path.join(work, "rd.json"), os.path.join(work, "rp.json"))
dd = render(v061, dbd, [sca])[sca]
ok("Dissolved: the concept is to be split into narrower claims, each assessed on its own." in dd
   and "set by the final contest ruling" not in dd, "K-10: a dissolved definitional contest: its line, and the D31 status shown")
# L-9: two open empirical contests -> no §2 promise, the shortened locked line on a locked page
dbt = os.path.join(work, "two_open.db")
shutil.copyfile(db6, dbt)
con = sqlite3.connect(dbt)
lk = sorted(locked)[0]
lkc = con.execute("SELECT id FROM contests WHERE claim_id=?", (lk,)).fetchone()[0]
add_contest(con, lkc, lkc + "-2")
con.commit(); con.close()
A.apply(dbt, "2027-01-02", os.path.join(work, "rt2.json"), os.path.join(work, "r.json"))
tw = render(v061, dbt, [lk])[lk]
ok(NEW_SENT not in tw and LOCKED_NEW not in tw and LOCKED_CR1 in tw and tw.count("Open contest ") == 2,
   "L-9: two open empirical contests: no §2 promise, the shortened locked line")
# L-8: a methodological record settled with its final after the build date -> "Open contest" header
dbq = os.path.join(work, "meth_pending.db")
shutil.copyfile(db6, dbq)
con = sqlite3.connect(dbq)
rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id=?", (mid,)).fetchone()[0])
rec["type"] = "methodological"
con.execute("UPDATE contests SET record_json=?, type='methodological' WHERE id=?", (json.dumps(rec), mid))
crit = [x for x in rec["settlement_criteria"] if x["outcome"] == "for"]
items = [{"item_id": f"{mid}-{x['id']}", "lineage": f"L-{mid}-{x['id']}",
          "codings": {x["id"]: dict({f: "yes" for f in S.RE.FIELDS}, features_ok="yes", new_data_majority="yes")}} for x in crit]
ruling = S.RE.rule(rec, {"items": items})["ruling"]
A._run(con, f"{mid}-J1", mid, "deciding", None, "2027-01-10", items, "judge", ds=sorted(S.deciding_lineages(rec, {"items": items}, "for")))
rec["rulings"] = [{"stage": "provisional", "ruling": ruling, "date": "2027-01-10", "run": f"{mid}-J1"},
                  {"stage": "final", "ruling": "settled_for", "date": "2027-04-10", "run": f"{mid}-J1"}]
rec["status"] = "settled"
con.execute("UPDATE contests SET record_json=?, status='settled', settled_at='2027-04-10', outcome='for' WHERE id=?", (json.dumps(rec), mid))
con.commit(); con.close()
A.apply(dbq, "2027-02-01", os.path.join(work, "rq.json"), os.path.join(work, "r.json"))
mq = render(v061, dbq, [mcon])[mcon]
ok(f"Open contest {mid}" in mq and "settlement pending (for)" in mq, "L-8: a methodological contest pending as of the build shows 'Open contest'")
# M-5: a finding page notes the concept's contest while it is pending as of the build (store status 'settled')
kid = sqlite3.connect(dbp).execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='instance-of' ORDER BY claim_id", (sca,)).fetchone()
if kid:
    fk = render(v061, dbp, [kid[0]])[kid[0]]
    ok("Note: the concept's general claim is under open contest CT-SCA-001" in fk, "M-5: finding note while the contest is pending as of the build")
else:
    fails.append("M-5 set-up: no instance-of finding for the CT-SCA-001 concept")
# M-4: one open empirical contest beside an open definitional contest -> no §2 promise
dbe = os.path.join(work, "emp_def.db")
shutil.copyfile(db6, dbe)
con = sqlite3.connect(dbe)
egc = con.execute("SELECT id FROM contests WHERE claim_id=?", (ego,)).fetchone()[0]
add_contest(con, egc, egc[:-4] + "-D01", type="definitional")
con.commit(); con.close()
A.apply(dbe, "2027-01-02", os.path.join(work, "re.json"), os.path.join(work, "r.json"))
ed = render(v061, dbe, [ego])[ego]
ok(NEW_SENT not in ed and LOCKED_NEW not in ed, "M-4: an open definitional contest beside the open empirical one: no §2 promise")
# P-5: a finding linked to two concepts, one of them outside concept_display: the note still reads both
dbl = os.path.join(work, "two_links.db")
shutil.copyfile(db6, dbl)
con = sqlite3.connect(dbl)
kid2 = con.execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='instance-of' ORDER BY claim_id", (sca,)).fetchone()[0]
con.execute("INSERT INTO depends VALUES (?, ?, 'instance-of')", (kid2, lk))
j = json.loads(con.execute("SELECT lines_json FROM concept_display WHERE claim_id=?", (lk,)).fetchone()[0])
j["open_as_of"] = []                                                           # the displayed concept: nothing open
con.execute("UPDATE concept_display SET lines_json=? WHERE claim_id=?", (json.dumps(j), lk))
con.execute("DELETE FROM concept_display WHERE claim_id=?", (sca,))
con.commit(); con.close()
nl = render(v061, dbl, [kid2])[kid2]
ok("Note: the concept's general claim is under open contest CT-SCA-001" in nl, "P-5: a linked concept outside concept_display is read by its stored status")
open(os.path.join(work, "l_pages.txt"), "w").write(tw + "\n\n=====\n\n" + mq)
open(os.path.join(work, "k_pages.txt"), "w").write(eo + "\n\n=====\n\n" + pf + "\n\n=====\n\n" + dd)
print(f"render tests: {'PASS' if not fails else 'FAIL'} ({len(fails)} failures) {fails}")
sys.exit(1 if fails else 0)
