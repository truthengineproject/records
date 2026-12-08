#!/usr/bin/env python3
"""Sandbox test for renderer v0.6 / site 0.3 / teaching v0.4.1 (RR-1 §5, §6, §7.4; SA-2). v2, after the fresh check
records-audit/rv6-check.md (RV-8). Works on temporary copies of the live store with test markers, test student flags
and test findings; never on the live store; no reply text exists anywhere in it.

  python3 -I test_v06.py LIVE_STORE_DB
"""
import hashlib, html, importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
TEACH = os.path.join(os.path.dirname(SITE), "profiles", "teaching_v041")
sys.path.insert(0, HERE)
sys.path.insert(0, "/home/claude/phase2/store_v0.5")
import build_store_v05 as B  # noqa: E402
from claim_version import claim_version  # noqa: E402
import answer, rr1_display as rr1  # noqa: E402

FAILS = []
sha = lambda t: hashlib.sha256(t.encode()).hexdigest()


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def fresh():
    rr1.OMITTED.clear(); rr1.SHOWN.clear(); rr1.PLACED.clear(); rr1.STALE_OPEN.clear()


def build(db, out, *extra):
    return subprocess.run([sys.executable, "-I", os.path.join(SITE, "build_site.py"), db, out, *extra], capture_output=True, text=True)


def hi(c, cid, what, ref="D999", text=None, cv=None):
    c.execute("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref, text_sha256, claim_version) "
              "VALUES (?,?,?,?,?,?,?,?)", (cid, "lead", what, "2027-01-02", "sandbox", ref, text and sha(text), cv))
    return c.execute("SELECT max(id) FROM human_interventions").fetchone()[0]


def surname_rx(ref):
    names = {m.group(1) for m in re.finditer(r"([A-Z][\w'’\-]+),\s[A-Z]\.", (ref or "").split("(")[0])}
    return re.compile(r"\b(" + "|".join(map(re.escape, sorted(names))) + r")\b")


def main(live):
    tmp = tempfile.mkdtemp(prefix="v06test-")
    db = os.path.join(tmp, "store.db")
    shutil.copyfile(live, db)
    c = sqlite3.connect(db)
    q1 = lambda sql, *a: c.execute(sql, a).fetchone()

    # ---------------- setup: markers ----------------
    paper = "CLM-b6fc6c32ca"                                    # 10 findings: the 10th is beyond the first 8
    kids = [r[0] for r in c.execute("SELECT claim_id FROM depends WHERE depends_on=? AND relation='reported-in'", (paper,))]
    late = kids[9]
    concept = q1("SELECT depends_on FROM depends WHERE claim_id=? AND relation='instance-of'", late)[0]
    emp = "CLM-28d366adc1"
    st_late = q1("SELECT status FROM claims WHERE id=?", late)[0]
    other = "Robust" if st_late != "Robust" else "Supported"
    # a concept_evidence row made to share a claim's DOI (none does in the live store)
    ce_id, ce_concept = q1("SELECT id, concept_id FROM concept_evidence ORDER BY id LIMIT 1")
    ce_claim = "CLM-4959c3f02a"
    c.execute("UPDATE concept_evidence SET doi=? WHERE id=?", (q1("SELECT orig_doi FROM claims WHERE id=?", ce_claim)[0], ce_id))
    c.commit()
    R1, R2 = "RPL-2027-0001-0a1b2c3d", "RPL-2027-0002-9f8e7d6c"
    entries = [
        {"rpl_id": R1 + "-v1", "claim_id": late, "role": "author", "claim_version": claim_version(c, late), "status_at_writing": other},
        {"rpl_id": R2 + "-v1", "claim_id": late, "role": "supervisor", "claim_version": claim_version(c, late), "status_at_writing": other},
        {"rpl_id": R1 + "-v2", "claim_id": late, "role": "author", "claim_version": claim_version(c, late), "status_at_writing": st_late},
        {"rpl_id": "RPL-2027-0003-11223344-v1", "claim_id": emp, "role": "journal", "claim_version": claim_version(c, emp), "status_at_writing": "Supported"},
        {"rpl_id": "RPL-2027-0004-55667788-v1", "claim_id": paper, "role": "author", "claim_version": claim_version(c, paper), "status_at_writing": None},
        {"rpl_id": "RPL-2027-0005-aabbccdd-v1", "claim_id": ce_claim, "role": "author", "claim_version": claim_version(c, ce_claim),
         "status_at_writing": q1("SELECT status FROM claims WHERE id=?", ce_claim)[0]},
    ]
    c.close()
    mf = os.path.join(tmp, "reply_markers.json")
    json.dump(entries, open(mf, "w"))
    B.update_markers(db, mf)

    # ---------------- setup: students ----------------
    c = sqlite3.connect(db)
    for cid in [paper] + kids:
        h = hi(c, cid, "set work_flag student_unpublished")
        c.execute("INSERT INTO work_flags VALUES (?,?,?)", (cid, "student_unpublished", h))
    cited = "CLM-1819be71c0"                       # a legacy paper-level claim cited as evidence on CLM-6d7b1935a8 (RV-1)
    h = hi(c, cited, "set work_flag student_unpublished")
    c.execute("INSERT INTO work_flags VALUES (?,?,?)", (cited, "student_unpublished", h))

    # ---------------- setup: findings ----------------
    tgt = emp
    cv = claim_version(c, tgt)
    good = ("The reported t(38) = 2.10 gives p = .042, not p < .01 as stated (Table 2). This appears to be an inconsistency "
            "because the p-value does not match the statistic. This finding as stated concerns that test only. A corrected "
            "statistic in the paper would change it.")
    bad = good.replace("This appears to be an inconsistency", "The authors misreported it; this appears to be an inconsistency")
    rep = ("Two preregistered replications (total N = 900) estimated d = 0.03; each 95% CI included zero "
           "(https://example.org/rep). This alone does not show the effect is zero. This finding as stated concerns the "
           "effect as tested. A further replication with a non-zero estimate would change it.")
    F = {"F-pass": good, "F-norev": good + " ", "F-fail": good + "  ", "F-word": bad, "F-stale": good + "   ",
         "F-decl": good + "    ", "F-later": good + "     "}
    for fid, t in F.items():
        c.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?)",
                  (fid, tgt, "statistical_inconsistency", t, sha(t), cv if fid != "F-stale" else tgt + "@h0:000000000000", 0))
    c.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-rep", tgt, "replication_statement", rep, sha(rep), cv, 0))
    dup_claim = "CLM-4959c3f02a"                   # same text as F-pass on another claim (RV-9)
    dcv = claim_version(c, dup_claim)
    c.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-dup", dup_claim, "statistical_inconsistency", good, sha(good), dcv, 0))
    for fid in ("F-pass", "F-fail", "F-word", "F-stale", "F-later"):
        hi(c, tgt, f"approve finding {fid}", text=F[fid], cv=cv)
    hi(c, tgt, "declined: wording not accepted", ref="", text=F["F-decl"], cv=cv)          # RV-3
    hi(c, dup_claim, "approve finding F-dup", text=good, cv=dcv)
    hi(c, tgt, "approve finding F-rep", text=rep, cv=cv)                                     # RR-1 change 1 C1
    chk = lambda fid, t, v, verdict: c.execute(
        "INSERT INTO finding_checks (finding_id, text_sha256, claim_version, verdict, report_sha256, checked_at) VALUES (?,?,?,?,?,?)",
        (fid, sha(t), v, verdict, "0" * 64, "2027-01-03"))
    chk("F-pass", good, cv, "PASS"); chk("F-fail", F["F-fail"], cv, "PASS"); chk("F-fail", F["F-fail"], cv, "FAIL")
    chk("F-word", bad, cv, "PASS"); chk("F-norev", F["F-norev"], cv, "PASS"); chk("F-decl", F["F-decl"], cv, "PASS")
    chk("F-later", F["F-later"], cv, "FAIL"); chk("F-later", F["F-later"], cv, "PASS")
    # a check at another version than its finding is refused by SA-2's own trigger, so it cannot reach the gate
    chk("F-dup", good, dcv, "PASS")
    c.commit(); c.close()

    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fresh()

    # ---------------- markers ----------------
    pt = answer.render(con, paper)
    ok(late in kids[8:], "setup: the reply-named finding is beyond the first 8")
    ok(f"[{R1}-v2]" in pt and f"[{R1}-v1]" not in pt, "supersession: only the respondent's latest version")
    ok(pt.index(f"[{R1}-v2]") < pt.index(f"[{R2}-v1]"), "respondent order follows the first position in the file")
    ok("… and 1 more" in pt, "paper page: the reply-named 10th finding shown, the rest's count drops to 1")
    ok("from the thesis supervisor" in pt and "from the author" in pt, "role wording")
    ok(f"https://truthengineproject.github.io/replies/{R1}-v2.html" in pt, "link is the derived replies URL")
    ok(pt.count("The status has changed since this response.") == 1, "status-changed line: R2 yes, R1's latest no")
    ok("The status has changed" not in [l for l in pt.split("\n") if "55667788" in l][0], "paper node: no status-changed line (D73)")
    ok(f"[{R1}-v2]" in answer.render(con, late), "finding page: claim marker")
    ct = answer.render(con, concept)
    ok(f"[{R1}-v2]" in ct, "concept page: marker beside the finding's line")
    sline = [l for l in ct.split("\n") if l.startswith("Status:")]
    ok(sline and not any("A response is on record" in l for l in sline), "concept page: never on the status line")
    cet = answer.render(con, ce_concept)
    ok("RPL-2027-0005-aabbccdd-v1" in cet, "concept_evidence: marker under the matching evidence row")
    ok("A response about this evidence item is on record, from the author." in cet
       and "A response about this evidence item" not in answer.render(con, late), "concept_evidence: the line names the evidence item; other lines unchanged (D169)")
    ok("from the journal" in answer.render(con, emp), "paper-level claim: journal marker")
    ok(answer.render(con, "CLM-e3f98c6147").count("A response is on record") == 0, "unnamed claim: no marker")

    # ---------------- students ----------------
    rx = surname_rx(con.execute("SELECT orig_ref FROM claims WHERE id=?", (paper,)).fetchone()[0])
    ok(not rx.search(pt) and not rx.search(answer.render(con, late)), "flagged work: no author surname in rendered text")
    ok(rr1.work_label(con, late) in answer.render(con, late), "flagged work: named by title and identifier")

    # ---------------- gate ----------------
    fresh()
    et = answer.render(con, emp)
    reasons = dict(rr1.OMITTED)
    ok("Replication: Two preregistered" in et, "open kind shown with the lead's approval, without FC-F or the flag")
    ok(reasons.get("F-pass") == "flag", "omission: flag")
    ok(reasons.get("F-norev") == "review", "omission: no lead review")
    ok(reasons.get("F-decl") == "review", "omission: a non-approving lead row does not open the gate (RV-3)")
    ok(reasons.get("F-fail") == "check", "omission: latest FC-F is FAIL")
    ok(reasons.get("F-word") == "wording", "omission: W1")
    ok(reasons.get("F-stale") == "version", "omission: claim version changed")
    con.close()

    c = sqlite3.connect(db)
    h = hi(c, None, "set all_seven_d127_items=1", ref="D998")
    c.execute("UPDATE store_meta SET value=? WHERE key='all_seven_d127_items'", (f"1:{h}",))
    c.commit(); c.close()
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fresh()
    et = answer.render(con, emp)
    ok(rr1.SHOWN == {"F-pass", "F-later"}, "flag set: the reviewed findings shown, incl. a PASS after a FAIL")
    ok("Statistical inconsistency: The reported t(38)" in et, "gated finding rendered with its kind label")
    fresh()
    answer.render(con, dup_claim)
    ok("F-dup" in rr1.SHOWN, "the latest check is per finding: same text elsewhere does not withdraw it (RV-9)")
    con.close()

    # ---------------- teaching v0.4.1 on the same sandbox ----------------
    spec = importlib.util.spec_from_file_location("teach041", os.path.join(TEACH, "answer.py"))
    sys.path.insert(0, TEACH)
    T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    tp = T.render(con, paper)
    ok(f"[{R1}-v2]" in tp and "… and 1 more" in tp and not rx.search(tp), "teaching: markers, the 10th finding, no surnames")
    ok(not rx.search(T.render(con, late)), "teaching: flagged effect shows its heading only (RV-16)")
    ok("Statistical inconsistency: The reported" in T.render(con, emp), "teaching: gate shows the reviewed finding")
    con.close()

    # ---------------- C-1: a flag added later takes effect on the same connection; C-2: the identifier is kept ----------------
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    ce_cit = con.execute("SELECT citation FROM concept_evidence WHERE id=?", (ce_id,)).fetchone()[0].strip()
    cerx = re.compile(re.escape(ce_cit[:40]))
    before_site, before_t = answer.render(con, ce_concept), T.render(con, ce_concept)
    ok(cerx.search(before_site) is not None, "setup: before the flag, the concept page shows the row's own citation")
    w = sqlite3.connect(db)
    h = hi(w, ce_claim, "set work_flag student_unpublished")
    w.execute("INSERT INTO work_flags VALUES (?,?,?)", (ce_claim, "student_unpublished", h)); w.commit(); w.close()
    after_site, after_t = answer.render(con, ce_concept), T.render(con, ce_concept)
    ce_doi = con.execute("SELECT orig_doi FROM claims WHERE id=?", (ce_claim,)).fetchone()[0]
    ok(not cerx.search(after_site) and f"({ce_doi})" in after_site, "site renderer: a flag added later relabels the citation at once (C-1)")
    ok(not cerx.search(after_t) and f"({ce_doi})" in after_t, "teaching: same connection, relabelled, identifier kept within 60 characters (C-1, C-2)")
    ok(f"[{R1}-v2]" in T.render(con, concept), "teaching: marker at the concept attach point")
    con.close()

    # ---------------- whole-site builds ----------------
    out1 = os.path.join(tmp, "out1")
    r = build(db, out1, "--first-build")
    ok(r.returncode == 0, "site builds on the sandbox store (--first-build)")
    if r.returncode:
        print(r.stderr[-600:])
    bj = json.load(open(os.path.join(out1, "BUILD.json")))
    ok(set(bj["findings_shown"]) == {"F-pass", "F-later", "F-dup"}, "BUILD.json lists shown findings by id")
    ok(set(bj["findings_first_shown"]) == {"F-pass", "F-later", "F-dup"}, "first build: every shown finding is first shown")
    r = build(db, os.path.join(tmp, "out2"), "--previous", os.path.join(out1, "BUILD.json"))
    ok(r.returncode == 0 and json.load(open(os.path.join(tmp, "out2", "BUILD.json")))["findings_first_shown"] == [],
       "--previous: nothing first shown when nothing changed")
    ok(build(db, os.path.join(tmp, "out3")).returncode != 0, "a build without --previous or --first-build is refused (RV-10)")
    page = open(os.path.join(out1, "claims", f"{paper}.html"), encoding="utf-8").read()
    ok(f'href="https://truthengineproject.github.io/replies/{R1}-v2.html" rel="nofollow ugc noopener"' in page,
       "built page: the marker is a link (RV-6)")
    cpage = open(os.path.join(out1, "claims", f"{ce_concept}.html"), encoding="utf-8").read()
    ok('A response about this evidence item is on record, from the author.' in cpage and
       'href="https://truthengineproject.github.io/replies/RPL-2027-0005-aabbccdd-v1.html" rel="nofollow ugc noopener"' in cpage,
       "built concept page: the evidence-item marker is a link (D169)")
    allfiles = {os.path.relpath(os.path.join(p, f), out1): open(os.path.join(p, f), encoding="utf-8", errors="replace").read()
                for p, _, fs in os.walk(out1) for f in fs if f.endswith((".html", ".json", ".txt"))}
    for name in ("concepts.html", "index.html", "data/index.json", "search.html"):
        ok("RPL-2027" not in allfiles[name], f"no marker in {name}")
    flagged_pages = [f"claims/{x}.html" for x in [paper] + kids]
    ok(not any(rx.search(html.unescape(allfiles[p])) for p in flagged_pages), "built pages of the flagged work: no surname anywhere (title, meta, body)")
    idx = {x["id"]: x for x in json.load(open(os.path.join(out1, "data", "index.json")))}
    ok(not any(rx.search(json.dumps(idx[x], ensure_ascii=False)) for x in [paper] + kids), "search index: no surname for the flagged work")
    crx = surname_rx(sqlite3.connect(db).execute("SELECT orig_ref FROM claims WHERE id=?", (cited,)).fetchone()[0])
    citing = html.unescape(allfiles["claims/CLM-6d7b1935a8.html"])
    ev = citing[citing.index("Evidence items"):citing.index("History of the status")]
    ok(not crx.search(ev) and "(10.1016/j.lindif.2016.03.001)" in ev, "another claim's evidence table names the cited flagged work by label (RV-1)")
    ok(not crx.search(html.unescape(allfiles[f"claims/{cited}.html"])), "the cited flagged work's own page: no surname")

    # ---------------- build stops ----------------
    def variant(sql_list, *extra):
        d2 = os.path.join(tmp, "v.db"); shutil.copyfile(db, d2)
        c2 = sqlite3.connect(d2)
        for sql, args in sql_list:
            c2.execute(sql, args)
        c2.commit(); c2.close()
        return build(d2, os.path.join(tmp, "vout"), "--first-build", *extra)

    t = "After complaints, we corrected the sample size from 40 to 80 (Table 1). This finding as stated concerns it. A different count would change it."
    r = variant([("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-badopen", emp, "coding_correction", t, sha(t), cv, 0)),
                 ("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref, text_sha256, claim_version) VALUES (?,?,?,?,?,?,?,?)",
                  (emp, "lead", "approve finding F-badopen", "2027-01-02", "sandbox", "D999", sha(t), cv))])
    ok(r.returncode != 0 and "F-badopen" in r.stderr + r.stdout and "complaints" not in r.stderr + r.stdout,
       "open kind failing W1 stops the build; the error names the id, not the text")
    r = variant([("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-badhash", emp, "replication_statement", rep, "0" * 64, cv, 0))])
    ok(r.returncode != 0 and "F-badhash" in r.stderr, "open kind with a wrong stored hash stops the build")
    lcv = claim_version(sqlite3.connect(db), late)
    r = variant([("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-flagopen", late, "replication_statement", rep, sha(rep), lcv, 0))])
    ok(r.returncode == 0 and ["F-flagopen", "review"] in json.load(open(os.path.join(tmp, "vout", "BUILD.json")))["findings_omitted"],
       "open kind on flagged work without lead approval: omitted and logged (RV-2; RR-1 change 1)")
    r = variant([("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-unapp", emp, "replication_statement", rep + " ", sha(rep + " "), cv, 0))])
    bj2 = json.load(open(os.path.join(tmp, "vout", "BUILD.json")))
    pg = open(os.path.join(tmp, "vout", "claims", f"{emp}.html"), encoding="utf-8").read()
    ok(r.returncode == 0 and ["F-unapp", "review"] in bj2["findings_omitted"] and "F-unapp" in r.stdout and pg.count("Two preregistered") == 1,
       "open kind without lead approval: omitted, logged and named; builds continue (RR-1 change 1 C1, W-3)")
    r = variant([("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", ("F-con", concept, "proof_gap", good, sha(good),
                  claim_version(sqlite3.connect(db), concept), 0))])
    ok(r.returncode != 0 and "F-con" in r.stderr, "a gated finding on a concept stops the build (RV-13)")
    r = variant([("UPDATE claims SET status_note=? WHERE id=?", ("the authors misreported the estimate", ce_concept))])
    ok(r.returncode != 0 and ce_concept in r.stderr and "misreported" not in r.stderr, "W1 in project text stops the build, ids and offsets only")
    r = variant([("UPDATE claims SET statement=? WHERE id=?", ("Fraud and deception in tax reporting", ce_claim))])
    ok(r.returncode == 0, "W1 words in source text (masked) do not stop the build")
    r = variant([("UPDATE claims SET concept=? WHERE id=?", ("conformity", "EFF-6bd63ce963"))])
    ok(r.returncode != 0 and "sentinel" in r.stderr, "a sentinel character in source text stops the build (RV-5)")
    hid = sqlite3.connect(db).execute("SELECT max(id) FROM history").fetchone()[0] + 1
    r = variant([("INSERT INTO history (id, claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                  "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (hid, late, "status", st_late, other, "test", "{}", "2027-03-01", "evidence", "test", 1))])
    ok(r.returncode != 0 and "stale" in r.stderr, "a status change after `markers` stops the build until markers are rerun (RV-4)")
    r = variant([("DELETE FROM depends WHERE claim_id=? AND relation='instance-of'", (late,))])
    ok(r.returncode != 0 and "attach points stale" in r.stderr, "a removed attach point stops the build (RV-4)")

    # C-5: a failed build leaves no output
    shutil.rmtree(os.path.join(tmp, "vout"), ignore_errors=True)
    r = variant([("DELETE FROM depends WHERE claim_id=? AND relation='instance-of'", (late,))])
    ok(r.returncode != 0 and not os.path.exists(os.path.join(tmp, "vout")) and not os.path.exists(os.path.join(tmp, "vout.partial")),
       "a failed build leaves neither the output folder nor a partial one (C-5)")
    # C-3: a flagged work with no DOI
    r = variant([("UPDATE claims SET orig_doi=NULL, paper_doi=NULL WHERE id=?", (cited,))])
    ok(r.returncode != 0 and "no DOI" in r.stderr and cited in r.stderr, "a flagged work with no DOI stops the site build (C-3)")
    d3 = os.path.join(tmp, "nodoi.db"); shutil.copyfile(db, d3)
    c3 = sqlite3.connect(d3); c3.execute("UPDATE claims SET orig_doi=NULL, paper_doi=NULL WHERE id=?", (cited,)); c3.commit(); c3.close()
    con3 = sqlite3.connect(f"file:{d3}?mode=ro", uri=True)
    ok("citation withheld" in T.render(con3, ce_concept), "teaching: a no-DOI flag withholds the citation, never crashes (C-3)")
    con3.close()
    # C-4: an allowed hit appearing a second time on the page fails
    r = variant([("UPDATE claims SET status_note=? WHERE id=?", ("When a unanimous majority gives an obviously incorrect perceptual judgment, see above",
                                                               "CON-ac392e95d6"))])
    ok(r.returncode != 0 and "CON-ac392e95d6" in r.stderr, "an allowed span found more often than approved stops the build (C-4)")
    # C-7: a claim's version changes after approval: the build stops listing the open-kind id
    hid2 = sqlite3.connect(db).execute("SELECT max(id) FROM history").fetchone()[0] + 1
    r = variant([("INSERT INTO history (id, claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                  "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (hid2, emp, "credence", "0.5", "0.6", "test", "{}", "2027-03-01", "evidence", "test", 0))])
    ok(r.returncode == 0 and ["F-rep", "review"] in json.load(open(os.path.join(tmp, "vout", "BUILD.json")))["findings_omitted"],
       "a stale open-kind approval: omitted and logged until re-approved (C-7; RR-1 change 1 W-3)")
    # students_scan's own stop: a surname put into a flagged finding's heading
    sname = rx.pattern.split("(")[1].split("|")[0].rstrip(")\\b")
    r = variant([("UPDATE claims SET statement=? WHERE id=?", (f"{sname}'s anchoring effect — passage", late))])
    ok(r.returncode != 0 and "students rule" in r.stderr, "the after-build surname scan stops the build (RV-1)")
    # the unplaced-marker stop (RV-4): drop the concept_finding lines in-process
    code = ("import sys; sys.argv=['x']; sys.path.insert(0, %r); import build_site as B; import rr1_display as R; "
            "orig = R.reply_lines; R.reply_lines = lambda con, k, a, c=None, i='': [] if k == 'concept_finding' else orig(con, k, a, c, i); "
            "B.main(%r, %r, first_build=True)") % (SITE, db, os.path.join(tmp, "uout"))
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    ok(r.returncode != 0 and "not placed" in r.stderr, "a marker row not placed on any page stops the build (RV-4)")

    shutil.rmtree(tmp)
    print(f"test_v06: {'PASS' if not FAILS else 'FAIL'} ({len(FAILS)} failures)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main(sys.argv[1])
