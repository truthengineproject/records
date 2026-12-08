#!/usr/bin/env python3
"""Replies tool for the lead's computer (RR-1 D150 §2, §3; KA-1 D160; RR-1 change 1 D163). Version 1.2, 2026-12-08
(1.0 plus the fresh check records-audit/replies-tool-check.md, F-1 to F-15; 1.2 plus its re-check, R-1 to R-7;
1.3, D170: on flagged work a reply about one finding is labelled "About a finding (<id>) in <work>", scope audit SA-RR1 run 2).
DRAFT until its D-row. Standard library only. It handles reply text, so it runs ONLY on the lead's computer and its
output is never given to any agent (RR-1 §2). It never prints reply text: errors give ids, offsets and hashes only.

The public replies repository (`truthengineproject/replies`, served at REPLIES_BASE) is laid out as:
  index.json                     {"shown": [{"rpl_id", "sha256"}]}  -- every version ever published, in order
  versions/<RPL>.txt             the published text, byte for byte (its sha256 is the index's and DS-1's)
  versions/<RPL>.json            metadata, no text: role, signature, version, claims, dates, removal grounds, hashes
  translations/<RPL>.<lang>.txt  machine translation of the published text, with translations/<RPL>.<lang>.json
                                 (records the sha256 of the text it translates; a stale translation is never shown)
  answers/<RPL>.txt              the project's answer, written by the lead (RR-1 §7.2), with answers/<RPL>.json
                                 (records the sha256 of the text it answers; after a takedown it is withdrawn and
                                 may be written again)
  withdrawn.json                 every path a takedown withdrew; `check` requires each to be no longer served
  <RPL>.html, index.html         the pages, built by `pages`

Commands (one per run):
  markers  EXPORT.json REPO/index.json OUT/reply_markers.json
      RR-1 §2 "markers cross by file": only rpl_id, claim_id, role, claim_version, status_at_writing, and only for
      versions in the replies index (published); ordered by each respondent's first receipt per claim (SA-2 §8 (e)),
      then version number. Then run `build_store_v05.py markers`.
  publish  EXPORT.json REPO
      Adds every exported version not yet in the repository (versions/*.txt and *.json, index.json). A text file
      already there is never changed by `publish`; a version whose text differs is refused.
  takedown REPO RPL FILE DS1_DIR
      RR-1 §3.7, after DS-1 `takedown` with the same FILE: checks FILE with DS-1's own takedown rule against the
      published file, replaces that one version file and its index hash, withdraws its translations, and prints
      every path whose history must be rewritten. Then export with the updated index, `publish`, `pages`.
  translation REPO RPL LANG TOOL FILE
      Stores a machine translation of the PUBLISHED text, made with DeepL, Google Translate or Microsoft Translator
      (RR-1 §3.6). LANG is the language of the reply (the translation is into English).
  answer   REPO RPL FILE --checker DIR
      Stores the project's answer, after the frozen wording check (W1, W6; kind project_answer) passes.
  pages    REPO STORE_DB RENDERER_DIR
      Builds index.html and one page per version: the D127 §5 label verbatim, the status-changed line computed on
      STORE_DB as SA-2 does, the students rule with the renderer's own rr1_display.py (RENDERER_DIR),
      the text (escaped; removal marks shown; links clickable with rel="nofollow ugc noopener"), the signature, the
      translation, the project's answer, and the other versions of the same reply.
  check    REPO [--base URL | --local DIR]
      Live check: every file of the repository (pages, index, versions, translations, answers) must be served at
      the base with the same sha256, and every shown version must have its file and page.
  selftest
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.request

VERSION = "1.3"
REPLIES_BASE = "https://truthengineproject.github.io/replies/"
SITE = "https://truthengineproject.com/claims/"
D127_S4 = ("https://github.com/truthengineproject/records/blob/main/plans/d127-disputes-policy/"
           "disputes-right-of-reply-D127.md#4")
RPL_RE = re.compile(r"^RPL-(\d{4}-\d{4})-([0-9a-f]{8})-v(\d{1,4})$")
EXPORT_KEYS = {"rpl_id", "ref", "role", "signature", "version", "claims", "screened_date", "published_text",
               "removal_grounds", "published_sha256", "first_received"}
MARKER_KEYS = ("rpl_id", "claim_id", "role", "claim_version", "status_at_writing")
ROLES = ("author", "supervisor", "journal", "parent_guardian")
LABEL_WHO = {"author": "the author", "supervisor": "the thesis supervisor", "journal": "the journal",
             "parent_guardian": "the author's parent or guardian"}           # RR-1 §9 Q6 reading
GROUNDS = {"a": "personal data about anyone other than the respondent",                 # D127 §5, verbatim
           "b": "allegations of misconduct, fraud or dishonesty against a named person",
           "c": "threats, harassment or slurs", "d": "material plainly unlawful to publish"}
WORDING_CHECK_SHA256 = "f22b83fb173e994c335d06cbd8d8da204fa96625d68cc60fabc4796b7a09cd09"   # D162 v2.0 (F-12)
TOOLS = ("DeepL", "Google Translate", "Microsoft Translator")                           # RR-1 §3.6 (F-11)
BIDI = "\u200b\u200c\u200d\u2060\ufeff\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200e\u200f"
MARK_RE = re.compile(r"\[removed under section 5: ([a-d])\]")
LANG_RE = re.compile(r"^[a-z]{2,3}(-[A-Z]{2})?$")


class Refused(Exception):
    pass


def fail(msg):
    raise Refused(msg)


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()


def read_json(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        fail(f"{os.path.basename(p)}: not readable JSON")


def write_new(path, data, allow_replace=False):
    """Write a file; never change an existing one unless allowed. Bytes are UTF-8, LF line ends."""
    b = data if isinstance(data, bytes) else data.encode("utf-8")
    if os.path.exists(path) and not allow_replace:
        if open(path, "rb").read() != b:
            fail(f"{os.path.relpath(path)}: already there with different content; files are never changed (RR-1 §3.4)")
        return False
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    open(tmp, "wb").write(b)
    os.replace(tmp, path)
    return True


def dumps(o):
    return json.dumps(o, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


# ------------------------------------------------------------------ export
def load_export(path):
    """The DS-1 `replies-export` output, checked: exact keys, id format, text hash, marks against grounds."""
    d = read_json(path)
    recs = d.get("replies") if isinstance(d, dict) else None
    if not isinstance(recs, list):
        fail("export: no 'replies' list")
    seen = set()
    for i, r in enumerate(recs):
        if not isinstance(r, dict) or set(r) != EXPORT_KEYS:
            fail(f"export entry {i}: keys are not exactly the RR-1 §3.3 fields")
        m = RPL_RE.match(r["rpl_id"] if isinstance(r["rpl_id"], str) else "")
        if not m or r["ref"] != "DSP-" + m.group(1) or int(m.group(3)) != r["version"] or r["role"] not in ROLES:
            fail(f"export entry {i}: rpl_id, ref, version or role inconsistent")
        if r["rpl_id"] in seen:
            fail(f"export entry {i} ({r['rpl_id']}): duplicate")
        seen.add(r["rpl_id"])
        if not isinstance(r["published_text"], str) or sha(r["published_text"]) != r["published_sha256"]:
            fail(f"{r['rpl_id']}: published_sha256 is not the sha256 of its text")
        if sorted(MARK_RE.findall(r["published_text"])) != sorted(g[0] for g in r["removal_grounds"]):
            fail(f"{r['rpl_id']}: removal marks do not match the recorded grounds")
        if not isinstance(r["claims"], dict) or not r["claims"] or set(r["claims"]) != set(r["first_received"]):
            fail(f"{r['rpl_id']}: claims and first_received do not match")
        for c, v in r["claims"].items():
            if not (isinstance(v, dict) and isinstance(v.get("v"), str) and v["v"].startswith(c + "@")):
                fail(f"{r['rpl_id']}: claim version for {c} is malformed")
    return recs


# ------------------------------------------------------------------ 1. markers
def markers(export_path, index_path, out_path):
    recs = load_export(export_path)
    shown = {e["rpl_id"]: e["sha256"] for e in read_json(index_path).get("shown", [])}
    entries = []
    for r in recs:
        if r["rpl_id"] not in shown:
            continue                                        # screened but not published: no marker (SA-2 §2; F-1)
        if shown[r["rpl_id"]] != r["published_sha256"]:
            fail(f"{r['rpl_id']}: export text hash differs from the index")
        for c, v in r["claims"].items():
            if not (isinstance(r["first_received"].get(c), str) and re.match(r"^\d{4}-\d{2}-\d{2}$", r["first_received"][c])):
                fail(f"{r['rpl_id']}: first receipt date for {c} is missing (F-6)")
            g = RPL_RE.match(r["rpl_id"])
            entries.append(((r["first_received"][c], r["ref"], g.group(2), int(g.group(3)), c),
                            {"rpl_id": r["rpl_id"], "claim_id": c, "role": r["role"], "claim_version": v["v"],
                             "status_at_writing": v.get("status")}))
    entries.sort(key=lambda t: t[0])
    out = [e for _, e in entries]
    for e in out:                                           # RR-1 §2: a schema test refuses any other key
        if tuple(sorted(e)) != tuple(sorted(MARKER_KEYS)):
            fail("marker entry has keys other than the RR-1 §3.5 fields")
    write_new(out_path, json.dumps(out, ensure_ascii=False, indent=1) + "\n", allow_replace=True)
    return len(out)


# ------------------------------------------------------------------ 2. publish
def _meta(r):
    return {"rpl_id": r["rpl_id"], "ref": r["ref"], "role": r["role"], "signature": r["signature"], "version": r["version"],
            "claims": r["claims"], "screened_date": r["screened_date"], "removal_grounds": r["removal_grounds"],
            "published_sha256": r["published_sha256"], "first_received": r["first_received"]}


def publish(export_path, repo):
    """Add every exported version not yet in the repository. A version already there must have the same text hash;
    its metadata file is rewritten only when it still carries an older hash (after `takedown`)."""
    recs = load_export(export_path)
    idx_path = os.path.join(repo, "index.json")
    idx = read_json(idx_path) if os.path.exists(idx_path) else {"shown": []}
    have = {e["rpl_id"]: e["sha256"] for e in idx["shown"]}
    added, refreshed = [], []
    for r in recs:
        t = os.path.join(repo, "versions", r["rpl_id"] + ".txt")
        j = os.path.join(repo, "versions", r["rpl_id"] + ".json")
        if r["rpl_id"] in have:
            if have[r["rpl_id"]] != r["published_sha256"] or sha(open(t, "rb").read()) != r["published_sha256"]:
                fail(f"{r['rpl_id']}: export text differs from the published file; a change is made only by `takedown` (RR-1 §3.7)")
            if read_json(j).get("published_sha256") != r["published_sha256"]:
                write_new(j, dumps(_meta(r)), allow_replace=True)
                refreshed.append(r["rpl_id"])
            continue
        write_new(t, r["published_text"])
        write_new(j, dumps(_meta(r)))
        idx["shown"].append({"rpl_id": r["rpl_id"], "sha256": r["published_sha256"]})
        added.append(r["rpl_id"])
    write_new(idx_path, dumps(idx), allow_replace=True)
    return added, refreshed


def takedown(repo, rpl, path, ds1_dir):
    """RR-1 §3.7, after DS-1 `takedown`: replace one version file with the same takedown text (FILE is the one given to
    DS-1 as --published-file), checked by DS-1's own rule; update the index; withdraw the version's translations.
    Returns the new sha256 and every path whose history the lead must rewrite (F-3)."""
    p = _need_version(repo, rpl)
    sys.path.insert(0, os.path.abspath(ds1_dir))
    import dispute_store as DS
    try:
        nt, ot = open(path, encoding="utf-8").read(), open(p, encoding="utf-8").read()
    except UnicodeDecodeError:
        fail("takedown text is not UTF-8")
    if not DS._takedown_marks(ot, nt):
        fail(f"{rpl}: not the published text with further passages replaced by marks (DS-1 takedown rule; RR-1 §3.7)")
    idx_path = os.path.join(repo, "index.json")
    idx = read_json(idx_path)
    for e in idx["shown"]:
        if e["rpl_id"] == rpl:
            e["sha256"] = sha(nt)
    write_new(p, nt, allow_replace=True)
    write_new(idx_path, dumps(idx), allow_replace=True)
    rewrite = [os.path.join("versions", rpl + ".txt"), os.path.join("versions", rpl + ".json"), rpl + ".html"]
    tdir = os.path.join(repo, "translations")
    withdrawn = []
    for f in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        if f.startswith(rpl + "."):
            os.remove(os.path.join(tdir, f))                  # withdrawn: it translates removed material (F-3)
            withdrawn.append(os.path.join("translations", f))
    for f in (rpl + ".txt", rpl + ".json"):                   # the answer may quote removed material (R-3)
        if os.path.exists(os.path.join(repo, "answers", f)):
            os.remove(os.path.join(repo, "answers", f))
            withdrawn.append(os.path.join("answers", f))
    wpath = os.path.join(repo, "withdrawn.json")
    wd = read_json(wpath) if os.path.exists(wpath) else {"withdrawn": []}
    wd["withdrawn"] = sorted(set(wd["withdrawn"]) | {w.replace(os.sep, "/") for w in withdrawn})
    write_new(wpath, dumps(wd), allow_replace=True)
    return sha(nt), rewrite + withdrawn


# ------------------------------------------------------------------ 3. translation and answer
def _need_version(repo, rpl):
    if not RPL_RE.match(rpl or ""):
        fail("not an RPL id")
    p = os.path.join(repo, "versions", rpl + ".txt")
    if not os.path.exists(p):
        fail(f"{rpl}: not published in this repository")
    return p


def _unwithdraw(repo, rels):
    """A successor file written at a withdrawn path is served again; `check` then compares it by hash, so a stale
    served copy of the withdrawn file is still caught."""
    wpath = os.path.join(repo, "withdrawn.json")
    if os.path.exists(wpath):
        wd = read_json(wpath)
        wd["withdrawn"] = [w for w in wd["withdrawn"] if w not in rels]
        write_new(wpath, dumps(wd), allow_replace=True)


def translation(repo, rpl, lang, tool, path):
    vp = _need_version(repo, rpl)
    if not LANG_RE.match(lang) or lang == "en":
        fail("LANG is the reply's language, a code such as 'fr' or 'pt-BR', not 'en'")
    if tool not in TOOLS:
        fail(f"tool must be one of {TOOLS} (RR-1 §3.6); never an AI chat model")
    rec = os.path.join(repo, "translations", f"{rpl}.{lang}.json")
    if os.path.exists(rec):
        fail(f"{rpl}: a {lang} translation is already stored")
    text = open(path, encoding="utf-8").read()
    src = sha(open(vp, "rb").read())
    write_new(os.path.join(repo, "translations", f"{rpl}.{lang}.txt"), text)
    write_new(rec, dumps({"rpl_id": rpl, "source_lang": lang, "target_lang": "en", "tool": tool, "sha256": sha(text),
                          "source_sha256": src}))
    _unwithdraw(repo, [f"translations/{rpl}.{lang}.txt", f"translations/{rpl}.{lang}.json"])
    return sha(text)


def answer(repo, rpl, path, checker_dir):
    vp = _need_version(repo, rpl)
    sys.path.insert(0, os.path.abspath(checker_dir))
    if sha(open(os.path.join(checker_dir, "wording_check.py"), "rb").read()) != WORDING_CHECK_SHA256:
        fail("wording_check.py is not the frozen v2.0 (D162)")
    import wording_check as W                                         # the frozen check (D162); never allow-listed (D163)
    if W.PATTERNS_SHA256 is None or W.P["sha"] != W.PATTERNS_SHA256:
        fail("the wording check is not frozen and pinned")
    text = open(path, encoding="utf-8").read()
    hits = [h for h in W.check(text, "project_answer")]
    if hits:
        fail("wording check: the answer fails " + " ".join(f"{r}@{a}-{b}" for r, a, b in hits) + " (reword it; D163 C2)")
    if os.path.exists(os.path.join(repo, "answers", rpl + ".json")):
        fail(f"{rpl}: an answer is already stored")
    write_new(os.path.join(repo, "answers", rpl + ".txt"), text)
    write_new(os.path.join(repo, "answers", rpl + ".json"),
              dumps({"rpl_id": rpl, "sha256": sha(text), "wording_patterns_sha256": W.P["sha"],
                     "source_sha256": sha(open(vp, "rb").read())}))
    _unwithdraw(repo, [f"answers/{rpl}.txt", f"answers/{rpl}.json"])
    return sha(text)


# ------------------------------------------------------------------ 4. pages
def status_changed(con, claim_id, status_at_writing, claim_version):
    """As SA-2 (build_store_v05.status_changed): status now differs, or a newer status-change history row."""
    row = con.execute("SELECT status, scope FROM claims WHERE id=?", (claim_id,)).fetchone()
    if not row:
        fail(f"{claim_id}: not in the store")
    if row[1] == "paper" or row[0] is None:
        return False
    m = re.match(r"^(.+)@h(\d+):[0-9a-f]{12}$", claim_version or "")
    if not m or m.group(1) != claim_id:
        fail(f"{claim_id}: malformed claim version")
    h = int(m.group(2))
    newer = con.execute("SELECT 1 FROM history WHERE claim_id=? AND status_changed=1 AND id>? LIMIT 1", (claim_id, h)).fetchone()
    return row[0] != status_at_writing or newer is not None


def render_text(text):
    """Escape, keep paragraphs, show removal marks, make links clickable as user content (RR-1 §9 Q5)."""
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        e = html.escape(para)
        e = MARK_RE.sub(lambda m: f'<span class="removed">[removed under section 5: {m.group(1)}]</span>', e)
        e = re.sub(r"https?://(?:[^\s<>&\"')\]" + BIDI + r"]|&amp;)+", _link, e)
        out.append("<p>" + e.replace("\n", "<br>") + "</p>")
    return "\n".join(out)


def _link(m):
    u = m.group(0)
    tail = re.search(r"(?:[.,;:!?]|&amp;)+$", u)
    if tail:
        u = u[:tail.start()]
    return f'<a href="{u}" rel="nofollow ugc noopener">{u}</a>' + (tail.group(0) if tail else "")


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#222}}
.label{{background:#f4f4f2;border-left:4px solid #888;padding:.7rem 1rem}}.removed{{background:#eee;font-style:italic}}
.reply{{border:1px solid #ddd;padding:.2rem 1.2rem;margin:1rem 0}}.note{{color:#555;font-size:.92rem}}
h2{{font-size:1.1rem;margin-top:2rem}}</style></head>
<body>
{body}
<p class="note">Replies on the record for the Truth Engine (<a href="https://truthengineproject.com">truthengineproject.com</a>).
Each reply is published as written, except passages removed under section 5 of our disputes policy, which are marked.
Version files and their SHA-256 fingerprints: <a href="index.json">index.json</a>.</p>
</body></html>
"""


def about_label(con, RD, c):
    """What a reply is about, for the page and the index. Flagged work is named by title and identifier (RR-1 §5); a reply
    about one finding in it says so, and is never labelled as about the whole work (SA-RR1 run 2, D170)."""
    if not RD.work_flagged(con, c):
        return c
    ctype = con.execute("SELECT claim_type FROM claims WHERE id=?", (c,)).fetchone()[0]
    return RD.work_label(con, c) if ctype in ("paper", "empirical") else f"a finding ({c}) in {RD.work_label(con, c)}"


def pages(repo, store_db, renderer_dir):
    sys.path.insert(0, os.path.abspath(renderer_dir))
    import rr1_display as RD                                       # the renderer's own students rule (RR-1 §5)
    idx = read_json(os.path.join(repo, "index.json"))
    con = sqlite3.connect(f"file:{store_db}?mode=ro", uri=True)
    metas = {}
    for e in idx["shown"]:
        m = read_json(os.path.join(repo, "versions", e["rpl_id"] + ".json"))
        t = open(os.path.join(repo, "versions", e["rpl_id"] + ".txt"), "rb").read()
        if sha(t) != e["sha256"] or m["published_sha256"] != e["sha256"]:
            fail(f"{e['rpl_id']}: version file does not match the index")
        metas[e["rpl_id"]] = (m, t.decode("utf-8"))
    by_reply = {}
    for rpl in metas:
        g = RPL_RE.match(rpl)
        by_reply.setdefault((g.group(1), g.group(2)), []).append(rpl)
    built = 0
    for rpl, (m, text) in metas.items():
        g = RPL_RE.match(rpl)
        others = sorted(by_reply[(g.group(1), g.group(2))], key=lambda x: int(RPL_RE.match(x).group(3)))
        latest = others[-1]
        who = LABEL_WHO[m["role"]]
        parts = [f"<h1>Response from {html.escape(who)}</h1>"]
        if rpl != latest:
            parts.append(f'<p class="label"><strong>A later version of this reply exists:</strong> <a href="{latest}.html">{latest}</a>.</p>')
        flagged = any(RD.work_flagged(con, c) for c in m["claims"])
        for c, v in sorted(m["claims"].items()):
            changed = status_changed(con, c, v.get("status"), v["v"])
            about = html.escape(about_label(con, RD, c))
            parts.append(f'<p>About <a href="{SITE}{html.escape(c)}.html">{about}</a>:</p>')
            parts.append(
                f'<p class="label">Response from {html.escape(who)}, in their words. The Truth Engine has not checked its '
                f'content; showing it does not change the status. Disputes go through <a href="{D127_S4}">section 4</a>. '
                f'Written about version {html.escape(v["v"])}.'
                + (" <strong>The status has changed since this response.</strong>" if changed else "") + "</p>")
        parts.append('<div class="reply">' + render_text(text) + "</div>")
        sig = m.get("signature")
        if flagged:                                   # RR-1 §9 Q2: role and work title only
            if sig:
                fail(f"{rpl}: flagged student work cannot carry a signature name")
            titles = sorted({RD.work_label(con, c).rsplit(" (", 1)[0] for c in m["claims"] if RD.work_flagged(con, c)})
            by = {"author": "The author", "supervisor": "The thesis supervisor", "journal": "The journal",
                  "parent_guardian": "The parent or guardian of the author"}[m["role"]]
            parts.append(f"<p>— {html.escape(by)} of {html.escape('; '.join(titles))}</p>")
        else:
            parts.append(f"<p>— {html.escape(sig)}</p>" if sig else f"<p>— {html.escape(who[0].upper() + who[1:])}</p>")
        if m["removal_grounds"]:
            parts.append("<p class=\"note\">Passages removed under section 5 of our disputes policy are marked by letter: "
                         + "; ".join(f"{k}: {html.escape(v)}" for k, v in sorted(GROUNDS.items())) + ".</p>")
        tdir = os.path.join(repo, "translations")
        for f in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
            if not (f.startswith(rpl + ".") and f.endswith(".json")):
                continue
            tm = read_json(os.path.join(tdir, f))
            if tm.get("source_sha256") != m["published_sha256"]:
                continue                                  # translates an earlier text: never shown (F-3)
            tt = open(os.path.join(tdir, f"{rpl}.{tm['source_lang']}.txt"), encoding="utf-8").read()
            if sha(tt) != tm["sha256"] or tm["tool"] not in TOOLS:
                fail(f"{rpl}: translation file does not match its record")
            parts.append(f"<h2>Machine translation into English by {html.escape(tm['tool'])}, not checked by the project</h2>"
                         f'<div class="reply" lang="en">{render_text(tt)}</div>')
        an = os.path.join(repo, "answers", rpl + ".json")
        if os.path.exists(an):
            am = read_json(an)
            at = open(os.path.join(repo, "answers", rpl + ".txt"), encoding="utf-8").read()
            if sha(at) != am["sha256"] or am.get("wording_patterns_sha256") is None or am.get("source_sha256") != m["published_sha256"]:
                fail(f"{rpl}: answer file does not match its record")
            parts.append("<h2>The project's answer</h2>" + render_text(at) + "<p>— The Truth Engine project</p>")
        if len(others) > 1:
            parts.append("<h2>All versions of this reply</h2><ul>" + "".join(
                f'<li><a href="{o}.html">{o}</a>{" (this page)" if o == rpl else ""}</li>' for o in others) + "</ul>")
        parts.append(f'<p class="note">Published text: <a href="versions/{rpl}.txt">versions/{rpl}.txt</a>, SHA-256 '
                     f"<code>{html.escape(m['published_sha256'])}</code>. Reply {rpl}, version {int(m['version'])}, "
                     f"screened {html.escape(str(m['screened_date']))}.</p>")
        write_new(os.path.join(repo, rpl + ".html"), PAGE.format(title=f"Response {rpl}", body="\n".join(parts)),
                  allow_replace=True)
        built += 1
    lab = lambda c: html.escape(about_label(con, RD, c))
    rows = "".join(f'<li><a href="{r}.html">{r}</a> — {html.escape(LABEL_WHO[metas[r][0]["role"]])}; about: '
                   + ", ".join(f'<a href="{SITE}{html.escape(c)}.html">{lab(c)}</a>' for c in sorted(metas[r][0]["claims"]))
                   + "</li>" for r in sorted(metas))
    body = ("<h1>Responses on record</h1><p>Authors, thesis supervisors and journals of work the Truth Engine rates may put a "
            "reply of up to 1,000 words on the record beside the claim. Each is shown in its writer's words; the project has "
            "not checked its content, and it does not change the status.</p>"
            + (f"<ul>{rows}</ul>" if rows else "<p>None has been published yet.</p>"))
    write_new(os.path.join(repo, "index.html"), PAGE.format(title="Responses on record", body=body), allow_replace=True)
    return built


# ------------------------------------------------------------------ 5. live check
def check(repo, base=REPLIES_BASE, local=None):
    """Every file of the repository, as served, against the repository; every shown version has its file and page.
    Paths and verdicts only."""
    def get(rel):
        if local:
            return open(os.path.join(local, rel), "rb").read()
        with urllib.request.urlopen(base + rel.replace(os.sep, "/"), timeout=30) as r:
            return r.read()
    problems, files = [], []
    for dp, dns, fs in os.walk(repo):
        dns[:] = [d for d in dns if not d.startswith(".")]
        files += [os.path.relpath(os.path.join(dp, f), repo) for f in fs if not f.startswith(".")]
    idx = read_json(os.path.join(repo, "index.json"))
    for e in idx["shown"]:
        for need in (os.path.join("versions", e["rpl_id"] + ".txt"), e["rpl_id"] + ".html"):
            if need not in files:
                problems.append(f"{need}: missing from the repository")
    wpath = os.path.join(repo, "withdrawn.json")
    for rel in (read_json(wpath)["withdrawn"] if os.path.exists(wpath) else []):
        if rel in files:
            problems.append(f"{rel}: withdrawn but still in the repository")
            continue
        try:
            get(rel)
            problems.append(f"{rel}: withdrawn but still served (R-1)")
        except FileNotFoundError:
            pass                                        # local copy: absent, as it must be
        except urllib.error.HTTPError as x:
            if x.code != 404:                           # only a 404 shows it is gone; 403/429/5xx prove nothing
                problems.append(f"{rel}: withdrawn; could not confirm it is gone (HTTP {x.code})")
        except Exception as x:                          # noqa: BLE001
            problems.append(f"{rel}: withdrawn; could not confirm it is gone ({type(x).__name__})")
    for rel in sorted(files):
        try:
            if sha(get(rel)) != sha(open(os.path.join(repo, rel), "rb").read()):
                problems.append(f"{rel}: served copy differs")
        except Exception as x:                          # noqa: BLE001  (network errors are reported, never raised)
            problems.append(f"{rel}: not served ({type(x).__name__})")
    return problems


# ------------------------------------------------------------------ CLI
def main(a):
    def opt(name):
        if name in a:
            i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
        return None
    try:
        if not a:
            sys.exit(__doc__)
        cmd = a.pop(0)
        if cmd == "selftest":
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import selftest_replies_tool as T
            sys.exit(0 if T.run(a) else 1)
        if cmd == "markers":
            print(f"markers: {markers(a[0], a[1], a[2])} entries written")
        elif cmd == "publish":
            added, refreshed = publish(a[0], a[1])
            print("publish: added " + (" ".join(added) or "none") + "; metadata refreshed " + (" ".join(refreshed) or "none"))
        elif cmd == "takedown":
            h, rewrite = takedown(a[0], a[1], a[2], a[3])
            print(f"takedown: {a[1]} replaced, sha256 {h}; rewrite the history of: " + " ".join(rewrite))
        elif cmd == "translation":
            print("translation stored, sha256 " + translation(*a[:5]))
        elif cmd == "answer":
            ck = opt("--checker")
            print("answer stored, sha256 " + answer(a[0], a[1], a[2], ck))
        elif cmd == "pages":
            print(f"pages: {pages(a[0], a[1], a[2])} built")
        elif cmd == "check":
            base, local = opt("--base") or REPLIES_BASE, opt("--local")
            probs = check(a[0], base, local)
            print("\n".join(probs) if probs else "check: every shown version matches")
            sys.exit(1 if probs else 0)
        else:
            sys.exit(__doc__)
    except Refused as x:
        print(f"refused: {x}", file=sys.stderr)
        sys.exit(2)
    except IndexError as x:
        if x.__traceback__ and x.__traceback__.tb_next is None:      # raised in main itself: arguments missing
            sys.exit("missing arguments; run with no arguments for the usage")
        import traceback
        where = " < ".join(f"{os.path.basename(f.filename)}:{f.lineno}" for f in reversed(traceback.extract_tb(x.__traceback__)))
        print(f"error: IndexError at {where}", file=sys.stderr)
        sys.exit(3)
    except SystemExit:
        raise
    except BaseException as x:                          # noqa: BLE001  (F-10: never a message, which could hold text)
        import traceback
        where = " < ".join(f"{os.path.basename(f.filename)}:{f.lineno}" for f in reversed(traceback.extract_tb(x.__traceback__)))
        print(f"error: {type(x).__name__} at {where}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main(sys.argv[1:])
