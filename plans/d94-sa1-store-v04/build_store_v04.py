#!/usr/bin/env python3
"""Store amendment SA-1: build store v0.4 from store v0.3 (C1 fields and logs).

  build_store_v04.py build <v03_store.db> <out_dir> <firewalled_dir>
      writes <out_dir>/store.db, <out_dir>/logs.db and <firewalled_dir>/c1.db
      (the firewalled directory must lie outside the store tree)
  build_store_v04.py selftest <v03_store.db>

Deterministic: v0.4 = v0.3 copied byte for byte, then the additions below, with no
clock reads. v0.3 is opened read-only and never modified. No status, credence,
evidence row or existing column value changes.
"""
import hashlib, json, os, shutil, sqlite3, sys, tempfile

V03_SHA = "883f44bf4c0715b08d2142aa75cb37ee9e76993515f4909eb38e08c665af5c34"
CONSTRUCTION_END = "2026-11-18T03:38:00"       # construction: claims and concepts created 02:51 UTC; first concept assessment 03:37 UTC
BUILD_DATE = "2026-11-18"                     # fallback intake date (first construction run)

# ---- 1. status orders (sealed tables) -------------------------------------------------------
SCIENCE_ORDER = [("Disfavored", 0), ("Disfavored (correction only)", 0), ("Commonly held", 1),
                 ("Supported", 2), ("Robust", 3)]
SCIENCE_OUTSIDE = [("Contested", "contest"), ("Pending", "entered_left"), ("Unassessed", "entered_left"),
                   ("Foundational assumption", "entered_left"), ("Convention", "entered_left")]
# mathematics: NOT sealed here. Statement statuses (math_status_v16.statement_status) run for and against, so they
# are not one linear order; the order is fixed by its own amendment before the first mathematics claim enters the store.

CAUSES = ("intake", "evidence", "contest", "rebuild", "correction", "amendment")
SILENT_CHANGES = ("EFF-39927ecc95", "EFF-99801e841e", "EFF-9ceed5e2aa", "EFF-e18dd62224")  # status differs from last history row

# ---- 3. backfill of history.cause (rules, in order; first match wins) ------------------------


def cause_for(row, first_status_row_ids):
    hid, claim_id, field, old, new, agent, reason, ts = row
    if ts < CONSTRUCTION_END:
        return "intake", "R1 store construction (2026-11-18: claims and concepts created 02:51 UTC, first concept assessment 03:37 UTC)"
    if field == "status" and hid in first_status_row_ids:
        return "intake", "R2 first status row of a claim"
    if agent.startswith("store review") and field == "evidence_restored":
        return "correction", "R3a store review issue 1, evidence-ID collisions (D73)"
    if agent.startswith("store review"):
        return "amendment", "R3b store review issue 2, paper nodes carry no status (D73)"
    if agent == "main session" and field == "scope_note":
        return "amendment", "R4 concept-claim amendment A1"
    if agent == "concept_status v0" and field == "status" and ts.startswith("2026-11-18T18:08"):
        return "evidence", "R5 evidence pass 3 (D44), 2026-11-18 18:08 UTC"
    raise ValueError(f"no backfill rule for history row {hid}: {field} {agent} {ts}")


def level_for(cid, scope, claim_type):
    if scope == "paper": return "paper"                    # paper nodes: an index, no status (D73)
    if cid.startswith("CON-"): return "concept"
    if cid.startswith("EFF-") and scope == "paradigm": return "finding_paradigm"
    if cid.startswith("EFF-"): return "finding_effect"      # effect-level findings (D39 per-experiment counting)
    if cid.startswith("CLM-") and scope is None: return "finding_paper"   # paper-level records (one per original)
    raise ValueError(cid)


DDL = """
CREATE TABLE status_order (profile TEXT NOT NULL, status TEXT NOT NULL, rank INTEGER, outside_kind TEXT,
  PRIMARY KEY (profile, status), CHECK ((rank IS NULL) <> (outside_kind IS NULL)));
CREATE TABLE history_gaps (claim_id TEXT PRIMARY KEY, last_history_status TEXT, status_at_v03 TEXT, note TEXT);
"""
CAUSE_SQL = "('intake','evidence','contest','rebuild','correction','amendment')"
TRIGGERS = f"""
CREATE TRIGGER history_cause_required BEFORE INSERT ON history
  WHEN NEW.cause IS NULL OR NEW.cause NOT IN {CAUSE_SQL}
  BEGIN SELECT RAISE(ABORT, 'history.cause is required (SA-1)'); END;
CREATE TRIGGER history_cause_update BEFORE UPDATE OF cause ON history
  WHEN NEW.cause IS NULL OR NEW.cause NOT IN {CAUSE_SQL}
  BEGIN SELECT RAISE(ABORT, 'history.cause must be one of the SA-1 causes'); END;
CREATE TRIGGER history_status_changed_required BEFORE INSERT ON history
  WHEN NEW.field = 'status' AND (NEW.status_changed IS NULL OR NEW.status_changed <> (COALESCE(NEW.old_value,'') <> COALESCE(NEW.new_value,'')))
  BEGIN SELECT RAISE(ABORT, 'history.status_changed must equal (old <> new) for status rows (SA-1)'); END;
"""
LOG_TRIGGERS = """
CREATE TRIGGER audit_events_no_delete BEFORE DELETE ON audit_events BEGIN SELECT RAISE(ABORT, 'logs are append-only'); END;
CREATE TRIGGER audit_events_no_update BEFORE UPDATE ON audit_events BEGIN SELECT RAISE(ABORT, 'logs are append-only'); END;
CREATE TRIGGER gate_holds_no_delete BEFORE DELETE ON gate_holds BEGIN SELECT RAISE(ABORT, 'logs are append-only'); END;
CREATE TRIGGER gate_holds_outcome_only BEFORE UPDATE ON gate_holds
  WHEN NEW.id IS NOT OLD.id OR NEW.claim_id IS NOT OLD.claim_id OR NEW.packet_item IS NOT OLD.packet_item OR NEW.packet IS NOT OLD.packet
    OR NEW.field IS NOT OLD.field OR NEW.gate IS NOT OLD.gate OR NEW.pattern IS NOT OLD.pattern OR NEW.pattern_class IS NOT OLD.pattern_class
    OR NEW.hold_date IS NOT OLD.hold_date OR NEW.gate_sha256 IS NOT OLD.gate_sha256 OR NEW.run_ref IS NOT OLD.run_ref
    OR OLD.outcome <> 'refused'
  BEGIN SELECT RAISE(ABORT, 'only a refused hold''s outcome may be set, once (SA-1)'); END;
CREATE TRIGGER gate_reports_no_delete BEFORE DELETE ON gate_reports BEGIN SELECT RAISE(ABORT, 'logs are append-only'); END;
CREATE TRIGGER gate_reports_no_update BEFORE UPDATE ON gate_reports BEGIN SELECT RAISE(ABORT, 'logs are append-only'); END;
"""
LOG_DDL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE audit_events (id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT NOT NULL,
  event_type TEXT NOT NULL CHECK (event_type IN ('audit','re_audit','contest_opened','contest_ruling','teaching_challenge')),
  event_date TEXT NOT NULL, run_ref TEXT, inputs_sha256 TEXT, outcome TEXT, backfilled INTEGER NOT NULL DEFAULT 0, source TEXT,
  CHECK (backfilled = 1 OR (run_ref IS NOT NULL AND inputs_sha256 IS NOT NULL)),
  CHECK (event_type <> 'contest_ruling' OR outcome IN ('for','against','permanently_contested','dissolved','no_ruling')));
CREATE TABLE gate_holds (id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT, packet_item TEXT, packet TEXT NOT NULL,
  field TEXT NOT NULL, gate TEXT NOT NULL CHECK (gate IN ('D57','F4')), pattern TEXT NOT NULL, pattern_class TEXT NOT NULL,
  hold_date TEXT NOT NULL, gate_sha256 TEXT NOT NULL, run_ref TEXT NOT NULL,
  outcome TEXT NOT NULL CHECK (outcome IN ('refused','false_alarm','confirmed')));
CREATE TABLE gate_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT, packet_item TEXT, packet TEXT NOT NULL,
  field TEXT NOT NULL, report_class TEXT NOT NULL, entity TEXT, report_date TEXT NOT NULL, gate_sha256 TEXT NOT NULL,
  run_ref TEXT NOT NULL, outcome TEXT NOT NULL DEFAULT 'reported');
CREATE INDEX ix_audit_events_claim ON audit_events(claim_id);
CREATE INDEX ix_gate_holds_claim ON gate_holds(claim_id);
"""
FW_DDL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE register_wording (wording_id TEXT PRIMARY KEY, text TEXT NOT NULL, added_date TEXT NOT NULL);
CREATE TABLE agreement_terms (funder_id TEXT NOT NULL, term_id TEXT NOT NULL, text TEXT NOT NULL, amount TEXT,
  added_date TEXT NOT NULL, PRIMARY KEY (funder_id, term_id));
CREATE TABLE funders (funder_id TEXT PRIMARY KEY, name TEXT NOT NULL, accepted_date TEXT, status TEXT);
CREATE TABLE entity_lists (funder_id TEXT NOT NULL REFERENCES funders(funder_id), entity TEXT NOT NULL,
  relation TEXT, name_variant TEXT, added_date TEXT NOT NULL, amendment_ref TEXT);
CREATE TABLE link_register (claim_id TEXT NOT NULL, funder_id TEXT NOT NULL REFERENCES funders(funder_id),
  rule TEXT NOT NULL CHECK (rule IN ('R-a','R-b','R-c')), linker TEXT NOT NULL, link_date TEXT NOT NULL,
  snapshot_sha256 TEXT, evidence TEXT);
CREATE TABLE matched_sets (set_id TEXT NOT NULL, funder_id TEXT NOT NULL, linked_claim TEXT NOT NULL,
  matched_claim TEXT NOT NULL, match_rank INTEGER NOT NULL, matched_on TEXT NOT NULL, fallback TEXT,
  set_date TEXT NOT NULL, replaced_date TEXT);
CREATE TABLE f6_flags (claim_id TEXT NOT NULL, funder_id TEXT NOT NULL, flag_text TEXT NOT NULL,
  flagged_date TEXT NOT NULL);
"""


def build(v03, out_dir, fw_dir):
    if sha(v03) != V03_SHA:
        raise SystemExit(f"v0.3 hash mismatch: {sha(v03)}")
    o, f_ = os.path.realpath(out_dir), os.path.realpath(fw_dir)
    if f_ == o or f_.startswith(o + os.sep) or o.startswith(f_ + os.sep):
        raise SystemExit("the firewalled directory must lie outside the store tree (SA-1 section 6)")
    os.makedirs(out_dir, exist_ok=True); os.makedirs(fw_dir, exist_ok=True)
    dst = os.path.join(out_dir, "store.db")
    if os.path.exists(dst): os.remove(dst)
    shutil.copyfile(v03, dst)
    c = sqlite3.connect(dst)
    c.executescript(DDL)
    for s_, r in SCIENCE_ORDER: c.execute("INSERT INTO status_order VALUES ('science',?,?,NULL)", (s_, r))
    for s_, k in SCIENCE_OUTSIDE: c.execute("INSERT INTO status_order VALUES ('science',?,NULL,?)", (s_, k))
    # history: cause, the rule that set it, and whether the displayed status actually changed
    for col in ("cause TEXT", "cause_rule TEXT", "status_changed INTEGER"):
        c.execute(f"ALTER TABLE history ADD COLUMN {col}")
    rows = c.execute("SELECT id, claim_id, field, old_value, new_value, agent, reason, ts FROM history ORDER BY id").fetchall()
    first = {}
    for r in rows:
        if r[2] == "status" and r[1] is not None and r[1] not in first: first[r[1]] = r[0]
    first_ids = set(first.values())
    for r in rows:
        cause, rule = cause_for(r, first_ids)
        changed = None if r[2] != "status" else int((r[3] or "") != (r[4] or ""))
        c.execute("UPDATE history SET cause=?, cause_rule=?, status_changed=? WHERE id=?", (cause, rule, changed, r[0]))
    c.executescript(TRIGGERS)
    # claims: profile, level, matching fields, intake and exit dates
    for col in ("profile TEXT", "level TEXT", "domain_cluster TEXT", "lineage_count INTEGER", "intake_date TEXT", "exit_date TEXT"):
        c.execute(f"ALTER TABLE claims ADD COLUMN {col}")
    firsts = dict(c.execute("SELECT claim_id, min(ts) FROM history WHERE claim_id IS NOT NULL GROUP BY claim_id"))
    for cid, scope, ctype in c.execute("SELECT id, scope, claim_type FROM claims ORDER BY id").fetchall():
        intake = firsts.get(cid, BUILD_DATE)[:10]
        c.execute("UPDATE claims SET profile='science', level=?, domain_cluster=NULL, lineage_count=NULL, intake_date=?,"
                  " exit_date=NULL WHERE id=?", (level_for(cid, scope, ctype), intake, cid))
    # contests: settlement fields for C1 section 4.2 (all six are open; NULL until a ruling)
    for col in ("settled_at TEXT", "outcome TEXT", "direction TEXT"):
        c.execute(f"ALTER TABLE contests ADD COLUMN {col}")
    # history gaps: claims whose status differs from their last history row
    for cid in SILENT_CHANGES:
        last = c.execute("SELECT new_value FROM history WHERE claim_id=? AND field='status' ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
        cur = c.execute("SELECT status FROM claims WHERE id=?", (cid,)).fetchone()
        c.execute("INSERT INTO history_gaps VALUES (?,?,?,?)", (cid, last[0] if last else None, cur[0],
                  "status changed in v0.2/v0.3 without a history row; cause not recorded"))
    # human_interventions (P8): who, what, which claim, when, why, decision
    c.execute("ALTER TABLE human_interventions ADD COLUMN why TEXT")
    c.execute("ALTER TABLE human_interventions ADD COLUMN decision_ref TEXT")
    c.execute("CREATE TABLE store_meta (key TEXT PRIMARY KEY, value TEXT)")
    for k, v in (("version", "0.4"), ("built_from", "store v0.3 " + V03_SHA), ("amendment", "SA-1"),
                 ("logs", "logs.db beside this file: audit_events, gate_holds, gate_reports (append-only; not part of the build hash)")):
        c.execute("INSERT INTO store_meta VALUES (?,?)", (k, v))
    c.commit(); c.execute("VACUUM"); c.close()
    # logs database (grows after the build; the build hash covers store.db only)
    lg = os.path.join(out_dir, "logs.db")
    if os.path.exists(lg): os.remove(lg)
    L = sqlite3.connect(lg); L.executescript(LOG_DDL)
    L.execute("INSERT INTO meta VALUES ('purpose','SA-1 logs: audit events (C1 4.3), gate holds and reports (C1 4.4), append-only')")
    src = sqlite3.connect(f"file:{dst}?mode=ro", uri=True)
    for cid, ct, reg in src.execute("SELECT claim_id, id, registered_at FROM contests ORDER BY id").fetchall():
        L.execute("INSERT INTO audit_events (claim_id, event_type, event_date, run_ref, inputs_sha256, outcome, backfilled, source)"
                  " VALUES (?, 'contest_opened', ?, ?, NULL, NULL, 1, 'contests.registered_at (store v0.3)')", (cid, reg[:10], "contest:" + ct))
    src.close(); L.executescript(LOG_TRIGGERS); L.commit(); L.close()
    # firewalled store, outside the store tree
    fw = os.path.join(fw_dir, "c1.db")
    if os.path.exists(fw): os.remove(fw)
    f = sqlite3.connect(fw); f.executescript(FW_DDL)
    f.execute("INSERT INTO meta VALUES ('purpose','C1 firewalled store (spec 7.3): funders, entity lists, link register, matched sets, F6 flags, register wording, agreement terms')")
    f.execute("INSERT INTO meta VALUES ('access','C1 scripts only (including the pattern exporter that writes the F4 gate''s hashed pattern file), the public-register publisher and the case-file builder; never vetters, the Foundations Agent, Contesting Agents, the Judge, or any gate or harness directly')")
    f.commit(); f.close()
    return dst, lg, fw


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def compare(v03, v04):
    """Every v0.3 table, column and value is unchanged in v0.4 (history compared on its v0.3 columns)."""
    a = sqlite3.connect(f"file:{v03}?mode=ro", uri=True); b = sqlite3.connect(v04)
    problems = []
    for (t,) in a.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        cols = [r[1] for r in a.execute(f"PRAGMA table_info({t})")]
        q = f"SELECT {', '.join(cols)} FROM {t} ORDER BY rowid"
        if a.execute(q).fetchall() != b.execute(q).fetchall(): problems.append(f"table {t} differs")
    return problems


def selftest(v03):
    with tempfile.TemporaryDirectory() as root:
        d, fwd = os.path.join(root, "store"), os.path.join(root, "fw")
        dst, lg, fw = build(v03, d, fwd)
        out = {}
        out["unchanged_v03_content"] = compare(v03, dst) == []
        b = sqlite3.connect(dst)
        out["v03_untouched"] = sha(v03) == V03_SHA
        out["history_rows"] = b.execute("SELECT count(*) FROM history").fetchone()[0]
        out["history_cause_null"] = b.execute("SELECT count(*) FROM history WHERE cause IS NULL").fetchone()[0]
        out["causes"] = dict(b.execute("SELECT cause, count(*) FROM history GROUP BY cause ORDER BY cause"))
        out["cause_rules"] = dict(b.execute("SELECT cause_rule, count(*) FROM history GROUP BY cause_rule ORDER BY cause_rule"))
        out["status_changes_after_construction"] = b.execute(
            "SELECT claim_id, old_value, new_value, cause FROM history WHERE status_changed=1 AND cause<>'intake' "
            "AND cause_rule NOT LIKE 'R3b%' ORDER BY id").fetchall()
        out["levels"] = dict(b.execute("SELECT level, count(*) FROM claims GROUP BY level ORDER BY level"))
        out["profile_null"] = b.execute("SELECT count(*) FROM claims WHERE profile IS NULL").fetchone()[0]
        out["intake_dates"] = dict(b.execute("SELECT intake_date, count(*) FROM claims GROUP BY intake_date"))
        st = set(s for (s,) in b.execute("SELECT DISTINCT status FROM claims WHERE status IS NOT NULL"))
        known = set(s for (s,) in b.execute("SELECT status FROM status_order WHERE profile='science'"))
        out["unmapped_statuses"] = sorted(st - known)
        out["paper_nodes_with_status"] = b.execute("SELECT count(*) FROM claims WHERE level='paper' AND status IS NOT NULL").fetchone()[0]
        out["history_gaps"] = [r[0] for r in b.execute("SELECT claim_id FROM history_gaps ORDER BY claim_id")]
        gaps_ok = all(b.execute("SELECT status FROM claims WHERE id=?", (g,)).fetchone()[0] !=
                      b.execute("SELECT last_history_status FROM history_gaps WHERE claim_id=?", (g,)).fetchone()[0] for g in out["history_gaps"])
        # every claim whose current status differs from its last history status is listed
        unlisted = []
        for cid, stt in b.execute("SELECT id, status FROM claims"):
            last = b.execute("SELECT new_value FROM history WHERE claim_id=? AND field='status' ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
            if last and (last[0] or "") != (stt or "") and cid not in out["history_gaps"]: unlisted.append(cid)
        out["unlisted_gaps"] = unlisted
        try:
            b.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts) VALUES ('X','status','a','b','t','r','t')")
            out["trigger_rejects_null_cause"] = False
        except sqlite3.IntegrityError:
            out["trigger_rejects_null_cause"] = True
        b.rollback()
        try:
            b.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause) "
                      "VALUES ('X','status','a','b','t','r','t','evidence')")
            out["trigger_rejects_missing_status_changed"] = False
        except sqlite3.IntegrityError:
            out["trigger_rejects_missing_status_changed"] = True
        b.rollback()
        L = sqlite3.connect(lg)
        out["audit_events"] = L.execute("SELECT count(*) FROM audit_events").fetchone()[0]
        try:
            L.execute("DELETE FROM audit_events WHERE id=1"); out["log_blocks_delete"] = False
        except sqlite3.IntegrityError:
            out["log_blocks_delete"] = True
        L.rollback()
        L.execute("INSERT INTO gate_holds (claim_id, packet_item, packet, field, gate, pattern, pattern_class, hold_date, gate_sha256,"
                  " run_ref, outcome) VALUES ('X','X','p','f','F4','x','engine_relationship','2027-01-01','h','r','refused')")
        L.execute("UPDATE gate_holds SET outcome='false_alarm' WHERE claim_id='X'")
        try:
            L.execute("UPDATE gate_holds SET outcome='confirmed' WHERE claim_id='X'"); out["hold_outcome_set_once"] = False
        except sqlite3.IntegrityError:
            out["hold_outcome_set_once"] = True
        L.rollback()
        try:
            L.execute("INSERT INTO audit_events (claim_id, event_type, event_date) VALUES ('X','audit','2027-01-01')")
            out["log_rejects_unreferenced_event"] = False
        except sqlite3.IntegrityError:
            out["log_rejects_unreferenced_event"] = True
        L.rollback()
        main_tables = [t for (t,) in b.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        fw_tables = sorted(t for (t,) in sqlite3.connect(fw).execute("SELECT name FROM sqlite_master WHERE type='table'"))
        out["fw_tables"] = fw_tables
        out["fw_in_main"] = [t for t in main_tables if t in fw_tables and t != "meta"]
        out["fw_path_named_in_store"] = any("c1.db" in (v or "") or "firewalled" in (v or "") for (v,) in b.execute("SELECT value FROM store_meta"))
        try:
            build(v03, os.path.join(root, "x"), os.path.join(root, "x", "fw")); out["refuses_fw_inside_tree"] = False
        except SystemExit:
            out["refuses_fw_inside_tree"] = True
        with tempfile.TemporaryDirectory() as root2:
            dst2, lg2, fw2 = build(v03, os.path.join(root2, "store"), os.path.join(root2, "fw"))
            out["deterministic"] = sha(dst) == sha(dst2) and sha(lg) == sha(lg2) and sha(fw) == sha(fw2)
        ok = (out["unchanged_v03_content"] and out["v03_untouched"] and out["history_cause_null"] == 0
              and out["profile_null"] == 0 and not out["unmapped_statuses"] and out["paper_nodes_with_status"] == 0
              and gaps_ok and not out["unlisted_gaps"] and out["trigger_rejects_null_cause"]
              and out["trigger_rejects_missing_status_changed"] and out["log_blocks_delete"] and out["hold_outcome_set_once"]
              and out["audit_events"] == 6 and out["log_rejects_unreferenced_event"] and not out["fw_in_main"]
              and not out["fw_path_named_in_store"] and out["refuses_fw_inside_tree"] and out["deterministic"])
        out["RESULT"] = "PASS" if ok else "FAIL"
        print(json.dumps(out, indent=1))
        return ok


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "selftest":
        sys.exit(0 if selftest(sys.argv[2]) else 1)
    if len(sys.argv) == 5 and sys.argv[1] == "build":
        print(build(sys.argv[2], sys.argv[3], sys.argv[4])); sys.exit(0)
    print(__doc__); sys.exit(2)
