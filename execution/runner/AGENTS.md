# Agent Contract

The runner, in the phased repository: it runs a run manifest or an experiment and keeps the record of each run. It judges nothing, and its records hold no verdict. Its checks cover the engine (`execution/engine/`) and the artifacts package (`execution/artifacts/`) too, which it imports and which have no Taskfile of their own. The rules and the canonical sources of [[AGENTS|the root AGENTS.md]] hold here too. Docs paths below are from the repository root; code paths and commands are from `execution/runner/`.

## Canonical sources

### Repository and running it
- `execution/runner/docs/evergreen/runbook.md` - the runner's runbook: setup, the commands and their exit codes, the models, the cases, the record

### Architecture
- `execution/runner/docs/evergreen/architecture.md` - the runner's modules, what each holds, and which may read or write files. Read it to find where a change goes.
- `execution/engine/README.md` - what the engine does, how the runner calls it, and why it is separate

The other pages in `execution/runner/docs/` are the template's, with no content yet.

## Commands
- `task -x` passes the runner's own exit code through (0, 1 or 2, in the runner's runbook); without it, Task ends with 201 when a command fails.
- A run or an experiment on a live model config calls the model once for each case and phase (`docs/protocols/run-an-experiment.md`, "What it costs"); a scripted model config calls nothing. The command doesn't show which it is, so ask the user before a live one, with the count of calls and the model config. `task runner:pod -- up` starts billing on the user's RunPod account, and `stop` and `down` change the Pod; `plan`, `status` and `logs` change nothing. Ask the user before `up`, `stop` and `down`, with what `plan` prints for `up`; `.claude/settings.json` makes Claude Code ask.
- `task runner:gateway` runs until it is stopped: start it in the background.

## Validation
- Pyright runs in strict mode here and in the artifacts package, and in standard mode in the engine, where `phased.py` isn't typed for strict mode yet.
- A run record keeps the version and the code digest of the runner, the engine and the artifacts package (`files.CODE`: the runner's `src/` and `uv.lock`, `phased.py`, `artifacts.py`). Once a version is in a kept record, a change to its code needs a new version in its `pyproject.toml`.

## Scratch scripts
- Put temporary, exploratory, and devex scripts in `scripts/devex/`; create it when the first script needs it.
