# Runbook

How to set up the runner, start a run, and work on its code. Every command runs from `execution/runner/`. The whole project's runbook, with every run manifest and model config there is, is [[docs/runbooks/runbook|the project's runbook]]; Pod mode is [[docs/runbooks/runbook-pod-mode|the Pod mode runbook]].

## Requirements

- Python 3.11+
- `uv`, which the tasks call
- Go Task v3 as a standalone executable (validated with 3.53.1)

Install Task with `brew install go-task` on macOS or `winget install Task.Task` on Windows. For Linux and other installation methods, see the [native installation instructions](https://taskfile.dev/docs/installation). Install `uv` using its [installation instructions](https://docs.astral.sh/uv/getting-started/installation/). Confirm both executables are on PATH with `task --version` and `uv --version`.

## Set up once

```bash
task repo:init
task quality:verify
```

## Run

```bash
task runner:run -- ap-streams-scripted@4 --into try1
```

Each command of the runner is a task, `task runner:<command> -- <arguments>`, which calls `uv run runner <command> <arguments>`. `--into` names the record's folder in `../../runs/`; without it the folder is the run's id.

```bash
task runner:experiment -- ap-streams-scripted-repeat@1
```

runs an experiment (`../../evaluation/experiments/<name>/<version>.yaml`): every arm, each a run manifest, `repeat` times, the arms taking turns. Each run's record is in `../../runs/<experiment>@<version>/<arm>/<number>/`, and its `run.yaml` says which repeat it is (`repeat`: the experiment, the arm and the number). An experiment may have one arm, and an arm may have any name but `judgings` and `analyses`, the folders of the experiment's judgings and analyses. The runner gives an arm's name no meaning: the arm the others are compared with is named by an analysis manifest's `baseline`. Before it plans anything it checks that every arm names the same environment, that the arms differ in one slot at most (`system`, `model` or `testset`), and that no two arms run the same refs; and that the experiment's folder isn't there yet. The first run that fails stops it, and the records made so far are kept. The other commands: `task runner:pod -- plan|up <model config> | status | logs | stop | down` (Pod mode), `task runner:gateway -- <model config> [--port <port>]` (serves a `claude-code` model config as an OpenAI-compatible chat endpoint on 127.0.0.1, on `gateway_port` of `../../environments/local.yaml` unless `--port` is given), `task runner:schemas` (writes `../../artifacts/file-schemas/`) and `task runner:version`.

The runner ends with 0 when the run completes and its capture is complete, 1 with a message when a file, a case, the model, a key, a record, RunPod or the gateway fails, and 2 when the command line is wrong. Task itself ends with 201 when the runner fails; `task -x runner:run -- <arguments>` ends with the runner's code.

## Models

A run manifest names a model config, `../../artifacts/registry/models/<name>/<version>.yaml`; `model.ready` makes the model it describes:

- `api: scripted`: no model call; each phase answers with a file written in advance, `../../artifacts/registry/models/scripted/<version>/<case>@<version>/<phase>.md` (or `.json`);
- `api: openai-chat`: any OpenAI-compatible chat endpoint (Ollama, vLLM, RunPod, a LiteLLM proxy), woken once before the first case;
- `api: claude-code`: one isolated, headless Claude Code call per phase.

A config names the variable that holds its key (`key_from_env`), never the key; the runner reads it from the environment or `.env` (git-ignored; see `.env.example`).

## Cases

`../../data/cases/<name>/<version>/bundle.json`: a case's inputs (population and context), read against the schemas its system names. A test set (`../../artifacts/registry/testsets/`) lists cases by ref. Beside its inputs, a case's folder holds its references, the files an evaluator compares a trace with, such as an answer key (`answer_key.json`, or `events.yaml` in a case built from events) and a golden answer (`golden/`); the runner never hands them to the system (E7 in [[docs/evaluation/experiment-guarantees|the experiment guarantees]]).

## The record

`../../runs/<record>/`, or `../../runs/<experiment>@<version>/<arm>/<number>/` for a repeat of an experiment:

- `run.yaml`: the run's id; the run manifest it runs (`manifest`); which repeat of an experiment it is, if it is one (`repeat`); the SUT it invoked (`sut`: system, model config, engine, environment); the test set and its cases; the runner and Python; the digest of each file a ref names, as it was when the run was planned (`digests`); and what happened (`execution`): its status (`running`, then `completed`, `interrupted`, `timed-out` or `aborted`), when it started and ended, and how many seconds each phase waited for its answer. Each key, and who reads it: [[docs/evaluation/run-model|the run model]], "The capture contract";
- `<case>@<version>/<phase>.sent.md` and `<phase>.md` (or `<phase>.json` when the system declares `output_format`): each case's trace, what each phase sent and what the model answered, written as each phase is answered.

A run that stops halfway keeps what it reached, and its `run.yaml` says what stopped it.

## After changing the code

```bash
task quality:verify
```

It checks the engine (`../engine/`) and the artifacts package (`../artifacts/`) too, since the runner imports them: ruff runs over the three folders, and `task quality:packages` runs pyright and the tests in each of the two folders. A change to the runner or to the artifacts package also needs `task quality:verify` from `../../evaluation/evals/`, which imports both.

After changing a type in `src/runner/domain.py` or the engine's `System`, regenerate the schemas (a test fails until you do):

```bash
task runner:schemas
```

The tests read the real registry and the example case, `../../data/cases/ap-minimal-fy25/1/`, and write records only to temporary folders. No test calls a live model.

## Task namespaces

| Namespace | Workflows |
| --- | --- |
| `repo:*` | Dependencies added and synced, environment setup, Git hooks, and cleanup |
| `quality:*` | Formatting, linting, types, tests, verification, and full checks |
| `security:*` | Repository and staged secret scans |
| `runner:*` | The runner's commands, one task each: `runner:run`, `runner:experiment`, `runner:pod`, `runner:gateway`, `runner:schemas`, `runner:version` |

Every workflow is a task, and only `Taskfile.yml` calls `uv` and the tools it runs. Bare `task` and `task help` list the available workflows. Composite tasks run sequentially and stop on failure. Pass command arguments after `--`, preserving shell quotes:

```bash
task quality:test -- -k "smoke or cli"
```

The workflows:

```bash
task quality:fmt
task quality:fmt:check
task quality:lint
task quality:type
task quality:test
task quality:packages
task quality:verify
task runner:run -- ap-streams-scripted@4
task runner:schemas
task repo:clean
task repo:hooks
```

`task quality:check` runs `task quality:verify`.

## Dependencies

- Add a runtime dependency: `task repo:add -- <package>`
- Add a dev dependency: `task repo:add -- --dev <package>`
- Sync the environment with the lockfile: `task repo:sync`
- Re-lock one dependency, here and in the engine and the artifacts package, for example when its pinned version is gone from PyPI: `task repo:lock -- --upgrade-package <package>`. The runner's `uv.lock` is runner code, so it needs a new runner version in `pyproject.toml`.
- Remove caches, build output and `.venv` folders from the whole repository, keeping `runs/`, `data/`, `var/` and `.env`: `task repo:clean`. Then `task repo:init` rebuilds the environment.

## Secret scanning

A local scan for Gemini API keys, strings that match the format-aware `AIza[A-Za-z0-9_-]{35}` pattern. Version 1 scans only Gemini-style keys, has no allowlist, and keeps CI `gitleaks` checks as separate defense in depth.

Run a repo-wide audit of tracked files:

```bash
task security:scan
```

Install the repo-managed pre-commit hook:

```bash
task repo:hooks
```

It sets `core.hooksPath` to `execution/runner/.githooks`, so the hook runs on every commit of the repository. After installation, each commit scans staged added lines only. It does not scan unchanged old lines, full git history, or non-staged working tree changes.

## Optional shared agent docs

On macOS or Linux, clone the shared Markdown repository into your home directory once:

```bash
git clone https://github.com/valery-judah/agent-docs.git ~/agent-docs
```

If `~/agent-docs` already exists, use the existing clone instead. `task repo:init` creates an `agent-docs` symlink to that directory when it exists. The link stays out of Git, and existing project entries are preserved. This shares the files across projects without installing them as skills.

If you clone it after initializing this project, run this from the project directory:

```bash
task repo:agent-docs
```

You can also keep the clone elsewhere, in an existing parent directory, and link it yourself, provided no `agent-docs` entry exists:

```bash
git clone https://github.com/valery-judah/agent-docs.git ~/projects/agent-docs
ln -s ~/projects/agent-docs agent-docs
```

Later initialization preserves this link.

## Configuration

- Packaging and tooling: `pyproject.toml`
- Workflow task catalog: `Taskfile.yml`
- Docs: `docs/`

Scaffolded from the `python-repo-template` copier template.
