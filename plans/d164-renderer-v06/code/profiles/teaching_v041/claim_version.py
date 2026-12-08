#!/usr/bin/env python3
"""claim_version: one read-only definition of a claim's version (RR-1 §4, D150).

  claim_version(con, claim_id) = "<claim id>@h<largest history.id for the claim, or 0>:<12 hex>"

The 12 hex are the first 12 of the sha256 of the canonical JSON of:
  - the claim's row in `claims` (every column except `updated_at`);
  - its `evidence` rows (every column), ordered by id;
  - for a concept, its `concept_evidence` rows (every column), ordered by id;
  - its SA-2 `paper_notices` and `ma5_gaps` rows (every column), ordered by id, once those tables
    exist (until then they are recorded as absent, and no retraction-based or mathematical finding
    passes the review gate, RR-1 §4).

Used by the dispute store's `reply-version`, and (later) the renderer's review gate, FC-F packets and
`human_interventions` binding, so that all of them agree. Opens nothing for writing. Standard library only.

  claim_version.py STORE_DB CLAIM_ID [CLAIM_ID ...]   prints one line per claim
  claim_version.py selftest
"""
import hashlib
import json
import re
import sqlite3
import sys

VERSION = "1.0"
FORMAT_RE = re.compile(r"^([A-Z][A-Za-z0-9-]{1,40})@h(\d+):([0-9a-f]{12})$")
OPTIONAL_TABLES = ("paper_notices", "ma5_gaps")


def _tables(con):
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _rows(con, sql, args):
    cur = con.execute(sql, args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def claim_version(con, claim_id):
    tabs = _tables(con)
    row = _rows(con, "SELECT * FROM claims WHERE id = ?", (claim_id,))
    if not row:
        raise KeyError(f"no claim {claim_id}")
    row = {k: v for k, v in row[0].items() if k != "updated_at"}
    doc = {"claim": row,
           "evidence": _rows(con, "SELECT * FROM evidence WHERE claim_id = ? ORDER BY id", (claim_id,))}
    if row.get("claim_type") == "concept" and "concept_evidence" in tabs:
        doc["concept_evidence"] = _rows(con, "SELECT * FROM concept_evidence WHERE concept_id = ? ORDER BY id",
                                        (claim_id,))
    for t in OPTIONAL_TABLES:
        doc[t] = (_rows(con, f"SELECT * FROM {t} WHERE claim_id = ? ORDER BY id", (claim_id,))
                  if t in tabs else "absent")
    h = con.execute("SELECT COALESCE(MAX(id), 0) FROM history WHERE claim_id = ?", (claim_id,)).fetchone()[0]
    digest = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                       default=str).encode("utf-8")).hexdigest()
    return f"{claim_id}@h{h}:{digest[:12]}"


def parse(v):
    """(claim_id, history_number, digest12) or None."""
    m = FORMAT_RE.match(v or "")
    return (m.group(1), int(m.group(2)), m.group(3)) if m else None


def selftest():
    con = sqlite3.connect(":memory:")
    con.executescript("""
CREATE TABLE claims (id TEXT PRIMARY KEY, statement TEXT, claim_type TEXT, status TEXT, updated_at TEXT);
CREATE TABLE evidence (id INTEGER PRIMARY KEY, claim_id TEXT, outcome TEXT, content_score REAL);
CREATE TABLE concept_evidence (id INTEGER PRIMARY KEY, concept_id TEXT, conclusion TEXT);
CREATE TABLE history (id INTEGER PRIMARY KEY, claim_id TEXT, field TEXT, status_changed INTEGER);
INSERT INTO claims VALUES ('CT-A-1','x','effect','Contested','2026-01-01'), ('CT-B-1','y','concept','Supported','2026-01-01');
INSERT INTO evidence VALUES (1,'CT-A-1','failed',0.5);
INSERT INTO concept_evidence VALUES (1,'CT-B-1','supports');
INSERT INTO history VALUES (7,'CT-A-1','status',1);
""")
    v1 = claim_version(con, "CT-A-1")
    assert parse(v1) and parse(v1)[1] == 7, v1
    con.execute("UPDATE claims SET updated_at='2027-01-01' WHERE id='CT-A-1'")
    assert claim_version(con, "CT-A-1") == v1, "updated_at must not change the version"
    con.execute("UPDATE evidence SET content_score=0.6 WHERE id=1")
    v2 = claim_version(con, "CT-A-1")
    assert v2 != v1 and parse(v2)[1] == 7, "any evidence column changes the version"
    c1 = claim_version(con, "CT-B-1")
    assert parse(c1)[1] == 0
    con.execute("UPDATE concept_evidence SET conclusion='null' WHERE id=1")
    assert claim_version(con, "CT-B-1") != c1, "concept evidence changes a concept's version"
    con.execute("CREATE TABLE paper_notices (id INTEGER PRIMARY KEY, claim_id TEXT, kind TEXT, link TEXT)")
    v3 = claim_version(con, "CT-A-1")
    assert v3 != v2, "a new optional table changes 'absent' to []"
    con.execute("INSERT INTO paper_notices VALUES (1,'CT-A-1','retraction','https://example.org/r')")
    assert claim_version(con, "CT-A-1") != v3, "a retraction notice changes the version"
    con.execute("INSERT INTO history VALUES (9,'CT-A-1','status',1)")
    assert parse(claim_version(con, "CT-A-1"))[1] == 9
    assert parse("CT-A-1@h3:abc") is None and parse("x@h1:0123456789ab") is None
    try:
        claim_version(con, "CT-NONE-1")
        raise AssertionError("unknown claim must raise")
    except KeyError:
        pass
    print("claim_version selftest: PASS (format; updated_at ignored; evidence, concept evidence, notices and "
          "history change it; unknown claim refused)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "selftest":
        selftest()
    else:
        con = sqlite3.connect(f"file:{a[0]}?mode=ro", uri=True)
        for cid in a[1:]:
            print(claim_version(con, cid))
