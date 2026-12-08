#!/usr/bin/env python3
"""RR-1 §8.4 canary test. Version 1.1, 2026-12-08 (1.0 plus re-check R-5), DRAFT until its D-row. Standard library only.

A unique string is planted in a sandbox reply's text, and a second one in its signature. Both are run through:
DS-1 `replies-export`, the replies tool (`publish`, `markers`, `pages`), SA-2 `update_markers`, the site build
(renderer v0.6, site builder 0.3), the teaching renderer v0.4.1 on every claim, and the two store-reading packet
builders that feed agents (gate (b) audit set, phase-3 scope audit), each with both renderers. The packet builders
sample by fixed seeds, so the planted claims may not be in their samples: their runs show only that nothing reaches
them through the store. The test proves the reply did reach the site and the teaching output as a marker (the RPL id
on the planted claims' renderings), so the scan is not vacuous.
They may appear only in sandbox DS-1 records, the export file, the signatures file and the replies repository.
Every other file written, the site store, and everything printed by every step is scanned. Output: paths and
verdicts only.

Not covered, by design: the run-5 / AG1 harness (keeps renderer v0.4 and a store without markers; RR-1 §4) and the
CR-1 draft scripts (not ratified; to be added when CR-1-IMP is).

Usage: python3 -I canary_test.py DS1_DIR STORE_DB SA2_DIR SITE_DIR TEACHING_DIR GATE_B_SCRIPT SCOPE_AUDIT_SCRIPT
"""
import contextlib, io, json, os, shutil, sqlite3, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CANARY_TEXT = "QZVCANARYTEXT7731"
CANARY_SIG = "Zqvanary Kexlowitz"


def main(a):
    if len(a) != 7:
        sys.exit(__doc__)
    ds1, store_src, sa2, site, teach, gate_b, scope = map(os.path.abspath, a)
    sys.path[:0] = [ds1, sa2, HERE]
    import dispute_store as D, build_store_v05 as B, replies_tool as T
    from claim_version import claim_version
    tmp = tempfile.mkdtemp(prefix="canary-")
    log = io.StringIO()                               # everything printed by in-process steps
    printed = []                                      # everything printed by subprocesses
    results = []
    try:
        kf = os.path.join(tmp, "key"); open(kf, "w").write(os.urandom(32).hex())
        ff = os.path.join(tmp, "fields"); open(ff, "w").write("sample_size\ndirection\n")
        os.environ.update(DSP_CODE_KEY=kf, DSP_CODING_FIELDS=ff, DSP_TODAY="2027-12-31")
        allowed = [os.path.join(tmp, x) for x in ("ds1", "replies", "export.json", "sig.json", "shown0.json")]
        store = os.path.join(tmp, "store.db"); shutil.copyfile(store_src, store)
        con = sqlite3.connect(store)
        claims = [r[0] for r in con.execute("SELECT id FROM claims WHERE scope='effect' AND status IS NOT NULL "
                                            "ORDER BY id LIMIT 2")]          # two effect findings, chosen by id (R-5)
        if len(claims) != 2:
            sys.exit("canary test: the store has fewer than two assessed effect findings")
        rv = json.dumps({"store": "0" * 64, "claims": {c: {"v": claim_version(con, c), "status": con.execute(
            "SELECT status FROM claims WHERE id=?", (c,)).fetchone()[0]} for c in claims}}, sort_keys=True, separators=(",", ":"))
        con.close()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            base = os.path.join(tmp, "ds1"); D.init(base)
            ref = D.new(base, claims, "author", f"Message {CANARY_TEXT}", received="2027-03-01")
            code = D.make_code(base, ref, "author", "a@uni.edu", "orcid", "orcid", date="2027-03-02")
            D.confirm(base, ref, code, date="2027-03-02")
            text = f"Our reply. {CANARY_TEXT} We stand by the coding.\n\nSigned with care."
            rid, _ = D.add_reply(base, ref, claims, rv, text, date="2027-03-03")
            _, st = D.open_dbs(base)
            sid = st.execute("SELECT submission_id FROM replies WHERE respondent_id LIKE ?", (rid + "%",)).fetchone()[0]
            D.screen(base, sid, text, [], date="2027-03-04")
            json.dump({rid: CANARY_SIG}, open(os.path.join(tmp, "sig.json"), "w"))
            json.dump({"shown": []}, open(os.path.join(tmp, "shown0.json"), "w"))
            exp = os.path.join(tmp, "export.json")
            D.replies_export(base, exp, os.path.join(tmp, "shown0.json"), os.path.join(tmp, "sig.json"), store)
            repo = os.path.join(tmp, "replies"); os.makedirs(repo)
            T.publish(exp, repo)
            mk = os.path.join(tmp, "markers", "reply_markers.json")
            T.markers(exp, os.path.join(repo, "index.json"), mk)
            D.publish(base, rid, 1, date="2027-03-05")
            B.update_markers(store, mk)
            T.pages(repo, store, os.path.join(site, "renderer"))
        results.append(("planted canary reaches the replies repository (control)",
                        any(CANARY_TEXT in open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
                            for dp, _, fs in os.walk(repo) for f in fs)
                        and CANARY_SIG in open(os.path.join(repo, json.load(open(os.path.join(repo, "index.json")))
                                                            ["shown"][0]["rpl_id"] + ".html"), encoding="utf-8").read()))
        results.append(("SA-2 store check clean after markers", not B.check(store)))

        def run(name, argv, cwd=None):
            r = subprocess.run([sys.executable, "-I"] + argv, capture_output=True, text=True, cwd=cwd or tmp)
            printed.append((name, r.stdout + r.stderr))
            results.append((f"{name} ran (exit 0)", r.returncode == 0))

        run("site build", [os.path.join(site, "build_site.py"), store, os.path.join(tmp, "site_out"), "--first-build"])
        teach_out = os.path.join(tmp, "teaching_out"); os.makedirs(teach_out)
        r = subprocess.run([sys.executable, "-I", "-c",
                            "import sys, sqlite3; sys.path.insert(0, sys.argv[1]); import answer as A\n"
                            "con = sqlite3.connect('file:' + sys.argv[2] + '?mode=ro', uri=True)\n"
                            "ids = [r[0] for r in con.execute('SELECT id FROM claims')]\n"
                            "open(sys.argv[3], 'w').write('\\n\\n'.join('### ' + c + '\\n' + A.render(con, c) for c in ids))\n"
                            "print(len(ids), 'rendered')", teach, store, os.path.join(teach_out, "all.txt")],
                           capture_output=True, text=True, cwd=tmp)
        printed.append(("teaching renderer", r.stdout + r.stderr))
        results.append(("teaching renderer v0.4.1 rendered every claim (exit 0)", r.returncode == 0))
        for label, script in (("gate (b) audit set", gate_b), ("phase-3 scope audit", scope)):
            for rname, rdir in (("site renderer", os.path.join(site, "renderer")), ("teaching renderer", teach)):
                run(f"{label} with {rname}", [script, store, rdir, os.path.join(tmp, f"pk_{os.path.basename(script)}_{rname[:4]}")])

        # scan: every file outside the allowed places, the store, and all output
        leaks, scanned = [], 0
        for dp, _, fs in os.walk(tmp):
            for f in fs:
                p = os.path.join(dp, f)
                if any(p == x or p.startswith(x + os.sep) for x in allowed):
                    continue
                b = open(p, "rb").read(); scanned += 1
                for s in (CANARY_TEXT, CANARY_SIG):
                    for enc in (s.encode("utf-8"), s.encode("utf-16-le")):
                        if enc in b:
                            leaks.append(os.path.relpath(p, tmp))
        results.append((f"no canary in any other file ({scanned} scanned, store included)", not leaks))
        out_all = log.getvalue() + "".join(o for _, o in printed)
        results.append(("no canary in anything printed", CANARY_TEXT not in out_all and CANARY_SIG not in out_all))
        results.append(("the site build and the teaching output exist (scan not vacuous)",
                        os.path.isdir(os.path.join(tmp, "site_out")) and os.path.getsize(os.path.join(teach_out, "all.txt")) > 0))
        rpl = json.load(open(os.path.join(repo, "index.json")))["shown"][0]["rpl_id"]
        site_pages = [open(os.path.join(tmp, "site_out", "claims", c + ".html"), encoding="utf-8").read()
                      if os.path.exists(os.path.join(tmp, "site_out", "claims", c + ".html")) else "" for c in claims]
        results.append(("the site's pages for both planted claims carry the reply marker",
                        all(rpl in pg and "A response is on record" in pg for pg in site_pages)))
        tt = open(os.path.join(teach_out, "all.txt"), encoding="utf-8").read()
        blocks = {b.split("\n", 1)[0]: b for b in tt.split("### ")[1:]}
        results.append(("the teaching output for both planted claims carries the reply block (RPL id)",
                        all(rpl in blocks.get(c, "") for c in claims)))
    finally:
        for name, ok in results:
            print(("PASS " if ok else "FAIL ") + name)
        if "leaks" in locals() and leaks:
            print("leaked into: " + ", ".join(sorted(set(leaks))))
        for name, o in printed:
            if o and CANARY_TEXT not in o and CANARY_SIG not in o and any(not ok for _, ok in results):
                print(f"--- {name} (last lines)\n" + "\n".join(o.strip().splitlines()[-4:]))
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in results if not ok]
    print(f"canary test: {'PASS' if results and not bad else 'FAIL'} ({len(results)} checks, {len(bad)} failed)")
    return not bad and bool(results)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
