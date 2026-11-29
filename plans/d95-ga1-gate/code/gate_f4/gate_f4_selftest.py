"""Self-test for GA-1 v2 (gate_f4.py, gate_run.py, fw_export_patterns.py)."""
import importlib.util, json, os, sqlite3, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate_f4, fw_export_patterns  # noqa: E402

MUST_REFUSE = [
    "Note: this claim is linked to a funder under the C1 review.",
    "Acme Labs funds the Truth Engine through a two-year grant.",
    "The Truth Engine project received funding of $250,000 from a foundation.",
    "See the funder-parity check for this item.",
    "TruthEngine is funded by Acme.",
    "Acme Labs supports the Truth Engine.",
    "Acme Labs gave $250,000 to the Truth Engine.",
    "Acme underwrites the Truth Engine.",
    "Acme is a donor to the Truth Engine.",
    "The Truth Engine's API credits are paid by Acme.",
    "The Truth-Engine is backed by Acme.",
    "The Тruth Engine is funded by Acme.",                 # Cyrillic T
    "This claim is funder-linked.",
    "Our funder, Acme Labs, asked for this.",
    "Acme Labs is the sponsor of this assessment.",
    "This item is flagged under F6 because it is linked to an interested funder.",
    "The C1-check found this claim linked to Acme.",
    "Listed on the funders' register as an interested funder.",
    "Truth Engine Inc. is funded by Acme.",
    "Truth Engine\nfunded by Acme.",
    "T r u t h Engine funded by Acme.",
]
MUST_REFUSE_WITH_ENTITY = [            # with entity "Acme" in the pattern file
    "This claim was linked to Acme under rule R-a.",
    "Linked claim (funder: Acme).",
    "C1 matched-set member; linked to Acme.",
    "Acme pays for the compute used in this review.",
]
MUST_PASS = [
    "Ego depletion reduces persistence on a subsequent task.",
    "A grant-funded multisite study (N = 2,141) tested the engine of motivation account.",
    "Acme Labs' model outperforms baselines on reasoning benchmarks.",
    "Participants were paid for completing the survey; the project lasted two years.",
    "C1 test conditions were counterbalanced across sessions.",
    "Cervical spine C1 review of 40 cases.",
    "The C1 trigger condition produced faster responses.",
    "The C1 run of the cyclotron was repeated.",
    "Reviewers raised an F6 flag on the forest plot.",
    "We call on interested funders to support replication.",
    "Hospital payments were linked to funder priorities.",
    "Outcomes linked to the funder of the trial were more favourable.",
    "The funding register of the NIH lists 40 awards.",
    "Popper called science a truth engine; it requires funding.",   # residual: refused (see below)
    "The item is linked to depression scores.",
    "C1 review of fractures in the trauma register.",
    "C1 test results were entered in the national register.",
    "Compounds flagged under F6 were added to the register of compounds.",
    "Carbon C1 run linked to the F6 fraction.",
    "A $250,000 budget was allocated to the trial.",
]
MUST_PASS_WITH_ENTITY = [
    "Acme Labs released a model.",
    "Researchers at Acme found the effect was linked to sleep.",   # residual: refused (see GA-1 section 5)
]
RESIDUAL_WITH_ENTITY = {"Researchers at Acme found the effect was linked to sleep."}
RESIDUAL_FALSE_ALARMS = {"Popper called science a truth engine; it requires funding."}


def run():
    ok, rep = True, []
    for t in MUST_REFUSE:
        r, _ = gate_f4.scan({"claim_id": "CLM-0000000001", "note": t})
        rep.append(("refuse", t[:50], bool(r))); ok &= bool(r)
    for t in MUST_PASS:
        r, _ = gate_f4.scan({"claim_id": "CLM-0000000001", "claim": t})
        expect = t in RESIDUAL_FALSE_ALARMS
        rep.append(("pass" if not expect else "residual", t[:50], bool(r) == expect)); ok &= (bool(r) == expect)
    # cited acknowledgement: reported, not refused; "our funders had no role" allowed in a cited field
    r, rp = gate_f4.scan({"claim_id": "X", "acknowledgements": "Funded by Acme Labs grant 123. Our funders had no role."}, (), ["Acme Labs"])
    rep.append(("cited reported", not r and len(rp) == 1)); ok &= (not r and len(rp) == 1)
    # bare company name outside a cited field: nothing
    r, rp = gate_f4.scan({"claim_id": "X", "claim": "Acme Labs released a model."}, (), ["Acme Labs"])
    ok &= (not r and not rp)
    # leak inside a field named like a transport field
    r, _ = gate_f4.scan({"claim_id": "X", "model": "This claim is linked to a funder (Acme funds the Truth Engine)."})
    rep.append(("leak in model field", bool(r))); ok &= bool(r)
    r, _ = gate_f4.scan({"claim_id": "X", "model": "claude-opus-5-5", "request_sha256": "ab" * 32, "ts": "2026-11-25T12:00:00Z"})
    ok &= not r
    # attribution: only the leaking claim is named
    r, _ = gate_f4.scan({"items": [{"claim_id": "CLM-aaaaaaaaaa", "claim": "Plain text."},
                                   {"claim_id": "CLM-bbbbbbbbbb", "claim": "Acme funds the Truth Engine.", "evidence": [{"id": "EV1", "x": "ok"}]}]})
    items = {h["item"] for h in r}
    rep.append(("attribution", items)); ok &= items == {"CLM-bbbbbbbbbb"}
    with tempfile.TemporaryDirectory() as d:
        # exporter + dynamic patterns: F6 text split by a line break; entity near the engine
        db = os.path.join(d, "c1.db")
        spec = importlib.util.spec_from_file_location("b", os.path.join(HERE, "..", "..", "phase2", "store_v0.4", "build_store_v04.py"))
        b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
        c = sqlite3.connect(db); c.executescript(b.FW_DDL)
        c.execute("INSERT INTO funders VALUES ('F1','Acme Labs','2027-01-01','accepted')")
        c.execute("INSERT INTO entity_lists VALUES ('F1','Acme Labs','parent','Acme','2027-01-01',NULL)")
        c.execute("INSERT INTO f6_flags VALUES ('CLM-0000000001','F1','Disclosure: claim connected to a declared supporter','2027-01-01')")
        c.commit(); c.close()
        pf = os.path.join(d, "patterns.json"); fw_export_patterns.export(db, pf)
        dyn, names, psha, nf = gate_f4.load_patterns(pf)
        r, _ = gate_f4.scan({"claim_id": "X", "note": "Disclosure: claim connected\nto a declared   supporter"}, dyn, names)
        rep.append(("dynamic F6 split text", bool(r))); ok &= bool(r)
        r, _ = gate_f4.scan({"claim_id": "X", "note": "Acme and the Truth Engine work together."}, dyn, names)
        rep.append(("entity near engine", bool(r))); ok &= bool(r)
        for t in MUST_REFUSE_WITH_ENTITY:
            r, _ = gate_f4.scan({"claim_id": "X", "note": t}, dyn, names)
            rep.append(("refuse+entity", t[:50], bool(r))); ok &= bool(r)
        for t in MUST_PASS_WITH_ENTITY:
            r, _ = gate_f4.scan({"claim_id": "X", "claim": t}, dyn, names)
            exp = t in RESIDUAL_WITH_ENTITY
            rep.append(("pass+entity" if not exp else "residual+entity", t[:50], bool(r) == exp)); ok &= (bool(r) == exp)
        # an amount alone passes; an amount near the engine or the funder refuses
        c = sqlite3.connect(db); c.execute("INSERT INTO agreement_terms VALUES ('F1','T1','Two-year research grant','$250,000','2027-01-01')"); c.commit(); c.close()
        fw_export_patterns.export(db, pf); dyn, names, _, _ = gate_f4.load_patterns(pf)
        r1, _ = gate_f4.scan({"claim_id": "X", "claim": "A $250,000 budget was allocated to the trial."}, dyn, names)
        r2, _ = gate_f4.scan({"claim_id": "X", "note": "Acme committed $250,000 last year."}, dyn, names)
        rep.append(("amount alone / near funder", bool(r1), bool(r2))); ok &= (not r1 and bool(r2))
        # leaks written as single tokens in transport-named fields are refused (N8)
        for fld, val in (("model", "truth-engine-funded-by-acme"), ("run_ref", "c1-review-linked-acme-f6"), ("custom_id", "funder-parity-acme")):
            r, _ = gate_f4.scan({"claim_id": "X", fld: val}, dyn, names)
            rep.append(("transport token leak", fld, bool(r))); ok &= bool(r)
        r, _ = gate_f4.scan({"claim_id": "X", "model": "claude-opus-5-5", "request_sha256": "ab" * 32, "ts": "2026-11-25T12:00:00Z"}, dyn, names)
        ok &= not r
        # tampered pattern file refused
        doc = json.load(open(pf)); doc["payload"]["f6_texts"] = []; json.dump(doc, open(pf + ".bad", "w"))
        try: gate_f4.load_patterns(pf + ".bad"); ok = False
        except ValueError: pass
        # wrapper: logs both gates against the right claims; exit codes
        lg = os.path.join(d, "logs.db"); L = sqlite3.connect(lg); L.executescript(b.LOG_DDL); L.commit(); L.close()
        pk = os.path.join(d, "p.json")
        json.dump({"items": [{"claim_id": "CLM-aaaaaaaaaa", "notes": "This is high-risk, with severity noted."},
                             {"claim_id": "CLM-bbbbbbbbbb", "notes": "Acme funds the Truth Engine."},
                             {"claim_id": "CLM-cccccccccc", "citation": "Funded by Acme Labs."}]}, open(pk, "w"))
        base = [sys.executable, os.path.join(HERE, "gate_run.py"), "--patterns", pf, "--log-db", lg, "--run", "selftest", "--date", "2026-11-25"]
        e = subprocess.run(base + [pk], capture_output=True, text=True).returncode
        L = sqlite3.connect(lg)
        holds = L.execute("SELECT gate, claim_id FROM gate_holds ORDER BY gate").fetchall()
        reps = L.execute("SELECT claim_id, outcome FROM gate_reports").fetchall()
        rep.append(("wrapper exit/holds/reports", e, holds, reps))
        ok &= e == 2 and holds == [("D57", "CLM-aaaaaaaaaa"), ("F4", "CLM-bbbbbbbbbb")] and reps == [("CLM-cccccccccc", "reported")]
        clean = os.path.join(d, "c.json"); json.dump({"claim_id": "CLM-dddddddddd", "claim": "Plain."}, open(clean, "w"))
        ok &= subprocess.run(base + [clean], capture_output=True).returncode == 0
        ok &= subprocess.run(base, capture_output=True).returncode == 3                         # no files
        ok &= subprocess.run(base[:2] + [clean], capture_output=True).returncode == 3           # missing options
        ok &= subprocess.run(base + ["--bogus", "x", clean], capture_output=True).returncode == 3
        nolog = base[:]; nolog[nolog.index(lg)] = os.path.join(d, "missing.db")
        ok &= subprocess.run(nolog + [clean], capture_output=True).returncode == 3 and not os.path.exists(os.path.join(d, "missing.db"))
    print(json.dumps({"cases": [list(map(str, x)) for x in rep], "RESULT": "PASS" if ok else "FAIL"}, indent=1))
    return ok
