# phased

`phased` is a working exploration of how to build an LLM product alongside its evaluation subsystem, so every change to a prompt, model, or pipeline can be tested as a controlled experiment. It is a discovery-stage prototype: the code is built to test ideas quickly and honestly, and none of it is production-grade.

## Why this exists

Teams building an AI system usually start with a prompt, a handful of test cases, and one golden answer per case. Past the first demo, that workflow breaks down: a whole-answer check fails without saying which part or rule broke, valid answers differ from the single golden text, and a single run cannot separate a real improvement from run-to-run model variance ([the log](docs/log.md)).

This repository demonstrates an alternative built for AI engineers and product managers who have hit that wall ([the reflection](docs/reflection.md)): build the evaluation subsystem beside the product from the start, isolate every versioned part, and keep **running** separate from **judging**.

- **Faster iteration:** prompts, systems, model configs, test sets, and evaluators are immutable `name@version` files. Trying an idea means adding one new version and re-running on the same cases; adding or refining an evaluator re-judges existing run records with zero new model calls.
- **More reliable decisions:** only one slot changes between experiment arms, each arm runs multiple repeats so real differences stand apart from chance, success conditions are written before the runs, and every record pins the exact refs and file digests that produced it.

## How the loop works

Each experiment moves through five separate stages ([evaluation concepts](docs/evaluation/evaluation-concepts.md)), and later stages read only what earlier stages wrote to disk:

1. **Define (`artifacts/`):** Declare the system, prompts, schemas, model config, test set, and LLM judges as immutable `name@version` files.
2. **Run (`execution/` → `runs/`):** Execute one run or a multi-arm experiment (`repeat` runs per arm) and save the raw inputs, outputs, and file digests. The runner records what happened and judges nothing.
3. **Judge (`evaluation/`):** Run deterministic checks, measurements, and single-rule LLM judges over the saved records, writing one result file per run.
4. **Analyse (`evaluation/`):** Summarize repeats per case and compare arms against conditions written before the runs.
5. **Write the finding (`docs/findings/`):** State in plain words what the results support, what they do not support, and how far the evaluators and reference answers can currently be trusted—for example, [Haiku 5.5 beside Sonnet 5.5 on `je-understanding`](docs/findings/ap-understanding-haiku-compare@1.md).

## The example product

The approach is shown on an audit report helper for reviewing general-ledger activity on a single account, currently Accounts payable ([the product framing](docs/product/framing.md)). Instead of reading thousands of raw journal entries first, an auditor reads summary tables (*views* by journal source, posting pattern, posting user, and monthly trend) alongside prior-year planning notes.

Two config-declared LLM systems are built on simulated Accounts payable cases:

- **`je-streams`:** groups the account's journal-entry activity into business transaction streams.
- **`je-understanding`:** sets those streams against what the auditor knew at planning, flags material changes, drafts targeted follow-up questions, and lists what the views cannot assess.

Auditing makes a sharp testbed for evaluation: a missed anomaly (*attention shadowing*), a number that disagrees with its table cell, or an observed pattern stated as an audit conclusion is a real failure, not a style preference. The helper is the vehicle used to test the engineering approach, and it may change.

## Try it

You need Python 3.11+, [`uv`](https://docs.astral.sh/uv/), and [`task`](https://taskfile.dev). Scripted model configs replay pre-written answers, so you can exercise the runner and evaluators offline with no model and no API key.

1. Run `je-streams` on its test set from `execution/runner/`:

```bash
task repo:init
task runner:run -- ap-streams-scripted@4 --into first-try
```

2. Run the deterministic checks on that saved record from `evaluation/evals/`:

```bash
task repo:sync
task eval:streams -- ../../runs/first-try
```

3. Print the summary tables of a published live-model experiment (Sonnet 5.5 vs. Haiku 5.5, committed under `runs/`), also from `evaluation/evals/`:

```bash
task eval:tables -- ap-understanding-haiku-compare@1
```

[The runbook](docs/runbooks/runbook.md) covers multi-repeat scripted experiments, two-arm comparisons with pre-written conditions, and live runs via Claude Code, Ollama, or a rented GPU pod.

## Repository layout

- `artifacts/` — immutable `name@version` definitions (`registry/`), run manifests (`run-manifests/`), and generated JSON Schemas (`file-schemas/`).
- `execution/` — `engine/` (runs a system's phases on one case), `runner/` (executes runs and experiments and writes records), `artifacts/` (typed ref reader), and `infra/` (rented GPU setup).
- `evaluation/` — `forward/` (builds simulated ledger cases and answer keys), `evals/` (checks, LLM judges, judging, analysis, charts, and human-alignment), plus `experiments/`, `judgings/`, `analyses/`, and `person-results/`.
- `data/` — versioned test cases (`data/cases/`) and notes on public ledger datasets (`data/external/`).
- `runs/` — run records, judgings, and analyses; gitignored except for published example experiments.
- `environments/` — environment paths and ports (`environments/local.yaml`).
- `vscode-refs/` — VS Code extension to jump from any `name@version` ref or run id to its file.
- `docs/` — product framing, domain concepts, evaluation design, protocols, findings, and dated logs.

## Where to go next

- **Motivation, architecture, and current blind spots:** [The reflection](docs/reflection.md) — why the evaluation subsystem is built beside the product, what works today, and what it cannot tell us yet.
- **A real experiment finding:** [Finding: `ap-understanding-haiku-compare@1`](docs/findings/ap-understanding-haiku-compare@1.md) — Sonnet 5.5 vs. Haiku 5.5 across three repeats, six deterministic evaluators, and three LLM judges.
- **Concepts and visual maps:** [Evaluation concepts](docs/evaluation/evaluation-concepts.md), [The run model](docs/evaluation/run-model.md), and [Experiment guarantees](docs/evaluation/experiment-guarantees.md) (each has a companion `.html` diagram in `docs/evaluation/` to open in a browser, plus [`provenance-graph.svg`](docs/evaluation/provenance-graph.svg)).
- **Step-by-step workflows:** [Change a system](docs/protocols/change-a-system.md), [Run an experiment](docs/protocols/run-an-experiment.md), [Judge records](docs/protocols/judge-records.md), [Analyse an experiment](docs/protocols/analyse-an-experiment.md), and [Check an evaluator](docs/protocols/check-an-evaluator.md).
- **Product and audit domain:** [The product framing](docs/product/framing.md), [The auditor's domain](docs/domain/domain.md), and [Domain concepts](docs/domain/domain-concepts.md).
- **Chronological log and decision history:** [The log](docs/log.md) and [How the evaluators changed (`2025-11-24`–`2025-11-26`)](docs/evaluation/evaluators/evaluator-history.md).
- **Complete reading index:** [The docs index](docs/README.md) (which numbers the evaluation subsystem pages `1–11` in reading order).
