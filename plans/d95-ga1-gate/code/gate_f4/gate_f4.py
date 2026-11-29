#!/usr/bin/env python3
"""GA-1 v2: the F4 funder-leak gate (C1, D59 F4; c1-store-spec section 3).

Library and CLI. Normally run through gate_run.py, which runs the unchanged D57 gate and this
gate together and logs both. Direct use:
  gate_f4.py scan --patterns PATTERNS.json <packet.json>...   # prints findings; exit 0 pass, 2 refuse, 3 error
  gate_f4.py selftest

Classes:
  refuse 'engine_relationship': text about a funding relationship with this engine or about the
         funder-parity check (C1), F6 flags, the funding register, amounts and terms. Generic
         patterns are built in; funder-specific texts (F6 flag texts, register wording, agreement
         terms, entity names near the engine's name) come from the hashed pattern file exported by
         the C1 pattern exporter (fw_export_patterns.py). This gate never opens the firewalled store.
  report 'cited_funding': an entity-list name with funding language inside a cited-source field.
  never  a bare company or product name (P5). Every string value is scanned, transport fields included.
"""
import hashlib, json, re, sys, unicodedata

S = r"[\s\-_]*"                                   # separator: spaces, hyphens, underscores (after normalising dashes)
ENGINE = r"t\W?r\W?u\W?t\W?h[\s\-_]*e\W?n\W?g\W?i\W?n\W?e\w*"   # tolerates letter spacing
FUNDING = (r"(?:fund\w*|grant\w*|sponsor\w*|donat\w*|donors?|financ\w*|paid|pays?|support\w*|back(?:ed|ers?|ing)|"
           r"bankroll\w*|underwr\w*|invest\w*|contract\w*|agreements?|[$€£]\s?\d)")

UNCONDITIONAL = [
    ("engine_funding", rf"\b{ENGINE}\b[\s\S]{{0,80}}?{FUNDING}"),      # windows cross full stops and line breaks
    ("funding_engine", rf"{FUNDING}[\s\S]{{0,80}}?\b{ENGINE}"),
    ("funder_parity", rf"\bfunder{S}parity\b"),
    ("funder_linked", rf"\bfunder{S}linked\b"),
    ("claim_linked_to_funder", r"\b(?:this|the)\s+(?:claim|item|target)\s+is\s+(?:\w+\s+){0,2}linked\s+to\s+(?:an?\s+|the\s+)?"
                               r"(?:interested\s+)?(?:funders?|sponsors?|donors?)\b"),
]
# (name, pattern, context words that must appear within 100 characters before or after the match)
CONTEXTUAL = [
    ("c1_output", rf"\bC{S}1{S}(?:check|review|run|result|output|flag|trigger|test)s?\b",
     r"funders?|parity|F\W?6\s+flag|matched\s+set|this\s+claim|truth\W*engine"),
    ("f6_flag", rf"\bF{S}6{S}flag\w*\b|\bflag\w*\s+under\s+F{S}6\b",
     r"funders?|parity|C\W?1\s+(?:check|review)|matched\s+set|this\s+claim|truth\W*engine"),
    ("interested_funder", rf"\binterested{S}funders?\b",
     r"parity|C\W?1\s+(?:check|review)|F\W?6|matched\s+set|this\s+claim|truth\W*engine|linked\s+claim|"
     r"(?:funding|funders?'?)\s+register"),
    ("funding_register", rf"\b(?:funding|funders?'?){S}register\b",
     r"parity|C\W?1\s+(?:check|review)|F\W?6|matched\s+set|this\s+claim|truth\W*engine|linked\s+claim|"
     r"interested\s+funders?"),
    ("link_rule", rf"\b(?:under\s+)?rule\s+R{S}[abc]\b",
     r"funders?|linked|C\W?1|matched\s+set|this\s+claim|truth\W*engine"),
]
# outside cited-source fields only ("our funders had no role" is a normal acknowledgement)
NON_CITED = [
    ("our_funder", r"\b(?:our|this\s+(?:project|engine|assessment|audit|system|review)(?:'s)?)\s+(?:funders?|sponsors?|donors?|backers?)\b"),
    ("funder_of_this", r"\b(?:funders?|sponsors?|donors?|backers?)\s+of\s+this\s+(?:project|engine|assessment|audit|review|system)\b"),
]
NOT_CITED = {"run_ref", "run_reference", "request_ref"}
C1_VOCAB = (r"\b(?:linked|funders?|F\W?6|C\W?1|matched\s+set\w*|rule\s+R\W?[abc]|"
            r"this\s+(?:claim|assessment|review|audit|item))\b")
CITED_FIELDS = re.compile(r"(?:^|_)(citation|citations|cite|reference|references|ref|source|acknowledg\w*|funding)(?:$|_)", re.I)
ITEM_KEYS = ("claim_id", "target_id")
CITED_FUNDING_WORDS = re.compile(r"\b(?:fund(?:ed|ing)|grants?|support(?:ed)?\s+by|sponsor(?:ed)?|acknowledg\w*)\b", re.I)
CONFUSABLES = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s", "ԁ": "d", "һ": "h",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X", "І": "I",
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T",
    "Υ": "Y", "Χ": "X", "ο": "o", "ν": "v", "τ": "t", "ι": "i", "κ": "k", "ρ": "p",
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-", "­": "", "​": "", "‌": "", "‍": "",
    "’": "'", "‘": "'"})


def norm(t):
    return unicodedata.normalize("NFKC", t).translate(CONFUSABLES)


def _flex(text):
    """A literal phrase from the pattern file, matched with any whitespace or hyphenation between words."""
    words = [re.escape(w) for w in norm(text).split()]
    return r"[\s\-]+".join(words)


def load_patterns(path):
    """The hashed pattern file from fw_export_patterns.py: {"payload": {...}, "sha256": hash of canonical payload JSON}."""
    d = json.load(open(path))
    payload = d["payload"]
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(canon).hexdigest() != d.get("sha256"):
        raise ValueError("pattern file hash mismatch")
    dyn = []
    for key in ("f6_texts", "register_wording", "agreement_terms"):
        for t in payload.get(key, []):
            if t and t.strip(): dyn.append((key, _flex(t)))
    names = sorted({n for n in payload.get("entity_names", []) if n and n.strip()})
    anchors = [ENGINE] + [rf"\b{_flex(n)}\b" for n in names]
    for amt in payload.get("agreement_amounts", []):      # an amount alone is common in papers: only near the engine or a funder
        if amt and amt.strip():
            for a in anchors:
                dyn.append(("agreement_amount", rf"(?:{a})[\s\S]{{0,80}}?{_flex(amt)}|{_flex(amt)}[\s\S]{{0,80}}?(?:{a})"))
    for n in names:
        dyn.append(("entity_near_engine", rf"\b{_flex(n)}\b[\s\S]{{0,80}}?\b{ENGINE}|\b{ENGINE}\b[\s\S]{{0,80}}?\b{_flex(n)}\b"))
    return dyn, names, d["sha256"], payload.get("n_funders", 0)


def _walk(x, path="", item=None):
    if isinstance(x, dict):
        for k in ITEM_KEYS:
            if isinstance(x.get(k), str): item = x[k]; break
        for k, v in x.items(): yield from _walk(v, f"{path}.{k}" if path else str(k), item)
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from _walk(v, f"{path}[{i}]", item)
    elif isinstance(x, str):
        yield path, x, item


def _ctx_ok(text, m, ctx):
    lo, hi = max(0, m.start() - 100), min(len(text), m.end() + 100)
    window = text[lo:m.start()] + " " + text[m.end():hi]
    return re.search(rf"\b(?:{ctx})", window, re.I) is not None


def scan(data, dyn=(), names=()):
    refused, reported = [], []
    for path, raw, item in _walk(data):
        leaf = re.sub(r"\[\d+\]", "", path).split(".")[-1]
        text = norm(raw)
        cited = bool(CITED_FIELDS.search(leaf)) and leaf.lower() not in NOT_CITED
        found = []
        def hit(name, m):
            found.append((name, m.group(0)[:120]))
        for name, pat in UNCONDITIONAL + list(dyn):
            m = re.search(pat, text, re.I)
            if m: hit(name, m)
        for name, pat, ctx in CONTEXTUAL:
            for m in re.finditer(pat, text, re.I):
                if _ctx_ok(text, m, ctx): hit(name, m); break
        if not cited:
            for name, pat in NON_CITED:
                m = re.search(pat, text, re.I)
                if m: hit(name, m)
            for n in names:
                m = re.search(rf"\b{_flex(n)}\b[\s\S]{{0,80}}?{C1_VOCAB}|{C1_VOCAB}[\s\S]{{0,80}}?\b{_flex(n)}\b", text, re.I)
                if m: hit("entity_near_c1_vocabulary", m); break
        if found:   # one refusal per field; every pattern that fired is named
            refused.append({"item": item, "field": path, "class": "engine_relationship",
                            "pattern": "+".join(n for n, _ in found), "match": found[0][1]})
        if cited and names and CITED_FUNDING_WORDS.search(text):
            for n in names:
                if re.search(rf"\b{_flex(n)}\b", text, re.I):
                    reported.append({"item": item, "field": path, "class": "cited_funding", "entity": n}); break
    return refused, reported


def main(argv):
    if argv[:1] == ["selftest"]:
        import gate_f4_selftest; return 0 if gate_f4_selftest.run() else 1
    if argv[:1] != ["scan"]: print(__doc__); return 3
    a = argv[1:]
    if len(a) < 3 or a[0] != "--patterns": print("usage: scan --patterns FILE packet.json...", file=sys.stderr); return 3
    try:
        dyn, names, _, _ = load_patterns(a[1])
        out = []
        for f in a[2:]:
            r, rep = scan(json.load(open(f)), dyn, names); out.append({"file": f, "refused": r, "reported": rep})
    except Exception as e:
        print(json.dumps({"error": str(e)})); return 3
    print(json.dumps(out, indent=1))
    return 2 if any(o["refused"] for o in out) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
