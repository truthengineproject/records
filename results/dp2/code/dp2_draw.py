#!/usr/bin/env python3
"""DP2 assignment draw (pre-registration §3.3–§3.4).

  dp2_draw.py run <screened_list.csv> <LIST.sha256> <height> <hash_A> <hash_B> <outdir> --committed-before <height_of_commit_attestation>
      The screened list (column `pcirr_id`, one row per passing candidate) must be sorted by PCI RR record id ascending and
      match LIST.sha256. Both explorer readings must agree. The list's OpenTimestamps attestation height must be BELOW
      `height`. Writes ASSIGNMENT.csv (rank, pcirr_id, role: assigned for ranks 1-12 / replacement after) and DRAW.json.
  dp2_draw.py selftest

seed = int.from_bytes(sha256(bytes.fromhex(block_hash)), "big"); random.Random(seed).shuffle(list); first 12 assigned.
Fewer than 8 rows: the draw is refused and DP2 stops and reports (§3.4).
"""
import csv, hashlib, json, os, platform, random, sys

N_ASSIGN, N_MIN = 12, 8


def sha256_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def seed_of(h):
    h = h.strip().lower()
    if len(h) != 64 or any(c not in "0123456789abcdef" for c in h):
        sys.exit("block hash must be 64 hex characters")
    return int.from_bytes(hashlib.sha256(bytes.fromhex(h)).digest(), "big")


PY = (3, 13)   # N2: pinned Python minor version (random.Random's shuffle is version-stable, but pinned anyway)


def run(list_csv, sha_file, height, hash_a, hash_b, outdir, committed_before):
    if sys.version_info[:2] != PY:
        sys.exit(f"Python {PY[0]}.{PY[1]} required (pinned), got {platform.python_version()}")
    if hash_a.strip().lower() != hash_b.strip().lower():
        sys.exit("explorer readings disagree: the draw waits")
    if int(committed_before) >= int(height):
        sys.exit("the list's timestamp is not below h: the draw is refused (h moves by the §3.3 rule)")
    want = open(sha_file).read().split()[0]
    if sha256_file(list_csv) != want:
        sys.exit("screened list does not match its committed hash")
    ids = [r["pcirr_id"].strip() for r in csv.DictReader(open(list_csv, encoding="utf-8"))]
    key = lambda x: (len(x), x) if x.isdigit() else (10**9, x)
    if ids != sorted(ids, key=key) or len(set(ids)) != len(ids):
        sys.exit("list must be sorted by PCI RR record id ascending, without duplicates")
    if len(ids) < N_MIN:
        sys.exit(f"only {len(ids)} screened targets (< {N_MIN}): DP2 stops and reports")
    order = list(ids)
    random.Random(seed_of(hash_a)).shuffle(order)
    if os.path.exists(outdir) and os.listdir(outdir):
        sys.exit("output directory is not empty")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "ASSIGNMENT.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["rank", "pcirr_id", "role"])
        for i, x in enumerate(order, 1):
            w.writerow([i, x, "assigned" if i <= N_ASSIGN else "replacement"])
    rec = {"height": int(height), "block_hash": hash_a.strip().lower(), "list_sha256": want, "n_screened": len(ids),
           "n_assigned": min(N_ASSIGN, len(ids)), "assignment_sha256": sha256_file(os.path.join(outdir, "ASSIGNMENT.csv")),
           "python": platform.python_version(), "script_sha256": sha256_file(os.path.abspath(__file__))}
    json.dump(rec, open(os.path.join(outdir, "DRAW.json"), "w"), indent=1)
    print(f"DP2 draw: {rec['n_assigned']} assigned of {len(ids)}; full order:")
    for i, x in enumerate(order, 1):
        print(f"  {i:3d}  {x}  {'assigned' if i <= N_ASSIGN else 'replacement'}")
    return order


def selftest():
    import tempfile, io, contextlib
    with tempfile.TemporaryDirectory() as d:
        def mk(n):
            p = os.path.join(d, f"l{n}.csv")
            with open(p, "w", newline="") as f:
                w = csv.writer(f); w.writerow(["pcirr_id"]); [w.writerow([str(100 + i)]) for i in range(n)]
            s = os.path.join(d, f"l{n}.sha256"); open(s, "w").write(sha256_file(p) + "  x\n"); return p, s
        p, s = mk(20); H = "00" * 31 + "ab"
        def refused(*a):
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    run(*a)
                return False
            except SystemExit:
                return True
        assert refused(p, s, 1000, H, "11" * 32, os.path.join(d, "o1"), 900), "explorer disagreement"
        assert refused(p, s, 1000, H, H, os.path.join(d, "o2"), 1000), "commit not below h"
        p7, s7 = mk(7)
        assert refused(p7, s7, 1000, H, H, os.path.join(d, "o3"), 900), "fewer than 8"
        with contextlib.redirect_stdout(io.StringIO()):
            o = run(p, s, 1000, H, H, os.path.join(d, "o4"), 900)
        o2 = list(str(100 + i) for i in range(20)); random.Random(seed_of(H)).shuffle(o2)
        assert o == o2, "draw not reproducible"
        rows = list(csv.DictReader(open(os.path.join(d, "o4", "ASSIGNMENT.csv"))))
        assert sum(r["role"] == "assigned" for r in rows) == 12 and rows[12]["role"] == "replacement"
        assert refused(p, s, 1000, H, H, os.path.join(d, "o4"), 900), "non-empty outdir"
        open(p, "a").write("999\n")
        assert refused(p, s, 1000, H, H, os.path.join(d, "o5"), 900), "tampered list"
    print("dp2_draw selftest: PASS (explorer agreement; commit below h; >= 8 rows; reproducible seeded shuffle; 12 assigned + "
          "ordered replacements; empty outdir; list hash)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "selftest":
        selftest()
    elif a[0] == "run":
        run(a[1], a[2], a[3], a[4], a[5], a[6], a[a.index("--committed-before") + 1])
    else:
        sys.exit(__doc__)
