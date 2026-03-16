# runner: executes runs of the system under test

A prototype, like the rest of this workspace (see [[AGENTS|the project's AGENTS.md]]). It answers one question: *can we run the system under test on every case of a test set, with any model, and keep a record of what happened that can be judged later, by any evaluator, without running the model again?* It only executes: its records hold no verdict. 

## A run

A run manifest (`../../artifacts/run-manifests/<name>/<version>.yaml`) names the environment, the system, the model config and the test set. `task runner:run -- <name>@<version>`:

1. **Checks the record's name** (`start`): reads the run manifest and, with `--into <name>`, checks that `../../runs/<name>/` isn't there yet, before the run is planned or any model is woken.
2. **Gets ready** (`prepare`): plans the run, reading and checking every file the manifest names, every prompt the system names, and every case against the system, and only then wakes the model. A wrong file costs seconds.
3. **Runs** (`run_once`): makes the run's id and its record, then runs one case execution after another, through the engine (`phased`, called in this process). What `prepare` made can be run again, each time with a new id and record, and the model is woken once ([[docs/adr/0001-running-one-plan-several-times|ADR 0001]]).
4. **Keeps the record** as it goes, and once the run completes, checks it against its capture contract.

## An experiment

An experiment (`../../evaluation/experiments/<name>/<version>.yaml`) names a run manifest for each arm, and how many times each arm runs (`repeat`). It may have one arm. An arm may have any name but `judgings` and `analyses`, the folders of the experiment's judgings and analyses. The runner gives an arm's name no meaning: the arm the others are compared with is named by an analysis manifest's `baseline`. `task runner:experiment -- <name>@<version>` checks the arms (one environment, one slot at most in which they differ, no two arms that run the same refs) and that the experiment's records aren't there yet, plans every arm, wakes each arm's model once, and runs the repeats, the arms taking turns. Each repeat is one run, as above, with its record in `../../runs/<experiment>@<version>/<arm>/<number>/`.

## Commands

The runner has a command layer: every workflow is a task in [Taskfile.yml](Taskfile.yml), run with [Task](https://taskfile.dev). People, agents and the git hook call the same tasks, by name.

- `task` lists the tasks, each with what it does. Arguments go after `--`: `task runner:run -- ap-streams-scripted@4`.
- `uv` is the tool underneath. Only the Taskfile calls it, and the tools it runs: `ruff`, `pyright`, `pytest` and the `runner` command line.
- A workflow with no task gets one in the Taskfile, in its namespace, before anyone runs it.
- The namespaces: `repo:*` sets up the folder and its dependencies, `quality:*` checks the code (`task quality:verify` before a change is done), `security:*` scans for keys, and `runner:*` runs the runner's commands, one task each.

When a command fails, Task ends with 201; `task -x` ends with the runner's own exit code. The tasks of each namespace are in [[execution/runner/docs/evergreen/runbook|the runner's runbook]], "Task namespaces".

## The documents, in reading order

Each builds on the ones before it.

| # | Document | What it answers | Where it stands |
|---|---|---|---|
| 1 | [[execution/runner/docs/evergreen/runbook\|the runner's runbook]] | How do I set up, start a run, and work on the code? Requirements, commands, models, cases, the record, exit codes, Task workflows, secret scanning | Up to date |
| 2 | [[docs/evaluation/run-model\|the run model]], [drawn](../../docs/evaluation/run-model.html) | What is a run, as a process: its stages, its terms, how each is modeled in the code, and what every record must hold? | Up to date; describes the runner as it is |
| 3 | [[execution/runner/docs/evergreen/architecture\|the architecture]] | Which module does what, and which may read files? | Up to date; lists the modules as they are |

Not written yet, the template's placeholders: [[execution/runner/docs/evergreen/mvp|mvp]], [[execution/runner/docs/evergreen/api-contracts|api-contracts]], [[execution/runner/docs/product/spec|spec]], [[execution/runner/docs/product/concepts|concepts]]. How the docs folder is organised: [[execution/runner/docs/README|the runner's docs index]].

## Contributing, security, license

See [[execution/runner/CONTRIBUTING|CONTRIBUTING]], [[execution/runner/SECURITY|SECURITY]] and [LICENSE](LICENSE).
