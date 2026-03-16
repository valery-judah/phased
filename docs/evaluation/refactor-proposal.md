# Proposal: ref types, protocols, and the problems the analysis found

## What this page is

[[docs/var/analysis|The analysis]] found five problems in how the artifacts, manifests and records fit the project's goals. It was written before `evals@0.7.0` and before the removals of 2025-11-25, so some of its problems are fixed. This page says where each one stands, proposes a fix for each that is still open, and adds protocols: one page for each kind of evaluation work, with its steps. The protocols, in `docs/protocols/`, and the ref types, with the two checks of "One file for each ref", were built on 2025-11-25, the day it was written. The rest is not built. The order to build it, and the decisions taken, are at the end.

## Where each problem stands

| Problem in the analysis | Today | Proposed |
|---|---|---|
| One change needs a chain of new versions ("version-cascade ceremony") | open: one prompt change needs a new prompt, system, run manifest and experiment, and a judging manifest for each evaluator set, each written by hand | protocols that list the chain, built; later, perhaps a command that writes one link ("The chain of new versions") |
| The deployment maps only some of the registries | mostly fixed in `evals@0.7.0`: the environment's file, now `environments/local.yaml`, names the LLM judges and the evaluator sets, and judging reads its environment through the runner's. Left: judging reads `run.yaml` and an experiment's file as plain dictionaries, and keeps its own path to the experiments | built: judging reads both as the runner's types ("Judging reads the runner's types") |
| A ref has no kind | partly fixed: the experiment and the run manifest that shared `ap-understanding-planted-faults@1` were removed. Left: code knows a ref's kind only from its field, and builds each file's path by hand; nothing checks that a ref names one file | built: a ref type for each kind of artifact, and two checks ("Ref types") |
| A deterministic evaluator's version moves by hand, and nothing checks it | open | judging a completed judging again, with no model call, and comparing ("When an evaluator's code changes") |
| The records lack each call's details, E6 has no check, and E3 is broken | E3 is fixed: its test reads every file of the registry and every manifest, and every ref in them names a file. The other two are open | "What the records don't keep yet" |

## Ref types

### What goes wrong today

A ref ([artifacts.py](../../execution/artifacts/artifacts.py), `Ref`) is a name and a version, of no kind.

- **In code, the kind comes from the field:** `system: Ref` in a run manifest holds a system because the field is named so. Nothing stops code from passing a prompt's ref where a system's is wanted. Each place that opens a file builds its path by hand from a registry's name and an ending: the runner's `_registry_file`, and judging's `read_file`, `find_evaluator`, `read_record`, `experiment_records` and `Record.traces`.
- **In prose and in the extension, nothing gives the kind:** [refs.js](../../vscode-refs/refs.js) takes the first of twelve places where a file exists. A name may be used by two kinds: `streams` and `understanding` are prompts and deterministic evaluators, and `one-matter` is an evaluator and its prompt. They stay apart only because their versions differ, by habit: a prompt's version has two parts and an evaluator's one. A prompt `streams@1` would take the place of the deterministic evaluator in every link, and nothing would say so.
- **Judging finds out while it plans whether an evaluator is code or a file,** and refuses one that is both.

### One type for each kind

Each kind of artifact gets its own ref type, in `execution/artifacts/`: a `Ref` that also says what it names and where its file is. A file still writes `je-understanding@3.3`, and the field says the kind, as it does today.

| Type | Names | Its file |
|---|---|---|
| `SystemRef` | a system | the environment's `systems`: `<name>/<version>.yaml` |
| `PromptRef` | a prompt, of a phase or of an LLM judge | `prompts`: `.md` |
| `SchemaRef` | a schema of an input or of the output | `schemas`: `.yaml` |
| `ModelRef` | a model config | `models`: `.yaml` |
| `TestSetRef` | a test set | `testsets`: `.yaml` |
| `CaseRef` | a case | `cases`: the folder `<name>/<version>/` |
| `EvaluatorRef` | an evaluator: an LLM judge, or a deterministic evaluator in code | `evaluators`: `.yaml`, or its definition in `evaluation/` |
| `EvaluatorSetRef` | an evaluator set | `evaluator_sets`: `.yaml` |
| `RunManifestRef` | a run manifest | `artifacts/run-manifests/`: `.yaml` |
| `ExperimentRef` | an experiment | `evaluation/experiments/`: `.yaml` |
| `JudgingRef` | a judging manifest | `evaluation/judgings/`: `.yaml` |
| `AnalysisRef` | an analysis manifest, added with analysis | `evaluation/analyses/`: `.yaml` |
| `PackageRef` | a package, or Python | none: `phased@0.17.0`, `runner@0.5.0`, `evals@0.7.0`, `python@3.12.11` |

Since 2025-11-27 the environment's file says where the manifests are too (`environments/local.yaml`, `manifests`): the runner reads this machine's environment first, then a manifest from its folders, and refuses a run manifest that names another environment.

What changes:

- **Every field that holds a ref gets its type:** `RunManifest.system: SystemRef`, `Phase.prompt: PromptRef`, `EvaluatorFile.prompt: PromptRef`, `SetEntry.evaluator: EvaluatorRef`, `Experiment.arms: dict[Name, RunManifestRef]`, and the fields of `run.yaml` and `judging.yaml`. Pyright then refuses a prompt's ref where a system's is wanted.
- **One function finds a ref's file:** `env.path(ref)`, from the ref's type, in place of each path built by hand. Reading a file and checking that its `id` and `version` are the ref's, done twice today (judging's `read_file` and the runner's `_named`), is done once.
- **A ref of one kind never equals a ref of another,** even with the same text.
- **The JSON Schemas in `artifacts/file-schemas/` say what each field names,** such as "a prompt: artifacts/registry/prompts/<name>/<version>.md", so the editor's hover says it too.

**Built on 2025-11-25,** as `artifacts@0.6.0`, `phased@0.18.0`, `runner@0.6.0` and `evals@0.8.0`. The types are in [artifacts.py](../../execution/artifacts/artifacts.py), each with the name of the folder its environment gives it and its file's ending (`FileRef.within`). The runner finds a ref's file with `Environment.path`, and reads a file that must say it is its ref with `files.read_file`; judging's environment has a `path` of its own, for the folders a test gives apart. The checks in `evaluation/` (`streams.py`, `understanding.py`, `golden.py`) find the cases and the output schemas the same way.

**Finished on 2025-11-26,** as `artifacts@0.7.0` and `phased@0.19.0`, in `evals@0.13.0`. In `evaluation/`, the refs that were kept as text have their types: a trace's output schema and an evaluator's output schemas are `SchemaRef`s, and the results of a judging are kept by `CaseRef` and `EvaluatorRef` (`RunResult.cases`, `CaseResult.judges`, `JudgingRecord.gives`, and in an analysis `KeptComparison.cases`). The files write the same text. Judging now refuses a record whose system names no output schema, which no evaluator could read before either. `evaluation/forward/check_bundles.py` reads the schema an input names as a `SchemaRef`. A plain `Ref` holds no field: it is for code that takes a ref of any kind, such as the runner's check that a file says it is its ref.

### One file for each ref

The types fix the code, and prose still writes a bare `streams@1`. So a check makes sure a name and a version name one file: `node vscode-refs/check.js` also lists every ref that names two files, in two places or in a place and a deterministic evaluator. A prompt `streams@1` is then found the day it is written, and the habit of two-part versions for prompts has a check behind it.

The same types give E3 its check ([[docs/evaluation/experiment-guarantees|the experiment guarantees]]): a test reads every file in `artifacts/registry/`, `artifacts/run-manifests/`, `evaluation/experiments/`, `evaluation/judgings/` and, since analysis was built, `evaluation/analyses/` as its kind, and checks that every ref in it names a file. It is exact where the extension guesses, since each ref's type says where its file is. It reads only what `yaml.safe_load` reads, so a removed version named as history in a `#` comment isn't counted.

Both were built on 2025-11-25. `node vscode-refs/check.js` lists no ref that names two files. `evaluation/evals/tests/test_refs.py` passes, and also checks that each ref type finds the files of its own kind.

### Put aside: the kind in the text

A ref could carry its kind in its text, as `prompt:understanding@3.2`. Every file and every page would change, and in a file the field already gives the kind. Prose is the one place with no field, and the check covers it.

## The chain of new versions

### The chain today

To try one change of the understanding prompt against the current prompt, on Sonnet, judged by all three evaluator sets:

| Link | New file | What it changes |
|---|---|---|
| The prompt | `artifacts/registry/prompts/understanding/3.3.md` | the change |
| The system | `artifacts/registry/systems/je-understanding/3.4.yaml` | its phase names `understanding@3.3` |
| The run manifest | `artifacts/run-manifests/ap-understanding-sonnet-claude-code/12.yaml` | `system: je-understanding@3.4` |
| The experiment | `evaluation/experiments/ap-understanding-sonnet-compare/1.yaml` | the arms `baseline` (`@11`) and `candidate` (`@12`), 3 repeats each |
| The judgings | `evaluation/judgings/ap-understanding-sonnet-compare-checks/1.yaml`, `-rules/1.yaml` and `-meaning/1.yaml` | one for each evaluator set |

That is seven files for one change, each with its name, version and comments. If the change alters the golden answer, there are three more: the golden answer is a file of the case's version, so the case gets a new version, the test set a new version that names it, and the baseline arm a run manifest on the new test set, so that the arms still differ in the system only ([[docs/protocols/change-a-system|Change a system]], step 3). The prompt is the change. Each of the others pins one ref, by the rule that every change replaces one ref ([[docs/evaluation/experiment-model|the experiment model]], "Every change replaces one ref"). The files are short; the work is in knowing the chain, choosing each name and version, and getting each link right.

### What stays

Three decisions of 2025-11-25 keep the chain as it is:

- **Each arm is a run manifest that exists as a file,** so a record's `manifest:` names a file anyone can read ([[docs/evaluation/experiment-model|the experiment model]], "Decided on 2025-11-25").
- **A judging judges by one evaluator set,** and its results are grouped by that set.
- **A judging manifest version is judged once,** so a set added later is a judging of its own, with no new run and no model call for the sets already judged.

### Proposal

- **First, a protocol lists the chain** ("Protocols", below): each link, its file, the name and version to give it, and the check after it. The steps are written once, and whoever makes the change, a person or an agent, follows them.
- **Later, if the steps turn out mechanical, a command writes one link:** `runner next je-understanding@3.3 --with understanding@3.3` writes `je-understanding@3.4`, the same file with that one ref replaced and a first comment that says so ("3.4 is 3.3 with understanding@3.3"). The new version is one more than the highest version of the name among its files, the records and the removed versions the history names, so a removed version's number isn't used again. A page that names a version as a plan, such as `understanding@3.3` in the backlog, doesn't count. Each link then changes one ref, by construction.

### Put aside

- **Arms written in the experiment,** such as `candidate: {from: ap-understanding-sonnet-claude-code@11, system: je-understanding@3.4}`. It saves the run manifest, and it was decided against on 2025-11-25: the record's `manifest:` would name a file that didn't run as written.
- **The judgings named in the experiment,** such as `judged_by: [understanding-checks@1, understanding-rules@1]`, and judged by `judging.py <experiment>` into one folder for each set. It saves the judging manifests and still fixes them before the runs. It also makes two ways to say what a judging judges, and a set added later still needs a judging manifest. It would pay only if the judging manifests turn out to be most of the work.

## Protocols

### What a protocol is

A protocol is the fixed steps of one kind of evaluation work, written once so the work is done the same way each time, as a laboratory writes down how an experiment is carried out. A runbook in `docs/runbooks/` says how to operate a machine: a Pod, the gateway. A protocol says how to do one piece of the evaluation's work with this repository's files and commands. Each one is for a person and an agent alike: `AGENTS.md` lists them, and says to follow the protocol whenever its work is asked for.

### Where they are, and what each page holds

One page each, in `docs/protocols/`. Each page holds, in this order:

- **When:** the work it is for, and the protocols it calls on.
- **What it costs:** no model call, or how many calls to which model config. A call on the Claude subscription or a rented GPU waits for the user's yes, given with the count.
- **Steps:** each step one file written or one command run, with the names and versions to give, from the repository as it is.
- **Checks:** what shows each step worked, such as `capture: complete`, a PASS where a PASS is expected, or a check that lists nothing.
- **Done:** what is true at the end.
- **Written down:** where the outcome goes, such as the history section of the page about it, or the backlog.

A protocol changes with the code, as `vscode-refs/refs.js` does: a step that names a command or a folder changes when they do.

### The first protocols

Written on 2025-11-25, and listed in `AGENTS.md` and [[docs/README|the docs index]]:

| Protocol | Its work |
|---|---|
| [[docs/protocols/change-a-system\|Change a system]] | a new prompt, system and run manifest, an experiment that compares them with the current versions, and its judgings |
| [[docs/protocols/run-an-experiment\|Run an experiment]] | write its arms and the experiment, say what it costs, run it, check its records |
| [[docs/protocols/judge-records\|Judge records]] | write a judging manifest for an experiment's records or for records listed one by one, check it before any model call, judge, read the results |
| [[docs/protocols/new-llm-judge-version\|Make a new version of an LLM judge]] | a new prompt, LLM judge file and evaluator set version, a check with no model call, then a judging of the planted faults and of the kept records |
| [[docs/protocols/new-deterministic-evaluator-version\|Make a new version of a deterministic evaluator]] | change its code, give it a new ref and its set a new version, judge the kept records again, and compare with the old results |
| [[docs/protocols/check-an-evaluator\|Check an evaluator]] | plant faults in a scripted answer, make its record with `--into`, judge it, see that each planted fault fails on the evaluator it was planted for, and read why each other result isn't a PASS |
| [[docs/protocols/remove-a-version\|Remove a version]] | move its files to the Trash, keep its number unused, judge again what depended on it, and write the history |

### An example: a new version of an LLM judge

The steps of "Make a new version of an LLM judge", for a new prompt of `one-matter@2`, as the repository is today:

1. Write `artifacts/registry/prompts/one-matter/1.1.md`, the new prompt. A prompt's version has two parts.
2. Write `artifacts/registry/evaluators/one-matter/3.yaml`: `one-matter@2` with `prompt: one-matter@1.1`, and a comment that says so.
3. Write `artifacts/registry/evaluator-sets/understanding-meaning/5.yaml`: `understanding-meaning@3` with `one-matter@3` in place of `one-matter@2`.
4. Write `evaluation/judgings/ap-understanding-planted-faults-meaning/4.yaml`, which lists the record `ap-understanding-planted-faults` and names `understanding-meaning@5`. Its version is 4, since version 3 is the judging by `understanding-meaning@4`, and versions 1 and 2 were removed and their numbers aren't used again.
5. Check it with no model call (see "Checking before any model call"): 1 record × 1 case × 3 LLM judges × 3 repeats is 9 calls to `sonnet-5.5-claude-code@2`.
6. With the user's yes, judge it: `task eval:judge -- ap-understanding-planted-faults-meaning@4`, from `evaluation/evals/`. Each planted fault should fail on its evaluator (`artifacts/registry/models/scripted/17.yaml` says which).
7. With the user's yes, judge the Sonnet records with `understanding-meaning@5` the same way (3 records, so 27 calls), and set the results of `one-matter@3` beside those of `one-matter@2` on the same records.
8. Write down what changed in the results, and why, in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]].

The page as written differs in two steps. With no `--plan`, the check with no model call is the E3 test and the count, and `judging.py` runs only after the user's yes, since it judges as soon as nothing is wrong. And since `one-matter@2` has results on the records of `ap-understanding-haiku-compare@1` only, and none on the planted faults or the Sonnet records, the set lists both versions, so that one judging gives both results on each trace: 12 calls on the planted faults and 36 on the Sonnet records.

### Checking before any model call

Each protocol checks a run or a judging before it spends anything. Judging already reads and checks everything before any model is woken (J5), and the runner does the same for a run (`env.plan`). A flag that stops there, `judging.py --plan`, and the same for `runner run` and `runner experiment`, would print what would run and the model calls it would make, by model config. Until it is built, a protocol counts the calls by hand: records × cases × LLM judges × repeat for a judging, and arms × repeats × cases × phases for an experiment.

## Judging reads the runner's types

[judging.py](../../evaluation/evals/judging.py) reads a record's `run.yaml` and an experiment's file with `yaml.safe_load`, and takes keys from the dictionaries; it also keeps its own path to the experiments (`EXPERIMENTS`). The runner has both as types, `RunRecord` and `Experiment`, read with `artifacts.read`. Judging would read both with them, so a record that isn't one fails where it is read, with every problem listed, and the experiments' folder comes from the ref types, in one place.

Built on 2025-11-25: judging reads each record with `runner.files.read_record` and each experiment with `files.read_experiment`, its own `RepeatOf` is the runner's `Repeat`, and a judging manifest is found from its ref's type.

## When an evaluator's code changes

A deterministic evaluator's ref, such as `numbers@1`, moves by hand when its checks change. Its checks run code shared with other evaluators (`understanding.py`, `golden.py`), so a change there can change an evaluator's results with no new ref, and nothing would show it. `judging.yaml` records the version of `evals`, which moves by hand too.

- **Judging again gives the same results.** `judging.py --again <judging>` judges a completed judging's records again, in memory, with today's code, writes nothing, and lists every result that differs from its result files, with the evaluator's ref. A difference means an evaluator's code changed under its ref: a mistake to undo, or a change that needs a new version of the evaluator. With no judging named, it does this for every completed judging in `runs/` that has no LLM judge. It needs no model call, so it can be part of the validation of a change to `evaluation/`. It is E6 for judgings: a judging made again from its record gives the same results.
- **For an LLM judge, the messages.** An LLM judge's answers vary, and asking it again costs calls. What can be checked is what it is sent: code (`models.py`) builds the message from the trace, the evaluator's file and its prompt. If each judging kept the message it sent each LLM judge, once for each trace, `--again` would build the messages again and compare them, with no model call. A change to how every LLM judge is shown a trace would then show too.

## What the records don't keep yet

- **The details of each call.** A model call returns only its text: `AskModel` returns `str`. As planned ([[docs/evaluation/experiment-model|the experiment model]], "Not built, and in what order", step 1), it would return the text with the model id the server reports, the tokens and the stop reason, and `run.yaml` would keep them for each phase; then the versions of the serving stack (vLLM, Ollama, the Claude Code CLI). An LLM judge's result would keep each repeat's stop reason and tokens the same way. Without them, an answer cut off at its token limit, or a model updated behind its name, looks like the model's own spread.
- **The E6 check.** `runner replay <run id>` makes a run again from its `run.yaml` alone, into a new record, and compares the two records' case traces: what each phase sent and, with a scripted model, what it answered. A test does this for `ap-streams-scripted@4`. It shows that a record names everything that changes a run (E4), and that no version it names was edited in place (E2), for the runs it replays.

## The order to build

Each step only when the user asks for it:

1. **The protocols,** for the repository as it is: docs only. Built on 2025-11-25.
2. **Ref types,** with `env.path(ref)`, judging reading the runner's types, and the E3 test. `artifacts`, the engine, the runner and `evals` get new versions, and `artifacts/file-schemas/` is generated again. Built on 2025-11-25.
3. **The check that a ref names one file,** in `vscode-refs/check.js`. Built on 2025-11-25.
4. **`--plan` and `--again`** for judging, and `--plan` for the runner. The protocols then read their counts from `--plan`.
5. **The details of each call,** then **`runner replay`**.
6. **`runner next`,** if following the protocols shows the links are mechanical.

## Decisions

- **Ref types:** decided on 2025-11-25: a type for each kind, with the files as they are and the checks behind them.
- **Where the protocols go:** decided on 2025-11-25: `docs/protocols/`.
- **The chain:** decided on 2025-11-25: the protocols now, and `runner next` later if following them shows the links are mechanical.
