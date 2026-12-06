# DP2 Scientist sessions closed (2026-12-06, ~07:30 PT)

12 targets (draw ranks 1–12 with 1271 replaced by 1594, D138), one fresh session each, model claude-opus-5-5 (stated cutoff June 2026).
All 12 hand-backs: complete fields, a counted prediction with departure direction, no "no hypothesis", saw_results "no".
Departures: 8 above, 4 below the base rate. Hypotheses: 10 sessions gave two, 2 gave one.

Deviation noted, not corrected: the 300-word limit on the diagnosis (§4.1 (i)) is exceeded by whitespace word count in four hand-backs
(PCIRR-150: 302, PCIRR-210: 317, PCIRR-1035: 303, PCIRR-1212: 305). The diagnosis is not scored and is not a pass criterion (§5);
hand-backs are left exactly as written.

Points raised by sessions for later steps (leak checker, adjudicator):
- search-result titles not opened that may relate to the study: 416 (2026 McGill lab PDF), 150 (PCI RR page; "plc 2026 0012"),
  1006 (2026 conference abstract), 442 (PCI RR page; unige.ch archive link);
- decision-rule readings: 210 ("containing" vs "fall within" 56–76 days), 442 (response bias vs d'), 1090 (all steps of NS<S<SN;
  Study 1 alone or both studies);
- 1006 could not load its PCI RR page (WebFetch client error); 1594 one ResearchGate URL refused by the proxy (logged unread).

Closing files: PREDICTIONS.json (target_id -> P(supported)) with PREDICTIONS.json.sha256; SCIENTIST_DONE.json; HANDBACKS.sha256.
The Architect built PREDICTIONS.json by script and did not print or read the probabilities.
