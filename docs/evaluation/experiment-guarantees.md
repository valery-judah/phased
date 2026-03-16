# Experiment guarantees

What the runner, the registry and `runs/` promise about every run and its record: the ground an experiment, several runs compared ([[docs/evaluation/experiment-model|the experiment model]]), stands on. As everywhere here, a promise is a guarantee only once code enforces it; until then it is a convention. Diagrams of this page (the provenance graph to walk, impact and compare across the records in `runs/`, how a change climbs the refs, where each guarantee stands, and the graph in W3C PROV) are in [experiment-guarantees.html](experiment-guarantees.html); open it in a browser, and change it when this page changes.

This page used to call one run an experiment. Since [[docs/evaluation/experiment-model|the experiment model]] (2025-11-05), an experiment is several runs and the question they answer, one level above a run; its execution, its judging and its analysis were built on 2025-11-25. So here a run is a run. The words follow [[docs/evaluation/evaluation-concepts|the evaluation concepts]]: a run of a run manifest (`runner run ap-streams-scripted@4`) only executes, and its record (`runs/<record>/run.yaml`, which starts with the run's id, and each case's trace) says what ran, never whether it was right.

## Words

- **Artifact:** anything a run depends on: a system, a prompt, a test set, a case, the engine, the runner, the model config, the environment (its file, such as `environments/local.yaml`), and Python with the runner's locked libraries.
- **Ref:** an artifact's name and version, written `name@version`, such as `streams@3.3`.
- **Digest:** the sha256 of a file's content, written `sha256:` and 64 hexadecimal digits. The same content always gives the same digest, and a change of one byte gives another.
- **Provenance:** the refs of every artifact a run used, in its record, and the digest beside each.

## One property for every artifact: name@version

Every artifact is recorded the same way, as a ref. We assume a data model (later, a database) keeps three promises about versions, so the runner can rely on them:

- **Every artifact has a version**, the cases, the engine, the runner and the environment included.
- **A version never changes.** A change is a new version. The one exception is the `#` comments of a YAML file, which no model, prompt or record sees: they may be edited (decided on 2025-11-25).
- **What a version names is kept**, so it can always be fetched again by its ref.

Today the first two are conventions we follow by hand, and a test checks the third for the registry and the manifests. Since 2025-11-26 each record keeps a digest beside each ref, so a break of the second shows when two records are compared. How the data model will keep them is its own design, for later.

Because a version never changes, a ref also pins the refs inside it. `je-streams@3.4` names its prompt and its schemas by version, so recording the system pins them too, and a test set pins its cases the same way. These are rules 1 to 4 of [[docs/var/artifacts|artifacts]], applied to runs.

## What a run depends on

| Artifact | Ref |
|---|---|
| Run manifest: what to run | `ap-streams-scripted@4` (`artifacts/run-manifests/`), which names the environment, the system, the model config and the test set |
| Environment | `local`, the file `environments/local.yaml` (not versioned yet) |
| System | `je-streams@3.4` |
| Prompt, schemas | `streams@3.3`, and the schemas of its input and its answer, `je-population@3` and `transaction-streams@4`, named by the system |
| Test set | `ap-streams@1.1` |
| Case: its inputs | `ap-minimal-fy25@2`, `ap-changed-fy25@2` and `ap-multi-stream-fy25@2`, named by the test set |
| Engine | `phased@0.20.0` |
| Runner, with its locked libraries | `runner@0.8.0` |
| `artifacts` library, which the engine and the runner read files with | `artifacts@0.8.0` |
| Environment: Python | `python@3.12.11` |
| Model config | `scripted@8`, whose answers are written in advance for each case (`artifacts/registry/models/scripted/8/ap-minimal-fy25@2/`), or a live one such as `qwen3.8-27b-runpod@1`, which holds the endpoint, the model and its settings (never the key) |

The runner records all of them in the run's `run.yaml` (see "The record"), and since `runner@0.8.0` the digest of each file beside its ref, and of the code that ran: the engine, the runner and the `artifacts` library, which the engine and the runner read files with, and which the record names nowhere else. The libraries are pinned through the runner: `execution/runner/uv.lock` is one of its files, so a different lock is a different runner version. The lock also holds the engine's version, which the record pins on its own, so a new engine version alone doesn't need a new runner version.

The environment's paths do not change results while there is one registry, where a version means the same content everywhere. The model's settings do, and they are in the model config, which is recorded by its ref.

## The guarantees

| | Promise | Kept by | Today |
|---|---|---|---|
| E1 | Every artifact has a version. | the data model | assumed: every artifact above has one, by convention, except the environment, which is recorded by name only |
| E2 | A version never changes. | the data model | kept by hand: whoever changes an artifact gives it a new version (decided on 2025-11-25). Since 2025-11-26 a break shows: `run.yaml` keeps the digest of each file beside its ref, and of the code that ran (`runner@0.8.0`), and `judging.yaml` the same for what a judging reads (`evals@0.15.0`), so two records of the same refs show a content that changed. Nothing refuses it: that is left to a production system ([[docs/backlog-production\|the production backlog]]). |
| E3 | What a version names is kept. | the data model, and a test | checked since 2025-11-25 for every file of the registry and every manifest: `evaluation/evals/tests/test_refs.py` reads each as its kind and finds the file of every ref in it from the ref's type. It skips the refs of the engine, the runner and Python: the engine and the runner are kept only in git history, and nothing checks that the code of a version is there. |
| E4 | Every run's record names the ref of every artifact the run used. | the runner | enforced: it writes them all to `run.yaml`, the run manifest and the model config included, and since `runner@0.8.0` the digest beside each (`digests`). The environment is recorded by name only. |
| E5 | A record is never overwritten. | the runner | enforced: it refuses a record name that is taken (`RecordTaken`), before any model is woken, and an experiment whose folder in `runs/` is there already |
| E6 | A run made again from its record sends the same messages; with scripted answers, it also gets the same answers. | the runner and the engine | not yet; by hand, by comparing the two records' `digests` and their case traces' `.sent.md` files |
| E7 | The system under test never sees a case's expected answers. | the runner | a convention: the runner does not hand them in, but nothing stops the engine from reading files. The WS001 cases have them, as an answer key and a golden answer beside `bundle.json`; the runner hands the engine only the inputs the system names. |
| E8 | A completed run's record holds everything its capture contract asks for: `run.yaml` and, for every case, every phase's message and answer. | the runner | enforced: checked after every completed run (`env.capture`); a record that lacks anything fails the run (`CaptureIncomplete`). A run that stopped halfway is not checked. |

E1 to E4 together mean that everything a run used can be restored from its record. With E4, two runs can also be compared: the difference between their records is exactly what differed in what ran. That is what an experiment needs to tell a change from chance.

Not promised: that a live model gives the same answer twice. For a live model, E6 holds for what was sent, not for what came back.

[[docs/evaluation/guarantee-scenarios|Scenarios for the guarantees]] tries these promises against things that go wrong or change, and says which of them the design catches.

## Tests

A guarantee is a promise that code enforces, and one small test shows that the code does. A convention has no code, so it has no test: it is written down, with how it would break.

| | Test today | Later |
|---|---|---|
| E1 | none: a convention | see "How the conventions break" |
| E2 | a break shows: a prompt edited in place changes its digest in the plan, and a comment added to a YAML file changes none (`execution/runner/tests/test_files.py`); a judging keeps the digest of each reference it read (`evaluation/evals/tests/test_judging.py`) | refusing a run that would read another content under the same ref ([[docs/backlog-production\|the production backlog]]) |
| E3 | partly: for the files of the registry and the manifests, every ref in them names a file (`evaluation/evals/tests/test_refs.py`); not for the engine, the runner or Python | the Git commit of the code in every record, so a code version can be fetched again ([[docs/backlog-production\|the production backlog]]) |
| E4 | partly: the runner writes every ref it is given, and the digest of each file it read (`execution/runner/tests/test_files.py`), but nothing checks that the refs are all that ran | covered by the E6 test |
| E5 | yes: a record whose name is taken fails (`RecordTaken`, `execution/runner/tests/test_files.py`), and so does a second run of one experiment version (`execution/runner/tests/test_experiment.py`) | |
| E6 | none: not built | the first test to add |
| E7 | none: a convention | a test that the engine is handed only the inputs the system names, now that the WS001 cases have references |
| E8 | yes: a record missing a phase lists it, and one with every phase is complete (`execution/runner/tests/test_files.py`) | |

The runner also promises that if one case does not fit the schemas its system names, no case runs. That is tested in `execution/runner/tests/test_files.py` (`test_every_case_that_does_not_fit_its_system_is_listed`).

**The E6 test, for later.** Run a run manifest, then make the run again from its record's `run.yaml` alone, into a new record (`runner replay <run id>`), and compare the two records' case traces: what each phase sent and, with scripted answers, what it answered. It is the test that the manifests and refs do their job: if the record leaves out anything that changes a run (E4), the second run cannot rebuild it, and the test fails. Question it answers: is the record complete enough to make the run again?

**How the conventions break.** E6 rests on E2. If a file is edited in place, such as `artifacts/registry/prompts/streams/3.3.md`, a replay sends different text. Since 2025-11-26 every record keeps the digest beside each ref, so two records of the same refs show the edit, a prompt's included, which no trace holds ([[docs/evaluation/guarantee-scenarios|the scenarios for the guarantees]], "With the digests"). What is left: nothing compares two records by itself, and nothing refuses a run that would read a changed file. Refusing it is left to a production system ([[docs/backlog-production|the production backlog]]).

**Not tested on purpose:** a missing file, a malformed ref, an empty test set. Each already fails loudly with a Python error.

## The record

What every record must hold is its capture contract, written in one place: [[docs/evaluation/run-model#The capture contract: what a record holds|the run model]], "The capture contract". `run.yaml` holds the run's id, which repeat of an experiment it is, the refs of the SUT and of what it ran on and what ran it (E4), the digest beside each since `runner@0.8.0`, and what happened as it went (`execution`), never a file's content. From a run of `ap-streams-scripted@4`, with `--into digests-smoke`, with each digest cut short:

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

## As a graph

The record is a graph, called a provenance graph (or lineage graph). Each node has an identity: the run (its id), every artifact it used (its ref), and what it produced. An edge says how two nodes are related:

- **Used:** the run used an artifact.
- **Names:** an artifact pins another by its ref, such as a system naming its prompts.
- **Produced:** the run produced its record: `run.yaml` and each case's trace.

![Provenance graph of a run of ap-streams-scripted@4](provenance-graph.svg)

The graph of the record above. The run manifest also names the environment, the system, the model config and the test set; `run.yaml` records them again, so each is drawn once. A dot marks each artifact whose digest `run.yaml` keeps; the run manifest and the test set have none, since `run.yaml` holds all they say, and neither do the environment and Python. To walk the graph (restore, impact) and to compare the records in `runs/`, open [experiment-guarantees.html](experiment-guarantees.html#graph-s).

Seen as a graph, the record answers three questions:

- **Restore:** walk down from a run to everything it used (E1 to E4).
- **Impact:** walk up from an artifact to every run that used it, such as every run that used `streams@3.3`.
- **Compare:** the graphs of two runs differ exactly where what they ran differed.

## Related approaches

Others record provenance the same way:

| Field | Examples | What matches ours |
|---|---|---|
| Provenance standard | W3C PROV | Our artifacts are its entities, a run is an activity and the runner is an agent. Our "used" and "produced" are its `used` and `wasGeneratedBy`. |
| Build provenance | SLSA, in-toto | One record per build: who built it, what was asked for, and every input pinned. Our system and test set are what was asked for, the prompts, cases and engine are the pinned inputs, and the runner is the builder. |
| Reproducible builds | Nix, Bazel | Every output depends only on its pinned inputs. Nix computes each package's ID from all of its inputs, so a change anywhere below changes the ID at the top. |
| ML lineage | ML Metadata (TFX), W&B Artifacts, DVC, MLflow, OpenLineage | Versioned datasets, models and runs, linked in a lineage graph that can be queried. |
| LLM evaluation | Inspect AI, lm-evaluation-harness, LangSmith | Each eval run is tied to the version of its task or dataset and to its model, so results from different versions are not mixed. |
| Lockfiles | `uv.lock`, `package-lock.json` | `run.yaml` is a lockfile for one run. |

The closest relative is SLSA's build provenance, and the formal model is W3C PROV. It is not GitOps: GitOps keeps a desired state in Git and makes a running system match it, which is about deploying; this is about recording what ran.

The main difference: all of these pin by a digest of the content, so a version cannot change (E2) by construction. We pin by a version people set and promise not to change, and since 2025-11-26 keep the digest beside it, so a break shows. A pin by digest also refuses the break; that part is left to the data model, and once a version is a digest, it works the way Nix and Git do.
