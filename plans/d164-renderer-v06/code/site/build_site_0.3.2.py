#!/usr/bin/env python3
"""Truth Engine public site, stage 1 (D135; build queue item 10). DRAFT.

Builds a static, read-only site from one store snapshot with the renderer in `renderer/` (answer.py v0.6 with
rr1_display.py, claim_version.py, the frozen wording check and its allow-list; RV-6). The teaching agent uses
teaching v0.4.1 (`profiles/teaching_v041/`), which shares rr1_display.py; runs 1-5 and AG1 keep v0.4. Standard
library only. Nothing is written to the store.

Stage 1 rules (interface design doc, D135):
  - read-only claim pages; no model, no forms, no tracking, no third-party requests;
  - findings of error only through the review gate (RR-1 §7.4); every finding text needs the lead's approval
    (RR-1 change 1); statuses computed from replication records are not findings of error (D127 §7);
  - evidence quotes (`evidence.outcome_quote`) are NOT shown: each item links to its source instead;
  - every page carries the snapshot's sha256, the renderer's sha256 and the build version.

0.3.2 (2026-12-08, KA-1 D160 §2.3, stage A): the "Think this is wrong?" box and the About text for authors say replies are
on the record and shown in their writers' words.
0.3.1 (2026-12-08, D169): the marker pattern also accepts the concept-evidence wording of rr1_display v1.3.
0.3 (DRAFT, 2026-12-07; RR-1 D150 §6; RV-6): reply markers as links, the students rule on every page, the review
gate, the wording check on the project's own words (allow-list with counts), freshness checks of the markers, and
the 'first shown' list. **Run `build_store_v05.py markers` before every build**: the builder stops if the markers
are stale. The site is built into OUT_DIR.partial and moved to OUT_DIR only after every check passes.

Usage: python3 -I build_site.py STORE_DB OUT_DIR [--counter URL] (--previous OLD_BUILD.json | --first-build)
"""
import hashlib
import html
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "renderer"))
import answer  # noqa: E402  (renderer draft v0.6, site only)
import rr1_display as rr1  # noqa: E402
import wording_check  # noqa: E402  (byte copy, pinned pattern list)

VERSION = "site-stage1/0.3.2"
COUNTER = None  # set by --counter URL once the lead has deployed counter/worker.js
RECORDS = "https://github.com/truthengineproject/records"
SUBSTACK = "https://truthengineproject.substack.com"

FINDING_MEANING = {  # the store's replication-count rule (renderer status_for), findings and paper-level claims
    "Robust": "At least two successful replications and none failed.",
    "Supported": "More successful than failed replications (and not Robust or Contested).",
    "Contested": "Both successful and failed replications, roughly balanced: equal numbers, or within one of each other when there are three or more.",
    "Disfavored": "More failed than successful replications (and not Contested). This alone does not show the effect is zero: a failed replication can reflect differences in method, sample or power.",
    "Pending": "No successful or failed replication yet: only mixed or uninformative results, or none.",
}
CONCEPT_MEANING = {  # the concept rules (concept_status.py), in the order the code applies them
    "Unassessed": "No concept-level evidence that counts toward status yet (some items may be coded but marked not counted). Any specific findings listed are tests of it; they do not settle the general claim.",
    "Commonly held": "Only uncorrected meta-analyses, and all of them support it: widely reported, never stress-tested.",
    "Contested": "Only uncorrected meta-analyses and not all of them support it; or, among bias-corrected and multi-site evidence, at least one item supports it and at least one is null or opposite; or that stronger evidence is all inconclusive.",
    "Disfavored": "Bias-corrected or multi-site evidence exists, none of it supports the claim, and at least one multi-site test is null or opposite.",
    "Disfavored (correction only)": "Bias-corrected or multi-site evidence exists and none of it supports the claim, but the null or opposite results are all bias-corrected meta-analyses, not multi-site tests. Weaker than a multi-site null, because corrections reanalyse the same studies and are themselves uncertain.",
    "Robust": "At least one preregistered multi-site test supports it, and no bias-corrected or multi-site evidence is null or opposite.",
    "Supported": "Bias-corrected meta-analyses support it, no multi-site test supports it yet, and no bias-corrected or multi-site evidence is null or opposite.",
}


def meaning(kind, status):
    return (CONCEPT_MEANING if kind == "concept" else FINDING_MEANING).get(status, "")


STATUS_CLASS = {"Robust": "s-robust", "Supported": "s-supported", "Commonly held": "s-common", "Pending": "s-pending",
                "Contested": "s-contested", "Disfavored": "s-disfavored", "Disfavored (correction only)": "s-disfavored",
                "Unassessed": "s-unassessed"}
KIND_LABEL = {"concept": "Concept", "effect": "Finding", "paper": "Paper", "empirical": "Claim (paper-level)"}

DISPUTES_TEXT = ("A status changes only through the evidence rules, never in conversation. If you think a rating, coding or description "
                 "here is wrong, or you are an author, thesis supervisor or journal of the work and want a reply on the record, write to "
                 '<a href="mailto:disputes@truthengineproject.com">disputes@truthengineproject.com</a>. Replies are shown in the words of '
                 "those who wrote them; we do not check their content. Our process is not fully running yet "
                 f'(<a href="{RECORDS}#disputes-and-replies">what that means</a>). Statuses computed from replication records, like those '
                 "here, are not findings of error about a paper.")

CHOICES = [  # D135: the seven fixed choices; presentation only
    ("news", "Checking a claim I saw in the news", "search", "plain"),
    ("learn", "Learning about a topic", "concepts", "plain"),
    ("course", "Studying for a course", "concepts", "intermediate"),
    ("research", "Researching or teaching", "search", "technical"),
    ("author", "I'm an author, supervisor or editor of rated work", "authors", "technical"),
    ("review", "Reviewing how the engine works", "methods", "technical"),
    ("browse", "Just browsing", "home", "plain"),
]


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def e(s):
    return html.escape("" if s is None else str(s), quote=True)


def page(title, body, meta, depth=0, desc=""):
    up = "/" if depth < 0 else "../" * depth
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'{(' ' + COUNTER) if COUNTER else ''}; base-uri 'none'; form-action 'self'">
<title>{e(title)} · The Truth Engine</title>
<meta name="description" content="{e(desc or 'Calibrated, contestable knowledge: what the evidence supports, how sure to be, and what would change it.')}">
<link rel="icon" type="image/png" href="{up}assets/favicon-64.png">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
<meta property="og:title" content="{e(title)} · The Truth Engine">
<meta property="og:image" content="https://truthengineproject.com/assets/banner-1200.png">
<meta property="og:image:alt" content="The Truth Engine: calibrated, contestable knowledge">
<link rel="stylesheet" href="{up}assets/style.css">
</head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><nav aria-label="Main">
<a class="brand" href="{up}index.html">{MARK} The Truth Engine</a>
<a href="{up}search.html">Look it up</a><a href="{up}concepts.html">Concepts</a><a href="{up}methods.html">How it works</a><a href="{up}about.html">About</a>
</nav></header>
<main id="main">{body}</main>
<footer class="foot">
<p>Read-only view of store snapshot <code title="{e(meta['store_sha'])}">{e(meta['store_sha'][:12])}…</code> (store {e(meta['store_version'])}), rendered by <code title="{e(meta['renderer_sha'])}">answer.py {e(meta['renderer_sha'][:12])}…</code> with titles <code title="{e(meta['titles_sha'])}">{e(meta['titles_sha'][:12])}…</code>{(" (all renderer files <code title=\"" + e(meta["renderer_files_sha"]) + "\">" + e(meta["renderer_files_sha"][:12]) + "…</code>)") if meta.get("renderer_files_sha") else ""}, {e(VERSION)}. Nothing here can change a status. <a href="{RECORDS}">Public records</a> · <a href="{RECORDS}/blob/main/CORRECTIONS.md">Corrections</a> · <a href="{up}about.html#privacy">No tracking</a> · Replication data: <a href="{up}methods.html#data">FLoRA and FReD (CC BY 4.0)</a> · <a href="{up}about.html#languages">English only</a></p>
</footer>
<script src="{up}assets/start.js"{(' data-counter="' + e(COUNTER) + '"') if COUNTER else ''}></script>
</body></html>
"""


MARK = ('<svg class="mark" viewBox="0 0 40 40" width="28" height="28" aria-hidden="true" focusable="false">'
        '<circle cx="20" cy="20" r="18.5" fill="none" stroke="#F5F1E8" stroke-width="1.5"/>'
        '<path d="M9 14v12M31 14v12M9 20h22" stroke="#F5F1E8" stroke-width="2" stroke-linecap="round"/>'
        '<circle cx="23" cy="20" r="4" fill="#E8A33D"/></svg>')


def status_chip(status, kind=None):
    if not status:
        return '<span class="chip s-none" translate="no">No status (index)</span>'
    return f'<span class="chip {STATUS_CLASS.get(status, "s-none")}" translate="no" title="{e(meaning(kind, status))}">{e(status)}</span>'


MARKER_RE = re.compile(r"^(A response (?:about this evidence item )?is on record, from [^.]+\. Written about version \S+\.(?: The status has changed since this "
                       r"response\.)?) \[(RPL-\d{4}-\d{4}-[0-9a-f]{8}-v\d+)\] (\S+)$")


def render_block(text, base=None):
    """The renderer's text, line by line, as HTML (indentation kept, nothing added or dropped). A reply marker line
    whose link is exactly the replies base + id + .html becomes a link (D127 §5 "as a link"; RV-6)."""
    out = []
    for ln in text.split("\n"):
        stripped = ln.lstrip(" ")
        depth = (len(ln) - len(stripped)) // 2
        m = MARKER_RE.match(stripped) if base else None
        if m and m.group(3) == base + m.group(2) + ".html":
            html_line = f'{e(m.group(1))} <a href="{e(m.group(3))}" rel="nofollow ugc noopener">[{e(m.group(2))}]</a>'
        else:
            html_line = e(stripped)
        out.append(f'<p class="r d{min(depth, 4)}">{html_line}</p>')
    return "\n".join(out)


def display_title(ctype, stmt, cid=None):
    if ctype == "effect":
        return answer.short(stmt, cid)
    if ctype == "empirical":
        return f"Replication record: {stmt}"
    if ctype == "paper":
        return f"Paper: {stmt}"
    return stmt


def wording_gate(con, cid, extra=()):
    """W1 and W6 on the project's own words on this claim's page (RR-1 §7.1; D161 reading 4): the answer block in
    check mode (text from sources masked) and the page's other project texts (`extra`). A hit not on the lead's
    reviewed allow-list stops the build, giving the claim id, rule and offsets only."""
    answer.CHECK_MODE = True
    try:
        text = answer.masked(answer.render(con, cid))
    except ValueError as x:
        raise SystemExit(f"wording check: {cid}: {x}")
    finally:
        answer.CHECK_MODE = False
    text = "\n".join([text, *extra])
    hits = unallowed(cid, wording_check.check(text, "status_line"), text)
    if hits:
        raise SystemExit(f"wording check: {cid} fails " + " ".join(f"{r}@{a}-{b}" for r, a, b in hits))

ALLOW = {}   # (claim_id, rule, sha256 of the matched span) -> number of such hits on the page; lead-approved (RV-7, C-4)
_ap = os.path.join(HERE, "renderer", "wording_allow_v1.json")
if os.path.exists(_ap):
    ALLOW = {(x["claim_id"], x["rule"], x["span_sha256"]): x["count"] for x in json.load(open(_ap, encoding="utf-8"))["allow"]}


def unallowed(cid, hits, text):
    """Hits not covered by the allow-list. An allowed key covers exactly its approved number of hits on the page."""
    keyed, out = {}, []
    for h in hits:
        k = (cid, h[0], hashlib.sha256(text[h[1]:h[2]].encode("utf-8")).hexdigest())
        if k in ALLOW:
            keyed.setdefault(k, []).append(h)
        else:
            out.append(h)
    for k, hs in keyed.items():
        if len(hs) != ALLOW[k]:
            out += hs
    return out


def claim_page(con, row, meta):
    cid, ctype, stmt, ref, doi, status, cred, basis, concept, updated, scope_note = row
    title = display_title(ctype, stmt, cid)
    body = [f'<p class="crumb"><a href="../index.html">Home</a> › {e(KIND_LABEL.get(ctype, ctype))}</p>',
            f'<h1>{e(title)}</h1>']
    if ctype == "empirical":
        body.append('<p class="scope">This record covers the replications listed below. Its status is about those tests, not the paper or its topic in general.</p>')
    label = {"empirical": "Status of these replications", "effect": "Status of this finding", "concept": "Status of the general claim"}.get(ctype, "")
    body.append(f'<div class="status-row">{("<span>" + e(label) + ":</span>") if label else ""}{status_chip(status, ctype)}<span class="kind">{e(KIND_LABEL.get(ctype, ctype))}</span><span class="cid" translate="no">{e(cid)}</span></div>')
    if meaning(ctype, status):
        body.append(f'<p class="meaning"><strong>{e(status)}</strong> means: {e(meaning(ctype, status))} <a href="../methods.html#statuses">Status is not truth.</a></p>')
    body.append('<section class="answer" aria-labelledby="a-h"><h2 id="a-h">What the store says</h2>')
    body.append(render_block(answer.render(con, cid), meta.get("replies_base")))
    body.append('</section>')
    if cred is not None and ctype != "concept":
        body.append(f'<section><h2>How the credence is computed</h2><p>{e(re.sub(r"extraction confidence (\w+)", r"confidence in the data extraction: \1", re.sub(r"\s*\[D\d+(?:,\s*D\d+)*\]", "", basis or "")))}. The number is the chance that a new, well-powered replication succeeds, estimated from this record\'s replication history; it is not a probability that the claim is true.</p></section>')
    ev = con.execute("SELECT kind, source_doi, source_ref, year, outcome FROM evidence WHERE claim_id=? ORDER BY year", (cid,)).fetchall()
    if ev:
        rows = []
        flagged = rr1.work_flagged(con, cid)        # RR-1 §5: other works' citations can name the student; show DOIs only
        for kind, sdoi, sref, yr, outcome in ev:
            lab = rr1.cited_label(con, sdoi)          # a flagged work cited on ANY page is named by title and identifier (RV-1)
            src = e(lab) if lab else e((sdoi or "source identifier not recorded").strip()) if flagged else e(sref or sdoi or "source not recorded")
            if sdoi and sdoi.strip().startswith("10."):
                src = f'<a href="https://doi.org/{e(sdoi.strip())}">{src}</a>'
            rows.append(f"<tr><td>{e(yr)}</td><td>{e(kind)}</td><td>{e(outcome)}</td><td>{src}</td></tr>")
        body.append('<section><h2>Evidence items</h2><table><thead><tr><th scope="col">Year</th><th scope="col">Kind</th>'
                    '<th scope="col">Outcome, as coded at source</th><th scope="col">Source</th></tr></thead><tbody>'
                    + "".join(rows) + '</tbody></table><p class="note">Each item links to its source. Quoted text from the sources is not reproduced here.</p></section>')
    hist = con.execute("SELECT ts, field, old_value, new_value, cause FROM history WHERE claim_id=? AND field='status' ORDER BY id", (cid,)).fetchall()
    body.append('<section><h2>History of the status</h2>')
    gap = con.execute("SELECT status_at_v03, note FROM history_gaps WHERE claim_id=?", (cid,)).fetchone()
    if gap:
        body.append(f'<p class="meaning">The current status ({e(status)}) was set in an earlier version of the store without a history row; its cause was not recorded. The table below shows only the recorded changes.</p>')
    if hist:
        body.append('<table><thead><tr><th scope="col">When (UTC)</th><th scope="col">From</th><th scope="col">To</th><th scope="col">Cause</th></tr></thead><tbody>'
                    + "".join(f"<tr><td>{e((ts or '')[:10])}</td><td>{e(o)}</td><td>{e(n)}</td><td>{e(c)}</td></tr>" for ts, f, o, n, c in hist)
                    + "</tbody></table>")
    else:
        body.append("<p>No status change recorded.</p>")
    body.append("</section>")
    body.append(f'<section class="receipts"><h2>Receipts</h2><ul>'
                f'<li>Store snapshot sha256: <code>{e(meta["store_sha"])}</code></li>'
                f'<li>Renderer (answer.py) sha256: <code>{e(meta["renderer_sha"])}</code></li>'
                f'<li>Finding titles (title_overrides.json) sha256: <code>{e(meta["titles_sha"])}</code></li>'
                f'<li>All renderer files (combined) sha256: <code>{e(meta["renderer_files_sha"])}</code></li>'
                f'<li>Last updated in the store: {e(updated or "not recorded")}</li>'
                f'<li>How this status is computed: <a href="../methods.html#rules">the rules, in full</a>; decisions and corrections: <a href="{RECORDS}">public records</a></li>'
                f'</ul></section>')
    body.append(f'<section class="disagree"><h2>Think this is wrong?</h2><p>{DISPUTES_TEXT} '
                f'Corrections to the record are logged publicly in <a href="{RECORDS}/blob/main/CORRECTIONS.md">CORRECTIONS.md</a>.</p></section>')
    # project texts outside the answer block: the scope note, credence paragraph, history causes, gap note (RV-11)
    sections = [b for b in body if b.startswith(('<p class="scope">', '<section><h2>How the credence', '<p class="meaning">The current status'))]
    extra = [html.unescape(re.sub(r"<[^>]+>", " ", b)) for b in sections] + [str(h[4] or "") for h in hist]
    wording_gate(con, cid, extra)
    return page(title[:80], "\n".join(body), meta, depth=1, desc=f"{KIND_LABEL.get(ctype, ctype)}: {title[:150]}")


RENDERER_FILES = ("answer.py", "rr1_display.py", "claim_version.py", "wording_check.py", "patterns_v2.json", "title_overrides.json",
                  "wording_allow_v1.json")


def renderer_files_sha():
    """One sha256 over every renderer file (RV-12): sha256 of the lines '<sha256>  <name>' in RENDERER_FILES order."""
    lines = "".join(f"{sha_file(os.path.join(HERE, 'renderer', n))}  {n}\n" for n in RENDERER_FILES)
    return hashlib.sha256(lines.encode()).hexdigest()


def surnames(ref):
    """Surnames in an APA-style reference ("Shafir, E. (1993). …"), for the students-rule scan."""
    head = (ref or "").split("(")[0]
    return {m.group(1) for m in re.finditer(r"([A-ZÀ-Þ][\w'’\-]+(?:\s[A-ZÀ-Þ][\w'’\-]+)?),\s(?:[A-Z]\.|[A-Z][a-z]+)", head)}


def students_scan(con, out):
    """RV-1: after the build, no flagged work's author surname appears on its own pages or in its index entries,
    and no page shows a citation of a flagged work other than its label. Claim ids only on failure."""
    flagged = [r[0] for r in con.execute("SELECT DISTINCT claim_id FROM work_flags ORDER BY claim_id")] \
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='work_flags'").fetchone() else []
    if not flagged:
        return 0
    idx = {x["id"]: x for x in json.load(open(os.path.join(out, "data", "index.json"), encoding="utf-8"))}
    names = set()
    for cid in flagged:
        names |= surnames(con.execute("SELECT orig_ref FROM claims WHERE id=?", (cid,)).fetchone()[0])
    rx = re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(names)) + r")\b") if names else None
    for cid in flagged:
        txt = open(os.path.join(out, "claims", f"{cid}.html"), encoding="utf-8").read()
        if rx and (rx.search(html.unescape(txt)) or rx.search(json.dumps(idx.get(cid, {}), ensure_ascii=False))):
            raise SystemExit(f"students rule: an author name of flagged work appears on {cid}'s page or index entry")
    refs = {r[0] for r in con.execute("SELECT orig_ref FROM claims WHERE id IN (%s)" % ",".join("?" * len(flagged)), flagged) if r[0]}
    for root, _, fs in os.walk(out):
        for f in fs:
            if f.endswith((".html", ".json")):
                t = html.unescape(open(os.path.join(root, f), encoding="utf-8").read())
                if any(ref[:60] in t for ref in refs):
                    raise SystemExit(f"students rule: a flagged work's full citation appears in {os.path.relpath(os.path.join(root, f), out)}")
    return len(flagged)


def main(store_db, out, previous=None, first_build=False):
    """Build into OUT.partial; move it to OUT only after every check passes (C-5)."""
    import shutil
    if previous is None and not first_build:
        raise SystemExit("give --previous OLD_BUILD.json (or --first-build): every build emits its 'first shown' list (RR-1 §7.4)")
    for t in (DISPUTES_TEXT, *FINDING_MEANING.values(), *CONCEPT_MEANING.values()):      # fixed texts first, before writing
        hits = wording_check.check(re.sub(r"<[^>]+>", " ", t), "status_line")
        if hits:
            raise SystemExit("wording check: builder text fails " + " ".join(h[0] for h in hits))
    part = out.rstrip("/") + ".partial"
    shutil.rmtree(part, ignore_errors=True)
    try:
        _build(store_db, part, previous, first_build)
    except BaseException:
        shutil.rmtree(part, ignore_errors=True)
        raise
    shutil.rmtree(out, ignore_errors=True)
    os.replace(part, out)


def _build(store_db, out, previous, first_build):
    con = sqlite3.connect(f"file:{store_db}?mode=ro", uri=True)
    smeta = dict(con.execute("SELECT key, value FROM store_meta"))
    meta = {"store_sha": sha_file(store_db), "renderer_sha": sha_file(os.path.join(HERE, "renderer", "answer.py")), "counter": COUNTER,
            "titles_sha": sha_file(os.path.join(HERE, "renderer", "title_overrides.json")),
            "renderer_files_sha": renderer_files_sha(), "replies_base": smeta.get("replies_base"),
            "store_version": smeta.get("version", "?")}
    rr1.check_markers_fresh(con)                 # RV-4
    os.makedirs(os.path.join(out, "claims"), exist_ok=True)
    os.makedirs(os.path.join(out, "data"), exist_ok=True)
    rows = con.execute("SELECT id, claim_type, statement, orig_ref, orig_doi, status, credence, credence_basis, concept, updated_at, scope_note "
                       "FROM claims ORDER BY id").fetchall()
    index = []
    for r in rows:
        with open(os.path.join(out, "claims", f"{r[0]}.html"), "w", encoding="utf-8") as f:
            f.write(claim_page(con, r, meta))
        ref = rr1.work_label_short(con, r[0]) if rr1.work_flagged(con, r[0]) else (r[3] or "")[:120]
        index.append({"id": r[0], "k": r[1], "t": display_title(r[1], r[2], r[0])[:200], "s": r[5] or "", "c": r[8] or "", "r": ref, "d": r[4] or ""})
    with open(os.path.join(out, ".nojekyll"), "w") as f:
        f.write("")
    with open(os.path.join(out, "CNAME"), "w") as f:
        f.write("truthengineproject.com\n")
    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as f:
        f.write(page("Not found", '<h1>Page not found</h1><p>That address is not part of this snapshot. <a href="/index.html">Go to the home page</a> or <a href="/search.html">search the claims</a>.</p>', meta, depth=-1))
    with open(os.path.join(out, "data", "LICENSE-DATA.txt"), "w") as f:
        f.write("index.json is derived from FLoRA and FReD (FORRT), both licensed CC BY 4.0\n"
                "(https://creativecommons.org/licenses/by/4.0/). Changes and attribution: see methods.html#data.\n"
                "88 FLoRA records originate from SCORE (Center for Open Science; https://doi.org/10.17605/OSF.IO/DTZX4, CC0 1.0).\n"
                "Statuses and credences are the Truth Engine's own (CC BY 4.0). Neither FORRT, COS nor the database authors endorse them.\n")
    with open(os.path.join(out, "LICENSE.txt"), "w") as f:
        f.write("The Truth Engine public site.\nText, statuses, credences and layout: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).\n"
                "Code (HTML generator, scripts): MIT (text below).\nData: see data/LICENSE-DATA.txt and methods.html#data.\n" + "\n" + MIT_TEXT)
    with open(os.path.join(out, "data", "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))

    counts = {}
    for r in rows:
        counts[(r[1], r[5])] = counts.get((r[1], r[5]), 0) + 1
    concepts = [r for r in rows if r[1] == "concept"]

    # home
    choice_btns = "".join(f'<button type="button" class="choice" aria-pressed="false" data-choice="{k}" data-start="{s}" data-level="{lv}">{e(lbl)}</button>' for k, lbl, s, lv in CHOICES)
    home = f"""
<div class="banner"><img src="assets/banner-1200.png" width="1200" height="240" alt="The Truth Engine: calibrated, contestable knowledge"></div>
<section class="hero"><h1>How sure should you be?</h1>
<p class="lead">The Truth Engine keeps a public record of research claims: what each says, how well the evidence supports it, and what would change that. One read-only snapshot: {sum(1 for r in rows if r[1] == "concept")} concepts, {sum(1 for r in rows if r[1] == "effect")} findings, {sum(1 for r in rows if r[1] == "empirical"):,} replication records not yet split into findings, and {sum(1 for r in rows if r[1] == "paper")} paper indexes.</p>
<form class="search" action="search.html" method="get" role="search"><label for="q">Look up a claim, concept or DOI</label><div class="row"><input id="q" name="q" type="search" placeholder="e.g. ego depletion, power posing, 10.1037/…" autocomplete="off"><button type="submit">Look it up</button></div></form>
</section>
<section class="start" id="start" aria-labelledby="start-h"><h2 id="start-h">What brings you here? <span class="opt">(optional)</span></h2>
<p>Your answer only picks where you start. It never changes what any claim shows, and you can change it any time. {"It is saved in your browser, and we count answers in total, with nothing else attached (<a href=\"about.html#privacy\">how</a>)." if COUNTER else "It stays on your device."}</p>
<div class="choices">{choice_btns}</div>
<p class="note" id="start-note" aria-live="polite"></p>
</section>
<section class="ways"><h2>Ways in</h2><div class="cards">
<a class="card" href="search.html"><h3>Look it up</h3><p>Search every claim, concept and paper in the store.</p></a>
<a class="card" href="concepts.html"><h3>Browse concepts</h3><p>{len(concepts)} general claims: {sum(1 for c in concepts if c[5] != "Unassessed")} assessed from concept-level evidence, {sum(1 for c in concepts if c[5] == "Unassessed")} not yet.</p></a>
<a class="card" href="methods.html"><h3>How it works</h3><p>What each status means, how it is computed, and where to check our work.</p></a>
<div class="card soon"><h3>Learn it · Check it</h3><p>A teaching guide and a claim checker come later, each after its own published test.</p></div>
</div></section>
"""
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page("Home", home, meta))

    # search
    search = """
<h1>Look it up</h1>
<form class="search" id="search-form" role="search"><label for="q">Search claims, concepts, papers or a DOI</label>
<div class="row"><input id="q" type="search" autocomplete="off"><button id="go" type="button">Search</button></div></form>
<p class="note">Searching happens in your browser; nothing you type is sent anywhere.</p>
<div id="results" aria-live="polite"></div>
<noscript><p>Search needs JavaScript. You can <a href="concepts.html">browse concepts</a> instead.</p></noscript>
<script src="assets/search.js"></script>
"""
    with open(os.path.join(out, "search.html"), "w", encoding="utf-8") as f:
        f.write(page("Look it up", search, meta))

    # concepts
    order = list(CONCEPT_MEANING)
    cbody = ["<h1>Concepts</h1><p class=\"lead\">A concept's status comes from concept-level evidence only: meta-analyses and preregistered multi-site tests. Specific findings test it; they do not settle it on their own.</p>"]
    for st in order:
        group = [r for r in concepts if r[5] == st]
        if not group:
            continue
        cbody.append(f'<section><h2>{status_chip(st, "concept")} <span class="count">{len(group)}</span></h2><p class="meaning">{e(CONCEPT_MEANING.get(st, ""))}</p><ul class="list">')
        cbody += [f'<li><a href="claims/{e(r[0])}.html">{e(r[2])}</a></li>' for r in sorted(group, key=lambda r: r[2].lower())]
        cbody.append("</ul></section>")
    with open(os.path.join(out, "concepts.html"), "w", encoding="utf-8") as f:
        f.write(page("Concepts", "\n".join(cbody), meta))

    # methods
    frows = "".join(f'<tr><th scope="row">{status_chip(s)}</th><td>{e(m)}</td></tr>' for s, m in FINDING_MEANING.items())
    crows = "".join(f'<tr><th scope="row">{status_chip(s, "concept")}</th><td>{e(m)}</td></tr>' for s, m in CONCEPT_MEANING.items())
    kinds = "".join(f"<tr><td>{e(KIND_LABEL.get(k, k))}</td><td>{e(s or 'no status (index)')}</td><td>{n:,}</td></tr>"
                    for (k, s), n in sorted(counts.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))))
    methods = f"""
<h1>How it works</h1>
<p class="lead">Statuses come from fixed rules applied to coded evidence, and the rules are set out in full below. No one, including the project, can change a status by asking; only new evidence, a corrected coding, or a ruling under criteria fixed in advance can (the rule for how a contest ruling sets a status is still being written, and no contest has been ruled on).</p>
<section id="statuses"><h2>What the statuses mean</h2>
<p><strong>Status is not truth.</strong> A status says how the evidence stands today and what it rests on. Each claim page says what would change it.</p>
<h3 id="rules">Findings and replication records</h3>
<p>The status counts successful and failed replications, as the source databases code them. Mixed or uninformative results do not count either way. It does not weigh how independent the replications are.</p>
<table><tbody>{frows}</tbody></table>
<h3>Concepts (general claims)</h3>
<p>A concept's status uses only concept-level evidence: uncorrected meta-analyses, bias-corrected meta-analyses (or meta-analyses of preregistered studies only), and preregistered multi-site tests. The specific findings under a concept never set its status. Each item is coded as supporting, null, opposite or inconclusive. Items coded as not counted (for example, a test of a narrower sub-claim) are left out. With only uncorrected meta-analyses, any one that does not support the claim, including an inconclusive one, makes the status Contested. Once any bias-corrected or multi-site evidence exists, uncorrected meta-analyses no longer affect the status, and among the stronger evidence inconclusive items count neither way (if all of it is inconclusive, the status is Contested). Items not yet checked against their source still count, but are flagged; where the status depends on them, the page says it is provisional. The rules were written before any concept evidence was collected, and are applied in this order, the first that fits deciding the status:</p>
<table><tbody>{crows}</tbody></table>
</section>
<section><h2>Four kinds of record</h2><ul>
<li><strong>Concept:</strong> a general claim (for example, that a phenomenon exists). Its status uses concept-level evidence only.</li>
<li><strong>Finding:</strong> one specific, tested effect from a paper.</li>
<li><strong>Paper:</strong> an index of the findings it reports. A paper has no status of its own.</li>
<li><strong>Claim (paper-level):</strong> a record not yet split into findings. Read it as describing the replications listed, not the paper's whole topic.</li>
</ul></section>
<section><h2>What is in this snapshot</h2><table><thead><tr><th scope="col">Kind</th><th scope="col">Status</th><th scope="col">Records</th></tr></thead><tbody>{kinds}</tbody></table></section>
<section><h2>Credence</h2><p>For findings and paper-level claims with replication records, the credence is the estimated chance that a new, well-powered replication succeeds. It comes from an empirical-Bayes beta-binomial model fitted across the store's replication records (prior a = 0.254, b = 0.227), updated with the record's own successes and failures. It is not the probability that the claim is true. Concepts carry no single credence: that chance is defined for a specific finding, not a general claim.</p></section>
<section id="data"><h2>Where the data comes from</h2>
<p>The replication records in this snapshot come from two open databases run by FORRT, the Framework for Open and Reproducible Research Training. Both are licensed <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>:</p>
<ul>
<li><strong>FLoRA</strong>, the FORRT Library of Reproduction and Replication Attempts (<a href="https://forrt.org/replication-hub/flora/">forrt.org/replication-hub/flora</a>), maintained by FORRT and community contributors: the release of mid-November 2026, downloaded on 17 November (file sha256 <code>a74349bf…</code>).</li>
<li><strong>FReD</strong>, the FORRT Replication Database: Röseler, L., Kaiser, L., Doetsch, C., et al. (2024). The Replication Database: Documenting the Replicability of Psychological Science. <em>Journal of Open Psychology Data</em>, 12(1), 8. <a href="https://doi.org/10.5334/jopd.101">doi.org/10.5334/jopd.101</a>. We used the FReD workbook created on 1 February 2026 (file sha256 <code>59545e3f…</code>).</li>
<li><strong>SCORE.</strong> 88 of the FLoRA records come from the SCORE program (Center for Open Science, funded by DARPA), whose data and code repository (<a href="https://doi.org/10.17605/OSF.IO/DTZX4">osf.io/dtzx4</a>) is released under <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0 1.0</a>. We credit it here all the same.</li>
</ul>
<p><strong>Changes we made:</strong> we matched records to original findings, merged duplicates, split paper-level records into findings where the data allowed, and computed statuses and credences with our own rules. We do not reproduce the passages from replication papers that the outcome labels were read from; each record links to its sources instead. The databases' own outcome labels describe how replication authors characterised their results; a failed replication does not by itself show that an original finding was false. Concept-level evidence (meta-analyses and multi-site tests) was coded by the project's AI agents; items not checked against their source are marked as such, and those checks can themselves be wrong.</p>
<p>Neither FORRT, the Center for Open Science nor the database authors endorse this site or its ratings.</p>
<p><strong>This site's own content</strong> (text, statuses, credences and page layout) is licensed <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>, like the project's public records; the site's code is MIT-licensed. The data it builds on keeps the licences above.</p></section>
<section><h2>Check our work</h2><ul>
<li>The project's tests are pre-registered: each plan is sealed before its results exist (and, since 23 November 2026, independently timestamped), and plans and results are published in the <a href="{RECORDS}">public records</a>.</li>
<li>Every page shows the snapshot and renderer fingerprints it was built from.</li>
<li>Errors we find, or are told about, are logged in <a href="{RECORDS}/blob/main/CORRECTIONS.md">CORRECTIONS.md</a>.</li>
<li>The results of every pre-registered test, whatever they show, are in the public records. Write-ups appear on <a href="{SUBSTACK}">the project's Substack</a>.</li>
</ul></section>
"""
    with open(os.path.join(out, "methods.html"), "w", encoding="utf-8") as f:
        f.write(page("How it works", methods, meta))

    about = f"""
<h1>About</h1>
<p class="lead">The Truth Engine is an open project to record how sure to be about research claims, and why, in a way anyone can check and contest.</p>
<section><h2>Who runs it</h2><p>One human project lead makes the decisions and approves every release. The work is done mainly with AI agents (Claude, by Anthropic): they wrote the code, coded the concept-level evidence, worded the general claims and split paper-level records into findings. Their output is checked by separate agents that did not produce it; the lead reads selected outputs, not everything. Every AI provider used is listed in the <a href="{RECORDS}">public records</a>. Anthropic does not fund the project; it runs on the lead's own subscription credits.</p></section>
<section id="ai"><h2>AI on this site</h2><p>Nothing on this site is generated as you read it: every page was built in advance from the store snapshot. When AI tools are added (a teaching guide and a claim checker), each will say which model runs it, that it cannot change a status, and how a change of model provider is handled.</p></section>
<section id="languages"><h2>Languages</h2><p>This site is in English only, and the English text is the official version. Your browser can translate these pages, but such translations are unofficial and can change what a term means. The status names (Robust, Supported, Contested, Disfavored and the rest) are left in English on purpose, because each has an exact meaning set out on the <a href="methods.html#statuses">methods page</a>.</p>
<div class="langs" translate="no">
<p lang="es">Este sitio está solo en inglés, y el texto en inglés es la versión oficial. Su navegador puede traducir estas páginas; esas traducciones no son oficiales y pueden cambiar el sentido de términos como los nombres de los estados, que se dejan en inglés.</p>
<p lang="fr">Ce site est uniquement en anglais, et le texte anglais fait foi. Votre navigateur peut traduire ces pages ; ces traductions ne sont pas officielles et peuvent altérer le sens de termes comme les noms des statuts, qui restent en anglais.</p>
<p lang="de">Diese Website ist nur auf Englisch verfügbar; maßgeblich ist der englische Text. Ihr Browser kann diese Seiten übersetzen. Solche Übersetzungen sind inoffiziell und können die Bedeutung von Begriffen wie den Statusbezeichnungen verändern, die auf Englisch belassen werden.</p>
<p lang="pt">Este site está apenas em inglês, e o texto em inglês é a versão oficial. O seu navegador pode traduzir estas páginas; essas traduções não são oficiais e podem alterar o sentido de termos como os nomes dos estados, que ficam em inglês.</p>
<p lang="zh-Hans">本网站仅提供英文版本，以英文文本为准。您的浏览器可以翻译这些页面；此类翻译并非官方译文，可能改变一些术语的含义，例如状态名称（状态名称保留英文）。</p>
<p lang="ja">このサイトは英語のみで提供しており、英語の本文が正式版です。ブラウザでこれらのページを翻訳できますが、その翻訳は非公式であり、ステータス名などの用語の意味が変わる場合があります（ステータス名は英語のまま表示されます）。</p>
<p lang="ar" dir="rtl">هذا الموقع متاح باللغة الإنجليزية فقط، والنص الإنجليزي هو النسخة الرسمية. يمكن لمتصفحك ترجمة هذه الصفحات، لكن هذه الترجمات غير رسمية وقد تغيّر معنى بعض المصطلحات مثل أسماء الحالات، التي تُترك باللغة الإنجليزية.</p>
</div></section>
<section id="privacy"><h2>Privacy</h2><p>This site sets no cookies and runs no analytics{" beyond the answer counter" if COUNTER else ""}, and it loads nothing from other sites{" except the answer counter described below" if COUNTER else ""}. GitHub, which hosts it, receives visitors' IP addresses as any web host does. Your answer to "What brings you here?" is stored in your own browser. Searches run in your browser; what you type is not sent anywhere (with scripts turned off, a search from the home page puts the words in the page address, which GitHub receives).</p>
{{COUNT_SECTION}}</section>
<section id="authors"><h2>For authors, supervisors and editors</h2><p>{DISPUTES_TEXT} You can dispute a rating, and put a reply of up to 1,000 words on the record beside it. Ratings here come from replication records and coded evidence; none is a finding about you or your conduct.</p></section>
"""
    if COUNTER:
        count_section = (f'<p><strong>Counting the answers.</strong> To learn who uses the site, we count the answers in total. When you pick one, your browser sends only its name '
                         f'(for example "learn") to our counter at <code>{e(COUNTER)}</code>, once per answer on each device; your browser also keeps a small note (<code>te-counted-learn</code>, for example) so it does not send the same answer twice. This page also asks the counter for the current totals each time it is opened. Both requests carry no cookie and no referrer. The counter keeps one running total per answer and nothing else: '
                         'not your IP address, not the time, not which pages you read. Cloudflare, which runs the counter, handles the connection as any web host does; we have turned its request logging off. '
                         'The totals can be inflated by anyone who sends fake answers, so treat them as rough.</p>'
                         '<div id="totals" class="note" aria-live="polite">Current totals load here.</div>')
    else:
        count_section = '<p><strong>Counting the answers.</strong> Not switched on yet. Before it is, this page will say exactly what is sent and kept.</p>'
    about = about.replace("{COUNT_SECTION}", count_section)
    with open(os.path.join(out, "about.html"), "w", encoding="utf-8") as f:
        f.write(page("About", about, meta))

    if rr1.STALE_OPEN:      # RR-1 change 1 (W-3): omitted, logged in BUILD.json, and named here for the lead
        print("awaiting the lead's approval (omitted): " + " ".join(sorted(rr1.STALE_OPEN)))
    if con.execute("SELECT 1 FROM sqlite_master WHERE name='reply_markers'").fetchone():
        rows_m = {(a, b, c, str(d)) for a, b, c, d in con.execute("SELECT rpl_id, claim_id, attach_kind, attach_id FROM reply_markers")}
        missing = rows_m - rr1.PLACED
        if missing:
            raise SystemExit("reply markers not placed: " + " ".join(sorted(f"{a}/{b}/{c}" for a, b, c, _ in missing)[:10]))
    flagged_n = students_scan(con, out)
    if wording_check.PATTERNS_SHA256 is None or wording_check.P["sha"] != wording_check.PATTERNS_SHA256:
        raise SystemExit("wording check: the pattern list is not frozen and pinned (RV-14)")
    shown = sorted(rr1.SHOWN)
    prev = set(json.load(open(previous)).get("findings_shown", []) or []) if previous else set()
    write_assets(out)
    with open(os.path.join(out, "BUILD.json"), "w") as f:
        json.dump({"version": VERSION, "store_sha256": meta["store_sha"], "renderer_sha256": meta["renderer_sha"], "titles_sha256": meta["titles_sha"], "counter": meta["counter"],
                   "builder_sha256": sha_file(os.path.abspath(__file__)), "pages": len(rows) + 5,
                   "renderer_files": {n: sha_file(os.path.join(HERE, "renderer", n)) for n in RENDERER_FILES},
                   "wording_patterns_sha256": wording_check.P["sha"],
                   "findings_shown": shown, "findings_omitted": sorted([list(x) for x in rr1.OMITTED]),
                   "findings_first_shown": sorted(set(shown) - prev), "first_build": bool(first_build),
                   "renderer_files_sha256": meta["renderer_files_sha"], "flagged_works_scanned": flagged_n}, f, indent=1)
    print(f"built {len(rows)} claim pages + 5 pages into {out}")


def write_assets(out):
    a = os.path.join(out, "assets")
    os.makedirs(a, exist_ok=True)
    with open(os.path.join(a, "style.css"), "w") as f:
        f.write(CSS)
    with open(os.path.join(a, "start.js"), "w") as f:
        f.write(START_JS)
    with open(os.path.join(a, "search.js"), "w") as f:
        f.write(SEARCH_JS)
    import shutil
    for name in ("banner-1200.png", "favicon-64.png", "apple-touch-icon.png"):
        shutil.copyfile(os.path.join(HERE, "brand", name), os.path.join(a, name))


CSS = """
:root{--navy:#0F1B2D;--amber:#E8A33D;--ivory:#F5F1E8;--ink:#1b2333;--muted:#556070;--line:#d9d3c4;--card:#fffdf8;
--robust:#1f6f43;--supported:#3d7a2a;--common:#8a6a00;--pending:#5a5f6b;--contested:#7a3e8e;--disfavored:#9a3324;--unassessed:#5a5f6b}
*{box-sizing:border-box}html{font-size:17px}
body{margin:0;background:var(--ivory);color:var(--ink);font-family:Inter,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.55}
a{color:#1d4f91}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #1d4f91;outline-offset:2px}.top a:focus-visible{outline-color:#E8A33D}
.skip{position:absolute;left:-999px}.skip:focus{left:8px;top:8px;background:#fff;padding:6px 10px;z-index:9}
.top{background:var(--navy)}.top nav{max-width:960px;margin:0 auto;display:flex;flex-wrap:wrap;gap:18px;align-items:center;padding:12px 20px}
.top a{color:#f5f1e8;text-decoration:none;font-size:.95rem}.top a:hover{text-decoration:underline}
.brand{font-weight:700;margin-right:auto;display:inline-flex;align-items:center;gap:8px}.mark{display:block}
.banner{background:var(--navy);border-radius:12px;overflow:hidden;margin:4px 0 8px}.banner img{display:block;width:100%;height:auto}
main{max-width:960px;margin:0 auto;padding:24px 20px 48px}
h1{font-size:1.9rem;line-height:1.25;margin:.4em 0}h2{font-size:1.25rem;margin:1.6em 0 .5em}h3{margin:.2em 0}
.lead{font-size:1.1rem;color:var(--ink);max-width:46em}.note{color:var(--muted);font-size:.9rem}.opt{font-weight:400;color:var(--muted);font-size:.9rem}
.hero{padding:12px 0 8px}
.search label{display:block;font-weight:600;margin-bottom:6px}.search .row{display:flex;gap:8px;max-width:640px}
.search input{flex:1;padding:10px 12px;font-size:1rem;border:1px solid #9aa3b2;border-radius:8px;background:#fff}
button{font:inherit;padding:10px 16px;border-radius:8px;border:1px solid var(--navy);background:var(--navy);color:#fff;cursor:pointer}
.choices{display:flex;flex-wrap:wrap;gap:8px}.choice{background:var(--card);color:var(--ink);border:1px solid var(--line)}
.choice[aria-pressed=true]{border:2px solid var(--navy);background:#fff6e5}.choice[aria-pressed=true]::before{content:'\\2713\\00a0'}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.card{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:var(--ink);text-decoration:none}
.card:hover{border-color:var(--navy)}.card.soon{border-style:dashed}.card p{margin:.3em 0 0;color:var(--muted);font-size:.92rem}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.85rem;font-weight:600;color:#fff;vertical-align:middle}
.s-robust{background:var(--robust)}.s-supported{background:var(--supported)}.s-common{background:var(--common)}.s-pending{background:var(--pending)}
.s-contested{background:var(--contested)}.s-disfavored{background:var(--disfavored)}.s-unassessed{background:var(--unassessed)}.s-none{background:#5f6470}
.status-row{display:flex;flex-wrap:wrap;gap:12px;align-items:center;color:var(--muted);font-size:.9rem}.cid{font-family:ui-monospace,Menlo,monospace}
.langs p{color:var(--muted);margin:.4em 0}.scope{color:var(--muted);max-width:46em}.meaning{background:var(--card);border-left:4px solid var(--amber);padding:8px 12px;max-width:46em}
.crumb{font-size:.9rem;color:var(--muted)}
.answer{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:4px 18px 12px}
.r{margin:.25em 0}.d1{margin-left:1.2em}.d2{margin-left:2.4em}.d3{margin-left:3.6em}.d4{margin-left:4.8em}
table{border-collapse:collapse;width:100%;font-size:.92rem;background:var(--card)}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
thead th{background:#ece6d8}code{font-family:ui-monospace,Menlo,monospace;font-size:.85em;word-break:break-all}
.list{columns:2 280px;padding-left:1.1em}.count{color:var(--muted);font-size:1rem}
.result{padding:10px 0;border-bottom:1px solid var(--line)}.result .meta{font-size:.85rem;color:var(--muted)}
.foot{border-top:1px solid var(--line);color:var(--muted);font-size:.85rem}.foot p{max-width:960px;margin:0 auto;padding:16px 20px}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

MIT_TEXT = 'MIT License\n\nCopyright (c) 2026 The Truth Engine project\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n'

START_JS = r"""(function(){
var KEY='te-start';function get(){try{return localStorage.getItem(KEY)}catch(e){return null}}
var me=document.currentScript,C=me&&me.getAttribute('data-counter');
var hf=document.querySelector('form[action="search.html"]');if(hf)hf.addEventListener('submit',function(ev){var v=(document.getElementById('q')||{}).value||'';ev.preventDefault();window.location.href='search.html#q='+encodeURIComponent(v)});
function count(k){if(!C)return;var f='te-counted-'+k;try{if(localStorage.getItem(f))return;localStorage.setItem(f,'1')}catch(e){return}
try{fetch(C+'/count',{method:'POST',body:k,mode:'cors',credentials:'omit',keepalive:true,referrerPolicy:'no-referrer'}).catch(function(){})}catch(e){}}
var tot=document.getElementById('totals');if(tot&&C){fetch(C+'/totals',{credentials:'omit',referrerPolicy:'no-referrer'}).then(function(r){return r.json()}).then(function(j){
var names={news:'Checking a claim',learn:'Learning a topic',course:'Studying for a course',research:'Researching or teaching',author:'Author, supervisor or editor',review:'Reviewing the engine',browse:'Just browsing'};
tot.textContent='Totals so far: '+Object.keys(names).map(function(k){return names[k]+' '+(j[k]||0)}).join(' · ')}).catch(function(){tot.textContent='Totals could not be loaded.'})}
function set(v){try{localStorage.setItem(KEY,v)}catch(e){}}
var btns=document.querySelectorAll('.choice');if(!btns.length)return;
var note=document.getElementById('start-note');
var where={search:'search.html',concepts:'concepts.html',methods:'methods.html',authors:'about.html#authors',home:null};
function mark(k){btns.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.choice===k?'true':'false')})}
var cur=get();if(cur)mark(cur);
btns.forEach(function(b){b.addEventListener('click',function(){set(b.dataset.choice);mark(b.dataset.choice);count(b.dataset.choice);
var to=where[b.dataset.start];if(to){window.location.href=to}else if(note){note.textContent='Saved on this device. Explore from here.'}})});
})();"""

SEARCH_JS = r"""(function(){
var q=document.getElementById('q'),go=document.getElementById('go'),out=document.getElementById('results');var data=null;
var kind={concept:'Concept',effect:'Finding',paper:'Paper',empirical:'Claim (paper-level)'};
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function load(cb){if(data)return cb();fetch('data/index.json').then(function(r){return r.json()}).then(function(j){data=j;cb()})}
function run(){var t=(q.value||'').trim().toLowerCase();if(!t){out.innerHTML='';return}
load(function(){var words=t.split(/\s+/);var hits=data.filter(function(r){var hay=(r.t+' '+r.c+' '+r.r+' '+r.d).toLowerCase();
return words.every(function(w){return hay.indexOf(w)>=0})});
hits.sort(function(a,b){var o={concept:0,paper:1,effect:2,empirical:3};return (o[a.k]-o[b.k])});
if(!hits.length){out.innerHTML='<p><strong>Not assessed.</strong> Nothing in this snapshot matches. The engine adds nothing from general knowledge.</p>';return}
out.innerHTML='<p class="note">'+hits.length+' match'+(hits.length===1?'':'es')+(hits.length>100?'; showing the first 100':'')+'</p>'+
hits.slice(0,100).map(function(r){return '<div class="result"><a href="claims/'+esc(r.id)+'.html">'+esc(r.t)+'</a><div class="meta">'+esc(kind[r.k]||r.k)+(r.s?' · '+esc(r.s):'')+(r.c?' · concept: '+esc(r.c):'')+'</div></div>'}).join('')})}
go.addEventListener('click',run);var fm=document.getElementById('search-form');if(fm)fm.addEventListener('submit',function(ev){ev.preventDefault();run()});q.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();run()}});
var p=new URLSearchParams(location.search).get('q')||new URLSearchParams(location.hash.slice(1)).get('q');if(p){q.value=p;run()}
})();"""

if __name__ == "__main__":
    args = sys.argv[1:]
    previous, first_build = None, False
    if "--first-build" in args:
        first_build = True
        args.remove("--first-build")
    if "--previous" in args:
        i = args.index("--previous")
        previous = args[i + 1]
        del args[i:i + 2]
    if len(args) not in (2, 4):
        print(__doc__)
        sys.exit(1)
    if "--counter" in args:
        i = args.index("--counter")
        COUNTER = args[i + 1].rstrip("/")
        if not COUNTER.startswith("https://"):
            sys.exit("--counter must be an https URL")
        del args[i:i + 2]
    main(args[0], args[1], previous, first_build)
