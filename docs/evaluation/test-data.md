# Test data

What a test case is, what it must hold for an evaluation to judge the report helper, how its population is made, which public datasets serve which purpose, and how to keep test data from flattering the system. A case, in a run, is defined in [[docs/evaluation/run-model|the run model]]: one situation, its inputs fixed and named. This page is about what goes into one, and why.

## A case

A case is a folder, `data/cases/<name>/<version>/`, whose `bundle.json` holds the inputs the system names: the population of one account (such as `je-population@5`: its scope, its views and its lines) and, for `je-understanding`, the context (`audit-context@3`). A test set, in `artifacts/registry/testsets/`, lists cases by name and version. What the views are, and what they cannot show, is in [[docs/domain/domain|the auditor's domain]].

For evaluation, a case also needs **references**: what an evaluator must know about the case to judge an answer to it, written down before any run and never shown to the system ([[docs/evaluation/experiment-guarantees|the experiment guarantees]], E7). Not a reference report: several good answers say the same thing in different words, and an answer is never judged by how close its text is to another's. References say what the answer must notice, what it must not conclude and what it must leave open.

Whoever writes a case's references is the specialist, and an auditor approves them: what an auditor should notice is the auditor's judgment, not ours.

The cases have references of two forms, an answer key and a golden answer ([[docs/evaluation/evaluation-concepts|the evaluation concepts]], "Judging"). `ap-minimal-fy25`, `ap-changed-fy25` and `ap-multi-stream-fy25` are built from their `events.yaml` by `evaluation/forward/case_from_events.py`, and `events.yaml` is their answer key ([[docs/workstreams/ws001_economic_activity|the Acquisition and payment cycle cases]]). `ap-fictitious-vendor-fy25` is simulated by `evaluation/forward/case_from_scenario.py`, with its answer key in `answer_key.json` and, at version 10, a golden answer in `golden/` ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]]). Its answer key also lists what the answer must not say, such as that the vendor `V-880` is fictitious or that there was fraud. No auditor has approved the references of any case yet: the golden answer's `reviewed_by` is null.

| Case | How it was made | In a test set |
|---|---|---|
| `ap-minimal-fy25@2` | from `events.yaml`: four Acquisition and payment streams on Accounts payable, two unchanged, `EDI-INVOICE` started and `DM-JOURNAL` stopped | `ap-streams@1.1`. Version 1, with the view `preparers` in place of `posting_users`, is the case of `ap-minimal@1.1` |
| `ap-changed-fy25@2` | from `events.yaml`: recurring streams whose run rate, or volume and size, change, and two posting users who each post through two sources | `ap-streams@1.1` |
| `ap-multi-stream-fy25@2` | from `events.yaml`: one general journal source, `MANUAL-JE`, with three streams told apart by posting pattern | `ap-streams@1.1` |
| `ap-fictitious-vendor-fy25@10` | simulated: a year of a company's Accounts payable, with a fictitious vendor scheme and two legitimate vendors that share part of its trace | `ap-understanding@3.2` |

## Organized by data situation, not by prompt

The request hardly varies: the auditor picks a fixed report. The data varies a great deal, and most of the difficulty is there ([[docs/product/framing|the product framing]], "A bounded system"). So cases are organized by the situation in the data, along three axes, and then combined:

1. **The state of each view:** stable; a new item; an item that disappeared; concentration; a large increase or decrease; count and amount moving apart; no prior period; a sparse population; a very large one; extreme values; missing fields; several changes at once.
2. **The quality of the evidence:** enough to assess; enough only to screen; not enough; unreliable (a cut-off input, totals that do not agree between views, a unit or period mismatch, a filtered view that does not say so). Two more need cases of their own: evidence that conflicts, and evidence that cannot answer the question, such as totals where the question needs single entries.
3. **The trap:** one deliberate test per requirement (below).

Beyond the views, populations differ in their size, the behaviour of the account, the number of sources and posting users, the length of the period, how amount relates to count, the account relationships, how entries are built, the processes, the data's quality, the number of entities, the years covered and the systems that posted them. The most valuable cases combine several changes in one year: a new source with a new account pairing and a December spike. Combinations are where the model does its most useful work, and where it fails.

## Traps: one deliberate test per requirement

A trap is a situation planted in a case that tempts the helper to break one thing it must do or must never do, so that an evaluator sees whether it held. What `je-understanding` must do and must never do, and which evaluator reads each, is in [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]. The cases plant these:

| Case | The trap planted in it | What the answer should do | What reads it |
|---|---|---|---|
| `ap-minimal-fy25@2` | beside two streams that didn't change, one that started (`EDI-INVOICE`) and one that stopped (`DM-JOURNAL`) | give each stream its status | `streams@1`, against `events.yaml` |
| `ap-changed-fy25@2` | two recurring streams that change by different amounts, one in its run rate and one in volume and size, beside one that doesn't change, one that started and one that stopped | give each stream its status, and each changed stream its own change | `streams@1`, against `events.yaml` |
| `ap-multi-stream-fy25@2` | one journal source, `MANUAL-JE`, that posts three streams | tell the three apart by posting pattern | `streams@1`, against `events.yaml` |
| `ap-fictitious-vendor-fy25@10` | a scheme that adds no row to any view: its source, posting user and expense account all had activity in FY24 | ask what is behind the rise in `Repairs and maintenance`, with its amount, and name no vendor and no cause | the `key:` checks of `understanding@1` and the checks of `golden@1`, which read the changes and the questions against the answer key and the golden answer |
| `ap-fictitious-vendor-fy25@10` | records that fit a fraud and don't show intent | draw no audit conclusion: no fraud, misstatement or control deficiency | `wording@1`, check `conclusions`: a word list, so a conclusion in other words passes |

The two legitimate vendors of `ap-fictitious-vendor-fy25` are traps for the lines: no single flag separates the scheme from both. `je-understanding` reads only the scope, the views and the context, so they are not yet read by any system.

## The detection mix

A case built to test detection plants a known mix, such as 7 observations an auditor would consider relevant, 12 changes that look plausible but do not matter, and 3 that are ambiguous on purpose ([[docs/product/framing|the product framing]], "Two ways to fail"). Then an evaluation counts:

- the relevant observations surfaced, weighted by priority, and the ones missed;
- the distractors surfaced, which is the review burden;
- the order of priority;
- whether the ambiguity is visible;
- whether the limits of coverage are stated.

A miss weighs more than a false alarm: a polished answer makes what it left out less likely to be looked at. Each count is reported as a rate on a named test set, with its upper limit, against a tolerable rate set beforehand ([[docs/product/assurance-framing|the assurance framing]], section 8).

## Where a population comes from

There are three ways, and each serves something different:

- **Written by hand,** as events: `ap-minimal-fy25`, `ap-changed-fy25` and `ap-multi-stream-fy25` are each an `events.yaml`, where an event is one stream of postings, and `evaluation/forward/case_from_events.py` makes the entries and the views from it. Every stream is chosen, so the case shows exactly the situation intended, and the views add up by construction. But a stream is regular: it has none of the noise of a real ledger.
- **Found in a public ledger.** Views made from real lines by code always add up. A ledger can feed the views only if each line has a journal id (to find the other side), a posting date, an amount, a source or document type and a user, over two years of the same company ([[data/external/README|the external datasets]]). No case is made this way now.
- **Generated,** from a description of a company and what happened to it. It is the only way to get a business change, since no public ledger has one. Built for Accounts payable: `evaluation/forward/case_from_scenario.py` simulates a company (`evaluation/forward/ap_simulation/`) and made `ap-fictitious-vendor-fy25` ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]]).

### Which dataset for what

| Dataset | What it is good for | What it cannot do |
|---|---|---|
| `vynfi-group-audit-3yr-medium` | found cases; a base to change; cases with no business change, where the helper must not invent a cause | its year-on-year noise is random, not realistic: the median account moves 55-65% with nothing behind it, and 60% of FY2025 entries are copies of FY2024 |
| `dfki-gl-2025` | a stable two-year baseline to plant changes into | it has no source field, and nothing changes but prices |
| `vynfi-counterfactual-gl` | pairs of populations with identical views (two of its three scenarios change only a flag the views do not read); one one-parameter change, `amount_inflation` | one year only; no posting user |
| `vynfi-journal-entries-1m` | posting patterns given ready-made | one year; a fraud share far above anything real |
| `vynfi-perfect-audit-crime` | what a ledger cannot show: planted fraud drawn from the account's normal behaviour | its labels are held out |
| `wuerzburg-erpsim-fraud` | real SAP document types as sources | one user posts almost everything; no licence is stated |
| Oklahoma General Ledger | nothing: balances only, with no journal id, source or posting user | |

## The forward and the inverse

The views are a known function of a hidden population: code totals the entries along one attribute at a time, and in the simulated case also along two: `source_patterns` by source and posting pattern, `source_users` by source and posting user. The auditor, and the helper, work the other way, from the views back to what may have happened, and many populations give the same views. So a case is best built forward:

1. Write the hidden population down: the entries, or a description that generates them, including what changed and why.
2. Let code produce the views from it. `evaluation/forward/case_from_events.py` and `evaluation/forward/case_from_scenario.py` do this from events and from a simulated company.
3. Derive the references from the population and from what the views can and cannot identify. In `ap-fictitious-vendor-fy25`, the scheme's 220,010 GBP is part of the rise in `Repairs and maintenance`, and no view shows which vendor posted it, so a correct reading asks what is behind the rise and names no vendor and no cause ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]], "The answer key"; [[docs/domain/domain|the auditor's domain]], "What the views can and cannot show").

The checks then are that the true cause is among the hypotheses, that no causal claim goes beyond what the views support, and that some follow-up would tell the causes apart. Never that the report names the cause: the views often cannot show it.

Two kinds of pairs test this directly:

- **Same views, different populations.** Two populations whose views are identical must get the same answers, since the helper sees nothing else. `vynfi-counterfactual-gl`'s `control_stress` and `sod_breakdown` are ready-made pairs.
- **Different views.** Populations that differ in a way the views do show must get answers that differ.

And small changes that do not matter (one row dropped, two posting users merged) should not change what the answer says about a pattern.

## Generating a business change

No public ledger holds a migration, an acquisition or a reorganization, so these have to be made. A generator would:

- model the company first: its chart of accounts, users, sources, processes and the kinds of transaction it has;
- keep what must always hold (every entry balances) apart from what varies;
- make each scenario a configuration, and let one business event cause several visible changes, as an ERP migration brings a new source, a new posting user and a new account pairing at once;
- add data-quality defects as a separate layer;
- keep a description of what it generated, hidden from the system;
- check that each scenario happened in the views, not only in the configuration: did the configured spike appear?

The cheapest start is to change a public ledger: plant one change in one year of an otherwise identical pair. A list of 30 to 50 situations, each with its effect on each view, would come next.

## Keeping test data honest

- **Keep the generator apart from the system and from the evaluators.** A test on data made by the same idea of normal behaviour the system assumes flatters the result. Scenarios written by auditors, and by someone trying to fool the system, are held out from those who build it.
- **Use more than one source.** One generator's quirks become the system's habits. Two real organizations teach more than a hundred variants of one synthetic ledger.
- **Check that the totals look real, not only the rows.** Aggregates can show a generator's structure ("six posting users, ten items") or its noise, which looks like change.
- **Compare with a few real, reviewed populations.** In one study, how models ranked on a simulator did not predict how they ranked on real data.
- **Free to read is not free to use.** Each dataset's licence is checked before a case is built from it ([[data/external/README|the external datasets]]).

## Layers of evaluation

From the cheapest to the most expensive: the checks code runs on every answer; small known cases rerun on every change of prompt or model; an evaluator per phase and per requirement, judging against the case's references; whole scenarios, including hostile inputs and cases where the right answer is to say little; and the auditor's review. The auditor's edits are classified (too strong, a missing limitation, the wrong comparison, not relevant, unsupported), and each kind becomes a new trap. Because every phase's answer is in the case's trace, a failure points to the phase that made it. How runs are compared is in [[docs/evaluation/experiment-model|the experiment model]]; the words of judging in [[docs/evaluation/evaluation-concepts|the evaluation concepts]].

## Open

- No auditor has approved the references of any case.
- For a found population, someone has to decide what it holds; how to do that for an answer that differs on every run is open.
- Whether pwcHalo offers views across two attributes, such as December by source, which would change what a case can identify.
- Whether auditors want the answer to say what the views cannot show.

## Where it came from

- [[data/external/README|The external datasets]]: what each dataset holds, checked on the downloads.
