# The run model

What a run is, the artifacts it reads and writes, how it goes from check to completion, and what every record must hold. Drawn in [run-model.html](run-model.html); judging and analysis are in [[docs/evaluation/evaluation-concepts|the evaluation concepts]], and multi-run comparisons in [[docs/evaluation/experiment-model|the experiment model]].

## Purpose: execution, not judging

We run the report helper on test cases to see what it produces and check that against what we intend (for `je-understanding`, [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]). A run only executes and records: for each phase, it keeps what was sent to the model and what came back. It never decides whether an answer is right -- judging happens later, outside the run, without changing the record ([[docs/evaluation/evaluation-concepts|the evaluation concepts]]).

## What a run reads and writes

- **Run:** one execution of a run manifest, identified by a generated `RunId` (`YYYYMMDDTHHMMSSZ-xxxxxx`, UTC time plus six hex digits). Running the same manifest again, or running one prepared plan again (`run_once`), produces a new run with a new ID and a new record.
- **Run manifest** (`artifacts/run-manifests/<name>/<version>.yaml`): names what one run executes -- the `environment` by name, and the `system`, `model config`, and `test set` by `name@version` ref.
- **System** (`artifacts/registry/systems/<name>/<version>.yaml`), **model config** (`artifacts/registry/models/<name>/<version>.yaml`), and **engine** (`phased`): together these make up the **SUT** (system under test, in [[docs/evaluation/evaluation-concepts|the evaluation concepts]]). The system defines behavior only: input schemas, phases in order, each phase's prompt ref, and the minimum engine version. The model config defines which model answers, where it is served, and its request settings. The engine runs a system on one case and builds each phase's message. Changing any of the three tests a different setup.
- **Environment** (`environments/<name>.yaml`): maps where the registries, the manifests, the cases, the secrets and `runs/` live on disk.
- **Test set** (`artifacts/registry/testsets/<name>/<version>.yaml`): an ordered, versioned list of case refs. Two runs used the same cases when they reference the same test set.
- **Case** (`data/cases/<name>/<version>/bundle.json`): one test situation's fixed inputs (the ones the system names, such as `population` and `context`), checked against the schemas the system names. Cases run independently: nothing carries from one case to the next, and nobody steps in during a run.
- **Record** (`runs/<record>/`): what a run leaves on disk -- `run.yaml` plus each case's trace. Its key is the run's `RunId`; `--into <name>` optionally names its folder in `runs/` instead of defaulting to `<run id>`. The record of a repeat of an experiment is in `runs/<experiment>@<version>/<arm>/<number>/`, so its path says which repeat it is. `run.yaml` points to input artifacts by `name@version` rather than copying their contents (`cases` is listed as an index of the test set's cases so a record can be read and checked on its own).
- **Case trace:** the recorded files for one case execution (`<case>@<version>/<phase>.sent.md` and `<phase>.md` for each answered phase, or `<phase>.json` when the system names an `output_format`). A trace holds only what was saved from the **trajectory** (everything that actually happened during case execution, including token counts and server details, which no record keeps; of the timing, the record keeps how long each phase waited for its answer), and it holds no result.

## How a run goes

A run is ordered so cheap mistakes fail before slow or paid work starts, and failed setup leaves no record behind.

### 1. Before running (no record written)

```text
run manifest ──check name──▶ plan ──▶ wake model ──▶ Prepared ──▶ run id & record folder ──▶ ready to run
                   │           │           │                               │
                   └───────────┴───────────┴─────────── fails ─────────────┴──▶ exits with error (nothing written to runs/)
```

1. **Read the manifest and check the record name (`start`):** reads this machine's environment (`environments/local.yaml`), then the run manifest by ref from the environment's run manifests; the manifest must name that environment. If `--into <name>` is given, `Records.free` checks that `runs/<name>/` doesn't exist yet (`RecordTaken`), so a taken name fails before anything else is read or any model is woken.
2. **Plan (`env.plan`, in `prepare`):** `prepare` first refuses an environment other than the one the manifest names (`artifacts.Invalid`). Then it reads and validates the system (including engine version compatibility), prompts, model config, test set, and every case's `bundle.json` against the system's input schemas. No model is contacted. *(Exception: `scripted` model answers are read per case during execution, not during planning.)*
3. **Wake the model (`model.ready`, in `prepare`):** checks required API keys and wakes a live chat endpoint so cold-start failures happen before the run starts. `prepare` returns a `Prepared`: the environment, the plan, and who answers each case.
4. **Make the run's id and its record folder (`run_once`):** generates the `RunId`, and `records.new` checks that `runs/<into>/` (or `runs/<run id>/`) doesn't exist yet (`RecordTaken`), without creating the folder yet. For a repeat of an experiment, `records.repeat` checks `<arm>/<number>/` in the experiment's folder.

If any step above fails, the runner exits and writes nothing in `runs/`.

**One plan, several runs.** `runner run` goes through steps 1 to 4 and runs once (`start`, in `execution/runner/src/runner/cli.py`; `prepare` and `run_once` are in `execution/runner/src/runner/experiment.py`). A caller that repeats a run calls `prepare` once and `run_once` as many times as it needs. Each call of `run_once` starts at step 4, with a new run id and a new record, and the model is woken once for all of them. A record name given to `run_once` can be used once: a second call with the same name fails with `RecordTaken` at step 4, after the model was woken. Why the runner is split this way: [[docs/adr/0001-running-one-plan-several-times|ADR 0001]].

**An experiment.** `runner experiment <ref>` reads `evaluation/experiments/<name>/<version>.yaml` and the run manifest of each arm, checks the arms (one environment, one slot that differs at most), and fails with `RecordTaken` if `runs/<experiment>@<version>/` exists already. Then it plans every arm (step 2), wakes each arm's model once (step 3, `make_ready`), and runs the repeats with the arms taking turns, each one a `run_once` from step 4 into `runs/<experiment>@<version>/<arm>/<number>/`. The first run that fails stops the experiment, and the records made so far are kept ([[docs/evaluation/experiment-model|the experiment model]], "Who carries out the execution").

### 2. Running, and `execution` in `run.yaml`

```text
running ──┬─ every case finished ──────────▶ completed
          ├─ Ctrl-C (KeyboardInterrupt) ───▶ interrupted
          ├─ request exceeded timeout ─────▶ timed-out
          └─ any other error ──────────────▶ aborted
```

Once the record folder is chosen, `run_once` hands the plan to `run`, which creates `runs/<record>/run.yaml` with `execution.status: running` and the time it started (`execution.started`), then executes the cases one by one (`execute_case`), phase by phase. Each phase's `.sent.md` and `.md` are written as soon as that phase finishes, and `run.yaml` again with how many seconds the phase waited for its answer (`execution.phases`), so a run that stops early keeps every phase it completed and its time. When execution finishes or stops, `run.yaml` is rewritten with the final mechanical status and the time it ended (`execution.ended`):

| `status` | Meaning |
|---|---|
| `running` | Written when execution starts; replaced when the run ends. |
| `completed` | Every phase of every case finished. |
| `interrupted` | Stopped by the user (`KeyboardInterrupt`, e.g. Ctrl-C). |
| `timed-out` | A model call exceeded the model config's `timeout_seconds`. |
| `aborted` | Stopped by any other error (such as a model failure or missing scripted answer). |

`status` describes only whether execution finished, never whether the answers were good. One gap: if the process is killed outright (for example `SIGKILL` or power loss), it cannot rewrite `run.yaml`, so `status` remains `running` and the record has no `ended`.

## The capture contract: what a record holds

The capture contract is the exact set of files and fields every completed record must contain (referenced by [[docs/evaluation/experiment-guarantees|the experiment guarantees]]). It has two parts.

**1. `run.yaml`,** written from `RunRecord` (`execution/runner/src/runner/domain.py`, schema `artifacts/file-schemas/run-record.schema.json`) when execution starts, again as each phase is answered, and when it ends. Its keys are grouped by what they say, and each group has its own readers: the evaluators (in `evaluation/`), analysis (through the judgings, which copy what it needs into `judging.yaml`), people reading the records, and the runner itself, which rests some guarantees on them ([[docs/evaluation/experiment-guarantees|the experiment guarantees]]).

| Key | What it holds | Who reads it |
|---|---|---|
| `run` | The run's `RunId`: the record's key, even when its folder has another name (`--into`, or an experiment's `<arm>/<number>`). | The runner finds a record by it (`Records.get`, `env.capture`); each result file names it. |
| `manifest` | Ref of the run manifest. | People, to run it again. |
| `repeat` | For a repeat of an experiment: `experiment` (its ref), `arm` (the arm's name) and `number` (which of the arm's repeats, from 1). Left out for a run started by hand (`runner run`). | Analysis groups by arm and repeat, which each judging copies into its `judging.yaml`; people. |
| `sut` | What the run invoked, the SUT ([[docs/evaluation/evaluation-concepts\|the evaluation concepts]]): `system`, `model` (the model config), `engine`, and `environment` (the environment's name, `environments/<name>.yaml`). | The evaluator and the capture check read the phases and the answer format of `sut.system`. Two records' `sut` show which slot differs. Guarantees E4 and E6. |
| `testset`, `cases` | What it ran on: the test set's ref, and its cases in the order they ran. | The evaluator finds each case's trace and the case's own files (`bundle.json`, the answer key, the golden answer) by `cases`; so does the capture check. Guarantee E4. |
| `runner`, `python` | What ran it: the runner's and Python's versions (`name@version`). | People, when two runs of one SUT differ. Guarantee E4. |
| `digests` | What each ref named when the run was planned: the sha256 of each file, beside its ref. The `system`, its `prompts` and `schemas`, the `model` config, a scripted model's `answers` for each case, each case's `bundle.json` (`cases`), and the source of the `code` that ran the run: the engine, the runner with `execution/runner/uv.lock`, and the `artifacts` library. A YAML file's digest is of its content as `yaml.safe_load` reads it, so an edit of its `#` comments leaves it the same. The run manifest and the test set have none, since the record holds all they say. Every repeat of an arm has the same digests, since the arm is planned once. Since `runner@0.8.0`; left out of older records. | Two records' `digests` show a ref edited in place (E2), such as a prompt, which no trace keeps. Guarantee E4. |
| `execution` | What happened, mechanically: `status` (`running`, `completed`, `interrupted`, `timed-out` or `aborted`), `started` and `ended` (UTC, to the second), and `phases`: for each phase answered, in order, its `case`, its `phase` and the `seconds` it waited for its answer. | The runner checks capture only for a `completed` run (guarantee E8). Analysis counts a repeat that didn't complete as missing. A check on time reads `phases`, and the analysis tables print them. |

For example, the record of a run of `ap-streams-scripted@4` started by hand, `--into digests-smoke`, with each digest cut short:

```yaml
run: 20251126T164714Z-456102
manifest: ap-streams-scripted@4
sut: {system: je-streams@3.4, model: scripted@8, engine: phased@0.20.0, environment: local}
testset: ap-streams@1.1
cases: [ap-minimal-fy25@2, ap-changed-fy25@2, ap-multi-stream-fy25@2]
runner: runner@0.8.0
python: python@3.12.11
digests:
  system: sha256:7e58f269…
  prompts: {streams@3.3: sha256:5d873d94…}
  schemas: {je-population@3: sha256:a9cdf04d…, transaction-streams@4: sha256:330443be…}
  model: sha256:a742aa72…
  answers: {ap-minimal-fy25@2: sha256:9730d84a…, ...}
  cases: {ap-minimal-fy25@2: sha256:5b38a2c0…, ...}
  code: {phased@0.20.0: sha256:ce8027cf…, runner@0.8.0: sha256:f6f20f77…, artifacts@0.8.0: sha256:3c48afb5…}
execution:
  status: completed
  started: '2025-11-26T16:47:14Z'
  ended: '2025-11-26T16:47:14Z'
  phases:
  - {case: ap-minimal-fy25@2, phase: streams, seconds: 0.0}
  - ...
```

The keys known before the first case starts (all but `execution`) are written once and never change; only `execution` grows as the run goes. Records written before 2025-11-25, with `system`, `model`, `engine`, `environment` and `status` at the top level, no longer read as a `RunRecord`, and the checks in `evaluation/` read only the new keys.

**2. Each case's trace:** for every case in `cases` and every phase in `system`, two files under `runs/<record>/<case>@<version>/` -- `<phase>.sent.md` (the message built for that phase from the case inputs and earlier answers, sent alongside the phase's prompt) and `<phase>.md` (the model's answer; `<phase>.json` when the system names an `output_format`). Naming the folder `<case>@<version>` keeps different versions of the same case separate.

**Capture status** checks whether a record satisfies this contract. `env.capture(run_id)` locates `run.yaml` by matching `run` across every `run.yaml` below `runs/`, an experiment's included, loads the system its `sut` names, and lists every missing `.sent.md` file and every missing answer file (`.md`, or `.json` when the system names an `output_format`) in a `Capture`. Immediately after a `completed` run, `run_once` checks the record in the records it was kept in (`Records.capture`, with the phases of the plan's system), and prints `capture: complete`, or raises `CaptureIncomplete` if anything is missing (guarantee E8 in [[docs/evaluation/experiment-guarantees|the experiment guarantees]]). Capture completeness is separate from both execution status (a stopped run is expected to be incomplete) and judgeability (a complete trace may still lack data a check needs; see [[docs/evaluation/evaluation-concepts|the evaluation concepts]], "Judgeability"). Existing records read later are not automatically re-checked yet.

**Not in the contract yet.** Two runs with identical refs in `run.yaml` can still differ because of details no record captures yet:

- **Per phase:** when it started (how long it waited is kept), input/output token counts, stop reason (`finish_reason`, e.g. truncation at `max_output_tokens`), and the model identifier reported by the server.
- **Per run:** how long the model took to wake. It comes before the run (`make_ready`), and in an experiment one wake serves all the repeats of an arm, so it belongs to no one run.
- **Serving stack:** for a Pod, GPU model, driver, CUDA and vLLM versions, and server flags; for a serverless endpoint, template settings; for Ollama, model digest and Ollama version; for Claude Code, CLI version.
- **Random seed,** if one is configured and sent.

One thing is left out on purpose: the repository's Git commit with its dirty-tree state. In this prototype a version is unique by hand: whoever changes an artifact gives it a new version, so a record's refs say what ran. Since `runner@0.8.0` the digests show when that wasn't so, and nothing refuses it: refusing it is left to a production system ([[docs/backlog-production|the production backlog]]). How per-phase metadata reaches the record is still open: today `ask_model` returns only the answer string, so the model layer sees tokens, timing, and server metadata while the engine and recorder do not.
