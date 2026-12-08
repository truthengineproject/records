"""RR-1 display helpers (D150; store v0.5, SA-2 D158), shared byte-for-byte by the site renderer (answer.py v0.6)
and the teaching renderer (profiles/answer.py v0.4.1). Version 1.1, 2026-12-07, Architect. DRAFT until its D-row.
v1.1 = v1.0 plus the fresh check records-audit/rv6-check.md: the students rule on every page that cites a flagged
work (RV-1), lead approval for open kinds on flagged work (RV-2), an approving review row (RV-3), freshness checks
of the markers (RV-4), the latest FC-F check per finding (RV-9), no gated finding on a concept (RV-13).
v1.2 = v1.1 plus the confirm check records-audit/rv6-confirm.md: no label cache (C-1), label shortening that keeps the
identifier (C-2); open kinds need the lead's approval on all work, and an unapproved one is omitted and logged with
reason "review" (RR-1 change 1 C1, W-3).
v1.3 = v1.2 plus scope audit SA-RR1 run 1 (D169): a marker under a concept-evidence row says that the response is about
that evidence item ("A response about this evidence item is on record, from ..."); every other marker line is unchanged.

Read-only. Every function returns nothing (or the v0.4 behaviour) when the SA-2 tables are absent, so a renderer
using it on store v0.4 prints exactly what it printed before.

  reply_lines(con, attach_kind, attach_id, claim_id, indent)  -> marker lines (RR-1 §5; the RPL-… block)
  work_flagged(con, claim_id) / work_label(con, claim_id)     -> the students rule (RR-1 §5)
  findings_shown(con, claim_id, check)                        -> findings that pass the gate (RR-1 §7.4)
  OMITTED, SHOWN                                              -> build-report lists (ids and reasons only)

Never reads reply text: the store has none (SA-2 §2).
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claim_version import claim_version  # noqa: E402  (byte copy of disputes/v04/claim_version.py v1.0)

VERSION = "1.2"
ROLE = {"author": "the author", "supervisor": "the thesis supervisor", "journal": "the journal",
        "parent_guardian": "the author's parent or guardian"}
GATED_KINDS = ("statistical_inconsistency", "proof_gap", "registration_departure", "risk_of_bias")      # D127 §7
OPEN_KINDS = ("replication_statement", "coding_correction")                                      # W rules only
KIND_LABEL = {"statistical_inconsistency": "Statistical inconsistency", "proof_gap": "Step in a proof",
              "registration_departure": "Departure from the registered plan", "risk_of_bias": "Risk of bias",
              "replication_statement": "Replication", "coding_correction": "Coding corrected"}
RPL_RE = re.compile(r"^(RPL-\d{4}-\d{4}-[0-9a-f]{8})-v(\d+)$")
CV_RE = re.compile(r"^.+@h(\d+):[0-9a-f]{12}$")
# The lead's approving review of a finding (RR-1 §7.4 (b); RV-3): what = 'approve finding <id>' with a D-number.
APPROVED = ("SELECT 1 FROM human_interventions WHERE claim_id=? AND who='lead' AND text_sha256=? AND claim_version=? "
            "AND what = 'approve finding ' || ? AND decision_ref GLOB 'D[0-9]*' AND substr(decision_ref, 2) NOT GLOB '*[^0-9]*' "
            "AND why IS NOT NULL AND length(trim(why)) > 0")

OMITTED = set()   # (finding_id, reason)   reasons: hash, version, wording, review, check, flag
STALE_OPEN = set()   # open-kind findings awaiting the lead's approval of their current text and version (RR-1 change 1 W-3)
SHOWN = set()     # finding ids of D127 §7 kinds shown in this build ("first shown" = not shown last build)


def _has(con, table):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


# ---------- reply markers ----------
def markers(con, attach_kind, attach_id, claim_id=None):
    """Current markers at one attach point (for one claim, or every claim placed there): for each claim and
    respondent, only the latest shown version (RR-1 §5 supersession), ordered by the respondent's first position
    in the lead's file (`ord`, SA-2 §8 (e))."""
    if not _has(con, "reply_markers"):
        return []
    q = ("SELECT claim_id, rpl_id, role, claim_version, status_changed, link, ord FROM reply_markers "
         "WHERE attach_kind=? AND attach_id=?")
    args = [attach_kind, attach_id]
    if claim_id is not None:
        q += " AND claim_id=?"
        args.append(claim_id)
    best, first = {}, {}
    for cid, rpl, role, cv, sc, link, ord_ in con.execute(q + " ORDER BY ord, rpl_id", args):
        PLACED.add((rpl, cid, attach_kind, str(attach_id)))
        m = RPL_RE.match(rpl)
        if not m:
            raise ValueError("reply_markers: malformed rpl_id at ord %d" % ord_)
        key, ver = (cid, m.group(1)), int(m.group(2))
        first[key] = min(first.get(key, ord_), ord_)
        if key not in best or ver > best[key][0]:
            best[key] = (ver, rpl, role, cv, sc, link)
    return [best[k][1:] for k in sorted(best, key=lambda k: (first[k], k))]


def reply_lines(con, attach_kind, attach_id, claim_id=None, indent=""):
    """One line per respondent: "A response is on record.", role, "Written about version …", the status-changed
    line when it applies, the reply id and link. The same line is the RPL-… block of the answer layer (TA-1 C2)."""
    out = []
    for rpl, role, cv, sc, link in markers(con, attach_kind, attach_id, claim_id):
        what = "A response about this evidence item is on record" if attach_kind == "concept_evidence" else "A response is on record"
        out.append(f"{indent}{what}, from {ROLE[role]}. Written about version {cv}."
                   + (" The status has changed since this response." if sc else "")
                   + f" [{rpl}] {link}")
    return out


def attach_points(con, claim_id):
    """Copy of SA-2's attach_points (build_store_v05.py v1.3), read-only."""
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


def check_markers_fresh(con):
    """RV-4: before rendering, the markers must match the store as it is now. The history part of RR-1 §4 is
    recomputed from the version's @h<N>; attach points are recomputed with SA-2's function. Ids only on failure.
    (A status change with no history row cannot be seen here: `markers` must run before every build.)"""
    if not _has(con, "reply_markers"):
        return
    for rpl, cid, cv, sc in con.execute("SELECT DISTINCT rpl_id, claim_id, claim_version, status_changed FROM reply_markers"):
        m = CV_RE.match(cv)
        h = int(m.group(1))
        st, scope = con.execute("SELECT status, scope FROM claims WHERE id=?", (cid,)).fetchone()
        if not sc and scope != "paper" and st is not None and con.execute(
                "SELECT 1 FROM history WHERE claim_id=? AND status_changed=1 AND id>? LIMIT 1", (cid, h)).fetchone():
            raise SystemExit(f"reply_markers stale for {rpl} / {cid}: run `markers` before building")
    for (rpl,) in con.execute("SELECT DISTINCT rpl_id FROM reply_markers").fetchall():
        for (cid,) in con.execute("SELECT DISTINCT claim_id FROM reply_markers WHERE rpl_id=?", (rpl,)).fetchall():
            have = {(k, str(a)) for k, a in con.execute(
                "SELECT attach_kind, attach_id FROM reply_markers WHERE rpl_id=? AND claim_id=?", (rpl, cid))}
            want = {(k, str(a)) for k, a in attach_points(con, cid)}
            if have != want:
                raise SystemExit(f"reply_markers attach points stale for {rpl} / {cid}: run `markers` before building")


PLACED = set()   # (rpl_id, claim_id, attach_kind, attach_id) emitted in this build (RV-4: none may go unplaced)


def reply_named_ids(con, host_id, attach_kind):
    """Claims with a marker at this host (so a reply-named finding beyond the first 8 still shows; SA-2 §7)."""
    if not _has(con, "reply_markers"):
        return set()
    return {r[0] for r in con.execute("SELECT claim_id FROM reply_markers WHERE attach_kind=? AND attach_id=?",
                                      (attach_kind, host_id))}


# ---------- students (RR-1 §5) ----------
def _norm_doi(d):      # as SA-2's builder (build_store_v05.py)
    d = (d or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d)


def flagged_labels(con):
    """Normalised DOI -> label for every flagged work, so a citation of it on ANY page names it by title and
    identifier (RV-1). Computed on every call (no cache: a flag added later must take effect at once; C-1).
    A flagged work with no DOI raises SystemExit: its citations could not be matched (site: the build stops;
    teaching: the citation is withheld)."""
    out = {}
    if _has(con, "work_flags"):
        for (cid,) in con.execute("SELECT DISTINCT claim_id FROM work_flags ORDER BY claim_id").fetchall():
            doi = con.execute("SELECT COALESCE(orig_doi, paper_doi) FROM claims WHERE id=?", (cid,)).fetchone()[0]
            if not doi:
                raise SystemExit(f"students rule: flagged claim {cid} has no DOI, so citations of it cannot be matched")
            out[_norm_doi(doi)] = work_label(con, cid)
    return out


def cited_label(con, doi):
    """The label to show for a cited source, or None if the source is not a flagged work."""
    return flagged_labels(con).get(_norm_doi(doi)) if doi else None



def work_flagged(con, claim_id):
    if not _has(con, "work_flags"):
        return False
    return con.execute("SELECT 1 FROM work_flags WHERE claim_id=?", (claim_id,)).fetchone() is not None


def work_label(con, claim_id):
    """The work by title and repository identifier, never by person."""
    ctype, stmt, doi = con.execute("SELECT claim_type, statement, orig_doi FROM claims WHERE id=?", (claim_id,)).fetchone()
    if ctype == "effect":
        p = con.execute("SELECT c.statement, c.orig_doi FROM depends d JOIN claims c ON c.id = d.depends_on "
                        "WHERE d.claim_id=? AND d.relation='reported-in'", (claim_id,)).fetchone()
        if p:
            stmt, doi = p
    title = (stmt or "").split(" — ")[0].strip()
    return f"{title} ({doi.strip() if doi else 'repository identifier not recorded'})"


def work_label_short(con, claim_id, n=120):
    """work_label with the title cut, never the identifier (RV-15)."""
    return shorten_label(work_label(con, claim_id), n)


def shorten_label(full, n):
    """Cut a "title (identifier)" label to about n characters by cutting the title only (C-2)."""
    title, ident = full.rsplit(" (", 1)
    room = max(10, n - len(ident) - 2)
    return (title if len(title) <= room else title[:room - 1] + "…") + " (" + ident


# ---------- findings and the review gate (RR-1 §7.4) ----------
def _seven_items(con):
    v = dict(con.execute("SELECT key, value FROM store_meta")).get("all_seven_d127_items", "0:0")
    return v.startswith("1:")


def findings_shown(con, claim_id, check):
    """Findings for a claim that may be shown. `check(text, kind, scope_note)` is the wording check (returns hits).
    Gated kinds (D127 §7) fail closed: omitted and logged. Open kinds that fail the wording check stop the build
    (RR-1 §7.1). The gate never trusts the stored hash: it recomputes it from the text it would render."""
    if not _has(con, "findings"):
        return []
    scope_note, ctype = con.execute("SELECT scope_note, claim_type FROM claims WHERE id=?", (claim_id,)).fetchone()
    flagged = work_flagged(con, claim_id)
    cv_now = claim_version(con, claim_id)
    out = []
    for fid, kind, text, stored_sha, cv in con.execute(
            "SELECT id, kind, text, text_sha256, claim_version FROM findings WHERE claim_id=? ORDER BY id", (claim_id,)):
        h = hashlib.sha256(text.encode("utf-8")).hexdigest()
        hits = check(text, kind, scope_note)
        if kind in OPEN_KINDS:
            if hits:
                raise SystemExit(f"wording check: finding {fid} ({kind}) fails {sorted({x[0] for x in hits})}; "
                                 "an open-kind text never goes out failing (RR-1 §7.1)")
            if h != stored_sha:
                raise SystemExit(f"finding {fid}: text hash does not match the stored hash")
            if not con.execute(APPROVED, (claim_id, h, cv_now, fid)).fetchone():   # RR-1 change 1 C1 (all work; D127 §5 for students)
                STALE_OPEN.add(fid)          # omitted and logged with reason "review"; builds continue (RR-1 change 1)
                OMITTED.add((fid, "review"))
                continue
            out.append((fid, kind, text))
            continue
        if kind not in GATED_KINDS:
            raise SystemExit(f"finding {fid}: unknown kind")
        if ctype == "concept":
            raise SystemExit(f"finding {fid}: a D127 §7 finding is about a specific paper, never a concept (RV-13)")
        reason = None
        if h != stored_sha:
            reason = "hash"
        elif cv != cv_now:
            reason = "version"
        elif hits:
            reason = "wording"
        elif not con.execute(APPROVED, (claim_id, h, cv_now, fid)).fetchone():
            reason = "review"
        else:
            last = con.execute("SELECT verdict, claim_version FROM finding_checks WHERE finding_id=? AND text_sha256=? "
                               "ORDER BY id DESC LIMIT 1", (fid, h)).fetchone()
            if not last or last[0] != "PASS" or last[1] != cv_now:
                reason = "check"
            elif not _seven_items(con):
                reason = "flag"
        if reason:
            OMITTED.add((fid, reason))
        else:
            SHOWN.add(fid)
            out.append((fid, kind, text))
    return out


def finding_lines(con, claim_id, check, indent=""):
    return [f"{indent}{KIND_LABEL[k]}: {t}" for _fid, k, t in findings_shown(con, claim_id, check)]
