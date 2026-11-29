#!/usr/bin/env python3
"""C1 script: export the F4 gate's pattern file from the firewalled store (SA-1 section 6; GA-1 v2).

  fw_export_patterns.py <firewalled/c1.db> <out PATTERNS.json>

The only route by which funder-specific text reaches the gate. Reads c1.db read-only and writes
{"payload": {...}, "sha256": sha256 of the canonical payload JSON}. Deterministic (no clock).
Run after any change to f6_flags, register_wording, agreement_terms, funders or entity_lists,
and before every gated run; the run log records the pattern file's hash.
"""
import hashlib, json, sqlite3, sys


def export(db, out):
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    q = lambda sql: sorted({r[0] for r in c.execute(sql) if r[0] and str(r[0]).strip()})
    payload = {
        "format": "GA-1 v2 pattern file",
        "n_funders": c.execute("SELECT count(*) FROM funders").fetchone()[0],
        "f6_texts": q("SELECT flag_text FROM f6_flags"),
        "register_wording": q("SELECT text FROM register_wording"),
        "agreement_terms": q("SELECT text FROM agreement_terms"),
        "agreement_amounts": q("SELECT amount FROM agreement_terms WHERE amount IS NOT NULL"),
        "entity_names": sorted(set(q("SELECT entity FROM entity_lists")) | set(q("SELECT name_variant FROM entity_lists"))),
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    doc = {"payload": payload, "sha256": hashlib.sha256(canon).hexdigest()}
    json.dump(doc, open(out, "w"), indent=1, sort_keys=True)
    return doc["sha256"]


if __name__ == "__main__":
    if len(sys.argv) != 3: print(__doc__); sys.exit(3)
    print(export(sys.argv[1], sys.argv[2]))
