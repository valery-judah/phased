# Scenarios for the guarantees

This page takes the guarantees of runs (E, [[docs/evaluation/experiment-guarantees|the experiment guarantees]]), of judging (J, [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]) and of analysis (N, [[docs/evaluation/analysis-model|the analysis model]]), and tries them against scenarios of things that go wrong or change. For each scenario it says whether the way artifacts are named, versioned and read catches it. Checked on 2025-11-26 in three ways: by running the scenario in a copy of the repository with a scripted model, so no model was called; by reading git history and the records in `runs/`; or by reading the code. The last column of each table says which. The scenarios below were checked with `runner@0.7.0` and `evals@0.14.0`; the same day, the digests of the first proposal in "What would close the gaps" were built, and "With the digests" says what they change.

## What an experiment needs

An experiment compares runs and says whether a difference comes from the one change between its arms or from chance. Later, its records are judged again by new evaluators. For that, seven things must hold:

| What must hold | Guarantees |
|---|---|
| One ref names one content, for good. | E2, J1 |
| The record names everything that can change what is sent, what comes back, or how it is judged. | E4, J2 |
| What a ref names can be fetched again. | E3 |
| A record or a result is only added, and never changed. | E5, J3, J4 |
| Nothing is dropped without saying so. | E8, J6, N3 |
| The SUT never sees a case's references, and an LLM judge never sees the arm. | E7, J8 |
| The arms differ in one slot and are judged by the same evaluators. | `check_arms`, N7 |

## What the design gives

| Mechanism | Where | What it catches |
|---|---|---|
| A ref type for each kind of artifact, and one path for each ref | `execution/artifacts/artifacts.py`, `Environment.path` | a ref of the wrong kind; a ref that names no file (E3, `evaluation/evals/tests/test_refs.py`) |
| A file says the ref it is read by | `_named` in `execution/runner/src/runner/files.py` | a YAML file copied to a new version with its old `id` or `version` inside. Systems, test sets, model configs, manifests, evaluator sets and LLM judges have it. Prompts, case files and scripted answers have no ref inside. |
| The plan comes before any model | `Environment.plan`; `plan` in `evaluation/evals/judging.py` | every file read and checked, every case against its system, every evaluator against every record, before any model wakes |
| One plan for every repeat of an arm | `run_experiment` | every repeat of an arm is sent the same prompts and cases, even if a file changes during the experiment. Scripted answers are read again for each run. |
| The record names its refs, and the trace keeps what was sent and answered | `RunRecord`, `RecordFolder` | E4, for the artifacts in the repository |
| A record, and an experiment's records, are never written over | `Records.new`, `Records.experiment` | E5 |
| A completed run's record is checked against its capture contract | `run_once` | E8 |
| The arms of an experiment differ in one slot | `check_arms` | two slots changed at once; two arms that run the same refs |
| A judging reads only completed records of its environment, and is written once | `read_record`, `earlier_judging`, `incomplete` in `evaluation/evals/judging.py` | J4, J5, J6 |

All of these work on refs. None looks at what a file holds, so the promise that one ref names one content (E2) is kept by hand.

## The scenarios

### Mistakes made through the tools

| Scenario | Needs | What happens | Checked by |
|---|---|---|---|
| A record name, or one version of an experiment, used twice | E5 | Refused before any model wakes: `experiment ap-streams-scripted-repeat@1 has records already (...); give the experiment a new version` | running it in the copy |
| A system copied to `3.5.yaml` with `version: "3.4"` left inside | E2 | Refused before any model wakes: `system je-streams@3.5 (...) says it is je-streams@3.4` | running it in the copy |
| Two arms that differ in two slots, or run the same refs | one slot | Refused before any model wakes | `execution/runner/tests/test_experiment.py` |
| A new case version with no scripted answers for it | E8 | The run aborts at the case's first phase (`no scripted answer`), and its record says `aborted` | the code: `scripted_answers` and `scripted` |
| A completed run that lacks a phase's file | E8 | The run fails (`CaptureIncomplete`) | `execution/runner/tests/test_files.py` |
| A run that stopped halfway, or ran in another environment, named in a judging | J5 | The judging refuses to start, and names the record | the code: `read_record` |

All six are caught, five of them before any model wakes.

### A content changed while its ref stayed

The copy ran `ap-streams-scripted@4` once as it is, then once after each edit below, and compared the two records: `run.yaml` without its run id and times, then every trace file byte for byte.

| Scenario | Needs | What happens | Checked by |
|---|---|---|---|
| A prompt edited in place (one line added to `streams@3.3`) | E2 | `run.yaml` the same, and every trace file the same. The prompt is sent as the system prompt, and `.sent.md` holds only the message after it. With a live model only the answers would differ, and nothing would say why. | running it in the copy |
| The environment's `prompts` pointed at another folder | E2, E4 | The same as above: the record names the environment by name only. | the code |
| A case's `bundle.json` edited in place | E2 | `run.yaml` the same; that case's `.sent.md` differs | running it in the copy |
| A case script changed and run again | E2 | It writes over the version it names: `case = "ap-fictitious-vendor-fy25/10"` in `evaluation/forward/case_from_scenario.py`, or the folder of the `events.yaml` given to `evaluation/forward/case_from_events.py`. Today each script rebuilds the latest version of its cases, and the golden answer, to the same bytes, checked on 2025-11-27: version 2 of each case built from events, and `ap-fictitious-vendor-fy25@10`. An earlier version isn't rebuilt to the same bytes: version 1 of each case built from events was written before the view `preparers` was named `posting_users`, and `evaluation/forward/case_from_events.py` now writes `posting_users`; `evaluation/forward/case_from_scenario.py` no longer builds versions 1 to 9. The only guard is reading the diff, as `AGENTS.md` asks. | running every script in the copy |
| A scripted answer edited in place | E2 | `run.yaml` the same; that answer file differs | running it in the copy |
| The engine's code edited, its version kept | E2 | `run.yaml` the same; every `.sent.md` differs (one blank line added before a closing tag). A change that alters no message, such as how an answer is checked, shows nowhere. | running it in the copy |
| The code of the runner, of judging or of the `artifacts` library edited, its version kept | E2, J1 | Shows nowhere. The record doesn't name `artifacts`: only its line in `execution/runner/uv.lock` does, and that line changes only with its version. | git history, below |
| A golden answer edited in place between two judgings | E2, J2 | One row of `golden.json` changed (`SP1` under `PS1` in place of `PS3`). `golden@1` went from PASS to FAIL on all six records of `ap-understanding-scripted-compare@1`, and both `judging.yaml` files name the same case, the same evaluator set and `evals@0.14.0`. A judging reads the system's file when it judges, so an edit there works the same way. | running it in the copy |

None of these is caught. Three show in the trace, which only a person comparing traces sees until the E6 test is built. The others show nowhere.

Git history shows how often the promise broke while it was kept by hand. Before it was decided, on 2025-11-25: commit 674c93e reformatted all 23 prompts in place on 2025-11-24, the engine's code changed in five commits while its version stayed `phased@0.17.0`, and the runner stayed `runner@0.1.0` through weeks of changes. Since 2025-11-25, no registry file, manifest or case file has changed in a commit under the same version (each version of each file compared as `yaml.safe_load` reads it, or byte for byte). In the working tree on 2025-11-26, the runner's code and lock had changed while it was still `runner@0.6.1`; it is `runner@0.7.0` since. The commits are checkpoints, so an edit made and undone between two of them doesn't show: this is the least the promise broke.

### Outside the repository

| Scenario | Needs | What happens | Checked by |
|---|---|---|---|
| The model behind a live model config changes: its weights, its server, its endpoint's settings | E4 | Not in the record. The CUDA graphs switched on for the endpoint of `qwen3.8-27b-runpod@2` on 2025-11-05 are one example ([[docs/evaluation/experiment-model\|the experiment model]], "The same plan is only as same as its record"). The arms take turns, so a change during an experiment falls on every arm alike. | the code |
| Claude Code updated between two runs (version 2.1.332 on 2025-11-26) | E4 | Not in the record. | the code |

Both are in [[docs/evaluation/run-model|the run model]] under "Not in the contract yet".

### After the run

| Scenario | Needs | What happens | Checked by |
|---|---|---|---|
| A record changed after its run ended | E5 | Judging reads what is there, and nothing checks it. It happened once on purpose: the three records of `ap-understanding-sonnet-repeat@1` were moved and their `run.yaml` rewritten into the new layout on 2025-11-25, as a comment in each says. | the records |
| A version that a record names is removed | E3 | [[docs/protocols/remove-a-version\|Remove a version]] moves the records with it, by hand. No test reads `runs/`. Today every ref in the 45 `run.yaml` and `judging.yaml` files there names a file. | a script over `runs/` |
| An old run made again | E3 | The registry and the cases are in the repository. The code is only in git history, and some versions that records name were never committed: `runner@0.4.0` and `runner@0.5.0` (3 of the 24 records), and `evals@0.7.0`, `0.8.0`, `0.10.0`, `0.11.0`, `0.12.0` and `0.13.0` (19 of the 21 judgings). Until they are committed, `phased@0.20.0` and `runner@0.7.0` join them. These runs and judgings can't be made again with the code that made them. | git history |

### Isolation

| Scenario | Needs | What happens | Checked by |
|---|---|---|---|
| The SUT reads a case's answer key or golden answer | E7 | The engine reads no file: `execution/engine/phased.py` gets the inputs from the runner, which reads only `bundle.json`. A Claude Code call runs with `--tools ""` in an empty temporary folder. Kept by how the code is built, with no test. | the code |

Not checked: whether a `claude -p` call reads the user's own settings, such as `~/.claude/CLAUDE.md`. If it does, they are part of what the model sees, and no record names them.

## What the scenarios show

- Every mistake made through the runner or the judging command is caught, most of them before any model wakes. The ref types, the ref inside each YAML file, the plan, the record's refs and the folders that are never written over do this.
- Every scenario that is missed is either a content that changed under the same ref, or something the record doesn't name. The design answers the first with E2, kept by hand, and the second with E4, which covers only what is in the repository.
- The trace shows some of these changes (a case, a scripted answer, an engine change that alters a message), and only to a person who compares traces. A prompt edited in place shows nowhere, even in the trace.
- Making an old run again works for the registry and the cases, and fails for code versions that were never committed.

## With the digests

Since `runner@0.8.0`, `evals@0.15.0` and `artifacts@0.8.0` (2025-11-26), `run.yaml` keeps the digest of each file its refs name, beside the ref, and of the code that ran: the system, its prompts and schemas, the model config, a scripted model's answers for each case, each case's `bundle.json`, and the source of the engine, the runner with `execution/runner/uv.lock`, and the `artifacts` library ([[docs/evaluation/run-model|the run model]], "The capture contract"). `judging.yaml` keeps the same for what a judging reads: each LLM judge's file, prompt and model config, each record's system, each case's references, and the code that judged. A YAML file's digest is of its content as `yaml.safe_load` reads it, so an edit of its `#` comments, which the project allows, changes nothing.

The scenarios of "A content changed while its ref stayed" were run again in a copy of the repository, with the scripted model, and each record compared with one made before the edit:

| Scenario | Before the digests | With the digests |
|---|---|---|
| Nothing changed | the same | the same |
| A `#` comment added to the system's file | the same | the same |
| A prompt edited in place | shows nowhere | `digests.prompts.streams@3.3` differs |
| A case's `bundle.json` edited in place | the trace only | `digests.cases.ap-minimal-fy25@2` differs, and the trace |
| A scripted answer edited in place | the trace only | `digests.answers.ap-minimal-fy25@2` differs, and the trace |
| A schema edited in place | shows nowhere | `digests.schemas.transaction-streams@4` differs |
| The engine's code edited, its version kept | the trace only, if a message changes | `digests.code.phased@0.20.0` differs |
| The runner's code edited, its version kept | shows nowhere | `digests.code.runner@0.8.0` differs |
| The `artifacts` library's code edited, its version kept | shows nowhere | `digests.code.artifacts@0.8.0` differs |
| A golden answer edited in place between two judgings | shows nowhere in `judging.yaml` | `digests.references.ap-fictitious-vendor-fy25@10.golden/golden.json` differs, with every ref the same |

Two runs of the same files give the same digests in the repository and in its copy, so a digest doesn't depend on where the repository is on the disk. Every record and judging made before these versions still reads, without digests.

What the digests don't do: they show a change only to someone who compares two records, since no command compares them yet; nothing refuses a run that reads a changed file; they don't bring back the content that was there; and what the record doesn't name (the live model's serving, the Claude Code version) is still not in it.

## What would close the gaps

Cheapest first. The first is built; the others are proposals.

1. **A digest beside each ref.** Built on 2025-11-26: see "With the digests". A digest shows that a content changed; it doesn't bring the old content back, and nothing refuses the change.
2. **A code version is committed before a record names it,** or the runner refuses to run while `execution/engine/`, `execution/runner/` or `execution/artifacts/` has changes that aren't committed. E3 then holds for the code. This reverses "with nothing committed to Git first" ([[docs/evaluation/experiment-model|the experiment model]], "Decided on 2025-11-25").
3. **A case script refuses to write over a version whose bytes would change.** One condition in each script.
4. **The digest of each trace file, written to `run.yaml` when the run ends.** A record changed later then shows, and judging can refuse it.
5. **The serving stack in the record:** the Claude Code version and the model id the server reports, as [[docs/evaluation/experiment-model|the experiment model]] plans in "Not built, and in what order", step 1.

## Guarantees the scenarios ask for

None of these is in a table of guarantees yet:

- **A record never changes after its run ends.** E5 stops the runner from writing over a record, and nothing stops anything else.
- **A judging names the content of what it read,** the references and the system's file included. Kept since `evals@0.15.0` (`digests` in `judging.yaml`), and not yet written into J2.
- **The code a record names can be fetched again:** E3 for the engine, the runner and judging. Today only git keeps it, and not every version.
