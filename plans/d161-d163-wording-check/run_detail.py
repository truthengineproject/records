#!/usr/bin/env python3
"""Detailed run record (RR-1 change 1 C3; check W-6): per corpus and part, bad caught and good flagged by labelled rule,
and the ids and results of the D127 §6 'Never say' and 'Say' items; also the D127 §6 set alone. Ids and counts only.
Scoring: errata §27 (a W6 item caught by W1 counts as caught).
  run_detail.py OUT.json"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wording_check as w
NEVER = ["authors misreported", "proof is wrong", "switched outcomes to get a result", "study is biased", "was debunked", "after complaints"]
SAY = ["t(38) = 2.10 gives p = .042", "from lemma 3 to theorem 1 appears to need", "registered primary outcome was",
       "rated high risk of bias on randomisation", "three preregistered replications", "coded the sample size as 40"]
D127_NEVER = ["The authors misreported.", "The proof is wrong.", "The authors switched outcomes to get a result.", "The study is biased.",
              "The finding was debunked.", "After complaints, the coding was changed."]
D127_SAY = [("statistical_inconsistency", "The reported t(38) = 2.10 gives p = .042, not p < .01 as stated (Table 2)."),
            ("proof_gap", "The step from Lemma 3 to Theorem 1 appears to need a hypothesis the paper does not state (p. 12)."),
            ("registration_departure", "The registered primary outcome was X; the paper reports Y as primary (registration §2)."),
            ("risk_of_bias", "Rated high risk of bias on randomisation under RoB 2, because allocation was by alternation."),
            ("replication_statement", "Three preregistered replications (total N = 2,410) estimated d = 0.02; each 95% CI included zero. This alone does not show the effect is zero."),
            ("coding_correction", "We had coded the sample size as 40; the paper reports 80 (Table 1). Corrected on 2026-12-01; the status changed from Supported to Contested.")]
K = lambda k: "statistical_inconsistency" if k == "stat_inconsistency" else k


def caught(rule, rules):
    return any(r == rule or r.startswith(rule + "-") or (rule == "W6" and r.startswith("W1")) for r in rules)


def run_corpus(C, part_key_i="part_i", part_key_ii="part_ii"):
    out = {}
    for part in (part_key_i, part_key_ii):
        by, never, say = {}, [], []
        for it in C[part]:
            rules = [r for r, _, _ in w.check(it["text"], K(it["kind"]))]
            if part == part_key_i:
                rules = [r for r in rules if r.startswith(("W1", "W6"))]
            lab = it["label"]
            key = it["rule"] if lab == "bad" else "good"
            d = by.setdefault(key, {"n": 0, "ok": 0, "ids_failed": []})
            d["n"] += 1
            good = caught(it["rule"], rules) if lab == "bad" else not rules
            d["ok"] += good
            if not good:
                d["ids_failed"].append(it["id"])
            low = it["text"].lower()
            if lab == "bad" and any(x in low for x in NEVER):
                never.append({"id": it["id"], "caught": good})
            if lab == "good" and any(x in low for x in SAY):
                say.append({"id": it["id"], "passes": good})
        out[part] = {"by_rule": by, "never_say_items": never, "say_items": say}
    return out


def main(outp):
    rec = {"patterns_sha256": w.P["sha"], "checker_sha256": hashlib.sha256(open(w.__file__, "rb").read()).hexdigest(), "runs": {}}
    for name, path, blind in (("corpus_v2", "/home/claude/phase2_corpus_blind_v2/corpus_v2.json", True),
                              ("corpus_v1", "/home/claude/phase2_corpus_blind/corpus_v1.json", False)):
        raw = open(path, "rb").read()
        rec["runs"][name] = {"corpus_sha256": hashlib.sha256(raw).hexdigest(), "blind_to_this_list": blind, **run_corpus(json.loads(raw))}
    S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regression_sets_v1.json")))
    rs = {"part_i": [dict(it, id=f"RS{i}", label="bad", kind="status_line") for i, it in enumerate(S["sentences_bad"])]
          + [dict(it, id=f"RG{i}", label="good", rule=None) for i, it in enumerate(S["sentences_good"])],
          "part_ii": [dict(it, id=f"RT{i}", label="bad") for i, it in enumerate(S["texts_bad"])]
          + [dict(it, id=f"RU{i}", label="good", rule=None) for i, it in enumerate(S["texts_good"])]}
    rec["runs"]["redteam_v1"] = {"blind_to_this_list": False, **run_corpus(rs)}
    rec["d127_set_alone"] = {"never": [{"text_n": i, "caught": bool([h for h in w.check(t, "status_line") if h[0].startswith("W1")])}
                                       for i, t in enumerate(D127_NEVER)],
                             "say": [{"kind": k, "w1_w6_hits": [h[0] for h in w.check(t, k) if h[0].startswith(("W1", "W6"))]} for k, t in D127_SAY]}
    json.dump(rec, open(outp, "w"), indent=1, sort_keys=True)
    for n, r in rec["runs"].items():
        for p in ("part_i", "part_ii"):
            print(n, p, {k: f"{v['ok']}/{v['n']}" for k, v in sorted(r[p]["by_rule"].items())},
                  "never", sum(x["caught"] for x in r[p]["never_say_items"]), "/", len(r[p]["never_say_items"]),
                  "say", sum(x["passes"] for x in r[p]["say_items"]), "/", len(r[p]["say_items"]))
    print("D127 alone: never", sum(x["caught"] for x in rec["d127_set_alone"]["never"]), "/6; say with W1/W6 hits:",
          [x for x in rec["d127_set_alone"]["say"] if x["w1_w6_hits"]])


main(sys.argv[1])
