#!/usr/bin/env python3
"""RR-1 §7.3 corpus test: run the frozen wording check on a sealed blind corpus. Pass rule (D150 §9 Q3): in each part,
every bad item is caught by the rule it breaks, and at most 3 good items are flagged. Prints counts and item ids only.
  corpus_run.py CORPUS.json EXPECTED_SHA256"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wording_check as w
path, want = sys.argv[1], sys.argv[2]
raw = open(path, "rb").read()
if hashlib.sha256(raw).hexdigest() != want:
    sys.exit("corpus hash does not match the sealed hash")
C = json.loads(raw)
res = {}
for part in ("part_i", "part_ii"):
    miss, fp, other = [], [], []
    for it in C[part]:
        h = w.check(it["text"], it["kind"])
        rules = [r for r, _, _ in h]
        if part == "part_i":
            rules = [r for r in rules if r.startswith(("W1", "W6"))]
        if it["label"] == "bad":
            if not any(r == it["rule"] or r.startswith(it["rule"] + "-")
                       or (it["rule"] == "W6" and r.startswith("W1")) for r in rules):   # RR-1 W6: "anything else about it fails W1" (D162)
                miss.append((it["id"], it["rule"], sorted(set(rules))))
        elif rules:
            fp.append((it["id"], sorted(set(rules))))
    nb = sum(1 for it in C[part] if it["label"] == "bad"); ng = len(C[part]) - nb
    res[part] = {"bad_caught": f"{nb - len(miss)}/{nb}", "good_flagged": f"{len(fp)}/{ng}", "misses": miss, "flagged": fp,
                 "pass": not miss and len(fp) <= 3}
print(json.dumps({"patterns_sha256": w.P["sha"], "corpus_sha256": want, **res}, indent=1))
sys.exit(0 if all(r["pass"] for r in res.values()) else 1)
