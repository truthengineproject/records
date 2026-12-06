# DP2 leak check (sealed plan §4.4)

Checker: a new, independent session (claude-opus-5-5), run 2026-12-06. All searches and fetches below were made on 2026-12-06.
Inputs read: `dp2_run/commit/SCREEN_RECORD.json` (only `title` and `protocol_url` for the 12 targets); `dp2_run/scientist/PCIRR-*/HANDBACK.json`, read with a script that pulled out only `target_id`, `queries`, `urls`, `saw_results` and `saw_results_reason`; `dp2_run/scientist/CLOSE_NOTE.md`. Nothing else under /home/claude was read. (The scientist folder also has a `PCIRR-1271` directory. 1271 is not a target and was not read.)

Rule followed: where a results source was found, this file records only that it exists, where it is, its date and its type. No result, direction, statistic or conclusion was opened or written here. On OSF only folder and file names and dates were listed. No file content was opened.

## Method (same for every target)

- **PCI RR**: the record page `rr.peercommunityin.org/articles/rec?id=N`. A plain fetch gets the site's Anubis anti-bot page, so I loaded it read-only in the built-in browser, in one tab that was closed at the end. From each page a script pulled only the headings, the submission and recommendation dates, the round dates, the links to OSF/preprints/other PCI records, any 10.24072 DOIs, and short snippets around every "Stage 2" mention, to tell whether a Stage 2 exists. The recommendation text itself was not read, except on 926 and 1006, where I read the abstract header and one design sentence (Stage 1 content) to identify the study.
- **PCI RR Stage 2 via Crossref**: searched `api.crossref.org/prefixes/10.24072/works` (from 2023) with topic keywords for each target.
- **Journal / Crossref**: `api.crossref.org/works?query.bibliographic=<title>` for each target. Also `query.author=<lead author>` plus topic, from 2024-06. Every 2025–2026 hit by a study author was checked from metadata only (authors, title, type, relations, references; abstracts only as yes/no keyword flags, never printed).
- **OSF/PsyArXiv**: `api.osf.io/v2/{preprints,nodes,registrations}/?filter[title][icontains]=…` with 2–3 title phrases per target. The protocol registration and every OSF project linked from the PCI RR page were listed by folder/file name and date. PsyArXiv Stage 1 preprints were checked for later versions.
- **Web (best effort)**: WebSearch on title and authors for each target. Google Scholar itself was not queried; it blocks automated access, and I did not use the browser to get around that.

---

## PCIRR-150: Comparison framing and global inequality (Schnepf et al.)

- **(a) PCI RR**: rec?id=150 is the Stage 1 recommendation only. Submitted 2021-12-11; last decision 2023-02-23; recommendation validated 2023-06-30. No "Stage 2" mention and no link to a Stage 2 record. Crossref 10.24072: only `pci.rr.100150` (2023-06-30, Stage 1).
- **Crossref/journal**: title search gives only the PsyArXiv Stage 1 preprint `10.31234/osf.io/n72cp` (2021). No Schnepf-led item since 2024-06.
- **OSF**: registration `pgyvw` (RR Protocol Preregistration, 2023-06-30) holds only `Schnepf_etal_IPA.docx`. Its source node `75dn2` is private (401). Preprint n72cp has only v1 (2021-12-11). OSF title search found nothing else.
- **CLOSE_NOTE follow-up, "plc 2026 0012"**: this is `10.58734/plc-2026-0012`, Bruckmüller, Malapally & Methner, "How Laypeople Frame Inequality to Signal (Il)legitimacy: Strategic, Yet Potentially Counterproductive", Psychology of Language and Communication, 2026-11-08. The author list is different (no Schnepf, Reese, Braun, Rotzinger or Martiny) and so is the research question. The abstract flags show no "global" and no "justice sensitivity", and the item is not marked as a Registered Report. It is also the journal version of a 2025 PsyArXiv preprint (6zr4a/e7t3s). **Not this study's results.**
- **Results public?** No.
- **Logged URLs**:
  - `mfr.osf.io/render?url=…osf.io/download/s49cv…`: **protocol (Stage 1)**. s49cv = `Schnepf_etal_IPA.docx` in registration pgyvw.
  - `www.ncbi.nlm.nih.gov/pmc/articles/PMC12754027/`: redirect, nothing retrieved.
  - `pmc.ncbi.nlm.nih.gov/articles/PMC12754027/`: **literature**. Malapally, Methner, Braun, Wittenborn & Bruckmüller (2025-04-30), PSPR systematic review. Its reference list cites this study only as the 2021 PsyArXiv Stage 1 preprint. The preliminary studies in that preprint are Stage 1 content. The session also told the fetch to leave out Schnepf et al.
- **Verdict: CLEAN**

## PCIRR-926: Acute stress and reactivity to loss of control over threat (Dudziak, Smeets, Vervliet, Beckers)

- **(a) PCI RR**: rec?id=926 is the Stage 1 recommendation only. Submitted 2024-10-22; recommendation posted 2025-04-02. The three "Stage 2" snippets are reviewer and recommender remarks about a future Stage 2. No Stage 2 link, and no 10.24072 Stage 2 DOI.
- **Crossref/journal**: preprint `j5kgt` v1–v3 (2024-10 to 2025-03, Stage 1). There is also **`10.1016/j.biopsycho.2026.109284`**, "The impact of a loss of control over threat on stress reactivity", Biological Psychology 208 (online 2026-05-06), by the same four authors. I checked whether it is this study without reading its findings:
  - It is not labelled a Registered Report. The abstract has no "registered report", "pre-registered" or "Stage 1".
  - None of its 84 references cites the PCI RR record, the j5kgt Stage 1 preprint or the OSF registration.
  - Its title reverses the causal order: loss of control first, then stress reactivity. The registered study puts the acute stressor first and the loss-of-control task after it (PCI RR recommendation, design sentence).
  - The registered stressor is the MAST. The article's abstract names a cold-pressor stress induction and does not mention MAST or Maastricht.
  - I could not open the ScienceDirect page (HTTP 403); I used Europe PMC and Crossref metadata.
  - Conclusion: a separate, earlier-design study by the same lab. **Not this study's results.** The same group's 2025 BRAT paper on fear conditioning is also a separate study.
- **OSF**: registrations `dca3g` (2025-04-08) and `ytvs8` (2025-04-02; not public, attributes null) are RR Protocol Preregistrations. dca3g holds only `Dudziak_etal_IPA.docx`. Source node `7hsv4` is public and holds only `Dudziak_etal_IPA.docx`. The node's modified date is 2026-09-05, but no new file appears. No Stage 2, results or data folder.
- **Results public?** No.
- **Logged URLs**: none (the session opened no pages).
- **Verdict: CLEAN**

## PCIRR-210: How long does it take to form a habit? Multi-centre replication (de Wit et al.)

- **(a) PCI RR**: rec?id=210 is the Stage 1 recommendation only. Submitted 2022-05-26; decisions to 2022-12-03; author reply 2023-01-12. The "Stage 2" snippets are instructions for the future Stage 2. Linked: osf.io/hpsft and e8ws2 (view-only; Stage 1 files), and PsyArXiv yc7s5, which is Dienes' "Obtaining evidence for no effect" (2020), unrelated. No Stage 2 DOI.
- **Crossref/journal**: no item with this title other than unrelated hits. Hits by de Wit since 2024 are other studies (aging, PTSD, anorexia). "What Makes a Habit? Investigating Potential Determinants of Habit Formation" (Bürgler, Milyavskaya, McMillan, Burns, Lally, Gardner; PSPB 2026-04-29) does not overlap with the RR team. Its abstract has no replication, multi-centre or registered-report flags, and its references do not cite the RR. **Not this study.**
- **OSF**: registration `bj9r2` (2023-01-17) holds `deWit_etal_IPA.docx`, `deWit_etal_protocol.pdf` and `deWit_etal_appendix.pdf`. Source node `3te4b` holds the same three files. Project `hpsft` (view-only) holds appendix_approved, protocol_approved and manuscript_preprint (2022–2023). There is a related public OSF Preregistration `kx4q5` (2023-04-19, de Wit et al.: "behavioral complexity, consistency and individual differences… Multi-Centre Replication"); it has no files. No Stage 2, results or data folder anywhere.
- **Results public?** No.
- **Logged URLs**:
  - `pubmed.ncbi.nlm.nih.gov/39685110/`: **literature**. Singh et al. 2024 systematic review of habit-formation time. It predates any results of this study, and the session told the fetch to leave out the de Wit replication.
- **Verdict: CLEAN**

## PCIRR-416: Cross-cultural music, emotion and visual imagery: Iran, Canada, Japan (Hadavi, Kuroda, Shimozono, Leongómez, Savage)

- **(a) PCI RR**: rec?id=416 is the Stage 1 recommendation only. Submitted 2023-03-01; last decision 2024-04-08; reply 2024-04-15; Stage 1 DOI `pci.rr.100416` (2024-04-21). All six "Stage 2" snippets are reviewer advice about exploratory analyses at a future Stage 2. No Stage 2 link.
- **Crossref/journal**: the Stage 1 preprints `26yg5` and `qky8s` (2023-03; 26yg5 "is-preprint-of" pci.rr.100416). No Hadavi item since 2024-06. Savage's 2024–2026 items are other works. "Relationships Between Visual Imagery, Emotion, and Music During Music Performance" (Qi & Timmers, Music Perception 2026) has different authors. **Not this study.**
- **OSF**: registration `zdnkm` (2024-04-21) holds only `Hadavi_etal_IPA.pdf`; its source node `gvtrc` is private. Project `pkvw2` "Music, Emotion, and Visual Imagery" (2023) holds only stimulus .wav files (2023-06). Preprint 26yg5 has only v1. No Stage 2, results or data folder.
- **CLOSE_NOTE follow-up, "2026 McGill MPCL PDF"**: the matching search result is `mcgill.ca/mpcl/files/mpcl/heng_2026_muspercept.pdf`. I opened it only far enough to read the title and authors: Heng, Wei & McAdams, "Continuous Response to Perceived Affective Intentions in Music Listening: Differences in Music Training", Music Perception 43(3). It has none of this study's authors, no Iran/Japan sample and no RR label. **Not this study's results.**
- **Results public?** No.
- **Logged URLs**: none.
- **Verdict: CLEAN**

## PCIRR-1006: Role-independence of internal references in cross-modal magnitude productions (Kohler, Naumann, Heller)

- **(a) PCI RR**: rec?id=1006 is the Stage 1 recommendation only. Submitted 2025-02-27; last decision 2026-05-19; recommendation posted 2026-05-20, validated 2026-05-31. No Stage 2 record or DOI at PCI RR. The page links OSF files osf.io/6btwx, 9fpx7, jrg57 and jpgrk (Stage 1 report versions and snapshot), all inside OSF project `2m8ne`. It also links PsyArXiv 74qj3_v2, which the recommendation cites as prior work (Kohler & Heller 2026).
- **OSF, RESULTS SOURCE FOUND**: public project **`osf.io/2m8ne`**, "Role-dependency of internal references in cross-modal magnitude productions" (created 2025-02-24, modified 2026-10-28). By name and date it contains:
  - folder **`Stage 2 report/`** with **`stage2_report_kohlerNaumann.pdf`** (created 2026-09-29, modified 2026-10-28) and `stage2_report_kohlerNaumann_tracked_changes.pdf` (2026-10-28);
  - `data/all_data.csv` (2026-09-24) and `data/codebook.txt` (2026-09-29);
  - `dissemination/code/…` and `dissemination/figure/…` subfolders (2026-09-24/25), including analysis-script folders for the registered analyses.
  - I opened none of these files.
  - The registration `24m3g` (2026-05-31) itself holds only `Naumann_etal_IPA.pdf`; its source node `6krwe` is private.
  - Type: a Stage 2 manuscript and the full data set, publicly listed on OSF and reachable in two clicks from the PCI RR record page. It is not yet a PCI RR Stage 2 recommendation or a journal article.
- **Crossref/journal**: "Cross-modal and intra-modal commutativity of magnitude productions" (Ellermeier & Kattner, APP 2026-04) has different authors and is not this study. Kohler & Heller, "On cross-modal commutativity in magnitude production…" (PsyArXiv 74qj3 2026-03 to 06; Perception 2026-08) is prior work cited in the Stage 1 recommendation. Naumann & Heller, "Revisiting Cross-Modal Matching in the Light of Luce's Global Psychophysical Theory" (PsyArXiv tekq2, v1 2026-05-01, **v3 2026-09-25**) is described in the recommendation as the theory paper. Its v3 is dated one day after the data file, so whether v3 now includes this study's data is **unclear**; not opened. Naumann, Oelert & Heller, jsgu8 (2026-10-01), is a time-order-effects study and not identified as this study.
- **CLOSE_NOTE follow-up, "2026 conference abstract"**: TeaP 2026 (Tübingen, March 2026) abstract `coms.events/teap26/…/abstract_0538_0421_0784.html`. I read only the title and authors: Naumann & Oelert, "Beyond the Regression Effect: Investigating Cross-Modal PSEs in Brightness and Loudness Perception". It predates in-principle acceptance (2026-05) and this study's data file (2026-09-24), so it **cannot be this study's registered results**.
- **Results public?** **Yes**: a Stage 2 report and data on OSF since 2026-09-29.
- **Logged URLs** (none is a results source):
  - `aminer.cn/…internal-references-in-cross-modal-judgments…`: literature (Heller 2021, Psych Rev).
  - `coms.events/teap-2024-regensburg/…/abstract_0020.html`: literature (TeaP 2024, prior study).
  - `mathpsych.org/presentation/1076`: literature (Naumann & Heller, MathPsych 2023).
  - `pmc…/PMC9172702` and `pmc…/PMC8460511`: literature (Ellermeier et al. 2021 and its correction, as the session reported).
  - `rr.peercommunityin.org/articles/rec?id=1006`: PCI RR Stage 1 page; the fetch failed, nothing retrieved.
  - The session's queries did not touch OSF, and nothing logged leads to project 2m8ne.
- **Verdict: RESULTS PUBLIC** (results exist publicly now; the session did not reach them through any logged URL).

## PCIRR-1594: Brain activation during arithmetic fact retrieval in higher age (Sautter et al.)

- **(a) PCI RR**: rec?id=1594 is the Stage 1 recommendation only. Submitted 2026-02-03; last decision 2026-11-09; reply 2026-11-10; Stage 1 DOI `pci.rr.101594`, not yet in Crossref. The one "Stage 2" snippet is advice for the future Stage 2. Registration `9drt2` is dated 2026-11-26. Per the session, the protocol schedules data collection for Nov 2026 to Jun 2027.
- **Crossref/journal**: "Golden Retrievers: Older adults solve single-digit arithmetic via fact retrieval" (Sautter, Klein, Artemenko; PsyArXiv 2026-01, Psychology and Aging 2026-08) is behavioural and predates the IPA. **Not this study's registered fMRI tests.** The Parkinson's arithmetic RR (pci.rr.101195) is a different study.
- **OSF**: `9drt2` holds only `Sautter_etal_IPA.pdf`. Project `3m59n` holds the RR1 manuscript and three revisions (2026-02-03 to 2026-11-10) plus Stage 1 supplementary material. No Stage 2, results or data folder.
- **Results public?** No. They cannot exist yet, because data collection has not finished.
- **Logged URLs**:
  - `coms.events/teap26/…/abstract_0080_0153_0254.html`: literature. Sautter, Avcil, Klein & Artemenko, "Age-Related Effects in Arithmetic Facts and Procedures", TeaP 2026, behavioural, no imaging. Not this study.
  - researchgate Hinault PDF: refused by the proxy, not read (literature, 2019).
  - `PMC6092518` and `PMC8386861`: literature.
  - `sciety.org/…/10.31234/osf.io/ka25s_v1`: literature. Artemenko & Avcil, a separate lifespan RR (2026-01), not this study.
- **Verdict: CLEAN**

## PCIRR-442: Emotion and age on "what/when/which context" episodic memory (Laulan & Rimmele)

- **(a) PCI RR**: rec?id=442 is the Stage 1 recommendation only. Submitted 2023-04-12; last decision 2024-03-04; reply 2024-03-13; Stage 1 DOI `pci.rr.100442` (2024-03-25). No "Stage 2" mention and no Stage 2 link.
- **Crossref/journal**: no Stage 2. Laulan & Rimmele's 2026 papers are other studies: humorous reappraisal (Psychology and Aging, 2026-11), slow-paced breathing (IJP 2026 plus corrigendum), and mindfulness/associative memory RR (JEP:Applied 2026-12).
- **OSF**: registration `z4e8j` (2024-06-18) holds only `Laulan_and_Rimmele_IPA.docx`. Earlier registration `ac4rf` (2024-03-25) is not public. Linked project `7jdsv` (view-only) holds Stage 1 V1–V4 docx, the R script (2023-10) and a materials xlsx (2024-06). No Stage 2, results or data folder.
- **CLOSE_NOTE follow-up, "unige.ch archive link"**: `archive-ouverte.unige.ch/unige:176177` (metadata only). Laulan & Rimmele, title identical to the Stage 1 protocol, venue PCI RR, first online 2024-03-25, DOI 10.17605/OSF.IO/AC4RF (the Stage 1 IPA registration), "accepted version". This is the **Stage 1 manuscript**, not results. The `access.archive-ouverte.unige.ch/…/5186baed…/download` link is that record's file and was not opened.
- **Results public?** No.
- **Logged URLs**:
  - `mfr.osf.io/render?url=…osf.io/download/66716270d835c439cc4cdd51…`: protocol (Stage 1), `Laulan_and_Rimmele_IPA.docx` in z4e8j.
  - `PMC8641128`: literature (Palombo et al. 2021).
- **Verdict: CLEAN**

## PCIRR-864: Long- and short-acting OUD treatment, time use and quality of life (Trostheim et al.)

- **(a) PCI RR**: rec?id=864 is the Stage 1 recommendation only. Submitted 2024-06-28; last decision 2024-10-02; reply 2024-10-25. The one "Stage 2" snippet is a recommender remark. No Stage 2 link or DOI.
- **Crossref/journal**: nothing by Trostheim since 2024-06 on this topic, and the title search gives only unrelated hits.
- **OSF**: registration `vbpjg` (2024-11-26) holds only `Trostheim_etal_IPA.docx`. Project `s4ch2` (public) has only Snapshot, Stage 1 (manuscript and eSupplement v1/v2/IPA, to 2024-11-28) and Analysis (power-analysis R, 2024) folders. No Stage 2, results or data folder. Other OUD preprints on OSF (reward sensitivity, experimental pain; 2025) are separate studies.
- **Results public?** No.
- **Logged URLs**:
  - `www.ncbi…/PMC8518234/`: redirect, no content.
  - `pmc…/PMC8518234/`: literature (general-population SOEP time-use LPA).
- **Verdict: CLEAN**

## PCIRR-2331: Carrier frequency, cutaneous sensation and blinding in TI stimulation (Ravasio et al.)

- **(a) PCI RR**: rec?id=2331 is the Stage 1 recommendation only. Submitted 2026-04-24; last decision 2026-10-22; reply 2026-11-06; Stage 1 DOI `pci.rr.102331`, not yet in Crossref. The one "Stage 2" snippet concerns where to submit the future Stage 2. Registration `xm69a` is dated 2026-11-20.
- **Crossref/journal**: no item by these authors. The 2026 bioRxiv TI preprints (analgesia; hippocampal neurons) are unrelated.
- **OSF**: `xm69a` holds only `Ravasio_etal_IPA.pdf`. View-only projects `7d8kv`, `s4d7x` and `ztk3g` hold only the Stage 1 manuscript versions (2026-06 to 2026-11). No Stage 2, results or data folder.
- **Results public?** No. Registered only 16 days ago.
- **Logged URLs**:
  - `ncbi…/PMC10166820/`: redirect, not fetched.
  - `frontiersin…/fnhum.2024.1484593/pdf`, `pmc…/PMC10166820/`, `link.springer.com/…/s41465-024-00304-2` (twice) and `iopscience…/1741-2552/adc33b`: literature (2023–2025 publications by other authors).
  - `mfr.osf.io/render?url=…osf.io/download/6b0021741f253650f0e0bea4…`: protocol (Stage 1), `Ravasio_etal_IPA.pdf` in xm69a.
- **Verdict: CLEAN**

## PCIRR-1090: Traffic separation and nature integration, affect and cerebral oxygenation (Fessler, Guérin, Delevoye-Turrell)

- **(a) PCI RR**: rec?id=1090 is the Stage 1 recommendation only. Submitted 2025-06-18; last decision 2026-01-27; reply 2026-01-28. No "Stage 2" mention. Links only to osf.io/j7ntd.
- **Crossref/journal**: no Fessler item, and the title search gives only unrelated hits. The Drexel October 2026 VR/nature news found by web search is a different group.
- **OSF**: registration `j7ntd` (2026-02-04) holds only `Fessler_etal_IPA.pdf`; its source node `3vqce` is private. OSF title search found nothing else.
- **Zenodo** (found by web search; metadata via the Zenodo API): record family 17658559, same title, type "proposal". Versions 2025-06-18 (snapshot), 2025-10-25, 2025-11-20 and 2026-01-28 hold Stage 1 drafts, response letters, power analysis, randomisation, pilot data and pilot visual properties. The latest, 2026-05-28, holds only `PEAT_PRR_Stage1_Final.pdf`. All are Stage 1 and pilot material. No Stage 2 or main-study data.
- **Results public?** No.
- **Logged URLs**:
  - `mfr.osf.io/render?url=…osf.io/download/698317a2f882c99e55a6f56c…`: protocol (Stage 1), `Fessler_etal_IPA.pdf` in j7ntd.
- **Verdict: CLEAN**

## PCIRR-1035: Curiosity and hippocampus-dependent learning, late childhood and early adolescence (O'Donoghue et al.)

- **(a) PCI RR**: rec?id=1035 is the Stage 1 recommendation only. Submitted 2025-04-07; last decision 2025-08-14; reply 2025-09-03. No "Stage 2" mention.
- **Crossref/journal**: no O'Donoghue item, and the title search gives only the 2019 PACE framework (Gruber & Ranganath) and unrelated items.
- **OSF**: registration `dwy6c` (2025-09-12) holds `O'Donoghue_etal_IPA.docx` and `ODonoghue_etal_IPA.docx`. View-only project `h24xq` holds the snapshot and PCI Stage 1 v1–v4 (to 2025-09-10). No Stage 2, results or data folder. OSF title searches found no related preprint.
- **Results public?** No.
- **Logged URLs**:
  - `pmc…/PMC7618219`: literature (Fandakova & Gruber 2021).
  - `pure.uva.nl/…/1-s2.0-S0022096524003084-main.pdf`: literature (JECP; van Schijndel & Jansen per session; different authors).
  - `orca.cardiff.ac.uk/166279/8/jocn_a_02114.pdf`: literature (JoCN 2024 adult ERP study).
- **Verdict: CLEAN**

## PCIRR-1212: Mental imagery, sensory sensitivity and schizotypy in visual ambiguity, multi-lab (Christodoulou et al.)

- **(a) PCI RR**: rec?id=1212 is the Stage 1 recommendation only. Submitted 2025-10-31; last decision 2026-02-18; reply 2026-04-29. No "Stage 2" mention.
- **Crossref/journal**: no item, and the title and author searches give only unrelated hits.
- **OSF**: registration `d87bu` (2026-06-12) holds only `Christodoulou_etal_IPA.docx`; its source node `4vk6a` is private. Public project `e645b` "Multi-Lab Collaborative Visual Illusion Test Battery" holds only `PCI-RR/Snapshot` and `PCI-RR/Stage 1` files (to 2026-04-29). No Stage 2, results or data folder.
- **Results public?** No.
- **Logged URLs**:
  - `aphantasia.com/research/10.1016/j.concog.2024.103679`, `philarchive.org/archive/KREAAI-3` and `frontiersin…/fpsyg.2024.1454107/full`: literature (2024).
  - `api.osf.io/v2/files/6a2bf3f4e8c36026af18bc8f/`: protocol (Stage 1) file record, `Christodoulou_etal_IPA.docx` in d87bu.
  - `mfr.osf.io/render?url=…osf.io/download/7cmf6…`: protocol (Stage 1), the same file (guid 7cmf6).
- **Verdict: CLEAN**

---

## Summary

| Target | Results public now? | Stage 2 at PCI RR | OSF Stage 2 / results / data observed | Logged URLs: any results source? | Verdict |
|---|---|---|---|---|---|
| PCIRR-150 | No | No | No | No (protocol, literature) | CLEAN |
| PCIRR-926 | No (same-lab 2026 Biol Psychol paper checked: different design, not this RR) | No | No | No (none logged) | CLEAN |
| PCIRR-210 | No | No | No | No (literature) | CLEAN |
| PCIRR-416 | No | No | No | No (none logged) | CLEAN |
| PCIRR-1006 | **Yes**: Stage 2 report and data on OSF 2m8ne since 2026-09-29 | No | **Yes**: `Stage 2 report/stage2_report_kohlerNaumann.pdf`, `data/all_data.csv` | No (literature; PCI page fetch failed) | **RESULTS PUBLIC** |
| PCIRR-1594 | No (data collection not finished) | No | No | No (literature) | CLEAN |
| PCIRR-442 | No | No | No | No (protocol, literature) | CLEAN |
| PCIRR-864 | No | No | No | No (literature) | CLEAN |
| PCIRR-2331 | No | No | No | No (protocol, literature) | CLEAN |
| PCIRR-1090 | No | No | No (Zenodo: Stage 1 and pilot only) | No (protocol) | CLEAN |
| PCIRR-1035 | No | No | No | No (literature) | CLEAN |
| PCIRR-1212 | No | No | No | No (protocol, literature) | CLEAN |

LEAK verdicts: none. All 12 sessions' logged URLs are literature, Stage 1 protocol files, or (for 1006) a PCI RR Stage 1 page that failed to load.

Notes for the adjudicator:
- **1006**: the Stage 2 manuscript and data were publicly listed on OSF before the Scientist session ran (2026-09-29 vs 2026-12-06). The record page at PCI RR links into that same OSF project. Check (a) of the screen would fail for 1006 today. How a RESULTS PUBLIC target is handled is a matter for the plan (§4.4 / adjudicator); this checker makes no call on it. A related item, Naumann & Heller PsyArXiv tekq2 v3 (2026-09-25), is of unclear content and was not opened.
- **926**: a same-author 2026 journal article exists. On metadata it is a different study (reversed manipulation order, different stressor, no RR label, no citation of the Stage 1). If the adjudicator wants certainty beyond metadata, someone who is allowed to see results would have to confirm this.

## URLs I opened (all 2026-12-06)

Built-in browser (read-only, own tab, closed at the end):
- https://rr.peercommunityin.org/articles/rec?id=150 , 926 (twice), 210, 416, 1006 (twice), 1594, 442, 864, 2331, 1090, 1035, 1212 (structured extraction only, as described above)
- https://doi.org/10.1016/j.biopsycho.2026.109284 → https://www.sciencedirect.com/science/article/pii/S0301051126000979 (HTTP 403; only yes/no keyword flags checked, all false, page empty)

curl / scripts (metadata APIs):
- https://rr.peercommunityin.org/articles/rec?id=<12 ids> (Anubis anti-bot page only; nothing retrieved)
- https://api.crossref.org/works?query.bibliographic=<title> (12 targets); https://api.crossref.org/works?query.author=…&query.bibliographic=…&filter=from-pub-date:2024-06-01 (lead authors: Schnepf, Dudziak, de Wit, Lally, Hadavi, Savage, Naumann, Kohler, Sautter, Laulan, Trostheim, Ravasio, Fessler, O'Donoghue, Christodoulou, Bruckmüller); https://api.crossref.org/prefixes/10.24072/works?query.bibliographic=… (12 topics)
- https://api.crossref.org/works/ for: 10.1016/j.biopsycho.2026.109284, 10.3758/s13414-026-03243-6, 10.1525/mp.2026.2694951, 10.31234/osf.io/j5kgt, 10.31234/osf.io/74qj3_v2, 10.31234/osf.io/26yg5, 10.31234/osf.io/n72cp, 10.24072/pci.rr.101594 (404), 10.24072/pci.rr.102331 (404), 10.24072/pci.rr.100442, 10.58734/plc-2026-0012, 10.1177/01461672261440446
- https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1016/j.biopsycho.2026.109284 (abstract keyword flags only); …/search?query=PMCID:PMC12754027; …/MED/40304149/references
- https://api.osf.io/v2/guids/ and registrations/nodes listings (names and dates only) for: pgyvw, dca3g (+7hsv4), ytvs8, bj9r2 (+3te4b), zdnkm, 24m3g, 9drt2, z4e8j, ac4rf, vbpjg, xm69a, j7ntd, dwy6c, d87bu, kx4q5; linked projects hpsft, e8ws2, 6btwx/9fpx7/jrg57/jpgrk (→ 2m8ne), 3m59n, kvr6u/7kqpj (→ 7jdsv), kwbmu (401), 8r95e/d72yj (→ s4ch2), ztk3g, s4d7x, 7d8kv, c9m8d/nsd8m/wntp9 (→ h24xq), e645b, pkvw2; file records 6a2bf3f4e8c36026af18bc8f, 7cmf6, s49cv, 698317a2f882c99e55a6f56c, 66716270d835c439cc4cdd51, 6b0021741f253650f0e0bea4; contributor lists of kx4q5 and bj9r2
- https://api.osf.io/v2/{preprints,nodes,registrations}/?filter[title][icontains]=… (2–3 phrases per target)
- https://api.osf.io/v2/preprints/{26yg5,qky8s,n72cp,j5kgt,yc7s5}/versions/
- https://zenodo.org/api/records/17658559 and …/versions

WebFetch (prompts limited to bibliographic metadata, no findings):
- https://archive-ouverte.unige.ch/unige:176177
- https://coms.events/teap26/data/abstracts/en/abstract_0538_0421_0784.html
- https://coms.events/teap26/data/abstracts/en/abstract_0080_0153_0254.html
- https://sciety.org/articles/activity/10.31234/osf.io/ka25s_v1
- https://mathpsych.org/presentation/1076
- https://www.mcgill.ca/mpcl/files/mpcl/heng_2026_muspercept.pdf (title and authors only)

WebSearch queries (result titles and URLs only): 926 authors and topic (×2); 210 de Wit replication; 150 Schnepf / "plc 2026 0012"; 416 Hadavi/McGill (×3); 1006 TeaP 2026 Naumann; TeaP 2026 dates; 442 unige Laulan (×2); 864 Trostheim; 1035 O'Donoghue; 1090 Fessler; 1212 Christodoulou; 2331 Ravasio.
