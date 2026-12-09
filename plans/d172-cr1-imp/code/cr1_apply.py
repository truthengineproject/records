#!/usr/bin/env python3
"""CR-1 (D159) §3: apply the ruled-status rule to a store. Version 1.5, 2026-12-08, Architect. DRAFT until its D-row.
v1.1 = v1.0 plus the fresh check records-audit/cr1-imp-check.md (I-1, I-6, I-10, I-12, I-14, I-16).
v1.2 = v1.1 plus the re-check records-audit/cr1-imp-recheck.md (J-4, J-7, J-8, J-9, J-14, J-17).
v1.3 = v1.2 plus the second re-check records-audit/cr1-imp-recheck2.md (K-4, K-5, K-6, K-9, K-13).
v1.4 = v1.3 plus the third re-check records-audit/cr1-imp-recheck3.md (L-1 store order, L-6, L-10).
v1.5 = v1.4 plus the fourth re-check records-audit/cr1-imp-recheck4.md (M-2 first-counted order, M-6, M-7).

Store additions (SA-3, with this change; `upgrade` adds them to a COPY, never in place):
  concept_d31(claim_id PK, d31_status, d31_cause, d31_cause_rule, d31_changed_at, d31_after_build)
        -- the D31 status. From switch-on, the concept pipeline writes a concept's D31 status ONLY here, through
           `set-d31` (with its cause), and never writes claims.status or history for concepts (CR-1 §3, I-1).
           `apply` then writes claims.status (the displayed status) and the one history row. A concept entered after
           the upgrade gets its row from its first `set-d31` (K-5); `apply` refuses a concept in scope with no row.
           d31_after_build = the cr1_builds seq current when set-d31 ran: a D31 cause is current only if it was set
           after the last build (K-4; the same day is allowed).
  contest_runs(run_id PK, contest_id, kind, for_run, run_date, trigger, route_a_ref, route_a_result,
               codings_json, codings_sha256, deciding_studies_json, pooled_new_majority_json, extras_sha256, recorded_by)
        -- Judge runs: deciding, deciding_corrected (R3, route A only), r4_check (R4: watch or route A);
           append-only, no replace; codings and extras hashes checked at every apply. Replayed in a fixed order: by
           the build at which each run first counted (cr1_run_seen), then by recorded order (rowid); the run date
           decides only whether a run counts yet at a build (L-1, M-2, the lead's answers)
  cr1_run_seen(run_id PK, build_seq)
        -- append-only: the build at which each run first counted, written in the build's transaction (M-2)
  concept_display(claim_id PK, displayed, basis, rule, lines_json)
        -- derived, rewritten by `apply` at each build; read by the renderer; lines_json also keeps d31, the
           open empirical and held definitional contests, and each contest's rulings count as of the build
  cr1_builds(seq PK, build_date, report_sha256, prev_report_sha256)
        -- append-only log of builds, written in the same transaction (J-8): no back-dated build; the report chain
           is checked against it. The report is written to REPORT.tmp, the build committed, then the file renamed
           (K-9); REPORT and REPORT.tmp must not exist, REPORT must differ from PREV, and PREV may not be a .tmp file.
           If the rename fails after the commit, REPORT.tmp is kept and the operator renames it by hand (L-6); a
           REPORT.tmp left by a build that did not commit is to be deleted, and apply says which it is (M-6).

  cr1_apply.py upgrade SRC_STORE NEW_STORE
  cr1_apply.py set-d31 STORE CLAIM_ID STATUS --cause CAUSE --cause-rule RULE --date YYYY-MM-DD
  cr1_apply.py apply STORE --date YYYY-MM-DD REPORT.json [--prev-report PREV.json]   (PREV required once a build exists)
  cr1_apply.py selftest STORE                       (works on a temporary copy)
No clock is read: the date is given. Scope (R6, I-12): concept claims only, never profile 'mathematics'; a concept
that has exited after a split (exit_date) is still processed, so its page keeps the D31 status and the split line.
"""
import hashlib, json, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cr1_status as S  # noqa: E402

VERSION = "1.5"
CAUSES = ("intake", "evidence", "contest", "rebuild", "correction", "amendment")          # SA-1 history causes
STATUSES = ("Robust", "Supported", "Commonly held", "Contested", "Disfavored", "Disfavored (correction only)", "Pending", "Unassessed")
DDL = """
CREATE TABLE concept_d31 (claim_id TEXT PRIMARY KEY REFERENCES claims(id), d31_status TEXT NOT NULL,
  d31_cause TEXT, d31_cause_rule TEXT, d31_changed_at TEXT, d31_after_build INTEGER);
CREATE TABLE contest_runs (
  run_id TEXT PRIMARY KEY, contest_id TEXT NOT NULL REFERENCES contests(id),
  kind TEXT NOT NULL CHECK (kind IN ('deciding','deciding_corrected','r4_check')),
  for_run TEXT CHECK ((kind = 'deciding') = (for_run IS NULL)),
  run_date TEXT NOT NULL CHECK (run_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
  trigger TEXT NOT NULL CHECK (trigger IN ('judge','watch','route_a')),
  route_a_ref TEXT, route_a_result TEXT CHECK (route_a_result IN ('corrected','unresolved','no_change')),
  codings_json TEXT NOT NULL, codings_sha256 TEXT NOT NULL CHECK (length(codings_sha256) = 64),
  deciding_studies_json TEXT, pooled_new_majority_json TEXT,
  extras_sha256 TEXT NOT NULL CHECK (length(extras_sha256) = 64),   -- sha256 of deciding_studies_json || '|' || pnm json (J-4)
  recorded_by TEXT NOT NULL,
  CHECK ((kind = 'deciding') = (trigger = 'judge')),
  CHECK ((trigger = 'route_a') = (route_a_ref IS NOT NULL)),
  CHECK ((route_a_ref IS NULL) = (route_a_result IS NULL)),
  CHECK (kind <> 'deciding_corrected' OR trigger = 'route_a'));
CREATE TRIGGER contest_runs_no_update BEFORE UPDATE ON contest_runs BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER contest_runs_no_delete BEFORE DELETE ON contest_runs BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER contest_runs_no_replace BEFORE INSERT ON contest_runs
  WHEN EXISTS (SELECT 1 FROM contest_runs x WHERE x.run_id = NEW.run_id) BEGIN SELECT RAISE(ABORT,'no replace'); END;
CREATE TRIGGER contest_runs_for_run BEFORE INSERT ON contest_runs
  WHEN NEW.for_run IS NOT NULL AND NOT EXISTS (SELECT 1 FROM contest_runs x WHERE x.run_id = NEW.for_run AND x.kind = 'deciding'
                                              AND x.contest_id = NEW.contest_id)
  BEGIN SELECT RAISE(ABORT,'for_run must name a deciding run of the same contest'); END;
CREATE TABLE concept_display (claim_id TEXT PRIMARY KEY REFERENCES claims(id), displayed TEXT NOT NULL,
  basis TEXT NOT NULL CHECK (basis IN ('R1','R2')), rule TEXT, lines_json TEXT NOT NULL);
CREATE TABLE cr1_run_seen (run_id TEXT PRIMARY KEY REFERENCES contest_runs(run_id), build_seq INTEGER NOT NULL);
CREATE TRIGGER cr1_run_seen_no_update BEFORE UPDATE ON cr1_run_seen BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER cr1_run_seen_no_delete BEFORE DELETE ON cr1_run_seen BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TABLE cr1_builds (seq INTEGER PRIMARY KEY, build_date TEXT NOT NULL, report_sha256 TEXT NOT NULL,
  prev_report_sha256 TEXT);
CREATE TRIGGER cr1_builds_no_update BEFORE UPDATE ON cr1_builds BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER cr1_builds_no_delete BEFORE DELETE ON cr1_builds BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER cr1_builds_in_order BEFORE INSERT ON cr1_builds
  WHEN EXISTS (SELECT 1 FROM cr1_builds b WHERE b.build_date > NEW.build_date) BEGIN SELECT RAISE(ABORT,'back-dated build'); END;
"""


def extras_sha(ds_json, pnm_json):
    return hashlib.sha256(((ds_json or "") + "|" + (pnm_json or "")).encode()).hexdigest()
SCOPE = "c.claim_type='concept' AND COALESCE(c.profile,'') <> 'mathematics'"


def upgrade(src, dst):
    if os.path.exists(dst):
        raise SystemExit("upgrade: target exists; never written over")
    shutil.copyfile(src, dst)
    c = sqlite3.connect(dst)
    c.executescript(DDL)
    c.execute(f"INSERT INTO concept_d31 (claim_id, d31_status) SELECT c.id, c.status FROM claims c WHERE {SCOPE} ORDER BY c.id")
    c.execute("UPDATE store_meta SET value = value || ' + CR-1 (SA-3)' WHERE key='amendment'")
    c.commit(); c.close()


def set_d31(store, cid, status, cause, cause_rule, date):
    """The concept pipeline's only write for a concept from switch-on (I-1): its D31 status and the cause it would
    have written as history. `apply` writes the history row if the displayed status changes."""
    import datetime
    if status not in STATUSES or cause not in CAUSES or not cause_rule:                    # J-17
        raise SystemExit("set-d31: a known status, a SA-1 cause and a cause rule are required")
    datetime.date.fromisoformat(date)
    con = sqlite3.connect(store)
    try:
        with con:
            con.execute("BEGIN IMMEDIATE")                                  # the build count and the write, together
            if con.execute(f"SELECT 1 FROM claims c WHERE c.id=? AND {SCOPE}", (cid,)).fetchone() is None:
                raise SystemExit(f"set-d31: {cid} is not a concept in scope")
            seq = con.execute("SELECT COALESCE(MAX(seq), 0) FROM cr1_builds").fetchone()[0]
            con.execute("INSERT INTO concept_d31 (claim_id, d31_status, d31_cause, d31_cause_rule, d31_changed_at, d31_after_build) "
                        "VALUES (?,?,?,?,?,?) ON CONFLICT(claim_id) DO UPDATE SET d31_status=excluded.d31_status, "
                        "d31_cause=excluded.d31_cause, d31_cause_rule=excluded.d31_cause_rule, "
                        "d31_changed_at=excluded.d31_changed_at, d31_after_build=excluded.d31_after_build",
                        (cid, status, cause, cause_rule, date, seq))                     # K-5: insert for a new concept
    finally:
        con.close()


def _contests(con, concept_id):
    out = []
    for cid, rj, cst, sat, outc in con.execute("SELECT id, record_json, status, settled_at, outcome FROM contests "
                                               "WHERE claim_id=? ORDER BY id", (concept_id,)):
        rec = json.loads(rj)
        runs = {}
        for seq, rid, kind, for_run, d, trig, rar, rares, cj, csha, ds, pm, xsha, seen in con.execute(
                "SELECT r.rowid, r.run_id, kind, for_run, run_date, trigger, route_a_ref, route_a_result, codings_json, codings_sha256, "
                "deciding_studies_json, pooled_new_majority_json, extras_sha256, s.build_seq FROM contest_runs r "
                "LEFT JOIN cr1_run_seen s ON s.run_id = r.run_id WHERE contest_id=? ORDER BY r.rowid", (cid,)):
            if hashlib.sha256(cj.encode()).hexdigest() != csha or extras_sha(ds, pm) != xsha:
                raise SystemExit(f"contest_runs {rid}: codings or extras hash does not match")
            runs[rid] = {"kind": kind, "for_run": for_run, "date": d, "seq": seq, "seen": seen, "trigger": trig, "route_a_ref": rar,
                         "route_a_result": rares, "codings": json.loads(cj), "codings_sha256": csha,
                         "extras_sha256": xsha,
                         "deciding_studies": json.loads(ds) if ds else [], "pooled_new_majority": json.loads(pm) if pm else {}}
        split = None
        if rec.get("type") == "definitional":
            ex = con.execute("SELECT exit_date FROM claims WHERE id=?", (concept_id,)).fetchone()[0]
            if ex:   # reading: the split procedure links each narrower claim to the original with relation 'split-from'
                split = [r[0] for r in con.execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='split-from' "
                                                   "ORDER BY claim_id", (concept_id,))]
                for n in split:                                    # J-16, K-6: CR-1 R2, each narrower claim entered as Unassessed
                    first = con.execute("SELECT old_value FROM history WHERE claim_id=? AND field='status' ORDER BY id LIMIT 1",
                                        (n,)).fetchone()          # the store's intake rows: old_value = the entry status
                    entered = first[0] if first else con.execute("SELECT status FROM claims WHERE id=?", (n,)).fetchone()[0]
                    if entered != "Unassessed":
                        raise SystemExit(f"{concept_id}: narrower claim {n} was not entered as Unassessed (CR-1 R2)")
        out.append({"record": rec, "runs": runs, "columns": {"status": cst, "settled_at": sat, "outcome": outc},
                    "split_into": split})
    return out


def _prev(con, concept_id):
    r = con.execute("SELECT displayed, basis, rule, lines_json FROM concept_display WHERE claim_id=?", (concept_id,)).fetchone()
    if not r:
        return None
    j = json.loads(r[3])
    return {"displayed": r[0], "basis": r[1], "rule": r[2], "rulings": j["rulings"],
            "open_empirical": j["open_empirical"], "held_definitional": j.get("held_definitional", []), "d31": j.get("d31")}


def _canon(x):
    return json.loads(json.dumps(x))     # tuples -> lists, as stored


def apply(store, date, report_path, prev_report=None):
    """One build step: displayed status for every concept in scope; history rows only on a displayed change; report.
    The build is logged in cr1_builds (J-8); the report is written to a temporary file, the build committed, then the
    file renamed into place (K-9)."""
    import datetime
    S.check_engine()                                                   # I-14: refuse an unpinned or changed engine
    datetime.date.fromisoformat(date)
    if os.path.exists(report_path + ".tmp") and not os.path.exists(report_path):         # M-6: say which it is
        c0 = sqlite3.connect(store)
        lr = c0.execute("SELECT report_sha256 FROM cr1_builds ORDER BY seq DESC LIMIT 1").fetchone()
        c0.close()
        body = open(report_path + ".tmp", "rb").read()
        if lr and hashlib.sha256(body).hexdigest() == lr[0]:
            raise SystemExit(f"apply: {report_path}.tmp is the committed last build's report: rename it to {report_path} first")
        raise SystemExit(f"apply: {report_path}.tmp is from a build that did not commit: delete it, then build again")
    if os.path.exists(report_path) or os.path.exists(report_path + ".tmp") or report_path.endswith(".tmp") or \
            (prev_report and (os.path.abspath(prev_report) == os.path.abspath(report_path) or prev_report.endswith(".tmp"))):
        raise SystemExit("apply: the report path (or its .tmp) exists, or is the previous report, or a .tmp file is named; "
                         "never written over (K-9, L-6). After a failed rename, rename REPORT.tmp to REPORT first.")
    con = sqlite3.connect(store)
    last = con.execute("SELECT seq, build_date, report_sha256 FROM cr1_builds ORDER BY seq DESC LIMIT 1").fetchone()
    if last is not None:
        last_seq, last = last[0], last[1:]
        if date < last[0]:
            raise SystemExit(f"apply: back-dated build ({date} is before the last build, {last[0]})")
        if not prev_report:
            raise SystemExit("apply: --prev-report is required once a build exists")
    prev_sha = hashlib.sha256(open(prev_report, "rb").read()).hexdigest() if prev_report else None
    if last is not None and prev_sha != last[1]:
        raise SystemExit("apply: --prev-report is not the last build's report")
    if last is None and prev_report:
        raise SystemExit("apply: no earlier build; no previous report")
    last_seq = last_seq if last is not None else 0
    rep = {"cr1_apply": VERSION, "cr1_status": S.VERSION, "date": date, "ruling_engine_sha256": S.engine_sha(),
           "prev_report_sha256": prev_sha, "concepts": [], "history_rows": 0, "d31_changes": 0, "supersession_changes": 0,
           "refused_runs": []}
    try:
        con.execute("BEGIN")
        rows = con.execute(f"SELECT c.id, c.status, d.d31_status, d.d31_cause, d.d31_cause_rule, d.d31_changed_at, "
                           f"d.d31_after_build, d.claim_id FROM claims c LEFT JOIN concept_d31 d ON d.claim_id=c.id "
                           f"WHERE {SCOPE} ORDER BY c.id").fetchall()
        missing = [r[0] for r in rows if r[7] is None]
        if missing:                                                      # K-5: never skip a concept silently
            raise SystemExit(f"apply: concepts in scope with no D31 row (run set-d31 first): {', '.join(missing)}")
        for cid, status, d31, dcause, drule, dchanged, dafter, _ in rows:
            contests = _contests(con, cid)
            try:
                new = S.ruled_status(d31, contests, date)
            except ValueError as e:
                raise SystemExit(f"{cid}: {e}")
            new = _canon(new)
            p = _prev(con, cid)
            prev = p or {"displayed": status, "basis": "R2", "rule": None, "rulings": [], "open_empirical": [], "d31": status}
            if p is not None and status != p["displayed"]:
                raise SystemExit(f"{cid}: claims.status was written outside apply ({status} vs {p['displayed']})")   # J-9
            row = None
            if new["displayed"] != status:
                cause = S.history_cause(prev, new)
                if cause is None:                                      # D31's own change, no ruling involved (R5, I-1, J-9)
                    fresh = (dchanged is not None and dafter == last_seq and dchanged <= date
                             and (last is None or dchanged >= last[0]))                    # K-4: same day allowed
                    if (new["basis"] != "R2" or new["displayed"] != d31 or dcause is None or prev.get("d31") == d31 or not fresh):
                        raise SystemExit(f"{cid}: displayed status changed with no CR-1 cause and no current D31 cause")
                    cause = (dcause, drule)
                con.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                            "VALUES (?,?,?,?,?,?,?,?,?,1)", (cid, "status", status, new["displayed"], f"cr1_apply {VERSION}",
                                                              json.dumps({"basis": new["basis"], "d31": d31}), date + "T00:00:00+00:00",
                                                              cause[0], cause[1]))
                con.execute("UPDATE claims SET status=? WHERE id=?", (new["displayed"], cid))
                rep["history_rows"] += 1
                row = {"old": status, "new": new["displayed"], "cause": cause[0], "cause_rule": cause[1]}
            con.execute("INSERT OR REPLACE INTO concept_display VALUES (?,?,?,?,?)",
                        (cid, new["displayed"], new["basis"], new["rule"],
                         json.dumps({"lines": new["lines"], "rulings": new["rulings"], "open_empirical": new["open_empirical"],
                                     "held_definitional": new["held_definitional"], "counts": new["counts"],
                                     "open_as_of": new["open_as_of"], "open_definitional": new["open_definitional"], "d31": d31},
                                    sort_keys=True)))
            pr = {q["contest_id"]: q for q in prev.get("rulings", [])}
            sup = [{"contest_id": s["contest_id"], "state": s["state"], "reasons": s["reasons"],
                    "state_prev": (pr.get(s["contest_id"]) or {}).get("state"),
                    "reasons_prev": (pr.get(s["contest_id"]) or {}).get("reasons"),
                    "refused_runs": s.get("refused_runs", [])} for s in new["rulings"]]
            rep["supersession_changes"] += sum(1 for s in sup if s["state"] != s["state_prev"] or s["reasons"] != s["reasons_prev"])  # J-14
            for s in sup:
                rep["refused_runs"] += [dict(x, contest_id=s["contest_id"]) for x in s["refused_runs"]]
            if prev.get("d31") != d31:
                rep["d31_changes"] += 1
            rep["concepts"].append({"claim_id": cid, "d31_prev": prev.get("d31"), "d31": d31, "displayed_prev": status,
                                    "displayed": new["displayed"], "basis": new["basis"], "rule": new["rule"],
                                    "history_row": row, "supersession": sup,
                                    "runs": {rid: {"codings_sha256": r["codings_sha256"], "extras_sha256": r["extras_sha256"]}
                                             for c in contests for rid, r in c["runs"].items()}})
        body = (json.dumps(rep, indent=1, sort_keys=True) + "\n").encode()
        tmp = report_path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(body); f.flush(); os.fsync(f.fileno())
        con.execute("INSERT INTO cr1_run_seen (run_id, build_seq) SELECT run_id, ? FROM contest_runs WHERE run_date <= ? "
                    "AND run_id NOT IN (SELECT run_id FROM cr1_run_seen)", (last_seq + 1, date))      # M-2
        con.execute("INSERT INTO cr1_builds (seq, build_date, report_sha256, prev_report_sha256) VALUES (?,?,?,?)",
                    (last_seq + 1, date, hashlib.sha256(body).hexdigest(), prev_sha))
        con.execute("COMMIT")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        if os.path.exists(report_path + ".tmp"):
            os.remove(report_path + ".tmp")                                # not committed: no report
        raise
    finally:
        con.close()
    try:                                                                  # committed: the report must survive (L-6)
        os.replace(report_path + ".tmp", report_path)
    except BaseException as e:
        raise SystemExit(f"apply: the build is committed but the report was not renamed ({e!r}). "
                         f"Rename {report_path}.tmp to {report_path} by hand; it is the report of record.")
    return rep


# ------------------------------------------------------------------ self-test (on a copy of the live store)
def _run(con, rid, contest, kind, for_run, date, items, trigger, ds=None, pnm=None, ra=None):
    cj = json.dumps({"items": items}, sort_keys=True)
    dsj, pmj = (json.dumps(ds) if ds is not None else None), (json.dumps(pnm) if pnm else None)
    con.execute("INSERT INTO contest_runs (run_id, contest_id, kind, for_run, run_date, trigger, route_a_ref, route_a_result, "
                "codings_json, codings_sha256, deciding_studies_json, pooled_new_majority_json, extras_sha256, recorded_by) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rid, contest, kind, for_run, date, trigger, ra and ra[0], ra and ra[1], cj, hashlib.sha256(cj.encode()).hexdigest(),
                 dsj, pmj, extras_sha(dsj, pmj), "selftest"))


def selftest(store):
    tmp = tempfile.mkdtemp(prefix="cr1apply-")
    db = os.path.join(tmp, "s.db")
    upgrade(store, db)
    fails = []
    ok = lambda c, n: c or fails.append(n)
    chain = []                                                    # J-8: every build after the first names the last report

    def R(name, date="2027-01-01", store=None, prev="auto"):
        target = store or db
        last = chain[-1] if (chain and target == db) else None
        rp = os.path.join(tmp, name + ".json")
        out = apply(target, date, rp, last if prev == "auto" else prev)
        if target == db:
            chain.append(rp)
        return out
    con = sqlite3.connect(db)
    before = {r[0]: r[1] for r in con.execute("SELECT id, status FROM claims")}
    n_concepts = con.execute(f"SELECT count(*) FROM claims c WHERE {SCOPE}").fetchone()[0]
    con.close()
    r1 = R("r1")
    con = sqlite3.connect(db)
    ok(r1["history_rows"] == 0 and {r[0]: r[1] for r in con.execute("SELECT id, status FROM claims")} == before,
       "no rulings: every status unchanged, no history row")
    ok(len(r1["concepts"]) == n_concepts and sum(1 for x in r1["concepts"] if x["runs"] == {} and
       con.execute("SELECT 1 FROM contests WHERE claim_id=?", (x["claim_id"],)).fetchone()) == 6, "report covers every concept (I-6)")
    ok(all(x["basis"] == "R2" for x in r1["concepts"]), "no rulings: D31 everywhere")
    six = [x for x in r1["concepts"] if con.execute("SELECT 1 FROM contests WHERE claim_id=?", (x["claim_id"],)).fetchone()]
    ok(all(json.loads(con.execute("SELECT lines_json FROM concept_display WHERE claim_id=?", (x["claim_id"],)).fetchone()[0])["lines"]
           == [f"{con.execute('SELECT id FROM contests WHERE claim_id=?', (x['claim_id'],)).fetchone()[0]}: Open."] for x in six),
       "each open contest is listed (I-7)")
    gaps = [r[0] for r in con.execute("SELECT claim_id FROM history_gaps")]
    ok(not any(con.execute("SELECT claim_type FROM claims WHERE id=?", (g,)).fetchone()[0] == "concept" for g in gaps),
       "history gaps: none is a concept, so CR-1 §3's gap test is not applicable (I-16)")
    con.close()
    try:
        R("r2x", date="2027-01-02", prev=None); ok(False, "a build without --prev-report after the first is refused (J-8)")
    except SystemExit:
        pass
    try:
        R("r2y", date="2027-01-02", prev=os.path.join(tmp, "r1.json") + ".nope"); ok(False, "a wrong previous report is refused")
    except (SystemExit, OSError):
        pass
    r2 = R("r2", date="2027-01-02")
    ok(r2["history_rows"] == 0 and r2["prev_report_sha256"] == hashlib.sha256(open(os.path.join(tmp, "r1.json"), "rb").read()).hexdigest(),
       "rebuild with nothing changed: no row; report chained (I-6)")

    # a D31 change after switch-on, no ruling involved: one row with D31's own cause (I-1)
    con = sqlite3.connect(db)
    plain = con.execute(f"SELECT c.id, c.status FROM claims c WHERE {SCOPE} AND c.status='Robust' AND NOT EXISTS "
                        "(SELECT 1 FROM contests t WHERE t.claim_id=c.id) ORDER BY c.id").fetchone()
    con.close()
    set_d31(db, plain[0], "Supported", "evidence", "D31 pass 2027-01", "2027-01-03")
    r3 = R("r3", date="2027-01-03")
    con = sqlite3.connect(db)
    h = con.execute("SELECT cause, cause_rule, old_value, new_value FROM history WHERE claim_id=? ORDER BY id DESC LIMIT 1", (plain[0],)).fetchone()
    e = [x for x in r3["concepts"] if x["claim_id"] == plain[0]][0]
    ok(h == ("evidence", "D31 pass 2027-01", "Robust", "Supported") and r3["history_rows"] == 1 and r3["d31_changes"] == 1
       and e["d31_prev"] == "Robust" and e["d31"] == "Supported", "D31 change after switch-on: one row, D31's cause; logged (I-1, I-6)")
    con.execute("UPDATE concept_d31 SET d31_status='Disfavored', d31_cause=NULL WHERE claim_id=?", (plain[0],)); con.commit(); con.close()
    try:
        R("r3b", date="2027-01-04"); ok(False, "a D31 change without a recorded cause is refused")
    except SystemExit:
        pass
    set_d31(db, plain[0], "Disfavored", "evidence", "D31 pass 2027-01", "2027-01-02")
    try:
        R("r3c", date="2027-01-04"); ok(False, "a D31 cause dated before the last build is refused (J-9)")
    except SystemExit:
        pass
    set_d31(db, plain[0], "Supported", "evidence", "D31 pass 2027-01", "2027-01-04")
    for bad in (("Nonsense", "evidence", "x", "2027-01-04"), ("Supported", "whim", "x", "2027-01-04"),
                ("Supported", "evidence", None, "2027-01-04"), ("Supported", "evidence", "x", "04/01/2027")):
        try:
            set_d31(db, plain[0], *bad); ok(False, f"set-d31 refuses {bad} (J-17)")
        except (SystemExit, ValueError):
            pass

    # a ruling and new evidence in one build: settle CT-EGO-001 for, with its deciding run; a D31 change at once
    con = sqlite3.connect(db)
    rec_id, concept = "CT-EGO-001", con.execute("SELECT claim_id FROM contests WHERE id='CT-EGO-001'").fetchone()[0]
    rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id=?", (rec_id,)).fetchone()[0])
    kf = [c for c in rec["settlement_criteria"] if c["outcome"] == "for"][0]
    item = {"item_id": "A", "lineage": "L-A", "codings": {kf["id"]: dict({f: "yes" for f in S.RE.FIELDS}, features_ok="yes")}}
    _run(con, f"{rec_id}-J1", rec_id, "deciding", None, "2027-01-10", [item], "judge", ds=["L-A"])
    try:
        con.execute(f"INSERT OR REPLACE INTO contest_runs SELECT * FROM contest_runs WHERE run_id='{rec_id}-J1'")
        ok(False, "contest_runs refuses INSERT OR REPLACE")
    except sqlite3.DatabaseError:
        pass
    try:
        _run(con, "BAD", rec_id, "deciding_corrected", f"{rec_id}-J1", "2027-02-01", [item], "watch")
        ok(False, "a corrected run must come from route A")
    except sqlite3.DatabaseError:
        pass
    rec["status"] = "settled"
    rec["rulings"] = [{"stage": "provisional", "ruling": "provisionally_settled_for", "date": "2027-01-10", "run": f"{rec_id}-J1"},
                      {"stage": "final", "ruling": "settled_for", "date": "2027-04-10", "run": f"{rec_id}-J1"}]
    con.execute("UPDATE contests SET record_json=?, status='settled', settled_at='2027-04-10', outcome='for' WHERE id=?",
                (json.dumps(rec), rec_id))
    con.execute("UPDATE concept_d31 SET d31_status='Disfavored', d31_cause='evidence', d31_cause_rule='D31 pass' WHERE claim_id=?", (concept,))
    con.commit(); con.close()
    r4 = R("r4", date="2027-04-11")
    con = sqlite3.connect(db)
    st = con.execute("SELECT status FROM claims WHERE id=?", (concept,)).fetchone()[0]
    h = con.execute("SELECT cause, cause_rule, new_value FROM history WHERE claim_id=? ORDER BY id DESC LIMIT 1", (concept,)).fetchone()
    ok(st == "Supported" and h == ("contest", "CR-1 R1 CT-EGO-001", "Supported") and r4["history_rows"] == 1,
       "ruling and new evidence in one build: Supported, one 'contest' row")
    lines = json.loads(con.execute("SELECT lines_json FROM concept_display WHERE claim_id=?", (concept,)).fetchone()[0])
    ok(lines["d31"] == "Disfavored" and "CT-EGO-001: Finally settled for on 2027-04-10." in lines["lines"], "display keeps d31 and the ruling line")
    # R4 by a watch run: back to D31 with cause evidence; supersession change in the report
    kx = [c for c in rec["settlement_criteria"] if c["outcome"] == "against"]
    items = []
    for i, c in enumerate(kx):
        items.append({"item_id": f"B{i}", "lineage": f"L-B{i}", "codings": {c["id"]: dict({f: "yes" for f in S.RE.FIELDS}, features_ok="yes")}})
    _run(con, f"{rec_id}-W1", rec_id, "r4_check", f"{rec_id}-J1", "2027-05-01", items, "watch")
    con.commit(); con.close()
    shutil.copy(db, os.path.join(tmp, "r6.db"))                    # J-8: r6 (an earlier build date) runs on its own copy
    r5 = R("r5", date="2027-05-02")
    con = sqlite3.connect(db)
    h = con.execute("SELECT cause, cause_rule, new_value FROM history WHERE claim_id=? ORDER BY id DESC LIMIT 1", (concept,)).fetchone()
    e = [x for x in r5["concepts"] if x["claim_id"] == concept][0]
    ok(h == ("evidence", "CR-1 R4 CT-EGO-001", "Disfavored") and r5["supersession_changes"] == 1
       and e["supersession"][0]["state_prev"] == "counting" and e["supersession"][0]["state"] == "superseded",
       "R4 by a watch run: back to D31 with cause evidence; supersession change recorded (I-6)")
    # dates: a run dated after the build date does not count yet (I-10)
    con.close()
    try:
        R("r6x", date="2027-04-30"); ok(False, "a back-dated build is refused (J-8)")
    except SystemExit:
        pass
    r6db = os.path.join(tmp, "r6.db")
    R("r6", date="2027-04-30", store=r6db, prev=os.path.join(tmp, "r4.json"))
    c6 = sqlite3.connect(r6db)
    ok(c6.execute("SELECT status FROM claims WHERE id=?", (concept,)).fetchone()[0] == "Supported", "a run after the build date is ignored")
    c6.close()
    # J-9: claims.status written outside apply is refused
    con = sqlite3.connect(db)
    old = con.execute("SELECT status FROM claims WHERE id=?", (plain[0],)).fetchone()[0]
    con.execute("UPDATE claims SET status='Pending' WHERE id=?", (plain[0],)); con.commit(); con.close()
    try:
        R("r6y", date="2027-05-02"); ok(False, "claims.status drift is refused (J-9)")
    except SystemExit:
        pass
    con = sqlite3.connect(db)
    con.execute("UPDATE claims SET status=? WHERE id=?", (old, plain[0])); con.commit()
    ok([r[0] for r in con.execute("SELECT build_date FROM cr1_builds ORDER BY seq")] ==
       ["2027-01-01", "2027-01-02", "2027-01-03", "2027-04-11", "2027-05-02"], "cr1_builds logs each committed build only (J-8)")
    try:
        con.execute("DELETE FROM cr1_builds"); ok(False, "cr1_builds is append-only")
    except sqlite3.DatabaseError:
        con.rollback()
    # store columns must agree with the record (I-10)
    con.execute("UPDATE contests SET outcome='against' WHERE id=?", (rec_id,)); con.commit(); con.close()
    try:
        R("r7", date="2027-05-03"); ok(False, "contest columns disagreeing with the record are refused")
    except SystemExit:
        pass
    # R6: a mathematics concept is out of scope
    con = sqlite3.connect(db)
    con.execute("UPDATE contests SET outcome='for' WHERE id=?", (rec_id,))
    con.execute("UPDATE claims SET profile='mathematics' WHERE id=?", (plain[0],)); con.commit(); con.close()
    r8 = R("r8", date="2027-05-03")
    ok(not any(x["claim_id"] == plain[0] for x in r8["concepts"]), "R6: a mathematics concept is out of scope (I-12)")

    # ---- v1.3: the second re-check (K-4, K-5, K-6, K-7, K-9, K-13)
    con = sqlite3.connect(db)
    plain2 = con.execute(f"SELECT c.id FROM claims c WHERE {SCOPE} AND c.status='Robust' AND c.id<>? AND NOT EXISTS "
                         "(SELECT 1 FROM contests t WHERE t.claim_id=c.id) ORDER BY c.id", (plain[0],)).fetchone()[0]
    con.close()
    set_d31(db, plain2, "Supported", "evidence", "D31 pass 2027-05-03", "2027-05-03")
    k4 = R("k4", date="2027-05-03")
    ok(k4["history_rows"] == 1 and [x for x in k4["concepts"] if x["claim_id"] == plain2][0]["history_row"]["cause"] == "evidence",
       "K-4 A1: a D31 change dated the day of the last build is current, and accepted")
    con = sqlite3.connect(db)
    cols = [r[1] for r in con.execute("PRAGMA table_info(claims)")]
    base = dict(zip(cols, con.execute("SELECT * FROM claims WHERE id=?", (plain2,)).fetchone()))

    def new_concept(cid, status="Unassessed"):
        row = dict(base, id=cid, status=status, exit_date=None, claim_hash=hashlib.sha256(cid.encode()).hexdigest())
        con.execute(f"INSERT INTO claims ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [row[c] for c in cols])
    new_concept("CON-k5new")
    con.commit(); con.close()
    try:
        R("k5x", date="2027-05-04"); ok(False, "K-5: a concept in scope with no D31 row stops the build, never skipped")
    except SystemExit:
        pass
    set_d31(db, "CON-k5new", "Unassessed", "intake", "intake 2027-05-04", "2027-05-04")
    k5 = R("k5", date="2027-05-04")
    ok(any(x["claim_id"] == "CON-k5new" for x in k5["concepts"]), "K-5 A2: set-d31 enters a new concept; apply then processes it")
    try:
        set_d31(db, "NOPE", "Unassessed", "intake", "x", "2027-05-04"); ok(False, "set-d31 refuses a claim not in scope")
    except SystemExit:
        pass
    # K-6: a split whose narrower claims were entered the way this store enters concepts
    con = sqlite3.connect(db)
    ccols = [r[1] for r in con.execute("PRAGMA table_info(contests)")]
    crow = dict(zip(ccols, con.execute("SELECT * FROM contests WHERE id='CT-GM-001'").fetchone()))
    rec = json.loads(crow["record_json"])
    rec.update(contest_id="CT-DEF-K6", type="definitional", status="dissolved", rulings=[])
    con.execute(f"INSERT INTO contests ({','.join(ccols)}) VALUES ({','.join('?' * len(ccols))})",
                [dict(crow, id="CT-DEF-K6", claim_id="CON-k5new", type="definitional", status="dissolved",
                      record_json=json.dumps(rec), settled_at=None, outcome=None)[c] for c in ccols])
    con.execute("UPDATE claims SET exit_date='2027-05-05' WHERE id='CON-k5new'")
    for n, st in (("CON-k6a", "Supported"), ("CON-k6b", "Unassessed")):
        new_concept(n, st)
        con.execute("INSERT INTO depends VALUES (?, 'CON-k5new', 'split-from')", (n,))
    con.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                "VALUES ('CON-k6a','status','Unassessed','Supported','selftest','intake','2027-05-05T00:00:00+00:00','intake','x',1)")
    ok(_contests(con, "CON-k5new")[-1]["split_into"] == ["CON-k6a", "CON-k6b"],
       "K-6 A3a: narrower claims entered as Unassessed (intake old_value, or no history) pass")
    con.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                "VALUES ('CON-k6b','status','Unassessed','Supported','selftest','pass','2027-05-06T00:00:00+00:00','evidence','x',1)")
    con.execute("UPDATE claims SET status='Supported' WHERE id='CON-k6b'")
    ok(len(_contests(con, "CON-k5new")[-1]["split_into"]) == 2, "K-6 A3b: a narrower claim assessed later still passes")
    new_concept("CON-k6c", "Supported")
    con.execute("INSERT INTO depends VALUES ('CON-k6c', 'CON-k5new', 'split-from')")
    con.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                "VALUES ('CON-k6c','status','Supported','Robust','selftest','pass','2027-05-06T00:00:00+00:00','evidence','x',1)")
    try:
        _contests(con, "CON-k5new"); ok(False, "K-6: a narrower claim not entered as Unassessed is refused")
    except SystemExit:
        pass
    con.rollback(); con.close()
    # K-9: the report path; a failed commit leaves no report
    last = chain[-1]
    for path, why in ((last, "an existing report path"), (os.path.join(tmp, "zz.json"), "the previous report as the new report")):
        try:
            apply(db, "2027-05-05", path, last if why.startswith("an") else path); ok(False, f"K-9: {why} is refused")
        except SystemExit:
            pass
    wrong = os.path.join(tmp, "r1.json")
    try:
        apply(db, "2027-05-05", os.path.join(tmp, "zw.json"), wrong); ok(False, "K-13: an existing but wrong previous report is refused")
    except SystemExit:
        pass
    hold = sqlite3.connect(db, timeout=0.1)
    hold.execute("BEGIN"); hold.execute("SELECT count(*) FROM claims").fetchone()
    lp = os.path.join(tmp, "locked.json")
    try:
        apply(db, "2027-05-05", lp, last); ok(False, "K-9 A6: the build fails while a reader holds the store")
    except sqlite3.OperationalError:
        pass
    hold.rollback(); hold.close()
    con = sqlite3.connect(db)
    ok(not os.path.exists(lp) and not os.path.exists(lp + ".tmp") and
       con.execute("SELECT count(*) FROM cr1_builds").fetchone()[0] == len(chain), "K-9 A6: a failed commit leaves no report")
    # K-7: J-12 in apply, with the store's columns filled (settled record, final after the build date)
    rec = json.loads(con.execute("SELECT record_json FROM contests WHERE id='CT-SMP-001'").fetchone()[0])
    kf = [c for c in rec["settlement_criteria"] if c["outcome"] == "for"][0]
    item = {"item_id": "A", "lineage": "L-A", "codings": {kf["id"]: dict({f: "yes" for f in S.RE.FIELDS}, features_ok="yes")}}
    _run(con, "CT-SMP-001-J1", "CT-SMP-001", "deciding", None, "2027-05-05", [item], "judge", ds=["L-A"])
    rec["status"] = "settled"
    rec["rulings"] = [{"stage": "provisional", "ruling": "provisionally_settled_for", "date": "2027-05-05", "run": "CT-SMP-001-J1"},
                      {"stage": "final", "ruling": "settled_for", "date": "2027-08-03", "run": "CT-SMP-001-J1"}]
    con.execute("UPDATE contests SET record_json=?, status='settled', settled_at='2027-08-03', outcome='for' WHERE id='CT-SMP-001'",
                (json.dumps(rec),))
    smp = con.execute("SELECT claim_id FROM contests WHERE id='CT-SMP-001'").fetchone()[0]
    con.commit(); con.close()
    k7 = R("k7", date="2027-06-01")
    con = sqlite3.connect(db)
    j = json.loads(con.execute("SELECT lines_json FROM concept_display WHERE claim_id=?", (smp,)).fetchone()[0])
    con.close()
    ok("CT-SMP-001" in j["open_empirical"] and any("Settlement pending" in l for l in j["lines"])
       and j["counts"]["CT-SMP-001"] == {"count": 1, "latest": "provisionally_settled_for"},
       "K-7 A4: a settled record with a later final, columns filled, shows pending in apply")
    k7b = R("k7b", date="2027-08-03")
    con = sqlite3.connect(db)
    ok(con.execute("SELECT status FROM claims WHERE id=?", (smp,)).fetchone()[0] == "Supported" and
       con.execute("SELECT basis FROM concept_display WHERE claim_id=?", (smp,)).fetchone()[0] == "R1",
       "K-7: on the final's date the ruling counts")
    con.close()

    # ---- v1.4: the third re-check (L-3 C2, L-6 C3)
    con = sqlite3.connect(db)
    plain3 = con.execute(f"SELECT c.id FROM claims c WHERE {SCOPE} AND c.status='Robust' AND c.id NOT IN (?,?) AND NOT EXISTS "
                         "(SELECT 1 FROM contests t WHERE t.claim_id=c.id) ORDER BY c.id", (plain[0], plain2)).fetchone()[0]
    ccols = [r[1] for r in con.execute("PRAGMA table_info(contests)")]
    crow = dict(zip(ccols, con.execute("SELECT * FROM contests WHERE id='CT-GM-001'").fetchone()))
    rec = json.loads(crow["record_json"]); rec.update(contest_id="CT-L3-001", type="empirical", status="open", rulings=[])
    con.execute(f"INSERT INTO contests ({','.join(ccols)}) VALUES ({','.join('?' * len(ccols))})",
                [dict(crow, id="CT-L3-001", claim_id=plain3, type="empirical", status="open", record_json=json.dumps(rec),
                      settled_at=None, outcome=None)[c] for c in ccols])
    con.commit(); con.close()
    set_d31(db, plain3, "Supported", "evidence", "D31 pass 2027-08-04", "2027-08-04")
    l3 = R("l3", date="2027-08-04")
    row = [x for x in l3["concepts"] if x["claim_id"] == plain3][0]["history_row"]
    ok(row and row["cause"] == "evidence" and row["cause_rule"] == "D31 pass 2027-08-04",
       "L-3 C2: a D31 change and a first contest opened in the same build keep D31's cause")
    real_replace = os.replace
    def boom(a, b):
        raise KeyboardInterrupt("interrupt after COMMIT")
    os.replace = boom
    l6 = os.path.join(tmp, "l6.json")
    try:
        apply(db, "2027-08-05", l6, chain[-1]); ok(False, "L-6: a failed rename after COMMIT is reported")
    except SystemExit:
        pass
    finally:
        os.replace = real_replace
    ok(os.path.exists(l6 + ".tmp") and not os.path.exists(l6), "L-6 C3a: after COMMIT the report survives as REPORT.tmp")
    for args in ((os.path.join(tmp, "l6b.json"), l6 + ".tmp"), (l6, chain[-1])):
        try:
            apply(db, "2027-08-05", *args); ok(False, f"L-6 C3b: refused {args}")
        except SystemExit:
            pass
    os.replace(l6 + ".tmp", l6); chain.append(l6)
    ok(R("l6c", date="2027-08-06")["date"] == "2027-08-06", "L-6: after the manual rename the chain continues")

    # ---- v1.5: the fourth re-check (M-2, M-6)
    con = sqlite3.connect(db)
    seen = dict(con.execute("SELECT run_id, build_seq FROM cr1_run_seen"))
    bseq = dict(con.execute("SELECT build_date, MIN(seq) FROM cr1_builds GROUP BY build_date"))
    ok(seen.get("CT-EGO-001-W1") == bseq["2027-05-02"] and seen.get("CT-SMP-001-J1") == bseq["2027-06-01"],
       "M-2: each run's first counting build is logged (cr1_run_seen)")
    _run(con, "CT-SMP-001-WL", "CT-SMP-001", "r4_check", "CT-SMP-001-J1", "2027-12-31", [], "watch", pnm={"X": "no"})
    con.commit()
    ok(_contests(con, smp)[0]["runs"]["CT-SMP-001-J1"]["seen"] == bseq["2027-06-01"]
       and _contests(con, smp)[0]["runs"]["CT-SMP-001-WL"]["seen"] is None, "M-2: runs carry their first counting build")
    try:
        con.execute("DELETE FROM cr1_run_seen"); ok(False, "cr1_run_seen is append-only")
    except sqlite3.DatabaseError:
        con.rollback()
    con.close()
    m6 = os.path.join(tmp, "m6.json")
    open(m6 + ".tmp", "w").write("not a committed report")
    try:
        apply(db, "2027-08-07", m6, chain[-1]); ok(False, "M-6: an uncommitted .tmp is refused")
    except SystemExit as e:
        ok("did not commit: delete it" in str(e), "M-6: an uncommitted REPORT.tmp is named as such: delete it")
    os.remove(m6 + ".tmp")
    shutil.rmtree(tmp)
    print(f"cr1_apply selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failures) {fails}")
    return not fails


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if a and a[0] == "upgrade":
        upgrade(a[1], a[2]); print("upgraded")
    elif a and a[0] == "set-d31":
        set_d31(a[1], a[2], a[3], opt("--cause"), opt("--cause-rule"), opt("--date")); print("set")
    elif a and a[0] == "apply":
        rep = apply(a[1], opt("--date"), [x for x in a[2:] if x.endswith(".json") and x != opt("--prev-report")][0], opt("--prev-report"))
        print(f"apply: {len(rep['concepts'])} concepts, {rep['history_rows']} history rows, {rep['d31_changes']} D31 changes, "
              f"{rep['supersession_changes']} supersession changes")
    elif a and a[0] == "selftest":
        sys.exit(0 if selftest(a[1]) else 1)
    else:
        sys.exit(__doc__)
