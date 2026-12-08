#!/usr/bin/env python3
"""Release-screen wording check for the teaching renderer v0.4.1 (RV-7, RV-16; RR-1 §6, §7.1). The teaching agent has
no build step, so before each release that touches it this script renders every claim in check mode (source text
masked) and runs W1/W6 on the project's own words, with the same reviewed allow-list as the site; it also renders
every claim normally, so a finding that would be withheld is reported. Ids, rules and offsets only.
  python3 -I wording_screen.py STORE_DB"""
import hashlib, json, os, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import answer, wording_check as w, rr1_display as rr1
ALLOW = {(x["claim_id"], x["rule"], x["span_sha256"]): x["count"] for x in json.load(open(os.path.join(HERE, "wording_allow_v1.json")))["allow"]}
con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
bad = withheld = 0
for (cid,) in con.execute("SELECT id FROM claims ORDER BY id").fetchall():
    answer.CHECK_MODE = True
    try:
        t = answer.masked(answer.render(con, cid))
    finally:
        answer.CHECK_MODE = False
    keyed = {}
    for r, a, b in w.check(t, "status_line"):
        k = (cid, r, hashlib.sha256(t[a:b].encode()).hexdigest())
        if k in ALLOW:
            keyed.setdefault(k, []).append((r, a, b))
        else:
            bad += 1
            print(f"{cid}\t{r}@{a}-{b}")
    for k, hs in keyed.items():                     # an allowed key covers exactly its approved count (C-4)
        if len(hs) != ALLOW[k]:
            bad += len(hs)
            print(f"{cid}\t{k[1]} allowed {ALLOW[k]}, found {len(hs)}")
    rr1.STALE_OPEN.clear()
    out = answer.render(con, cid)
    if "withheld until a problem" in out or "citation withheld" in out or rr1.STALE_OPEN:
        withheld += 1
        print(f"{cid}\twithheld or awaiting approval: " + " ".join(sorted(rr1.STALE_OPEN) or ["finding or citation"]))
if w.PATTERNS_SHA256 is None:
    print("pattern list not frozen"); bad += 1
print(f"wording_screen: {'PASS' if not bad and not withheld else 'FAIL'} ({bad} hits, {withheld} withheld)")
sys.exit(1 if bad or withheld else 0)
