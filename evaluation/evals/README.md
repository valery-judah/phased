# evals: judges runs and analyses experiments

A prototype, like the rest of this workspace (see [[AGENTS|the project's AGENTS.md]]). It judges runs after they ran, from their records, and analyses an experiment's judgings. It runs nothing of the product and changes no record: a judging and an analysis each only add a folder to `../../runs/`.

## A judging

A judging manifest (`../judgings/<name>/<version>.yaml`) names records, an experiment's or ones listed by their folders in `../../runs/`, and an evaluator set. `task eval:judge -- <name>@<version>` reads every file and checks every record against every evaluator first, and only then judges. It keeps one result file for each run, beside the records of the experiment it judged or in `../../runs/judgings/<name>@<version>/`, and `judging.yaml`, which keeps this code's version and digest. A deterministic evaluator calls no model; an LLM judge calls one for each record, case and repeat. The steps: [[docs/protocols/judge-records|Judge records]].

## An analysis

`task eval:tables -- <experiment>@<version>` prints the tables of an experiment's judgings: each case's repeats summed up, then each arm's cases. It keeps nothing. An analysis manifest (`../analyses/<name>/<version>.yaml`) names an experiment, judgings of its records, a baseline and the conditions its question sets. `task eval:analyse -- <name>@<version>` checks all of them first, then prints the conclusion, each condition's result and the tables, and keeps them in `../../runs/<experiment>@<version>/analyses/<name>@<version>/`, with their charts. The steps: [[docs/protocols/analyse-an-experiment|Analyse an experiment]].

## Commands

Evals has a command layer: every workflow is a task in [Taskfile.yml](Taskfile.yml), run with [Task](https://taskfile.dev). People and agents call the same tasks, by name.

- `task` lists the tasks, each with what it does. Arguments go after `--`: `task eval:judge -- ap-streams-scripted-repeat-checks@1`.
- `uv` is the tool underneath. Only the Taskfile calls it, and the tools it runs: `ruff`, `pyright`, `pytest` and `python` with each module.
- A workflow with no task gets one in the Taskfile, in its namespace, before anyone runs it.
- Set up once with `task repo:sync`. Before a change is done: `task quality:verify`.

| Namespace | Workflows |
| --- | --- |
| `repo:*` | Dependencies added and synced |
| `quality:*` | Formatting, linting, types, tests, and `quality:verify`, which runs the checks and changes no file |
| `eval:*` | Judging (`eval:judge`), tables (`eval:tables`), analysis (`eval:analyse`), charts (`eval:charts`), a judging beside a person's results (`eval:align`), and the checks of one record (`eval:streams`, `eval:understanding`, `eval:golden`) |

When a command fails, Task ends with 201; `task -x` ends with the module's own exit code: 1 when something fails, 2 when the command line is wrong.

## The documents

- [[evaluation/evals/docs/evergreen/architecture|the architecture]]: which module does what, and which write files
- [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]: how evaluators are specified and run on records, and how the manifests are named
- [[docs/evaluation/analysis|analysis: how it works]]: how an analysis sums up repeats, then cases, and reads its conditions
