"""Self-test for replies_tool.py on sandbox replies only (RR-1 §2: "scripts written and checked in advance with sandbox
replies, never real ones"). Version 1.1. Run: replies_tool.py selftest DS1_DIR STORE_DB SA2_BUILDER_DIR CHECKER_DIR RENDERER_DIR
  DS1_DIR          folder holding dispute_store.py v0.4.1 and claim_version.py
  STORE_DB         a copy of the site store v0.5 (read only; the test copies it)
  SA2_BUILDER_DIR  folder holding build_store_v05.py
  CHECKER_DIR      folder holding the frozen wording_check.py and patterns_v2.json
  RENDERER_DIR     the site renderer folder (rr1_display.py, for the students rule)
The imported files are checked against their ratified hashes first (F-15).
"""
import hashlib
PINNED = {"dispute_store.py": "5890e0c591e1a4dd65a883545e52fc6b60fd9423b41a0cc2fa8188207029c87c",  # DS-1 v0.4.1 (draft; re-pin at its D-row)
          "build_store_v05.py": "434b100fb8e01bb121212852f306ecee0bc658af4d58b1dad86f6ec11aabaf96", "wording_check.py": "f22b83fb173e994c335d06cbd8d8da204fa96625d68cc60fabc4796b7a09cd09",
          "rr1_display.py": "41b3b75c49f22170907fb1a6c1db1d4bfce3f844e1565b4276c18f4c208c2b0e"}
import contextlib, html, io, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CANARY = "CANARY-5f1e-REPLY"           # must never appear in printed output, the marker file or the site store
FAILS = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def run(argv=None):
    a = argv if argv is not None else sys.argv[2:]
    if len(a) != 5:
        print(__doc__); return False
    ds1_dir, store_src, sa2_dir, checker, rend = map(os.path.abspath, a)
    for d, f in ((ds1_dir, "dispute_store.py"), (sa2_dir, "build_store_v05.py"), (checker, "wording_check.py"), (rend, "rr1_display.py")):
        h = hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest()
        ok(PINNED[f] is None or h == PINNED[f], f"imported {f} is the ratified file ({h[:12]})")
    sys.path.insert(0, ds1_dir); sys.path.insert(0, sa2_dir); sys.path.insert(0, HERE)
    import dispute_store as D, build_store_v05 as B, replies_tool as T
    from claim_version import claim_version
    tmp = tempfile.mkdtemp(prefix="replies-selftest-")
    kf = os.path.join(tmp, "key"); open(kf, "w").write(os.urandom(32).hex())
    ff = os.path.join(tmp, "fields"); open(ff, "w").write("sample_size\ndirection\n")
    os.environ.update(DSP_CODE_KEY=kf, DSP_CODING_FIELDS=ff, DSP_TODAY="2027-12-31")
    try:
        store = os.path.join(tmp, "store.db"); shutil.copyfile(store_src, store)
        base = os.path.join(tmp, "ds1"); D.init(base)
        con = sqlite3.connect(store)
        eff, emp = "EFF-f9634b63a6", "CLM-28d366adc1"
        rv = lambda cs: json.dumps({"store": "0" * 64, "claims": {c: {"v": claim_version(con, c),
                                    "status": con.execute("SELECT status FROM claims WHERE id=?", (c,)).fetchone()[0]} for c in cs}},
                                   sort_keys=True, separators=(",", ":"))
        # two sandbox replies: an author on a finding (with a link, an HTML attempt and a removal), a journal on two claims
        r1 = D.new(base, [eff], "author", "Message CANARY", received="2027-03-01")
        c = D.make_code(base, r1, "author", "a@uni.edu", "orcid", "orcid", date="2027-03-02"); D.confirm(base, r1, c, date="2027-03-02")
        t1 = (f"We disagree with the coding of Table 2. {CANARY} See https://example.org/data?x=1 for our data.\n\n"
              "<script>alert(1)</script> The second paragraph names Dr X at 12 Example Street.")
        rid1, _ = D.add_reply(base, r1, [eff], rv([eff]), t1, date="2027-03-03")
        _, st = D.open_dbs(base)
        sid = st.execute("SELECT submission_id FROM replies WHERE version=1 AND respondent_id LIKE ?", (rid1 + "%",)).fetchone()[0]
        p1 = t1.replace("Dr X at 12 Example Street", "[removed under section 5: a]")
        D.screen(base, sid, p1, ["a_personal_data"], date="2027-03-04")
        r2 = D.new(base, [eff, emp], "journal", "Message 2", received="2027-03-01")
        c2 = D.make_code(base, r2, "journal", "office@j.org", "editorial_office_website", "site", date="2027-03-01")
        D.confirm(base, r2, c2, date="2027-03-01")
        rid2, _ = D.add_reply(base, r2, [eff, emp], rv([eff, emp]), f"The journal stands by its review. {CANARY}", date="2027-03-02")
        sid2 = st.execute("SELECT submission_id FROM replies WHERE respondent_id LIKE ?", (rid2 + "%",)).fetchone()[0]
        D.screen(base, sid2, f"The journal stands by its review. {CANARY}", [], date="2027-03-04")
        sig = os.path.join(tmp, "sig.json"); json.dump({rid1: "Dr Ada Example"}, open(sig, "w"))
        empty = os.path.join(tmp, "shown0.json"); json.dump({"shown": []}, open(empty, "w"))
        exp = os.path.join(tmp, "export.json")
        D.replies_export(base, exp, empty, sig, store)

        repo = os.path.join(tmp, "replies-repo"); os.makedirs(repo)
        open(os.path.join(repo, "README.md"), "w").write("Replies repository.\n")
        out = io.StringIO(); err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            added, _ = T.publish(exp, repo)
        ok(len(added) == 2 and os.path.exists(os.path.join(repo, "index.json")), "publish: both versions added with an index")
        idx = json.load(open(os.path.join(repo, "index.json")))
        ok(all(T.sha(open(os.path.join(repo, "versions", e["rpl_id"] + ".txt"), "rb").read()) == e["sha256"] for e in idx["shown"]),
           "every version file's sha256 equals the index (and DS-1's published_sha256)")
        meta = json.load(open(os.path.join(repo, "versions", idx["shown"][0]["rpl_id"] + ".json")))
        ok(CANARY not in json.dumps(meta), "metadata files hold no reply text")
        ok(T.publish(exp, repo) == ([], []), "publishing the same export again changes nothing")
        D.publish(base, rid1, 1, date="2027-03-05"); D.publish(base, rid2, 1, date="2027-03-05")   # DS-1, release day

        # markers -> SA-2
        mk = os.path.join(tmp, "reply_markers.json")
        n = T.markers(exp, os.path.join(repo, "index.json"), mk)
        ents = json.load(open(mk))
        ok(n == 3 and all(set(e) == set(T.MARKER_KEYS) for e in ents), "markers: one entry per (version, claim), exactly the RR-1 fields")
        ok(CANARY not in open(mk).read(), "markers file holds no reply text (canary absent)")
        ok([(e["rpl_id"].split("-")[3], e["claim_id"]) for e in ents] == [(rid2, emp), (rid2, eff), (rid1, eff)]
           or [(e["rpl_id"].split("-")[3], e["claim_id"]) for e in ents] == [(rid2, eff), (rid2, emp), (rid1, eff)],
           "markers ordered by first receipt (the journal's 2 March before the author's 3 March)")
        e0 = os.path.join(tmp, "idx_one.json"); json.dump({"shown": [e for e in idx["shown"] if rid1 in e["rpl_id"]]}, open(e0, "w"))
        ok(T.markers(exp, e0, os.path.join(tmp, "mk1.json")) == 1, "only versions in the index become markers (F-1)")
        newpairs = B.update_markers(store, mk)
        ok(not B.check(store), "SA-2 accepts the marker file; store check clean")
        ok(CANARY.encode() not in open(store, "rb").read(), "site store holds no reply text (canary absent)")

        # translation and answer
        tr = os.path.join(tmp, "tr.txt"); open(tr, "w").write("A machine translation.")
        rpl1 = [e["rpl_id"] for e in idx["shown"] if rid1 in e["rpl_id"]][0]
        rpl2 = [e["rpl_id"] for e in idx["shown"] if rid2 in e["rpl_id"]][0]
        bad = [False, False]
        bad = [False] * 4
        for k, tool in enumerate(("ChatGPT", "Claude", "DeepSeek", "deepl")):
            try:
                T.translation(repo, rpl1, "fr", tool, tr)
            except T.Refused:
                bad[k] = True
        ok(all(bad), "translation refused unless DeepL, Google Translate or Microsoft Translator (F-11)")
        T.translation(repo, rpl1, "fr", "DeepL", tr)
        ans = os.path.join(tmp, "ans.txt"); open(ans, "w").write("The authors misreported nothing; we thank them.")
        try:
            T.answer(repo, rpl1, ans, checker); ok(False, "an answer failing W1 is refused")
        except T.Refused as x:
            ok("W1" in str(x) and "misreported" not in str(x), "an answer failing W1 is refused, ids and offsets only")
        open(ans, "w").write("We have recoded Table 2 under route A; the result will be published in the corrections log.")
        T.answer(repo, rpl1, ans, checker)

        # pages
        T.translation(repo, rpl1, "de", "Google Translate", tr)
        ok(T.pages(repo, store, rend) == 2, "pages: one per version")
        pg = open(os.path.join(repo, rpl1 + ".html"), encoding="utf-8").read()
        from claim_version import claim_version as cvf
        label = ("Response from the author, in their words. The Truth Engine has not checked its content; showing it does "
                 f'not change the status. Disputes go through <a href="{T.D127_S4}">section 4</a>. Written about version '
                 f"{json.load(open(exp))['replies'][0]['claims'][eff]['v'] if json.load(open(exp))['replies'][0]['rpl_id'] == rpl1 else json.load(open(exp))['replies'][1]['claims'][eff]['v']}.</p>")
        ok(label in pg, "the D127 §5 label, whole and verbatim (F-4)")
        ok("&lt;script&gt;" in pg and "<script>alert" not in pg, "reply text is escaped")
        ok('<a href="https://example.org/data?x=1" rel="nofollow ugc noopener">' in pg, "links clickable, marked user content")
        ok('<span class="removed">[removed under section 5: a]</span>' in pg
           and "a: personal data about anyone other than the respondent; b: allegations of misconduct" in pg,
           "removal marked and explained")
        ok("— Dr Ada Example" in pg and "Machine translation into English by DeepL, not checked by the project" in pg
           and "by Google Translate" in pg
           and "The project's answer" in pg and "— The Truth Engine project" in pg, "signature, translation label and answer")
        ok(T.sha(p1) in pg and "The status has changed" not in pg, "page carries the version's SHA-256; no status-changed line yet")
        pg2 = open(os.path.join(repo, rpl2 + ".html"), encoding="utf-8").read()
        ok("Response from the journal" in pg2 and pg2.count("Written about version") == 2, "journal label, one line per claim")
        # a status change after the reply turns the line on
        hid = con.execute("SELECT max(id) FROM history").fetchone()[0] + 1
        st_now = con.execute("SELECT status FROM claims WHERE id=?", (eff,)).fetchone()[0]
        new = "Contested" if st_now != "Contested" else "Disfavored"
        con.execute("UPDATE claims SET status=? WHERE id=?", (new, eff))
        con.execute("INSERT INTO history (id, claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (hid, eff, "status", st_now, new, "t", "{}", "2027-04-01", "evidence", "t", 1))
        con.commit()
        T.pages(repo, store, rend)
        ok("The status has changed since this response." in open(os.path.join(repo, rpl1 + ".html"), encoding="utf-8").read(),
           "status-changed line after a newer status-change history row")
        # live check (local copy stands in for the served site)
        served = os.path.join(tmp, "served"); shutil.copytree(repo, served)
        ok(T.check(repo, local=served) == [], "live check: everything matches")
        open(os.path.join(served, "versions", rpl2 + ".txt"), "a").write(" tampered")
        probs = T.check(repo, local=served)
        ok(len(probs) == 1 and rpl2 in probs[0] and CANARY not in probs[0], "live check: a changed file is caught, path only")
        shutil.copyfile(os.path.join(repo, "versions", rpl2 + ".txt"), os.path.join(served, "versions", rpl2 + ".txt"))
        open(os.path.join(served, "index.html"), "a").write("<!-- x -->")
        os.remove(os.path.join(served, "translations", rpl1 + ".fr.txt"))
        probs = T.check(repo, local=served)
        ok(any(p_.startswith("index.html") for p_ in probs) and any("fr.txt" in p_ for p_ in probs) and len(probs) == 2,
           "live check covers pages and translations (F-8)")

        # files are never changed except by a takedown
        t3 = p1.replace("our data.", "[removed under section 5: d]")
        D.takedown(base, rid1, 1, t3, ["d_unlawful"], date="2027-04-02")
        tdf = os.path.join(tmp, "td.txt"); open(tdf, "w").write(t3)
        try:
            D.replies_export(base, exp, os.path.join(repo, "index.json"), sig, store); ok(False, "DS-1 refuses the old index after a takedown")
        except SystemExit:
            ok(True, "DS-1 refuses the old index after a takedown")
        for bad_text, what in ((p1, "adds no mark"), ("Unrelated text. [removed under section 5: a] [removed under section 5: d]",
                                                       "is not the published text with passages marked (F-2)")):
            bf = os.path.join(tmp, "bad_td.txt"); open(bf, "w").write(bad_text)
            try:
                T.takedown(repo, rpl1, bf, ds1_dir); ok(False, f"a takedown text that {what} is refused")
            except T.Refused as x:
                ok(rpl1 in str(x) and CANARY not in str(x), f"a takedown text that {what} is refused (id only)")
        h_td, rewrite = T.takedown(repo, rpl1, tdf, ds1_dir)
        ok(h_td == T.sha(t3) and f"translations/{rpl1}.fr.txt" in rewrite and f"{rpl1}.html" in rewrite
           and not os.path.exists(os.path.join(repo, "translations", rpl1 + ".fr.txt")),
           "a takedown withdraws the translations and lists every path to rewrite (F-3)")
        ok(f"answers/{rpl1}.txt" in rewrite and not os.path.exists(os.path.join(repo, "answers", rpl1 + ".txt"))
           and sorted(json.load(open(os.path.join(repo, "withdrawn.json")))["withdrawn"]) ==
               sorted([f"answers/{rpl1}.json", f"answers/{rpl1}.txt", f"translations/{rpl1}.de.json", f"translations/{rpl1}.de.txt",
                       f"translations/{rpl1}.fr.json", f"translations/{rpl1}.fr.txt"]),
           "a takedown withdraws the answer too and records every withdrawn path (R-1, R-3)")
        D.replies_export(base, exp, os.path.join(repo, "index.json"), sig, store)
        added, refreshed = T.publish(exp, repo)
        ok(added == [] and refreshed == [rpl1] and json.load(open(os.path.join(repo, "index.json")))["shown"][0]["sha256"] == T.sha(t3)
           and json.load(open(os.path.join(repo, "versions", rpl1 + ".json")))["removal_grounds"] == ["a_personal_data", "d_unlawful"],
           "a takedown replaces exactly that file; DS-1 accepts the index; metadata refreshed")
        T.answer(repo, rpl1, ans, checker)
        T.pages(repo, store, rend)
        ok("The project's answer" in open(os.path.join(repo, rpl1 + ".html"), encoding="utf-8").read(),
           "after a takedown a new answer may be written (R-3)")
        served2 = os.path.join(tmp, "served2"); shutil.copytree(repo, served2, ignore=shutil.ignore_patterns(".*"))
        p0 = T.check(repo, local=served2)
        ok(p0 == [], "live check after a takedown: clean once the withdrawal is served")
        os.makedirs(os.path.join(served2, "translations"), exist_ok=True)
        open(os.path.join(served2, "translations", rpl1 + ".fr.txt"), "w").write("stale")
        probs = T.check(repo, local=served2)
        ok(probs == [f"translations/{rpl1}.fr.txt: withdrawn but still served (R-1)"],
           "live check: a withdrawn file still served is caught (R-1)")
        open(os.path.join(repo, "versions", rpl2 + ".txt"), "a").write(" x")
        try:
            T.publish(exp, repo); ok(False, "publish refuses a version file that differs from the export")
        except T.Refused as x:
            ok(rpl2 in str(x) and CANARY not in str(x), "publish refuses a version file that differs from the export (id only)")
        open(os.path.join(repo, "versions", rpl2 + ".txt"), "w").write(json.load(open(exp))["replies"][1]["published_text"]
            if json.load(open(exp))["replies"][1]["rpl_id"] == rpl2 else json.load(open(exp))["replies"][0]["published_text"])

        # a later version: superseded note and version list
        cv = D.make_code(base, r1, "author", "a@uni.edu", "orcid", "orcid", date="2027-04-03"); D.confirm(base, r1, cv, date="2027-04-03")
        D.add_reply(base, r1, [eff], rv([eff]), "Version two of our reply.", date="2027-04-03")
        sid3 = st.execute("SELECT submission_id FROM replies WHERE version=2 AND respondent_id LIKE ?", (rid1 + "%",)).fetchone()[0]
        D.screen(base, sid3, "Version two of our reply.", [], date="2027-04-04")
        D.replies_export(base, exp, os.path.join(repo, "index.json"), sig, store)
        T.publish(exp, repo); D.publish(base, rid1, 2, date="2027-04-05"); T.pages(repo, store, rend)
        rpl1v2 = rpl1[:-1] + "2"
        old = open(os.path.join(repo, rpl1 + ".html"), encoding="utf-8").read()
        ok("Machine translation" not in old and f"A later version of this reply exists" in old and f'{rpl1v2}.html' in old and "All versions of this reply" in old,
           "an earlier version links to the later one; both listed")

        # the CLI never prints reply text
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "replies_tool.py"), "check", repo, "--local", served],
                           capture_output=True, text=True)
        r2 = subprocess.run([sys.executable, "-I", os.path.join(HERE, "replies_tool.py"), "publish", exp, repo],
                            capture_output=True, text=True)
        ok(CANARY not in r.stdout + r.stderr + r2.stdout + r2.stderr + out.getvalue() + err.getvalue(),
           "nothing printed contains reply text (canary absent)")
        ok(re.search(r"refused|added|publish", r2.stdout + r2.stderr) is not None, "CLI runs")
        badf = os.path.join(tmp, "bad.bin"); open(badf, "wb").write(CANARY.encode() + b"\xff\xfe")
        r3 = subprocess.run([sys.executable, "-I", os.path.join(HERE, "replies_tool.py"), "translation", repo, rpl2, "fr", "DeepL", badf],
                            capture_output=True, text=True)
        ok(r3.returncode == 3 and r3.stderr.startswith("error: UnicodeDecodeError at ") and CANARY not in r3.stdout + r3.stderr,
           "an unexpected error prints its type and line numbers only (F-10)")

        # students rule (RR-1 §5, §9 Q2; F-5): a flagged work is named by title and identifier; signed by role and title
        store2 = os.path.join(tmp, "store2.db"); shutil.copyfile(store_src, store2)
        c2b = sqlite3.connect(store2)
        c2b.execute("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref) VALUES (?,?,?,?,?,?)",
                    (emp, "lead", "set work_flag student_unpublished", "2027-01-01", "test", "D999"))
        c2b.execute("INSERT INTO work_flags VALUES (?, 'student_unpublished', (SELECT MAX(id) FROM human_interventions))", (emp,))
        c2b.commit()
        sys.path.insert(0, rend); import rr1_display as RD
        wl = RD.work_label(c2b, emp)
        base2 = os.path.join(tmp, "ds1b"); D.init(base2)
        s1 = D.new(base2, [emp], "author", "m", received="2027-03-01")
        k = D.make_code(base2, s1, "author", "s@uni.edu", "orcid", "orcid", date="2027-03-01"); D.confirm(base2, s1, k, date="2027-03-01")
        rv2 = json.dumps({"store": "0" * 64, "claims": {emp: {"v": cvf(c2b, emp), "status": c2b.execute(
            "SELECT status FROM claims WHERE id=?", (emp,)).fetchone()[0]}}}, sort_keys=True, separators=(",", ":"))
        rs, _ = D.add_reply(base2, s1, [emp], rv2, "A student's reply.", date="2027-03-02")
        _, stb = D.open_dbs(base2)
        D.screen(base2, stb.execute("SELECT submission_id FROM replies").fetchone()[0], "A student's reply.", [], date="2027-03-03")
        exp2 = os.path.join(tmp, "export2.json"); D.replies_export(base2, exp2, empty, None, store2)
        repo2 = os.path.join(tmp, "repo2"); os.makedirs(repo2); T.publish(exp2, repo2); T.pages(repo2, store2, rend)
        rpls = json.load(open(os.path.join(repo2, "index.json")))["shown"][0]["rpl_id"]
        sp = open(os.path.join(repo2, rpls + ".html"), encoding="utf-8").read()
        si = open(os.path.join(repo2, "index.html"), encoding="utf-8").read()
        ok(html.escape(wl) in sp and html.escape(wl) in si and f"— The author of {html.escape(wl.rsplit(' (', 1)[0])}" in sp,
           "students rule: work named by title and identifier on the page and the index; signed by role and work title")
        ok(f">{emp}<" not in sp and f">{emp}<" not in si, "students rule: the claim id is not used as the work's name")
        c2b.execute("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref) VALUES (?,?,?,?,?,?)",
                    (eff, "lead", "set work_flag student_unpublished", "2027-01-01", "test", "D999"))
        c2b.execute("INSERT INTO work_flags VALUES (?, 'student_unpublished', (SELECT MAX(id) FROM human_interventions))", (eff,))
        c2b.commit()
        ab_f, ab_w = T.about_label(c2b, RD, eff), T.about_label(c2b, RD, emp)
        ok(ab_f == f"a finding ({eff}) in {RD.work_label(c2b, eff)}" and ab_w == wl and T.about_label(c2b, RD, "CLM-4959c3f02a") == "CLM-4959c3f02a",
           "students rule: a reply about one finding in flagged work names the finding, never the whole work (D170)")
        # a parent or guardian on work flagged author_under_18 (R-6)
        c2b.execute("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref) VALUES (?,?,?,?,?,?)",
                    (emp, "lead", "set work_flag author_under_18", "2027-01-01", "test", "D999"))
        c2b.execute("INSERT INTO work_flags VALUES (?, 'author_under_18', (SELECT MAX(id) FROM human_interventions))", (emp,))
        c2b.commit()
        s2 = D.new(base2, [emp], "parent_guardian", "m", received="2027-03-05")
        k = D.make_code(base2, s2, "parent_guardian", "p@home.org", D.SOURCE_KINDS["parent_guardian"][0], "src", date="2027-03-05",
                        **({"person": "Pat Parent"} if D.SOURCE_KINDS["parent_guardian"][0].startswith("via_") else {}))
        D.confirm(base2, s2, k, date="2027-03-05")
        rp, _ = D.add_reply(base2, s2, [emp], rv2, "A parent's reply.", date="2027-03-06")
        D.screen(base2, stb.execute("SELECT submission_id FROM replies ORDER BY rowid DESC").fetchone()[0], "A parent's reply.", [],
                 date="2027-03-07")
        D.publish(base2, rs, 1, date="2027-03-04")
        D.replies_export(base2, exp2, os.path.join(repo2, "index.json"), None, store2)
        T.publish(exp2, repo2); T.pages(repo2, store2, rend)
        rpp = [e["rpl_id"] for e in json.load(open(os.path.join(repo2, "index.json")))["shown"] if rp in e["rpl_id"]][0]
        pp = open(os.path.join(repo2, rpp + ".html"), encoding="utf-8").read()
        ok(html.escape("Response from the author's parent or guardian, in their words.") in pp
           and f"— The parent or guardian of the author of {html.escape(wl.rsplit(' (', 1)[0])}" in pp,
           "parent or guardian: the RR-1 §9 Q6 label and the role-and-title signature (R-6)")
        rt = T.render_text("see https://e.org/a?b=1& and https://e.org/\u200bx.")
        ok('href="https://e.org/a?b=1"' in rt and 'href="https://e.org/"' in rt, "links stop before a trailing & and at zero-width characters (R-2)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"replies_tool selftest: {'PASS' if not FAILS else 'FAIL'} ({len(FAILS)} failures)")
    return not FAILS
