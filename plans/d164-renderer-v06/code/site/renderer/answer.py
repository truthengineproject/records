"""Scope-aware answer renderer (spec §8; D29). v0.4: contested-claim block for concepts with an open contest (D45).
v0.5 (DRAFT, 2026-12-05, site stage 1; not ratified, needs a scope audit; used only by the draft site): a "What
would change it" line for findings and paper-level claims, computed from the store's status rule; one for concepts;
full citations and estimates; a finding shown by its own description only (the source's result passage is not
reproduced).

Rules:
  - A paper node is an index, never a claim: its findings are shown, not a paper-level status.
  - A concept node has no status of its own until concept-level evidence exists; its instances are listed,
    each with its scope, and the answer says the concept is unassessed.
  - A narrow claim's status is never reported as the status of a broader concept.

v0.6 (DRAFT, 2026-12-07; RR-1 D150 §5, §6, §7.4; store v0.5, SA-2 D158): reply markers at each attach point
(the RPL-… line), the students rule, findings behind the review gate, and a check mode that masks text taken
from sources so the wording check reads only the project's own words. With no markers, flags or findings in the
store (or on store v0.4) its output is identical to v0.5's (RR-1 §6 identity test).

Usage: python3 answer.py <store.db> <search text or DOI>
"""
import sqlite3, sys, os as _os0
sys.path.insert(0, _os0.path.dirname(_os0.path.abspath(__file__)))
import rr1_display as rr1  # noqa: E402

VERSION = "0.6"
# Check mode (build_site.py): text taken from sources (titles, references, statements, citations, estimates,
# conclusions) is wrapped in invisible sentinels and blanked before the wording check (RR-1 §7.1: the check is
# about the project's own wording). Off by default; when off, SRC returns its argument unchanged.
_OPEN, _CLOSE = "\ue000", "\ue001"      # private-use characters; source text containing either is refused (RV-5)
CHECK_MODE = False
def SRC(x):
    if not CHECK_MODE or x in (None, ""):
        return x
    x = str(x)
    if _OPEN in x or _CLOSE in x:
        raise ValueError("source text contains a check-mode sentinel character")
    return f"{_OPEN}{x}{_CLOSE}"
def masked(text):
    """Text with every source span replaced by spaces of the same length (check mode only)."""
    import re as _re
    out = _re.sub(_OPEN + r"[^" + _OPEN + _CLOSE + r"]*" + _CLOSE, lambda m: " " * len(m.group(0)), text)
    if _OPEN in out or _CLOSE in out:
        raise ValueError("unbalanced check-mode sentinels")
    return out

def status_for(s, f):
    """The store's status rule for replication records (profiles/build_store.py; matches every effect and
    paper-level claim in store v0.4)."""
    n = s + f
    if n == 0:
        return "Pending"
    if s >= 2 and f == 0:
        return "Robust"
    if s > 0 and f > 0 and (s == f or (n >= 3 and abs(s - f) <= 1)):
        return "Contested"
    return "Supported" if s > f else "Disfavored"


def change_line(status, s, f, indent=""):
    """What would change it, mechanically: the status after one more successful or failed replication."""
    up, down = status_for(s + 1, f), status_for(s, f + 1)
    def say(new):
        return f"would leave it {new}" if new == status else f"would make it {new}"
    return (f"{indent}What would change it: under the store's status rule, one more successful replication {say(up)}; "
            f"one more failed replication {say(down)}. Mixed or uninformative results do not count either way.")


import json as _json, os as _os
_OV = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "title_overrides.json")
# claim id -> project-written short title, for findings whose stored heading is itself a quoted result passage,
# too vague, or identical to another finding's. Shipped beside this file and loaded wherever the renderer runs.
TITLE_OVERRIDES = {k: v for k, v in _json.load(open(_OV, encoding="utf-8")).items() if not k.startswith("_")} \
    if _os.path.exists(_OV) else {}


def clean_note(note):
    """Coding notes in plain words: drop internal labels (checker pass numbers, issue ids)."""
    n = (note or "").replace("pass 3 verifier: ", "").replace("pass 3: ", "")
    n = n.replace("the frozen sub-claim", "the fixed sub-claim").replace("the frozen scope note", "the fixed scope note")
    return n.replace("(audit miss, logged as open issue OI-1)", "(an error in the scope note, logged as an open issue)")


def short(stmt, cid=None):
    """A finding's display title. If the project has written its own short title for this finding, that is used.
    Otherwise it is the text before " — "; what follows in the source data is the original paper's result passage,
    which is not shown. Headings that are themselves quoted passages are covered by the override map, which ships with
    the renderer; if title_overrides.json is missing, such headings would be shown as stored."""
    if cid and cid in TITLE_OVERRIDES:
        return TITLE_OVERRIDES[cid]
    return (stmt or "").split(" — ")[0].strip()


def line(cred):
    return f"credence {cred:.0%} that a new well-powered replication succeeds" if cred is not None else "no clean replication yet"

def record(s, f, o):
    return f"{s} successful, {f} failed" + (f", {o} mixed/uninformative" if o else "")

def effect_block(con, eid, indent="  ", host=None, host_kind=None):
    stmt, status, cred, s, f, o, ref = con.execute(
        "SELECT statement, status, credence, n_rep_success, n_rep_failed, n_rep_other, orig_ref FROM claims WHERE id = ?", (eid,)).fetchone()
    out = [f"{indent}• [finding] {short(stmt, eid)}", f"{indent}  {status} — {line(cred)}; replications: {record(s, f, o)}"]
    if s + f == 1:
        out.append(f"{indent}  (single replication — one line of evidence)")
    if host is not None:
        out += rr1.reply_lines(con, host_kind, host, eid, indent + "  ")
    return out


def listed(con, kids, host, host_kind, limit=8):
    """The first `limit` findings, plus any later one a reply names (SA-2 §7), and the count of the rest."""
    named = rr1.reply_named_ids(con, host, host_kind)
    shown = [k for i, k in enumerate(kids) if i < limit or k in named]
    return shown, len(kids) - len(shown)


def tail(con, cid, indent=""):
    """Findings that pass the gate, then the claim's own reply markers (RR-1 §5, §7.4)."""
    import wording_check as _wc  # byte copy of phase2/wording_check (pinned pattern list)
    return rr1.finding_lines(con, cid, _wc.check, indent) + rr1.reply_lines(con, "claim", cid, cid, indent)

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
            out.append(f"Status: {status} — from concept-level evidence only:" if status != "Unassessed" else
                       "Status: Unassessed — concept-level evidence has been coded, but none of it counts toward the status:")
            for t, cit, yr, k, n, est, d, concl, ver, counts, cnote, ceid, cdoi in cev:
                size = ", ".join(x for x in (f"k={k}" if k else "", f"N={n}" if n else "") if x)
                cit = rr1.cited_label(con, cdoi) or cit          # students rule on every page (RV-1)
                out.append(f"  · {labels.get(t, t)} ({SRC((cit or '').strip())}{', ' + str(yr) if yr else ''}{'; ' + size if size else ''}): "
                           f"{d}; {SRC((est or '').strip())}" + ("" if ver else "  [not verified against source]")
                           + ("" if counts else f"\n      not counted toward status ({clean_note(cnote)})"))
                out += rr1.reply_lines(con, "concept_evidence", str(ceid), None, "      ")
            if snote:
                out.append(f"  Caution — {snote}.")
            if status == "Commonly held":
                out.append("  Note: only uncorrected meta-analytic support; the general claim has not been stress-tested.")
        else:
            out.append("Status: unassessed at the concept level. "
                       + ("The findings below are specific tests; they do not by themselves establish or refute the general phenomenon."
                          if kids else "No specific findings are in the store yet; when added, they will not by themselves establish or refute it."))
        has_contest = False
        try:
            has_contest = con.execute("SELECT 1 FROM contests WHERE claim_id = ?", (cid,)).fetchone() is not None
        except sqlite3.OperationalError:
            pass
        counted = [(t, (d or "").lower()) for t, _c, _y, _k, _n, _e, d, _cl, _v, cn, _no, _id, _doi in cev if cn]
        stress = [d for t, d in counted if t in ("meta_bias_corrected", "multisite")]
        locked = status == "Contested" and any(d.startswith("supports") for d in stress) \
            and any(d.startswith(("null", "opposite")) for d in stress)
        contest_note = (" The open contest below concerns the general claim; how a final ruling would set this status "
                        "has not yet been decided.") if has_contest else ""
        if locked:
            out.append("What would change it: under the current concept rules, new evidence cannot move this status. It stays "
                       "Contested while the strongest evidence both supports and fails to support the claim; only a corrected "
                       "coding of the existing items could change it." + contest_note)
        elif cev:
            out.append("What would change it: new concept-level evidence (a meta-analysis or a preregistered multi-site test) "
                       "coded under the concept rules"
                       + ("; or a check finding one of the unverified items wrong, since the status is provisional on them" if snote else "")
                       + ". Specific findings alone cannot change it." + contest_note)
        else:
            out.append("What would change it: the first concept-level evidence (a meta-analysis or a preregistered multi-site "
                       "test), coded under the concept rules.")
        out += contest_block(con, cid)
        out.append(f"Specific findings in the store: {len(kids)} ({summary})" if kids else "Specific findings in the store: none yet.")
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
        out = [f"Paper: {SRC(name)}", f"This paper reports {len(kids)} separately tested finding{'' if len(kids) == 1 else 's'}"
               + (f" (concept: {SRC(concept)})" if concept else "")
               + (". No single status applies to the paper:" if len(kids) != 1 else ". The paper itself has no status:")]
        shown, rest = listed(con, kids, cid, "paper_listing")
        for k in shown:
            out += effect_block(con, k, host=cid, host_kind="paper_listing")
        if rest:
            out.append(f"  … and {rest} more")
        out += tail(con, cid)
        return "\n".join(out)
    if ctype == "effect":
        src = rr1.work_label(con, cid) if rr1.work_flagged(con, cid) else ref
        out = [f"Source: {SRC(src)}"] + effect_block(con, cid, indent="") + [change_line(status, s, f)] \
            + ([f"Concept: {SRC(concept)} (this is one specific test of it)"] if concept else [])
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
           change_line(status, s, f),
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
