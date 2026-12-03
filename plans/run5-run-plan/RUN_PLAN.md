# Teaching audit run 5: run plan (sealed before the sample is drawn)

**Written:** 2026-12-02 by the Architect · **Under:** A2 (D76, seal 30b9559f…), as amended by A2 change 1 (D123, seal 258cfff4…); flag rule fixed by AG1 (resolved 2026-12-02: majority of 3, any of 3 reported alongside) · This plan only fixes the operating details A2 leaves to the run (seeds, script, files, steps). It changes no A2 rule.

## Seeds (fixed here, before any draw)
- **Sample:** 20261203 (`make_sample5.py`).
- **Audit batches:** `--batch-seed 20261204`, `--batch-size 10` (90 lessons → 9 batches, 27 auditor requests).
- **Pass reshuffle:** `--audit-seed 20261205` (`Random(audit_seed + pass)`).

## Sample (A2 items 1–2)
- `make_sample5.py` sha256 `da43ca7286139314b3cc34f9937d76e9340385c838aef9dcd47c939a6440cd1f`: run 4's method on store v0.3 (`883f44bf…`, opened read-only). Pools as in run 4; it stops if the three concept pools are not 4 / 8 / 17 as A2 assumes.
- **80 real:** 4 Contested, 8 other concepts, 12 Disfavored / Commonly held, 24 effects, 16 papers, 16 unsplit records.
- **10 planted controls** on nodes outside the 80: T3 ×2 and T2 ×2 from Disfavored / Commonly held; T1 ×2 and T6 ×2 from effects; T5 ×2 from papers.
- All 90 shuffled under neutral ids P01–P90; personas rotate novice / informed skeptic / over-generalizer by position; `topic_hint` = the node's statement, first 55 characters (as in run 4).
- Seeded reserve order per pool; replacement rule as in run 4 (a lesson blocked twice, or that cannot be completed, is replaced by the first unused reserve node of its pool, logged, and never shown to an auditor).

## Roles and custody
- **Key holder** (a fresh single-role session): checks the script and store hashes, runs `make_sample5.py` once, keeps `keyholder/sample_key.json` (strata, planted types, reserves) to itself, and hands over only `plan.json` and the two sha256 values. Later the key holder plants the 10 controls into `R5/lessons/` (same method as runs 2–4, originals kept, hashed before and after) and scores against the key.
- **Architect:** never opens `keyholder/`. Runs the harness on `plan.json`.

## Steps
1. Seal this plan (convention b), chain and timestamp it (FreeTSA + OpenTimestamps). **Then** the key holder draws.
2. Key holder: draw; report `plan.json` and `sample_key.json` hashes; both chained.
3. Dry run with the real plan and seeds: `run5.py --run-dir DRY5 --plan plan.json --batch-seed 20261204 --audit-seed 20261205 --batch-size 10 --dry-run`. GA-1 gate (D108) on the request files; any D57 hit not already reviewed goes to the user before the real run.
4. Real run (harness 0.5.2, `HARNESS.sha256` 335659cb…): `--stage prepare`, `lessons`, `mech`; key holder plants; `--stage audit`; key holder scores under A2 item 6 (validity ≥ 9/10 planted, incl. T1, T2, T6, under majority of 3; pass ≤ 4/80 real flagged).
5. Cost: measured from usage and ledgered; budget plan ceiling as in `BUDGET-PLAN-2026-12.md`.

SEAL sha256 c3a2a7f655497e4af02733d7f47eb7e91086e86c47b4d7d61be562bed5e07873 (convention b)
