# Architecture

Which module of the runner does what, and which may read or write files. Paths are from `execution/runner/`. What a run is, its stages and what its record holds, is in [[docs/evaluation/run-model|the run model]]; how to set up the runner and call it is in [[execution/runner/docs/evergreen/runbook|the runner's runbook]].

## Modules

- [`src/runner/cli.py`](../../src/runner/cli.py): the command line, read once by `parse` into one typed command. `main` alone turns what a command made or raised into an exit code.
- [`src/runner/experiment.py`](../../src/runner/experiment.py): a run manifest run once (`prepare` plans the run and wakes its model, `run_once` runs it) and an experiment (`check_arms`, `run_experiment`).
- [`src/runner/run.py`](../../src/runner/run.py): a run, from its plan (`Plan`) to its record, one case execution after another through the engine. Reads and writes no files.
- [`src/runner/domain.py`](../../src/runner/domain.py): the words of a run: each kind of file a run reads, and its record, as a Shape. Reads and writes no files.
- [`src/runner/files.py`](../../src/runner/files.py): the only code that reads a run's files or writes its record: the environment (`Environment`, read from `environments/<name>.yaml`, whose `path` says where a ref's file is) and the records (`Records`). `local()` is this machine's environment, `environments/local.yaml`: the command line reads every manifest through it, and Pod mode, the gateway and `runner schemas` take their files, the state folder and the port from it.
- [`src/runner/model.py`](../../src/runner/model.py): the models, made from their model configs by `ready`: `openai-chat`, `claude-code` and `scripted`.
- [`src/runner/pod.py`](../../src/runner/pod.py): Pod mode.
- [`src/runner/gateway.py`](../../src/runner/gateway.py): a claude-code model config served as an OpenAI-compatible chat endpoint on 127.0.0.1.
- [`src/runner/kinds.py`](../../src/runner/kinds.py): the JSON Schema of each kind of file, which `runner schemas` writes to `artifacts/file-schemas/`.
- [`src/runner/devtools/secret_scan.py`](../../src/runner/devtools/secret_scan.py): the scan for Gemini API keys, which `task security:scan` and the pre-commit hook run.
- [`tests/`](../../tests/): a test file for each module. They read the real registry and the example case, write records only to temporary folders, and call no live model.

The runner imports two packages: the engine, [`phased.py`](../../../engine/phased.py), which runs a system on one case's inputs, its phases in order, and the artifacts package, [`artifacts.py`](../../../artifacts/artifacts.py), which says how a kept file is named and read (`Ref`, `Shape`, `read`).
