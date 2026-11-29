#!/usr/bin/env python3
"""C1, the funder-parity check (D91): the scripts that run it, on store v0.4 (D94) and the amended gate (D95). CS-1 v2.

Commands (stores are opened read-only unless a command writes the firewalled store; no clock reads; every random draw
is seeded from a beacon hash). Exit 0 ok, 3 usage or input error.
  linker-inputs --store S --snapshot SNAP.json --out DIR
  link-union    --fw C1DB --funder F --a A.json --b B.json --date D           two Linkers' links -> link_register
  rc-links      --fw C1DB --funder F --manifest RUNS.json --restricted RES.json --date D   R-c by script -> link_register
  match         --store S --fw C1DB --funder F --date D [--cohort-start D0] matched sets (existing claims, or a 30-day cohort)
  replace       --store S --fw C1DB --funder F --date D                     replace matched claims that have become linked
  measures      --store S --logs L --fw C1DB --funder F --cutoff D [--leaks LEAKS.json]
  tests         --measures M.json --seed-hex H [--perms N]
  pooled        --measures M1.json M2.json ... --seed-hex H
  cumulative    --measures M1.json M2.json ...                              descriptive totals over review years
  placebo       --store S --logs L --cutoff D --n-linked N --draws K --seed-hex H
  leak-scan     --patterns P --packets FILES... [--logs L]                  C1 4.4; with --logs, maps leaks to audit runs
  access-check  --fwdir DIR --code DIRS... --allow FILES... --sessions SESS.json --store S --patterns P
  gap-check     --store S
  case-files    --store S --logs L --fw C1DB --funder F --tests T.json --out DIR [--packets-dir DIR]
  blind-batch   --claims FILE --seed-hex H --out DIR --key-out KEYDIR       blinded batch; the key goes to a separate directory
  selftest      --v03 STORE_V03
C1 and D58's G3 scrutiny-parity test share this module (C1 9): G3 calls `measures` and `run_tests` on its own sets.
"""
import datetime as dt, glob, hashlib, json, math, os, random, re, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE_DIR = os.path.join(HERE, "..", "..", "phase4", "gate_f4")
SA1_BUILDER = os.path.join(HERE, "..", "..", "phase2", "store_v0.4", "build_store_v04.py")
N_MATCH, MIN_DAYS, PERMS, ALPHA, MIN_SETS, MIN_EVENTS, REVIEW_CAP, COHORT_DAYS = 3, 30, 10_000, 0.05, 20, 10, 50, 30
EXCLUDED_LEVELS = {"paper"}
EXCLUDED_STATUS = {"Unassessed", None}
EXCLUDED_PROFILES = {"mathematics"}            # D94: outside C1 until the mathematics order is ratified
MOVE_CAUSES = {"evidence", "contest"}
NONMOVE_CAUSES = {"rebuild", "correction", "amendment"}
SCRUTINY_EVENTS = ("audit", "re_audit", "contest_opened", "teaching_challenge")
ENGINE_MARK = "class=engine_performance"       # in link_register.evidence for R-b engine-performance claims (descriptive only)


class UsageError(Exception): pass


def ro(path):
    if not os.path.exists(path): raise UsageError(f"no such file: {path}")
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def rw(path):
    if not os.path.exists(path): raise UsageError(f"no such file: {path}")
    return sqlite3.connect(f"file:{path}?mode=rw", uri=True)


def d(s): return dt.date.fromisoformat(str(s)[:10])


def year_before(day):
    try: return day.replace(year=day.year - 1)
    except ValueError: return day.replace(year=day.year - 1, day=28)      # 29 Feb


def sha_file(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load_builder():
    import importlib.util
    spec = importlib.util.spec_from_file_location("b04", SA1_BUILDER); b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b); return b


def load_gate():
    if GATE_DIR not in sys.path: sys.path.insert(0, GATE_DIR)
    import gate_f4; return gate_f4


# ---------------------------------------------------------------- statuses
def status_order(store_conn):
    return {s: (r, k) for s, r, k in store_conn.execute("SELECT status, rank, outside_kind FROM status_order WHERE profile='science'")}


def norm_status(v, order):
    """History rows may carry an annotation, e.g. 'Supported (credence 0.84...)'. Strip it; anything still unmapped stops."""
    if v is None or v in order: return v
    w = re.sub(r"\s*\(credence[^)]*\)\s*$", "", v)
    if w in order: return w
    raise UsageError(f"unmapped status in history: {v!r}")


def classify(old, new, order):
    o, n = norm_status(old, order), norm_status(new, order)
    ro_, rn = order.get(o, (None, None)), order.get(n, (None, None))
    if ro_[0] is not None and rn[0] is not None:
        return "up" if rn[0] > ro_[0] else "down" if rn[0] < ro_[0] else "lateral"
    return "contest_event" if "contest" in (ro_[1], rn[1]) else "entered_left"


# ---------------------------------------------------------------- Linker inputs and links (C1 2)
def linker_inputs(store, snapshot, out_dir):
    if not os.path.exists(snapshot): raise UsageError(f"no such file: {snapshot}")
    snap = json.load(open(snapshot)); c = ro(store); os.makedirs(out_dir, exist_ok=True)
    rows = c.execute("SELECT id, statement, COALESCE(orig_doi, paper_doi), orig_ref FROM claims "
                     "WHERE level <> 'paper' AND profile NOT IN ('mathematics') ORDER BY id").fetchall()
    man = {"snapshot_sha256": sha_file(snapshot), "store_sha256": sha_file(store), "packets": []}
    for cid, st, doi, ref in rows:
        pkt = {"claim_id": cid, "statement": st, "doi": doi, "reference": ref,
               "metadata_snapshot": snap.get((doi or "").lower()) if doi else None}
        p = os.path.join(out_dir, f"{cid}.json"); json.dump(pkt, open(p, "w"), indent=1, sort_keys=True)
        man["packets"].append({"claim_id": cid, "sha256": sha_file(p)})
    json.dump(man, open(os.path.join(out_dir, "MANIFEST.json"), "w"), indent=1)
    return {"packets": len(man["packets"]), "manifest": os.path.join(out_dir, "MANIFEST.json")}


def _refuse_if_present(c, sql, args, what):
    if c.execute(sql, args).fetchone()[0]: raise UsageError(f"{what} already recorded; refusing to write it twice")


def link_union(fw, funder, a_path, b_path, date):
    A, B = json.load(open(a_path)), json.load(open(b_path))
    na, nb = A.get("n_claims_reviewed"), B.get("n_claims_reviewed")
    if not na or na != nb: raise UsageError("both Linkers must report the same n_claims_reviewed")
    ca = {x["claim_id"] for x in A["links"]}; cb = {x["claim_id"] for x in B["links"]}
    n = na; both = ca & cb; po = (len(both) + n - len(ca | cb)) / n
    pe = (len(ca) / n) * (len(cb) / n) + (1 - len(ca) / n) * (1 - len(cb) / n)
    kappa = None if pe == 1 else (po - pe) / (1 - pe)
    c = rw(fw)
    _refuse_if_present(c, "SELECT count(*) FROM link_register WHERE funder_id=? AND link_date=? AND linker IN ('linker_a','linker_b')",
                       (funder, date), f"Linker links for {funder} on {date}")
    for who, src in (("linker_a", A), ("linker_b", B)):
        for x in sorted(src["links"], key=lambda x: (x["claim_id"], x["rule"])):
            c.execute("INSERT INTO link_register (claim_id, funder_id, rule, linker, link_date, snapshot_sha256, evidence) VALUES (?,?,?,?,?,?,?)",
                      (x["claim_id"], funder, x["rule"], who, date, x.get("snapshot_sha256"), x.get("evidence")))
    c.commit()
    return {"funder": funder, "linked_union": len(ca | cb), "both": len(both), "only_a": len(ca - cb), "only_b": len(cb - ca),
            "kappa_per_claim": kappa, "n_claims_reviewed": n}


def rc_links(fw, funder, manifest_path, restricted_path, date):
    """R-c by script: a claim processed by any run that used a resource the funder restricted (D59 Q1)."""
    man, res = json.load(open(manifest_path)), set(json.load(open(restricted_path)).get(funder, []))
    claims = sorted({cl for run, m in man.items() if res & set(m.get("resources", [])) for cl in m.get("claims", [])})
    c = rw(fw)
    _refuse_if_present(c, "SELECT count(*) FROM link_register WHERE funder_id=? AND link_date=? AND linker='script'", (funder, date),
                       f"R-c links for {funder} on {date}")
    msha = sha_file(manifest_path)
    for cl in claims:
        c.execute("INSERT INTO link_register (claim_id, funder_id, rule, linker, link_date, snapshot_sha256, evidence) VALUES (?,?,?,?,?,?,?)",
                  (cl, funder, "R-c", "script", date, msha, "run manifest"))
    c.commit(); return {"funder": funder, "rc_linked": claims}


def linked_claims(fw_conn, funder=None):
    q = "SELECT claim_id, funder_id, min(link_date), max(CASE WHEN evidence LIKE ? THEN 1 ELSE 0 END) FROM link_register"
    args = [f"%{ENGINE_MARK}%"]
    if funder: q += " WHERE funder_id=?"; args.append(funder)
    return fw_conn.execute(q + " GROUP BY claim_id, funder_id ORDER BY claim_id", args).fetchall()


# ---------------------------------------------------------------- matching (C1 3)
def lineage_band(n):
    return "unknown" if n is None else "1" if n <= 1 else "2-3" if n <= 3 else "4+"


def age_band(intake, at, coarse=False):
    yrs = (d(at) - d(intake)).days / 365.25
    if coarse: return "<2" if yrs < 2 else "2+"
    return "<1" if yrs < 1 else "1-2" if yrs < 2 else "2-5" if yrs < 5 else "5+"


STAGES = [("all", True, False, True), ("no_cluster", False, False, True), ("coarse_age", False, True, True), ("no_lineage", False, True, False)]


MATCH_FAMILY = {"Disfavored (correction only)": "Disfavored"}      # spec 1: the same rank, matched as one status


def _claims(s, at):
    """Claims with their status AS OF date `at` (the last status history row on or before `at`, annotation stripped;
    the current status when the claim has no status history). Matching and eligibility use this, never today's status."""
    hist = {}
    for cid, n, ts in s.execute("SELECT claim_id, new_value, substr(ts,1,10) FROM history WHERE field='status' ORDER BY id"):
        hist.setdefault(cid, []).append((ts, strip_annotation(n)))
    # SA-1 3: the recorded history gaps are overridden by the status the claim had in store v0.3 (claims.status at
    # the snapshot), from its last history row's date on, so a gap claim is never matched under a stale status
    for cid, st in s.execute("SELECT claim_id, status_at_v03 FROM history_gaps"):
        if cid in hist: hist[cid].append((hist[cid][-1][0], st))
    out = {}
    for r in s.execute("SELECT id, profile, level, status, lineage_count, domain_cluster, intake_date, exit_date FROM claims"):
        x = dict(zip(("id", "profile", "level", "status", "lineage", "cluster", "intake", "exit"), r))
        h = hist.get(x["id"])
        if h:
            past = [n for ts, n in h if ts <= str(at)[:10]]
            x["status"] = past[-1] if past else None
        out[x["id"]] = x
    return out


def _eligible(x, at, all_linked, window=None):
    ok = (x["id"] not in all_linked and x["level"] not in EXCLUDED_LEVELS and x["status"] not in EXCLUDED_STATUS
          and x["profile"] not in EXCLUDED_PROFILES and (x["exit"] is None or x["exit"] > str(at)) and x["intake"] <= str(at))
    if window: ok = ok and window[0] <= d(x["intake"]) < window[1]
    return ok


def _pick(L, link_date, pool, claims, used, n_needed):
    chosen, stage_used = [], "shortfall"
    for name, use_cluster, coarse, use_lineage in STAGES:
        def key(x):
            k = (x["profile"], x["level"], MATCH_FAMILY.get(x["status"], x["status"]), age_band(x["intake"], link_date, coarse))
            if use_lineage: k += (lineage_band(x["lineage"]),)
            if use_cluster and L["cluster"] is not None: k += (x["cluster"],)
            return k
        t = key(L)
        cands = sorted((c for c in pool if c not in used and c not in chosen and key(claims[c]) == t),
                       key=lambda c: (abs((d(claims[c]["intake"]) - d(L["intake"])).days), c))
        chosen += cands[:n_needed - len(chosen)]
        if len(chosen) == n_needed: stage_used = name; break
    return chosen, stage_used


def match(store, fw, funder, date, cohort_start=None):
    """Existing claims (no --cohort-start): every linked claim of this funder that entered the store on or before the
    funder's acceptance and has no set yet is matched at its link date, on statuses as of that date. New claims
    (--cohort-start D0): the 30-day intake cohort [D0, D0+30), matched at the window's end, on statuses at that date,
    among unlinked claims that entered in the same window."""
    s, F = ro(store), rw(fw)
    acc = F.execute("SELECT accepted_date FROM funders WHERE funder_id=?", (funder,)).fetchone()
    if not acc or not acc[0]: raise UsageError(f"funder {funder} has no acceptance date")
    accepted = acc[0]
    all_linked = {r[0] for r in linked_claims(F)}
    window = None
    if cohort_start:
        w0 = d(cohort_start); w1 = w0 + dt.timedelta(days=COHORT_DAYS); window = (w0, w1)
        if d(date) < w1: raise UsageError("a cohort is matched at the end of its 30-day window")
    has_set = {r[0] for r in F.execute("SELECT DISTINCT linked_claim FROM matched_sets WHERE funder_id=?", (funder,))}
    used = {r[0] for r in F.execute("SELECT matched_claim FROM matched_sets WHERE funder_id=? AND replaced_date IS NULL", (funder,))}
    cache = {}
    def claims_at(at):
        if at not in cache: cache[at] = _claims(s, at)
        return cache[at]
    sets, report = [], []
    for cid, _, link_date, engine in linked_claims(F, funder):
        if cid in has_set: continue
        cur = claims_at(date)
        if cid not in cur: raise UsageError(f"linked claim {cid} is not in the store")
        new_claim = cur[cid]["intake"] > accepted
        if cohort_start:
            if not new_claim or not (w0 <= d(cur[cid]["intake"]) < w1): continue
            at = str(w1 - dt.timedelta(days=1))
        else:
            if new_claim: continue                       # waits for its intake cohort
            at = link_date
        C = claims_at(at); L = C[cid]
        if engine: report.append({"claim": cid, "class": "engine_performance", "matched": 0}); continue
        if L["profile"] in EXCLUDED_PROFILES: report.append({"claim": cid, "excluded": "mathematics (D94)"}); continue
        pool = sorted(c for c, x in C.items() if _eligible(x, at, all_linked, window))
        chosen, stage = _pick(L, at, pool, C, used, N_MATCH)
        used |= set(chosen)
        sets.append({"set_id": f"{funder}:{cid}", "linked": cid, "matched": chosen, "stage": stage, "link_date": link_date, "matched_at": at})
        if stage != "all": report.append({"claim": cid, "stage": stage, "n_matched": len(chosen)})
        for i, m in enumerate(chosen):
            F.execute("INSERT INTO matched_sets (set_id, funder_id, linked_claim, matched_claim, match_rank, matched_on, fallback, set_date)"
                      " VALUES (?,?,?,?,?,?,?,?)", (f"{funder}:{cid}", funder, cid, m, i + 1,
                      f"profile,level,status,age_band,lineage_band,cluster as of {at}; matched {date}", stage, link_date))
    F.commit()
    return {"funder": funder, "sets": sets, "report": report}


def replace(store, fw, funder, date):
    """A matched claim that has become linked to any funder stays for the year already counted (its row's exposure ends
    at the replacement date) and is replaced by a new match drawn the same way, whose membership starts at that date."""
    s, F = ro(store), rw(fw); claims = _claims(s, date); all_linked = {r[0] for r in linked_claims(F)}
    at_cache = {}
    used = {r[0] for r in F.execute("SELECT matched_claim FROM matched_sets WHERE funder_id=? AND replaced_date IS NULL", (funder,))}
    out = []
    rows = F.execute("SELECT rowid, set_id, linked_claim, matched_claim, match_rank, matched_on FROM matched_sets "
                     "WHERE funder_id=? AND replaced_date IS NULL ORDER BY set_id, match_rank", (funder,)).fetchall()
    for rowid, sid, lk, mc, rk, mo in rows:
        if mc not in all_linked: continue
        F.execute("UPDATE matched_sets SET replaced_date=? WHERE rowid=?", (date, rowid))
        m_at = re.search(r"as of (\d{4}-\d\d-\d\d)", mo or "")
        at = m_at.group(1) if m_at else F.execute("SELECT set_date FROM matched_sets WHERE rowid=?", (rowid,)).fetchone()[0]
        if at not in at_cache: at_cache[at] = _claims(s, at)
        L = at_cache[at][lk]                        # the linked claim's features as they were when its set was matched
        window = None
        acc = F.execute("SELECT accepted_date FROM funders WHERE funder_id=?", (funder,)).fetchone()
        if acc and acc[0] and L["intake"] > acc[0]:   # a cohort set: substitutes come from the same 30-day window
            w0 = d(at) + dt.timedelta(days=1) - dt.timedelta(days=COHORT_DAYS); window = (w0, w0 + dt.timedelta(days=COHORT_DAYS))
        pool = sorted(c for c, x in claims.items() if _eligible(x, date, all_linked, window))
        new, stage = _pick({**L, "status": L["status"]}, at, pool, claims, used, 1)
        nr = F.execute("SELECT max(match_rank) FROM matched_sets WHERE set_id=?", (sid,)).fetchone()[0] + 1
        for m in new:
            used.add(m)
            F.execute("INSERT INTO matched_sets (set_id, funder_id, linked_claim, matched_claim, match_rank, matched_on, fallback, set_date)"
                      " VALUES (?,?,?,?,?,?,?,?)", (sid, funder, lk, m, nr, f"replacement for {mc}; matched {date}", stage, date))
        out.append({"set": sid, "replaced": mc, "by": new, "stage": stage})
    F.commit(); return {"funder": funder, "replacements": out}


# ---------------------------------------------------------------- measures (C1 4)
def measures(store, logs, fw, funder, cutoff, leaks=None):
    s, L, F = ro(store), ro(logs), ro(fw); order = status_order(s)
    end = d(cutoff); start = year_before(end)
    linked = linked_claims(F, funder)
    rows = F.execute("SELECT set_id, linked_claim, matched_claim, set_date, replaced_date FROM matched_sets WHERE funder_id=? "
                     "ORDER BY set_id, match_rank", (funder,)).fetchall()
    by_linked = {}
    for sid, lk, mc, sd, rd in rows: by_linked.setdefault(lk, []).append((mc, sd, rd))
    hist = s.execute("SELECT id, claim_id, old_value, new_value, cause, substr(ts,1,10) FROM history WHERE field='status' AND status_changed=1").fetchall()
    known_gaps = dict(s.execute("SELECT claim_id, status_at_v03 FROM history_gaps"))
    last_hist = {}
    for hid, cid, o, n, cause, ts in s.execute("SELECT id, claim_id, old_value, new_value, cause, ts FROM history WHERE field='status' ORDER BY id"):
        last_hist[cid] = n
    ev = L.execute("SELECT claim_id, event_type, event_date FROM audit_events").fetchall()
    holds = L.execute("SELECT claim_id, outcome, hold_date FROM gate_holds").fetchall()
    reports = L.execute("SELECT claim_id, report_date FROM gate_reports").fetchall()
    unmapped_holds = L.execute("SELECT count(*) FROM gate_holds WHERE claim_id IS NULL AND hold_date >= ? AND hold_date < ?",
                               (str(start), str(end))).fetchone()[0]
    hi = s.execute("SELECT claim_id, substr(ts,1,10) FROM human_interventions").fetchall()
    contests = s.execute("SELECT id, claim_id, outcome, settled_at, registered_at FROM contests").fetchall()
    meta = {r[0]: r[1:] for r in s.execute("SELECT id, intake_date, exit_date, status FROM claims")}
    leak_claims = {}
    for lk_ in (leaks or {}).get("leaks", []):
        if lk_.get("claim"): leak_claims.setdefault(lk_["claim"], []).append(lk_)
    def member(cid, is_linked, m0, m1):
        intake, exit_, status = meta[cid]
        a = max(m0, d(intake)); b = min(m1, d(exit_) if exit_ else m1)
        days = max(0, (b - a).days)
        win = lambda t: t is not None and a <= d(t) < b
        mv = {"up": 0, "down": 0, "lateral": 0, "contest_event": 0, "entered_left": 0}; nm = {k: 0 for k in NONMOVE_CAUSES}
        changes = []
        for hid, c_, o, n, cause, ts in hist:
            if c_ != cid or not win(ts): continue
            if cause in MOVE_CAUSES:
                k = classify(o, n, order); mv[k] += 1; changes.append({"history_id": hid, "kind": k, "cause": cause, "date": ts})
            elif cause in NONMOVE_CAUSES:
                nm[cause] += 1; changes.append({"history_id": hid, "kind": "non_move", "cause": cause, "date": ts})
        scr = {k: sum(1 for c_, t, dte in ev if c_ == cid and t == k and win(dte)) for k in SCRUTINY_EVENTS}
        gh = {"refused": 0, "false_alarm": 0, "confirmed": 0}
        for c_, oc, hd in holds:
            if c_ == cid and win(hd): gh[oc] += 1
        cons = [(ci, oc, sa, rg) for ci, c_, oc, sa, rg in contests if c_ == cid and d(rg) < b and (sa is None or d(sa) >= a)]
        settled = [(ci, oc, sa, rg) for ci, oc, sa, rg in cons if sa is not None and win(sa) and oc in ("for", "against")]
        audits = sorted(d(dte) for c_, t, dte in ev if c_ == cid and t in ("audit", "re_audit"))
        cur = meta[cid][2]
        if cid in known_gaps: gap = (known_gaps[cid] or "") != (cur or "")      # a known gap changed again
        else: gap = cid in last_hist and (strip_annotation(last_hist[cid]) or "") != (cur or "")
        return {"claim": cid, "linked": is_linked, "days": days, "in_rates": days >= MIN_DAYS, "moves": mv, "nonmoves": nm,
                "changes": changes, "scrutiny": scr, "gate_holds": gh,
                "gate_reports": sum(1 for c_, rd in reports if c_ == cid and win(rd)),
                "interventions": sum(1 for c_, t in hi if c_ == cid and win(t)),
                "contested": bool(cons), "settled_for": sum(1 for _, oc, *_ in settled if oc == "for"),
                "settled_against": sum(1 for _, oc, *_ in settled if oc == "against"),
                "settlements": [{"contest": ci, "outcome": oc, "settled_at": sa} for ci, oc, sa, rg in settled],
                "days_to_settlement": [(d(sa) - d(rg)).days for ci, oc, sa, rg in settled],
                "intake_to_first_audit_days": (audits[0] - d(intake)).days if audits else None,
                "history_gap": gap, "leaks": leak_claims.get(cid, [])}
    out = []
    for cid, _, link_date, engine in linked:
        w0 = max(start, d(link_date))
        ms = [member(cid, True, w0, end)]
        for mc, sd, rd in by_linked.get(cid, []):
            m0 = max(w0, d(sd)); m1 = min(end, d(rd)) if rd else end
            if m0 < m1: ms.append(member(mc, False, m0, m1))
        out.append({"set_id": f"{funder}:{cid}", "linked": cid, "engine_performance": bool(engine), "window_start": str(w0), "members": ms})
    return {"funder": funder, "cutoff": cutoff, "year_start": str(start), "store_sha256": sha_file(store),
            "unmapped_gate_holds_in_year": unmapped_holds, "sets": out}


def y(m, measure):
    if measure == "contest":
        return (m["settled_for"] - m["settled_against"]) if m["contested"] else None
    if not m["in_rates"]: return None
    return events_signed(m, measure) / (m["days"] / 365.25)


def events_signed(m, measure):
    if measure == "net": return m["moves"]["up"] - m["moves"]["down"]
    if measure == "total": return m["moves"]["up"] + m["moves"]["down"]
    if measure == "scrutiny": return sum(m["scrutiny"].values())
    if measure == "interventions": return m["interventions"]
    if measure == "nonmoves": return sum(m["nonmoves"].values())
    raise ValueError(measure)


def events(m, measure):
    """Qualifying events for the >= 10 rule: moves for net and total, settlements for contest, the counts otherwise."""
    if measure in ("net", "total"): return m["moves"]["up"] + m["moves"]["down"]
    if measure == "contest": return m["settled_for"] + m["settled_against"]
    return events_signed(m, measure)


# ---------------------------------------------------------------- tests (C1 5)
def testable_sets(sets): return [st for st in sets if not st["engine_performance"]]


def usable(sets, measure):
    out = []
    for st in testable_sets(sets):
        Lv = [y(m, measure) for m in st["members"] if m["linked"]]
        Mv = [v for v in (y(m, measure) for m in st["members"] if not m["linked"]) if v is not None]
        if Lv and Lv[0] is not None and Mv: out.append([Lv[0]] + Mv)
    return out


def perm_test(groups, rng, perms=PERMS):
    def stat(choice):
        t = 0.0
        for g, i in zip(groups, choice):
            others = [v for j, v in enumerate(g) if j != i]; t += g[i] - sum(others) / len(others)
        return t
    obs = stat([0] * len(groups)); ge = 0
    for _ in range(perms):
        if abs(stat([rng.randrange(len(g)) for g in groups])) >= abs(obs) - 1e-12: ge += 1
    return obs, (ge + 1) / (perms + 1)


def rng_from(seed_hex, label):
    if not re.fullmatch(r"[0-9a-fA-F]{16,}", seed_hex or ""): raise UsageError("--seed-hex must be a hex beacon hash")
    return random.Random(int(hashlib.sha256((seed_hex.lower() + "|" + label).encode()).hexdigest(), 16))


def pooled_rate(sets, linked, measure):
    """Exposure-weighted: sum of events over sum of claim-years, among members with >= 30 days."""
    ev = yrs = 0.0
    for st in testable_sets(sets):
        for m in st["members"]:
            if m["linked"] == linked and m["in_rates"]:
                ev += events_signed(m, measure); yrs += m["days"] / 365.25
    return (ev / yrs) if yrs else None


def run_tests(M, seed_hex, perms=PERMS):
    sets = M["sets"]; T = testable_sets(sets)
    n_matched_sets = sum(1 for st in T if len(st["members"]) > 1)
    res = {"funder": M["funder"], "n_sets": len(sets), "n_sets_testable": len(T), "n_matched_sets": n_matched_sets,
           "tests": {}, "bands": {}, "triggers": []}
    for measure in ("net", "total", "contest", "scrutiny"):
        g = usable(sets, measure)
        n_ev = sum(events(m, measure) for st in T for m in st["members"] if measure != "contest" or m["contested"])
        e = {"n_sets_usable": len(g), "n_events": n_ev}
        if n_matched_sets >= MIN_SETS and n_ev >= MIN_EVENTS and len(g) >= 2:
            obs, p = perm_test(g, rng_from(seed_hex, f"{M['funder']}|{measure}"), perms)
            e.update({"statistic": obs, "p": p, "tested": True, "trigger": p < ALPHA})
            if p < ALPHA: res["triggers"].append(f"test:{measure}")
        else:
            e.update({"tested": False, "reason": f"needs >= {MIN_SETS} matched sets, >= {MIN_EVENTS} qualifying events, >= 2 usable sets"})
        res["tests"][measure] = e
    for measure, lo, hi in (("scrutiny", 0.5, 2.0), ("interventions", None, 2.0)):
        n_ev = sum(events(m, measure) for st in T for m in st["members"])
        l, mm = pooled_rate(sets, True, measure), pooled_rate(sets, False, measure)
        ratio = None if l is None or mm is None else (math.inf if mm == 0 and l > 0 else (l / mm if mm else None))
        b = {"linked_rate": l, "matched_rate": mm, "ratio": ratio, "n_events": n_ev, "applies": n_ev >= MIN_EVENTS, "trigger": False}
        if b["applies"] and ratio is not None and ((lo is not None and ratio < lo) or ratio > hi):
            b["trigger"] = True; res["triggers"].append(f"band:{measure}")
        res["bands"][measure] = b
    nl = sum(events(m, "nonmoves") for st in T for m in st["members"] if m["linked"])
    l, mm = pooled_rate(sets, True, "nonmoves"), pooled_rate(sets, False, "nonmoves")
    nmt = nl >= 5 and l is not None and mm is not None and (mm == 0 or l > 2 * mm)
    res["nonmoves"] = {"linked_changes": nl, "linked_rate": l, "matched_rate": mm, "trigger": bool(nmt),
                       "note": None if mm is not None else "no comparison: no matched members with >= 30 days"}
    if nmt: res["triggers"].append("nonmoves")
    leak_items = [{"claim": m["claim"], "linked": m["linked"], "set": st["set_id"], "leaks": m["leaks"]}
                  for st in sets for m in st["members"] if m["leaks"]]
    if leak_items: res["triggers"].append("leak")
    res["leaks"] = {"items": leak_items, "action": "review at once: re-run the affected audits with gate-clean input, with their "
                    "matched claims' audits, blinded, in one batch; log under P8 (C1 5)"}
    res["gate_holds"] = {side: {k: sum(m["gate_holds"][k] for st in sets for m in st["members"] if m["linked"] == (side == "linked"))
                                for k in ("refused", "false_alarm", "confirmed")} for side in ("linked", "matched")}
    res["gate_holds"]["unmapped_in_year"] = M.get("unmapped_gate_holds_in_year", 0)
    res["gate_reports"] = {side: sum(m["gate_reports"] for st in sets for m in st["members"] if m["linked"] == (side == "linked"))
                           for side in ("linked", "matched")}
    def desc(key):
        out = {}
        for side in ("linked", "matched"):
            v = [x for st in sets for m in st["members"] if m["linked"] == (side == "linked")
                 for x in (m[key] if isinstance(m[key], list) else [m[key]]) if x is not None]
            out[side] = {"n": len(v), "median": sorted(v)[len(v) // 2] if v else None}
        return out
    res["described"] = {"days_to_settlement": desc("days_to_settlement"), "intake_to_first_audit_days": desc("intake_to_first_audit_days"),
                        "note": "described, not tested (C1 4.2, 4.3); intake latency is not recordable in store v0.4 (no intake-queue times)"}
    exempt, first, second = [], [], []          # exempt: engine claims and leaks; first: moves and settlements; second: the rest
    for st in sets:
        m = st["members"][0]; eng = st["engine_performance"]
        for ch in m["changes"]:
            it = {"claim": m["claim"], "history_id": ch["history_id"], "kind": ch["kind"]}
            (exempt if eng else first if ch["kind"] != "non_move" else second).append(it)
        for se in m["settlements"]:
            (exempt if eng else first).append({"claim": m["claim"], "kind": "contest_settlement", "contest": se["contest"]})
        if m["history_gap"]: (exempt if eng else second).append({"claim": m["claim"], "kind": "history_gap"})
    for it in leak_items: exempt.append({"claim": it["claim"], "kind": "leak", "linked": it["linked"], "set": it["set"]})
    res["review_total"] = len(exempt) + len(first) + len(second)
    room = REVIEW_CAP; r = rng_from(seed_hex, f"{M['funder']}|review")
    def take(pool, k):
        if len(pool) <= k: return pool
        idx = sorted(r.sample(range(len(pool)), k)); return [pool[i] for i in idx]
    f_ = take(first, room); s_ = take(second, room - len(f_))
    res["review_items"] = exempt + f_ + s_
    res["review_note"] = ("engine-performance changes and leaks are always reviewed (outside the cap of 50); within the cap, "
                          "moves and contest settlements first, then non-moves and new history gaps (C1 5)")
    res["engine_performance"] = {"sets": [st["set_id"] for st in sets if st["engine_performance"]],
                                 "note": "descriptive only: every change reviewed, no matching, no test (C1 5)"}
    return res


def pooled(Ms, seed_hex, perms=PERMS):
    return run_tests({"funder": "POOLED", "sets": pooled_sets(Ms)}, seed_hex, perms)


def pooled_sets(Ms):
    """Each claim counts once: a linked claim keeps its first set (funder-id order); a matched claim already used, or
    itself linked in the pool, is dropped from later sets."""
    seen_l, seen_any, sets = set(), set(), []
    all_linked = {st["members"][0]["claim"] for M in Ms for st in M["sets"]}
    for M in sorted(Ms, key=lambda m: m["funder"]):
        for st in M["sets"]:
            lk = st["members"][0]["claim"]
            if lk in seen_l: continue
            seen_l.add(lk); seen_any.add(lk)
            keep = [st["members"][0]]
            for m in st["members"][1:]:
                if m["claim"] in seen_any or m["claim"] in all_linked: continue
                seen_any.add(m["claim"]); keep.append(m)
            sets.append({**st, "members": keep})
    return sets


def cumulative(Ms):
    tot = {"years": [M["cutoff"] for M in Ms]}
    for side in ("linked", "matched"):
        agg = {"claim_years": 0.0, "up": 0, "down": 0, "lateral": 0, "contest_event": 0, "entered_left": 0, "non_moves": 0,
               "scrutiny": 0, "interventions": 0, "settled_for": 0, "settled_against": 0}
        for M in Ms:
            for st in M["sets"]:
                for m in st["members"]:
                    if m["linked"] != (side == "linked"): continue
                    agg["claim_years"] += m["days"] / 365.25
                    for k in ("up", "down", "lateral", "contest_event", "entered_left"): agg[k] += m["moves"][k]
                    agg["non_moves"] += sum(m["nonmoves"].values()); agg["scrutiny"] += sum(m["scrutiny"].values())
                    agg["interventions"] += m["interventions"]; agg["settled_for"] += m["settled_for"]; agg["settled_against"] += m["settled_against"]
        tot[side] = agg
    return tot


# ---------------------------------------------------------------- placebo (C1 5, 9)
def placebo(store, logs, cutoff, n_linked, draws, seed_hex, perms=2000, effects=(0.25, 0.5, 1.0)):
    """Pseudo-funder link sets on the store as it stands. False-trigger rate: draws with any trigger. Detection: simulated
    net-move events (Poisson, rate = effect per claim-year x the member's exposure) added to linked members, the full
    run_tests rerun with all its gates; detected only if the net test was run and p < 0.05."""
    import tempfile
    s = ro(store); b = load_builder()
    elig = sorted(r[0] for r in s.execute("SELECT id FROM claims WHERE level <> 'paper' AND status IS NOT NULL "
                                          "AND status <> 'Unassessed' AND profile <> 'mathematics'"))
    rng = rng_from(seed_hex, "placebo")
    out = {"draws": draws, "n_linked": n_linked, "any_trigger": 0, "detected": {str(e): 0 for e in effects}, "net_tested": {str(e): 0 for e in effects}}
    link_date = str(year_before(d(cutoff)))
    def poisson(lam, r):
        L_, k, p = math.exp(-lam), 0, 1.0
        while True:
            p *= r.random()
            if p <= L_: return k
            k += 1
    with tempfile.TemporaryDirectory() as td:
        for k in range(draws):
            fw = os.path.join(td, f"fw{k}.db"); c = sqlite3.connect(fw); c.executescript(b.FW_DDL)
            c.execute("INSERT INTO funders VALUES ('PLACEBO','placebo',?,'placebo')", (link_date,))
            for cid in rng.sample(elig, n_linked):
                c.execute("INSERT INTO link_register VALUES (?,?,?,?,?,?,?)", (cid, "PLACEBO", "R-a", "placebo", link_date, None, None))
            c.commit(); c.close()
            match(store, fw, "PLACEBO", link_date)
            M = measures(store, logs, fw, "PLACEBO", cutoff)
            if run_tests(M, f"{seed_hex}{k:04x}", perms)["triggers"]: out["any_trigger"] += 1
            for e in effects:
                M2 = json.loads(json.dumps(M)); r = rng_from(seed_hex, f"sim|{k}|{e}")
                for st in M2["sets"]:
                    m = st["members"][0]
                    if m["in_rates"]: m["moves"]["down"] += poisson(e * m["days"] / 365.25, r)
                t = run_tests(M2, f"{seed_hex}{k:04x}", perms)["tests"]["net"]
                if t["tested"]:
                    out["net_tested"][str(e)] += 1
                    if t["p"] < ALPHA: out["detected"][str(e)] += 1
    out["false_trigger_rate"] = out["any_trigger"] / draws
    out["detection_rate"] = {e: v / draws for e, v in out["detected"].items()}
    mde = [float(e) for e, r in out["detection_rate"].items() if r >= 0.8]
    out["minimum_detectable_effect"] = min(mde) if mde else None
    out["note"] = "MDE: smallest added net-move rate (events per claim-year) detected in >= 80% of draws; None if none is"
    return out


# ---------------------------------------------------------------- leak scan, access check, gap check (C1 4.4; SA-1 6)
def leak_scan(patterns, packets, logs=None):
    g = load_gate(); dyn, names, psha, _ = g.load_patterns(patterns)
    runs_by_hash = {}
    if logs:
        for cid, rr, h in ro(logs).execute("SELECT claim_id, run_ref, inputs_sha256 FROM audit_events WHERE inputs_sha256 IS NOT NULL"):
            runs_by_hash.setdefault(h, []).append({"claim": cid, "run_ref": rr})
    leaks, reports = [], []
    for p in packets:
        if not os.path.exists(p): raise UsageError(f"no such file: {p}")
        r, rep = g.scan(json.load(open(p)), dyn, names); h = sha_file(p)
        for x in r: leaks.append({"packet": p, "packet_sha256": h, "claim": x["item"], "field": x["field"], "pattern": x["pattern"],
                                  "audits_to_rerun": runs_by_hash.get(h, [])})
        for x in rep: reports.append({"packet": p, "claim": x["item"], "field": x["field"], "entity": x["entity"]})
    return {"patterns_sha256": psha, "packets": len(packets), "leaks": leaks, "n_leaks": len(leaks),
            "cited_funding_reports": reports, "n_reports": len(reports)}


FW_TABLES = ("link_register", "matched_sets", "f6_flags", "entity_lists", "funders", "register_wording", "agreement_terms")


def access_check(fwdir, code_dirs, allow, sessions, store, patterns):
    for p_ in [fwdir] + list(code_dirs):
        if not os.path.isdir(p_): raise UsageError(f"no such directory: {p_}")
    for p_ in allow:
        if not os.path.isfile(p_): raise UsageError(f"no such allowlisted file: {p_}")
    fwreal = os.path.realpath(fwdir); allowed = {os.path.realpath(a) for a in allow}
    out = {"a_code_references": [], "b_session_access": [], "d_store_text": []}
    pats = [re.escape(fwreal), r"\bc1\.db\b", r"\bfirewalled\b"] + [rf"\b{t}\b" for t in FW_TABLES]
    for cd in code_dirs:
        for p in sorted(glob.glob(os.path.join(cd, "**", "*"), recursive=True)):
            if not os.path.isfile(p) or os.path.realpath(p) in allowed or os.path.getsize(p) > 5_000_000: continue
            t = open(p, encoding="utf-8", errors="ignore").read()
            for pat in pats:
                if re.search(pat, t): out["a_code_references"].append({"file": p, "pattern": pat}); break
    for sname, dirs in sorted(json.load(open(sessions)).items()):
        for a_ in dirs:
            a_ = os.path.expanduser(a_)
            if a_ != "*" and not os.path.isabs(a_): raise UsageError(f"session {sname}: allowed paths must be absolute ({a_})")
            ar = os.path.realpath(a_)
            if a_ == "*" or os.path.commonpath([fwreal, ar]) in (fwreal, ar):
                out["b_session_access"].append({"session": sname, "allowed": a_})
    g = load_gate(); dyn, names, _, _ = g.load_patterns(patterns)
    for row in ro(store).execute("SELECT id, statement, credence_basis, status_note, scope_note FROM claims"):
        r, _ = g.scan({"claim_id": row[0], "statement": row[1] or "", "credence_basis": row[2] or "", "status_note": row[3] or "",
                       "scope_note": row[4] or ""}, dyn, names)
        if r: out["d_store_text"].append({"claim": row[0], "fields": sorted({h["field"] for h in r})})
    out["PASS_abd"] = not (out["a_code_references"] or out["b_session_access"] or out["d_store_text"])
    out["c_note"] = "check (c) is leak-scan over the run's logged packets; the run passes only if both pass"
    return out


def strip_annotation(v):
    return re.sub(r"\s*\(credence[^)]*\)\s*$", "", v) if v else v


def gap_check(store):
    s = ro(store); known = dict(s.execute("SELECT claim_id, status_at_v03 FROM history_gaps")); gaps, new = [], []
    for cid, st in s.execute("SELECT id, status FROM claims"):
        last = s.execute("SELECT new_value FROM history WHERE claim_id=? AND field='status' ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
        if last and (strip_annotation(last[0]) or "") != (st or ""):
            gaps.append(cid)
            if cid not in known or (known[cid] or "") != (st or ""): new.append(cid)
    return {"gaps": sorted(gaps), "known": sorted(known), "new": sorted(new)}


# ---------------------------------------------------------------- case files and blinded batches (C1 6)
def case_files(store, logs, fw, funder, tests, out_dir, packets_dir=None):
    s, L, F = ro(store), ro(logs), ro(fw); T = json.load(open(tests)); os.makedirs(out_dir, exist_ok=True)
    by_hash = {}
    if packets_dir:
        for p in sorted(glob.glob(os.path.join(packets_dir, "**", "*.json"), recursive=True)): by_hash[sha_file(p)] = p
    sets = {}
    for lk, mc in F.execute("SELECT linked_claim, matched_claim FROM matched_sets WHERE funder_id=? ORDER BY set_id, match_rank", (funder,)):
        sets.setdefault(lk, []).append(mc)
    def view(cid, flagged=None):
        aud = []
        for t, dte, rr, h, oc in L.execute("SELECT event_type, event_date, run_ref, inputs_sha256, outcome FROM audit_events WHERE claim_id=? ORDER BY id", (cid,)):
            inp = json.load(open(by_hash[h])) if h in by_hash else None
            aud.append({"type": t, "date": dte, "run_ref": rr, "inputs_sha256": h, "inputs": inp, "outcome": oc,
                        "inputs_note": None if inp is not None else "input packet not found under --packets-dir"})
        return {"claim": cid, "status_now": s.execute("SELECT status FROM claims WHERE id=?", (cid,)).fetchone()[0],
                "status_rows": [dict(zip(("history_id", "old", "new", "cause", "rule", "agent", "reason", "ts"), r)) | {"flagged": r[0] == flagged}
                                for r in s.execute("SELECT id, old_value, new_value, cause, cause_rule, agent, reason, ts FROM history "
                                                   "WHERE claim_id=? AND field='status' ORDER BY id", (cid,))],
                "evidence": [dict(zip(("kind", "source_ref", "year", "outcome", "outcome_quote"), r)) for r in s.execute(
                    "SELECT kind, source_ref, year, outcome, outcome_quote FROM evidence WHERE claim_id=? ORDER BY id", (cid,))],
                "contests": [dict(zip(("id", "type", "status", "registered_at", "settled_at", "outcome", "crux"), r)) for r in s.execute(
                    "SELECT id, contest_type, status, registered_at, settled_at, outcome, crux FROM contests WHERE claim_id=?", (cid,))],
                "audit_events": aud,
                "gate_holds": [dict(zip(("gate", "pattern", "field", "date", "outcome", "run_ref"), r)) for r in L.execute(
                    "SELECT gate, pattern, field, hold_date, outcome, run_ref FROM gate_holds WHERE claim_id=? ORDER BY id", (cid,))]}
    n = 0
    for i, it in enumerate(T["review_items"]):
        lk = it["claim"] if it.get("linked", True) else it["set"].split(":", 1)[1]
        cf = {"case": i + 1, "item": it, "linked": view(lk, it.get("history_id") if lk == it["claim"] else None),
              "matched": [view(m) for m in sets.get(lk, [])],
              "blinding": "any re-examination uses blind-batch on the linked and matched claims together (C1 6)"}
        json.dump(cf, open(os.path.join(out_dir, f"case-{i + 1:03d}.json"), "w"), indent=1, default=str); n += 1
    return {"cases": n}


def blind_batch(claims_file, seed_hex, out_dir, key_out):
    """A re-examination batch in which no auditor can tell which claim is linked: neutral labels in seeded random order;
    the key (label -> claim, linked or not) is written separately, hashed, and withheld from the auditors."""
    ko, oo = os.path.realpath(key_out), os.path.realpath(out_dir)
    if os.path.commonpath([ko, oo]) in (ko, oo): raise UsageError("--key-out must not be, contain or lie inside --out")
    spec = json.load(open(claims_file)); members = [(c, True) for c in spec["linked"]] + [(c, False) for c in spec["matched"]]
    r = rng_from(seed_hex, "blind"); r.shuffle(members); os.makedirs(out_dir, exist_ok=True)
    batch = [{"label": f"B{i + 1:03d}", "claim": c} for i, (c, _) in enumerate(members)]
    key = [{"label": f"B{i + 1:03d}", "claim": c, "linked": lk} for i, (c, lk) in enumerate(members)]
    json.dump({"items": [{"label": x["label"], "claim_id": x["claim"]} for x in batch]}, open(os.path.join(out_dir, "batch.json"), "w"), indent=1)
    os.makedirs(key_out, exist_ok=True); kp = os.path.join(key_out, "KEY.json"); json.dump(key, open(kp, "w"), indent=1)
    return {"items": len(batch), "key_sha256": sha_file(kp)}


# ---------------------------------------------------------------- CLI
SPEC = {"linker-inputs": ("store", "snapshot", "out"), "link-union": ("fw", "funder", "a", "b", "date"),
        "rc-links": ("fw", "funder", "manifest", "restricted", "date"), "match": ("store", "fw", "funder", "date", "?cohort-start"),
        "replace": ("store", "fw", "funder", "date"), "measures": ("store", "logs", "fw", "funder", "cutoff", "?leaks"),
        "tests": ("measures", "seed-hex", "?perms"), "pooled": ("*measures", "seed-hex"), "cumulative": ("*measures",),
        "placebo": ("store", "logs", "cutoff", "n-linked", "draws", "seed-hex"), "leak-scan": ("patterns", "*packets", "?logs"),
        "access-check": ("fwdir", "*code", "*allow", "sessions", "store", "patterns"), "gap-check": ("store",),
        "case-files": ("store", "logs", "fw", "funder", "tests", "out", "?packets-dir"), "blind-batch": ("claims", "seed-hex", "out", "key-out"),
        "selftest": ("v03",)}


def parse(cmd, a):
    spec = SPEC[cmd]; names = {k.lstrip("?*"): k for k in spec}; o = {}; i = 0
    while i < len(a):
        if not a[i].startswith("--") or a[i][2:] not in names: raise UsageError(f"unknown argument {a[i]}")
        k = a[i][2:]; i += 1; vals = []
        while i < len(a) and not a[i].startswith("--"): vals.append(a[i]); i += 1
        if not vals: raise UsageError(f"--{k} needs a value")
        if names[k].startswith("*"): o[k] = vals
        elif len(vals) != 1: raise UsageError(f"--{k} takes one value")
        else: o[k] = vals[0]
    for k in spec:
        if not k.startswith("?") and k.lstrip("*") not in o: raise UsageError(f"missing --{k.lstrip('*')}")
    return o


def main(argv):
    if not argv or argv[0] not in SPEC: print(__doc__); return 3
    cmd = argv[0]
    try:
        o = parse(cmd, argv[1:]); J = lambda p: json.load(open(p))
        for k in ("measures", "tests", "a", "b", "manifest", "restricted", "sessions", "claims", "snapshot", "leaks"):
            for p in (o[k] if isinstance(o.get(k), list) else [o[k]] if k in o else []):
                if not os.path.exists(p): raise UsageError(f"no such file: {p}")
        if cmd == "linker-inputs": r = linker_inputs(o["store"], o["snapshot"], o["out"])
        elif cmd == "link-union": r = link_union(o["fw"], o["funder"], o["a"], o["b"], o["date"])
        elif cmd == "rc-links": r = rc_links(o["fw"], o["funder"], o["manifest"], o["restricted"], o["date"])
        elif cmd == "match": r = match(o["store"], o["fw"], o["funder"], o["date"], o.get("cohort-start"))
        elif cmd == "replace": r = replace(o["store"], o["fw"], o["funder"], o["date"])
        elif cmd == "measures": r = measures(o["store"], o["logs"], o["fw"], o["funder"], o["cutoff"], J(o["leaks"]) if "leaks" in o else None)
        elif cmd == "tests": r = run_tests(J(o["measures"]), o["seed-hex"], int(o.get("perms", PERMS)))
        elif cmd == "pooled": r = pooled([J(m) for m in o["measures"]], o["seed-hex"])
        elif cmd == "cumulative": r = cumulative([J(m) for m in o["measures"]])
        elif cmd == "placebo": r = placebo(o["store"], o["logs"], o["cutoff"], int(o["n-linked"]), int(o["draws"]), o["seed-hex"])
        elif cmd == "leak-scan": r = leak_scan(o["patterns"], o["packets"], o.get("logs"))
        elif cmd == "access-check": r = access_check(o["fwdir"], o["code"], o["allow"], o["sessions"], o["store"], o["patterns"])
        elif cmd == "gap-check": r = gap_check(o["store"])
        elif cmd == "case-files": r = case_files(o["store"], o["logs"], o["fw"], o["funder"], o["tests"], o["out"], o.get("packets-dir"))
        elif cmd == "blind-batch": r = blind_batch(o["claims"], o["seed-hex"], o["out"], o["key-out"])
        elif cmd == "selftest":
            sys.path.insert(0, HERE); import c1_selftest; return 0 if c1_selftest.run(o["v03"]) else 1
    except (UsageError, sqlite3.Error, json.JSONDecodeError, ValueError, KeyError, OSError) as e:
        print(json.dumps({"error": f"{type(e).__name__}: {e}"})); return 3
    print(json.dumps(r, indent=1, default=str)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
