#!/usr/bin/env python3
"""GA-1 v2: run both input gates on a packet set and log every refusal and report (the amended gate).

  gate_run.py --patterns PATTERNS.json --log-db LOGS.db --run RUN_REF --date YYYY-MM-DD
              [--claim-map MAP.json] <packet.json>...

The amended gate is the pinned pair, run only through this wrapper:
  D57 gate  phase4/firewall.py  827a2edf... (unchanged; its own `gate` command decides D57 pass or refuse)
  F4 gate   gate_f4.py          (this directory)
Both, and this wrapper, are checked against their pinned hashes (GA1.sha256) before anything runs.
Exit 0: both pass. Exit 2: either refuses (the packet set is not sent; D76: the run stops until the
holds are reviewed). Exit 3: usage or input error, nothing sent.
Every refused field is logged to LOGS.db gate_holds against the claim it belongs to (the nearest
enclosing claim_id/target_id, mapped to a store id by --claim-map or used as is when it is a store
id); every F4 report to gate_reports. Logging is mandatory.
"""
import hashlib, importlib.util, json, os, re, sqlite3, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D57_PATH = os.path.join(HERE, "..", "firewall.py")
D57_SHA = "827a2edff3fa1a7d3597068a8c1e142ff108bc8e3f8eaeadf55c610c2603ac1a"
STORE_ID = re.compile(r"^(?:CLM|EFF|CON)-[0-9a-f]{10}$")
sys.path.insert(0, HERE)
import gate_f4  # noqa: E402


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def d57_hits(data, fw):
    """Every D57 hit, enumerated with the pinned module's own patterns, exemptions and walker.
    Returns (number of pattern hits, one entry per field naming every pattern that fired)."""
    per_field, n = {}, 0
    for path, text in fw._walk(data):
        leaf = re.sub(r"\[\d+\]", "", path).split(".")[-1]
        if leaf in fw.GATE_EXEMPT_FIELDS: continue
        for pat in fw.STAKES_PATTERNS:
            if re.search(pat, text, re.I): per_field.setdefault(path, []).append(pat); n += 1
    return n, [{"field": f, "pattern": " + ".join(ps)} for f, ps in per_field.items()]


def item_by_path(data):
    return {p: item for p, _, item in gate_f4._walk(data)}


def run(argv):
    opts, files = {}, []
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            if argv[i] not in ("--patterns", "--log-db", "--run", "--date", "--claim-map") or i + 1 >= len(argv):
                print(f"unknown or incomplete option {argv[i]}", file=sys.stderr); return 3
            opts[argv[i]] = argv[i + 1]; i += 2
        else:
            files.append(argv[i]); i += 1
    for k in ("--patterns", "--log-db", "--run", "--date"):
        if k not in opts: print(f"missing {k}", file=sys.stderr); return 3
    if not files: print("no packet files", file=sys.stderr); return 3
    if not re.match(r"^\d{4}-\d\d-\d\d$", opts["--date"]): print("bad --date", file=sys.stderr); return 3
    if sha(D57_PATH) != D57_SHA: print("D57 gate hash mismatch", file=sys.stderr); return 3
    try:
        pins = dict(reversed(l.split()) for l in open(os.path.join(HERE, "GA1.sha256")) if l.strip())
        for name in ("gate_f4.py", "gate_run.py"):
            if pins.get(name) != sha(os.path.join(HERE, name)): raise ValueError(f"{name} does not match GA1.sha256")
    except Exception as e:
        print(f"pinned-hash check failed: {e}", file=sys.stderr); return 3
    try:
        spec = importlib.util.spec_from_file_location("firewall_d57", D57_PATH)
        fw = importlib.util.module_from_spec(spec); spec.loader.exec_module(fw)
        dyn, names, pat_sha, _ = gate_f4.load_patterns(opts["--patterns"])
        cmap = json.load(open(opts["--claim-map"])) if "--claim-map" in opts else {}
        if not os.path.exists(opts["--log-db"]): raise FileNotFoundError(opts["--log-db"])
        L = sqlite3.connect(f"file:{opts['--log-db']}?mode=rw", uri=True)
        L.execute("SELECT 1 FROM gate_holds LIMIT 0"); L.execute("SELECT 1 FROM gate_reports LIMIT 0")
        datas = [(f, json.load(open(f))) for f in files]
    except Exception as e:
        print(json.dumps({"error": str(e)})); return 3
    f4_sha = sha(os.path.join(HERE, "gate_f4.py"))
    def store_id(item):
        if item is None: return None
        if item in cmap: return cmap[item]
        return item if STORE_ID.match(item) else None
    summary = {"run": opts["--run"], "patterns_sha256": pat_sha, "d57_sha256": D57_SHA, "f4_sha256": f4_sha, "files": [], "PASS": True}
    for f, data in datas:
        # D57 decision: the pinned gate's own command
        r = subprocess.run([sys.executable, D57_PATH, "gate", f], capture_output=True, text=True)
        if r.returncode not in (0, 2): print(json.dumps({"error": f"D57 gate failed on {f}"})); return 3
        n57, hits57 = d57_hits(data, fw)
        if (r.returncode == 2) != bool(hits57) or json.loads(r.stdout)["n_hits"] != n57:
            print(json.dumps({"error": f"D57 enumeration disagrees with the D57 gate on {f}"})); return 3
        f4_ref, f4_rep = gate_f4.scan(data, dyn, names)
        items = item_by_path(data)
        for h in hits57:
            it = items.get(h["field"])
            L.execute("INSERT INTO gate_holds (claim_id, packet_item, packet, field, gate, pattern, pattern_class, hold_date,"
                      " gate_sha256, run_ref, outcome) VALUES (?,?,?,?, 'D57', ?, 'stakes', ?, ?, ?, 'refused')",
                      (store_id(it), it, f, h["field"], h["pattern"], opts["--date"], D57_SHA, opts["--run"]))
        for h in f4_ref:
            L.execute("INSERT INTO gate_holds (claim_id, packet_item, packet, field, gate, pattern, pattern_class, hold_date,"
                      " gate_sha256, run_ref, outcome) VALUES (?,?,?,?, 'F4', ?, 'engine_relationship', ?, ?, ?, 'refused')",
                      (store_id(h["item"]), h["item"], f, h["field"], h["pattern"], opts["--date"], f4_sha, opts["--run"]))
        for h in f4_rep:
            L.execute("INSERT INTO gate_reports (claim_id, packet_item, packet, field, report_class, entity, report_date,"
                      " gate_sha256, run_ref) VALUES (?,?,?,?, 'cited_funding', ?, ?, ?, ?)",
                      (store_id(h["item"]), h["item"], f, h["field"], h["entity"], opts["--date"], f4_sha, opts["--run"]))
        refused = bool(hits57) or bool(f4_ref)
        summary["files"].append({"file": f, "d57_hits": len(hits57), "f4_refused": len(f4_ref), "f4_reported": len(f4_rep)})
        if refused: summary["PASS"] = False
    L.commit(); L.close()
    print(json.dumps(summary, indent=1))
    return 0 if summary["PASS"] else 2


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
