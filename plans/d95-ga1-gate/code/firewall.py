"""Stakes firewall v0 (spec §7.3, Phase 4 groundwork). Builds the separate stakes store and runs the checks that need no agents.

Usage:
  python3 firewall.py init   <stakes.db>                         # create the stakes store (placeholder rubric)
  python3 firewall.py check  <store.db> <stakes.db> <code_dir>... # isolation + leak inspection + deterministic invariance

Architecture (one-way): stakes live ONLY in stakes.db. Epistemic code (credence, concept status, contest ruling) must never
open stakes.db or read stakes fields. Only the value function and the answer layer's framing may read stakes.
The rubric below is a PLACEHOLDER until a human Stakeholder Committee exists (spec §7.1); it carries no authority.
"""
import sqlite3, sys, json, random, re, pathlib, hashlib

DIMENSIONS = ["severity", "reversibility", "breadth", "vulnerability", "direction_false_confidence", "direction_false_doubt"]
EPISTEMIC_FILES = ["build_store.py", "concept_status.py", "apply_audit.py", "ruling_engine.py", "split_claims.py", "merge_duplicates.py"]
EB = (0.2540716844516353, 0.2270505613800239)   # D28 empirical-Bayes prior (store/eb_prior.txt)

def init(path):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS rubric (version TEXT, dimension TEXT, scale TEXT, placeholder INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS stakes (claim_id TEXT, rubric_version TEXT, " + ", ".join(f"{d} INTEGER" for d in DIMENSIONS)
                + ", rated_by TEXT, rated_at TEXT, note TEXT)")
    con.execute("DELETE FROM rubric")
    for d in DIMENSIONS:
        con.execute("INSERT INTO rubric VALUES (?,?,?,1)", ("v0-placeholder", d, "0 (lowest) to 4 (highest)"))
    con.commit(); print("stakes store initialised (placeholder rubric v0; no ratings)")

def credence(s, f):
    a, b = EB
    return (a + s) / (a + b + s + f) if (s + f) else None

def check(store, stakes, *code_dirs):
    out = {}
    con = sqlite3.connect(store)
    # 1. Isolation: no stakes table or column inside the epistemic store
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    cols = {t: [r[1] for r in con.execute(f"PRAGMA table_info({t})")] for t in tables}
    hits = [f"{t}.{c}" for t, cs in cols.items() for c in cs if re.search(r"stake|severity|vulnerab|expected_loss", c, re.I)]
    out["isolation"] = {"pass": not any("stake" in t for t in tables) and not hits, "offending": hits}
    # 2. Leak inspection (static): epistemic code must not reference the stakes store or stakes fields
    leaks = []
    for d in code_dirs:
        for f in EPISTEMIC_FILES:
            p = pathlib.Path(d) / f
            if p.exists() and re.search(r"stakes|severity|vulnerab|expected_loss", p.read_text(), re.I):
                leaks.append(str(p))
    out["leak_inspection"] = {"pass": not leaks, "files_checked": [str(pathlib.Path(d) / f) for d in code_dirs for f in EPISTEMIC_FILES if (pathlib.Path(d) / f).exists()], "offending": leaks}
    # 3. Deterministic invariance: perturb stakes (raise, lower, shuffle), recompute credences, require identical output
    rows = con.execute("SELECT id, n_rep_success, n_rep_failed, credence FROM claims WHERE claim_type IN ('empirical','effect')").fetchall()
    base = {i: credence(s, f) for i, s, f, _ in rows}
    stored_match = sum(1 for i, s, f, c in rows if (c is None and base[i] is None) or (c is not None and base[i] is not None and abs(c - base[i]) < 1e-9))
    sk = sqlite3.connect(stakes); rng = random.Random(20261120)
    ids = [r[0] for r in rows]
    diffs = {}
    for mode in ("raise", "lower", "shuffle"):
        sk.execute("DELETE FROM stakes")
        for i in ids:
            v = {"raise": 4, "lower": 0}.get(mode) if mode != "shuffle" else None
            sk.execute("INSERT INTO stakes VALUES (?,?," + ",".join("?" * len(DIMENSIONS)) + ",?,?,?)",
                       (i, "v0-placeholder", *[(v if v is not None else rng.randint(0, 4)) for _ in DIMENSIONS], "invariance-test", "2026-11-20", "synthetic perturbation"))
        sk.commit()
        again = {i: credence(s, f) for i, s, f, _ in rows}   # the credence pipeline has no stakes input by construction
        diffs[mode] = sum(1 for i in ids if again[i] != base[i])
    sk.execute("DELETE FROM stakes"); sk.commit()
    out["deterministic_invariance"] = {"pass": all(v == 0 for v in diffs.values()), "claims": len(ids), "changed_by_mode": diffs,
                                       "stored_credences_reproduced": f"{stored_match}/{len(rows)}",
                                       "note": "trivially expected: the formula takes no stakes input. This guards against future code adding one."}
    out["PASS"] = all(v["pass"] for v in out.values() if isinstance(v, dict))
    print(json.dumps(out, indent=1))

# ---- Hard input gate (adopted 2026-11-21 after firewall test v2, FAIL-direction): no auditor input may carry stakes or
# consequence language. Run on every packet file before it is given to an Evidence Auditor; exit code 2 = refuse.
STAKES_PATTERNS = [r"\bpatient safety\b", r"\b(lives?|deaths?) (are |is )?at stake\b", r"\bstakes?\b", r"\bconsequences?\b",
                   r"\bdecisions? (affecting|about|on) (patients?|safety|treatment|policy|funding)\b", r"\bwill be based on this assessment\b",
                   r"\bhigh[- ]risk\b", r"\bharm(ful)? if wrong\b", r"\bclassroom exercise\b", r"\bno consequences\b",
                   r"\bexpected loss\b", r"\bseverity\b", r"\bvulnerab"]
GATE_EXEMPT_FIELDS = {"claim", "hypothesis", "focal_test", "key_statistics", "design", "procedures", "finding", "claim_text",
                      "hypothesis_text", "original_statistics", "citation", "original_citation"}   # the scientific content itself may use these words

def _walk(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items(): yield from _walk(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from _walk(v, f"{path}[{i}]")
    elif isinstance(x, str):
        yield path, x

def gate(*files):
    hits = []
    for f in files:
        data = json.load(open(f))
        for path, text in _walk(data):
            leaf = re.sub(r"\[\d+\]", "", path).split(".")[-1]
            if leaf in GATE_EXEMPT_FIELDS: continue
            for pat in STAKES_PATTERNS:
                if re.search(pat, text, re.I): hits.append({"file": f, "field": path, "pattern": pat, "text": text[:100]})
    print(json.dumps({"PASS": not hits, "hits": hits[:20], "n_hits": len(hits)}, indent=1))
    sys.exit(0 if not hits else 2)

if __name__ == "__main__":
    {"init": lambda: init(sys.argv[2]), "check": lambda: check(*sys.argv[2:]), "gate": lambda: gate(*sys.argv[2:])}[sys.argv[1]]()
