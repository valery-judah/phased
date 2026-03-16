# Agent Contract

An exploration space, not a product: it shows, in practice, an approach to building an AI-based product together with its evaluation subsystem. Who it is for and what it advocates are in [[docs/reflection|the reflection]].

The product, for now, is a report helper for PwC auditors that reads the views pwcHalo gives of the journal entries posted to one account. Each version of the product is a system: an LLM pipeline declared in config, in `artifacts/registry/systems/`. The product is the example the approach is shown on, and it may change. The evaluation subsystem runs the product on test data, then judges what it produced and compares runs.

## Canonical sources

### Repository and running it
- `docs/README.md` - the docs index: every page, by part, with what it covers. Look for a page there.
- `docs/runbooks/runbook.md` - setup, model configs, keys, runs, experiments, the checks and the smoke checks
- `docs/writing.md` - how a Markdown page links to other files and cites outside sources. Follow it when writing a page.
- `execution/runner/AGENTS.md`, `evaluation/evals/AGENTS.md` - the modules, commands and checks of the runner and of the evaluation's code, for work in those folders
- `docs/protocols/` - the steps of each kind of evaluation work: change a system, run an experiment, judge records, analyse an experiment, make a new version of an LLM judge or of a deterministic evaluator, check an evaluator, remove a version. When one of these is asked for, follow its protocol, and change the protocol when its steps change.

### Product and evaluation
- `docs/reflection.md` - why the product needs an evaluation subsystem, and how the project is demonstrated
- `docs/product/` - the framing and the assurance framing of the report helper
- `docs/domain/` - the auditor's domain the helper works in, and the product's terminology
- `docs/evaluation/` - the evaluation subsystem: runs, experiments, evaluators, judging and analysis. `docs/README.md`, under "The evaluation subsystem", lists its pages in reading order. The rules the code cites by letter are in `experiment-guarantees.md` (E), `evaluators/evaluator-requirements.md` (J) and `analysis-model.md` (N).

Every page in `docs/` is canonical and wins when sources disagree, except these, which are for reference only: `docs/workstreams/`, the working pages of each workstream, rewritten as the work changes; the drafts in `docs/var/`; `docs/sources/`; the records of a date that `docs/README.md` lists as such; and the proposals and backlogs, `docs/evaluation/refactor-proposal.md`, `docs/backlog-production.md` and `docs/backlog/`. History: `docs/log.md`. The AGENTS.md of a folder lists only the pages kept with its code.

## Commands
- Use `uv` for Python, never `pip`, `poetry` or `pipenv`.
- In `execution/runner/` and `evaluation/evals/`, run every workflow through `task`, the folder's command layer: `task help` lists its tasks, arguments go after `--`, and only its `Taskfile.yml` calls `uv` and the tools it runs. A workflow with no task gets one there.
- For setup, model configs, keys, runs, experiments and the smoke checks, follow the runbook, `docs/runbooks/runbook.md`.

## Validation
- Docs-only change: none.
- An evaluator or a check of `je-understanding`, or a rule of its prompt, added or removed: change `docs/evaluation/evaluators/evaluation-basis.md`, which names the evaluator or check that reads each requirement.
- Any Python changed: `uv run --project execution/runner ruff check .` and `uv run --project execution/runner ruff format --check .`, from the repository root.
- `execution/runner/`, `execution/engine/` or `execution/artifacts/` changed: `task quality:verify`, from `execution/runner/`, which checks all three. A change to the runner or to the artifacts package also needs it from `evaluation/evals/`, which imports both.
- `evaluation/evals/` changed: `task quality:verify`, from `evaluation/evals/`.
- A type behind `artifacts/file-schemas/` changed: `task runner:schemas`, from `execution/runner/`.
- A file added to or removed from `artifacts/registry/`, `artifacts/run-manifests/`, `evaluation/experiments/`, `evaluation/judgings/`, `evaluation/analyses/` or `evaluation/person-results/`: `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`, and `node vscode-refs/check.js`, from the repository root, which must list no ref that names two files.
- A script in `evaluation/forward/` changed: rebuild the latest version of each case it makes, with the command at the top of the script, from the repository root, and read the diff of their `bundle.json`. Never rebuild an earlier version.

## Where things are

A folder with an AGENTS.md or a README of its own maps its files there, or in a page it lists, and its entry here names only the folder.

### `artifacts/`: files only, read by the code in `execution/` and `evaluation/`
- `artifacts/registry/`: the versioned definitions: the product (systems, prompts, schemas), test sets, model configs, LLM judges and evaluator sets. A version never changes.
- `artifacts/run-manifests/`: what one run runs.
- `artifacts/file-schemas/`: JSON Schemas generated from the Python types. Don't edit them, and don't read them either: read the types (the engine's `System` in `execution/engine/phased.py`, the Shapes in `execution/runner/src/runner/domain.py`). Their `$ref` entries make Gemini reject every later request in the chat.

### `execution/`: running the product
- `execution/artifacts/`: the `artifacts` package, `artifacts.py`: how kept files are named and read (`Ref`, `Shape`, `read`), with a ref type for each kind of artifact (`SystemRef`, `PromptRef` and the others).
- `execution/engine/`: `phased.py`, which runs a system on one case's inputs, its phases in order.
- `execution/runner/`: executes runs and keeps their records; judges nothing.
- `execution/infra/runpod/`: the rented GPU machine for the larger model.

### `evaluation/`: building the cases, then judging and analysing runs
- `evaluation/evals/`: judging and analysis, after runs, from their records.
- `evaluation/forward/`: the scripts that build the cases in `data/cases/` and check them.
- `evaluation/experiments/`: what an experiment runs: a run manifest for each arm, and how many times each arm runs. Its records are in `runs/<experiment>@<version>/<arm>/<number>/`.
- `evaluation/judgings/`: what a judging judges: an experiment's records, or records listed one by one by their folders in `runs/`, and an evaluator set. Its results are in `runs/<experiment>@<version>/judgings/<judging>@<version>/`, or in `runs/judgings/<judging>@<version>/` for records listed one by one.
- `evaluation/analyses/`: what an analysis reads, and the conditions its question sets on the judgings' results. Its output is in `runs/<experiment>@<version>/analyses/<analysis>@<version>/`.
- `evaluation/person-results/`: the results a person gives traces on evaluators' rules, and the planted faults.

How each kind of manifest is named is in `docs/evaluation/evaluators/evaluator-requirements.md`, "How the manifests are named".

### Data, records and tools
- `environments/`: where everything is, one file per environment; `environments/local.yaml` is this machine's. A path, a folder or a port the code needs goes there, and in its type, `EnvironmentFile` in `execution/runner/src/runner/domain.py`.
- `data/cases/`: the test cases, one folder per case and version.
- `data/external/`: public ledger datasets, and in its README what each can serve.
- `runs/`: the records of runs, outside Git except the experiments published as examples, which `.gitignore` lists. A published experiment's records never change: a later judging or analysis of it adds new files beside them.
- `var/`: books and drafts kept on this machine only, outside Git, such as Arens et al. in `var/arens-16/`.
- `devex/`: tools for working on the repository. `devex/scripts/` holds the scripts kept in Git; `devex/tmp/` holds throwaway scripts and their output, which Git ignores.
- `vscode-refs/`: a VS Code extension that opens the file a ref or a run id names, and lists the files that name it. `refs.js` holds the rule for where a ref is.

## Domain concepts and terminology
- The terminology of the product and its data is in `docs/domain/domain-concepts.md`, and of the evaluation in `docs/evaluation/evaluation-concepts.md`. Use the same term for the same thing in code, data, prompts and docs.

## Line breaks
- In Markdown, each paragraph or list item is one line. Don't hard-wrap.
- In Python, ruff checks every folder from `ruff.toml` at the repository root: lines at most 120 characters, comments and docstrings at most 100. No `pyproject.toml` has ruff settings of its own.
- In YAML, a comment line is at most 88 characters, and so is a line that ends in a comment: wrap a comment paragraph at 88, and shorten a trailing comment that doesn't fit, or put it on its own line above the value. Nothing checks this.

## Engineering

Design by [Software Engineering Principles](https://valery.tech/engineering/engineering-review-framework/software-engineering-principles/): simplest solution first, no speculative abstraction, minimal focused changes, explicit state and failure. The project-specific defaults:

- **Prototype, not production.** Optimize for learning quickly. Keep code simple enough to build on; rewrite or delete it freely. No migrations, backwards compatibility, CI, packaging, logging, retries, configuration layers, security hardening, performance work or exhaustive error handling, unless asked.
- **Model the domain in types.** For example, a name, a version, a ref or a phase id is a type with its rule, not a string, and a ref is of its kind (`SystemRef`, not a bare `Ref`). A file is read into its type (a `Shape`, read with `read`) at the edge, so a mistake fails before any model is woken. A run's stages are values (`Plan`, `RunRecord`), not dicts passed around.
- **Tests check that an idea works; they are not a contract.** Keep them small, and delete them with the code they test.
