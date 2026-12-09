#!/usr/bin/env python3
"""CR-1 (D159): the status a concept displays once a contest is ruled. Version 1.11, 2026-12-08, Architect. DRAFT
until its own D-row (CR-1 §3: the implementation is a separate logged change).
v1.1 = v1.0 plus the fresh check records-audit/cr1-imp-check.md (I-1 to I-17).
v1.2 = v1.1 plus the re-check records-audit/cr1-imp-recheck.md (J-1 to J-18).
v1.3 = v1.2 plus the second re-check records-audit/cr1-imp-recheck2.md (K-1 to K-13) and the lead's answers of
       2026-12-08 08:47 PT (K-1 refuse and report; K-2 build in order; K-10 D31 per R2; K-11 same limits).
v1.4 = v1.3 plus the third re-check records-audit/cr1-imp-recheck3.md (L-1 to L-10) and the lead's answers of
       2026-12-08 (L-1 recorded order; L-2 one kind only).
v1.5 = v1.4 plus the fourth re-check records-audit/cr1-imp-recheck4.md (M-1 to M-7) and the lead's answers of
       2026-12-08 (M-1 one shared chain; M-2 fix the order when first used).
v1.6 = v1.5 plus the fifth re-check records-audit/cr1-imp-recheck5.md (N-1 to N-5) and the lead's answers of
       2026-12-08 (N-1 R3 = corrections only; N-2 judge against the pre-run state; N-3 refuse such fills).
v1.7 = v1.6 plus the sixth re-check records-audit/cr1-imp-recheck6.md (P-1 to P-5).
v1.8 = v1.7 plus the seventh re-check records-audit/cr1-imp-recheck7.md (Q-1 to Q-5).
v1.9 = v1.8 plus the eighth re-check records-audit/cr1-imp-recheck8.md (R-1 to R-3) and the lead's answer of
       2026-12-08 (R-1 narrow fix).
v1.10 = v1.9 plus the ninth re-check records-audit/cr1-imp-recheck9.md (S-1 to S-3).
v1.11 = v1.10 plus the tenth re-check records-audit/cr1-imp-recheck10.md (ACCEPT WITH NITS; T-1, T-2).

Pure functions; no store access here (cr1_apply.py does that). The ruling rule is the sealed Machinery's
(`phase3/ruling_engine.py`, loaded by path and pinned by hash); CR-1 writes no ruling and no contest field.

  ruled_status(d31, contests, build_date) -> {"displayed", "basis", "rule", "d31", "rulings": [...], "lines": [...],
                                              "open_empirical": [...]}
  history_cause(prev, new) -> (cause, rule) for a displayed-status change, or None (a D31 change: D31's own cause)

A contest is {"record": <contest record>, "runs": {run_id: RUN}, "columns": {"status","settled_at","outcome"} (store
columns, optional), "split_into": [claim ids] (definitional, from the store; optional)} where RUN is
  {"kind": "deciding" | "deciding_corrected" | "r4_check", "for_run" (corrected and r4_check: the deciding run they
   check), "date", "seq" (store order), "trigger": "judge" | "watch" | "route_a", "route_a_ref", "route_a_result"
   ("corrected" | "unresolved" | "no_change"), "codings": <ruling_engine codings>, "deciding_studies": [lineage ids]
   (deciding runs), "pooled_new_majority": {item_id: "yes"|"no"|"unknown"} (r4_check, R4)}.

Readings logged with this change (CR-1-IMP §3), binding on the future Machinery procedure and the R4 watch:
  * a `rulings` entry is {"stage": "provisional"|"final", "ruling", "date": "YYYY-MM-DD", "run": <contest_runs id>};
    the final entry names the same run as its provisional entry (the deciding run). A non-empty `rulings` without
    these keys is refused.
  * R4's check base = the deciding run's items (as validly corrected) plus every item of every applied r4_check run,
    each at its latest coding. A `watch` run may code new items, and may fill in a field of an item already in the
    base only from "unknown" to "yes" or "no" (new information, such as a pending study's result); it never changes
    a "yes" or "no", nor an item's lineage. A re-coding of a "yes" or "no" is a route A correction, applied only when
    its result is "corrected". A watch run whose application would end supersession is refused and reported (K-1:
    the sealed engine counts overlapping lineages once, so new items can reduce a count). So supersession lifts only
    through a correction (J-6, K-1).
  * Corrections build in order: each route A correction (of the deciding run, or of an item in the R4 base) is
    checked against the coding current before it, may change a field only from "yes" to "no" or "unknown", and may
    never change an item's lineage, `independent_of` or criteria (K-2, K-11). A route A r4_check run re-codes only
    items already in the base; new items come from watch runs.
  * All runs checking one deciding run (corrections and watch runs alike) are replayed as ONE chain (M-1), in a
    fixed order: by the build at which each first counted (`seen`, logged in the store), then by recorded order
    (`seq`); the run date decides only whether a run counts yet at a build (L-1, M-2, the lead's answers). Each
    correction is checked against the coding as it then stands, including watch fills. R3 runs the ruling rule on
    the deciding run's coding with only the corrections' own changes (N-1, the lead's answer: R3 = corrections only);
    R4 on the whole chain's coding. A watch run's items are refused one by one for the item rules (M-1); its
    run-level problems (shape, trigger) refuse the run.
  * A watch run may also add a coding for a criterion an item was not coded on before (new information), but never
    on an item whose own lineage is a deciding study, nor a new item with such a lineage (N-1, P-4): such information
    changes neither R3 (corrections only) nor R4 (deciding studies excluded), so it is not applied and is reported.
    A correction that codes any deciding-run item with information the chain does not hold (an "unknown" the chain
    keeps, a field or criterion the chain lacks) keeps the chain's coding for those fields, and its real changes apply
    (P-1, Q-2). A field a dispute set to "unknown" is kept "unknown" when a correction codes it "no" (R-1, the lead's
    answer: the dispute stands either way); a correction that codes it "yes" would undo the dispute and is refused
    whole (Q-1, K-2). An applied correction with kept fields is listed once in `refused_runs`, marked `partial`. A route
    A r4_check run's items follow the same keep-and-report rule (S-1, K-11), each kept item listed as `partial`; so
    does their pooled_new_majority (T-1): moving it from "yes" is a ground, raising it to "yes" refuses the item, a
    change between "no" and "unknown" keeps the chain's value, and a first entry other than "yes" is recorded (L-4). In a route A r4_check run, a disputed field coded "yes" refuses that item
    only, not the run (T-2). A watch run never changes a field a dispute set to "unknown"; it stays "unknown", since
    no dispute can set it back (N-3, P-3). New information on a ruling-side deciding item counts nowhere (P-3).
  * K-1 is judged against the state before the watch run (N-2, the lead's answer), so the order of a run's items
    never matters. Only items that can lower an opposite-side count are candidates (a re-coding that sets a base
    item's field to "no", or an opposite-side item whose lineages overlap another's, P-2, Q-3): those whose addition
    alone would end supersession are refused; if the run's other items together would still end it, the remaining
    candidates are refused too.
  * A route A correction of one of the deciding run's own items must be a `deciding_corrected` run; a route A
    r4_check run that re-codes one is refused (L-2, the lead's answer). Route A may not raise pooled_new_majority to
    "yes", and a watch run that codes an item pooling a deciding study on an opposite-side criterion must record its
    pooled_new_majority (L-4, M-3).
  * The K-1 refusal is judged on supersession as a whole: while R3 holds, a watch run cannot end supersession (L-5).
    Refusals by item carry `item_id` in `refused_runs`.
  * A definitional contest that is dissolved (or whose split is recorded) keeps the D31 status shown (CR-1 R2, K-10).
  * The R5 cause of a displayed change (L-3): when the concept shows D31 both before and after (basis R2 both
    times), the change is D31's own and keeps D31's cause. Otherwise it is the cause of the ruling-state change
    behind it, over every contest, counting only changes of state (counting <-> superseded), not of reasons: a new
    final ruling, a new open contest or a dissolution -> contest; superseded with R3 (or lifted from R3) ->
    correction; superseded by R4 alone -> evidence; lifted from R4 alone -> correction (K-3). When several apply,
    contest wins over correction, and correction over evidence; the cause rule names the contests of the winning
    cause only.
  * A run that breaks these rules is not applied and is listed in `refused_runs`; it never stops the build (J-7).
  * `appeals` entries are {"date", "result": "successful" | "unsuccessful", ...}; a final ruling with a successful
    appeal recorded, or with another ruling between it and its provisional ruling, is refused (J-13).
  * `pooled_new_majority` is "yes" only when strictly more than half of the pooled analyzed N is new (CR-1 R4 "most").
"""
import copy
import datetime
import hashlib
import importlib.util
import os
import sys

VERSION = "1.11"
_RE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ruling_engine.py")
RULING_ENGINE_SHA256 = "dc02d1c6dc518f7add1b0d1d384db1c7d688462548c720ca783e4178150233fa"   # Machinery v1.5 (I-14)
_spec = importlib.util.spec_from_file_location("ruling_engine_sealed", _RE)
RE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RE)

OPEN = ("open", "dormant", "provisionally_settled")
SIDE = {"settled_for": "for", "settled_against": "against",
        "provisionally_settled_for": "for", "provisionally_settled_against": "against"}
DISPLAY = {"for": "Supported", "against": "Disfavored"}
OPP = {"for": "against", "against": "for"}
ENTRY_KEYS = ("stage", "ruling", "date", "run")


def engine_sha():
    return hashlib.sha256(open(_RE, "rb").read()).hexdigest()


def check_engine():
    if engine_sha() != RULING_ENGINE_SHA256:
        raise SystemExit("ruling engine does not match its pinned hash (Machinery v1.5)")


def _plus(d, days):
    return (datetime.date.fromisoformat(d) + datetime.timedelta(days=days)).isoformat()


def _rulings(rec, build_date):
    """The record's rulings up to the build date, format checked (I-11, I-10)."""
    out = []
    for r in rec.get("rulings") or []:
        if not all(r.get(k) for k in ENTRY_KEYS) or r["stage"] not in ("provisional", "final"):
            raise ValueError(f"{rec['contest_id']}: a rulings entry lacks stage/ruling/date/run (CR-1-IMP §3)")
        datetime.date.fromisoformat(r["date"])
        if r["date"] <= build_date:
            out.append(r)
    return out


def _final(rec, rulings):
    f = [r for r in rulings if r["stage"] == "final" and r["ruling"] in ("settled_for", "settled_against")]
    if len(f) > 1:
        raise ValueError(f"{rec['contest_id']}: more than one final settlement (a contest is settled at most once)")
    return f[0] if f else None


def _check_final(rec, final, rulings, cols):
    """I-10: a final ruling only 90+ days after its provisional, on the same run, in a settled record whose store
    columns agree."""
    side = SIDE[final["ruling"]]
    prov = [r for r in rulings if r["stage"] == "provisional" and SIDE.get(r["ruling"]) == side and r["date"] <= final["date"]]
    if not prov:
        raise ValueError(f"{rec['contest_id']}: final ruling without its provisional ruling")
    p = prov[-1]
    between = [r for r in rulings if r is not p and r is not final and p["date"] <= r["date"] <= final["date"]]
    if between:
        raise ValueError(f"{rec['contest_id']}: another ruling lies between the provisional and the final ruling")
    for ap in rec.get("appeals") or []:
        if not ap.get("date") or ap.get("result") not in ("successful", "unsuccessful"):
            raise ValueError(f"{rec['contest_id']}: an appeals entry lacks date/result (CR-1-IMP §3)")
        if ap["result"] == "successful" and p["date"] <= ap["date"] <= final["date"]:
            raise ValueError(f"{rec['contest_id']}: a final ruling after a successful appeal")
    if final["run"] != p["run"]:
        raise ValueError(f"{rec['contest_id']}: the final ruling names a different run from its provisional ruling")
    if final["date"] < _plus(p["date"], rec["rebuttal_window_days"]):
        raise ValueError(f"{rec['contest_id']}: final ruling before the {rec['rebuttal_window_days']}-day window ends")
    if rec.get("status") != "settled":
        raise ValueError(f"{rec['contest_id']}: a final settlement in a record whose status is {rec.get('status')!r}")
    if cols is not None and (cols.get("status") != "settled" or cols.get("settled_at") != final["date"]
                             or cols.get("outcome") != side):
        raise ValueError(f"{rec['contest_id']}: the store's contest columns disagree with the record (SA-1 §4)")
    return p


VALUES3 = ("yes", "no", "unknown")


def _shape(r):
    """K-8, L-7: why a run's stored shape is unusable, or None."""
    c = r.get("codings")
    if not isinstance(c, dict) or not isinstance(c.get("items"), list) or not c["items"] and r.get("kind") != "r4_check":
        return "codings must be {'items': [...]}" + ("" if r.get("kind") == "r4_check" else ", not empty")
    seen = set()
    for it in c["items"]:
        if not isinstance(it, dict) or not isinstance(it.get("item_id"), str) or not it["item_id"]:
            return "an item lacks item_id"
        if it["item_id"] in seen:
            return f"item {it['item_id']} coded twice in one run"
        seen.add(it["item_id"])
        if it.get("lineage") is not None and not isinstance(it["lineage"], str):
            return f"item {it['item_id']}: lineage must be a string"
        cod = it.get("codings")
        if not isinstance(cod, dict) or not cod or not all(isinstance(v, dict) for v in cod.values()):
            return f"item {it['item_id']}: codings must be a non-empty dict of criterion codings"
        for k, v in cod.items():
            io = v.get("independent_of")
            if io is not None and not (isinstance(io, list) and all(isinstance(x, str) for x in io)):
                return f"item {it['item_id']}/{k}: independent_of must be a list of lineage ids"
            for f, x in v.items():
                if f != "independent_of" and x not in VALUES3:
                    return f"item {it['item_id']}/{k}/{f}: a coded field must be yes, no or unknown"
    pnm = r.get("pooled_new_majority") or {}
    if not isinstance(pnm, dict) or not all(isinstance(k, str) and v in VALUES3 for k, v in pnm.items()):
        return "pooled_new_majority must map item ids to yes, no or unknown"
    if r.get("kind") == "r4_check" and not c["items"] and not pnm:
        return "an r4_check run with no items"
    return None


def _correction_error(cur, new):
    """K-2, K-11: a route A change of one item, against the coding current before it; None if allowed."""
    iid = new["item_id"]
    if new.get("lineage") != cur.get("lineage"):
        return f"{iid}: a correction may not change lineage"
    oc, nc = cur.get("codings") or {}, new.get("codings") or {}
    if set(oc) != set(nc):
        return f"{iid}: a correction codes the same criteria"
    for k in oc:
        o, n = oc[k], nc[k]
        if set(o.get("independent_of") or []) != set(n.get("independent_of") or []):
            return f"{iid}/{k}: a correction may not change independent_of"
        for f in (set(o) | set(n)) - {"independent_of"}:
            if n.get(f) != o.get(f) and not (o.get(f) == "yes" and n.get(f) in ("no", "unknown")):
                return f"{iid}/{k}/{f}: only yes -> no/unknown is a route A ground"
    return None


def deciding_lineages(rec, codings, side):
    """CR-1 Terms: the studies that met a criterion on the winning side in the deciding run (derived, I-3)."""
    out = set()
    for c in rec["settlement_criteria"]:
        if c["outcome"] != side:
            continue
        for it in codings.get("items", []):
            cod = (it.get("codings") or {}).get(c["id"])
            if cod and RE.item_meets(cod, c.get("design"), bool(c.get("required_features"))):
                out.add(it.get("lineage") or it["item_id"])
    return out


def valid_correction(cur, corr):
    """R3 (I-4, K-2): a route A correction of exactly the deciding run's items, checked against the coding current
    before it (`cur`: the last applied correction, or the deciding run); only yes -> no/unknown; 'unresolved' and
    'no_change' do not count. Raises ValueError when the run must be refused."""
    if corr.get("trigger") != "route_a" or not corr.get("route_a_ref"):
        raise ValueError("a corrected run must come from a route A dispute")
    why = _shape(corr)
    if why:
        raise ValueError(why)
    if corr.get("route_a_result") != "corrected":
        return False
    old = {i["item_id"]: i for i in cur["codings"]["items"]}
    new = {i["item_id"]: i for i in corr["codings"]["items"]}
    if set(old) != set(new):
        raise ValueError("a corrected run codes exactly the deciding run's items (R3)")
    for iid, it in new.items():
        e = _correction_error(old[iid], it)
        if e:
            raise ValueError(e + " (R3)")
    return True


def _watch_ok(old, new):
    """J-6: a watch run may fill a field only from 'unknown' to 'yes'/'no'; never change lineage or a yes/no."""
    if new.get("lineage") != old.get("lineage"):
        return False
    oc, nc = old.get("codings") or {}, new.get("codings") or {}
    for k in set(oc) | set(nc):
        o, n = oc.get(k), nc.get(k)
        if o is None:
            continue                                  # a criterion not coded before: new information
        if n is None:
            return False
        for f in set(o) | set(n):
            if f == "independent_of":
                if set(o.get(f) or []) != set(n.get(f) or []):
                    return False
            elif o.get(f) != n.get(f) and not (o.get(f) == "unknown" and n.get(f) in ("yes", "no")):
                return False
    return True


def _item_refusal(r, it, items, pnm, ditems, dl, opp_crits):
    """Why one item of an r4_check run cannot be applied over the chain so far, or None (J-4, J-6, K-11, L-2, L-4,
    M-3). Refusal is per item (M-1): the run's other items still count."""
    iid = it["item_id"]
    rp = r.get("pooled_new_majority") or {}
    if r["trigger"] == "route_a":
        if iid in ditems:
            return "a deciding-run item: record its correction as a deciding_corrected run (L-2)"
        if iid not in items:
            return "not in the base (new items come from watch runs)"
        e = _correction_error(items[iid], it)
        if e:
            return e
        if iid in rp and rp[iid] != pnm.get(iid) and not (pnm.get(iid) == "yes" and rp[iid] in ("no", "unknown")) \
                and not (pnm.get(iid) is None and rp[iid] != "yes"):
            return "only yes -> no/unknown is a route A ground (pooled_new_majority, L-4)"
        return None
    if iid in items and not _watch_ok(items[iid], it):
        return "a watch run re-codes it beyond 'unknown' -> yes/no; that is a route A correction"
    if iid in pnm and iid in rp and pnm[iid] != rp[iid] and pnm[iid] != "unknown":
        return "a watch run changes its pooled_new_majority"
    pools = set()
    for k, cod in it["codings"].items():
        if k in opp_crits:
            pools |= set(cod.get("independent_of") or [])
    if pools & set(dl) and iid not in rp and iid not in pnm:
        return "it pools a deciding study on an opposite-side criterion: its pooled_new_majority must be recorded (L-4, M-3)"
    return None


def _run_refusal(r):
    """Run-level reasons (shape, route A result, trigger) why an r4_check run is not applied at all (J-3, K-8)."""
    why = _shape(r)
    if why:
        return why
    rp = r.get("pooled_new_majority") or {}
    if set(rp) - {it["item_id"] for it in r["codings"]["items"]}:
        return "sets pooled_new_majority for an item it does not code"
    if r.get("trigger") == "route_a":
        if not r.get("route_a_ref"):
            return "a route A run without its dispute reference"
        if r.get("route_a_result") != "corrected":
            return f"route A result {r.get('route_a_result')!r}: not applied (only 'corrected' counts)"
    elif r.get("trigger") != "watch":
        return f"unknown trigger {r.get('trigger')!r}"
    return None


def r4_holds(rec, base, dl, pnm, side):
    out = {c["id"]: c["outcome"] for c in rec["settlement_criteria"]}
    return any(out[k] == OPP[side] for k in RE.rule(rec, check_base(base, dl, pnm))["satisfied"])


def check_base(codings, dl, pooled_new_majority):
    """R4: every item except the deciding studies. An item whose own lineage is a deciding study never counts; an
    item that pools one (independent_of) counts only if the Judge coded pooled_new_majority 'yes' (I-3)."""
    keep = []
    for it in codings.get("items", []):
        own = it.get("lineage") or it["item_id"]
        if own in dl:
            continue
        lins = set()
        for cod in (it.get("codings") or {}).values():
            lins |= set(cod.get("independent_of") or [])
        if lins & dl and pooled_new_majority.get(it["item_id"]) != "yes":
            continue
        keep.append(it)
    return {"items": keep}


def _order(runs, drid, build_date):
    """L-1, M-2: the runs checking one deciding run, as of the build date, in a fixed order: by the build at which each
    first counted (`seen`, from the store; a run not yet seen counts at this build), then by recorded order."""
    rs = [r for r in runs.values() if r.get("kind") in ("deciding_corrected", "r4_check") and r.get("for_run") == drid
          and r["date"] <= build_date]
    return sorted(rs, key=lambda r: (r.get("seen") if r.get("seen") is not None else float("inf"), r.get("seq", 0)))


def replay(rec, drun, chain, dl, side):
    """M-1: one chain over every correction and watch run of a deciding run, in order. Each correction is checked
    against the coding as it then stands (K-2), including watch fills. R3 runs on the deciding run's coding with the
    corrections' changes only (N-1); R4 on the whole chain. A watch run is judged against the state before the run, so
    the order of its items never matters (N-2): among the items that can lower an opposite-side count (P-2, Q-3),
    those whose addition alone would end supersession are refused, and if the run's other items together would still
    end it, the remaining candidates are refused too (K-1). A route A correction's fields the chain does not hold keep
    the chain's coding, including a disputed "unknown" coded "no"; a disputed field coded "yes" refuses the correction
    (P-1, Q-1, Q-2, R-1, S-1). Returns (items, pnm, refused, flags) where
    flags[k] = (R3 holds, R4 holds) after k runs."""
    ditems = [it["item_id"] for it in drun["codings"]["items"]]
    opp = {c["id"] for c in rec["settlement_criteria"] if c["outcome"] == OPP[side]}
    items = {it["item_id"]: it for it in drun["codings"]["items"]}
    corr = {it["item_id"]: copy.deepcopy(it) for it in drun["codings"]["items"]}   # N-1: R3's coding
    disputed = set()                                     # N-3: (item, criterion, field) a dispute set to 'unknown'
    pnm, refused = {}, []

    def r3():
        r = RE.rule(rec, {"items": [corr[i] for i in ditems]})["ruling"]
        return SIDE.get(r) != side or r == "remains_contested_conflict"

    def r4(its=None, pn=None):
        return r4_holds(rec, {"items": list((its if its is not None else items).values())}, dl,
                        pn if pn is not None else pnm, side)

    def note_disputed(old, new):
        for k, cod in (new.get("codings") or {}).items():
            o = ((old or {}).get("codings") or {}).get(k) or {}
            for f, v in cod.items():
                if f != "independent_of" and v == "unknown" and o.get(f) == "yes":
                    disputed.add((new["item_id"], k, f))

    flags = [(r3(), r4())]
    for r in chain:
        if r["kind"] == "deciding_corrected":
            r, ignored = _drop_new_info(r, items, set(ditems), disputed)     # P-1, Q-1, Q-2
            try:
                if valid_correction({"codings": {"items": [items[i] for i in ditems]}}, r):
                    if ignored:                                                  # Q-4: only for an applied correction
                        changed = any(_norm(it) != _norm(items[it["item_id"]]) for it in r["codings"]["items"])
                        refused.append({"run_id": r["run_id"], "partial": True, "reason":
                                        ("applied, except: " if changed else "nothing to apply; not applied: ") +
                                        "; ".join(ignored) + ". The chain's coding is kept for these, since the chain "
                                        "does not hold that information (P-1, Q-2, R-1, R-2)."})
                    for it in r["codings"]["items"]:
                        old = items[it["item_id"]]
                        note_disputed(old, it)
                        for k, cod in it["codings"].items():      # N-1: carry only the correction's own changes
                            if k in corr[it["item_id"]]["codings"]:
                                for f, v in cod.items():
                                    if f != "independent_of" and v != old["codings"][k].get(f):
                                        corr[it["item_id"]]["codings"][k][f] = v
                        items[it["item_id"]] = it
                else:
                    refused.append({"run_id": r["run_id"], "reason": f"route A result {r.get('route_a_result')!r}: not applied"})
            except ValueError as e:
                refused.append({"run_id": r["run_id"], "reason": str(e)})
        else:
            why = _run_refusal(r)
            if why:
                refused.append({"run_id": r["run_id"], "reason": why})
            else:
                rp = dict(r.get("pooled_new_majority") or {})
                ok_items = []
                for it in r["codings"]["items"]:
                    iid = it["item_id"]
                    kept = []
                    if r["trigger"] == "route_a" and iid in items and iid not in ditems:
                        it, kept = _keep_unheld(it, items[iid], disputed)       # S-1: the same limits as R3's (K-11)
                        cur_p, v = pnm.get(iid), rp.get(iid)
                        if iid in rp and cur_p in ("no", "unknown") and v != cur_p and v != "yes":
                            rp[iid] = cur_p                                      # T-1: keep-and-report, as a field
                            kept.append(f"{iid}/pooled_new_majority")
                    why = _item_refusal(dict(r, pooled_new_majority=rp), it, items, pnm, set(ditems), dl, opp)
                    if kept and not why:
                        refused.append({"run_id": r["run_id"], "item_id": iid, "partial": True, "reason":
                                        ("applied, except: " if _norm(it) != _norm(items[iid]) else "nothing to apply; "
                                         "not applied: ") + "; ".join(kept) + ". The chain's coding is kept for these, "
                                        "since the chain does not hold that information (S-1)."})
                    if not why and r["trigger"] == "watch" and (it.get("lineage") or iid) in dl and \
                            (iid not in items or _norm(it) != _norm(items[iid])):
                        why = ("new information on a report of a deciding study: not applied, since it changes neither R3 "
                               "(corrections only) nor R4 (deciding studies excluded) (N-1, P-1, P-4)")
                    if not why and r["trigger"] == "watch" and iid in items:
                        for k, cod in it["codings"].items():
                            for f, v in cod.items():
                                if (iid, k, f) in disputed and v != "unknown":
                                    why = (f"{k}/{f} was set to 'unknown' by a dispute; it stays 'unknown' (no dispute can "
                                           "set it back), and the lead decides any further step (N-3, P-3)")
                    if why:
                        refused.append({"run_id": r["run_id"], "item_id": iid, "reason": why})
                    else:
                        ok_items.append(it)
                if r["trigger"] == "watch" and ok_items and (r3() or r4()):
                    def with_(its):                      # N-2: judged against the state before the run
                        ni, np_ = dict(items), dict(pnm)
                        for it in its:
                            ni[it["item_id"]] = it
                            if it["item_id"] in rp:
                                np_[it["item_id"]] = rp[it["item_id"]]
                        return r3() or r4(ni, np_)
                    if not with_(ok_items):
                        # P-2, Q-3: only items that can lower an opposite-side count are candidates for refusal: a
                        # re-coding setting a base field to "no", or an opposite-side item whose lineages overlap another's
                        cand = [it for it in ok_items if _can_lower(it, items, ok_items, opp)]
                        safe = [it for it in ok_items if it not in cand]
                        bad = [it for it in cand if not with_([it])]
                        rest = [it for it in cand if it not in bad]
                        if not with_(safe + rest):
                            bad, rest = cand, []
                        rest = safe + rest
                        for it in bad:
                            refused.append({"run_id": r["run_id"], "item_id": it["item_id"],
                                            "reason": "the run would end supersession; only a correction can (K-1)"})
                        ok_items = rest
                for it in ok_items:
                    if r["trigger"] == "route_a":
                        note_disputed(items.get(it["item_id"]), it)
                    items[it["item_id"]] = it
                    if it["item_id"] in rp:
                        pnm[it["item_id"]] = rp[it["item_id"]]
        flags.append((r3(), r4()))
    return items, pnm, refused, flags


def _lins(it):
    out = {it.get("lineage") or it["item_id"]}
    for cod in (it.get("codings") or {}).values():
        out |= set(cod.get("independent_of") or [])
    return out


def _can_lower(it, items, run_items, opp):
    """P-2, Q-3: whether a watch item can lower an opposite-side count: it re-codes a base item's field to 'no' (a
    watch run may only fill 'unknown'), or it codes an opposite-side criterion and its lineages (own plus
    independent_of) overlap another base or run item's. A fill that only adds a fresh lineage group cannot."""
    cur = items.get(it["item_id"])
    if cur is not None:
        for k, cod in it["codings"].items():
            o = (cur.get("codings") or {}).get(k) or {}
            if any(v == "no" and o.get(f) != "no" for f, v in cod.items() if f != "independent_of"):
                return True
    if not set(it["codings"]) & opp:
        return False
    others = [x for x in list(items.values()) + run_items if x["item_id"] != it["item_id"]]
    return any(_lins(it) & _lins(x) for x in others)


def _norm(it):
    """P-4: an item compared with independent_of as a set."""
    return (it.get("lineage"), {k: {f: (frozenset(v) if f == "independent_of" else v) for f, v in c.items()
                                    if not (f == "independent_of" and not v)}
                                for k, c in (it.get("codings") or {}).items()})


def _keep_unheld(it, cur, disputed):
    """P-1, Q-1, Q-2, R-1, S-1: a route A coding of an item in the chain, with information the chain does not hold (an
    'unknown' the chain keeps, a field or criterion it lacks) keeps the chain's coding for those fields, which are
    reported. A field a dispute set to 'unknown' and now coded 'no' stays 'unknown' (the dispute stands); coded 'yes'
    it is left as coded, so the correction is refused as undoing the dispute (K-2). Returns (item, ignored)."""
    ignored, cods = [], {}
    for k, cod in it["codings"].items():
        if k not in (cur.get("codings") or {}):
            ignored.append(f"{it['item_id']}/{k} (a criterion the chain does not hold)")
            continue
        c2 = {}
        for f, v in cod.items():
            cv = cur["codings"][k].get(f)
            if f == "independent_of" or ((it["item_id"], k, f) in disputed and v != "no"):
                c2[f] = v
            elif (it["item_id"], k, f) in disputed:
                c2[f] = "unknown"
                ignored.append(f"{it['item_id']}/{k}/{f} (a field a dispute set to 'unknown')")
            elif f not in cur["codings"][k]:
                ignored.append(f"{it['item_id']}/{k}/{f} (a field the chain does not hold)")
            elif cv == "unknown" and v in ("yes", "no"):
                c2[f] = "unknown"
                ignored.append(f"{it['item_id']}/{k}/{f}")
            else:
                c2[f] = v
        cods[k] = c2
    return (dict(it, codings=cods), ignored) if ignored else (it, [])


def _drop_new_info(r, items, ditems, disputed):
    """P-1, Q-2: `_keep_unheld` over a deciding_corrected run's items."""
    if _shape(r):
        return r, []
    ignored, new_items = [], []
    for it in r["codings"]["items"]:
        cur = items.get(it["item_id"])
        if cur is None or it["item_id"] not in ditems:
            new_items.append(it)
            continue
        it2, ig = _keep_unheld(it, cur, disputed)
        ignored += ig
        new_items.append(it2)
    if not ignored:
        return r, []
    return dict(r, codings=dict(r["codings"], items=new_items)), ignored


def _trigger(chain, flags, idx, drun):
    """J-1: the run from which a flag stays set to the end, found from the replay's flags."""
    k = len(flags) - 1
    while k > 0 and flags[k - 1][idx]:
        k -= 1
    if k == 0:
        return ("judge", drun["run_id"], drun["date"])
    r = chain[k - 1]
    return (r["trigger"], r["run_id"], r["date"])


def ruling_state(rec, runs, final, prov, build_date):
    """For an empirical contest with a final settlement: counting or superseded (R3, R4), recomputed every build.
    Record-level inconsistencies raise ValueError; a run or item that breaks the rules is listed in `refused_runs`."""
    side = SIDE[final["ruling"]]
    drid = prov["run"]
    drun = runs.get(drid)
    if not drun or drun.get("kind") != "deciding" or drun["date"] != prov["date"]:
        raise ValueError(f"{rec['contest_id']}: deciding run {drid} missing or not dated as its ruling")
    if _shape(drun):
        raise ValueError(f"{rec['contest_id']}: deciding run {drid}: {_shape(drun)}")
    dl = deciding_lineages(rec, drun["codings"], side)
    if set(drun.get("deciding_studies") or []) != dl:
        raise ValueError(f"{rec['contest_id']}: recorded deciding studies differ from the deciding run")
    if RE.rule(rec, drun["codings"])["ruling"] != prov["ruling"]:
        raise ValueError(f"{rec['contest_id']}: the deciding run does not give the recorded provisional ruling")
    chain = _order(runs, drid, build_date)
    _items, _pnm, refused, flags = replay(rec, drun, chain, dl, side)
    reasons = []
    if flags[-1][0]:
        t, rid, d = _trigger(chain, flags, 0, drun)
        reasons.append(("R3", d, rid, t))
    if flags[-1][1]:
        t, rid, d = _trigger(chain, flags, 1, drun)
        reasons.append(("R4", d, rid, t))
    return {"contest_id": rec["contest_id"], "side": side, "date": final["date"], "deciding_run": drid,
            "state": "superseded" if reasons else "counting", "reasons": reasons, "refused_runs": refused}


LINE_R3 = "The coding behind this ruling has since been corrected; the ruling no longer follows from it."
LINE_R4 = "Evidence after this ruling meets the other side's pre-registered criteria."
LINE_DISSOLVED = "Dissolved: the concept is to be split into narrower claims, each assessed on its own."
VALUE_LADEN = "Permanently contested: the disagreement turns on values; facts inform it but cannot settle it."


def ruled_status(d31, contests, build_date):
    """R1, R2 with every contest's state listed (I-7)."""
    datetime.date.fromisoformat(build_date)
    rulings, lines, open_emp, held, counts, open_any, open_def = [], [], [], [], {}, [], []
    for c in sorted(contests, key=lambda c: c["record"]["contest_id"]):
        rec, runs, cols = c["record"], c.get("runs") or {}, c.get("columns")
        cid, t, st = rec["contest_id"], rec["type"], rec.get("status")
        runs = {k: dict(v, run_id=k) for k, v in runs.items()}
        rs = _rulings(rec, build_date)
        last = rs[-1] if rs else None
        if cols is not None and cols.get("status") != st:      # K-7: the record's own status, not the as-of state
            raise ValueError(f"{cid}: the store's contest status disagrees with the record (SA-1 §4)")
        if st == "settled" and t in ("empirical", "methodological") and not any(
                r["stage"] == "final" and r["ruling"] in SIDE for r in rec.get("rulings") or []):
            raise ValueError(f"{cid}: a settled record with no final settlement entry (K-7)")
        if st == "settled" and _final(rec, rs) is None:
            st = "provisionally_settled"              # J-12: as of the build date, the ruling is not yet final
        if st == "dissolved" and any(r["ruling"] == "dissolve" for r in rec.get("rulings") or []) and \
                not any(r["ruling"] == "dissolve" for r in rs):
            st = "open"                               # L-8: dissolved only from the dissolve ruling's date
        if st in OPEN:
            open_any.append(cid)
            if t == "definitional":
                open_def.append(cid)
        counts[cid] = {"count": len(rs), "latest": last["ruling"] if last else None}
        if t == "value-laden":
            lines.append(f"{cid}: {VALUE_LADEN}")
            for s in rec.get("sides") or []:
                tr = s.get("tradeoffs") or s.get("best_case")
                if tr:
                    lines.append(f"{cid}: {s.get('position', 'side')}: {tr}")
            continue
        if t == "definitional":
            if c.get("split_into") is not None and not c["split_into"]:
                raise ValueError(f"{cid}: the concept has exited after a split but has no split-from links")
            if c.get("split_into"):
                lines.append(f"{cid}: Split into: " + "; ".join(c["split_into"]) + ".")
                held.append(cid)                      # K-10: CR-1 R2, the D31 status shows
            elif st in OPEN:
                lines.append(f"{cid}: Open.")
            elif st == "dissolved":
                lines.append(f"{cid}: {LINE_DISSOLVED}")
                held.append(cid)
            continue
        final = _final(rec, rs)
        if final is not None:
            prov = _check_final(rec, final, rs, cols)
            if t == "methodological":
                lines.append(f"{cid}: A ruling found the method {'valid' if SIDE[final['ruling']] == 'for' else 'not valid'} "
                             "under its criteria.")
                continue
            s = ruling_state(rec, runs, final, prov, build_date)
            rulings.append(s)
            lines.append(f"{cid}: Finally settled {s['side']} on {s['date']}.")
            for r in s["reasons"]:
                lines.append(f"{cid}: " + (LINE_R3 if r[0] == "R3" else LINE_R4))
            continue
        if t == "empirical" and st in OPEN:
            open_emp.append(cid)
        if last and last["stage"] == "provisional" and last["ruling"] in SIDE and st == "provisionally_settled":
            lines.append(f"{cid}: Settlement pending: the pre-registered criteria were met {SIDE[last['ruling']]} on "
                         f"{last['date']}. Under the contest rules the ruling becomes final on "
                         f"{_plus(last['date'], rec['rebuttal_window_days'])} unless an appeal shows a coding error.")
        elif last and last["ruling"] == "remains_contested_conflict":
            lines.append(f"{cid}: Pre-registered criteria were met on both sides; that conflict is itself a finding.")
        elif last and last["ruling"] == "remains_contested":
            lines.append(f"{cid}: No pre-registered criterion has been met.")
        elif st in OPEN:
            lines.append(f"{cid}: Open.")
    counting = [s for s in rulings if s["state"] == "counting"]
    sides = {s["side"] for s in counting}
    out = {"rulings": rulings, "open_empirical": open_emp, "held_definitional": held, "counts": counts, "lines": lines,
           "open_as_of": open_any, "open_definitional": open_def, "d31": d31}
    if counting and len(sides) == 1 and not open_emp and not held:
        side = sides.pop()
        return dict(out, displayed=DISPLAY[side], basis="R1", rule="CR-1 R1 " + ",".join(s["contest_id"] for s in counting))
    return dict(out, displayed=d31, basis="R2", rule=None)


def _ids(rule):
    return rule.split(" ", 2)[2].split(",")


def history_cause(prev, new):
    """R5 (I-5, K-3, L-3): the cause of a displayed-status change, or None when it is D31's own change.
    If the concept shows D31 both before and after (basis R2), the change is D31's. Otherwise the cause is that of
    the ruling-state changes (counting <-> superseded, a final ruling appearing, a contest opening, closing or
    dissolving) over every contest."""
    if prev is None or prev["displayed"] == new["displayed"]:
        return None
    if prev.get("basis") == "R2" and new["basis"] == "R2":
        return None                                       # L-3: D31 shown before and after: D31's own change
    pr = {s["contest_id"]: s for s in prev.get("rulings", [])}
    nr = {s["contest_id"]: s for s in new.get("rulings", [])}
    found = {"contest": [], "correction": [], "evidence": []}      # cause -> [(rule number, contest id)]
    rc = "R1" if new["basis"] == "R1" else "R2"
    for cid in sorted(set(pr) | set(nr)):
        p, n = pr.get(cid), nr.get(cid)
        if n is None or p is None:
            found["contest"].append((rc, cid))            # a final ruling appeared (or left)
            continue
        if p["state"] == n["state"]:
            continue                                      # L-3: a change of reasons alone moves nothing
        if n["state"] == "superseded":                    # R3 is set only by a correction (N-1)
            corr3 = any(r[0] == "R3" for r in n["reasons"])
            found["correction" if corr3 else "evidence"].append(("R3" if corr3 else "R4", cid))
        else:
            kinds = {r[0] for r in p["reasons"]}
            found["correction"].append(("R3" if "R3" in kinds else "R4", cid))   # a lift: only a correction can
    for k in ("open_empirical", "held_definitional"):
        for cid in sorted(set(new.get(k) or []) ^ set(prev.get(k) or [])):
            found["contest"].append((rc, cid))
    for cause in ("contest", "correction", "evidence"):
        if found[cause]:
            groups = {}
            for rn, cid in found[cause]:
                groups.setdefault(rn, set()).add(cid)
            return (cause, "; ".join(f"CR-1 {rn} " + ",".join(sorted(ids)) for rn, ids in sorted(groups.items())))
    return None


# ------------------------------------------------------------------ self-test
BD = "2028-12-31"


def _crit(cid, outcome, cond, **kw):
    c = {"id": cid, "outcome": outcome, "design": "multisite", "min_sites": 3, "min_n": 500, "preregistered": True,
         "tests": "main claim", "condition": cond, "metric": "d", "min_count": 1}
    c.update(kw)
    return c


def _rec(cid="CT-T-001", t="empirical", status="open", rulings=None, crits=None):
    crits = crits or [_crit("K1", "for", {"kind": "ci_excludes", "value": 0, "direction": "positive"}),
                      _crit("K2", "against", {"kind": "ci_within", "lower": -0.1, "upper": 0.1})]
    return {"contest_id": cid, "type": t, "status": status, "rulings": rulings or [], "appeals": [],
            "rebuttal_window_days": 90, "settlement_criteria": crits}


def _meets(crit, **over):
    d = {f: "yes" for f in RE.FIELDS}
    d.update(over)
    return {crit: d}


def _item(iid, lineage, crit, **over):
    return {"item_id": iid, "lineage": lineage, "codings": _meets(crit, **over)}


def _settled(side, cid="CT-T-001", t="empirical", prov="2027-01-10", fin="2027-04-10", crits=None):
    return _rec(cid, t, "settled", [
        {"stage": "provisional", "ruling": f"provisionally_settled_{side}", "date": prov, "run": f"{cid}-J1"},
        {"stage": "final", "ruling": f"settled_{side}", "date": fin, "run": f"{cid}-J1"}], crits)


def _deciding(cid, side, lineage="L-A", date="2027-01-10", items=None):
    crit = "K1" if side == "for" else "K2"
    return {f"{cid}-J1": {"kind": "deciding", "date": date, "seq": 1, "trigger": "judge",
                          "codings": {"items": items or [_item("A", lineage, crit)]}, "deciding_studies": [lineage]}}


def _chk(rid, date, items, seq, trigger="watch", pnm=None, for_run="CT-T-001-J1", result="corrected"):
    ra = {"route_a_ref": "DSP-2027-0002", "route_a_result": result} if trigger == "route_a" else {}
    return {rid: dict({"kind": "r4_check", "for_run": for_run, "date": date, "seq": seq, "trigger": trigger,
                       "codings": {"items": items}, "pooled_new_majority": pnm or {}}, **ra)}


def _refused(r, rid):
    return any(x["run_id"] == rid for s in r["rulings"] for x in s.get("refused_runs", []))


def _corr(rid, date, items, seq, result="corrected", for_run="CT-T-001-J1"):
    return {rid: {"kind": "deciding_corrected", "for_run": for_run, "date": date, "seq": seq, "trigger": "route_a",
                  "route_a_ref": "DSP-2027-0001", "route_a_result": result, "codings": {"items": items}}}


def _rs(d31, *cs, bd=BD):
    return ruled_status(d31, [{"record": r, "runs": u} for r, u in cs], bd)


def _raises(f):
    try:
        f()
    except ValueError:
        return True
    return False


def selftest():
    fails = []

    def ok(cond, name):
        if not cond:
            fails.append(name)

    ok(engine_sha() == RULING_ENGINE_SHA256, "ruling engine pinned (I-14)")
    ok(RE.rule(_rec(), {"items": [_item("A", "L-A", "K1")]})["ruling"] == "provisionally_settled_for", "engine: for")

    # R1, both directions, whatever D31 says (incl. Robust -> Supported, §6 (a))
    for side, d31, want in (("for", "Contested", "Supported"), ("against", "Contested", "Disfavored"),
                            ("for", "Robust", "Supported"), ("against", "Disfavored (correction only)", "Disfavored")):
        r = _rs(d31, (_settled(side), _deciding("CT-T-001", side)))
        ok(r["displayed"] == want and r["basis"] == "R1" and any("Finally settled" in l for l in r["lines"]),
           f"R1 {side} from {d31}")

    # R2: open, pending, remains_contested, conflict -- each with a line (I-7)
    r = _rs("Contested", (_rec(), {}))
    ok(r["displayed"] == "Contested" and r["open_empirical"] == ["CT-T-001"] and r["lines"] == ["CT-T-001: Open."], "R2 open, listed")
    prov = _rec(status="provisionally_settled", rulings=[{"stage": "provisional", "ruling": "provisionally_settled_for",
                                                           "date": "2027-01-10", "run": "CT-T-001-J1"}])
    r = _rs("Contested", (prov, _deciding("CT-T-001", "for")))
    ok(r["displayed"] == "Contested" and any("Settlement pending" in l and "2027-04-10" in l for l in r["lines"])
       and not any("provisional" in l.lower() for l in r["lines"]), "R2 pending line, no word 'provisional'")
    conf = _rec(rulings=[{"stage": "provisional", "ruling": "remains_contested_conflict", "date": "2027-01-10", "run": "x"}])
    ok(any("both sides" in l for l in _rs("Contested", (conf, {}))["lines"]), "R2 conflict shown as a finding")
    rc = _rec(rulings=[{"stage": "provisional", "ruling": "remains_contested", "date": "2027-01-10", "run": "x"}])
    ok(_rs("Contested", (rc, {}))["lines"] == ["CT-T-001: No pre-registered criterion has been met."], "R2 remains_contested listed (I-7)")

    # methodological: shown only; never sets; an open one does not block R1 but is listed
    r = _rs("Contested", (_settled("for", "CT-M-001", "methodological"), _deciding("CT-M-001", "for")))
    ok(r["displayed"] == "Contested" and r["lines"] == ["CT-M-001: A ruling found the method valid under its criteria."],
       "methodological shown only, CR-1 wording only (I-13)")
    r = _rs("Contested", (_settled("against"), _deciding("CT-T-001", "against")), (_rec("CT-M-002", "methodological"), {}))
    ok(r["displayed"] == "Disfavored" and "CT-M-002: Open." in r["lines"], "open methodological does not block R1; listed")

    # value-laden (with the record's sides) and definitional (split from the store)
    v = _rec("CT-V-001", "value-laden", "permanently_contested")
    v["sides"] = [{"position": "for", "best_case": "Case A."}, {"position": "against", "tradeoffs": "Cost B."}]
    r = _rs("Contested", (v, {}))
    ok(r["lines"] == ["CT-V-001: " + VALUE_LADEN, "CT-V-001: for: Case A.", "CT-V-001: against: Cost B."], "value-laden label and sides")
    r = ruled_status("Supported", [{"record": _rec("CT-D-001", "definitional", "dissolved"), "runs": {},
                                    "split_into": ["CON-a", "CON-b"]}], BD)
    ok(r["displayed"] == "Supported" and r["lines"] == ["CT-D-001: Split into: CON-a; CON-b."], "definitional split from the store")

    # more than one contest: agree -> R1; disagree -> D31, both listed (P9, P13)
    r = _rs("Contested", (_settled("for", "CT-T-001"), _deciding("CT-T-001", "for")),
            (_settled("for", "CT-T-002"), _deciding("CT-T-002", "for", "L-B")))
    ok(r["displayed"] == "Supported" and r["rule"] == "CR-1 R1 CT-T-001,CT-T-002", "two final rulings agree -> R1")
    r = _rs("Contested", (_settled("for", "CT-T-001"), _deciding("CT-T-001", "for")),
            (_settled("against", "CT-T-002"), _deciding("CT-T-002", "against", "L-B")))
    ok(r["displayed"] == "Contested" and sum("Finally settled" in l for l in r["lines"]) == 2, "rulings disagree -> D31, both listed")
    r = _rs("Contested", (_settled("for"), _deciding("CT-T-001", "for")), (_rec("CT-T-002"), {}))
    ok(r["displayed"] == "Contested" and "CT-T-002: Open." in r["lines"] and any("CT-T-001: Finally" in l for l in r["lines"]),
       "one ruled, one open -> D31, both listed")

    # R3: valid corrections only (I-4)
    runs = _deciding("CT-T-001", "for")
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", condition_met="unknown")], 2))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Contested" and r["rulings"][0]["reasons"][0][0] == "R3" and any(LINE_R3 in l for l in r["lines"]), "R3 ends the display")
    runs["C1"]["route_a_result"] = "unresolved"
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Supported", "R3: 'unresolved' does not count")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2")], 2))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Supported" and _refused(r, "C1"), "R3: no -> yes is not a route A ground (run refused, J-7)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_corr("C1", "2027-06-01", [], 2))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Supported" and _refused(r, "C1"), "R3: a corrected run codes exactly the deciding items (refused)")
    for change, name in (({"lineage": "L-Q"}, "lineage"), ({"independent_of": ["L-Q"]}, "independent_of")):
        runs = _deciding("CT-T-001", "for")
        it = _item("A", "L-A", "K1")
        if "lineage" in change:
            it["lineage"] = "L-Q"
        else:
            it["codings"]["K1"]["independent_of"] = ["L-Q"]
        runs.update(_corr("C1", "2027-06-01", [it], 2))
        r = _rs("Contested", (_settled("for"), runs))
        ok(r["displayed"] == "Supported" and _refused(r, "C1"), f"R3: a correction may not change {name} (J-5)")

    # R4 base (I-2): deciding run's losing-side items count; union of check runs; both sides; grouped criteria
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("X", "L-X", "K2")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    crit2 = [_crit("K1", "for", {"kind": "ci_excludes", "value": 0, "direction": "positive"}),
             _crit("K2", "against", {"kind": "ci_within", "lower": -0.1, "upper": 0.1}, min_count=2)]
    runs.update(_chk("R4a", "2027-07-01", [_item("Y", "L-Y", "K2")], 2))
    prov_x = _settled("for", crits=crit2)
    ok(_rs("Supported", (prov_x, runs))["rulings"][0]["state"] == "superseded",
       "R4: a losing-side deciding item plus a new item make two against lineages (P2)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K2")], 2))
    runs.update(_chk("R4b", "2027-08-01", [_item("C", "L-C", "K1")], 3))
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Contested", "R4: a later watch run of new items does not lift (P1)")
    runs.update(_chk("R4c", "2027-09-01", [_item("B", "L-B", "K2", condition_met="no")], 4))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Contested" and _refused(r, "R4c"), "R4: a watch run may not change a yes/no (refused, build goes on)")
    runs.update(_chk("R4d", "2027-09-02", [_item("B", "L-B", "K2", condition_met="no")], 5, trigger="route_a", result="unresolved"))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Contested" and _refused(r, "R4d"), "R4: a route A run that is not 'corrected' is not applied (J-3)")
    runs.update(_chk("R4e", "2027-09-03", [_item("B", "L-B", "K2", condition_met="no")], 6, trigger="route_a"))
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Supported", "R4: a corrected route A re-coding lifts supersession")
    # J-6: a watch run may fill in 'unknown' (a pending study's result arrives)
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("P", "L-P", "K2", condition_met="unknown")])
    runs.update(_chk("W1", "2027-07-01", [_item("P", "L-P", "K2")], 2))
    r = _rs("Supported", (_settled("for"), runs))
    ok(r["rulings"][0]["state"] == "superseded" and r["rulings"][0]["reasons"][0][2] == "W1" and not _refused(r, "W1"),
       "R4: a watch run fills in 'unknown' for a losing-side deciding item (J-6)")
    # J-4: pooled_new_majority only for coded items, and a watch run may not change it
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("M", "L-M", "K2", independent_of=["L-A"])], 2, pnm={"M": "yes"}))
    runs.update(_chk("R4b", "2027-08-01", [], 3, pnm={"M": "no"}))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Contested" and _refused(r, "R4b"), "R4: a pnm for an uncoded item is refused (J-4)")
    runs["R4b"]["codings"] = {"items": [_item("M", "L-M", "K2", independent_of=["L-A"])]}
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["displayed"] == "Contested" and _refused(r, "R4b"), "R4: a watch run may not change pnm (J-4)")
    # R4 with both sides satisfied (J-18)
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K2"), _item("C", "L-C", "K1")], 2))
    ok(_rs("Contested", (_settled("for"), runs))["rulings"][0]["state"] == "superseded", "R4 with both sides satisfied (J-18)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K1")], 2))
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Supported", "R4 same side changes nothing")
    gcr = [_crit("K1", "for", {"kind": "ci_excludes", "value": 0, "direction": "positive"}),
           _crit("K2", "against", {"kind": "ci_within", "lower": -0.1, "upper": 0.1}, group="G"),
           _crit("K3", "against", {"kind": "ci_within", "lower": -0.1, "upper": 0.1}, group="G")]
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K2")], 2))
    ok(_rs("Contested", (_settled("for", crits=gcr), runs))["displayed"] == "Supported", "R4 grouped: one member alone does not count")
    runs.update(_chk("R4b", "2027-08-01", [_item("C", "L-C", "K3")], 3))
    ok(_rs("Contested", (_settled("for", crits=gcr), runs))["displayed"] == "Contested", "R4 grouped: both members by different studies")

    # R4 deciding studies (I-3): derived; never readmitted; pooled meta counts only with a strict new majority
    runs = _deciding("CT-T-001", "for")
    runs["CT-T-001-J1"]["deciding_studies"] = []
    ok(_raises(lambda: _rs("Contested", (_settled("for"), runs))), "deciding studies must equal those derived (P5)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("A2", "L-A", "K2")], 2, pnm={"A2": "yes"}))
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Supported", "a deciding study never re-enters, even with pnm yes (P4)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("M", "L-M", "K2", independent_of=["L-A"])], 2))
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Supported", "R4 excludes a meta pooling a deciding study")
    runs["R4a"]["pooled_new_majority"] = {"M": "yes"}
    ok(_rs("Contested", (_settled("for"), runs))["displayed"] == "Contested", "R4 counts it with a strict new majority")

    # §6 (e): a superseded ruling does not count; a later contest can set the status either way
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K2")], 2))
    r = _rs("Contested", (_settled("for"), runs),
            (_settled("against", "CT-T-002", prov="2028-01-10", fin="2028-04-10"), _deciding("CT-T-002", "against", "L-C", "2028-01-10")))
    ok(r["displayed"] == "Disfavored" and r["rule"] == "CR-1 R1 CT-T-002", "superseded ruling + later contest the other way")

    # dates, ordering, record consistency (I-10)
    early = _settled("for", fin="2027-01-11")
    ok(_raises(lambda: _rs("Contested", (early, _deciding("CT-T-001", "for")))), "final before the 90-day window refused (P7)")
    ok(_rs("Contested", (_settled("for"), _deciding("CT-T-001", "for")), bd="2027-03-01")["displayed"] == "Contested",
       "a final ruling after the build date does not count yet")
    stale = _settled("for")
    stale["status"] = "provisionally_settled"
    ok(_raises(lambda: _rs("Contested", (stale, _deciding("CT-T-001", "for")))), "final in a non-settled record refused (P8)")
    ok(_raises(lambda: ruled_status("Contested", [{"record": _settled("for"), "runs": _deciding("CT-T-001", "for"),
                                                   "columns": {"status": "settled", "settled_at": None, "outcome": None}}], BD)),
       "store columns must agree with the record")
    ok(not _raises(lambda: ruled_status("Contested", [{"record": _settled("for"), "runs": _deciding("CT-T-001", "for"),
                                                       "columns": {"status": "settled", "settled_at": "2027-04-10", "outcome": "for"}}], BD)),
       "agreeing columns accepted")
    other = _settled("for")
    other["rulings"][1]["run"] = "CT-T-001-J9"
    ok(_raises(lambda: _rs("Contested", (other, _deciding("CT-T-001", "for")))), "final names its provisional's run")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4-9", "2027-07-01", [_item("B", "L-B", "K2")], 2))
    runs.update(_chk("R4-10", "2027-07-01", [_item("B2", "L-B2", "K1")], 3))
    ok(_rs("Contested", (_settled("for"), runs))["rulings"][0]["reasons"][0][2] == "R4-9", "same-day runs ordered by store order (P10)")
    later = _settled("for", fin="2027-04-10")
    r = _rs("Contested", (later, _deciding("CT-T-001", "for")), (_settled("against", "CT-T-002", prov="2026-10-01", fin="2027-01-01"),
                                                              _deciding("CT-T-002", "against", "L-C", "2026-10-01")), bd="2027-03-01")
    ok(r["displayed"] == "Contested" and "CT-T-001" in r["open_empirical"] and any("Settlement pending" in l for l in r["lines"]),
       "a settled record whose final is after the build date counts as pending (J-12)")
    ap = _settled("for")
    ap["appeals"] = [{"date": "2027-02-01", "result": "successful"}]
    ok(_raises(lambda: _rs("Contested", (ap, _deciding("CT-T-001", "for")))), "a final after a successful appeal is refused (J-13)")
    mid = _settled("for")
    mid["rulings"].insert(1, {"stage": "provisional", "ruling": "remains_contested_conflict", "date": "2027-02-01", "run": "x"})
    ok(_raises(lambda: _rs("Contested", (mid, _deciding("CT-T-001", "for")))), "a ruling between provisional and final is refused (J-13)")
    ok(_raises(lambda: ruled_status("Supported", [{"record": _rec("CT-D-001", "definitional", "dissolved"), "runs": {},
                                                   "split_into": []}], BD)), "an exited split with no links is refused (J-16)")
    bad = _settled("for")
    bad["rulings"][0].pop("run")
    ok(_raises(lambda: _rs("Contested", (bad, {}))), "a rulings entry without its keys is refused (I-11)")
    two = _settled("for")
    two["rulings"].append({"stage": "final", "ruling": "settled_against", "date": "2027-05-01", "run": "x"})
    ok(_raises(lambda: _rs("Contested", (two, _deciding("CT-T-001", "for")))), "two final settlements refused")

    # history causes (R5, I-5)
    a = _rs("Contested", (_rec(), {}))
    b = _rs("Contested", (_settled("for"), _deciding("CT-T-001", "for")))
    ok(history_cause(a, b) == ("contest", "CR-1 R1 CT-T-001"), "cause: contest on a ruling")
    ok(history_cause(b, b) is None, "no change, no row")
    runs = _deciding("CT-T-001", "for")
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok="no")], 2))
    c3 = _rs("Contested", (_settled("for"), runs))
    ok(history_cause(b, c3) == ("correction", "CR-1 R3 CT-T-001"), "cause: correction (R3)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K2")], 2))
    e = _rs("Contested", (_settled("for"), runs))
    ok(history_cause(b, e) == ("evidence", "CR-1 R4 CT-T-001"), "cause: evidence (R4 by a watch run)")
    runs.update(_chk("R4b", "2027-09-01", [_item("B", "L-B", "K2", condition_met="no")], 3, trigger="route_a"))
    lift = _rs("Contested", (_settled("for"), runs))
    ok(history_cause(e, lift) == ("correction", "CR-1 R4 CT-T-001"), "cause: correction when a correction lifts R4 (P3)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("R4a", "2027-07-01", [_item("B", "L-B", "K2", condition_met="no"), _item("B3", "L-B3", "K1")], 2))
    runs.update(_chk("R4b", "2027-08-01", [_item("B", "L-B", "K2")], 3, trigger="route_a"))
    rr = _rs("Contested", (_settled("for"), runs))
    ok(_refused(rr, "R4b"), "a route A no -> yes re-code of a base item is refused (K-11)")
    syn = dict(b, displayed="Contested", basis="R2", rule=None,
               rulings=[dict(b["rulings"][0], state="superseded", reasons=[("R4", "2027-08-01", "R4b", "route_a")])])
    ok(history_cause(b, syn) == ("evidence", "CR-1 R4 CT-T-001"), "cause: evidence when a route A run makes R4 hold (J-2, literal R5)")
    # J-1 replay attribution: N3, N3b, N3c
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("B", "L-B", "K2"), _item("C", "L-C", "K2", condition_met="no")], 2))
    runs.update(_chk("RA", "2027-08-01", [_item("C", "L-C", "K2", condition_met="no", n_ok="no")], 3, trigger="route_a"))
    n3 = _rs("Contested", (_settled("for"), runs))
    ok(n3["rulings"][0]["reasons"][0][2] == "W1", "J-1 N3: the watch run that added B is the trigger")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W0", "2027-06-01", [_item("C", "L-C", "K2", condition_met="no")], 2))
    runs.update(_chk("RA", "2027-07-01", [_item("C", "L-C", "K2")], 3, trigger="route_a"))
    runs.update(_chk("W1", "2027-08-01", [_item("D", "L-D", "K2", condition_met="no")], 4))
    r = _rs("Contested", (_settled("for"), runs))
    ok(_refused(r, "RA") and r["rulings"][0]["state"] == "counting", "K-11 (was N3b): a route A no -> yes re-code is refused")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("B", "L-B", "K2")], 2))
    runs.update(_chk("RA", "2027-08-01", [_item("A", "L-A", "K1", n_ok="no")], 3, trigger="route_a"))
    ok(_rs("Contested", (_settled("for"), runs))["rulings"][0]["reasons"][0][2] == "W1", "J-1 N3c: an excluded item's run is not the trigger")
    o = _rs("Contested", (_settled("for"), _deciding("CT-T-001", "for")), (_rec("CT-T-009"), {}))
    ok(history_cause(b, o) == ("contest", "CR-1 R2 CT-T-009"), "cause: contest when a new contest opens")
    p9 = _rs("Contested", (_settled("for"), _deciding("CT-T-001", "for")),
             (_settled("against", "CT-T-002", prov="2028-01-10", fin="2028-04-10"), _deciding("CT-T-002", "against", "L-C", "2028-01-10")))
    ok(history_cause(b, p9) == ("contest", "CR-1 R2 CT-T-002"), "cause names the contest whose ruling changed it (P9)")
    ok(history_cause(a, _rs("Supported", (_rec(), {}))) is None, "a D31-only change keeps D31's cause")

    # ---- v1.3: the second re-check (K-1 .. K-11), from its probes Q1..Q8
    st = lambda r: [(x["contest_id"], x["state"], [y[0] for y in x["reasons"]], [y["run_id"] for y in x["refused_runs"]]) for x in r["rulings"]]
    crit = [_crit("K1", "for", {"kind": "ci_excludes", "value": 0, "direction": "positive"}),
            _crit("K2", "against", {"kind": "ci_within", "lower": -.1, "upper": .1}, min_count=2)]
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2")], 2))
    sup = _rs("Contested", (_settled("for", crits=crit), runs))
    runs.update(_chk("W2", "2027-09-01", [_item("M", "L-M", "K2", independent_of=["L-C", "L-D"])], 3))
    q1 = _rs("Contested", (_settled("for", crits=crit), runs))
    ok(st(q1) == [("CT-T-001", "superseded", ["R4"], ["W2"])] and history_cause(sup, q1) is None,
       "K-1 Q1: a watch run whose new meta would end supersession is refused and reported")
    runs["W2"]["codings"] = {"items": [_item("C2", "L-C", "K2", independent_of=["L-D"])]}
    ok(st(_rs("Contested", (_settled("for", crits=crit), runs)))[0][3] == ["W2"], "K-1 Q1b: a second report of a study likewise")
    crit3 = [_crit("K1", "for", {"kind": "ci_excludes", "value": 0, "direction": "positive"}),
             _crit("K2", "against", {"kind": "ci_within", "lower": -.1, "upper": .1})]
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok="no"), _item("Z", "L-Z", "K2", condition_met="no")], 2))
    runs.update(_corr("C2", "2027-07-01", [_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no", n_ok="no")], 3))
    q2 = _rs("Contested", (_settled("for", crits=crit3), runs))
    ok(q2["basis"] == "R2" and st(q2) == [("CT-T-001", "superseded", ["R3"], ["C2"])],
       "K-2 Q2: a later correction is checked against the corrected coding; restoring A's n_ok is refused")
    runs["C2"]["codings"] = {"items": [_item("A", "L-A", "K1", n_ok="no"), _item("Z", "L-Z", "K2", condition_met="no", n_ok="no")]}
    ok(st(_rs("Contested", (_settled("for", crits=crit3), runs)))[0][3] == [], "K-2: a correction building on the last one is applied")

    def two(extra2):
        r2 = _deciding("CT-T-002", "against", "L-C", "2028-01-10"); r2.update(extra2)
        return _rs("Contested", (_settled("for"), _deciding("CT-T-001", "for")),
                   (_settled("against", "CT-T-002", prov="2028-01-10", fin="2028-04-10"), r2))
    both = two({})
    w = _chk("W9", "2028-05-01", [_item("B", "L-B", "K1")], 4, for_run="CT-T-002-J1")
    sup2 = two(w)
    ok(history_cause(both, sup2) == ("evidence", "CR-1 R4 CT-T-002"), "K-3 Q3a: the other ruling superseded by R4 -> evidence, names it")
    r3c = two(_corr("C9", "2028-06-01", [_item("A", "L-C", "K2", condition_met="unknown")], 5, for_run="CT-T-002-J1"))
    ok(history_cause(both, r3c) == ("correction", "CR-1 R3 CT-T-002"), "K-3 Q3b: the other ruling superseded by R3 -> correction")
    w2 = dict(w); w2.update(_chk("RA9", "2028-07-01", [_item("B", "L-B", "K1", condition_met="no")], 6, trigger="route_a", for_run="CT-T-002-J1"))
    ok(history_cause(sup2, two(w2)) == ("correction", "CR-1 R4 CT-T-002"), "K-3 Q3c: a route A lift of the other ruling -> correction")
    dis = {"record": _rec("CT-D-001", "definitional", "dissolved",
                          rulings=[{"stage": "provisional", "ruling": "dissolve", "date": "2027-05-01", "run": "x"}]), "runs": {}}
    q4 = ruled_status("Contested", [{"record": _settled("for"), "runs": _deciding("CT-T-001", "for")}, dis], BD)
    ok(q4["displayed"] == "Contested" and q4["basis"] == "R2" and f"CT-D-001: {LINE_DISSOLVED}" in q4["lines"],
       "K-10 Q4: a dissolved, unsplit definitional contest keeps D31 shown, with its own line")
    q4c = ruled_status("Contested", [{"record": _settled("for"), "runs": _deciding("CT-T-001", "for")},
                                     dict(dis, split_into=["CON-a", "CON-b"])], BD)
    ok(q4c["basis"] == "R2", "K-10 Q4c: after the split, D31 still shows")
    r1 = ruled_status("Contested", [{"record": _settled("for"), "runs": _deciding("CT-T-001", "for")}], BD)
    ok(history_cause(r1, q4) == ("contest", "CR-1 R2 CT-D-001"), "K-10: the dissolution is a contest cause")
    pend = _settled("for", fin="2027-04-10")
    q5 = ruled_status("Contested", [{"record": pend, "runs": _deciding("CT-T-001", "for"),
                                     "columns": {"status": "settled", "settled_at": "2027-04-10", "outcome": "for"}}], "2027-03-01")
    ok(q5["open_empirical"] == ["CT-T-001"] and q5["counts"]["CT-T-001"]["latest"] == "provisionally_settled_for",
       "K-7 Q5: J-12 with the store columns filled shows pending, counts as of the build date")
    s5 = _rec(status="settled", rulings=[{"stage": "provisional", "ruling": "provisionally_settled_for", "date": "2027-01-10",
                                          "run": "CT-T-001-J1"}])
    ok(_raises(lambda: _rs("Contested", (s5, _deciding("CT-T-001", "for")))), "K-7 Q5b: a settled record with no final entry is refused")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("X", "L-X", "K2", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_chk("RA", "2027-07-01", [_item("X", "L-X", "K2")], 2, trigger="route_a"))
    ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], ["RA"])], "K-11 Q6a: route A no -> yes refused")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("RA", "2027-07-01", [{"item_id": "A", "lineage": "L-A-relabelled", "codings": _item("A", "L-A", "K1")["codings"]}],
                     2, trigger="route_a"))
    ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], ["RA"])],
       "K-11 Q6b: route A relabelling a deciding study's lineage refused")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("RA", "2027-07-01", [_item("N", "L-N", "K2")], 2, trigger="route_a"))
    ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], ["RA"])],
       "K-11: a route A run may not add new items")
    for name, bad in (("no item_id", {"items": [{"lineage": "L-B", "codings": {"K2": {}}}]}), ("codings {}", {}),
                      ("codings a list", {"items": [{"item_id": "B", "lineage": "L-B", "codings": ["K2"]}]})):
        runs = _deciding("CT-T-001", "for")
        runs["BAD"] = {"kind": "r4_check", "for_run": "CT-T-001-J1", "date": "2027-07-01", "seq": 2, "trigger": "watch",
                       "codings": bad, "pooled_new_majority": {}}
        ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], ["BAD"])],
           f"K-8 Q7: a malformed run ({name}) is refused, the build goes on")
    runs = _deciding("CT-T-001", "for")
    runs.update(_corr("C1", "2027-06-01", [{"item_id": "A", "lineage": "L-A"}], 2))
    ok(st(_rs("Contested", (_settled("for"), runs)))[0][3] == ["C1"], "K-8: a malformed correction is refused")

    # ---- v1.4: the third re-check (L-1 .. L-9), from its probes B1..B11
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2")], 2))
    b1 = _rs("Contested", (_settled("for", crits=crit), runs), bd="2027-07-02")
    runs.update(_chk("W0", "2027-06-30", [_item("M", "L-M", "K2", independent_of=["L-C", "L-D"])], 3))
    b1b = _rs("Contested", (_settled("for", crits=crit), runs), bd="2027-07-05")
    ok(st(b1b) == [("CT-T-001", "superseded", ["R4"], ["W0"])] and history_cause(b1, b1b) is None,
       "L-1 B1: a run recorded later but dated earlier is replayed in recorded order (K-1 holds)")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_corr("C1", "2027-06-10", [_item("A", "L-A", "K1", n_ok="no"), _item("Z", "L-Z", "K2", condition_met="no")], 2))
    runs.update(_corr("C0", "2027-06-01", [_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no", n_ok="no")], 3))
    ok(st(_rs("Contested", (_settled("for", crits=crit3), runs), bd="2027-06-20")) == [("CT-T-001", "superseded", ["R3"], ["C0"])],
       "L-1 B2: a correction recorded later but dated earlier is checked after the applied one (K-2 holds)")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("RA", "2027-06-01", [_item("A", "L-A", "K1", n_ok="no")], 2, trigger="route_a"))
    r = _rs("Contested", (_settled("for"), runs))
    ok(_refused(r, "RA") and "deciding_corrected" in r["rulings"][0]["refused_runs"][0]["reason"],
       "L-2 B3: a route A r4_check run on a deciding-run item is refused: record it as deciding_corrected")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("M", "L-M", "K2", independent_of=["L-A"])], 2))
    ok(_refused(_rs("Contested", (_settled("for"), runs)), "W1"), "L-4 B4: a watch run coding a meta that pools a deciding study must record pnm")
    runs["W1"]["pooled_new_majority"] = {"M": "no"}
    runs.update(_chk("RA", "2027-08-01", [_item("M", "L-M", "K2", independent_of=["L-A"])], 3, trigger="route_a", pnm={"M": "yes"}))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["basis"] == "R1" and _refused(r, "RA"), "L-4 B4: route A may not raise pnm to yes")
    a5, b5 = _rs("Robust", (_rec("CT-T-001"), {})), _rs("Supported", (_rec("CT-T-001"), {}), (_rec("CT-T-002"), {}))
    ok(history_cause(a5, b5) is None, "L-3 B5a: a D31 change with a contest opened in the same build keeps D31's cause")
    ok(history_cause(_rs("Robust"), _rs("Supported", (_rec("CT-T-001"), {}))) is None, "L-3 B5b: the first contest opened, likewise")
    runs = _deciding("CT-T-001", "for")
    a5 = _rs("Robust", (_settled("for"), runs), (_rec("CT-T-002"), {}))
    runs2 = dict(runs); runs2.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok="no")], 2))
    ok(history_cause(a5, _rs("Supported", (_settled("for"), runs2), (_rec("CT-T-002"), {}))) is None,
       "L-3 B5c: R3 set behind an open contest while D31 moves: D31's cause")

    def two5(extra1, extra2):
        r1 = _deciding("CT-T-001", "for"); r1.update(extra1)
        r2 = _deciding("CT-T-002", "for", "L-C", "2028-01-10"); r2.update(extra2)
        return _rs("Contested", (_settled("for"), r1), (_settled("for", "CT-T-002", prov="2028-01-10", fin="2028-04-10"), r2))
    w2 = _chk("W2", "2028-05-01", [_item("B", "L-B", "K2")], 2, for_run="CT-T-002-J1")
    p5 = two5({}, w2)
    n5 = two5(_chk("W1", "2028-06-01", [_item("B9", "L-B9", "K2")], 3),
              dict(w2, **_corr("C2", "2028-06-01", [_item("A", "L-C", "K1", n_ok="no")], 4, for_run="CT-T-002-J1")))
    ok(history_cause(p5, n5) == ("evidence", "CR-1 R4 CT-T-001"), "L-3 B5d: a change of reasons alone moves nothing; the R4 change is the cause")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1")])
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok="no")], 2))
    runs.update(_chk("W1", "2027-07-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2")], 3))
    runs.update(_chk("W2", "2027-09-01", [_item("M", "L-M", "K2", independent_of=["L-C", "L-D"])], 4))
    ok(st(_rs("Contested", (_settled("for", crits=crit), runs))) == [("CT-T-001", "superseded", ["R3"], [])],
       "L-5 B7: while R3 holds, a watch run cannot end supersession, so it is not refused")
    for name, it in (("independent_of an int", {"item_id": "B", "lineage": "L-B", "codings": {"K2": dict(_item("B", "L-B", "K2")["codings"]["K2"], independent_of=5)}}),
                     ("lineage a list", {"item_id": "B", "lineage": ["L-B"], "codings": _item("B", "L-B", "K2")["codings"]}),
                     ("nested independent_of", {"item_id": "B", "lineage": "L-B", "codings": {"K2": dict(_item("B", "L-B", "K2")["codings"]["K2"], independent_of=[["L-A"]])}}),
                     ("independent_of a string", {"item_id": "B", "lineage": "L-B", "codings": {"K2": dict(_item("B", "L-B", "K2")["codings"]["K2"], independent_of="L-A")}}),
                     ("a field not yes/no/unknown", {"item_id": "B", "lineage": "L-B", "codings": {"K2": dict(_item("B", "L-B", "K2")["codings"]["K2"], n_ok=1)}})):
        runs = _deciding("CT-T-001", "for")
        runs.update(_chk("BAD", "2027-07-01", [it], 2))
        ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], ["BAD"])], f"L-7 B8: {name} is refused")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("BAD", "2027-07-01", [_item("B", "L-B", "K2")], 2, pnm={"B": ["yes"]}))
    ok(st(_rs("Contested", (_settled("for"), runs)))[0][3] == ["BAD"], "L-7 B8: a pnm value that is a list is refused")
    m = _settled("for", "CT-M-001", "methodological", fin="2027-04-10")
    r = ruled_status("Contested", [{"record": m, "runs": _deciding("CT-M-001", "for"),
                                    "columns": {"status": "settled", "settled_at": "2027-04-10", "outcome": "for"}}], "2027-03-01")
    ok(r["open_as_of"] == ["CT-M-001"], "L-8 B9a: a methodological contest pending as of the build is open as of the build")
    d = _rec("CT-D-001", "definitional", "dissolved", rulings=[{"stage": "provisional", "ruling": "dissolve", "date": "2027-05-01", "run": "x"}])
    r = ruled_status("Contested", [{"record": _settled("for"), "runs": _deciding("CT-T-001", "for")}, {"record": d, "runs": {}}], "2027-04-20")
    ok("CT-D-001: Open." in r["lines"] and "CT-D-001" in r["open_as_of"] and r["basis"] == "R1",
       "L-8 B9b: a dissolve ruling after the build date: the contest is still open")
    runs = _deciding("CT-T-001", "for")
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok="no")], 2, result="unresolved"))
    ok(st(_rs("Contested", (_settled("for"), runs)))[0][3] == ["C1"], "L-10 B10: an unresolved correction is listed as not applied")

    # ---- v1.5: the fourth re-check (M-1 .. M-3), from its probes D1..D9
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("P", "L-P", "K2", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_chk("W1", "2027-07-01", [_item("P", "L-P", "K2", condition_met="no"), _item("B", "L-B", "K2")], 2))
    d1a = _rs("Contested", (_settled("for", crits=crit3), runs), bd="2027-07-02")
    runs.update(_corr("C1", "2027-08-01", [_item("A", "L-A", "K1"), _item("P", "L-P", "K2", condition_met="no", n_ok="no")], 3))
    d1b = _rs("Contested", (_settled("for", crits=crit3), runs), bd="2027-08-02")
    ok(st(d1b) == [("CT-T-001", "superseded", ["R4"], [])] and history_cause(d1a, d1b) is None,
       "M-1 D1: a later correction is replayed after the watch run; B still counts")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("P", "L-P", "K2", condition_met="unknown")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_chk("W1", "2027-07-01", [_item("P", "L-P", "K2"), _item("B", "L-B", "K2")], 2))
    e1 = _rs("Contested", (_settled("for", crits=crit3), runs), bd="2027-07-02")
    ok("CT-T-001: " + LINE_R3 not in e1["lines"] and "CT-T-001: " + LINE_R4 in e1["lines"],
       "M-1 D1b: a watch fill of a deciding item: no 'corrected' line, the R4 line")
    runs.update(_corr("C1", "2027-08-01", [_item("A", "L-A", "K1"), _item("P", "L-P", "K2", n_ok="no")], 3))
    e2 = _rs("Contested", (_settled("for", crits=crit3), runs), bd="2027-08-02")
    ok(not _refused(e2, "C1") and st(e2)[0][1] == "superseded",
       "M-1 D1b: a correction of P is checked against P as the watch run left it, and applied")
    xk = lambda **o: {"item_id": "X", "lineage": "L-X", "codings": dict(_item("X", "L-X", "K1", condition_met="no")["codings"],
                                                                          **_item("X", "L-X", "K2", **o)["codings"])}
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("X", "L-X", "K1", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_chk("W1", "2027-07-01", [xk()], 2))
    runs.update(_corr("C1", "2027-08-01", [_item("A", "L-A", "K1"), xk(n_ok="no")], 3))
    ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], [])],
       "M-1 D9: a watch run's new criterion on a deciding item can be corrected through deciding_corrected")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("MF", "L-MF", "K1", independent_of=["L-A"]), _item("B", "L-B", "K2")], 2))
    ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "superseded", ["R4"], [])],
       "M-3 D7: a same-side meta pooling a deciding study needs no pnm; the run's other evidence counts")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [_item("MO", "L-MO", "K2", independent_of=["L-A"]), _item("B", "L-B", "K2")], 2))
    r = _rs("Contested", (_settled("for"), runs))
    ok(st(r) == [("CT-T-001", "superseded", ["R4"], ["W1"])] and r["rulings"][0]["refused_runs"][0]["item_id"] == "MO",
       "M-1/M-3: an opposite-side meta without pnm is refused by item; B still counts")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("WM", "2027-08-03", [_item("M", "L-M", "K2", independent_of=["L-C", "L-D"])], 2))
    runs.update(_chk("WC", "2027-07-30", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2")], 3))
    runs["WC"]["seen"] = 5
    f1 = _rs("Contested", (_settled("for", crits=crit), runs), bd="2027-08-01")
    f2 = _rs("Contested", (_settled("for", crits=crit), runs), bd="2027-08-10")
    ok(st(f2) == [("CT-T-001", "superseded", ["R4"], ["WM"])] and history_cause(f1, f2) is None,
       "M-2 D2: a run recorded early but first counted later is replayed after the runs already counted")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_corr("CF", "2027-08-03", [_item("A", "L-A", "K1"), _item("Z", "L-Z", "K2", condition_met="no", n_ok="no")], 2))
    runs.update(_corr("CN", "2027-07-30", [_item("A", "L-A", "K1", n_ok="no"), _item("Z", "L-Z", "K2", condition_met="no")], 3))
    runs["CN"]["seen"] = 5
    ok(st(_rs("Contested", (_settled("for", crits=crit3), runs), bd="2027-08-10")) == [("CT-T-001", "superseded", ["R3"], ["CF"])],
       "M-2 D3: the same with corrections: K-2 holds")

    # ---- v1.6: the fifth re-check (N-1 .. N-3), from its probes F1, F1b, F2, F4b, F5
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("A2", "L-A", "K2", condition_met="unknown")])
    runs.update(_chk("W1", "2027-07-01", [_item("A2", "L-A", "K2")], 2))
    f1 = _rs("Contested", (_settled("for"), runs))
    ok(f1["basis"] == "R1" and f1["rulings"][0]["refused_runs"][0]["item_id"] == "A2",
       "N-1 F1: new information on a report of a deciding study is refused by item; R3 is not set by a watch run")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-07-01", [{"item_id": "A", "lineage": "L-A", "codings": dict(_item("A", "L-A", "K1")["codings"],
                                                                                            **_item("A", "L-A", "K2")["codings"])}], 2))
    ok(_rs("Contested", (_settled("for"), runs))["basis"] == "R1" and _refused(_rs("Contested", (_settled("for"), runs)), "W1"),
       "N-1 F1b: a new criterion on the deciding study itself is refused")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("P", "L-P", "K2", condition_met="unknown")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A"]
    runs.update(_chk("W1", "2027-07-01", [_item("P", "L-P", "K2")], 2))
    runs.update(_corr("C1", "2027-08-01", [_item("A", "L-A", "K1", n_ok="no"), _item("P", "L-P", "K2")], 3))
    f5 = _rs("Contested", (_settled("for", crits=crit3), runs))
    ok([x[0] for x in f5["rulings"][0]["reasons"]] == ["R3", "R4"] and f5["rulings"][0]["reasons"][0][2] == "C1"
       and "CT-T-001: " + LINE_R3 in f5["lines"], "N-1 F5: a correction after a watch fill sets R3 itself, with its line")
    ok(history_cause(_rs("Contested", (_settled("for", crits=crit3), {k: v for k, v in runs.items() if k != "C1"})), f5) is None
       and history_cause(r1, f5) == ("correction", "CR-1 R3 CT-T-001"), "N-1: R3 is always a correction cause")
    for name, order in (("M first", ["M", "C", "D"]), ("C, D first", ["C", "D", "M"])):
        its = {"M": _item("M", "L-M", "K2", independent_of=["L-C", "L-D"]), "C": _item("C", "L-C", "K2"), "D": _item("D", "L-D", "K2")}
        runs = _deciding("CT-T-001", "for")
        runs.update(_chk("W1", "2027-07-01", [its[k] for k in order], 2))
        ok(st(_rs("Supported", (_settled("for", crits=crit), runs))) == [("CT-T-001", "counting", [], [])],
           f"N-2 F2 ({name}): one watch run gives the same page whatever the order of its items")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W1", "2027-06-01", [_item("B", "L-B", "K2")], 2))
    runs.update(_chk("RB", "2027-07-01", [_item("B", "L-B", "K2", n_ok="unknown")], 3, trigger="route_a"))
    runs.update(_chk("W2", "2027-08-01", [_item("B", "L-B", "K2")], 4))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["basis"] == "R1" and r["rulings"][0]["refused_runs"][0]["run_id"] == "W2",
       "N-3 F4b: a watch run may not set back a field a dispute made 'unknown'")
    for order in (["M", "X"], ["X", "M"]):
        its = {"M": _item("M", "L-M", "K2", independent_of=["L-C", "L-D"]), "X": _item("X", "L-X", "K1")}
        runs = _deciding("CT-T-001", "for")
        runs.update(_chk("W0", "2027-06-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2")], 2))
        runs.update(_chk("W1", "2027-07-01", [its[k] for k in order], 3))
        r = _rs("Contested", (_settled("for", crits=crit), runs))
        ok(st(r) == [("CT-T-001", "superseded", ["R4"], ["W1"])] and [x["item_id"] for x in r["rulings"][0]["refused_runs"]] == ["M"],
           f"N-2 ({','.join(order)}): K-1 judged against the state before the run: M refused, X applied, whatever the order")

    # ---- v1.7: the sixth re-check (P-1, P-2, P-4), from its probes G1, G5b, G5f/G9
    k2_3 = [crit[0], _crit("K2", "against", {"kind": "ci_within", "lower": -.1, "upper": .1}, min_count=3)]
    ms = [_item(f"M{i}", f"L-M{i}", "K2", independent_of=[x, "L-X"]) for i, x in ((1, "L-C"), (2, "L-D"), (3, "L-E"))]
    for w1 in ([*ms, _item("Y", "L-Y", "K2"), _item("Z1", "L-Z1", "K1")], [_item("Z1", "L-Z1", "K1"), _item("Y", "L-Y", "K2"), *ms]):
        runs = _deciding("CT-T-001", "for")
        runs.update(_chk("W0", "2027-06-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2"), _item("E", "L-E", "K2")], 2))
        runs.update(_chk("W1", "2027-07-01", w1, 3))
        runs.update(_chk("RC", "2027-08-01", [_item("C", "L-C", "K2", n_ok="no")], 4, trigger="route_a"))
        r = _rs("Contested", (_settled("for", crits=k2_3), runs))
        ok(sorted(x["item_id"] for x in r["rulings"][0]["refused_runs"]) == ["M1", "M2", "M3"] and r["basis"] == "R2",
           "P-2 G1: only items that can lower a count are refused; the fresh study Y and the ruling-side Z1 count")
    runs = _deciding("CT-T-001", "for")
    a_ = _item("A", "L-A", "K1")
    a_["codings"]["K1"]["independent_of"] = []
    runs.update(_chk("W1", "2027-07-01", [a_], 2))
    ok(st(_rs("Contested", (_settled("for"), runs))) == [("CT-T-001", "counting", [], [])],
       "P-4 G5b: an unchanged re-statement of a deciding study (independent_of empty or reordered) is not refused")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("A2", "L-A", "K2", condition_met="unknown")])
    runs.update(_chk("W1", "2027-07-01", [_item("A2", "L-A", "K2")], 2))
    runs.update(_corr("C1", "2027-07-01", [_item("A", "L-A", "K1", n_ok="no"), _item("A2", "L-A", "K2")], 3))
    g9 = _rs("Contested", (_settled("for"), runs))
    ok(st(g9)[0][1:3] == ("superseded", ["R3"]) and "CT-T-001: " + LINE_R3 in g9["lines"],
       "P-1 G5f/G9: a correction coding a deciding-study report as the Judge now knows it still applies its real change (R3)")

    # ---- v1.8: the seventh re-check (Q-1 .. Q-4), from its probes H1, H2, H3, H4
    k1_, k2_ = crit3
    for v in ("unknown", "no"):
        runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("B", "L-B", "K1")])
        runs["CT-T-001-J1"]["deciding_studies"] = ["L-A", "L-B"]
        runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok=v), _item("B", "L-B", "K1")], 2))
        runs.update(_corr("C2", "2027-07-01", [_item("A", "L-A", "K1"), _item("B", "L-B", "K1", n_ok="no")], 3))
        r = _rs("Contested", (_settled("for", crits=crit3), runs))
        ok(_refused(r, "C2") and not any(x.get("partial") for x in r["rulings"][0]["refused_runs"]),
           f"Q-1 H1 ({v}): a stale correction undoing a dispute's yes -> {v} is refused whole (K-2)")
    k2_2 = [crit3[0], _crit("K2", "against", {"kind": "ci_within", "lower": -.1, "upper": .1}, min_count=2)]
    for pv in ("yes", "unknown"):
        P_ = _item("P", "L-P", "K2", condition_met="unknown", independent_of=["L-C", "L-D"])
        runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), P_])
        runs.update(_chk("W0", "2027-06-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2")], 2))
        runs.update(_chk("W1", "2027-06-15", [_item("P", "L-P", "K2", independent_of=["L-C", "L-D"])], 3))
        runs.update(_corr("C1", "2027-07-01", [_item("A", "L-A", "K1", n_ok="no"),
                                               _item("P", "L-P", "K2", condition_met=pv, independent_of=["L-C", "L-D"])], 4))
        r0 = _rs("Contested", (_settled("for", crits=k2_2), runs))
        runs.update(_chk("RC", "2027-08-01", [_item("C", "L-C", "K2", n_ok="no")], 5, trigger="route_a"))
        r1 = _rs("Contested", (_settled("for", crits=k2_2), runs))
        ok("R3" in st(r0)[0][2] and "CT-T-001: " + LINE_R3 in r0["lines"] and st(r1)[0][1] == "superseded"
           and history_cause(r0, r1) is None, f"Q-2 H2 (P coded {pv!r}): the correction applies; R3 shows and survives a later R4 lift")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("A2", "L-A", "K2", condition_met="unknown")])
    runs.update(_corr("C1", "2027-07-01", [_item("A", "L-A", "K1", n_ok="no"), _item("A2", "L-A", "K2"), _item("Q", "L-Q", "K1")], 2))
    r = _rs("Contested", (_settled("for"), runs))
    ok(len(r["rulings"][0]["refused_runs"]) == 1 and not r["rulings"][0]["refused_runs"][0].get("partial"),
       "Q-4 H3: a correction refused whole gets one entry, not a 'partial' one too")
    # ---- v1.9: the eighth re-check (R-1), its probe J1
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("B", "L-B", "K1")])
    runs["CT-T-001-J1"]["deciding_studies"] = ["L-A", "L-B"]
    runs.update(_corr("C1", "2027-06-01", [_item("A", "L-A", "K1", n_ok="unknown"), _item("B", "L-B", "K1")], 2))
    runs.update(_corr("C2", "2027-07-01", [_item("A", "L-A", "K1", n_ok="no"), _item("B", "L-B", "K1", n_ok="no")], 3))
    r = _rs("Contested", (_settled("for", crits=crit3), runs))
    rr = r["rulings"][0]["refused_runs"]
    ok(len(rr) == 1 and rr[0].get("partial") and "R3" in st(r)[0][2] and "CT-T-001: " + LINE_R3 in r["lines"],
       "R-1 J1: a correction coding a disputed 'unknown' as 'no' applies its real change")
    it_a = replay(_settled("for", crits=crit3), runs["CT-T-001-J1"] | {"run_id": "CT-T-001-J1"},
                  sorted([dict(v, run_id=k) for k, v in runs.items() if k != "CT-T-001-J1"], key=lambda x: x["seq"]),
                  {"L-A", "L-B"}, "for")[0]["A"]
    ok(it_a["codings"]["K1"]["n_ok"] == "unknown", "R-1 J1: the disputed field stays 'unknown' (S-3)")
    runs["C2"]["codings"]["items"][0] = _item("A", "L-A", "K1")
    ok(st(_rs("Contested", (_settled("for", crits=crit3), runs)))[0][3] == ["C2"],
       "R-1/Q-1: a correction mixing a restored disputed 'yes' with a real change is refused whole (S-3)")
    runs = _deciding("CT-T-001", "for", items=[_item("A", "L-A", "K1"), _item("A2", "L-A", "K2", condition_met="unknown")])
    runs.update(_corr("C1", "2027-07-01", [_item("A", "L-A", "K1"), _item("A2", "L-A", "K2")], 2))
    r = _rs("Contested", (_settled("for"), runs))
    ok(r["basis"] == "R1" and r["rulings"][0]["refused_runs"][0]["reason"].startswith("nothing to apply"),
       "R-2/S-3: a correction that changes nothing reads 'nothing to apply'")
    # ---- v1.10: S-1, a route A run on an R4-base item coding a disputed (or unheld) 'unknown' as 'no' with a real change
    for unheld in ("disputed", "fill"):
        runs = _deciding("CT-T-001", "for")
        b0 = _item("B", "L-B", "K2", sites_ok="unknown") if unheld == "fill" else _item("B", "L-B", "K2")
        runs.update(_chk("W1", "2027-06-01", [b0, _item("B2", "L-B2", "K2")], 2))
        if unheld == "disputed":
            runs.update(_chk("RB", "2027-06-15", [_item("B", "L-B", "K2", sites_ok="unknown")], 3, trigger="route_a"))
        runs.update(_chk("RX", "2027-07-01", [_item("B", "L-B", "K2", sites_ok="no", n_ok="no")], 4, trigger="route_a"))
        r = _rs("Contested", (_settled("for"), runs))
        rr = [x for x in r["rulings"][0]["refused_runs"] if x["run_id"] == "RX"]
        items_ = replay(_settled("for"), dict(runs["CT-T-001-J1"], run_id="CT-T-001-J1"),
                        sorted([dict(v, run_id=k) for k, v in runs.items() if k != "CT-T-001-J1"], key=lambda x: x["seq"]),
                        {"L-A"}, "for")[0]
        ok(len(rr) == 1 and rr[0].get("partial") and items_["B"]["codings"]["K2"]["n_ok"] == "no"
           and items_["B"]["codings"]["K2"]["sites_ok"] == "unknown",
           f"S-1 ({unheld}): a route A run coding an unheld 'unknown' as 'no' applies its real change; the field stays 'unknown'")
    # ---- v1.11: T-1, a route A run recording pooled_new_majority 'no' where the chain holds 'unknown' or none
    for cur in ("unknown",):
        runs = _deciding("CT-T-001", "for")
        runs.update(_chk("W1", "2027-06-01", [_item("B", "L-B", "K2")], 2, pnm={"B": cur} if cur else None))
        runs.update(_chk("RX", "2027-07-01", [_item("B", "L-B", "K2", n_ok="no")], 3, trigger="route_a", pnm={"B": "no"}))
        r = _rs("Contested", (_settled("for"), runs))
        rr = r["rulings"][0]["refused_runs"]
        ok(r["basis"] == "R1" and len(rr) == 1 and rr[0].get("partial") and "pooled_new_majority" in rr[0]["reason"],
           f"T-1 ({cur}): the real change applies (R4 lifts); pooled_new_majority keeps the chain's value, reported")
        runs["RX"]["pooled_new_majority"] = {"B": "yes"}
        ok(_refused(_rs("Contested", (_settled("for"), runs)), "RX") and
           _rs("Contested", (_settled("for"), runs))["basis"] == "R2", f"T-1 ({cur}): raising it to 'yes' refuses the item")
    runs = _deciding("CT-T-001", "for")
    runs.update(_chk("W0", "2027-06-01", [_item("C", "L-C", "K2"), _item("D", "L-D", "K2"), _item("E", "L-E", "K2"),
                                          _item("F", "L-F", "K2", condition_met="unknown")], 2))
    runs.update(_chk("W1", "2027-07-01", [*ms, _item("F", "L-F", "K2")], 3))
    runs.update(_chk("RC", "2027-08-01", [_item("C", "L-C", "K2", n_ok="no")], 4, trigger="route_a"))
    r = _rs("Contested", (_settled("for", crits=k2_3), runs))
    ok(sorted(x["item_id"] for x in r["rulings"][0]["refused_runs"]) == ["M1", "M2", "M3"] and st(r)[0][1] == "superseded",
       "Q-3 H4: a fill that only adds a fresh lineage group is applied, so grouping into runs does not matter")

    print(f"cr1_status selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failures) {fails}; ruling_engine {engine_sha()[:12]}")
    return not fails


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
