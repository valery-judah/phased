# Artifacts, registries and references
## 1. Words

- **Artifact**: anything a run or a judging uses that we keep so we can find it again: a run manifest, a system, a prompt, a schema, a model config, a test set, a case, the engine, the runner, on the judging's side an evaluator ([[docs/evaluation/evaluators/evaluators|evaluators]]), an evaluator set and a judging manifest, and on the analysis's side an analysis manifest. A run's record is kept too, but it is named by the run's id, not by a ref ([[docs/evaluation/run-model#What a run reads and writes|the run model]]).
- **Manifest**: a small file that describes an artifact and lists what it uses. It says *what*; it does not contain the things it lists.
- **Registry**: a place that holds artifacts of one kind, one entry per name and version: `artifacts/registry/systems/`, `artifacts/registry/prompts/` and the others.
- **Reference** (ref, link): points to an artifact by name and version, such as `understanding@3.2`. A name is lowercase letters, digits, `.` and `-`, starting with a letter or digit; a version is whole numbers separated by dots, without leading zeros. `artifacts.Ref` checks both whenever a ref is made. In code a ref is of its kind: a ref type for each kind of artifact (`SystemRef`, `PromptRef`, `EvaluatorRef` and the others, in [artifacts.py](../../artifacts/artifacts.py)) says what it names and where its file is, and a ref of one kind never equals a ref of another with the same text. A file writes a ref as text, and the field it is in says its kind.
- **Digest** (hash): a short code computed from the exact content (`sha256:...`). The same content always gives the same digest; change one byte and it differs.
- **Alias** (tag): a movable name that points to a version, such as `latest`. The outside sources' *label* is another thing: an evaluator's result on a case trace, which is called a result here ([[docs/evaluation/evaluation-concepts|the evaluation concepts]]).

## 2. What exists today

| Artifact | Where | Read as | Named | Digest |
|---|---|---|---|---|
| Run manifest | `artifacts/run-manifests/<name>/<version>.yaml` | `RunManifest` | `ap-streams-scripted@4` | none: `run.yaml` holds all it names |
| Experiment | `evaluation/experiments/<name>/<version>.yaml` | `Experiment` | `ap-streams-scripted-repeat@1`, which names a run manifest for each arm | none |
| Judging manifest | `evaluation/judgings/<name>/<version>.yaml` | `JudgingManifest` (`evaluation/evals/judging.py`) | `ap-understanding-planted-faults-rules@2`, which names its records and an evaluator set | none: `judging.yaml` holds all it names |
| Analysis manifest | `evaluation/analyses/<name>/<version>.yaml` | `AnalysisManifest` (`evaluation/evals/analysis.py`) | `ap-understanding-scripted-compare-as-written@1`, which names the experiment, the judgings it reads, and its conditions | none |
| File of a person's results | `evaluation/person-results/<name>/<version>.yaml` | `PersonResults` (`evaluation/evals/alignment.py`) | `understanding-planted@1`, which names records and their cases, and evaluators by name | none |
| Environment | `environments/<name>.yaml` | `EnvironmentFile` | `local`, by name only, not versioned | none |
| System | `artifacts/registry/systems/<name>/<version>.yaml` | the engine's `System` | `je-understanding@3.3` | in `run.yaml`; in `judging.yaml` for the system of each record |
| Prompt | `artifacts/registry/prompts/<name>/<version>.md` | text | `understanding@3.2`, one registry for every system and every LLM judge (`one-matter@1.0`) | in `run.yaml` for a system's prompts; in `judging.yaml` for an LLM judge's |
| Schema of an input or of the answer | `artifacts/registry/schemas/<name>/<version>.yaml` | JSON Schema | the inputs' `je-population@5` and `audit-context@3`, and the answer's `understanding-update@4` | in `run.yaml` |
| Model config | `artifacts/registry/models/<name>/<version>.yaml` | `ModelConfig` | `scripted@17`, `sonnet-5.5-claude-code@2` | in `run.yaml`, and a scripted model's answers for each case; in `judging.yaml` for the model config an LLM judge's entry names |
| Test set | `artifacts/registry/testsets/<name>/<version>.yaml` | `TestSet` | `ap-understanding@3.2` | none: `run.yaml` holds its cases |
| LLM judge ([[docs/evaluation/evaluators/evaluators\|evaluators]]) | `artifacts/registry/evaluators/<name>/<version>.yaml` | `EvaluatorFile` (`evaluation/evals/models.py`) | `one-matter@2`, which names its prompt `one-matter@1.0` | in `judging.yaml` |
| Deterministic evaluator ([[docs/evaluation/evaluators/evaluators\|evaluators]]) | its code, in `evaluation/evals/evaluators.py`, `evaluation/evals/rules.py` or `evaluation/evals/measures.py` | an `Evaluator` | `golden@1`; a change to its checks is a new version, by hand | none of its own: in `judging.yaml`, as part of the digest of the source of `evals` |
| Evaluator set | `artifacts/registry/evaluator-sets/<name>/<version>.yaml` | `EvaluatorSet` (`evaluation/evals/judging.py`) | `understanding-meaning@3` | none: `judging.yaml` holds its entries |
| Case | `data/cases/<name>/<version>/bundle.json`, and beside it the case's references, such as `answer_key.json` and `golden/` | the engine's `Inputs`, read against the system | `ap-fictitious-vendor-fy25@10`, `ap-minimal-fy25@2` | in `run.yaml`, of `bundle.json`; in `judging.yaml`, of each of the case's files an evaluator of the set reads |
| Engine | the `phased` package, `execution/engine/` | its version | `phased@0.20.0`; a system names the oldest it runs on | in `run.yaml` and `judging.yaml`, of its source |
| Runner | `execution/runner/`, with `execution/runner/uv.lock` | its version | `runner@0.8.0`. It stayed `runner@0.1.0` while its code changed until 2025-11-25; since then a change to its code gets a new version, by hand | in `run.yaml` and `judging.yaml`, of its source with `execution/runner/uv.lock` |
| `artifacts` library | the `artifacts` package, `artifacts/` | its version | `artifacts@0.8.0`, named only in the records' `digests` | in `run.yaml` and `judging.yaml`, of its source |
| Judging and analysis code | `evaluation/` | its version | `evals@0.15.0`, named in each `judging.yaml` and `analysis.yaml`; a change to a deterministic evaluator's code gets a new version, by hand | in `judging.yaml`, of its source with `evaluation/evals/uv.lock` and `evaluation/forward/case_events.py`; none in `analysis.yaml` |
| Record of a run | `runs/<record>/`, or `runs/<experiment>@<version>/<arm>/<number>/` for a repeat of an experiment | `run.yaml` as `RunRecord`, and each case's trace | the run's id; a record name from `--into` | none of its own; its `run.yaml` keeps the digests of what the run read (`digests`) |
| Record of a judging | `runs/<experiment>@<version>/judgings/<judging>@<version>/`, or `runs/judgings/<judging>@<version>/` for records listed one by one | `judging.yaml` as `JudgingRecord`, and one result file for each run | the judging manifest's ref | none of its own; its `judging.yaml` keeps the digests of what the judging read (`digests`) |
| Record of an analysis | `runs/<experiment>@<version>/analyses/<analysis>@<version>/` | `analysis.yaml` as `AnalysisRecord`, and `result.json` as `AnalysisResult` | the analysis manifest's ref | none, and `analysis.yaml` keeps none |

What each of the three central files says:

- **A run manifest** says what one run runs: the environment by name, and the system, the model config and the test set by ref. It never holds the things it names.
- **A system** says what the pipeline does: its inputs and the schema each must match, its phases with each prompt by ref, and the oldest engine it runs on. It holds behavior only: never the model, its settings, the environment or where files are.
- **`run.yaml`** is what a run's record says it ran: the run's id, the ref of every artifact with a digest beside it, and its execution status. It copies nothing; each case's trace beside it holds what each phase sent and answered. What every record must hold is its capture contract ([[docs/evaluation/run-model#The capture contract: what a record holds|the run model]]).

The gaps of 2025-11-04 are closed: prompts are in one registry, so a ref names one text everywhere, and a record links by ref instead of copying the system and its prompts. What is still open: "a version never changes" (E2 in [[docs/evaluation/experiment-guarantees|the experiment guarantees]]) is a convention, kept by hand, and the environment is named but not versioned. Since 2025-11-26 a record keeps a digest beside each ref, so a version edited in place shows when two records are compared; nothing refuses it. Refusing it, and versioning the environment, are left to a production system ([[docs/backlog-production|the production backlog]]).

## 3. What established registries do

| Registry | Named | Never changes | Movable |
|---|---|---|---|
| Maven (Java): Maven Central, and Nexus or Artifactory in companies | `group:artifact:version`, such as `org.slf4j:slf4j-api:2.0.13` | A released version; uploading it again is rejected. Checksum files sit next to every file. | `-SNAPSHOT` versions: work in progress, overwritable, kept in a separate repository |
| npm (JavaScript) | `name@version` | A version number, even after it is deleted, is never reused | Tags such as `latest` |
| Go modules | `module@version` | A version's content; a public checksum database gives everyone the same hash | -- |
| Container images (OCI registries such as Docker Hub) | `name:tag` or `name@sha256:...` | The digest, which is the content's hash | Tags |
| Artifactory and Nexus | one repository per stage: snapshots, staging, releases | Released files | Promotion copies a tested build from staging to releases |
| MLflow prompt registry | prompt name and version number | A prompt version, once created | Aliases such as `production` |

## 4. Rules we take from them

1. **Name plus version.** Every artifact has a name and a version: `streams@3.3`, `phased@0.17.0`, `qwen3.5-4b-ollama@1`.
2. **A published version never changes, and its number is never reused.** A change is a new version. Drafts live apart and can be edited, like Maven's snapshots; publishing freezes them.
3. **Every entry has a digest, and every link carries it.** Whoever loads a linked artifact checks the digest and stops if it differs.
4. **Aliases are for people, never for records.** You may type a short name, but a record stores the exact version the alias pointed to, and its digest.
5. **Promote instead of editing.** A system moves from draft to published once it passes the cases, as Artifactory moves builds from staging to releases.

Rules 2 and 3 become guarantees only once code enforces them. Until then they are conventions.

## 5. Normalization: link instead of copy

Store each thing once and link to it, instead of copying it into every record. Two kinds of place hold the content:

- **Registries** hold what people write and name: systems, prompts, schemas, model configs, test sets, LLM judges, evaluator sets.
- **A content store** (`runs/objects/<digest>`, the way Git stores objects) would hold what is produced and has no name. A thing used twice is stored once, because its digest is its address.

A record keeps a ref for each artifact, and a digest beside it, instead of the artifact itself. A replay would resolve each ref and check its digest, and fail if an entry is missing or differs (E6).

Normalize only what is large or repeated. A case's trace is not normalized: it is what was sent and answered in this run alone, and judging it later must never depend on a file that could change.

## 6. What is built

1. **Registries for every kind a run reads,** and run manifests that name them by ref. Built 2025-11-05. The engine and the runner are named by their package versions, and the environment by name.
2. **A shared prompt registry,** `artifacts/registry/prompts/`, which every system and every LLM judge links its prompts from. Built; the LLM judges link theirs since `evals@0.7.0`.
3. **Records link instead of copying:** `run.yaml` holds refs only. Built; there is no content store, since nothing a record keeps is repeated yet.
4. **Digests beside refs.** Built 2025-11-26: `run.yaml` keeps the digest of each file its refs name and of the code that ran (`runner@0.8.0`), and `judging.yaml` the same for what a judging reads (`evals@0.15.0`) ([[docs/evaluation/run-model#The capture contract: what a record holds|the run model]]). They show an edit; nothing refuses one.
5. **A ref type for each kind,** which says where its file is, so the runner and judging find every file from its ref's type (`runner.files.Environment.path`), and a test that every ref in a file of the registry or a manifest names a file (`evaluation/evals/tests/test_refs.py`). Built 2025-11-25 ([[docs/evaluation/refactor-proposal|the refactor proposal]], "Ref types"). Since 2025-11-26 every field that holds a ref has its type, in `evaluation/` too.

## 7. Open

- Where a content store would live once there are many runs: in the repository, Git LFS or object storage. This depends on how the registries are kept, which is not decided.
- Whether to sign entries, as container registries do with signatures attached to a digest. Not needed for a prototype.
