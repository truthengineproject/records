#!/usr/bin/env python3
"""Store amendment SA-2: store v0.5 from store v0.4 (reply markers and the review gate's tables; RR-1, D150).  v1.3

  build_store_v05.py build <v04_store.db> <out_dir> --replies-base URL [--markers F] [--blocks F]
      writes <out_dir>/store.db from the pinned v0.4 file (the first build only; see `markers` for later releases).
  build_store_v05.py markers <v05_store.db> <reply_markers.json>
      in place, in one transaction: replaces reply_markers, recomputes status_changed and prints the (rpl_id, claim_id)
      pairs whose status_changed went from 0 to 1 (RR-1 §4: T9 invitations). Every other table is left as it is.
  build_store_v05.py add-blocks <v05_store.db> <blocks.json>     adds new block versions (never edits one)
  build_store_v05.py check-markers <reply_markers.json>          schema only, offline; prints counts and ids, never text
  build_store_v05.py check <v05_store.db>                        integrity of the SA-2 tables (run at every build and release)
  build_store_v05.py scan-readers FILE ...                       lint: fails if a packet builder names reply_markers
  build_store_v05.py selftest <v04_store.db>

Deterministic: the build is v0.4 copied byte for byte, then the additions below, with no clock reads. v0.4 is opened
read-only and never modified. No existing table, column or row changes; history.id values are unchanged.
Errors name entry positions, ids and counts only, never values or key names (RR-1 §2). Standard library only.
"""
import hashlib, json, os, re, shutil, sqlite3, sys, tempfile

VERSION = "1.3"
V04_SHA = "ba9e280b44b35e668ba7e5574ccab9d19fab9b52dff895d4cfcc266bdafbf9cc"     # SA-1 build output (SA1.sha256)
CLAIM_VERSION_SHA = "c97aaa0536b31627"                                            # claim_version.py v1.0 (D152), prefix

ROLES = ("author", "supervisor", "journal", "parent_guardian")                      # D127 §5; RR-1 §9 Q6
MARKER_KEYS = {"rpl_id", "claim_id", "role", "claim_version", "status_at_writing"}   # RR-1 §2, §3.5 (link is derived)
RPL_RE = re.compile(r"RPL-[0-9]{4}-[0-9]{4}-[0-9a-f]{8}-v[1-9][0-9]{0,3}", re.ASCII)      # DS-1 v0.4 (dispute_store.py)
CV_RE = re.compile(r"([A-Z][A-Za-z0-9-]{1,40})@h([0-9]+):([0-9a-f]{12})", re.ASCII) # claim_version.py v1.0 format
BASE_RE = re.compile(r"https://[a-z0-9.-]+(/[a-z0-9._-]+)*/", re.ASCII)
LINK_SUFFIX = ".html"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def _norm_doi(d):
    d = (d or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d)


def ddl(base):
    q = base.replace("'", "''")
    return f"""
CREATE TABLE reply_markers (               -- RR-1 §3.5: no text, signature, date or supersession field
  rpl_id         TEXT NOT NULL CHECK (rpl_id GLOB 'RPL-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]-v[1-9]*'
                                  AND substr(rpl_id, 25) NOT GLOB '*[^0-9]*' AND length(rpl_id) <= 28),
  claim_id       TEXT NOT NULL REFERENCES claims(id),
  attach_kind    TEXT NOT NULL CHECK (attach_kind IN ('claim','paper_listing','concept_finding','concept_evidence')),
  attach_id      TEXT NOT NULL,
  role           TEXT NOT NULL CHECK (role IN ('author','supervisor','journal','parent_guardian')),
  claim_version  TEXT NOT NULL CHECK (claim_version GLOB '*@h[0-9]*:[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'
                                         AND length(claim_version) <= 70 AND claim_version NOT GLOB '*[ 	]*'
                                         AND substr(claim_version, 1, length(claim_id) + 2) = claim_id || '@h'),
  status_changed INTEGER NOT NULL CHECK (status_changed IN (0,1)),
  link           TEXT NOT NULL CHECK (link = '{q}' || rpl_id || '{LINK_SUFFIX}'),
  ord            INTEGER NOT NULL,         -- position in the lead's file (respondent order, RR-1 §5); not a date
  PRIMARY KEY (rpl_id, claim_id, attach_kind, attach_id));
CREATE TABLE blocks (block_id TEXT NOT NULL, sha12 TEXT NOT NULL, text TEXT NOT NULL, introduced_by TEXT NOT NULL,
  PRIMARY KEY (block_id, sha12));
CREATE TABLE work_flags (
  claim_id TEXT NOT NULL REFERENCES claims(id),
  flag     TEXT NOT NULL CHECK (flag IN ('student_unpublished','author_under_18')),
  human_interventions_id INTEGER NOT NULL REFERENCES human_interventions(id),
  PRIMARY KEY (claim_id, flag));
CREATE TABLE paper_notices (
  id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(id),
  kind TEXT NOT NULL CHECK (kind IN ('retraction','correction','expression_of_concern')),
  link TEXT NOT NULL CHECK (link GLOB 'https://*' AND link NOT GLOB '*[^!-~]*'),   -- printable ASCII, no spaces
  quoted_reason TEXT, attributed_to TEXT, notice_date TEXT, notice_group TEXT NOT NULL,
  human_interventions_id INTEGER NOT NULL REFERENCES human_interventions(id));
CREATE TABLE ma5_gaps (
  id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(id), gap_code TEXT NOT NULL, profile_version TEXT NOT NULL,
  human_interventions_id INTEGER NOT NULL REFERENCES human_interventions(id));
CREATE TABLE findings (
  id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(id),
  kind TEXT NOT NULL CHECK (kind IN ('statistical_inconsistency','proof_gap','registration_departure','risk_of_bias',
                                     'coding_correction','replication_statement')),
  text TEXT NOT NULL, text_sha256 TEXT NOT NULL CHECK (length(text_sha256) = 64),
  claim_version TEXT NOT NULL, math INTEGER NOT NULL CHECK (math IN (0,1)));
CREATE TABLE finding_checks (
  id INTEGER PRIMARY KEY AUTOINCREMENT, finding_id TEXT NOT NULL REFERENCES findings(id),
  text_sha256 TEXT NOT NULL, claim_version TEXT NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('PASS','FAIL')), report_sha256 TEXT NOT NULL CHECK (length(report_sha256) = 64),
  checked_at TEXT NOT NULL);
"""


LEAD = ("h.who = 'lead' AND h.decision_ref GLOB 'D[0-9]*' AND substr(h.decision_ref, 2) NOT GLOB '*[^0-9]*' "
        "AND length(h.decision_ref) <= 6")
NO_REPLACE_WHERE = {"human_interventions": "x.id = NEW.id", "findings": "x.id = NEW.id",
                    "finding_checks": "x.id = NEW.id", "paper_notices": "x.id = NEW.id", "ma5_gaps": "x.id = NEW.id",
                    "work_flags": "x.claim_id = NEW.claim_id AND x.flag = NEW.flag",
                    "blocks": "x.block_id = NEW.block_id AND x.sha12 = NEW.sha12"}
NO_REPLACE = "".join(                     # SQLite fires no DELETE trigger for INSERT OR REPLACE (re-audit N1)
    f"CREATE TRIGGER {t}_no_replace BEFORE INSERT ON {t} WHEN EXISTS (SELECT 1 FROM {t} x WHERE {w}) "
    f"BEGIN SELECT RAISE(ABORT, '{t} rows are never replaced'); END;\n" for t, w in NO_REPLACE_WHERE.items())
TRIGGERS = NO_REPLACE + f"""
CREATE TRIGGER hi_sequential BEFORE INSERT ON human_interventions
  WHEN NEW.id > (SELECT COALESCE(MAX(id), 0) FROM human_interventions) + 1
  BEGIN SELECT RAISE(ABORT, 'human_interventions ids are sequential'); END;
CREATE TRIGGER hi_no_update BEFORE UPDATE ON human_interventions BEGIN SELECT RAISE(ABORT, 'human_interventions is append-only from v0.5'); END;
CREATE TRIGGER hi_no_delete BEFORE DELETE ON human_interventions BEGIN SELECT RAISE(ABORT, 'human_interventions is append-only from v0.5'); END;
CREATE TRIGGER blocks_no_update BEFORE UPDATE ON blocks BEGIN SELECT RAISE(ABORT, 'blocks keep every version'); END;
CREATE TRIGGER blocks_no_delete BEFORE DELETE ON blocks BEGIN SELECT RAISE(ABORT, 'blocks keep every version'); END;
CREATE TRIGGER findings_no_update BEFORE UPDATE ON findings BEGIN SELECT RAISE(ABORT, 'a finding is never edited: add a new finding'); END;
CREATE TRIGGER findings_no_delete BEFORE DELETE ON findings BEGIN SELECT RAISE(ABORT, 'a finding is never deleted'); END;
CREATE TRIGGER finding_checks_no_update BEFORE UPDATE ON finding_checks BEGIN SELECT RAISE(ABORT, 'finding_checks is append-only'); END;
CREATE TRIGGER finding_checks_no_delete BEFORE DELETE ON finding_checks BEGIN SELECT RAISE(ABORT, 'finding_checks is append-only'); END;
CREATE TRIGGER finding_checks_bind BEFORE INSERT ON finding_checks
  WHEN NOT EXISTS (SELECT 1 FROM findings f WHERE f.id = NEW.finding_id AND f.text_sha256 = NEW.text_sha256
                   AND f.claim_version = NEW.claim_version)
  BEGIN SELECT RAISE(ABORT, 'a check must name an existing finding, its text hash and its claim version'); END;
CREATE TRIGGER work_flags_lead BEFORE INSERT ON work_flags
  WHEN NOT EXISTS (SELECT 1 FROM human_interventions h WHERE h.id = NEW.human_interventions_id AND h.claim_id = NEW.claim_id
                   AND h.what = 'set work_flag ' || NEW.flag AND {LEAD})
  BEGIN SELECT RAISE(ABORT, 'a work flag needs the lead''s D-numbered row for that claim and flag'); END;
CREATE TRIGGER work_flags_no_update BEFORE UPDATE ON work_flags BEGIN SELECT RAISE(ABORT, 'work flags are append-only'); END;
CREATE TRIGGER work_flags_no_delete BEFORE DELETE ON work_flags BEGIN SELECT RAISE(ABORT, 'work flags are append-only'); END;
CREATE TRIGGER paper_notices_lead BEFORE INSERT ON paper_notices
  WHEN NOT EXISTS (SELECT 1 FROM human_interventions h WHERE h.id = NEW.human_interventions_id
                   AND h.what = 'notice ' || NEW.notice_group AND {LEAD})
  BEGIN SELECT RAISE(ABORT, 'a paper notice needs the lead''s D-numbered row for its notice group'); END;
CREATE TRIGGER paper_notices_no_update BEFORE UPDATE ON paper_notices BEGIN SELECT RAISE(ABORT, 'paper notices are append-only'); END;
CREATE TRIGGER paper_notices_no_delete BEFORE DELETE ON paper_notices BEGIN SELECT RAISE(ABORT, 'paper notices are append-only'); END;
CREATE TRIGGER ma5_gaps_lead BEFORE INSERT ON ma5_gaps
  WHEN NOT EXISTS (SELECT 1 FROM human_interventions h JOIN claims c ON c.id = NEW.claim_id
                   WHERE h.id = NEW.human_interventions_id AND h.claim_id = NEW.claim_id AND c.profile = 'mathematics'
                   AND h.what = 'ma5 gap ' || NEW.gap_code AND {LEAD})
  BEGIN SELECT RAISE(ABORT, 'an MA5 gap needs a mathematics claim and the lead''s D-numbered row'); END;
CREATE TRIGGER ma5_gaps_no_update BEFORE UPDATE ON ma5_gaps BEGIN SELECT RAISE(ABORT, 'MA5 gaps are append-only'); END;
CREATE TRIGGER ma5_gaps_no_delete BEFORE DELETE ON ma5_gaps BEGIN SELECT RAISE(ABORT, 'MA5 gaps are append-only'); END;
CREATE TRIGGER flag_no_insert BEFORE INSERT ON store_meta WHEN NEW.key IN ('all_seven_d127_items','replies_base')
  BEGIN SELECT RAISE(ABORT, 'this key is set at build only'); END;
CREATE TRIGGER flag_no_delete BEFORE DELETE ON store_meta WHEN OLD.key IN ('all_seven_d127_items','replies_base')
  BEGIN SELECT RAISE(ABORT, 'this key is never deleted'); END;
CREATE TRIGGER flag_no_rekey BEFORE UPDATE OF key ON store_meta WHEN OLD.key <> NEW.key
  BEGIN SELECT RAISE(ABORT, 'store_meta keys are never renamed'); END;
CREATE TRIGGER base_fixed BEFORE UPDATE OF value ON store_meta WHEN OLD.key = 'replies_base'
  BEGIN SELECT RAISE(ABORT, 'the replies base URL changes only by a new build'); END;
CREATE TRIGGER seven_items_flag BEFORE UPDATE OF value ON store_meta
  WHEN OLD.key = 'all_seven_d127_items' AND NOT EXISTS (
       SELECT 1 FROM human_interventions h
       WHERE NEW.value = substr(NEW.value, 1, 1) || ':' || h.id AND substr(NEW.value, 1, 1) IN ('0','1')
         AND h.id > CAST(substr(OLD.value, 3) AS INTEGER)
         AND h.what = 'set all_seven_d127_items=' || substr(NEW.value, 1, 1) AND h.claim_id IS NULL AND {LEAD})
  BEGIN SELECT RAISE(ABORT, 'the seven-items flag changes only as <0|1>:<id> of a new lead row with a D-number'); END;
"""


def _err(msg):
    raise SystemExit("markers: " + msg)


def check_markers(path, con=None):
    """RR-1 §2: exactly the listed keys; values checked; errors give positions, ids and counts only."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        _err("the file is not readable JSON")
    if not isinstance(data, list):
        _err("the file must hold a JSON list")
    statuses = None
    if con is not None:
        statuses = {r[0] for r in con.execute("SELECT DISTINCT status FROM claims WHERE status IS NOT NULL")} | \
                   {r[0] for r in con.execute("SELECT status FROM status_order")}
    seen = set()
    for i, e in enumerate(data):
        if not isinstance(e, dict):
            _err(f"entry {i} is not an object")
        if set(e) != MARKER_KEYS:
            _err(f"entry {i}: {len(set(e) - MARKER_KEYS)} unexpected and {len(MARKER_KEYS - set(e))} missing keys")
        if not all(isinstance(e[k], str) for k in MARKER_KEYS - {"status_at_writing"}):
            _err(f"entry {i}: values must be strings")
        if not RPL_RE.fullmatch(e["rpl_id"]):
            _err(f"entry {i}: rpl_id is not in the dispute store's format")
        rid = e["rpl_id"]
        if e["role"] not in ROLES:
            _err(f"entry {i} ({rid}): bad role")
        m = CV_RE.fullmatch(e["claim_version"])
        if not m or m.group(1) != e["claim_id"]:
            _err(f"entry {i} ({rid}): claim_version does not match claim_id")
        if (rid, e["claim_id"]) in seen:
            _err(f"entry {i} ({rid}): the same claim appears twice for this reply version")
        seen.add((rid, e["claim_id"]))
        s = e["status_at_writing"]
        if s is not None and not isinstance(s, str):
            _err(f"entry {i} ({rid}): status_at_writing must be a string or null")
        if con is None:
            if s is not None and (not isinstance(s, str) or len(s) > 40):
                _err(f"entry {i} ({rid}): bad status_at_writing")
            continue
        row = con.execute("SELECT status, claim_type FROM claims WHERE id = ?", (e["claim_id"],)).fetchone()
        if row is None:
            _err(f"entry {i} ({rid}): unknown claim")
        if row[1] == "concept":
            _err(f"entry {i} ({rid}): the claim is a concept; RR-1 gives no placement for it (SA-2 §8 (c))")
        if row[0] is None and s is not None:
            _err(f"entry {i} ({rid}): the claim has no status, so status_at_writing must be null")
        if row[0] is not None and s not in statuses:
            _err(f"entry {i} ({rid}): status_at_writing is not a store status")
        hmax = con.execute("SELECT COALESCE(MAX(id),0) FROM history WHERE claim_id=?", (e["claim_id"],)).fetchone()[0]
        if int(m.group(2)) > hmax:
            _err(f"entry {i} ({rid}): history number above the store's")
    return data


def status_changed(con, claim_id, status_at_writing, claim_version):
    """RR-1 §4. Paper nodes (no status, D73) never change; history_gaps rows predate any reply."""
    st, scope = con.execute("SELECT status, scope FROM claims WHERE id=?", (claim_id,)).fetchone()
    if scope == "paper" or st is None:
        return 0
    h = int(CV_RE.fullmatch(claim_version).group(2))
    newer = con.execute("SELECT 1 FROM history WHERE claim_id=? AND status_changed=1 AND id>? LIMIT 1",
                        (claim_id, h)).fetchone()
    return int(st != status_at_writing or newer is not None)


def attach_points(con, claim_id):
    """RR-1 §5 and §9 Q8: the claim's page; each paper page listing it (reported-in); each concept page listing it
    (instance-of, beside the finding's line); each concept_evidence row whose DOI equals the claim's DOI."""
    pts = [("claim", claim_id)]
    pts += [("paper_listing", r[0]) for r in con.execute(
        "SELECT depends_on FROM depends WHERE claim_id=? AND relation='reported-in' ORDER BY depends_on", (claim_id,))]
    pts += [("concept_finding", r[0]) for r in con.execute(
        "SELECT depends_on FROM depends WHERE claim_id=? AND relation='instance-of' ORDER BY depends_on", (claim_id,))]
    doi = _norm_doi(con.execute("SELECT COALESCE(orig_doi, paper_doi) FROM claims WHERE id=?", (claim_id,)).fetchone()[0])
    if doi:
        pts += [("concept_evidence", r[0]) for r in con.execute("SELECT id, doi FROM concept_evidence ORDER BY id")
                if _norm_doi(r[1]) == doi]
    return pts


def _write_markers(c, entries, base):
    for k, e in enumerate(entries):
        ch = status_changed(c, e["claim_id"], e["status_at_writing"], e["claim_version"])
        for kind, aid in attach_points(c, e["claim_id"]):
            c.execute("INSERT INTO reply_markers VALUES (?,?,?,?,?,?,?,?,?)",
                      (e["rpl_id"], e["claim_id"], kind, aid, e["role"], e["claim_version"], ch,
                       base + e["rpl_id"] + LINK_SUFFIX, k))


def _add_blocks(c, path):
    data = json.load(open(path, encoding="utf-8"))
    for i, b in enumerate(data):
        if not isinstance(b, dict) or set(b) != {"block_id", "text", "introduced_by"} or \
                not re.fullmatch(r"[A-Z]+-[A-Z]+-[0-9]+", str(b["block_id"]), re.ASCII):
            raise SystemExit(f"blocks: entry {i} must hold exactly block_id, text, introduced_by")
        s12 = hashlib.sha256(b["text"].encode("utf-8")).hexdigest()[:12]
        if not c.execute("SELECT 1 FROM blocks WHERE block_id=? AND sha12=?", (b["block_id"], s12)).fetchone():
            c.execute("INSERT INTO blocks VALUES (?,?,?,?)", (b["block_id"], s12, b["text"], b["introduced_by"]))


def build(v04, out_dir, base, markers=None, blocks=None):
    if sha(v04) != V04_SHA:
        raise SystemExit(f"v0.4 hash mismatch: {sha(v04)}")
    if not BASE_RE.fullmatch(base or ""):
        raise SystemExit("--replies-base must be an https URL ending in '/', lower case, no query")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "store.db")
    if os.path.realpath(dst) == os.path.realpath(v04):
        raise SystemExit("the output must not be the v0.4 file")
    if os.path.exists(dst):                  # re-audit N4: never over an existing (possibly live) store
        raise SystemExit(f"{dst} exists: build writes a new store only, into an empty place")
    shutil.copyfile(v04, dst)
    c = sqlite3.connect(dst)
    hist_before = c.execute("SELECT * FROM history ORDER BY id").fetchall()
    c.executescript(ddl(base))
    c.execute("ALTER TABLE human_interventions ADD COLUMN text_sha256 TEXT")
    c.execute("ALTER TABLE human_interventions ADD COLUMN claim_version TEXT")
    if markers:
        _write_markers(c, check_markers(markers, c), base)
    if blocks:
        _add_blocks(c, blocks)
    for k, v in (("version", "0.5"), ("built_from", "store v0.4 " + V04_SHA), ("amendment", "SA-2 (with SA-1)"),
                 ("logs", "SA-1 logs.db stays beside store v0.4 and is not copied (SA-2 §1)"),
                 ("all_seven_d127_items", "0:0"), ("replies_base", base)):
        c.execute("INSERT OR REPLACE INTO store_meta VALUES (?,?)", (k, v))
    c.executescript(TRIGGERS)
    if c.execute("SELECT * FROM history ORDER BY id").fetchall() != hist_before:
        raise SystemExit("history rows or ids changed during the build")
    c.commit(); c.execute("VACUUM"); c.close()
    return dst


def _v05(path):
    c = sqlite3.connect(path)
    if dict(c.execute("SELECT key, value FROM store_meta")).get("version") != "0.5":
        raise SystemExit("not a v0.5 store")
    return c


def update_markers(store, markers):
    """RR-1 §4: replace the markers in place; return the 0->1 pairs. Other tables are untouched."""
    c = _v05(store)
    c.isolation_level = None
    base = dict(c.execute("SELECT key, value FROM store_meta"))["replies_base"]
    old = {(r[0], r[1]): r[2] for r in c.execute("SELECT DISTINCT rpl_id, claim_id, status_changed FROM reply_markers")}
    entries = check_markers(markers, c)
    try:
        c.execute("BEGIN")
        c.execute("DELETE FROM reply_markers")
        _write_markers(c, entries, base)
        new = {(r[0], r[1]): r[2] for r in c.execute("SELECT DISTINCT rpl_id, claim_id, status_changed FROM reply_markers")}
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK"); raise
    c.close()
    return sorted(k for k, v in new.items() if v == 1 and old.get(k) == 0)


def closure(c, claim_id):
    """The claims one work covers: a paper node with every claim reported in it; an effect with its paper node(s) and
    their claims; a claim with no paper (a legacy paper-level record) alone."""
    papers = {claim_id} if c.execute("SELECT scope FROM claims WHERE id=?", (claim_id,)).fetchone()[0] == "paper" else \
        {r[0] for r in c.execute("SELECT depends_on FROM depends WHERE claim_id=? AND relation='reported-in'", (claim_id,))}
    out = set(papers) | ({claim_id} if not papers else set())
    for p in papers:
        out |= {r[0] for r in c.execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='reported-in'", (p,))}
    return out


SA2_TRIGGER_NAMES = sorted(set(re.findall(r"CREATE TRIGGER (\w+)", TRIGGERS)))


def check(store):
    """Integrity of the SA-2 tables. Returns a list of problems (ids only)."""
    c = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
    bad = []
    have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
    bad += [f"trigger missing: {t}" for t in SA2_TRIGGER_NAMES if t not in have]
    for fid, text, h in c.execute("SELECT id, text, text_sha256 FROM findings"):
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != h:
            bad.append(f"finding {fid}: text_sha256 is not the sha256 of its text")
    for bid, s12, text in c.execute("SELECT block_id, sha12, text FROM blocks"):
        if hashlib.sha256(text.encode("utf-8")).hexdigest()[:12] != s12:
            bad.append(f"block {bid}@{s12}: sha12 is not its text's")
    for g, in c.execute("SELECT DISTINCT notice_group FROM paper_notices"):
        rows = c.execute("SELECT claim_id, kind, link, human_interventions_id FROM paper_notices WHERE notice_group=?",
                         (g,)).fetchall()
        cids = {r[0] for r in rows}
        if len({(k, l, h) for _, k, l, h in rows}) != 1:
            bad.append(f"notice group #{hashlib.sha256(g.encode()).hexdigest()[:8]}: rows differ in kind, link or lead row")
        want = set().union(*(closure(c, x) for x in cids))
        if cids != want or any(closure(c, x) != want for x in cids):
            bad.append(f"notice group #{hashlib.sha256(g.encode()).hexdigest()[:8]}: its claims are not exactly one work's claims (paper node and every claim in it)")
    for (fl,) in c.execute("SELECT DISTINCT flag FROM work_flags"):
        flagged = {r[0] for r in c.execute("SELECT claim_id FROM work_flags WHERE flag=?", (fl,))}
        for x in sorted(flagged):
            miss = closure(c, x) - flagged
            if miss:
                bad.append(f"work flag {fl} on {x}: also needed on {len(miss)} claim(s) of the same work")
    v = dict(c.execute("SELECT key, value FROM store_meta")).get("all_seven_d127_items", "")
    if v != "0:0":
        hid = v[2:] if v[:2] in ("0:", "1:") else ""
        ok = hid.isdigit() and c.execute(
            "SELECT 1 FROM human_interventions h WHERE h.id = ? AND h.what = ? AND h.claim_id IS NULL AND " + LEAD,
            (int(hid), "set all_seven_d127_items=" + v[0])).fetchone()
        if not ok:
            bad.append("the seven-items flag does not name a qualifying lead row")
    fk = c.execute("PRAGMA foreign_key_check").fetchall()
    bad += [f"foreign key: {r[0]} row {r[1]}" for r in fk if r[0] in
            ("reply_markers", "work_flags", "paper_notices", "ma5_gaps", "findings", "finding_checks")]
    for (aid,) in c.execute("SELECT DISTINCT attach_id FROM reply_markers WHERE attach_kind='claim'"):
        if c.execute("SELECT claim_type FROM claims WHERE id=?", (aid,)).fetchone()[0] == "concept":
            bad.append(f"marker on a concept's own page: {aid}")
    c.close()
    return bad


def compare(v04, v05):
    """Every v0.4 table, column and row is identical in v0.5 (store_meta: version keys and the logs line excepted;
    human_interventions only gains two columns); v0.4 indexes and triggers are kept."""
    a = sqlite3.connect(f"file:{v04}?mode=ro", uri=True)
    b = sqlite3.connect(f"file:{v05}?mode=ro", uri=True)
    bad = []
    for (t,) in a.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        cols = [r[1] for r in a.execute(f"PRAGMA table_info({t})")]
        q = f"SELECT {', '.join(cols)} FROM {t} ORDER BY rowid"
        ra, rb = a.execute(q).fetchall(), b.execute(q).fetchall()
        if t == "store_meta":
            skip = ("version", "built_from", "amendment", "logs")
            ra = [r for r in ra if r[0] not in skip]
            rb = [r for r in rb if r[0] in {x[0] for x in ra}]
        if ra != rb:
            bad.append(t)
    sa = set(a.execute("SELECT type, name, sql FROM sqlite_master WHERE type IN ('index','trigger')"))
    sb = set(b.execute("SELECT type, name, sql FROM sqlite_master WHERE type IN ('index','trigger')"))
    if not sa <= sb:
        bad.append("v0.4 indexes or triggers")
    a.close(); b.close()
    return bad


def scan_readers(files):
    """A lint only; the RR-1 §8.4 canary test is the real check."""
    return [f for f in files if "reply_markers" in open(f, encoding="utf-8", errors="replace").read()]


def selftest(v04):
    import contextlib, io
    cvdir = os.environ.get("CLAIM_VERSION_DIR", "/home/claude/disputes/v04")
    assert sha(os.path.join(cvdir, "claim_version.py")).startswith(CLAIM_VERSION_SHA), "claim_version.py is not v1.0"
    sys.path.insert(0, cvdir)
    import claim_version as cvm
    BASE = "https://replies.example.org/r/"
    with tempfile.TemporaryDirectory() as d:
        out = build(v04, os.path.join(d, "a"), BASE)
        assert sha(out) == sha(build(v04, os.path.join(d, "b"), BASE)), "build is not deterministic"
        assert compare(v04, out) == [], compare(v04, out)
        assert check(out) == []
        c = sqlite3.connect(out)
        new = ("reply_markers", "blocks", "work_flags", "paper_notices", "ma5_gaps", "findings", "finding_checks")
        assert all(c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == 0 for t in new)
        meta = dict(c.execute("SELECT key, value FROM store_meta"))
        assert meta["all_seven_d127_items"] == "0:0" and meta["replies_base"] == BASE and "not copied" in meta["logs"]
        eff = c.execute("SELECT id FROM claims WHERE scope='effect' ORDER BY id LIMIT 1").fetchone()[0]

        def refused(sql, args=()):
            try:
                c.execute(sql, args); return False
            except sqlite3.IntegrityError:
                return True

        def hi(claim, what, who="lead", ref="D999"):
            c.execute("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref) VALUES (?,?,?,?,?,?)",
                      (claim, who, what, "2026-12-07", "test", ref))
            return c.execute("SELECT MAX(id) FROM human_interventions").fetchone()[0]
        # the seven-items flag: every bypass refused; a new lead row with a D-number works, both ways
        assert refused("INSERT OR REPLACE INTO store_meta VALUES ('all_seven_d127_items','1:0')")
        assert refused("DELETE FROM store_meta WHERE key='all_seven_d127_items'")
        assert refused("UPDATE store_meta SET key='x' WHERE key='all_seven_d127_items'")
        assert refused("UPDATE store_meta SET value='z' WHERE key='replies_base'")
        h_agent = hi(None, "set all_seven_d127_items=1", who="agent")
        assert refused("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"1:{h_agent}",))
        h_noref = hi(None, "set all_seven_d127_items=1", ref="")
        assert refused("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"1:{h_noref}",))
        h1 = hi(None, "set all_seven_d127_items=1")
        c.execute("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"1:{h1}",))
        assert refused("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"0:{h1}",))   # no reuse
        h0 = hi(None, "set all_seven_d127_items=0")
        c.execute("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"0:{h0}",))      # off needs a row too
        assert refused("UPDATE human_interventions SET what='x' WHERE id=?", (h0,))
        assert refused("INSERT OR REPLACE INTO human_interventions (id, claim_id, who, what, ts, why, decision_ref) "
                       "VALUES (?, NULL, 'lead', 'x', 't', 'w', 'D1')", (h0,))
        assert refused("INSERT INTO human_interventions (id, claim_id, who, what, ts) VALUES (9223372036854775807, NULL, 'lead', 'x', 't')")
        h_bad = hi(None, "set all_seven_d127_items=1", ref="D9xyz free text")
        assert refused("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"1:{h_bad}",))
        assert refused("DELETE FROM human_interventions WHERE id=?", (h0,))
        # work flags: the lead's row for that claim and flag only; append-only
        h_other = hi(eff, "unrelated note")
        assert refused("INSERT INTO work_flags VALUES (?, 'student_unpublished', ?)", (eff, h_other))
        hf = hi(eff, "set work_flag student_unpublished")
        c.execute("INSERT INTO work_flags VALUES (?, 'student_unpublished', ?)", (eff, hf))
        assert refused("DELETE FROM work_flags") and refused("UPDATE work_flags SET claim_id='x'")
        assert refused("INSERT OR REPLACE INTO work_flags VALUES (?, 'student_unpublished', ?)", (eff, hf))
        c.commit()
        if len(closure(c, eff)) > 1:                          # A2: a flag must cover the whole work
            assert any("work flag" in p for p in check(out)), check(out)
        for x in sorted(closure(c, eff) - {eff}):
            hx = hi(x, "set work_flag student_unpublished")
            c.execute("INSERT INTO work_flags VALUES (?, 'student_unpublished', ?)", (x, hx))
        c.commit()
        assert not any("work flag" in p for p in check(out)), check(out)
        # notices: lead row per group; https only; append-only; check() wants every effect of a paper covered
        paper = c.execute("SELECT depends_on FROM depends WHERE relation='reported-in' ORDER BY depends_on LIMIT 1").fetchone()[0]
        effs = [r[0] for r in c.execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='reported-in'", (paper,))]
        hn = hi(paper, "notice NG-1")
        assert refused("INSERT INTO paper_notices VALUES ('PN-x',?, 'retraction','javascript:x',NULL,NULL,NULL,'NG-1',?)", (paper, hn))
        assert refused("INSERT INTO paper_notices VALUES ('PN-y',?, 'retraction','https://x.org/r',NULL,NULL,NULL,'NG-2',?)", (paper, hn))
        c.execute("INSERT INTO paper_notices VALUES ('PN-1',?, 'retraction','https://x.org/r',NULL,NULL,NULL,'NG-1',?)", (paper, hn))
        c.commit()
        assert any("exactly one work" in p for p in check(out)), check(out)
        v_before = cvm.claim_version(c, effs[0])
        for i, e in enumerate(effs):
            c.execute("INSERT INTO paper_notices VALUES (?,?, 'retraction','https://x.org/r',NULL,NULL,NULL,'NG-1',?)",
                      (f"PN-e{i}", e, hn))
        c.commit()
        assert check(out) == [], check(out)
        assert cvm.claim_version(c, effs[0]) != v_before, "a notice must change the effect's claim version"
        assert refused("DELETE FROM paper_notices") and refused("UPDATE paper_notices SET link='https://y.org/'")
        assert refused("INSERT OR REPLACE INTO paper_notices VALUES ('PN-1',?, 'correction','https://x.org/r',NULL,NULL,NULL,'NG-1',?)", (paper, hn))
        # A3: a notice on one effect alone (upward coverage) is caught
        if len(effs) >= 1:
            hn2 = hi(effs[0], "notice NG-2")
            c.execute("INSERT INTO paper_notices VALUES ('PN-z',?, 'correction','https://x.org/c',NULL,NULL,NULL,'NG-2',?)", (effs[0], hn2))
            c.commit()
            assert any("exactly one work" in p for p in check(out)) and not any("NG-2" in p for p in check(out)), check(out)
            for i, x in enumerate(sorted(closure(c, effs[0]) - {effs[0]})):
                c.execute("INSERT INTO paper_notices VALUES (?,?, 'correction','https://x.org/c',NULL,NULL,NULL,'NG-2',?)", (f"PN-z{i}", x, hn2))
            c.commit()
            assert check(out) == [] or all("NG" not in p for p in check(out)), check(out)
        for bad_link in ("'https://x.org/r'||char(13)", "'https://x.org/r'||char(1)", "'https://x.org/'||char(8238)||'r'"):
            assert refused(f"INSERT INTO paper_notices VALUES ('PN-cr',?, 'retraction',{bad_link},NULL,NULL,NULL,'NG-1',?)", (paper, hn))
        # ma5 gaps: mathematics claims only (none today)
        hm = hi(eff, "ma5 gap G1")
        assert refused("INSERT INTO ma5_gaps VALUES ('M-1', ?, 'G1', 'v1.6', ?)", (eff, hm))
        # findings and checks: never edited or deleted; a check binds to the finding's hash and version
        txt = "Table 2 appears to report a test statistic inconsistent with its p value."
        th = hashlib.sha256(txt.encode()).hexdigest()
        c.execute("INSERT INTO findings VALUES ('F-1', ?, 'statistical_inconsistency', ?, ?, 'v', 0)", (eff, txt, th))
        assert refused("UPDATE findings SET text='y'") and refused("DELETE FROM findings")
        assert refused("INSERT INTO finding_checks (finding_id, text_sha256, claim_version, verdict, report_sha256, checked_at)"
                       " VALUES ('F-1', ?, 'v', 'PASS', ?, 't')", ("0" * 64, "1" * 64))
        c.execute("INSERT INTO finding_checks (finding_id, text_sha256, claim_version, verdict, report_sha256, checked_at)"
                  " VALUES ('F-1', ?, 'v', 'PASS', ?, 't')", (th, "1" * 64))
        assert refused("UPDATE finding_checks SET verdict='FAIL'") and refused("DELETE FROM finding_checks")
        fcid = c.execute("SELECT MAX(id) FROM finding_checks").fetchone()[0]
        assert refused("INSERT OR REPLACE INTO finding_checks (id, finding_id, text_sha256, claim_version, verdict, report_sha256, checked_at)"
                       " VALUES (?, 'F-1', ?, 'v', 'FAIL', ?, 't')", (fcid, th, "2" * 64))
        assert refused("INSERT OR REPLACE INTO findings VALUES ('F-1', ?, 'statistical_inconsistency', 'new', ?, 'v', 0)", (eff, th))
        c.execute("INSERT INTO findings VALUES ('F-2', ?, 'risk_of_bias', 'other text', ?, 'v', 0)", (eff, "0" * 64))
        c.commit()
        assert any("F-2" in p for p in check(out))
        # blocks keep every version
        bj = os.path.join(d, "b.json")
        json.dump([{"block_id": "PROC-DSP-1", "text": "t1", "introduced_by": "D999"}], open(bj, "w"))
        _add_blocks(c, bj); c.commit()
        assert refused("UPDATE blocks SET text='x'") and refused("DELETE FROM blocks")
        s12 = c.execute("SELECT sha12 FROM blocks").fetchone()[0]
        assert refused("INSERT OR REPLACE INTO blocks VALUES ('PROC-DSP-1', ?, 'other', 'D1')", (s12,))
        c.close()
        # m1: a dropped trigger is reported
        dropped = os.path.join(d, "dropped.db"); shutil.copyfile(out, dropped)
        cd = sqlite3.connect(dropped); cd.execute("DROP TRIGGER seven_items_flag"); cd.commit(); cd.close()
        assert any("seven_items_flag" in p for p in check(dropped))
        # A4: build refuses an existing output
        try:
            build(v04, os.path.join(d, "a"), BASE); raise AssertionError("build over an existing store")
        except SystemExit:
            pass
        # markers: a DS-1-format id; attach points; status-changed by status and by history; paper node; concept refused
        con4 = sqlite3.connect(f"file:{v04}?mode=ro", uri=True)
        e1, st1 = con4.execute("SELECT c.id, c.status FROM claims c JOIN depends p ON p.claim_id=c.id AND p.relation='reported-in' "
                               "JOIN depends q ON q.claim_id=c.id AND q.relation='instance-of' WHERE c.scope='effect' "
                               "ORDER BY c.id LIMIT 1").fetchone()
        h1n = con4.execute("SELECT COALESCE(MAX(id),0) FROM history WHERE claim_id=?", (e1,)).fetchone()[0]
        hist_claim = con4.execute("SELECT h.claim_id, MIN(h.id) FROM history h JOIN claims c ON c.id=h.claim_id "
                                  "WHERE h.status_changed=1 AND c.status IS NOT NULL AND c.claim_type <> 'concept' "
                                  "GROUP BY h.claim_id ORDER BY h.claim_id LIMIT 1").fetchone()
        hc_status = con4.execute("SELECT status FROM claims WHERE id=?", (hist_claim[0],)).fetchone()[0]
        pnode = con4.execute("SELECT id FROM claims WHERE scope='paper' ORDER BY id LIMIT 1").fetchone()[0]
        con_id = con4.execute("SELECT id FROM claims WHERE claim_type='concept' ORDER BY id LIMIT 1").fetchone()[0]
        con4.close()
        R = "RPL-2026-0001-0a1b2c3d-v1"
        good = [{"rpl_id": R, "claim_id": e1, "role": "author", "claim_version": f"{e1}@h{h1n}:{'a' * 12}",
                 "status_at_writing": st1},
                {"rpl_id": R, "claim_id": hist_claim[0], "role": "author",
                 "claim_version": f"{hist_claim[0]}@h{hist_claim[1] - 1}:{'a' * 12}", "status_at_writing": hc_status},
                {"rpl_id": R, "claim_id": pnode, "role": "author", "claim_version": f"{pnode}@h0:{'a' * 12}",
                 "status_at_writing": None}]
        mk = os.path.join(d, "m.json"); json.dump(good, open(mk, "w"))
        out3 = build(v04, os.path.join(d, "c"), BASE, markers=mk)
        c3 = sqlite3.connect(out3)
        got = {(r[0], r[1]): r[2] for r in c3.execute("SELECT DISTINCT claim_id, attach_kind, status_changed FROM reply_markers")}
        assert {(e1, "claim"), (e1, "paper_listing"), (e1, "concept_finding")} <= set(got), got
        assert got[(e1, "claim")] == 0 and got[(hist_claim[0], "claim")] == 1 and got[(pnode, "claim")] == 0, got
        assert {r[0] for r in c3.execute("SELECT DISTINCT link FROM reply_markers")} == {BASE + R + ".html"}
        assert [r[1] for r in c3.execute("PRAGMA table_info(reply_markers)")] == \
            ["rpl_id", "claim_id", "attach_kind", "attach_id", "role", "claim_version", "status_changed", "link", "ord"]
        assert sorted({r[0] for r in c3.execute("SELECT ord FROM reply_markers")}) == [0, 1, 2]
        c3.close()
        assert check(out3) == []
        # in-place update: the 0 -> 1 list; other tables untouched
        snap = lambda: {t: sqlite3.connect(out3).execute(f"SELECT * FROM {t}").fetchall() for t in ("claims", "history", "store_meta")}
        before = snap()
        changed = [dict(good[0], status_at_writing="Disfavored" if st1 != "Disfavored" else "Robust")] + good[1:]
        json.dump(changed, open(mk, "w"))
        assert update_markers(out3, mk) == [(R, e1)]
        assert snap() == before
        # refusals, with no text in the message
        CANARY = "The authors lied about Table 2"
        g0 = good[0]
        bads = [dict(g0, **{CANARY: "x"}), dict(g0, text=CANARY), {k: v for k, v in g0.items() if k != "role"},
                dict(g0, role="lawyer"), dict(g0, rpl_id="RPL-x-y-v1"), dict(g0, rpl_id=R + "\n"),
                dict(g0, rpl_id="RPL-2026-0001-0a1b2c3d-v١"), dict(g0, claim_version="EFF-x@h1:" + "a" * 12),
                dict(g0, claim_version=f"{e1}@h{h1n + 999}:{'a' * 12}"), dict(g0, status_at_writing=CANARY),
                dict(good[2], status_at_writing="Robust"),
                dict(g0, claim_id=con_id, claim_version=f"{con_id}@h0:{'a' * 12}"),
                dict(g0, link="https://evil.example/x"), dict(g0, rpl_id="RPL-2026-0001-0a1b2c3d-v0"),
                dict(g0, status_at_writing=[CANARY])]
        for b in bads:
            json.dump([b], open(mk, "w"))
            if os.path.exists(os.path.join(d, "f", "store.db")):
                os.remove(os.path.join(d, "f", "store.db"))
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    build(v04, os.path.join(d, "f"), BASE, markers=mk)
                raise AssertionError("markers not refused")
            except SystemExit as ex:
                assert CANARY not in str(ex) and "lied" not in str(ex), str(ex)
        # concept-evidence match on paper_doi
        tmp4 = os.path.join(d, "v04copy.db"); shutil.copyfile(v04, tmp4)
        cc = sqlite3.connect(tmp4)
        pd = cc.execute("SELECT paper_doi FROM claims WHERE id=?", (e1,)).fetchone()[0]
        cc.execute("INSERT INTO concept_evidence (id, concept_id, doi) VALUES ('CE-TEST', NULL, ?)", ("https://doi.org/" + pd.upper(),))
        assert ("concept_evidence", "CE-TEST") in attach_points(cc, e1)
        cc.close()
        p1 = os.path.join(d, "ok.py"); open(p1, "w").write("SELECT * FROM claims\n")
        p2 = os.path.join(d, "bad.py"); open(p2, "w").write("SELECT * FROM reply_markers\n")
        assert scan_readers([p1, p2]) == [p2]
    print("build_store_v05 selftest: PASS (v1.3: claim_version tied to its claim on the table; links printable ASCII only; group labels hashed in check output; flag row verified by check; v1.2: INSERT OR REPLACE refused on every append-only table; flags and notices cover a whole work; dropped triggers reported; build never overwrites; v1.1: deterministic; v0.4 tables, rows, indexes and triggers unchanged; history "
          "ids unchanged; tables empty at build; seven-items flag: every bypass refused, needs a new lead row with a "
          "D-number, both ways; human_interventions, findings, checks, flags, notices, gaps, blocks append-only; checks "
          "bind to the finding's hash and version; check() catches a wrong text hash and an uncovered effect; a notice "
          "changes the effects' versions; markers: DS-1 ids, derived links, file order kept, attach points incl. "
          "paper_doi match, status-changed by status and by history, paper node null, concept refused, in-place update "
          "with the 0->1 list and other tables untouched; no text or key names in errors)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if a[0] == "selftest":
        selftest(a[1])
    elif a[0] == "build":
        print(build(a[1], a[2], opt("--replies-base"), opt("--markers"), opt("--blocks")))
    elif a[0] == "markers":
        for r, cid in update_markers(a[1], a[2]):
            print(f"status changed since writing: {r} {cid}")
        print("markers updated")
    elif a[0] == "add-blocks":
        c = _v05(a[1]); _add_blocks(c, a[2]); c.commit(); c.close(); print("blocks added")
    elif a[0] == "check-markers":
        print(f"{len(check_markers(a[1]))} entries: keys and formats OK")
    elif a[0] == "check":
        p = check(a[1]); print("\n".join(p) or "check: OK"); sys.exit(1 if p else 0)
    elif a[0] == "scan-readers":
        hits = scan_readers(a[1:])
        print("\n".join("NAMES reply_markers: " + h for h in hits) or "no packet builder names reply_markers")
        sys.exit(1 if hits else 0)
    else:
        raise SystemExit(__doc__)
