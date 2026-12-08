"""Scope-aware answer renderer (spec §8; D29). v0.4: contested-claim block for concepts with an open contest (D45).

Rules:
  - A paper node is an index, never a claim: its findings are shown, not a paper-level status.
  - A concept node has no status of its own until concept-level evidence exists; its instances are listed,
    each with its scope, and the answer says the concept is unassessed.
  - A narrow claim's status is never reported as the status of a broader concept.

v0.4.1 (DRAFT, 2026-12-07; RR-1 D150 §5, §6; TA-1 C2): v0.4 plus the RPL-… block (one line per respondent: whether a
reply is on record, its link, the role, the claim version, whether the status has changed since), the students
rule and findings behind the review gate, through rr1_display.py (byte-identical to the site's). With no markers,
flags or findings its output is identical to v0.4's. Runs 1-5 and AG1 keep v0.4 (profiles/answer.py).

Usage: python3 answer.py <store.db> <search text or DOI>
"""
import sqlite3, sys, os as _os0
sys.path.insert(0, _os0.path.dirname(_os0.path.abspath(__file__)))
import rr1_display as rr1  # noqa: E402
import wording_check as _wc  # noqa: E402

VERSION = "0.4.1"
# Check mode for the release screen (wording_screen.py), as the site renderer's: source text is wrapped in private-use
# sentinels and blanked before W1/W6 run. Off by default; when off, SRC returns its argument unchanged.
_OPEN, _CLOSE = "\ue000", "\ue001"
CHECK_MODE = False
def SRC(x):
    if not CHECK_MODE or x in (None, ""):
        return x
    x = str(x)
    if _OPEN in x or _CLOSE in x:
        raise ValueError("source text contains a check-mode sentinel character")
    return f"{_OPEN}{x}{_CLOSE}"
def masked(text):
    import re as _re
    out = _re.sub(_OPEN + r"[^" + _OPEN + _CLOSE + r"]*" + _CLOSE, lambda m: " " * len(m.group(0)), text)
    if _OPEN in out or _CLOSE in out:
        raise ValueError("unbalanced check-mode sentinels")
    return out


def _stmt(con, eid, stmt):
    """v0.4's finding line text: the first 230 characters. The heading (before " — ") is the project's; what follows
    is the source's result passage (masked in check mode). For flagged student work only the heading is shown (RV-16)."""
    if rr1.work_flagged(con, eid):
        return stmt.split(" — ")[0].strip()
    head, sep, rest = stmt[:230].partition(" — ")
    return f"{head}{sep}{SRC(rest)}"

def line(cred):
    return f"credence {cred:.0%} that a new well-powered replication succeeds" if cred is not None else "no clean replication yet"

def record(s, f, o):
    return f"{s} successful, {f} failed" + (f", {o} mixed/uninformative" if o else "")

def effect_block(con, eid, indent="  ", host=None, host_kind=None):
    stmt, status, cred, s, f, o, ref = con.execute(
        "SELECT statement, status, credence, n_rep_success, n_rep_failed, n_rep_other, orig_ref FROM claims WHERE id = ?", (eid,)).fetchone()
    out = [f"{indent}• [effect] {_stmt(con, eid, stmt)}", f"{indent}  {status} — {line(cred)}; replications: {record(s, f, o)}"]
    if s + f == 1:
        out.append(f"{indent}  (single replication — one line of evidence)")
    if host is not None:
        out += rr1.reply_lines(con, host_kind, host, eid, indent + "  ")
    return out


def listed(con, kids, host, host_kind, limit=8):
    named = rr1.reply_named_ids(con, host, host_kind)
    shown = [k for i, k in enumerate(kids) if i < limit or k in named]
    return shown, len(kids) - len(shown)


def tail(con, cid, indent=""):
    """Findings behind the gate, then the claim's markers. The teaching agent has no build step, so a finding that
    stops the site build is withheld here with one line instead of failing the agent's tool (RV-16)."""
    try:
        lines = rr1.finding_lines(con, cid, _wc.check, indent)
    except SystemExit:
        lines = [f"{indent}A finding about this claim is withheld until a problem in it is fixed."]
    return lines + rr1.reply_lines(con, "claim", cid, cid, indent)

def describe_criterion(c):
    """Plain-language rendering of one structured settlement criterion (contest definitions v1.4)."""
    cond = c.get("condition") or {}
    if cond.get("kind") == "ci_within":
        res = f"its 95% CI for {c.get('metric', 'the effect')} lies entirely within [{cond.get('lower')}, {cond.get('upper')}]"
    else:
        side = "above" if cond.get("direction") == "positive" else "below"
        res = f"its 95% CI for {c.get('metric', 'the effect')} lies entirely {side} {cond.get('value', 0)}"
    if c.get("design") == "prereg_meta":
        what = f"a preregistered meta-analysis of preregistered studies (total N ≥ {c.get('min_n'):,}, at least half new data)"
    else:
        what = f"a preregistered multi-site test (≥ {c.get('min_sites')} sites, N ≥ {c.get('min_n'):,})"
    n = c.get("min_count", 1)
    lead = what if n == 1 else f"{n} independent results, each from {what}"
    feats = c.get("required_features") or []
    tail = ("; it must also: " + "; ".join(feats)) if feats else ""
    return f"{lead} where {res}{tail}"

def contest_block(con, cid):
    """Spec §8 for contested claims: type, credence split, crux, what would settle it, status. Reports the contest
    about the GENERAL claim only; never as the status of the concept or of any finding."""
    try:
        row = con.execute("SELECT record_json, criteria_sha256 FROM contests WHERE claim_id = ?", (cid,)).fetchone()
    except Exception:
        return []
    if not row:
        return []
    import json as _j
    r, h = _j.loads(row[0]), row[1] or ""
    split = r.get("credence_split") or {}
    out = [f"Open contest {r['contest_id']} about the general claim ({r['type']}; registered {r['registered_at']}; settlement criteria sealed {h[:12]}…):"]
    if r["type"] == "value-laden":
        out.append("  Permanently contested: this turns on how to weigh values, so no study can settle it. The tradeoffs are reported, not a verdict.")
        return out
    if split:
        out.append(f"  Evidence-weighted credence split on the general claim: {split.get('for', 0):.0%} for / {split.get('against', 0):.0%} against "
                   "(an assessment of current evidence, not a ruling).")
    out.append(f"  Crux: {r.get('crux', '').strip()}")
    out.append("  What would settle it (only evidence first public after registration counts):")
    crits = r.get("settlement_criteria", [])
    for c in crits:
        mates = [m.get("id") for m in crits if c.get("group") and m.get("group") == c.get("group") and m is not c]
        joint = f" Counts only together with {', '.join(mates)}, each met by a different study." if mates else ""
        out.append(f"    · {'For' if c.get('outcome') == 'for' else 'Against'} ({c.get('id')}): {describe_criterion(c)}.{joint}"
                   + (" Long-run route: needs more preregistered studies than the field has produced so far." if c.get("horizon") == "long_run" else ""))
    rulings = r.get("rulings") or []
    out.append("  Ruling so far: none; no qualifying evidence has appeared." if not rulings else f"  Rulings: {len(rulings)} (latest: {rulings[-1].get('ruling')}).")
    out.append(f"  Sign convention: {r.get('sign_convention', '')}")
    out.append("  The contest concerns the general claim only; the specific findings below keep their own statuses.")
    return out

def render(con, cid):
    ctype, stmt, ref, status, cred, s, f, o, concept = con.execute(
        "SELECT claim_type, statement, orig_ref, status, credence, n_rep_success, n_rep_failed, n_rep_other, concept FROM claims WHERE id = ?",
        (cid,)).fetchone()
    if ctype == "concept":
        kids = [r[0] for r in con.execute("SELECT claim_id FROM depends WHERE depends_on = ? AND relation = 'instance-of'", (cid,))]
        st = [con.execute("SELECT status FROM claims WHERE id = ?", (k,)).fetchone()[0] for k in kids]
        summary = ", ".join(f"{st.count(x)} {x.lower()}" for x in ("Robust", "Supported", "Contested", "Disfavored", "Pending") if st.count(x))
        try:
            claim, scope_note, snote = con.execute("SELECT concept_claim, scope_note, status_note FROM claims WHERE id = ?", (cid,)).fetchone()
            cev = con.execute("SELECT type, citation, year, k, n, estimate, direction, conclusion, verified, counts, coding_note, id, doi FROM concept_evidence "
                              "WHERE concept_id = ? ORDER BY CASE type WHEN 'multisite' THEN 0 WHEN 'meta_bias_corrected' THEN 1 ELSE 2 END, year",
                              (cid,)).fetchall()
        except sqlite3.OperationalError:
            claim, scope_note, snote, cev = None, None, None, []
        out = [f"Concept: {SRC(stmt)}" + (f"\nGeneral claim: {claim}" if claim else "")]
        if cev:
            labels = {"multisite": "multi-site test", "meta_bias_corrected": "bias-corrected meta-analysis", "meta_naive": "meta-analysis (uncorrected)"}
            out.append(f"Status: {status} — from concept-level evidence only:")
            for t, cit, yr, k, n, est, d, concl, ver, counts, cnote, ceid, cdoi in cev:
                try:
                    lab = rr1.cited_label(con, cdoi)             # students rule on every page (RV-1)
                except SystemExit:                               # a flagged work with no DOI: withhold, never crash (C-3)
                    lab = "citation withheld"
                if lab:                                          # keep the identifier within v0.4's 60 characters (C-2)
                    cit = lab if lab == "citation withheld" else rr1.shorten_label(lab, 60)
                size = ", ".join(x for x in (f"k={k}" if k else "", f"N={n}" if n else "") if x)
                out.append(f"  · {labels.get(t, t)} ({SRC((cit or '')[:60])}{', ' + str(yr) if yr else ''}{'; ' + size if size else ''}): "
                           f"{d}; {SRC((est or '')[:160])}" + ("" if ver else "  [not verified against source]")
                           + ("" if counts else f"\n      not counted toward status ({cnote})"))
                out += rr1.reply_lines(con, "concept_evidence", str(ceid), None, "      ")
            if snote:
                out.append(f"  Caution — {snote}.")
            if status == "Commonly held":
                out.append("  Note: only uncorrected meta-analytic support; the general claim has not been stress-tested.")
        else:
            out.append("Status: unassessed at the concept level. The findings below are specific tests; they do not by "
                       "themselves establish or refute the general phenomenon.")
        out += contest_block(con, cid)
        out.append(f"Specific findings in the store: {len(kids)} ({summary})")
        shown, rest = listed(con, kids, cid, "concept_finding")
        for k in shown:
            out += effect_block(con, k, host=cid, host_kind="concept_finding")
        if rest:
            out.append(f"  … and {rest} more")
        out += tail(con, cid)
        return "\n".join(out)
    if ctype == "paper":
        kids = [r[0] for r in con.execute("SELECT claim_id FROM depends WHERE depends_on = ? AND relation = 'reported-in'", (cid,))]
        name = rr1.work_label(con, cid) if rr1.work_flagged(con, cid) else (ref or stmt)
        out = [f"Paper: {SRC(name)}", f"This paper reports {len(kids)} separately tested findings"
               + (f" (concept: {SRC(concept)})" if concept else "") + ". No single status applies to the paper:"]
        shown, rest = listed(con, kids, cid, "paper_listing")
        for k in shown:
            out += effect_block(con, k, host=cid, host_kind="paper_listing")
        if rest:
            out.append(f"  … and {rest} more")
        out += tail(con, cid)
        return "\n".join(out)
    if ctype == "effect":
        out = [f"Source: {SRC(rr1.work_label(con, cid) if rr1.work_flagged(con, cid) else ref)}"] + effect_block(con, cid, indent="") + ([f"Concept: {SRC(concept)} (this is one specific test of it)"] if concept else [])
        try:
            ct = con.execute("SELECT c.id FROM contests c JOIN depends d ON d.depends_on = c.claim_id "
                             "WHERE d.claim_id = ? AND d.relation = 'instance-of' AND c.status = 'open'", (cid,)).fetchone()
        except sqlite3.OperationalError:
            ct = None
        if ct:
            out.append(f"Note: the concept's general claim is under open contest {ct[0]}. That contest, its credence split and its "
                       "criteria concern the general claim only; they do not change this finding's status.")
        out += tail(con, cid)
        return "\n".join(out)
    flagged = rr1.work_flagged(con, cid)
    out = [f"Claim (paper-level, not yet split into findings): {SRC(rr1.work_label(con, cid) if flagged else stmt)}",
           f"Original: {SRC(rr1.work_label(con, cid) if flagged else ref)}",
           f"Status: {status} — {line(cred)}; replications: {record(s, f, o)}",
           "Caution: this record has not been split into the specific findings its replications tested; treat it as "
           "describing those tests only, not the paper's topic in general."]
    out += tail(con, cid)
    return "\n".join(out)

if __name__ == "__main__":
    con = sqlite3.connect(sys.argv[1]); q = sys.argv[2]
    rows = con.execute("""SELECT id FROM claims WHERE orig_doi = ? OR statement LIKE ? OR concept LIKE ?
                          ORDER BY CASE claim_type WHEN 'concept' THEN 0 WHEN 'paper' THEN 1 WHEN 'effect' THEN 3 ELSE 2 END,
                                   n_rep_success + n_rep_failed DESC LIMIT 3""", (q, f"%{q}%", f"%{q}%")).fetchall()
    print("\n\n".join(render(con, r[0]) for r in rows) or "No matching claim in the store.")
