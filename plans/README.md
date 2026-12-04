# Sealed plans

Each folder holds one approved plan or rule, copied byte for byte from the sealed or recorded text. Most also have its proofs (exceptions are noted in the funding rules section): four OpenTimestamps files (Bitcoin) and a FreeTSA signed timestamp. The step-by-step guide is in [`examples/pp1-change3/`](../examples/pp1-change3/README.md), which also holds the FreeTSA certificates. For example, from inside `plans/d83-dp2-prereg/`:

```
sha256sum dp2-prereg.md
openssl ts -verify -data dp2-prereg.md -in freetsa/dp2-prereg.md.tsr -CAfile ../../examples/pp1-change3/freetsa/cacert.pem -untrusted ../../examples/pp1-change3/freetsa/tsa.crt
ots info opentimestamps/dp2-prereg.md.alice.btc.calendar.ots
ots verify -f dp2-prereg.md opentimestamps/dp2-prereg.md.alice.btc.calendar.ots
```

**Some Bitcoin proofs are shipped as the calendars' pending files:** D107, D108 and D106 (submitted 2026-11-29), D91, and D94–D96 (see their rows; their block heights come from our upgrade check). `ots upgrade <file>.ots` fetches the confirmation from the calendar and completes the proof. **Two of the tests in the table below have now produced results:** AG1 (D79, in [`results/ag1/`](../results/ag1/)) and teaching run 5 (D76, in [`results/run5/`](../results/run5/)). Discovery pilot 2 (D83, D88) has screened its candidates and committed the screened list ([below](#dp2-committed-screened-list)); its draw and predictions are still to come. The three mathematics rules are not yet fully in use. The plans are published so that you can check that results were scored by the rules written in advance.

**Known labels in these sealed texts.** Sealed files can't be edited, so here are the corrections to labels inside them. Each plan's FreeTSA time is the authority for when it was fixed.

| Plan | The sealed text says | The correct reading |
|---|---|---|
| D79 | ratified "~11:55 PT" (twice) | ratified before 11:48:16 PT, the FreeTSA time; "~11:55" was an estimate written after the fact |
| D80 | ratified "~12:40 PT" (twice) | ratified before 12:11:15 PT, the FreeTSA time |
| D82 | ratified "~13:25 PT" (twice) | ratified before 13:16:32 PT, the FreeTSA time |
| D83 | status "v2, 2026-11-24 ~14:00 PT" | the drafting estimate; sealed at 13:47:12 PT |
| D89 | title says "(draft v2)" | ratified as v2.1, as its own status line says |
| D96 (CS-1) | status "ratified ~14:58 PT" | ratified before 14:01:26 PT, the FreeTSA time of the sealed text; "~14:58" was a wrong estimate typed before sealing |
| D91 (C1 text) | title "(draft v2)"; status "Not sealed" | ratified as v2.1 (D91); sealed with its supporting rules on 2026-11-29 (D108) |
| D91 (C1 text) | decision 5: seal before the AI for Science application | the application is deferred by the project lead until the system has been tested further (D108); nothing has been sent |
| D76 (run 5) | item 3: teacher "at temperature 0", learner and auditors "at temperature 1.0"; pin "harness 0.5.1 `HARNESS.sha256` `348db5fa…`" | no temperature field for any role (the model's default); harness 0.5.2, `HARNESS.sha256` `335659cb…` (D123, [below](#d123-temperature-amendment)) |
| D83 (DP2) | §9: "temperature 0 for every harness role"; "Harness: `te_api.py` sha256 `8807790d…`" | no temperature field (the model's default); client `te_api_r2.py` `10668134…` (D123) |
| D83 (DP2) | §3.3: "h = 977740" | the list was not committed by then (it was committed on 4 December UTC), so h moved by §3.3's own rule to "the first block at least 300 blocks after the commit". We count from the block that confirmed the commit's Bitcoin proofs, 978706; this is the later of the possible readings, since the chain tip at the commit's FreeTSA time was lower. So **h = 979006** ([below](#dp2-committed-screened-list)) |
| D88 (DP2 runner) | runner "v4.1 … `247ab47a…`"; client "`api/te_api.py` … `8807790d…`"; "temperature 0" | runner v4.2 `cc5e98cc…`; client `te_api_r2.py` `10668134…`; no temperature field (D123) |

| Decision | Folder | What it is, in plain words | FreeTSA time (UTC) | Bitcoin blocks |
|---|---|---|---|---|
| D76 | [`d76-teaching-run5-a2/`](d76-teaching-run5-a2/) | **Teaching test, run 5.** Can the system's Teaching Agent explain claims while reporting their status and uncertainty honestly? 80 real lessons and 10 deliberately flawed control lessons, checked by separate, freshly started AI auditor passes (the same model as the teacher) through a logged, pinned interface. | 2026-11-24 18:56:43 | 977408, 977410 |
| D79 | [`d79-ag1-auditor-agreement/`](d79-ag1-auditor-agreement/) | **How much do the auditors agree?** It re-audits 100 earlier lessons three times. The result fixes, in advance, how many auditor passes must flag a lesson before it counts as flagged in run 5. If agreement is too low, run 5 cannot go ahead until the auditor instructions are revised and this study is repeated. | 2026-11-24 19:48:16 | 977408, 977410 |
| D80 | [`d80-ma9-math-disputes/`](d80-ma9-math-disputes/) | **Disputes about mathematical proofs.** How a disagreement over one step of a proof is classified, what evidence each side may bring, and how it is settled. A formal machine-checked proof counts only if a separate review confirms it proves the same thing. *Not yet in force.* | 2026-11-24 20:11:15 | 977410 |
| D82 | [`d82-math-profile-v1.6/`](d82-math-profile-v1.6/) | **The mathematics rulebook, v1.6.** What counts as evidence for a mathematical claim, what each status means, and the order in which problems with a proof decide its status. The status rules are fixed in code, which is the authority (the code will be published in a later release). | 2026-11-24 21:16:32 | 977417, 977418 |
| D83 | [`d83-dp2-prereg/`](d83-dp2-prereg/) | **Discovery pilot 2.** An AI "Scientist" predicts whether 12 registered studies, accepted before their data exist, will support their main hypothesis. These are studies accepted in principle before their results are known. Its predictions are compared with two sceptical AI forecasters, a coin flip and the historical base rate (44%). Scored by Brier score only; nothing it predicts changes any status in the system. | 2026-11-24 21:47:12 | 977425, 977426 |
| D88 | [`d88-dp2-addendum-r1/`](d88-dp2-addendum-r1/) | **The program that runs discovery pilot 2's AI roles.** Its safeguards include: the sceptics see exactly the committed study texts; a dry run comes first; every call is logged; and a flag from the check for already-known outcomes is a failure unless the project lead clears it with a logged reason. | 2026-11-24 22:49:06 | 977427, 977431 |
| D89 | [`d89-ma1-ma7/`](d89-ma1-ma7/) | **Checking formal proofs and searching the literature.** When does a machine-checked proof really prove the original claim (two reviews, both must pass, at least one by an audited setup, plus a named expert's sign-off)? And which sources must be searched before a result is called new? The literature-search rules (MA7) are adopted. *The proof check (MA1) is not yet in force:* it must first pass a test with deliberately planted faults, and the rulebook's code must be amended (v1.7). | 2026-11-24 22:58:51 | 977428, 977431 |
| — | [`run5-run-plan/`](run5-run-plan/) | **Run 5's run plan.** The operating details plan D76 leaves to the run: the three seeds, the sampling script's fingerprint, who holds the answer key, and the steps. It changes no rule. Sealed before the sample was drawn; results in [`results/run5/`](../results/run5/). | recorded in the record chain 2026-12-02 21:16:34 ([below](#held-back-records-fixed-through-the-record-chain)) | 978523 |
| D123 | (sealed text held back; [summary below](#d123-temperature-amendment)) | **No temperature setting for DP2 and run 5.** The model these plans pin refuses temperature 0, and a newer API version refuses any temperature setting, so requests now leave the field out. | recorded in the record chain 2026-12-02 20:52:11 | 978523 |
| D107 | [`d107-funding-register-c2/`](d107-funding-register-c2/) | **Funding rules in practice.** The public funding register (who pays for the project, and on what terms; currently no outside funders) and the checklist every funding offer must pass before it is accepted or applied for. Both are designed so that money can fund the engine but never a result. The live register is [`register/REGISTER.md`](../register/REGISTER.md). *D59, D106 and the C1 text are published in the funding rules section below. C1's store, gate and code amendments (SA-1, GA-1, CS-1) are published with their code further below.* | 2026-11-29 22:30:50, 22:30:55 | pending |

## Held back for now: the M1 mathematics pilot

The M1 pilot's procedures (how papers are selected, searched and screened) are not published yet, because the pilot is running. Its design controls appear in the mathematics rulebook (D82). Its papers are chosen at random using the hash of Bitcoin block **977,596**, which had not been mined when the rules were sealed.

What you **can** check now: [`held-back/m1-pilot/`](held-back/m1-pilot/) holds the Bitcoin and FreeTSA proofs for every M1 file that was timestamped directly before that block. Other M1 files (later script versions, the procedures text, the fingerprint lists) are fixed indirectly: their fingerprints are listed inside these timestamped files or in the record chain. Each proof is tied to the file's fingerprint, listed below. The files themselves come later. When they do, you will be able to confirm they are the same files and were fixed before the selection block existed. (One M1 rule, PP-1 change 3, is already published in full in [`examples/pp1-change3/`](../examples/pp1-change3/).)

| Decision | Folder | What it is | SHA-256 fingerprint | FreeTSA time (UTC) | Bitcoin blocks |
|---|---|---|---|---|---|
| D71 | `d71-frame-seal` | The frame seal: the document that fixes the 23,869-paper sampling frame (by its files' fingerprints) and the draw rule | `7d6ff05acc480d0a405f59a98110c4c9637c168b27a8bb42b7826a764e06a8d2` | 2026-11-24 17:40:18 | 977398, 977399 |
| — | `rehearsal-draw.py` | An earlier version of the draw script, used in a rehearsal and superseded by D75's | `caa48065497e283f1bd238c49e9e5d63472f91c44a422040a9c5c2304e2e3867` | 2026-11-24 18:34:50 | 977408, 977410 |
| D75 | `d75-draw.py` | The draw script: turns the block hash into the order of papers | `a34d54e20761bb66ab523b456bb9ddea419b6bdef4fd8cbb2a29aeb1354d5c2a` | 2026-11-24 18:51:48 | 977408, 977410 |
| D75 | `d75-regsearch.py` | The script that plans and logs the registration searches | `8a1d4af20a5b214f7f8826f636f184c5aeaa86f0c7a327a20202d0647ebf4aa5` | 2026-11-24 18:51:54 | 977408, 977410 |
| D75 | `d75-targets_meta.py` | The script that gathers each drawn paper's details (the D75 version; replaced at D77 by a version fixed in the procedures fingerprint list) | `90b4ff8eccdb5acf0ed30f4bb9e9ef5b96adbdd589597a8f8b65085d6d601f94` | 2026-11-24 18:51:59 | 977408, 977410 |
| D75 | `d75-pp1-v2-with-scripts` | The audited procedures amendment PP-1 (v2), stamped with its scripts | `654585b3b2742a8c164c79e27d34bda56d32b715c8b01f1e36d6505ef6473325` | 2026-11-24 18:52:05 | 977408, 977410 |
| D75 | `d75-pp1` | PP-1 as ratified, with its seal line | `1d8935cd7079bca8f18109efa306c6ccf3f3c48bbd76a539734b540d21991f72` | 2026-11-24 18:56:09 | 977408, 977410 |
| D77 | `d77-pp1-change1` | PP-1 change 1: how freely available paper copies are obtained | `e249865886f79b84f6da22a758c0357e26849e8776adfeba8cb874be59c1fedf` | 2026-11-24 19:39:54 | 977408, 977410 |
| D81 | `d81-pp1-change2` | PP-1 change 2: what happens when a search stalls | `a3712c1ee39fcf3ba90e3bd9788fd73312ea7116ec11379abd4411dffe504646` | 2026-11-24 20:51:32 | 977416 |
| D90 | `d90-afp_index_search.py` | The search script named in PP-1 change 3 | `694a227edc0dd72a60a7cd2d8c24d3c10eee2cb8d3bdac6dc89e71d22bc1aa8f` | 2026-11-25 11:51:01 | 977516, 977519 |
| — | `chain-head-e3c0d7c2b65a1a9f` | The pilot's append-only record chain, as it stood at each seal. Each later head contains every earlier one, so the latest (`5b372cb4…`) covers them all. (One head between these, `64ac989e…`, is not shown because its Bitcoin proofs were still pending; it is contained in `5b372cb4…`.) | `e3c0d7c2b65a1a9f36782a8d4c3da0f6e57811e3b3b6c69137fdc8768f74c433` | 2026-11-24 18:56:15 | 977408, 977410 |
| — | `chain-head-0d63e5a7401376ba` | (chain head) | `0d63e5a7401376bae71d0060d367caac9954e86bea887772fd1b6bc8b7ddc9da` | 2026-11-24 18:37:07 | 977408, 977410 |
| — | `chain-head-63f6c87adbc32e0c` | (chain head) | `63f6c87adbc32e0c2a4731ba39ea0686ffa11be90f653e6d969d9781289eb048` | 2026-11-24 18:52:11 | 977408, 977410 |
| — | `chain-head-9acb2341fab47595` | (chain head) | `9acb2341fab4759516cc8d3604d93bc91204cb3ec90f1558b11c4839bec6ee46` | 2026-11-24 19:39:59 | 977408, 977410 |
| — | `chain-head-9deb4dd389094241` | (chain head) | `9deb4dd38909424175e5128e958d081ba118ae5484f50ff2eabb1a9824e3ad9c` | 2026-11-24 20:51:39 | 977416 |
| — | `chain-head-5b372cb43708d6ba` | (chain head, after D90) | `5b372cb43708d6ba3797c56e78754c8fa0d204fdd824a617b01f9b5e77ce46d2` | 2026-11-25 11:51:08 | 977516, 977519 |

Each held-back folder holds the four `.ots` proofs, the FreeTSA reply (`.tsr`) and the request (`.tsq`). Without the file you can still read the FreeTSA reply with `openssl ts -reply -in <file>.tsr -text`, which shows the fingerprint and time, and inspect each `.ots` proof with `ots info`. To check that a proof belongs to the file, you need the file itself, once it's released.

## D123 temperature amendment

**Ratified 2 December 2026.** It changes plans D76 (teaching run 5) and D83 and D88 (discovery pilot 2) in one respect: requests to the model no longer set a temperature.

- **Why.** Both plans pin `claude-opus-5-5` with explicit temperatures (0 for DP2's roles and run 5's teacher; 1.0 for run 5's learner and auditors). Anthropic's documentation for this model says requests must leave temperature, top_p and top_k out, and that a newer API version rejects them even at their default values. The project's own test calls agreed: temperature 0 was refused, and requests with no temperature were accepted.
- **Change.** No temperature field is sent for any role; the model samples at its default (1.0). The original settings stay on record in every run manifest.
- **Code.** A new client, `te_api_r2.py` (sha256 `10668134bf94d1089c75e0091365a33997a1b213a4f740eae52a28b529590178`), leaves the field out; the client the earlier plans pin is unchanged (it was edited briefly on 2 December while the amendment was drafted and restored byte-identical; the held-back text records the window and why no call is thought to have used it). DP2's runner becomes v4.2 (`dp2_api.py`, `cc5e98cc8f481a20de431c0561e599e2ff2a06545aef8fd10ee7255cf62823ac`). Run 5's harness becomes 0.5.2 (`HARNESS.sha256` `335659cb7745ffef90a0157fb52f91a5001e4e86d631b827740e69989abba5da`); its self-test passed 30 of 30. The code will be published in a later release.
- **What it costs.** The plans fixed temperature 0 so that runs could be re-generated from their logs. That is no longer possible: each call is one sample. (Temperature 0 never guaranteed identical outputs either.) Every request and reply is still kept, so runs remain checkable and re-scorable. For DP2, every AI role now gives one sample, including the recall checks and the adjudicator whose verdict decides the scored outcome. DP2's comparisons, thresholds and decision rules are unchanged. For run 5, the teacher is now tested at the default temperature, closer to how runs 1–4 were taught; the learner and auditors were already at 1.0.
- **Before the first real call.** One logged test call to the model with no temperature field before DP2's first real step (made on 2 December: accepted), and a fresh dry run before run 5 (done).
- **Why the sealed text is held back.** The sealed text says it is to be published in this release; it is held back instead because it cites details of the M1 mathematics pilot, which is still running. It will be released with the pilot's files. Its fingerprint is `1b10f6f7a6d0796e940c6ea321531bb52116710a1c2acc3f7683ae6832473592` (whole file; its seal line is `258cfff41f05e9c114c081742a1dcda7fcbddc6a19042db06b9db53e1b263224`), recorded in the record chain when it was ratified (next section).

## DP2: committed screened list

DP2's screen (plan D83, §3.2) finished on 3 December 2026 (Pacific time; the list was committed at 03:12 UTC on 4 December): **33 pending Registered Reports passed**. Before the random draw, the plan requires the screened list to be committed: fingerprinted and timestamped before the block that seeds the draw is mined (§3.3). The list and the screen record (each target's "Supported if" line, quoted decision rule and protocol-extract fingerprint) are **held back until DP2's predictions are sealed**, because they point to the studies being forecast. Their fingerprints and proofs are published now, so anyone can later check that the list used for the draw is the one committed here.

| File (held back) | SHA-256 | FreeTSA time (UTC) | Bitcoin block (all four calendars) |
|---|---|---|---|
| `SCREENED_LIST.csv` (33 PCI RR record ids, ascending) | `d075cd8902858227e32c75c1b4633f1b8d9e6b38b965b868c96a02db6d2645f1` | 2026-12-04 03:12:22 | 978706 |
| `SCREEN_RECORD.json` | `cc269ee00264751222eaba8bafa5c1ea1bb1e37a18be04b234db68cc92bca1e3` | 2026-12-04 03:12:27 | 978706 |

- **Draw block:** h = 978706 + 300 = **979006**. Its hash, read from two explorers at 6 or more confirmations (both must agree), seeds the pinned draw script `dp2_draw.py` (`408f1422…`), which assigns 12 targets.
- **Proofs:** [`held-back/dp2-commit/`](held-back/dp2-commit/): the FreeTSA request and reply, and each calendar's pending OpenTimestamps file, which `ots upgrade` completes. Block heights are from our upgrade check (merkle roots compared against explorers).
- **Decisions:** three decisions taken during the survey and screen (D124–D126) are released with the DP2 files.

## Held back: records fixed through the record chain

Some records are timestamped indirectly: their fingerprints are entered in the project's append-only record chain (the chain also used by the M1 pilot, so it is held back while the pilot runs), and the chain file is timestamped after each entry. Each later chain file contains every earlier entry. [`held-back/record-chain/`](held-back/record-chain/) holds the proofs for these chain files: the FreeTSA reply and request, and the four calendars' pending OpenTimestamps files, which `ots upgrade` completes. The block heights come from our upgrade check, with each block's merkle root compared against two block explorers. When the chain is released, you can check that each file below is listed in it, before the time shown.

| Chain file (folder) | What it first records | SHA-256 of the chain file | FreeTSA time (UTC) | Bitcoin blocks (from our upgrade check) |
|---|---|---|---|---|
| `chain-head-26c8a381748ce502` | D123 ratified (the amendment's fingerprint above) | `26c8a381748ce5028f3963595fe8d06e1f71389e16ae1a36d2cfb3972a8aa4ac` | 2026-12-02 20:52:11 | 978523 |
| `chain-head-1f034392bb2f6483` | Run 5's run plan sealed (`RUN_PLAN.md`, `3a18e8cd87aa5cda991ff4c736c03fc1d4037575897117c6f91718ed7a5cdfde`), before the draw | `1f034392bb2f6483d2a5c439393a291212d5cd4e2fa93d5c825b357fcf2aebbc` | 2026-12-02 21:16:34 | 978523 |
| `chain-head-ff19d306988129a2` | Run 5's sample drawn: the lesson plan (`plan.json`) and the answer key's fingerprint | `ff19d306988129a298249dbea099277afddae2236cc0bb5bd62a32fcdd1a557c` | 2026-12-02 21:17:25 | 978525 (a.pool, alice), 978526 (b.pool, bob) |
| `chain-head-b85a9746e5076653` | Run 5's errors planted, before the audit: the fingerprints of all 90 lessons and of the planted edits | `b85a9746e50766538232f9fcb15e5c40709101d25c19e8ad9469c6d8b7e9c101` | 2026-12-03 00:04:34 | 978543 (a.pool, alice), 978545 (b.pool, bob); pending at release 8, added in release 9 |

## The funder-parity check (C1): sealed 2026-11-29 (D108)

C1 compares how claims linked to an interested funder are treated with matched claims that have no funder link. It was sealed on 2026-11-29, together with the rules and programs it runs on. **The seal record is held back for now:** it mentions details of the running M1 pilot, so it is released once the pilot's rules allow. Its proofs are in [`held-back/c1-seal/`](held-back/c1-seal/) (FreeTSA 2026-11-29 22:36:51 UTC; Bitcoin proofs pending).

| Item | Decision | Fingerprint (sha256) |
|---|---|---|
| C1 seal record (`C1-SEAL.md`, held back) | D108 | `822a0d1ced9bdba6dfd6de6e888539978fa3de455f72eca4767e81fbf5221542` (whole file; its seal line is `361c63c7e1ed2e6864c66b248fa32b924ca89a3e386e93dd3a61064038a826ac`) |
| D59 funding independence (seal) | D59 | `a71dbc34b123521e8263e1bd4860d3cc16cde02a171494b6534128d8c6363e54` |
| C1 text v2.1 (ratified-text hash) | D91 | `83b38721158bda7942f893ef35bbdc7f6e682166b2fd8b86f658e0d2e1be6446` |
| Store amendment SA-1 (seal) | D94 | `c4aa30390eb688ba553638489a3b1be6fbdbfe3e0eca7f96d79d3e0f1034d396` |
| SA-1 pin list `SA1.sha256` | D94 | `2d1ce17be638fef3486463d7009de1f5db466b0262280d5ffb413c8346722a65` |
| Gate amendment GA-1 (seal) | D95 | `92b078defcf9e27d9085826899b0631dc3206bc5da4237d07a7b13a913cdb157` |
| GA-1 pin list `GA1.sha256` | D95 | `9983a57fd6e8741b8cff651502cb044e1958253028e9bdf20fb0fc91a68c8ccc` |
| C1 scripts CS-1 (seal) | D96 | `fa09fe653b664e79d980612395e0a90eda65918459304d170879afa8db84e9db` |
| CS-1 pin list `C1CODE.sha256` | D96 | `2f947b45efdf3652dc587c663517634825b706b719f64f7297c59c7b7b6d404d` |
| Register v2.1 and C2 v2.1 (seals) | D107 | `bf5242d098545daed21c654a17284bf214234707e3c6cc80776ac7c6904a1115`, `e05a77abf82bbf02c196d058f4509022412f7301a70594fcfcc7a12b77920337` |

D59, the C1 text and D106 are published in the funding rules section below, and SA-1, GA-1 and CS-1, with their code, in the section after it. The C1 seal record itself stays held back.

## Funding rules (published 2026-11-29)

In these texts, "the user" is the project lead. They cite some project documents that are not yet public: D57 (the input gate), D58 (decision layers), principle P8, the C1 store specification (`c1-store-spec.md`, put into effect as SA-1 and GA-1; it holds C1's status order, matching fields and refuse patterns), the audit reports named in C1 §11 and in D106, and internal file paths. SA-1, GA-1 and CS-1 are published in the next section; the others will be released after screening.

| Decision | Folder | What it is, in plain words | When it was fixed | Proof |
|---|---|---|---|---|
| D59 | [`d59-funding-independence/`](d59-funding-independence/) | **Funding independence.** "Money can fund the engine, never a result": eight rules (F1–F8) and two checks (C1, C2), with the project lead's answers on restricted grants, concentration, interested funders and AI model providers. | The project's own record says 2026-11-21. **There is no outside timestamp:** D59 predates the project's timestamping (from 2026-11-23). Its seal line proves only that the text is unchanged since that line was written. The earliest outside evidence of this exact text is the C1 seal record (held back; FreeTSA 2026-11-29 22:36:51 UTC), which lists this fingerprint, and this release. | Seal line `a71dbc34b123521e8263e1bd4860d3cc16cde02a171494b6534128d8c6363e54` |
| D91 | [`d91-c1-funder-parity/`](d91-c1-funder-parity/) | **The funder-parity check (C1), as ratified on 2026-11-25.** How claims linked to an interested funder are compared with matched claims that have no link, what triggers a review, and what is published. Sealed with its supporting rules on 2026-11-29 (D108). | FreeTSA 2026-11-25 12:12:41 UTC | Bitcoin blocks **977516** (a.pool, alice) and **977519** (b.pool, bob). The `.ots` files are the calendars' pending files; `ots upgrade` completes them. Our check of the upgrades, with each block's merkle root compared against two block explorers, is in `opentimestamps/UPGRADE_CHECK_2026-11-29.json`. Ratified-text hash `83b38721158bda7942f893ef35bbdc7f6e682166b2fd8b86f658e0d2e1be6446` |
| D106 | [`d106-funding-classification/`](d106-funding-classification/) | **Funding classification and definitions: the record of the project lead's four answers.** The API credits included in the lead's paid Claude Max plan count as self-funding, not as provider credits; the 50% caps are measured on outside money over the calendar year; no money from individuals until a rule allows it; the lead's own spending is listed without amounts. | Decided about 14:23 PT on 2026-11-29. **This record was timestamped about 52 minutes later** (FreeTSA 23:15:14 UTC), and about 40 minutes after the D107 and D108 texts that apply it (which name D106 but do not fingerprint it). | Bitcoin proofs pending |

**Recomputing the inner hashes.** The C1 text: take everything above the "RATIFIED-TEXT HASH" line, strip trailing newlines, add one newline, and hash it (`python3 -c "import hashlib;t=open('c1-funder-parity.md').read().split('\n**RATIFIED-TEXT HASH')[0];print(hashlib.sha256((t.rstrip('\n')+'\n').encode()).hexdigest())"`). D59: take everything above the `---` line that precedes the SEAL line, with no trailing newline (`python3 -c "import hashlib;t=open('d59_proposal.md').read().split('\n---\n**SEAL')[0];print(hashlib.sha256(t.encode()).hexdigest())"`).

## What C1 runs on: the store, gate and code amendments (published 2026-11-29)

Each folder holds the ratified text with its seal line, its pin list (the fingerprints of the code it fixes), the code itself, and proofs for the text and the pin list in `proofs/` (FreeTSA reply and request, the calendars' pending OpenTimestamps files, which `ots upgrade` completes, and our check of the upgrades with each block's merkle root compared against two explorers, `UPGRADE_CHECK_2026-11-29.json`).

| Decision | Folder | What it is, in plain words | FreeTSA (UTC) | Bitcoin blocks (from our upgrade check) |
|---|---|---|---|---|
| D94 | [`d94-sa1-store-v04/`](d94-sa1-store-v04/) | **Store amendment SA-1.** The fields and logs C1 needs, added to a new copy of the knowledge store (v0.4), and a separate firewalled database for funder records. Contains the builder script. | text 2026-11-25 21:14:45; pins 21:14:49 | text 977572, 977573; pins 977572–977574 |
| D95 | [`d95-ga1-gate/`](d95-ga1-gate/) | **Gate amendment GA-1.** The input gate every epistemic run must pass from the C1 seal on: the original stakes gate (D57, `code/firewall.py`) plus a check that refuses text revealing who funds the project, how, or which claims are linked to a funder. Patterns cannot catch every wording (paraphrases, other languages); GA-1 §5 states the limits, and individual review of every linked change is the backstop. Contains both gates, the wrapper, the pattern exporter and the self-test. | text 2026-11-25 21:14:54; pins 21:14:59 | 977573, 977574 |
| D96 | [`d96-cs1-c1-scripts/`](d96-cs1-c1-scripts/) | **C1 scripts CS-1.** The code that runs the funder-parity check: linking, matching, measures, permutation tests, the placebo calibration, review items and case files. | text 2026-11-25 22:01:26; pins 22:01:33 | 977580, 977584 |

**Checking the code against its pins:** `cd d95-ga1-gate/code/gate_f4 && sha256sum -c GA1.sha256` (the pin list names `../firewall.py`, which is why that file sits one level up); `cd d96-cs1-c1-scripts/code && sha256sum -c C1CODE.sha256`; in `d94-sa1-store-v04/`, `head -n1 SA1.sha256 | sha256sum -c` checks `build_store_v04.py` (the other lines name database outputs). **Recomputing the seals:** `python3 -c "import hashlib;t=open('SA-1.md').read().split('\n**SEAL')[0];print(hashlib.sha256((t.rstrip('\n')+'\n').encode()).hexdigest())"`, and the same for `GA-1.md` and `CS-1.md`. The code's docstrings say "v2"; these are the files pinned by the ratified texts (GA-1 v2.1, CS-1 v2.2). The gate's generic patterns are public by design; funder-specific patterns never appear in the code (they live in the firewalled database, and there are none yet).

**What you cannot check yet:** SA1.sha256 also pins the three databases the builder makes (`store.db`, `logs.db`, `c1.db`). They are built from knowledge store v0.3, which is not yet published, so those three lines can't be reproduced from this repository alone. For the same reason the SA-1 and CS-1 self-tests (and SA-1's row counts) can't be re-run yet. **The code runs only in the project's folder layout:** `gate_f4_selftest.py` and `c1.py` look for the store builder and the gate in sibling folders (`../../phase2/store_v0.4/`, `../../phase4/gate_f4/`) that this repository does not reproduce, so run as published they stop with a missing-file or missing-module error. Copied into that layout unchanged, the GA-1 self-test passes and the pins still check. The paths are internal folder names only. The texts also cite internal file paths and some unpublished project documents (see the funding rules section).
