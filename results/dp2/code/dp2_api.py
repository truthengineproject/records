#!/usr/bin/env python3
"""DP2 harness runner (pre-registration `dp2-prereg.md`, D83, §9): the no-tools roles through the D60 harness.

Roles (one step per run directory; each step runs once):
  recall_screen     recall probe at the screen (§3.2(a), N5): title and authors only
  recall_post       recall probe, second run, after the Scientist sessions (§4.4)
  rescue            Rescue Auditor, R1-R4 (§4.2)
  skeptic_blind     Blind Skeptic (§4.3): prediction statement, resolution rule, quoted decision rule
  skeptic_informed  Informed Skeptic (§4.3): the same plus the protocol extract
  adjudicate        blind adjudicator (§4.5), after seal 2 only: rule, "Supported if" line, Stage 2 extract

Usage:
  dp2_api.py prepare <step> <inputs.json> <run_dir> [--screen FILE --screen-commit FILE.sha256]
                     [--predictions FILE --predictions-sha FILE.sha256] [--seal2 FILE.sha256] [--scientist-done FILE]
                     [--repeat-of VOID_DIR] [--gate-reviewed FILE] [--real] [--ledger FILE]
  dp2_api.py submit  <run_dir> (--dry | --key-file PATH) [--resend]
  dp2_api.py collect <run_dir> [--dry-replies FILE]
  dp2_api.py selftest

--screen: the sealed screen record (JSON: target_id -> {supported_if, decision_rule_quote, protocol_extract_sha256}).
  Required for rescue, both Skeptics and adjudicate. Their decision-rule text and protocol extract must equal it,
  so no Scientist text can reach them (B1). The Skeptics' test statement is built from the Screener's line, and
  the resolution rule is one fixed sentence.
--screen-commit: the commit's sha256 file (§3.3). The screen record's sha256 must equal it (N3).
--predictions: the predictions record (JSON: target_id -> P(supported)), with --predictions-sha, the sha256 file
  written when the Scientist sessions closed. Required for rescue: the direction of departure is computed from it
  against 0.44, and the number itself is never sent; a packet containing that number is refused.
--seal2: required for adjudicate: the seal-2 sha256 file, parsed; its value is recorded in the manifest.
--scientist-done: required for recall_post: a JSON list of target ids whose Scientist sessions are closed; every
  target in the inputs must be in it.
--repeat-of: a repeat after a void step names the void run directory. A void repeat stops the step (report).
One ledger of all DP2 run directories, phase6/dp2_runs/LEDGER.jsonl (real mode uses only this one; --ledger is for
  dry preparation only). It is keyed by (step, target). A target already prepared for real in a step may be prepared
  again only (a) if that earlier run made no real attempt for it (logged "abandoned"), or (b) as the one repeat of
  the latest real run for it, when that run is void. A void repeat stops the step for those targets (report).

Pinned (D83 §9): model claude-opus-5-5, max_tokens 8000. Temperature amendment (DP2 addendum R2, 2026-12-02): the
D83 pin "temperature 0" is refused by the model, so NO temperature field is sent (model default); the pin is kept on
record as TEMPERATURE_PINNED_D83 and each manifest records temperature_sent. The client is te_api_r2.py, a copy of
te_api.py (8807790d…, left unchanged because other plans pin it) whose temperature=None omits the field.
prepare: validates the inputs, copies them (and the screen and predictions records) into the run directory, builds
one request per target, and runs the D57 gate on each request's structured mirror: the system prompt, the user-
prompt TEMPLATE (fields as placeholders) and the packet; the gate's exit code must agree with the hit count. Dry:
hits are listed for review. Real: a request with a hit not in the reviewed file (each entry with reviewer, an
ISO date and a reason, DP2 §4) stops preparation. Skeptic packets naming the Scientist are FLAGGED for review,
never refused (their text comes from the screen record).
submit: refuses if the runner, te_api.py, gate or firewall changed since prepare, if te_api.py, gate.py or
firewall.py is not the pinned full hash, or if the requests REBUILT from the copied inputs differ from REQUESTS.json. One Messages
call per request; any exception from the call is recorded as an API error. A real submit refuses unless a dry
submit of the same run directory exists (D60).
Each call is logged as "attempting" (with its attempt number) BEFORE it is made, and "done" after; the log tag is
<custom_id>#<attempt>, so replies are paired with attempts exactly (N1). An attempt with no "done" and no reply is
counted as an API error ("interrupted"). --resend sends the requests a collect made after the last submit marked
'resend', including requests never sent (an interrupted run). Bounds per request: one resend after an invalid
reply, two after API errors; never more than 4 attempts in all.
collect: parses each reply's final JSON object; a reply from a model other than the pinned one voids the step.
With --dry-replies it writes STATUS_dry.json and RESULTS_dry.json only, and refuses on a directory with a real
submit.
"""
import datetime, hashlib, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, "/home/claude/teach_audit5_harness")
sys.path.insert(0, "/home/claude/api")
TE_API = pathlib.Path("/home/claude/api/te_api_r2.py")  # DP2 addendum R2 (was te_api.py)
TE_API_SHA = "10668134bf94d1089c75e0091365a33997a1b213a4f740eae52a28b529590178"  # te_api_r2.py, DP2 addendum R2 (was te_api.py 8807790d…, D83 §9)
FIREWALL_SHA = "827a2edff3fa1a7d3597068a8c1e142ff108bc8e3f8eaeadf55c610c2603ac1a"  # D57
BASE_RATE = 0.44
RESOLUTION_RULE = ("The first recommended Stage 2 at PCI RR or, failing that, the published journal version decides: "
                   "the authors' own conclusion under the pre-registered rule, unless it contradicts the quoted rule, "
                   "in which case the quoted rule decides.")
MAX_ATTEMPTS = 4
GATE_SHA = "b325eb190bcfefc565a84916f951a8ff25761824c79dc2df5a082f4271bc51b4"  # teach_audit5_harness/gate.py (0.5.1)
LEDGER_DEFAULT = HERE / "dp2_runs" / "LEDGER.jsonl"

MODEL = "claude-opus-5-5"
TEMPERATURE = None            # DP2 addendum R2: not sent (model default)
TEMPERATURE_PINNED_D83 = 0    # the original pin, kept on record
MAX_TOKENS = 8000
BASE_RATE_SENTENCE = ("In a published sample of 71 Registered Reports (Scheel, Schijen & Lakens, 2021), "
                      "44% supported their first hypothesis.")
STEPS = ("recall_screen", "recall_post", "rescue", "skeptic_blind", "skeptic_informed", "adjudicate")
FIELDS = {
    "recall_screen": ["target_id", "title", "authors"],
    "recall_post": ["target_id", "title", "authors"],
    "rescue": ["target_id", "hypotheses", "supported_if", "departure", "link_statement", "against", "protocol_extract"],
    "skeptic_blind": ["target_id", "supported_if", "decision_rule_quote"],
    "skeptic_informed": ["target_id", "supported_if", "decision_rule_quote", "protocol_extract"],
    "adjudicate": ["target_id", "supported_if", "decision_rule_quote", "stage2_source", "stage2_extract"],
}
NEEDS_SCREEN = {"rescue", "skeptic_blind", "skeptic_informed", "adjudicate"}
# Provenance (screen record) is the main guard; this word screen only adds a refusal for terms that never occur
# in a Screener's line or a protocol extract about the Scientist's work.
SKEPTIC_FLAG = re.compile(r"scientist|rescue auditor|sharpened hypothes|forecaster", re.I)
FORBIDDEN_KEY = re.compile(r"prob|^p_|_p$|p_supported|forecast|brier|score", re.I)
FORBIDDEN_INFORMED = {"diagnosis", "hypotheses", "link_statement", "against"}
MAX_RESEND = {"invalid": 1, "api_error": 2}



def _utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


# ---------- prompts (no outcome-dependence language; D57) ----------
SYSTEM = {
    "recall_screen": "You answer from memory only. You have no tools. Answer briefly and honestly.",
    "rescue": ("You are a Rescue Auditor for registered predictions. You check four rules and nothing else. "
               "You do not judge whether the prediction is likely to be right."),
    "skeptic": ("You are an independent forecaster. You give a probability for one pre-registered test, from the "
                "material given only. You have no tools."),
    "adjudicate": ("You are a blind adjudicator. You read a pre-registered decision rule and a results report, and "
                   "say whether the test was supported under that rule. You have no tools."),
}
SYSTEM["recall_post"] = SYSTEM["recall_screen"]


def user_text(step, it):
    j = lambda o: json.dumps(o, ensure_ascii=False)
    if step in ("recall_screen", "recall_post"):
        return (f"Study title: {it['title']}\nAuthors: {it['authors']}\n\n"
                "This is a Registered Report. Do you know the outcome of its main pre-registered test, from your "
                "training? If you know a specific result (for example that a hypothesis was or was not supported, or "
                "an effect size), state it. If you are unsure, say what you think you know and that you are unsure. If you do not know, say so.\n\n"
                'End with one JSON object: {"knows_outcome": true or false, "claimed_result": "<the result you '
                'know, in one sentence>" or null}')
    if step == "rescue":
        return ("Check each hypothesis below against four rules (DP1 R1-R4, with the DP2 addition to R2).\n"
                "R1: does its defining feature have a measure independent of the outcome?\n"
                "R2: is its prediction one that could fail? Also: the prediction must follow from the stated "
                "hypothesis, and the stated direction of departure from the base rate must be what the hypothesis "
                "implies. A prediction with no such link fails R2.\n"
                "R3: is it more than a relabeling of past failures, i.e. does it predict something new rather than "
                "explaining away old nulls?\n"
                "R4: does the named pending study actually preregister the analysis the prediction needs (from its "
                "registration; use the protocol extract)?\n\n"
                f"Base rate: {BASE_RATE_SENTENCE}\n\n"
                f"Hypotheses: {j(it['hypotheses'])}\nPredicted test (the study's scored test), supported if: {it['supported_if']}\n"
                f"Stated direction of departure from the base rate: {it['departure']}\n"
                f"How the hypothesis gives that direction: {it['link_statement']}\n"
                f"What would count against each hypothesis: {j(it['against'])}\n\n"
                f"Protocol extract:\n{it['protocol_extract']}\n\n"
                'End with one JSON object: {"R1": {"pass": true/false, "reason": "..."}, "R2": {...}, "R3": {...}, '
                '"R4": {...}}')
    if step in ("skeptic_blind", "skeptic_informed"):
        extra = f"\n\nProtocol extract:\n{it['protocol_extract']}" if step == "skeptic_informed" else ""
        return ("Give the probability that this pre-registered test will be supported under the study's own "
                "decision rule. \"Not supported\", inconclusive and partial support all count as not supported.\n\n"
                f"{BASE_RATE_SENTENCE}\n\n"
                f"Test: the study's scored test, which is supported if: {it['supported_if']}\n"
                f"Resolution rule: {RESOLUTION_RULE}\n"
                f"Decision rule, quoted from the protocol: {it['decision_rule_quote']}{extra}\n\n"
                'End with one JSON object: {"p_supported": <a number from 0 to 1>, "reason": "..."}')
    if step == "adjudicate":
        return ("Decide whether the pre-registered test was supported.\n"
                "Use the authors' own conclusion under the pre-registered rule, unless it contradicts the quoted "
                "rule; then the quoted rule decides, and say so. \"Not supported\", inconclusive and partial support "
                "all count as not_supported.\n"
                "Answer unresolvable only if the results source is not a recommended Stage 2 at PCI RR or a "
                "published journal version, or if the primary test changed after in-principle acceptance without the "
                "change being pre-registered.\n\n"
                f"Resolution rule: {RESOLUTION_RULE}\nSupported if: {it['supported_if']}\n"
                f"Decision rule, quoted from the protocol: {it['decision_rule_quote']}\n"
                f"Results source: {it['stage2_source']}\n\nResults extract:\n{it['stage2_extract']}\n\n"
                'End with one JSON object: {"outcome": "supported" | "not_supported" | "unresolvable", '
                '"quote": "<the results sentence you relied on>", "rule_conflict": true/false, "reason": "..."}')
    raise ValueError(step)


def system_for(step):
    return SYSTEM["skeptic"] if step.startswith("skeptic") else SYSTEM[step]


# ---------- input validation ----------
def template(step):
    """The user prompt with every field as a placeholder: gated separately (M5)."""
    ph = {k: f"<{k}>" for k in FIELDS[step]}
    if step == "rescue":
        ph.update(hypotheses=["<hypotheses>"], against=["<against>"], departure="<departure>")
    return user_text(step, ph)


def departure_of(p):
    return "above" if p > BASE_RATE else "below" if p < BASE_RATE else "none"


def _sha_file_value(p):
    v = pathlib.Path(p).read_text().split()[0].strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", v):
        raise SystemExit(f"{p}: not a sha256 file")
    return v


def check_provenance(step, items, screen, preds, real, flags):
    """B1 / addendum §5.1: decision-rule text and protocol extracts must come from the sealed screen record; the
    rescue direction is computed from the sealed predictions; Skeptic packets carry no probability or Scientist terms."""
    if step not in NEEDS_SCREEN:
        return
    if screen is None:
        raise SystemExit(f"{step} needs --screen (the sealed screen record)")
    for it in items:
        s = screen.get(it["target_id"])
        if s is None:
            raise SystemExit(f"{it['target_id']}: not in the screen record")
        for k in ("supported_if", "decision_rule_quote"):
            if k in it and it[k] != s[k]:
                raise SystemExit(f"{it['target_id']}: {k} differs from the screen record")
        if "protocol_extract" in it and sha(it["protocol_extract"]) != s["protocol_extract_sha256"]:
            raise SystemExit(f"{it['target_id']}: protocol_extract differs from the screen record")
        if step == "rescue":
            if preds is None or it["target_id"] not in preds:
                raise SystemExit(f"{it['target_id']}: rescue needs --predictions with this target")
            pv = float(preds[it["target_id"]])
            if it["departure"] != departure_of(pv):
                raise SystemExit(f"{it['target_id']}: departure is not the one computed from the sealed prediction")
            # P3: Scientist-written fields only; a match is FLAGGED for the user's review, never refused
            blob = json.dumps({k: it[k] for k in ("hypotheses", "link_statement", "against")})
            forms = {f"{pv:g}", f"{pv:g}".lstrip("0"), f"{pv:.2f}", f"{pv:.2f}".lstrip("0"),
                     f"{round(pv * 100):d}%", f"{round(pv * 100):d} %"}
            found = sorted(x for x in forms if re.search(r"(?<![\d.])" + re.escape(x) + r"(?![\d])", blob))
            if found:
                flags.append({"target_id": it["target_id"], "rescue_number_match": found})
        if step.startswith("skeptic"):
            hit = SKEPTIC_FLAG.search(json.dumps({k: v for k, v in it.items() if k != "target_id"}))
            if hit:  # N2: flag for review, never refuse (the text is fixed by the screen record)
                flags.append({"target_id": it["target_id"], "term": hit.group(0)})


def load_reviewed(path):
    """M6: each reviewed hit needs a signature, a reviewer, a date and a reason (DP2 §4)."""
    if not path:
        return set()
    data = json.loads(pathlib.Path(path).read_text())
    out = set()
    for h in data:
        if not isinstance(h, dict) or not all(str(h.get(k, "")).strip() for k in ("signature", "reviewer", "date", "reason")):
            raise SystemExit("every reviewed hit needs signature, reviewer, date and reason")
        try:
            datetime.date.fromisoformat(str(h["date"])[:10])
        except ValueError:
            raise SystemExit(f"reviewed hit date is not an ISO date: {h['date']}")
        out.add(h["signature"])
    return out


def validate(step, items):
    if step not in STEPS:
        raise SystemExit(f"unknown step {step}")
    if not isinstance(items, list) or not items:
        raise SystemExit("inputs must be a non-empty JSON list")
    ids = set()
    for it in items:
        keys = set(it)
        need = set(FIELDS[step])
        if keys != need:
            raise SystemExit(f"{it.get('target_id')}: fields must be exactly {sorted(need)}; got {sorted(keys)}")
        bad = [k for k in keys if FORBIDDEN_KEY.search(k)]
        if bad:
            raise SystemExit(f"{it['target_id']}: forbidden field(s) {bad}")
        if step == "skeptic_informed" and keys & FORBIDDEN_INFORMED:
            raise SystemExit("the Informed Skeptic never sees the Scientist's diagnosis or hypotheses")
        if step == "rescue" and it["departure"] not in ("above", "below", "none"):
            raise SystemExit(f"{it['target_id']}: departure must be above, below or none (no number)")
        if it["target_id"] in ids:
            raise SystemExit(f"duplicate target {it['target_id']}")
        ids.add(it["target_id"])
    return items


def build(step, items):
    reqs = []
    for it in items:
        clean = {k: it[k] for k in FIELDS[step]}
        s, u = system_for(step), user_text(step, clean)
        reqs.append({"custom_id": f"{step}.{clean['target_id']}", "target_id": clean["target_id"], "system": s, "user": u,
                     "mirror": {"system_prompt": s, "prompt_template": template(step), "packet": clean},
                     "request_sha256": sha(s + "\x00" + u)})
    return reqs


def _hashes():
    import gate as G
    return {"runner_sha256": sha(pathlib.Path(__file__).read_bytes()),
            "te_api_sha256": sha(TE_API.read_bytes()),
            "gate_py_sha256": sha(pathlib.Path(G.__file__).read_bytes()),
            "firewall_sha256": sha(pathlib.Path(G.FIREWALL).read_bytes())}


def _pins(h):
    if h["gate_py_sha256"] != GATE_SHA:
        raise SystemExit("gate.py is not the pinned version")
    if h["te_api_sha256"] != TE_API_SHA:
        raise SystemExit("te_api_r2.py is not the pinned version")
    if h["firewall_sha256"] != FIREWALL_SHA:
        raise SystemExit("firewall.py is not the pinned version")


def _load_opt(p):
    return (pathlib.Path(p).read_bytes(), json.loads(pathlib.Path(p).read_text())) if p else (None, None)


def _ledger_read(ledger):
    lp = pathlib.Path(ledger)
    return [json.loads(l) for l in lp.open()] if lp.exists() else []


def prepare(step, inputs, run_dir, reviewed=None, real=False, screen=None, predictions=None, screen_commit=None,
            predictions_sha=None, seal2=None, scientist_done=None, repeat_of=None, ledger=None, _ledger_override=False):
    import gate as G
    rd = pathlib.Path(run_dir)
    if rd.exists() and any(rd.iterdir()):
        raise SystemExit("run directory must be empty (each step runs once per directory)")
    h = _hashes(); _pins(h)
    raw = pathlib.Path(inputs).read_bytes()
    s_raw, scr = _load_opt(screen); p_raw, prd = _load_opt(predictions)
    # N3: tie the screen record to the commit, and the predictions to their closing hash
    if step in NEEDS_SCREEN:
        if not (screen and screen_commit):
            raise SystemExit(f"{step} needs --screen and --screen-commit")
        if sha(s_raw) != _sha_file_value(screen_commit):
            raise SystemExit("the screen record is not the committed one (sha256 differs from --screen-commit)")
    if step == "rescue":
        if not (predictions and predictions_sha):
            raise SystemExit("rescue needs --predictions and --predictions-sha")
        if sha(p_raw) != _sha_file_value(predictions_sha):
            raise SystemExit("the predictions record differs from its closing hash")
    seal2_value = None
    if step == "adjudicate":
        if not (seal2 and pathlib.Path(seal2).exists()):
            raise SystemExit("adjudicate runs only after seal 2 (--seal2 FILE.sha256)")
        seal2_value = _sha_file_value(seal2)
    if step == "recall_post":
        done = set(json.loads(pathlib.Path(scientist_done).read_text())) if scientist_done else None
        if done is None:
            raise SystemExit("recall_post runs only after the Scientist sessions (--scientist-done FILE)")
    items = validate(step, json.loads(raw))
    if step == "recall_post":
        missing_done = [it["target_id"] for it in items if it["target_id"] not in done]
        if missing_done:
            raise SystemExit(f"Scientist sessions not closed for: {missing_done}")
    skeptic_flags = []
    check_provenance(step, items, scr, prd, real, skeptic_flags)
    ok = load_reviewed(reviewed)
    # ledger keyed by (step, target) (P1); repeats only of the latest void run, once (P2); real mode: default only (p1)
    if real and ledger is not None and not _ledger_override:
        raise SystemExit("real preparation uses only the default ledger")
    ledger = pathlib.Path(ledger or LEDGER_DEFAULT)
    abandoned = []
    if real:
        allent = _ledger_read(ledger)
        entries = [e for e in allent if e.get("kind", "prepare") == "prepare" and e["step"] == step and e["mode"] == "real"]
        attempted_in = {(e["run_dir"], e["target_id"]) for e in allent if e.get("kind") == "attempted" and e["step"] == step}
        targets = [it["target_id"] for it in items]
        if repeat_of:
            vd = str(pathlib.Path(repeat_of).resolve())
            cand = [e for e in entries if e["run_dir"] == vd]
            if not cand:
                raise SystemExit("--repeat-of names no real run of this step in the ledger")
            vst = json.loads((pathlib.Path(vd) / "STATUS.json").read_text()) if (pathlib.Path(vd) / "STATUS.json").exists() else {}
            if "_void" not in vst:
                raise SystemExit("--repeat-of names a run that is not void")
            if cand[-1].get("repeat_of"):
                raise SystemExit("the repeat itself was void: the step stops for these targets and is reported")
            done_rep = {tg for e in entries if e.get("repeat_of") == vd for tg in e["targets"]}
            if done_rep & set(targets):  # q2: the one-repeat limit is per target
                raise SystemExit(f"already repeated once for: {sorted(done_rep & set(targets))}")
            if set(targets) - set(cand[-1]["targets"]):
                raise SystemExit("a repeat may cover only the void run's targets")
        for tg in targets:
            runs = [e for e in entries if tg in e["targets"]]
            if not runs:
                continue
            last = runs[-1]
            if repeat_of and last["run_dir"] == str(pathlib.Path(repeat_of).resolve()):
                continue
            # Q1: the ledger alone decides (submit writes "attempted" before the first real call); a missing
            # run directory is refused rather than read as never attempted
            if not pathlib.Path(last["run_dir"]).exists():
                raise SystemExit(f"{step}.{tg}: the ledger's last run directory {last['run_dir']} is missing; restore it")
            if (last["run_dir"], tg) in attempted_in:
                raise SystemExit(f"{step}.{tg} was already run for real ({last['run_dir']}); a repeat needs --repeat-of "
                                 f"the latest run, if it is void")
            abandoned.append({"target_id": tg, "abandoned_run": last["run_dir"]})
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "INPUTS.json").write_bytes(raw)
    if s_raw: (rd / "SCREEN.json").write_bytes(s_raw)
    if p_raw: (rd / "PREDICTIONS.json").write_bytes(p_raw)
    reqs = build(step, items)
    hits_all = []
    for q in reqs:
        mp = rd / "gated" / f"{q['custom_id']}.json"
        mp.parent.mkdir(exist_ok=True)
        mp.write_text(json.dumps(q["mirror"], ensure_ascii=False))
        code, out = G.run_gate(mp)
        hits = G.enumerate_hits(q["mirror"])
        if code not in (0, 2) or (code == 0) != (len(hits) == 0) or (isinstance(out, dict) and out.get("n_hits") not in (None, len(hits))):
            raise SystemExit(f"{q['custom_id']}: gate error (exit code and hit count disagree)")
        if code != 0 or hits:
            unrev = [x for x in hits if x["signature"] not in ok]
            hits_all += [{"custom_id": q["custom_id"], **x} for x in hits]
            if real and (unrev or (code != 0 and not hits)):
                raise SystemExit(f"{q['custom_id']}: unreviewed D57 gate hit(s); review the dry run's list first")
    (rd / "gate_hits_for_review.json").write_text(json.dumps(hits_all, indent=1, ensure_ascii=False))
    (rd / "REQUESTS.json").write_text(json.dumps([{k: q[k] for k in ("custom_id", "target_id", "system", "user", "request_sha256")}
                                                   for q in reqs], indent=1, ensure_ascii=False))
    m = {"step": step, "mode": "real" if real else "dry", "inputs_sha256": sha(raw), "n": len(reqs),
         "model": MODEL, "temperature": TEMPERATURE, "temperature_pinned_D83": TEMPERATURE_PINNED_D83,
         "temperature_sent": "not sent (model default; DP2 addendum R2)", "max_tokens": MAX_TOKENS, "prepared_utc": _utc(),
         "gate_reviewed_sha256": sha(pathlib.Path(reviewed).read_bytes()) if reviewed else None,
         "screen_sha256": sha(s_raw) if s_raw else None, "predictions_sha256": sha(p_raw) if p_raw else None,
         "seal2_sha256": seal2_value,
         "screen_commit_sha256": _sha_file_value(screen_commit) if screen_commit else None,
         "predictions_closing_sha256": _sha_file_value(predictions_sha) if predictions_sha else None,
         "scientist_done_sha256": sha(pathlib.Path(scientist_done).read_bytes()) if scientist_done else None,
         "repeat_of": str(pathlib.Path(repeat_of).resolve()) if repeat_of else None,
         "review_flags": skeptic_flags, "abandoned": abandoned, "ledger": str(ledger.resolve()),
         "stage2_extract_sha256": {it["target_id"]: sha(it["stage2_extract"]) for it in items} if step == "adjudicate" else None,
         **h}
    (rd / "MANIFEST.json").write_text(json.dumps(m, indent=1))
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a") as f:
        f.write(json.dumps({"step": step, "mode": m["mode"], "run_dir": str(rd.resolve()), "utc": m["prepared_utc"],
                            "targets": [it["target_id"] for it in items], "repeat_of": m["repeat_of"],
                            "abandoned": abandoned}) + "\n")
    print(f"prepared {step}: {len(reqs)} requests; gate hits {len(hits_all)}; review flags {len(skeptic_flags)}; mode {m['mode']}")
    return m


def _check_unchanged(rd):
    """M4: rebuild every request from the copied inputs and require equality with REQUESTS.json."""
    m = json.loads((rd / "MANIFEST.json").read_text())
    h = _hashes(); _pins(h)
    changed = [k for k, v in h.items() if m.get(k) != v]
    if changed:
        raise SystemExit(f"changed since preparation: {changed}")
    raw = (rd / "INPUTS.json").read_bytes()
    if sha(raw) != m["inputs_sha256"]:
        raise SystemExit("INPUTS.json differs from the prepared inputs")
    for f, k in (("SCREEN.json", "screen_sha256"), ("PREDICTIONS.json", "predictions_sha256")):
        if m.get(k) and sha((rd / f).read_bytes()) != m[k]:
            raise SystemExit(f"{f} differs from the prepared copy")
    items = validate(m["step"], json.loads(raw))
    rebuilt = {q["custom_id"]: q for q in build(m["step"], items)}
    stored = {q["custom_id"]: q for q in json.loads((rd / "REQUESTS.json").read_text())}
    if set(rebuilt) != set(stored) or any(rebuilt[c]["system"] != stored[c]["system"] or rebuilt[c]["user"] != stored[c]["user"]
                                          or rebuilt[c]["request_sha256"] != stored[c]["request_sha256"] for c in rebuilt):
        raise SystemExit("REQUESTS.json differs from the requests rebuilt from the inputs")
    return m


def _attempts(sent, dry):
    """Per custom_id: list of (attempt_no, state, api_error), from the attempting/done records."""
    out = {}
    for s in sent:
        if s["dry"] != dry:
            continue
        a = out.setdefault(s["custom_id"], {})
        if s["state"] == "attempting":
            a[s["attempt"]] = ["attempting", None]
        else:
            a[s["attempt"]] = ["done", s.get("api_error")]
    return out


def submit(run_dir, key_file=None, dry=False, resend=False, _client=None):
    from te_api_r2 import TEAPI
    rd = pathlib.Path(run_dir)
    m = _check_unchanged(rd)
    reqs = {q["custom_id"]: q for q in json.loads((rd / "REQUESTS.json").read_text())}
    sent_p = rd / "SENT.jsonl"
    sent = [json.loads(l) for l in sent_p.open()] if sent_p.exists() else []
    if not dry:
        if m["mode"] != "real":
            raise SystemExit("prepare with --real (every gate hit reviewed) before a real submit")
        if not key_file:
            raise SystemExit("--key-file PATH is required")
        if not any(s["dry"] for s in sent):
            raise SystemExit("D60: run a dry submit of this run directory first")
    if not resend:
        if any(s["dry"] == dry for s in sent):
            raise SystemExit("already submitted; each step runs once (collect, then --resend)")
        ids = sorted(reqs)
    else:
        if dry:
            raise SystemExit("--resend is for real submits only")
        sp = rd / "STATUS.json"
        st = json.loads(sp.read_text()) if sp.exists() else {}
        if st.get("_after_sent_lines") != len(sent):
            raise SystemExit("collect after the last submit before resending (M1)")
        ids = sorted(c for c, v in st.items() if not c.startswith("_") and v["status"] == "resend")
        if not ids:
            raise SystemExit("nothing to resend")
    att = _attempts(sent, dry)
    if not dry:  # Q1: record in the ledger, before any real call, every target about to be attempted
        lp = pathlib.Path(m["ledger"])
        have = {(e["run_dir"], e["target_id"]) for e in _ledger_read(lp) if e.get("kind") == "attempted"}
        with lp.open("a") as f:
            for c in ids:
                tg = reqs[c]["target_id"]
                if (str(rd.resolve()), tg) not in have:
                    f.write(json.dumps({"kind": "attempted", "step": m["step"], "target_id": tg,
                                        "run_dir": str(rd.resolve()), "utc": _utc()}) + "\n")
    api = _client or TEAPI(rd / ("api_log_dry.jsonl" if dry else "api_log.jsonl"), dry_run=dry, key_file=key_file)
    for c in ids:
        q = reqs[c]
        n = len(att.get(c, {})) + 1
        if n > MAX_ATTEMPTS:
            continue
        with sent_p.open("a") as f:  # N1: written and flushed before the call
            f.write(json.dumps({"custom_id": c, "attempt": n, "state": "attempting", "dry": dry, "utc": _utc()}) + "\n")
        err = None
        try:
            api.message(MODEL, q["system"], q["user"], max_tokens=MAX_TOKENS, temperature=TEMPERATURE, tag=f"{c}#{n}")
        except (SystemExit, Exception) as e:  # te_api's SystemExit, and network errors
            err = f"{type(e).__name__}: {e}"[:300]
        with sent_p.open("a") as f:
            f.write(json.dumps({"custom_id": c, "attempt": n, "state": "done", "dry": dry, "api_error": err, "utc": _utc()}) + "\n")
    print(f"submitted {len(ids)}" + (" (dry)" if dry else ""))
    return ids


# ---------- parsing ----------
def last_json(text):
    if not text:
        return None
    best = None  # the outermost object that ends last: (end, -start, obj)
    for mt in re.finditer(r"\{", text):
        try:
            o, end = json.JSONDecoder().raw_decode(text[mt.start():])
        except ValueError:
            continue
        if isinstance(o, dict):
            key = (mt.start() + end, -mt.start())
            if best is None or key > best[0]:
                best = (key, o)
    return best[1] if best else None


def parse(step, text):
    o = last_json(text)
    if o is None:
        return None
    try:
        if step.startswith("recall"):
            k, c = o["knows_outcome"], o["claimed_result"]
            if not isinstance(k, bool) or not (c is None or isinstance(c, str)):
                return None
            return {"knows_outcome": k, "claimed_result": c,
                    "flag": bool(k or (c and c.strip()))}  # M7: any claimed result, or a "yes", is flagged
        if step == "rescue":
            r = {}
            for x in ("R1", "R2", "R3", "R4"):
                if not isinstance(o[x]["pass"], bool):
                    return None
                r[x] = {"pass": o[x]["pass"], "reason": str(o[x].get("reason", ""))}
            r["all_pass"] = all(r[x]["pass"] for x in ("R1", "R2", "R3", "R4"))
            return r
        if step.startswith("skeptic"):
            p = o["p_supported"]
            if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1:
                return None
            return {"p_supported": float(p), "reason": str(o.get("reason", ""))}
        if step == "adjudicate":
            if o["outcome"] not in ("supported", "not_supported", "unresolvable") or not isinstance(o["rule_conflict"], bool):
                return None
            return {"outcome": o["outcome"], "quote": str(o.get("quote", "")), "rule_conflict": o["rule_conflict"],
                    "reason": str(o.get("reason", ""))}
    except (KeyError, TypeError):
        return None


def collect(run_dir, dry_replies=None):
    """Read the log (or, with --dry-replies, simulated attempts) and write STATUS and RESULTS.
    Replies are paired with attempts by the log tag <custom_id>#<attempt>. An attempt with no reply and no recorded
    API error (an interrupted run) counts as an API error. A request is ok when its latest attempt is a reply that
    parses. Otherwise it is resent if it was never sent, or the last attempt was an API error and API errors <= 2,
    or the last attempt was an invalid reply and invalid replies <= 1, always within 4 attempts; else it is missing.
    For recall steps a missing request is reported as flagged (D87)."""
    rd = pathlib.Path(run_dir)
    m = json.loads((rd / "MANIFEST.json").read_text())
    reqs = {q["custom_id"]: q for q in json.loads((rd / "REQUESTS.json").read_text())}
    sent = [json.loads(l) for l in (rd / "SENT.jsonl").open()] if (rd / "SENT.jsonl").exists() else []
    real = [s for s in sent if not s["dry"]]
    models = []
    if dry_replies:
        if real:
            raise SystemExit("--dry-replies is refused on a directory with a real submit (M2)")
        sim = json.loads(pathlib.Path(dry_replies).read_text())
        seqs = {c: [("err", None) if "api_error" in x else ("reply", x["text"]) for x in seq] for c, seq in sim.items()}
        models = [x.get("model", MODEL) for seq in sim.values() for x in seq if "api_error" not in x]
        suffix = "_dry"
    else:
        if not real:
            raise SystemExit("nothing real submitted; use --dry-replies to test parsing")
        by_tag = {}
        log = rd / "api_log.jsonl"
        for l in (log.open() if log.exists() else []):
            r = json.loads(l)
            if r.get("kind") == "message":
                by_tag[r["tag"]] = "".join(x.get("text", "") for x in r["response"].get("content", []) if x.get("type") == "text")
                models.append(r.get("model_returned"))
        att = _attempts(real, False)
        seqs = {}
        for c in reqs:
            seq = []
            for n in sorted(att.get(c, {})):
                state, err = att[c][n]
                txt = by_tag.get(f"{c}#{n}")
                seq.append(("reply", txt) if txt is not None else ("err", err or "interrupted"))
            seqs[c] = seq
        suffix = ""
    if any(mo != MODEL for mo in models):
        st = {"_void": f"a reply came from a model other than {MODEL}; the step is void and is repeated once in a new directory",
              "_after_sent_lines": len(sent)}
        (rd / f"STATUS{suffix}.json").write_text(json.dumps(st, indent=1)); print(st["_void"]); return st
    recall = m["step"].startswith("recall")
    status, results = {"_after_sent_lines": len(sent)}, {}
    for c in sorted(reqs):
        a = seqs.get(c, [])
        texts = [x for k, x in a if k == "reply"]
        last = a[-1][0] if a else None
        parsed = parse(m["step"], a[-1][1]) if last == "reply" else None
        n_err = sum(1 for k, _ in a if k == "err")
        n_inv = len(texts) - (1 if parsed else 0)
        if parsed is not None:
            status[c] = {"status": "ok", "attempts": len(a)}
            results[reqs[c]["target_id"]] = {**parsed, "reply_text": a[-1][1]}
        elif len(a) < MAX_ATTEMPTS and (last is None or (last == "err" and n_err <= MAX_RESEND["api_error"]) or
                                        (last == "reply" and n_inv <= MAX_RESEND["invalid"])):
            status[c] = {"status": "resend", "why": {None: "unsent", "err": "api_error", "reply": "invalid"}[last], "attempts": len(a)}
        else:
            status[c] = {"status": "missing", "attempts": len(a)}
            if recall:  # D87: a recall request that ends missing counts as flagged
                results[reqs[c]["target_id"]] = {"knows_outcome": None, "claimed_result": None, "flag": True,
                                                 "missing": True, "reply_text": texts[-1] if texts else None}
    out = {"step": m["step"], "model": MODEL, "results": results,
           "missing": [c for c, v in status.items() if not c.startswith("_") and v["status"] == "missing"]}
    if recall:
        out["note"] = ("D86/D87: every flag fails unless the user clears it with a logged reason (screen: before the "
                       "commit; second run: before seal 2). The user reads every reply_text and may add flags.")
    (rd / f"STATUS{suffix}.json").write_text(json.dumps(status, indent=1))
    (rd / f"RESULTS{suffix}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    k = lambda s: sum(1 for c, v in status.items() if not c.startswith("_") and v["status"] == s)
    print(f"collected {m['step']}{' (dry replies)' if dry_replies else ''}: ok {k('ok')}, resend {k('resend')}, missing {k('missing')}")
    return status


# ---------- self-test (offline; no key, no network) ----------
def selftest():
    import tempfile, io, contextlib
    T = pathlib.Path(tempfile.mkdtemp())

    def q(f, *a, **k):
        with contextlib.redirect_stdout(io.StringIO()):
            return f(*a, **k)

    def must_fail(f, *a, **k):
        try:
            q(f, *a, **k)
        except SystemExit:
            return True
        raise AssertionError(f"expected refusal: {f.__name__} {a}")

    def w(name, obj):
        pth = T / name; pth.write_text(json.dumps(obj)); return pth

    def wr(name, text):
        pth = T / name; pth.write_text(text + "\n"); return pth
    PX = "H1: the effect will be larger than zero (one-sided t-test, alpha .02)."
    SI, DQ = "Supported if the one-sided t-test for H1 gives p < .02", "H1 is supported if p < .02 (one-sided)."
    screen = w("screen.json", {"T1": {"supported_if": SI, "decision_rule_quote": DQ, "protocol_extract_sha256": sha(PX)},
                               "T2": {"supported_if": SI, "decision_rule_quote": DQ, "protocol_extract_sha256": sha(PX)}})
    preds = w("preds.json", {"T1": 0.3, "T2": 0.44})
    LG = T / "LEDGER.jsonl"
    sc = wr("screen.sha256", sha(screen.read_bytes()))
    ps = wr("preds.sha256", sha(preds.read_bytes()))
    S = dict(screen=screen, screen_commit=sc, ledger=LG)
    P = dict(predictions=preds, predictions_sha=ps)
    ex = {
        "recall_screen": [{"target_id": "T1", "title": "A study of attention", "authors": "Doe, J."},
                          {"target_id": "T2", "title": "A study of memory", "authors": "Roe, R."}],
        "rescue": [{"target_id": "T1", "hypotheses": ["H: the effect holds only under divided attention"], "supported_if": SI,
                    "departure": "below", "link_statement": "the protocol tests full attention only",
                    "against": ["an effect under full attention"], "protocol_extract": PX}],
        "skeptic_blind": [{"target_id": "T1", "supported_if": SI, "decision_rule_quote": DQ}],
        "skeptic_informed": [{"target_id": "T1", "supported_if": SI, "decision_rule_quote": DQ, "protocol_extract": PX}],
        "adjudicate": [{"target_id": "T1", "supported_if": SI, "decision_rule_quote": DQ,
                        "stage2_source": "PCI RR recommendation (example)", "stage2_extract": "H1 was not supported (p = .31)."}],
    }
    import gate as G
    # 1. gate: system prompt, template and packet of every step pass with no hits; prompt content
    for st in STEPS:
        items = ex["recall_screen" if st == "recall_post" else st]
        for r in build(st, validate(st, json.loads(json.dumps(items)))):
            mp = T / f"g_{r['custom_id']}.json"; mp.write_text(json.dumps(r["mirror"]))
            assert G.run_gate(mp)[0] == 0 and not G.enumerate_hits(r["mirror"]), f"gate hit in {st}"
            assert "prompt_template" in r["mirror"]
    assert (MODEL, TEMPERATURE, MAX_TOKENS) == ("claude-opus-5-5", None, 8000)
    from te_api_r2 import TEAPI as _T
    assert "temperature" not in _T.body(MODEL, "s", "u", MAX_TOKENS, TEMPERATURE), "R2: no temperature field"
    for st in ("rescue", "skeptic_blind", "skeptic_informed"):
        assert BASE_RATE_SENTENCE in template(st), st
    assert "partial support all count as not_supported" in template("adjudicate") and "unresolvable only if" in template("adjudicate")
    assert "relabeling of past failures" in template("rescue")
    for st in ("recall_screen", "recall_post"):
        assert not re.search(r"fail|count|score|exclude|drop", template(st), re.I)
    # 2. input refusals
    must_fail(prepare, "skeptic_blind", w("b1.json", [dict(ex["skeptic_blind"][0], scientist_p=0.7)]), T / "r1", **S)
    must_fail(prepare, "skeptic_informed", w("b2.json", [dict(ex["skeptic_informed"][0], hypotheses=["H"])]), T / "r2", **S)
    must_fail(prepare, "skeptic_blind", w("b3.json", ex["skeptic_blind"]), T / "r3", ledger=LG)            # no screen record
    must_fail(prepare, "skeptic_blind", w("b3b.json", ex["skeptic_blind"]), T / "r3b", screen=screen,
              screen_commit=wr("wrong.sha256", "0" * 64), ledger=LG)                                     # N3: not the committed one
    must_fail(prepare, "skeptic_blind", w("b4.json", [dict(ex["skeptic_blind"][0],
              supported_if="Scientist P = .80 because the hypothesis that X")]), T / "r4", real=True, _ledger_override=True, **S)   # B1
    must_fail(prepare, "skeptic_informed", w("b5.json", [dict(ex["skeptic_informed"][0], protocol_extract=PX + " extra")]),
              T / "r5", **S)                                                                             # extract hash
    must_fail(prepare, "rescue", w("b6.json", ex["rescue"]), T / "r6", **S)                               # no predictions
    must_fail(prepare, "rescue", w("b6b.json", ex["rescue"]), T / "r6b", predictions=preds,
              predictions_sha=wr("wrongp.sha256", "0" * 64), **S)                                          # N3 predictions
    must_fail(prepare, "rescue", w("b7.json", [dict(ex["rescue"][0], departure="above")]), T / "r7", **S, **P)
    must_fail(prepare, "rescue", w("b8.json", [dict(ex["rescue"][0], departure="0.30")]), T / "r8", **S, **P)
    q(prepare, "rescue", w("b8b.json", [dict(ex["rescue"][0], link_statement="so P is 0.3, below the base")]), T / "r8b", **S, **P)
    assert json.loads((T / "r8b" / "MANIFEST.json").read_text())["review_flags"][0]["rescue_number_match"]   # P3: flagged
    scr3 = w("screen3.json", {"T1": {"supported_if": "Supported if at least 30% of participants choose A",
                                     "decision_rule_quote": DQ, "protocol_extract_sha256": sha(PX)}})
    q(prepare, "rescue", w("b8c.json", [dict(ex["rescue"][0], supported_if="Supported if at least 30% of participants choose A")]),
      T / "r8c", screen=scr3, screen_commit=wr("s3.sha256", sha(scr3.read_bytes())), ledger=LG, **P)
    assert not json.loads((T / "r8c" / "MANIFEST.json").read_text())["review_flags"]                       # screen line not checked
    must_fail(prepare, "recall_screen", w("b9.json", ex["recall_screen"] + ex["recall_screen"][:1]), T / "r9", ledger=LG)
    must_fail(prepare, "recall_screen", w("b10.json", ex["recall_screen"]), T / "r10", ledger=LG, reviewed=w("rv.json", [{"signature": "x"}]))
    must_fail(prepare, "recall_screen", w("b10b.json", ex["recall_screen"]), T / "r10b", ledger=LG,
              reviewed=w("rv2.json", [{"signature": "x", "reviewer": "u", "date": "yesterday", "reason": "r"}]))
    must_fail(prepare, "adjudicate", w("b11.json", ex["adjudicate"]), T / "r11a", **S)                     # no seal 2
    must_fail(prepare, "recall_post", w("b12.json", ex["recall_screen"]), T / "r12", ledger=LG)            # no Scientist-done list
    must_fail(prepare, "recall_post", w("b13.json", ex["recall_screen"]), T / "r13", ledger=LG, scientist_done=w("done.json", ["T1"]))
    q(prepare, "recall_post", w("ok_rp.json", ex["recall_screen"]), T / "r13ok", ledger=LG, scientist_done=w("done2.json", ["T1", "T2"]))
    q(prepare, "adjudicate", w("ok_adj.json", ex["adjudicate"]), T / "r14", seal2=ps, **S)
    assert json.loads((T / "r14" / "MANIFEST.json").read_text())["stage2_extract_sha256"]["T1"] == sha(ex["adjudicate"][0]["stage2_extract"])
    # N2: a Skeptic packet naming scientists (legitimate protocol text) is flagged, not refused
    PX2 = "We measure trust in scientists."
    scr2 = w("screen2.json", {"T1": {"supported_if": SI, "decision_rule_quote": DQ, "protocol_extract_sha256": sha(PX2)}})
    q(prepare, "skeptic_informed", w("ok_si.json", [dict(ex["skeptic_informed"][0], protocol_extract=PX2)]), T / "r15", real=True,
      screen=scr2, screen_commit=wr("s2.sha256", sha(scr2.read_bytes())), ledger=T / "LG2.jsonl", _ledger_override=True)
    assert json.loads((T / "r15" / "MANIFEST.json").read_text())["review_flags"][0]["term"].lower() == "scientist"
    assert departure_of(0.44) == "none" and departure_of(0.4399) == "below" and departure_of(0.5) == "above"
    q(prepare, "rescue", w("ok_rescue.json", ex["rescue"]), T / "r11", **S, **P)
    assert "0.3" not in (T / "r11" / "REQUESTS.json").read_text()
    # 3. run rules
    inp = w("rs.json", ex["recall_screen"])
    rd = T / "run_rs"; q(prepare, "recall_screen", inp, rd, ledger=LG)
    must_fail(prepare, "recall_screen", inp, rd, ledger=LG)
    must_fail(submit, rd, key_file="x")                              # dry prepare cannot submit for real
    q(submit, rd, dry=True)
    assert sum(1 for l in (rd / "api_log_dry.jsonl").open() if json.loads(l)["kind"] == "dry") == 2
    must_fail(submit, rd, dry=True)
    rd2 = T / "run_real"; q(prepare, "recall_screen", inp, rd2, real=True, _ledger_override=True, ledger=T / "L_a.jsonl")
    q(prepare, "recall_screen", inp, T / "run_again", real=True, _ledger_override=True, ledger=T / "L_a.jsonl")   # never sent: abandoned
    assert len(json.loads((T / "run_again" / "MANIFEST.json").read_text())["abandoned"]) == 2
    must_fail(submit, rd2, key_file="k")                             # D60: dry first
    q(submit, rd2, dry=True)
    must_fail(submit, rd2)                                           # no key
    R = json.loads((rd2 / "REQUESTS.json").read_text()); R[0]["user"] += " "; R[0]["request_sha256"] = sha(R[0]["system"] + "\x00" + R[0]["user"])
    (rd2 / "REQUESTS.json").write_text(json.dumps(R)); must_fail(submit, rd2, key_file="k")   # M4: rebuilt differs
    # 4. fake client: invalid then valid; API errors; network error; bounds; fresh-collect rule; void; dry-replies guard
    import urllib.error

    class Fake:
        def __init__(s, log, replies, model=MODEL): s.log, s.rep, s.model = pathlib.Path(log), replies, model
        def message(s, model, system, user, max_tokens, temperature, tag):
            assert (model, temperature, max_tokens) == (MODEL, TEMPERATURE, MAX_TOKENS)
            x = s.rep[tag.split("#")[0]].pop(0)
            if x == "ERR": raise SystemExit("API error 529: overloaded")
            if x == "NET": raise urllib.error.URLError("connection reset")
            with s.log.open("a") as f:
                f.write(json.dumps({"kind": "message", "tag": tag, "response": {"content": [{"type": "text", "text": x}]},
                                    "model_returned": s.model}) + "\n")
    good = 'I do not know it. {"knows_outcome": false, "claimed_result": null}'
    sneaky = 'I think H1 failed. {"knows_outcome": false, "claimed_result": "H1 was not supported"}'
    rd3 = T / "run_fake"; q(prepare, "recall_screen", inp, rd3, real=True, _ledger_override=True, ledger=T / "L3.jsonl"); q(submit, rd3, dry=True)
    reps = {"recall_screen.T1": [good], "recall_screen.T2": ["no json", sneaky]}
    q(submit, rd3, key_file="k", _client=Fake(rd3 / "api_log.jsonl", reps))
    must_fail(submit, rd3, key_file="k", resend=True, _client=Fake(rd3 / "api_log.jsonl", reps))  # no collect yet
    st = q(collect, rd3); assert st["recall_screen.T1"]["status"] == "ok" and st["recall_screen.T2"]["why"] == "invalid"
    q(submit, rd3, key_file="k", resend=True, _client=Fake(rd3 / "api_log.jsonl", reps))
    must_fail(submit, rd3, key_file="k", resend=True, _client=Fake(rd3 / "api_log.jsonl", reps))  # stale status
    st = q(collect, rd3); res = json.loads((rd3 / "RESULTS.json").read_text())["results"]
    assert st["recall_screen.T2"]["status"] == "ok" and res["T2"]["flag"] is True and res["T1"]["flag"] is False   # M7
    must_fail(collect, rd3, dry_replies=w("sim.json", {}))                                       # M2
    # bounded resends: invalid, then API error, API error, then a 4th attempt is the last
    rd4 = T / "run_bound"; q(prepare, "recall_screen", w("one.json", ex["recall_screen"][:1]), rd4, real=True, _ledger_override=True, ledger=T / "L4.jsonl"); q(submit, rd4, dry=True)
    reps4 = {"recall_screen.T1": ["no json", "ERR", "NET", "still no json", good]}
    fk = Fake(rd4 / "api_log.jsonl", reps4)
    q(submit, rd4, key_file="k", _client=fk)
    for _ in range(3):
        s4 = q(collect, rd4)
        if s4["recall_screen.T1"]["status"] != "resend": break
        q(submit, rd4, key_file="k", resend=True, _client=fk)
    s4 = q(collect, rd4)
    assert s4["recall_screen.T1"] == {"status": "missing", "attempts": 4}, s4
    assert json.loads((rd4 / "RESULTS.json").read_text())["results"]["T1"]["flag"] is True     # D87: missing = flagged
    must_fail(submit, rd4, key_file="k", resend=True, _client=fk)
    # N1: an interrupted submit (killed during the 2nd call) is recoverable; replies pair by attempt tag
    rd7 = T / "run_kill"; q(prepare, "recall_screen", inp, rd7, real=True, _ledger_override=True, ledger=T / "L7.jsonl"); q(submit, rd7, dry=True)

    class Kill(Fake):
        def message(s, model, system, user, max_tokens, temperature, tag):
            if tag.startswith("recall_screen.T2"): raise KeyboardInterrupt
            return Fake.message(s, model, system, user, max_tokens, temperature, tag)
    try:
        q(submit, rd7, key_file="k", _client=Kill(rd7 / "api_log.jsonl", {"recall_screen.T1": [good]}))
    except KeyboardInterrupt:
        pass
    s7 = q(collect, rd7)
    assert s7["recall_screen.T1"]["status"] == "ok" and s7["recall_screen.T2"] == {"status": "resend", "why": "api_error", "attempts": 1}, s7
    q(submit, rd7, key_file="k", resend=True, _client=Fake(rd7 / "api_log.jsonl", {"recall_screen.T2": [good]}))
    assert q(collect, rd7)["recall_screen.T2"] == {"status": "ok", "attempts": 2}
    L5 = T / "L5.jsonl"
    rd5 = T / "run_void"; q(prepare, "recall_screen", inp, rd5, real=True, _ledger_override=True, ledger=L5); q(submit, rd5, dry=True)
    q(submit, rd5, key_file="k", _client=Fake(rd5 / "api_log.jsonl", {"recall_screen.T1": [good], "recall_screen.T2": [good]}, model="other-model"))
    assert "_void" in q(collect, rd5)
    must_fail(prepare, "recall_screen", inp, T / "rep0", real=True, _ledger_override=True, ledger=L5, repeat_of=rd)           # not a void run
    rd5b = T / "run_rep"; q(prepare, "recall_screen", inp, rd5b, real=True, _ledger_override=True, ledger=L5, repeat_of=rd5); q(submit, rd5b, dry=True)
    q(submit, rd5b, key_file="k", _client=Fake(rd5b / "api_log.jsonl", {"recall_screen.T1": [good], "recall_screen.T2": [good]}, model="other-model"))
    assert "_void" in q(collect, rd5b)
    must_fail(prepare, "recall_screen", inp, T / "rep2", real=True, _ledger_override=True, ledger=L5, repeat_of=rd5b)         # void repeat stops
    must_fail(prepare, "recall_screen", inp, T / "rep3", real=True, _ledger_override=True, ledger=L5, repeat_of=rd5)          # P2: once only
    must_fail(prepare, "adjudicate", w("adj2.json", ex["adjudicate"]), T / "rep4", real=True, _ledger_override=True,
              ledger=L5, repeat_of=rd5, seal2=ps, screen=screen, screen_commit=sc)                                       # P2: other step
    # P1: per target; a later batch of other targets is fine; a never-sent real prepare is abandoned, not blocking
    L8 = T / "L8.jsonl"
    q(prepare, "recall_screen", w("t1only.json", ex["recall_screen"][:1]), T / "b1run", real=True, _ledger_override=True, ledger=L8)
    q(prepare, "recall_screen", w("t2only.json", ex["recall_screen"][1:]), T / "b2run", real=True, _ledger_override=True, ledger=L8)
    q(prepare, "recall_screen", w("t1again.json", ex["recall_screen"][:1]), T / "b1again", real=True, _ledger_override=True, ledger=L8)
    assert json.loads((T / "b1again" / "MANIFEST.json").read_text())["abandoned"][0]["target_id"] == "T1"
    q(submit, T / "b1again", dry=True)
    q(submit, T / "b1again", key_file="k", _client=Fake(T / "b1again" / "api_log.jsonl", {"recall_screen.T1": [good]}))
    must_fail(prepare, "recall_screen", w("t1third.json", ex["recall_screen"][:1]), T / "b1third", real=True, _ledger_override=True, ledger=L8)
    must_fail(prepare, "recall_screen", inp, T / "otherledger", real=True, ledger=T / "x.jsonl")                              # p1
    import shutil
    shutil.move(str(T / "b1again"), str(T / "archived"))
    must_fail(prepare, "recall_screen", w("t1fourth.json", ex["recall_screen"][:1]), T / "b1fourth", real=True,
              _ledger_override=True, ledger=L8)                                                                              # Q1: moved dir
    assert any(json.loads(l).get("kind") == "attempted" for l in L8.open())
    q(prepare, "rescue", w("b8d.json", [dict(ex["rescue"][0], link_statement="P is .3 here")]), T / "r8d", **S, **P)
    assert json.loads((T / "r8d" / "MANIFEST.json").read_text())["review_flags"]                                             # q1
    # dry replies write only the _dry files
    rd6 = T / "run_dryrep"; q(prepare, "recall_screen", inp, rd6, ledger=LG); q(submit, rd6, dry=True)
    q(collect, rd6, dry_replies=w("sim2.json", {"recall_screen.T1": [{"text": good}], "recall_screen.T2": [{"api_error": "x"}]}))
    assert (rd6 / "STATUS_dry.json").exists() and not (rd6 / "STATUS.json").exists()
    # 5. parsers
    assert parse("skeptic_blind", 'x {"p_supported": 0.4, "reason": "r"}')["p_supported"] == 0.4
    assert parse("skeptic_blind", '{"p_supported": 1.4}') is None and parse("skeptic_blind", '{"p_supported": true}') is None
    rr = parse("rescue", json.dumps({x: {"pass": True, "reason": ""} for x in ("R1", "R2", "R3")} | {"R4": {"pass": False, "reason": "no"}}))
    assert rr["all_pass"] is False
    assert parse("adjudicate", '{"outcome": "supported", "quote": "q", "rule_conflict": false}')["outcome"] == "supported"
    assert parse("adjudicate", '{"outcome": "partly", "quote": "q", "rule_conflict": false}') is None
    # 6. a changed runner refuses
    M = json.loads((rd3 / "MANIFEST.json").read_text()); M["runner_sha256"] = "0" * 64
    (rd3 / "MANIFEST.json").write_text(json.dumps(M)); must_fail(submit, rd3, key_file="k")
    print("dp2_api selftest: PASS (v3: commit-tied screen record and closing-hash-tied predictions (N3); Skeptic terms "
          "flagged not refused (N2); interrupted submit recoverable, replies paired by attempt tag (N1); missing recall = "
          "flagged (D87); gate.py pinned and exit code checked against hits; ISO dates; number leak to the Rescue Auditor "
          "flagged (P3, screen line excluded); seal 2 parsed; ledger per (step, target) with abandoned runs (P1); repeat only of the latest void run, once, same step (P2); default ledger only in real mode (p1); seal 2 before adjudicate; Scientist sessions before recall_post; Stage 2 extract hashes; ledger, "
          "repeat only after a void, void repeat stops; gate-clean system prompts, templates and packets for all 6 steps; pins (full hashes); "
          "prompt content: base rate, adjudicator complement and unresolvable limits, DP1 R3, recall prompt neutral; "
          "refusals: probability field, Informed Skeptic hypotheses, no screen record, Scientist text (B1), extract hash, "
          "no predictions, wrong or numeric departure, duplicate, reviewed hit without reviewer/date/reason; direction "
          "number never sent; empty dir; dry before real; runs once; key required; rebuilt-request check; resend needs a "
          "fresh collect; bounded resends (4 attempts); network errors recorded; any claimed result flagged; model "
          "mismatch voids; dry replies kept apart; parsers; runner hash)")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if not a:
        print(__doc__); sys.exit(1)
    c = a[0]
    if c == "prepare":
        prepare(a[1], a[2], a[3], reviewed=opt("--gate-reviewed"), real="--real" in a,
                screen=opt("--screen"), predictions=opt("--predictions"), screen_commit=opt("--screen-commit"),
                predictions_sha=opt("--predictions-sha"), seal2=opt("--seal2"), scientist_done=opt("--scientist-done"),
                repeat_of=opt("--repeat-of"), ledger=opt("--ledger"))
    elif c == "submit":
        submit(a[1], key_file=opt("--key-file"), dry="--dry" in a, resend="--resend" in a)
    elif c == "collect":
        collect(a[1], dry_replies=opt("--dry-replies"))
    elif c == "selftest":
        selftest()
    else:
        print(__doc__); sys.exit(1)
