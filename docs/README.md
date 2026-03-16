# Docs

The current documents. Each page says what it covers in its first lines, and ends with what is open and where it came from. The pages of the workstreams, in `docs/workstreams/`, are temporary: they are rewritten as the work changes, and aren't canonical.

## Start here

1. [[docs/reflection|The reflection]]: why the product needs an evaluation subsystem, and how we demonstrate the project to AI engineers and product managers.
2. [[docs/product/framing|The framing]]: what the helper is for, for whom, and how it can fail.
3. [[docs/evaluation/evaluation-concepts|The evaluation concepts]]: the evaluation's words, by the stage of an experiment they belong to.

## Why the product needs an evaluation subsystem

- [[docs/reflection|The reflection]]: from the goal of the product, a helper auditors use, to what we need to know about it to build it, why that needs an evaluation subsystem as the next layer, what the subsystem can and can't tell us yet, what we advocate (faster and more reliable experiments, most of all in discovery), and how we demonstrate the project to AI engineers and product managers who got stuck building an AI system: how it's built and why, a way to try it by hand, and what it gives their team.

## The product: the report helper

- [[docs/product/framing|The framing]]: what the helper is for, for whom, its role in directing the auditor's attention, how it can fail, and its boundary.
- [[docs/product/assurance-framing|The assurance framing]]: what an audit is, where the helper sits in one, the principles, the assertions, the controls and how tests are reported, from an auditing textbook.

## The domain: the auditor's work the helper serves

- [[docs/domain/domain|The domain]]: the auditor's domain: the population and its views, five by one attribute and two more by two attributes in the simulated case, what the views can and cannot show, the people behind the entries, and the auditor's decisions.
- [[docs/domain/domain-concepts|The domain concepts]]: the words for the data the helper reads, for the streams it names, for what the auditor brings, for the parts of the helper's answer, and for moving through the data, with examples from version 10 of the simulated case.

## The evaluation subsystem

How the product is run on test cases, how runs are kept, and how they are judged and compared.

1. [[docs/evaluation/run-model|The run model]]: what a run is, its states, and what its record holds. Drawn in [run-model.html](evaluation/run-model.html).
2. [[docs/evaluation/evaluation-concepts|The evaluation concepts]]: the evaluation's words, by the stage of an experiment they belong to (design, execution, judging, analysis and finding), with what stands for each in the code and the files, the words with more than one meaning, and the words kept for the audit domain. Rewritten on 2025-11-26. Drawn in [evaluation-concepts.html](evaluation/evaluation-concepts.html), in the same words.
3. [[docs/evaluation/test-data|The test data]]: what a test case holds, the traps, where populations come from, and which public datasets serve what.
4. [[docs/var/artifacts|The artifacts]]: artifacts, registries and refs, and the rules for versions.
5. [[docs/evaluation/experiment-guarantees|The experiment guarantees]]: what the runner, the registry and the records promise about every run. Drawn in [experiment-guarantees.html](evaluation/experiment-guarantees.html). [[docs/evaluation/guarantee-scenarios|Scenarios for the guarantees]] tries them, and those of judging and analysis, against things that go wrong or change, checked on 2025-11-26.
6. [[docs/evaluation/experiment-model|The experiment model]]: several runs and the question they answer. Its execution is built, as `runner experiment`, and so are judging an experiment's records into one result file for each run, as `evaluation/evals/judging.py`, and comparing the arms, as `evaluation/evals/analysis.py`. The runner's part, running one plan several times, is in ADR 0001 below.
7. [[docs/evaluation/evaluators/evaluators|Evaluators]]: the short page about evaluators: why the evaluation needs them, their kinds, the evaluators we have, how an evaluator can be wrong, and what we need from evaluators now, first a person's results to compare each LLM judge with. Read it before the pages below on evaluators.
8. [[docs/evaluation/evaluators/evaluator-requirements|The evaluator requirements]]: how evaluators are specified and run, apart from the runs, in two modes: on an experiment's records, and on records chosen while an evaluator is built; and what judging promises about their results, taken from how the SUT is specified. Built on 2025-11-25: deterministic evaluators, which are code, and LLM judges, which answer PASS or FAIL with a note, with one result file for each run. A deterministic evaluator runs several checks and gives a verdict, or measures the answer and gives numbers or categories with no rule applied; an LLM judge gives a verdict for the trace or for each question. The numbers, the categories and the verdicts for each question, and what analysis does with each, are in [[docs/evaluation/evaluators/scales|scales]], built on 2025-11-26.
9. [[docs/evaluation/analysis|Analysis: how it works]]: how the results of an experiment's judgings are summed up by case and by arm, how two arms are compared, and how conditions written before the runs give a conclusion. Built, as `evaluation/evals/analysis.py`. Why it is built so, what the first experiments showed and what is open are in [[docs/evaluation/analysis-model|the analysis model]], its design record. The finding of an experiment, in words, is a page in `docs/findings/`; the first is [[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]], Haiku 5.5 beside Sonnet 5.5.
10. [[docs/evaluation/evaluators/evaluation-basis|The evaluation basis of je-understanding]]: each thing the helper must do or must never do, where the requirement comes from, the rule of the prompt that states it, the evaluator or check that reads it, and the requirements nothing reads yet.
11. [[docs/evaluation/evaluators/evaluator-history|How the evaluators changed, and why]]: the decisions about evaluators from 2025-11-24 to 2025-11-26, in order, in two layers: the machinery (how an evaluator is specified, run and versioned, and what it gives) and the rules (which rule each evaluator reads, and why rules were split or joined), with where a change in one layer changed what the other found.

Records of a date, kept as written, which don't describe what is built today:

- [[docs/evaluation/modeling-experiment-executions|Modeling experiment executions]]: a ChatGPT conversation of 2025-11-25 on how to model an experiment's executions.
- [[docs/var/analysis|The analysis]]: an agent's review of 2025-11-25 of how the artifacts, manifests and records fit the project's goals, which the refactor proposal, under "Running it", answers.

## Running it

- [[docs/runbooks/runbook|The runbook]]: how to run a system on a test set, with the run manifests that need each kind of model.
- [[docs/runbooks/runbook-pod-mode|Pod mode]]: the 27B model on a rented GPU.
- [[docs/writing|Writing a page]]: how a page links to other files and cites outside sources.
- [[docs/evaluation/refactor-proposal|The refactor proposal]]: ref types, protocols for the evaluation's work, and fixes for the problems the analysis of 2025-11-25 found. The protocols and the ref types were built on 2025-11-25; the rest is proposed.
- [[docs/backlog-production|The production backlog]]: what a production system would need that this prototype leaves out on purpose, such as a Git commit in every record, and a run refused when a ref's content changed.
- [[docs/backlog/file-schemas|Uses of the file schemas]]: what the schemas generated from the Python types could do beyond the editor's checks, such as schemas for the evaluation's files, Python types as the one source of an answer's schema, and that schema sent with the model call. Proposed on 2025-11-27.

## Protocols

The steps of each kind of evaluation work, one page each, for a person and an agent alike: what it costs, each file to write and command to run, the checks, and where the outcome is written down.

- [[docs/protocols/change-a-system|Change a system]]: a new prompt, system and run manifest, an experiment that compares them with the current versions, and its judgings.
- [[docs/protocols/run-an-experiment|Run an experiment]]: its arms and the experiment, what it costs, the run, and its records.
- [[docs/protocols/judge-records|Judge records]]: a judging manifest for an experiment's records or for records listed one by one, the judging, and its results.
- [[docs/protocols/analyse-an-experiment|Analyse an experiment]]: the analysis manifest written before the runs, the tables, the analysis and its conclusion, and the finding.
- [[docs/protocols/new-llm-judge-version|Make a new version of an LLM judge]]: a new prompt, LLM judge file and evaluator set version, judged on the planted faults and on the kept records.
- [[docs/protocols/new-deterministic-evaluator-version|Make a new version of a deterministic evaluator]]: a new ref in code, a new set version, and the kept records judged again.
- [[docs/protocols/check-an-evaluator|Check an evaluator]]: faults planted in a scripted answer, its record, and whether each fault fails on its evaluator.
- [[docs/protocols/remove-a-version|Remove a version]]: its files to the Trash, its number never used again, and what depended on it judged again.

## WS001: reading the journal entries of one account

The systems:

- [[docs/workstreams/ws001_transaction_streams|The transaction streams system]]: `je-streams`, which names the streams of transactions that post to one account. It describes version 3.4, and lists every version with its model runs.
- [[docs/workstreams/ws001_prompt_refactor|The prompt refactor]]: how the prompt of `je-streams` changed from 2.1 to 3.0 and later versions.
- [[docs/workstreams/ws001_v21_vs_v30_comparison|Versions 2.1 and 3.0 side by side]]: the answers of the two versions on the same cases, read as an auditor would.
- [[docs/workstreams/ws001_naming_streams|The naming note]]: why the system is `je-streams`, and why its unit is a stream.
- [[docs/workstreams/ws001_phase_one_proposal|The Phase I proposal]]: what the auditor is after in planning and risk assessment, the data a case needs for it, the helper's part, and the second system, `je-understanding`.

The cases, pipeline and audit work:

- [[docs/var/explanation|Plain-language explanation and pipeline]]: what the views hold, the boundary between the forward simulation/extract pipeline and the inverse solution pipeline (the model's phase), how `streams` are built from `source_patterns`, and what is guaranteed.
- [[docs/workstreams/ws001_economic_activity|The Acquisition and payment cycle cases]]: the three small cases built from events, and `events.yaml`.
- [[docs/workstreams/ws001_fictitious_vendor_scenario|The fictitious vendor scenario]]: the simulated case: the scheme, its twins (two legitimate activities built to look like it), what each level of data shows, and the generator.
- [[docs/workstreams/ws001_source_patterns|The views by two attributes]]: `source_patterns` (posting paths: a journal source and the accounts its entries post to) and `source_users`: how code builds them, and how the model and the auditor use them. Until version 9 of the simulated case `source_patterns` was called `combinations`.
- [[docs/workstreams/ws001_audit_procedures|The audit procedures]]: what the auditor, code and the model each do on a bundle, by audit phase.

Drafts from chats, in `docs/var/`, kept as written:

- [[docs/var/components|The components of a case]]: what `source`, `posting_pattern` and `source_patterns` are, in an auditor's terms and a software engineer's, and the three kinds of joins inside the audit procedure.
- [[docs/var/posting-patterns|Posting patterns and source patterns]]: why `source_patterns` was added beside `posting_patterns` and renamed from `combinations`, what it is in audit practice, and where it breaks on real ledgers.
- [[docs/var/stage-1|How streams are built]]: how Stage 1 builds `streams` from the inputs, step by step, and why auditors partition the rows into streams.
- [[docs/var/stage-examples|Worked tables by stage]]: the input tables, the tables in between and the output of each stage of `je-understanding@3.3` on `ap-fictitious-vendor-fy25@10`.
- [[docs/var/moving-joins|Moving the joins into code]]: why version 10 of the case hides the model's join errors, and an experiment that would show them.

Suggestions and designs that are not built:

- [[docs/workstreams/ws001_numbers_by_code_suggestion|Numbers written by code]]: in the understanding system the model names a cell of the views and code writes the number.
- [[docs/workstreams/ws001_stream_to_details_pipeline|The stream-to-details pipeline]]: from the streams to the selection of lines, with the auditor's decisions between.
- [[docs/workstreams/ws001_prompt_splitting|Splitting one prompt into phases]]: a way of improving a system, to analyze later.
- [[docs/workstreams/ws001_sandbox_approach|An agent in a sandbox over the lines]]: an analysis of that approach.

Records of a date, kept as written:

- [[docs/workstreams/ws001_claude_phase_suggestions|Claude's suggestions]] and [[docs/workstreams/ws001_copilot_phase_suggestions|Copilot's suggestions]] of 2025-11-23, before `je-streams`.

## WS002

- [[docs/workstreams/ws002_vouching_additions|Vouching additions]]: a proposed test of details that compares selected additions with their vendor invoices.
- [[docs/workstreams/ws002-stage1|Stage 1 of je-understanding]]: what Stage 1 (`streams`) does under `je-understanding@3.3`, why an auditor works this way, the problems a review of 2.1 found and where each stands, and the working papers and client records of this stage.

## Decisions

The architecture decision records, in `docs/adr/`: one page for each decision, with its context, the alternatives and what it leaves open.

- [[docs/adr/0001-running-one-plan-several-times|ADR 0001, running one plan several times]]: the runner prepares a run manifest once (plans it and wakes the model) and runs it as many times as a caller needs, each run with its own id and record. The caller is `runner experiment`, since 2025-11-25.

## The log

- [[docs/log|The log]]: the approaches tried to building the product and its evaluation, one dated entry each. The first is on one golden truth for the whole answer: why teams start there and get stuck, how far we took it on `ap-fictitious-vendor-fy25@10`, and what we can do from there. It is the only entry so far.

## Sources

Notes on outside sources, read for the product's domain:

- [[docs/sources/arens-audit-workflow|How Arens et al. organize an audit]]: the phases of an engagement, the transaction cycles, and the flows inside a long-lived asset account.
- [[docs/sources/audit-objectives|Audit objectives]]: the three kinds, the lists by audit area, and the public sources that list them.
- [[docs/sources/audit-sources|Audit sources]]: the standards and guides on audit evidence, and which part of each to read.
