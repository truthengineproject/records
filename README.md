# The Truth Engine: public records

This repository is the public record of **The Truth Engine: Calibrated, Contestable Knowledge**, an independent project to build AI that states how confident it should be, shows its evidence, and can be proven wrong.

Project blog: https://truthengineproject.substack.com

## Disputes and replies

If you are an author, thesis supervisor or the publishing journal of work the Truth Engine rates (or the parent or guardian of an author under 18), or anyone else who thinks a rating, coding or description is wrong, write to **disputes@truthengineproject.com**. Name the claim (or paste its link), say what you think is wrong, and include any evidence or argument. We acknowledge every message within 7 days with a reference number. Authors, supervisors and journals may also put a reply of up to 1,000 words on the record beside the claim. It is shown in their words; its content is not checked by us, and it does not change the status. We keep your message privately and publish it only as your reply or with your consent. An AI assistant may help us handle a dispute, but the dispute's text never reaches the AI agents that rate claims. A message that contains a reply for the record is read only by a person, with the help of simple, pre-checked scripts; no AI assistant or AI agent of ours sees it. If a published reply is not in English, its published text is put through a standard machine-translation service, such as DeepL or Google Translate, and the translation is shown beside it, labelled as machine-made and not checked by us. We never ask for payment, an apology, agreement, or a promise not to speak publicly. *(Our process is not fully running yet. Replies are now shown beside the claims they name. Rechecks of a coding, the entry of new evidence and outcomes wait until the remaining parts are built. They will then be started in the order messages arrived. Any time limit in our process that we miss meanwhile is logged and published. We will say here when the process is fully running.)* Our process: https://github.com/truthengineproject/records/blob/main/plans/d127-disputes-policy/disputes-right-of-reply-D127.md

## What this repository is for

The project makes three promises:

1. **Rules before results.** Every test gets a written plan before it runs. Since 23 November 2026, every new plan is also timestamped by two independent outside services, so anyone can check it existed first and hasn't changed. Earlier plans were sealed with fingerprints only.
2. **Every result is published**, including the ones that don't go our way.
3. **Corrections are public.** Sealed files are never edited. Mistakes are logged in [`CORRECTIONS.md`](CORRECTIONS.md).

This repository is where you can check those promises for yourself.

## What's here so far

| Folder | What it holds |
|---|---|
| [`examples/pp1-change3/`](examples/pp1-change3/) | A worked example of a sealed, timestamped rule, with its proof files and step-by-step instructions to verify it yourself. |
| [`plans/`](plans/) | Sealed plans and rules for tests now waiting to run (and, for C1, the code they pin), each with its proofs, and proofs for the M1 pilot files that are held back until the pilot allows. |
| [`register/`](register/) | The public funding register: the project's funding sources, including the lead's own spending (without amounts), and every decision on an outside funding offer. Currently: no outside funders. |
| [`results/phase1/`](results/phase1/) | The Phase 1 result reported in our first post: the evidence auditor against prediction markets and expert panels. |
| [`results/ag1/`](results/ag1/) | AG1, the auditor-agreement test (plan D79): how reliably our AI auditor catches planted errors and agrees with itself. |
| [`results/run5/`](results/run5/) | Teaching run 5 (plan D76): 80 lessons by the teaching agent, checked by three auditor passes, with 10 planted errors as a control. |
| [`results/dp2/`](results/dp2/) | Discovery pilot 2 (plan D83): an AI Scientist's sealed predictions for 12 pending Registered Reports, with two sceptical forecasters and the base rate. Form criterion not met (5 of 12; 6 needed). |
| [`CORRECTIONS.md`](CORRECTIONS.md) | The public corrections log. |
| [`SHA256SUMS`](SHA256SUMS) | Fingerprints of every file in this repository. |

More records will be added as they are screened for release: the rest of the code the plans name, the decision log and further results.

## What is not here, and why

Some project files are deliberately held back:

- **Anything that would spoil a running test**, such as the papers selected for a test before its rules allow them to be named, or forecasts that have not yet been scored. These are released when the test's own rules allow.
- **Secrets**: answer keys for audits, access keys, encrypted custody files.
- **Personal details** of the people involved.

Where a sealed file is held back, we list its fingerprint (for example, the Phase 1 data files in [`results/phase1/`](results/phase1/)), so that when it is released you can check it is the same file.

## How the work is done

An AI model (Claude) drafts plans, code and analyses. Separate, freshly started AI auditors check the work. The project lead reviews and approves every rule and every publication, and each approval is numbered in the decision log (for example, "D90").

## Licence

Documents are released under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). Code is released under the [MIT licence](LICENSE-CODE). See [`LICENSE`](LICENSE).
