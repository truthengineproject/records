"""te_api_r2: copy of te_api.py (8807790d…) for DP2 addendum R2 (2026-12-02); te_api.py itself is unchanged
because other ratified plans pin it. Only change: temperature=None (the default) omits the temperature field.

Truth Engine API harness v0.1: pinned, logged and reproducible calls to the Claude API.
No SDK (installs are off): plain urllib. The key is read from a file and is never printed or logged.

Every call appends one JSON line to the run's log, with:
- the full request (model, system, messages, max_tokens, temperature);
- the full response;
- the token usage;
- a timestamp;
- sha256 hashes of the request and of the response text.
A run can then be audited, re-run or re-scored from the log alone.

Usage (library):
  api = TEAPI(log_path="runs/x/api_log.jsonl", dry_run=False)
  text = api.message(model, system, user, max_tokens=8000)            # no temperature field by default
  bid = api.batch_submit([{custom_id, model, system, user, max_tokens, temperature}, ...])
  api.batch_status(bid); api.batch_results(bid) -> {custom_id: text}
"""
import json, os, time, hashlib, urllib.request, urllib.error, pathlib, datetime

API = "https://api.anthropic.com/v1"
VERSION = "2023-06-01"
KEY_FILE_DEFAULT = os.path.expanduser("~/.te_api_key")

def _sha(x): return hashlib.sha256(x.encode() if isinstance(x, str) else json.dumps(x, sort_keys=True).encode()).hexdigest()

class TEAPI:
    def __init__(self, log_path, dry_run=False, key_file=None):
        self.log = pathlib.Path(log_path); self.log.parent.mkdir(parents=True, exist_ok=True)
        self.dry = dry_run; self.key_file = key_file or os.environ.get("TE_KEY_FILE", KEY_FILE_DEFAULT)
        self._key = None
        if not dry_run:
            p = pathlib.Path(self.key_file)
            if not p.exists(): raise SystemExit(f"No key file at {self.key_file} (the key is never accepted in chat).")
            self._key = p.read_text().strip()

    def _req(self, method, path, body=None, raw=False):
        h = {"x-api-key": self._key, "anthropic-version": VERSION, "content-type": "application/json"}
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"{API}{path}", data=data, headers=h, method=method), timeout=600) as r:
                    b = r.read().decode(); return b if raw else json.loads(b)
            except urllib.error.HTTPError as e:
                msg = e.read().decode()[:500]
                if e.code in (429, 500, 502, 503, 529) and attempt < 4: time.sleep(2 ** attempt * 5); continue
                raise SystemExit(f"API error {e.code}: {msg}")

    def _write(self, rec):
        rec["ts"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self.log.open("a") as f: f.write(json.dumps(rec) + "\n")

    @staticmethod
    def body(model, system, user, max_tokens, temperature=None):
        # Temperature amendment 2026-12-02: None = no temperature field (Claude Opus 5.5 requires sampling
        # parameters to be omitted; only 1.0 is accepted, for backwards compatibility). Other values are sent as given.
        b = {"model": model, "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": user}]}
        if temperature is not None:
            b["temperature"] = temperature
        return b

    def message(self, model, system, user, max_tokens=8000, temperature=None, tag=""):
        b = self.body(model, system, user, max_tokens, temperature)
        if self.dry:
            self._write({"kind": "dry", "tag": tag, "request": b, "request_sha": _sha(b), "est_input_tokens": (len(system) + len(user)) // 4})
            return None
        r = self._req("POST", "/messages", b)
        text = "".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        self._write({"kind": "message", "tag": tag, "request": b, "request_sha": _sha(b), "response": r,
                     "text_sha": _sha(text), "usage": r.get("usage"), "model_returned": r.get("model"), "stop_reason": r.get("stop_reason")})
        if r.get("stop_reason") == "max_tokens": print(f"WARNING {tag}: hit max_tokens")
        return text

    def batch_submit(self, items, tag=""):
        reqs = [{"custom_id": it["custom_id"], "params": self.body(it["model"], it["system"], it["user"], it["max_tokens"], it.get("temperature"))} for it in items]
        if self.dry:
            for q in reqs: self._write({"kind": "dry-batch", "tag": tag, "custom_id": q["custom_id"], "request": q["params"], "request_sha": _sha(q["params"]),
                                        "est_input_tokens": (len(q["params"]["system"]) + len(q["params"]["messages"][0]["content"])) // 4})
            return None
        r = self._req("POST", "/messages/batches", {"requests": reqs})
        self._write({"kind": "batch-submit", "tag": tag, "batch_id": r["id"], "requests": reqs, "request_shas": {q["custom_id"]: _sha(q["params"]) for q in reqs}})
        return r["id"]

    def batch_status(self, bid): return self._req("GET", f"/messages/batches/{bid}")

    def batch_results(self, bid, tag=""):
        st = self.batch_status(bid)
        if st.get("processing_status") != "ended": return None
        out = {}
        for line in self._req("GET", f"/messages/batches/{bid}/results", raw=True).splitlines():
            if not line.strip(): continue
            r = json.loads(line); res = r["result"]
            text = "".join(c.get("text", "") for c in res.get("message", {}).get("content", []) if c.get("type") == "text") if res.get("type") == "succeeded" else None
            out[r["custom_id"]] = text
            self._write({"kind": "batch-result", "tag": tag, "batch_id": bid, "custom_id": r["custom_id"], "result": res,
                         "text_sha": _sha(text) if text else None, "usage": res.get("message", {}).get("usage")})
        return out

def usage_summary(log_path):
    tot = {"input_tokens": 0, "output_tokens": 0, "calls": 0}
    for line in open(log_path):
        r = json.loads(line); u = r.get("usage") or {}
        if u: tot["calls"] += 1; tot["input_tokens"] += u.get("input_tokens", 0); tot["output_tokens"] += u.get("output_tokens", 0)
    return tot
