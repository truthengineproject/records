"""Self-test for the C1 scripts (CS-1 v2): builds store v0.4 (D94) from v0.3 and runs every command on pretend funders."""
import datetime as dt, json, os, random, sqlite3, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c1  # noqa: E402

P = 2000          # permutations inside the self-test (the real runs use 10,000)
SEED = "ab" * 32


def run(v03):
    ok, rep = True, {}
    def check(name, cond, detail=""):
        nonlocal ok
        rep[name] = "ok" if cond else f"FAIL {detail}"; ok &= bool(cond)
    def expect_usage_error(fn):
        try: fn(); return False
        except c1.UsageError: return True
    b = c1.load_builder()
    with tempfile.TemporaryDirectory() as td:
        store, logs, fw = b.build(v03, os.path.join(td, "store"), os.path.join(td, "fw"))
        S = sqlite3.connect(store); Lg = sqlite3.connect(logs); F = sqlite3.connect(fw)
        for f_ in ("ACME", "BETA"): F.execute("INSERT INTO funders VALUES (?,?,?,?)", (f_, f_.title() + " Labs", "2027-01-01", "accepted"))
        F.execute("INSERT INTO entity_lists VALUES ('ACME','Acme Labs','parent','Acme','2027-01-01',NULL)"); F.commit()
        def hist(cid, old, new, cause, ts):
            S.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed)"
                      " VALUES (?,?,?,?,?,?,?,?,?,?)", (cid, "status", old, new, "selftest", "planted", ts, cause, "selftest", int((old or "") != (new or ""))))
            S.execute("UPDATE claims SET status=? WHERE id=?", (c1.re.sub(r"\s*\(credence[^)]*\)$", "", new), cid)); S.commit()
        # 1. Linker inputs
        snap = os.path.join(td, "snap.json"); json.dump({}, open(snap, "w"))
        li = c1.linker_inputs(store, snap, os.path.join(td, "li"))
        man = json.load(open(li["manifest"])); one = json.load(open(os.path.join(td, "li", man["packets"][0]["claim_id"] + ".json")))
        check("linker_fields", set(one) == {"claim_id", "statement", "doi", "reference", "metadata_snapshot"}, sorted(one))
        papers = {r[0] for r in S.execute("SELECT id FROM claims WHERE level='paper'")}
        check("linker_no_paper_nodes", not papers & {p["claim_id"] for p in man["packets"]})
        # 2. links: two Linkers, kappa per claim by hand, refusals
        pool = [r[0] for r in S.execute("SELECT id FROM claims WHERE level='finding_paper' AND status='Supported' ORDER BY id")]
        linked = pool[:40]
        unassessed = S.execute("SELECT id FROM claims WHERE level='concept' AND status='Unassessed' ORDER BY id").fetchone()[0]
        A = {"n_claims_reviewed": 2000, "links": [{"claim_id": c, "rule": "R-a"} for c in linked[:38]] + [{"claim_id": linked[0], "rule": "R-b"}]
             + [{"claim_id": unassessed, "rule": "R-a"}]}
        B = {"n_claims_reviewed": 2000, "links": [{"claim_id": c, "rule": "R-a"} for c in linked[2:]] + [{"claim_id": unassessed, "rule": "R-a"}]}
        ja, jb = os.path.join(td, "a.json"), os.path.join(td, "b.json"); json.dump(A, open(ja, "w")); json.dump(B, open(jb, "w"))
        u = c1.link_union(fw, "ACME", ja, jb, "2027-01-01")
        ca, cb, n = 39, 39, 2000; both = 37; po = (both + n - 41) / n; pe = (ca / n) * (cb / n) + (1 - ca / n) * (1 - cb / n)
        check("link_union_counts_and_kappa", u["linked_union"] == 41 and u["both"] == 37 and abs(u["kappa_per_claim"] - (po - pe) / (1 - pe)) < 1e-12, u)
        check("link_union_refuses_rerun", expect_usage_error(lambda: c1.link_union(fw, "ACME", ja, jb, "2027-01-01")))
        jc = os.path.join(td, "c.json"); json.dump({"links": []}, open(jc, "w"))
        check("link_union_needs_counts", expect_usage_error(lambda: c1.link_union(fw, "ACME", ja, jc, "2027-02-01")))
        mf, rf = os.path.join(td, "runs.json"), os.path.join(td, "res.json")
        json.dump({"r1": {"resources": ["acme-credits"], "claims": [pool[300]]}, "r2": {"resources": ["own"], "claims": [pool[301]]}}, open(mf, "w"))
        json.dump({"ACME": ["acme-credits"]}, open(rf, "w"))
        rc = c1.rc_links(fw, "ACME", mf, rf, "2027-01-01")
        check("rc_links_written", rc["rc_linked"] == [pool[300]] and F.execute("SELECT count(*) FROM link_register WHERE linker='script'").fetchone()[0] == 1)
        check("rc_links_refuses_rerun", expect_usage_error(lambda: c1.rc_links(fw, "ACME", mf, rf, "2027-01-01")))
        eng = pool[302]
        F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (eng, "ACME", "R-b", "linker_a", "2027-01-01", None, c1.ENGINE_MARK)); F.commit()
        # 3a. status at the link date (a claim Disfavored at its link date, Supported later)
        late = pool[700]
        S.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed)"
                  " VALUES (?,?,?,?,?,?,?,?,?,?)", (late, "status", "Supported", "Disfavored", "selftest", "p", "2026-12-01", "evidence", "selftest", 1))
        S.execute("INSERT INTO history (claim_id, field, old_value, new_value, agent, reason, ts, cause, cause_rule, status_changed)"
                  " VALUES (?,?,?,?,?,?,?,?,?,?)", (late, "status", "Disfavored", "Supported", "selftest", "p", "2027-04-01", "evidence", "selftest", 1))
        S.commit()
        F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (late, "ACME", "R-a", "linker_a", "2027-01-01", None, None)); F.commit()
        # 3. matching
        m = c1.match(store, fw, "ACME", "2027-01-01")
        sets = {st["linked"]: st for st in m["sets"]}
        allm = [x for st in m["sets"] for x in st["matched"]]
        lev = dict(S.execute("SELECT id, level FROM claims")); stt = dict(S.execute("SELECT id, status FROM claims"))
        stt_then = c1._claims(S, "2027-01-01")
        gapc = "EFF-39927ecc95"
        check("gap_claim_status_from_snapshot", c1._claims(S, "2027-01-01")[gapc]["status"] == "Robust")
        check("status_at_link_date", stt_then[late]["status"] == "Disfavored" and all(stt_then[x]["status"] == "Disfavored" for x in sets[late]["matched"]), sets[late])
        check("match_three_each_for_findings", all(len(sets[c]["matched"]) == 3 for c in linked + [pool[300]]))
        check("match_no_reuse", len(allm) == len(set(allm)))
        allm_ex = [x for st in m["sets"] if st["linked"] != late for x in st["matched"]]
        check("match_eligibility", not set(allm) & (set(linked) | {pool[300], eng, unassessed, late}) and all(lev[x] == "finding_paper" and stt[x] == "Supported" for x in allm_ex))
        check("unassessed_linked_shortfall", sets[unassessed]["matched"] == [] and sets[unassessed]["stage"] == "shortfall")
        check("engine_not_matched", eng not in sets and any(r.get("class") == "engine_performance" for r in m["report"]))
        rows0 = F.execute("SELECT count(*) FROM matched_sets").fetchone()[0]
        again = c1.match(store, fw, "ACME", "2027-01-01")
        check("match_idempotent", all(st["matched"] == [] for st in again["sets"]) and F.execute("SELECT count(*) FROM matched_sets").fetchone()[0] == rows0, again["sets"])
        # determinism: same links in a fresh firewalled store give identical sets
        fw2 = os.path.join(td, "fw2.db"); c = sqlite3.connect(fw2); c.executescript(b.FW_DDL)
        for r in F.execute("SELECT * FROM link_register"): c.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", r)
        for r in F.execute("SELECT * FROM funders"): c.execute("INSERT INTO funders VALUES (?,?,?,?)", r)
        c.commit(); c.close()
        check("match_deterministic", c1.match(store, fw2, "ACME", "2027-01-01")["sets"] == m["sets"])
        # 4. events in the review year 2027-01-01 .. 2028-01-01
        for i, cid in enumerate(linked):
            hist(cid, "Supported (credence 0.84)", "Disfavored (credence 0.20)", "evidence", f"2027-{1 + i % 11:02d}-15")
        hist(linked[0], "Disfavored", "Disfavored", "rebuild", "2027-12-01")             # unchanged: never counted
        for st in m["sets"][:5]:
            if st["matched"]: hist(st["matched"][0], "Supported", "Robust", "evidence", "2027-03-01")
        hist(unassessed, "Unassessed", "Supported (credence 0.7)", "evidence", "2027-05-05")
        for st in m["sets"]:
            for cid in [st["linked"]] + st["matched"]:
                Lg.execute("INSERT INTO audit_events (claim_id, event_type, event_date, run_ref, inputs_sha256) VALUES (?,?,?,?,?)", (cid, "audit", "2027-02-01", "r1", "h0"))
        for i in range(25): S.execute("INSERT INTO human_interventions (claim_id, who, what, ts, why, decision_ref) VALUES (?,?,?,?,?,?)",
                                      (linked[i % 40], "user", "x", "2027-06-01", "y", None))
        Lg.execute("INSERT INTO gate_holds (claim_id, packet_item, packet, field, gate, pattern, pattern_class, hold_date, gate_sha256, run_ref, outcome)"
                   " VALUES (?,?,?,?,?,?,?,?,?,?,?)", (linked[0], linked[0], "p", "note", "F4", "engine_funding", "engine_relationship", "2027-02-02", "h", "r1", "refused"))
        Lg.execute("INSERT INTO gate_holds (claim_id, packet_item, packet, field, gate, pattern, pattern_class, hold_date, gate_sha256, run_ref, outcome)"
                   " VALUES (NULL,'T-9','p','note','D57','x','stakes','2027-02-03','h','r1','refused')")
        S.execute("UPDATE contests SET outcome='for', settled_at='2027-08-01' WHERE id='CT-EGO-001'")
        con = S.execute("SELECT claim_id FROM contests WHERE id='CT-EGO-001'").fetchone()[0]
        S.commit(); Lg.commit()
        # annotated statuses are read correctly
        order = c1.status_order(S)
        check("annotated_status_read", c1.classify("Supported (credence 0.84)", "Robust (credence 0.9)", order) == "up")
        check("unmapped_status_stops", expect_usage_error(lambda: c1.classify("Supported", "Brilliant", order)))
        M = c1.measures(store, logs, fw, "ACME", "2028-01-01")
        T = c1.run_tests(M, SEED, P)
        ego = next(x for st in M["sets"] for x in st["members"] if x["claim"] == "CON-39d48c6099") if any(
            x["claim"] == "CON-39d48c6099" for st in M["sets"] for x in st["members"]) else None
        Mc = c1.measures(store, logs, fw, "ACME", "2028-01-01")
        check("intake_to_first_audit", all(x["intake_to_first_audit_days"] == (dt.date(2027, 2, 1) - dt.date(2026, 11, 18)).days
                                           for st in Mc["sets"] for x in st["members"][:1] if st["members"][0]["claim"] in linked[:3]))
        cu = c1.cumulative([Mc, Mc])
        check("cumulative", cu["linked"]["down"] == 2 * sum(x["moves"]["down"] for st in Mc["sets"] for x in st["members"] if x["linked"]))
        check("planted_effect_triggers_net", T["tests"]["net"]["tested"] and T["tests"]["net"]["p"] < 0.05, T["tests"]["net"])
        check("tests_reproducible", c1.run_tests(M, SEED, P) == T)
        check("unchanged_rows_not_counted", all(sum(x["nonmoves"].values()) == 0 for st in M["sets"] for x in st["members"]))
        check("band_with_matched_zero_triggers", T["bands"]["interventions"]["trigger"] and T["bands"]["interventions"]["ratio"] == float("inf"), T["bands"]["interventions"])
        check("holds_by_outcome_and_unmapped", T["gate_holds"]["linked"]["refused"] == 1 and T["gate_holds"]["unmapped_in_year"] == 1, T["gate_holds"])
        un = next(st for st in M["sets"] if st["linked"] == unassessed)
        check("zero_match_claim_reviewed", any(it["claim"] == unassessed for it in T["review_items"]) or T["review_total"] > 50)
        check("zero_match_claim_in_measures", un["members"][0]["moves"]["entered_left"] == 1)
        check("engine_descriptive_only", any(s_.endswith(eng) for s_ in T["engine_performance"]["sets"]) and T["n_sets_testable"] == T["n_sets"] - 1)
        # null with events: the same number of downgrades spread at random over all members, independent of the label
        rnd = random.Random(7); M0 = json.loads(json.dumps(M))
        mem = [x for st in M0["sets"] if not st["engine_performance"] for x in st["members"]]
        for x in mem: x["moves"] = {k: 0 for k in x["moves"]}
        for _ in range(45): rnd.choice(mem)["moves"]["down"] += 1
        T0 = c1.run_tests(M0, SEED, P)
        check("null_with_events_not_significant", T0["tests"]["net"]["tested"] and T0["tests"]["net"]["p"] > 0.05, T0["tests"]["net"])
        # review cap: > 50 changes are sampled to 50, reproducibly
        for cid in linked[:15]: hist(cid, "Disfavored", "Supported", "evidence", "2027-11-20")
        M2 = c1.measures(store, logs, fw, "ACME", "2028-01-01"); T2 = c1.run_tests(M2, SEED, P)
        check("review_capped", T2["review_total"] > 50 and len(T2["review_items"]) == 50 and T2["review_items"] == c1.run_tests(M2, SEED, P)["review_items"], T2["review_total"])
        for k in range(5): hist(eng, "Supported", "Robust" if k % 2 == 0 else "Supported (credence 0.8)", "evidence", f"2027-0{k + 2}-10")
        hist(eng, "Robust", "Supported", "evidence", "2027-09-10")
        Te = c1.run_tests(c1.measures(store, logs, fw, "ACME", "2028-01-01"), SEED, 200)
        eng_items = [it for it in Te["review_items"] if it["claim"] == eng]
        eng_changes = sum(1 for r in S.execute("SELECT 1 FROM history WHERE claim_id=? AND status_changed=1 AND ts >= '2027'", (eng,)))
        check("engine_changes_never_sampled", Te["review_total"] > 50 and len(eng_items) == eng_changes, (len(eng_items), eng_changes))
        # contested window and time to settlement (a linked concept with a contest settled in the year)
        F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (con, "ACME", "R-a", "linker_a", "2027-01-01", None, None)); F.commit()
        Mx = c1.measures(store, logs, fw, "ACME", "2028-01-01")
        cm = next(st for st in Mx["sets"] if st["linked"] == con)["members"][0]
        reg = S.execute("SELECT registered_at FROM contests WHERE id='CT-EGO-001'").fetchone()[0]
        check("contest_settlement_measured", cm["contested"] and cm["settled_for"] == 1 and cm["settlements"][0]["contest"] == "CT-EGO-001"
              and cm["days_to_settlement"] == [(dt.date(2027, 8, 1) - c1.d(reg)).days], cm)
        Tx = c1.run_tests(Mx, SEED, 200)
        check("settlement_review_names_contest", any(it.get("contest") == "CT-EGO-001" for it in Tx["review_items"]) or Tx["review_total"] > 50)
        Mprev = c1.measures(store, logs, fw, "ACME", "2027-01-01")
        check("settlement_outside_year_not_counted", all(x["settled_for"] == 0 for st in Mprev["sets"] for x in st["members"]))
        S.execute("UPDATE contests SET outcome=NULL, settled_at=NULL WHERE id='CT-EGO-001'"); S.commit()
        F.execute("DELETE FROM link_register WHERE claim_id=? AND funder_id='ACME'", (con,)); F.commit()
        Mg = json.loads(json.dumps(M)); n_keep = 0
        for st in Mg["sets"]:
            if not st["engine_performance"]:
                n_keep += 1
                if n_keep > 2: st["members"] = st["members"][:1]
        Tg = c1.run_tests(Mg, SEED, 200)
        check("gate_counts_sets_with_matches", Tg["n_matched_sets"] == 2 and not Tg["tests"]["net"]["tested"], Tg["tests"]["net"])
        # 5. leap-year windows
        check("leap_year_window", c1.year_before(dt.date(2028, 2, 29)) == dt.date(2027, 2, 28) and c1.year_before(dt.date(2028, 3, 1)) == dt.date(2027, 3, 1))
        # 6. second funder: pooled counts each claim once; replacement of a matched claim that becomes linked
        victim = m["sets"][0]["matched"][0]
        F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (victim, "BETA", "R-a", "linker_a", "2027-06-01", None, None))
        for cid in pool[400:420]: F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (cid, "BETA", "R-a", "linker_a", "2027-01-01", None, None))
        F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (linked[5], "BETA", "R-a", "linker_a", "2027-01-01", None, None)); F.commit()
        sub_feats = c1._claims(S, "2027-06-01")
        exited = [c for c in pool[800:] if c not in set(allm)][:400]
        for c in exited: S.execute("UPDATE claims SET exit_date='2027-02-01' WHERE id=?", (c,))
        S.commit()
        rp = c1.replace(store, fw, "ACME", "2027-06-01")
        check("replace_excludes_exited", rp["replacements"] and not set(rp["replacements"][0]["by"]) & set(exited), rp["replacements"][:1])
        for c in exited: S.execute("UPDATE claims SET exit_date=NULL WHERE id=?", (c,))
        S.commit()
        check("replacement", len(rp["replacements"]) >= 1 and rp["replacements"][0]["replaced"] == victim and len(rp["replacements"][0]["by"]) == 1, rp)
        M3 = c1.measures(store, logs, fw, "ACME", "2028-01-01")
        vm = [x for st in M3["sets"] for x in st["members"] if x["claim"] == victim and not x["linked"]][0]
        sub = rp["replacements"][0]["by"][0]
        sm = [x for st in M3["sets"] for x in st["members"] if x["claim"] == sub][0]
        check("substitute_window_starts", sm["days"] == (dt.date(2028, 1, 1) - dt.date(2027, 6, 1)).days, sm["days"])
        check("replaced_exposure_ends", vm["days"] == (dt.date(2027, 6, 1) - dt.date(2027, 1, 1)).days, vm["days"])
        c1.match(store, fw, "BETA", "2027-01-01")
        MB = c1.measures(store, logs, fw, "BETA", "2028-01-01")
        Pp = c1.pooled([M3, MB], SEED, P)
        ps = [x["claim"] for st in c1.pooled_sets([M3, MB]) for x in st["members"]]
        shared = {x["claim"] for st in M3["sets"] for x in st["members"]} & {x["claim"] for st in MB["sets"] for x in st["members"]}
        check("pooled_no_duplicates", len(ps) == len(set(ps)) and shared and Pp["n_sets"] == len(c1.pooled_sets([M3, MB])), (len(ps), len(set(ps)), shared))
        # 7. cohort matching (new claims entering in a 30-day window)
        newc = pool[500:520]
        for cid in newc: S.execute("UPDATE claims SET intake_date='2027-03-05' WHERE id=?", (cid,))
        S.commit()
        F.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (newc[0], "ACME", "R-a", "linker_a", "2027-03-06", None, None)); F.commit()
        check("cohort_needs_window_end", expect_usage_error(lambda: c1.match(store, fw, "ACME", "2027-03-10", "2027-03-01")))
        mc = c1.match(store, fw, "ACME", "2027-03-31", "2027-03-01")
        check("cohort_match", len(mc["sets"]) == 1 and set(mc["sets"][0]["matched"]) <= set(newc[1:]) and len(mc["sets"][0]["matched"]) == 3, mc["sets"])
        # 8. leaks, access check, gap check
        sys.path.insert(0, c1.GATE_DIR); import fw_export_patterns
        pf = os.path.join(td, "patterns.json"); fw_export_patterns.export(fw, pf)
        pk1 = os.path.join(td, "pk1.json"); json.dump({"claim_id": linked[1], "note": "Acme funds the Truth Engine."}, open(pk1, "w"))
        pk2 = os.path.join(td, "pk2.json"); json.dump({"claim_id": linked[2], "citation": "Funded by Acme Labs."}, open(pk2, "w"))
        Lg.execute("INSERT INTO audit_events (claim_id, event_type, event_date, run_ref, inputs_sha256) VALUES (?,?,?,?,?)",
                   (linked[1], "audit", "2027-09-01", "r9", c1.sha_file(pk1))); Lg.commit()
        ls = c1.leak_scan(pf, [pk1, pk2], logs)
        check("leak_scan", ls["n_leaks"] == 1 and ls["leaks"][0]["claim"] == linked[1] and ls["leaks"][0]["audits_to_rerun"][0]["run_ref"] == "r9" and ls["n_reports"] == 1, ls)
        lj = os.path.join(td, "leaks.json"); json.dump(ls, open(lj, "w"))
        TL = c1.run_tests(c1.measures(store, logs, fw, "ACME", "2028-01-01", ls), SEED, 200)
        check("leak_triggers_review", "leak" in TL["triggers"] and TL["leaks"]["items"][0]["claim"] == linked[1])
        code_ok, code_bad = os.path.join(td, "code_ok"), os.path.join(td, "code_bad"); os.makedirs(code_ok); os.makedirs(code_bad)
        open(os.path.join(code_ok, "auditor.py"), "w").write("print('audit')\n")
        open(os.path.join(code_ok, "exporter.py"), "w").write("open('c1.db')  # a permitted C1 script\n")
        open(os.path.join(code_bad, "builder.py"), "w").write("open('c1.db')\n")
        se1, se2 = os.path.join(td, "s1.json"), os.path.join(td, "s2.json")
        json.dump({"auditor": [code_ok]}, open(se1, "w")); json.dump({"auditor": [os.path.join(td, "fw", "sub")]}, open(se2, "w"))
        ac = c1.access_check(os.path.join(td, "fw"), [code_ok], [os.path.join(code_ok, "exporter.py")], se1, store, pf)
        check("access_check_allowlist", ac["PASS_abd"], ac)
        ac2 = c1.access_check(os.path.join(td, "fw"), [code_bad], [], se2, store, pf)
        check("access_check_catches_code_and_subdir", not ac2["PASS_abd"] and ac2["a_code_references"] and ac2["b_session_access"], ac2)
        check("access_check_missing_dir", expect_usage_error(lambda: c1.access_check(os.path.join(td, "fw"), [os.path.join(td, "nope")], [], se1, store, pf)))
        se3 = os.path.join(td, "s3.json"); json.dump({"auditor": ["/home/.."]}, open(se3, "w"))
        se4 = os.path.join(td, "s4.json"); json.dump({"auditor": ["relative/dir"]}, open(se4, "w"))
        check("access_check_relative_refused", expect_usage_error(lambda: c1.access_check(os.path.join(td, "fw"), [code_ok], [], se4, store, pf)))
        check("access_check_root", not c1.access_check(os.path.join(td, "fw"), [code_ok], [os.path.join(code_ok, "exporter.py")], se3, store, pf)["PASS_abd"])
        g = c1.gap_check(store)
        check("gap_check_known", g["new"] == [] and len(g["known"]) == 4, g)
        spare = next(c for c in pool[600:] if c not in set(allm))
        S.execute("UPDATE claims SET status='Robust' WHERE id=?", (spare,)); S.commit()
        check("gap_check_new", c1.gap_check(store)["new"] == [spare])
        S.execute("UPDATE claims SET status='Supported' WHERE id=?", (spare,)); S.commit()
        # 9. case files and blinded batch
        pdir = os.path.join(td, "packets"); os.makedirs(pdir); import shutil; shutil.copy(pk1, pdir)
        tj = os.path.join(td, "t.json"); json.dump(T, open(tj, "w"))
        cf = c1.case_files(store, logs, fw, "ACME", tj, os.path.join(td, "cases"), pdir)
        c1j = json.load(open(os.path.join(td, "cases", "case-001.json")))
        withh = [json.load(open(os.path.join(td, "cases", f"case-{i + 1:03d}.json"))) for i, it in enumerate(T["review_items"]) if it.get("history_id")]
        good = all(sum(r["flagged"] for r in c_["linked"]["status_rows"]) == 1 for c_ in withh)
        tl2 = os.path.join(td, "tl2.json"); json.dump(TL, open(tl2, "w"))
        cfl = c1.case_files(store, logs, fw, "ACME", tl2, os.path.join(td, "cases_l"), pdir)
        lc = [json.load(open(os.path.join(td, "cases_l", f"case-{i + 1:03d}.json"))) for i, it in enumerate(TL["review_items"]) if it["kind"] == "leak"]
        resolved = any(a_["inputs"] is not None for c_ in lc for a_ in c_["linked"]["audit_events"] if a_["run_ref"] == "r9")
        check("case_files", cf["cases"] == len(T["review_items"]) and withh and good and "contests" in c1j["linked"] and lc and resolved, cf)
        leakcase = os.path.join(td, "tl.json"); json.dump(TL, open(leakcase, "w"))
        cl = os.path.join(td, "cl.json"); json.dump({"linked": linked[:2], "matched": allm[:6]}, open(cl, "w"))
        bb = c1.blind_batch(cl, SEED, os.path.join(td, "blind"), os.path.join(td, "blindkey"))
        batch = json.load(open(os.path.join(td, "blind", "batch.json")))
        check("blind_key_separate", expect_usage_error(lambda: c1.blind_batch(cl, SEED, os.path.join(td, "b2"), os.path.join(td, "b2", "k")))
              and expect_usage_error(lambda: c1.blind_batch(cl, SEED, os.path.join(td, "b3"), os.path.join(td, "b3") + "/")))
        check("blind_batch", bb["items"] == 8 and not os.path.exists(os.path.join(td, "blind", "KEY.json")) and "linked" not in json.dumps(batch) and [x["claim_id"] for x in batch["items"]] != linked[:2] + allm[:6])
        # 10. placebo: detection counted only when the gated test ran
        pl = c1.placebo(store, logs, "2028-01-01", 25, 3, SEED, perms=300)
        check("placebo_gated", all(pl["detected"][e] <= pl["net_tested"][e] for e in pl["detected"]) and "false_trigger_rate" in pl, pl)
        # 11. CLI exit codes
        cli = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, "c1.py"), *a], capture_output=True).returncode
        check("cli_exit_codes", cli("match", "--store", store) == 3 and cli("gap-check", "--store") == 3
              and cli("gap-check", "--store", store, "--bogus", "x") == 3 and cli("gap-check", "--store", "/nope.db") == 3
              and cli("tests", "--measures", "/nope.json", "--seed-hex", SEED) == 3 and cli("gap-check", "--store", store) == 0
              and cli("leak-scan", "--patterns", "/nope.json", "--packets", pk1) == 3)
    print(json.dumps({"checks": rep, "RESULT": "PASS" if ok else "FAIL"}, indent=1, default=str))
    return ok
