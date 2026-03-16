# Evaluator requirements and guarantees

## What this page is

How evaluators are specified and run on records, and what judging has to promise about their results, taken from how the SUT is specified and run. Written on 2025-11-25, and built the same day: first for code evaluators and model evaluators that gave one result for each criterion, then, in `evals@0.5.0`, for the two kinds of evaluator below, with one result file for each run ("What is built", below).

An evaluator reads the case traces in a record and gives one result for each trace, on the scale its version fixes ([[docs/evaluation/evaluators/scales|scales]]). Most evaluators give a verdict: PASS or FAIL, about the SUT. The two evaluators of `evaluation/evals/measures.py` apply no rule: `question-load@1` gives numbers, such as how many questions an answer has, and `question-opening@1` a category for each question. Two more results say a result is not about the SUT, and stand in place of a verdict, a number or a category: NOT JUDGEABLE, when the trace can't support a result or the evaluator can't give one, and NOT APPLICABLE, when the evaluator's check doesn't apply to the case. The pages, the code and the files all call it an evaluator: the type `Evaluator`, `artifacts/registry/evaluators/`, the evaluator set; an LLM judge is one kind ([[docs/evaluation/evaluation-concepts|evaluation concepts]], "Evaluator"). Judging is the stage of an experiment that reads the records and produces results ([[docs/evaluation/experiment-model|the experiment model]], "The stages of an experiment"), and it is also how an evaluator is built and tried, with no experiment ("Two modes of judging", below).

Why evaluators are needed, the kinds of evaluator, how an evaluator can be wrong, and what we need from evaluators now are on the short page [[docs/evaluation/evaluators/evaluators|evaluators]]; read it first. There are two kinds of evaluator:

- **A deterministic evaluator** is code, such as the checks in `evaluation/`. A verdict evaluator runs several named checks, each with its result and a detail, and its result is theirs in common. A number or a category evaluator, in `evaluation/evals/measures.py`, gives its values with no result in common.
- **An LLM judge** is a model asked one rule, from the prompt its file names. It answers PASS, or FAIL with a note saying why: for the whole trace, or, when its file says `asks: question`, for each question of the answer.

Judging is decoupled from running. A judging reads records that exist, and is described by a file of its own, the judging manifest, as a run is by its run manifest. So a new evaluator set needs no new experiment and no new run of the SUT: a new judging manifest names the records and the new set.

An evaluator reads one case trace at a time, with its record's `run.yaml` and the case's references. What reads several traces at once, or other results, is a kind of its own ("Steps that read more than one trace", below).

## Two modes of judging

In discovery, evaluators run in two modes. In both, an evaluator judges one case trace at a time, with the same code, and gives the same kind of result. The modes differ in what the question is about and in what the results are compared with.

- **Judging an experiment's records.** The evaluators measure the SUT. The question is the experiment's, about the system, the model or the cases, and the evaluators are fixed by the evaluator set before their results are read. The results are compared with each other: the spread within an arm, and the difference between arms.
- **Building an evaluator.** The evaluator is what is measured. The question is about the evaluator: does it give the results it should? The records are chosen for the evaluator, and the evaluator changes often, with a new version for each change to its prompt or its checks. Its results are compared with the results it should give: the faults planted in a record, or a person's results on the same traces. Planted faults show whether it fails the faults it was written for. A person's results measure its alignment: its TPR, the share of the person's PASSes it passes too, and its TNR, the share of the person's FAILs it fails too ([[docs/evaluation/evaluators/evaluators|evaluators]], "How an evaluator can be wrong").

| | Judging an experiment's records | Building an evaluator |
|---|---|---|
| What the question is about | the SUT | the evaluator |
| Where the question is written | the experiment file | the judging manifest, as `question` |
| The evaluators | fixed by the set the analysis reads | a new version for each change to a prompt or a check |
| The records | every arm and repeat of one experiment | chosen one by one: a record with planted faults, a run started by hand, or one repeat of an experiment where a result looked wrong; once a person has judged traces, the tuning set after each change and the validation set once |
| What the results are compared with | each other, by arm and repeat | the results the evaluator should give |
| What a result has to name | the run, each case and each evaluator, and the arm and the repeat for the analysis | the run, each case and each evaluator |

So an evaluator's result is about one record, and names it by its run id. The arm and the repeat belong to the record: its `run.yaml` holds them, and only an experiment's records have them. The results need them only in the first mode, where the analysis groups results by arm and repeat.

One judging can serve both modes. `ap-understanding-sonnet-repeat-meaning@2` tried three new LLM judges on the Sonnet records, and what they found turned out to be about the SUT's prompt ("The judgings with the three LLM judges", below). The results are the same in both modes, and what they are read for differs.

### How each mode is judged

Both are built, in `evals@0.6.0`. Until then a judging could only name an experiment, so the evaluators were tried in that shape: `ap-understanding-planted-faults@1` was an experiment with one arm, `planted`, and one repeat, run only to make a record with planted faults for the evaluators. Its question named the evaluator it was made for, `question-meaning@1`, which `evals@0.5.0` no longer read: the question about an evaluator sat in an experiment file, and went out of date when the evaluator was split into three. The experiment was removed the same night ("The files removed the same night", below), and the record is now made with no experiment.

Building an evaluator:

```text
A record made for the evaluator     task runner:run -- <run manifest> --into <name>
  such as scripted answers        ──► runs/<name>/: run.yaml, and each case's trace
  with faults planted in them
        │
        ▼
The evaluator's prompt, if it has   artifacts/registry/prompts/<name>/<version>.md
  one, in a new version
        │
        ▼
The evaluator, in a new version     artifacts/registry/evaluators/<name>/<version>.yaml, naming its prompt,
  in a new evaluator set          or code in evaluation/
                                artifacts/registry/evaluator-sets/<name>/<version>.yaml
        │
        ▼
A judging of those records      evaluation/judgings/<id>/<version>.yaml: the records one by one, the set,
                                  and the question about the evaluator
                                task eval:judge -- <ref>
                                  ──► runs/judgings/<judging>@<version>/
                                        judging.yaml, and <record>.json for each record
        │
        ▼
Its results, compared with      evaluation/person-results/<name>/<version>.yaml: the faults planted, and a
  the results it should give      person's results in the tuning set, then the validation set
                                task eval:align -- <judging>@<version> <name>@<version>
                                  ──► printed: TPR and TNR for each set, and each trace where
                                        the two disagree
        │
        └──► a change to its prompt or its checks: a new version of the prompt or the code, a new
             version of the evaluator, and again from there
```

- **The records, as an experiment or one by one.** A judging manifest's `records` names an experiment: every record of every arm and repeat. Or it lists records by their folders in `runs/`: a run started by hand, such as `ap-understanding-planted-faults`, or one repeat of an experiment, such as `ap-understanding-sonnet-repeat@1/baseline/1`. A list names each record once, and none in `runs/judgings/`. Each record is checked against each evaluator before any judging, in both modes (J5).
- **A judging may have a question of its own,** in its judging manifest, as `question`. A judging that builds an evaluator asks about the evaluator there; a judging of an experiment's records needs none, since its question is the experiment's. The question is kept in `judging.yaml` and printed with the results.
- **A result file names the run, and no arm or repeat.** `judging.yaml` lists each run judged with its record's folder, and with its repeat, the experiment, the arm and the number, when the record is an experiment's. So a result file has the same fields in both modes.
- **Where a judging is kept.** A judging of an experiment stays beside its records: `runs/<experiment>@<version>/judgings/<judging>@<version>/<arm>/<number>.json`. A judging of records listed one by one is kept under its own ref, `runs/judgings/<judging>@<version>/`, since its records can be in several folders. Its result files are named by the records' folders: `ap-understanding-planted-faults.json`, or `ap-understanding-sonnet-repeat@1/baseline/1.json`. In both modes a result file is <record>.json, the record's folder from where the records are. `runner@0.4.1` refuses `--into judgings` and an arm named `judgings`.
- **A record made for an evaluator needs no experiment.** A scripted model gives the same answer every time, so a repeat adds nothing: `task runner:run -- ap-understanding-scripted@11 --into ap-understanding-planted-faults` makes the record with planted faults, and a judging lists it as `ap-understanding-planted-faults`.

[ap-understanding-planted-faults-rules/2.yaml](../../../evaluation/judgings/ap-understanding-planted-faults-rules/2.yaml), a judging that lists its records one by one and asks a question of its own:

```yaml
kind: judging
id: ap-understanding-planted-faults-rules
version: "2"
environment: local
records:
  - ap-understanding-planted-faults
evaluators: understanding-rules@1
question: Does each planted fault get past the deterministic evaluators, so that only an LLM judge can find it?
```

What is still open in the second mode:

- **The results an evaluator should give** on each record are kept in a file of a person's results, `evaluation/person-results/<name>/<version>.yaml`, with who gave them (`by`) and when (`when`), and `evaluation/evals/alignment.py` sets a kept judging beside it. The planted faults are kept there the same way as a person's results on the same traces, such as those of the specialist who reviews a golden answer, each in one of three sets that share no trace: the examples, the tuning set and the validation set ([[docs/evaluation/evaluators/evaluators|evaluators]], "What we need from evaluators now"). The first file, `understanding-planted@1`, holds the planted faults only: no person has judged a trace into one yet. What `alignment.py` finds is printed and not kept.
- **The cost of one try.** Each change to an LLM judge's prompt is a new version of the prompt, of the evaluator that names it, of its set and of the judging manifest: four files for one try. Whether an evaluator can be tried before it has a version is open. A version never changes, so a result from an evaluator with no version can't be traced to the prompt that gave it.

## What we take from the SUT

| On the SUT's side | What it does there | On the evaluator's side |
|---|---|---|
| A system (`artifacts/registry/systems/`) | Says what the pipeline does: its inputs and their schemas, its phases, each prompt by ref, and the oldest engine it runs on. It never names the model, its settings or where files are. | An evaluator: which system, phase and output schemas it judges, its references, and for a deterministic evaluator its checks by name, for an LLM judge its prompt by ref. It never names the model. |
| A prompt (`artifacts/registry/prompts/`) | The instructions of one phase, a file of its own, named by the system by ref, with versions of its own. | The prompt of an LLM judge, in the same registry, named by the evaluator's file by ref ("An LLM judge's files, split as a system's", below). |
| A model config (`artifacts/registry/models/`) | The model and its settings, kept apart from the system, so one system runs on several models. | The same model configs, for an LLM judge. A deterministic evaluator has none. |
| A scripted model config (`scripted@N`) | Answers written in advance, so the whole path runs with no live model. | A scripted model config for LLM judges, so judging can be tested with no live model. |
| The engine (`phased@0.17.0`) | The code that runs a system, versioned as a package. A system names the oldest engine it runs on. | The code that runs evaluators, the `evals` package with its lock, versioned the same way. For a deterministic evaluator the code is also its checks, so a change to a check is a new version of that evaluator. |
| A run manifest (`artifacts/run-manifests/`) | Pins the environment, the system, the model config and the test set, so one ref says what one run runs. | A judging manifest (`evaluation/judgings/`): pins the environment, the evaluator set and the records to judge, so one ref says what one judging judges. An entry of the set pairs an LLM judge with its model config. |
| A run, with its run id | One invocation of the SUT on every case of the test set. | A judging: one invocation of an evaluator set on every case trace of the records. |
| A test set (`artifacts/registry/testsets/`) | Lists cases by ref, so one ref names everything a run runs on. | An evaluator set (`artifacts/registry/evaluator-sets/`): lists evaluators by ref, so one ref names everything that judges an experiment's records. |
| A case and its files | What the SUT runs on. A case's expected answers stay out of the SUT's reach (E7 in [[docs/evaluation/experiment-guarantees\|experiment guarantees]]). | What the evaluator reads: the record's case traces, and the case's references, such as its answer key and its golden answer, which are files of the case's version. |
| Planning before waking | Every file is read and checked, and every arm planned, before any model is woken. | Every evaluator is checked against every record, and every LLM judge's prompt is read, before any LLM judge is woken. |
| The environment's file (`environments/<env>.yaml`) | Says where the registries, the manifests, the cases and the records of one environment are. | The same file says where the LLM judges and the evaluator sets are. |
| The record and its `run.yaml` | What ran, by ref, and each case's trace. Never a result. | The judging's record: `judging.yaml`, which says what was judged and by what, by ref, and how the judging ended, and one result file for each run, `<arm>/<number>.json` or `<record>.json`, from the whole evaluator set. |
| The capture contract (E8) | What every completed record must hold, checked after the run. | What every completed judging must hold: one result file for each run, with a result for each of its cases and each evaluator of the set. |
| A record is never overwritten (E5) | A taken record name or experiment folder is refused. | A judging is never overwritten: a second judging of one judging manifest version is refused. |
| Repeats | A live model's spread shows only over repeats. A scripted model has none. | An LLM judge is asked about the same trace several times, and its result is the one its repeats agree on. A deterministic evaluator gives the same result every time, so it judges once. |

### An LLM judge's files, split as a system's

Built in `evals@0.7.0` and `runner@0.5.0`, on 2025-11-25. The SUT is split into files that each fix one thing, and the environment says where each kind is kept: a system names each phase's prompt by ref, the prompt is a file of its own with its own versions, and the environment's file, now `environments/<env>.yaml`, names the registries. Until `evals@0.7.0` an LLM judge held its prompt in its own file, and `judging.py` found the evaluators and the sets at fixed paths. An LLM judge is now split the same way:

| | The SUT | An LLM judge |
|---|---|---|
| The prompt | a file, `artifacts/registry/prompts/<name>/<version>.md`, named by the system's phase: `prompt: understanding@3.2` | a file in the same registry, `artifacts/registry/prompts/one-matter/1.0.md`, named by the evaluator's file: `prompt: one-matter@1.0`, and read as the runner reads a phase's prompt (`runner.files.Environment.prompt`) |
| What it is | the system: its inputs, phases and output schema | the evaluator's file: what it judges, and its prompt by ref |
| Where the registries are | `environments/<env>.yaml`, `registries`: `systems`, `prompts`, `schemas`, `testsets`, `models` | the same file: `evaluators` and `evaluator_sets` beside them, read by a judging from its environment. The runner's type of the file (`Registries` in `execution/runner/src/runner/domain.py`) holds them, and the runner reads neither |
| What a run or a judging runs | a run manifest | a judging manifest, and the set's entries for the models |

Swapping an evaluator's prompt is what swapping a phase's prompt is: a new prompt version, such as `artifacts/registry/prompts/one-matter/1.1.md`, and a new version of the evaluator that names it, as a new system version names a new prompt. The prompt stays part of the evaluator, since an LLM judge's rule is in its prompt, so an evaluator with another prompt is another evaluator version (J1). Two versions of one evaluator can be in one set, so one judging gives both prompts' results on the same traces, side by side, as two arms of an experiment give two systems' answers on the same cases. The prompt versions are files of their own, so their difference is a diff of two Markdown files.

A prompt's version has two parts, as the SUT's prompts' do (`understanding@3.2`, `streams@3.3`), and an evaluator's has one. So a prompt's ref never reads the same as an evaluator's: `one-matter@1.0` is the prompt, `one-matter@2` the evaluator. A ref that read the same for both would open one of the two files in the VS Code extension (`vscode-refs/`), which looks in `artifacts/registry/prompts/` before `artifacts/registry/evaluators/`.

What changed:

- `EvaluatorFile` (`models.py`) takes `prompt` as a ref, and a judging reads the prompt from the environment's prompts registry before any model is woken (J5). An evaluator whose file still holds its prompt is refused, with a line that says so.
- The three LLM judges have a new version each, `no-suggested-answer@2`, `premise-held@2` and `one-matter@2`, whose prompts, `no-suggested-answer@1.0`, `premise-held@1.0` and `one-matter@1.0`, are the text of their `@1` files, moved word for word: the model gets the same system prompt. Their set has a new version, `understanding-meaning@3`. The `@1` LLM judges and `understanding-meaning@2` were no longer read, as `question-meaning@1` wasn't, and were removed the same night ("The files removed the same night", below).
- `environments/local.yaml` names the registries of the evaluators and the sets, and `judging.py` reads them from there, with the systems, the cases and the records, through the runner's reading of the file.
- A deterministic evaluator stays code, as decided: its checks are its code.
- The judging prints each LLM judge's prompt with its model config and repeat.

What it leaves as it is: the shape of an LLM judge's answer stays in its prompt and in code (`models.py`). An LLM judge asked about the trace answers `{"result": "PASS"}`, or `{"result": "FAIL", "note": "..."}` (`Given`). One whose file says `asks: question` answers `{"questions": [...]}`, one result of that shape for each question, in their order (`ByQuestion`). A schema file for them, as a system has its `output_format`, would add nothing while there are these two shapes and the file's `asks` says which one the model is asked for.

## Requirements

What an evaluator is:

- **An evaluator judges one case trace at a time:** one case of one record, read with the record's `run.yaml` and the case's references. Its result is about that trace only. It never reads another record, another repeat of the same case, or other results, so judging one trace never waits on judging another.
- **An evaluator is an artifact with a ref,** `name@version`, such as `understanding@1`. A version never changes: a change to its checks, its code or its prompt is a new version, given by hand, as for the runner since 2025-11-25. It is read into its type at the edge, as every other kind is.
- **It names what it judges:** the system by name, the phase and the output schemas it can read (`outputs`). It refuses a record of another system before it judges anything, as `golden.py` and `understanding.py` already do, and so does a judging for a record whose system answers in a schema `outputs` doesn't list (J5, `Evaluator.problems`). That is all `outputs` does: whether an answer matches the schema is found when the evaluator reads it, and not by every evaluator ("What it gives", below).
- **A deterministic evaluator lists its checks by name.** A check's name stays the same within a version, such as `stage 1: rows` in `golden.py`.
- **An LLM judge has one rule,** in its prompt. A second rule is a second evaluator, so each result answers one question, and a FAIL says which rule was broken.
- **It names its references:** what it compares the trace with, such as the case's bundle, its answer key or its golden answer. They are files of the case's version, so the case's ref pins them. A reference that nobody has reviewed says so in the check's detail, as `golden.py` says "not reviewed yet" today.
- **It names no model.** An LLM judge names its prompt by ref, in the prompts registry, as a system's phase does, and the prompt says the shape of its answer. Its model config is paired with it where it is used, in its entry of an evaluator set, as a run manifest pairs a system with a model config.

What it gives:

- **One result for each case trace, on the evaluator's scale:** a verdict, PASS or FAIL, about the SUT; or, for the evaluators of `measures.py`, numbers in their units or a category for each question ([[docs/evaluation/evaluators/scales|scales]]). NOT JUDGEABLE, when the trace can't support a result or the evaluator can't give one, and NOT APPLICABLE, when the evaluator doesn't apply to the case, are on no scale (J9).
- **A deterministic evaluator gives each check's result too,** with a detail: what the check found, such as which number didn't match. A check with nothing in the case to judge is NOT APPLICABLE. A verdict evaluator's result is its checks' in common.
- **An LLM judge gives a note when it fails:** which questions break the rule, their words, and why. A PASS needs no note. One asked about each question gives each question a verdict, with a note on each FAIL, and its result is its questions' in common.
- **One rule for every result in common,** at every level: an evaluator's checks, items or repeats, a case's evaluators, a run's cases. FAIL if any part fails; else NOT JUDGEABLE if any part is; else PASS, unless every part is NOT APPLICABLE. Only verdicts are combined: a number or a category evaluator has no result in common, and a case's and a run's results are made from the verdict evaluators only.
- **An answer that can't be read,** one that isn't JSON or doesn't match the output schema of the record's system, is the SUT's doing. The evaluators record it as follows, with the detail or the note "the answer can't be read, so it isn't judged" (`UNREADABLE` in `evaluation/evals/evaluators.py`):
  - `understanding@1` and `streams@1` fail their `format` check, and every other check is NOT JUDGEABLE with that detail. Their result is FAIL.
  - `golden@1`, which has no `format` check, and the evaluators of `rules.py` are NOT JUDGEABLE on every check, with that detail. The evaluators of `measures.py` give NOT JUDGEABLE in place of every number or category, with that note.
  - An LLM judge asked about the trace checks only that the answer is there and is JSON (`models.py`), and is NOT JUDGEABLE with that note, with no model call, when it isn't. An answer that is JSON and doesn't match the schema goes to the model, which gives a verdict on it: `no-suggested-answer@2`, `premise-held@2` and `one-matter@2` gave FAIL, FAIL and PASS on Haiku's third answer, `haiku/3` of `ap-understanding-haiku-compare@1`.
  - An LLM judge with `asks: question` reads the answer as the record's output schema, `understanding-update@4` on today's records, to find its questions. When the answer doesn't match it, the evaluator is NOT JUDGEABLE with that note, with no model call, as `no-suggested-answer@3` was on `haiku/3`.
  - Analysis (`evaluation/evals/analysis.py`) counts a verdict that is NOT JUDGEABLE with that detail or that note as a FAIL, the one exception to J9. A number or a category stays NOT JUDGEABLE, since neither scale has a FAIL.
- **Results beside the records, never in them:** in the judging's record, one file for each run, from the whole evaluator set: `runs/<experiment>@<version>/judgings/<judging>@<version>/<arm>/<number>.json` for an experiment's records, `runs/judgings/<judging>@<version>/<record>.json` for records listed one by one ("Two modes of judging").
- **Each result's provenance:** the result file names the record's run id, and holds each case by its ref and each evaluator by its ref. What is the same for every result of one judging is in its `judging.yaml`: each record's folder, and its arm and repeat when it is an experiment's, each LLM judge's model config and repeat, the digest of each file it read by ref, and the version of the `evals` code.

How it is used:

- **Judging is decoupled from running.** A judging manifest names the records to judge, an experiment by ref or records one by one, and the evaluator set. A new set on the same records is a new judging manifest: no new experiment, and no new run of the SUT. The experiment file names no evaluators.
- **A judging manifest version is judged once,** and its judging is kept under its ref. Once a judging of it has completed, another is refused, as a second run of an experiment version is, and so is one while its judging is running. Judging again means a new version of the judging manifest. An interrupted or aborted judging didn't judge the version, so the next judging of it moves that one beside its folder, to `<judging>@<version>.<status>-<started>`, keeps it, and starts again. A deterministic evaluator would give the same results anyway (J7), and an LLM judge's repeats are set in its entry of the set.
- **An evaluator set lists its evaluators by ref,** as a test set lists its cases. An entry for an LLM judge also names its model config and how many times it is asked about each trace. A set's version never changes: adding or removing an evaluator, changing one's version, or judging with another model config for an LLM judge is a new version of the set.
- **A judging runs in the environment its records name.** The judging manifest names its environment, and a judging refuses records of another, as `prepare` refuses a run manifest in another environment. The cases and their references are read where that environment says.
- **Every evaluator is checked against every record before judging starts:** its file reads, it judges the record's system and output schema, and every reference it needs is named. A mistake then fails before any LLM judge is woken.
- **An LLM judge doesn't see which arm it judges.** It gets the trace, never the arm's name, the experiment, the run, the system's version or another arm's answers, so it can't favor an arm. The trace is what the phase was sent and what it answered, so the model reads the same input the SUT read.
- **An LLM judge is asked about each trace several times; a deterministic evaluator judges once.** The model's answers vary, so its result is the one all its repeats give, and NOT JUDGEABLE when they disagree: a result the evaluator can't settle is about the evaluator, not the SUT.

## Evaluators, evaluator sets and judgings

Three files, each its own concern: what one evaluator is, which evaluators go together, and which records a set judges. A judging carries out the last one and keeps its record. How a set is applied to the records is one fixed rule for now, and its own piece of work later.

**A deterministic evaluator** is an `Evaluator` in [evaluators.py](../../../evaluation/evals/evaluators.py), [rules.py](../../../evaluation/evals/rules.py) or [measures.py](../../../evaluation/evals/measures.py), with its ref, what it judges, its checks or its values, and its references. No file holds it, since a file would repeat what the code says, and for a deterministic evaluator the code is its checks. `understanding.py` as an evaluator:

```python
UNDERSTANDING = Evaluator(
    ref=EvaluatorRef.parse("understanding@1"),
    system="je-understanding",                   # what it can read; any other record is refused
    phase="understanding",
    outputs=("understanding-update@3", "understanding-update@4"),
    references=("bundle.json", "answer_key.json"),   # files of each case's version
    judge=checked(                               # one case trace -> each check's result, and theirs in common
        ("format", "rows", "streams", "changes", "questions", "numbers",
         "key: streams", "key: coverage", "key: questions"),
        _understanding,
    ),
)
```

A number or a category evaluator is made by `counted()` or `sorted_into()` in place of `checked()`, and names what it gives (`gives`): `question-load@1` its numbers with their units, `question-opening@1` its categories ([[docs/evaluation/evaluators/scales|scales]], "How an evaluator says its scale").

**An LLM judge** is a file, `artifacts/registry/evaluators/<name>/<version>.yaml` ([models.py](../../../evaluation/evals/models.py), `EvaluatorFile`). It says what it judges, as a deterministic evaluator does, and names its prompt by ref, which gives its one rule and the shape of the answer. Another prompt is a new version of the prompt and a new version of the evaluator. It names no model. [one-matter/2.yaml](../../../artifacts/registry/evaluators/one-matter/2.yaml), without its comments:

```yaml
kind: evaluator
id: one-matter
version: "2"
system: je-understanding
phase: understanding
outputs: [understanding-update@4]
prompt: one-matter@1.0  # artifacts/registry/prompts/one-matter/1.0.md
```

Its prompt, [[artifacts/registry/prompts/one-matter/1.0|one-matter/1.0.md]], shortened:

```text
You check the questions an audit planning helper wrote for an auditor, against one rule. ...
The rule:
A question asks one thing: one matter, in one sentence with one question mark. ...
Answer with one JSON object and nothing else. If every question keeps the rule:
{"result": "PASS"}
If at least one question breaks it, write a note that names each question that breaks it ...:
{"result": "FAIL", "note": "..."}
```

`one-matter@1`, the evaluator's first version, held the same text in its own file, and was removed ("The files removed the same night", below).

An LLM judge whose file says `asks: question`, as [no-suggested-answer/3.yaml](../../../artifacts/registry/evaluators/no-suggested-answer/3.yaml) does, is asked about every question of the answer in one call. Its prompt asks for one result for each question, in their order: `{"questions": [{"result": "PASS"}, {"result": "FAIL", "note": "..."}, ...]}`. Code keeps each question as an item, with the ids its `about` names, and agrees the repeats question by question ([[docs/evaluation/evaluators/scales|scales]]).

Its model gets the evaluator's prompt as its system prompt, and as its message the trace between two tags: `<input>`, what the phase was sent (`<phase>.sent.md` of the record), and `<answer>`, what it answered. It is called as a run calls the SUT's model, by `runner.model`, so an LLM judge can use any model config the registry has, the scripted ones included. A scripted model config answers an LLM judge as it answers a phase, with the evaluator's name in place of the phase id: `scripted@18` answers `one-matter@2`, or any other version of the evaluator, from `18/<case>@<version>/one-matter.json`.

An LLM judge is NOT JUDGEABLE, with no model call, when the SUT's answer isn't there or isn't JSON. One with `asks: question` is also NOT JUDGEABLE, with no model call, when the answer doesn't match the record's output schema, and NOT APPLICABLE when the answer has no questions. When the model's own answer can't be read, or is a FAIL with no note, or gives another number of results than there are questions, that repeat is NOT JUDGEABLE, with what is wrong with it and how it began: that result is about the evaluator, not the SUT. When its repeats disagree, its result is NOT JUDGEABLE, with the note "the repeats disagree: 2 PASS, 1 FAIL"; for one asked about each question, only the questions its repeats disagree on are NOT JUDGEABLE. A model that gives no answer at all, such as a timeout, stops the judging, which is then `aborted`.

**An evaluator set**, `artifacts/registry/evaluator-sets/<name>/<version>.yaml`, beside the test sets. [understanding-meaning/3.yaml](../../../artifacts/registry/evaluator-sets/understanding-meaning/3.yaml), shortened:

```yaml
kind: evaluator-set
id: understanding-meaning
version: "3"
evaluators:
  - evaluator: no-suggested-answer@2   # an LLM judge, with its model config and how many times it is asked
    model: sonnet-5.5-claude-code@2
    repeat: 3
  - evaluator: premise-held@2
    model: sonnet-5.5-claude-code@2
    repeat: 3
  - evaluator: one-matter@2
    model: sonnet-5.5-claude-code@2
    repeat: 3
```

A deterministic evaluator's entry names no model and no repeat, as in `understanding-checks@1`: `- evaluator: understanding@1`. An LLM judge's entry must name both, and a judging refuses a set that breaks either rule before it judges anything.

**A judging manifest**, `evaluation/judgings/<name>/<version>.yaml`, beside `artifacts/run-manifests/` and `evaluation/experiments/`. It names the records and the set, and the experiment file stays as it is, with no evaluators:

```yaml
kind: judging
id: ap-understanding-sonnet-repeat-checks
version: "1"
environment: local                           # environments/local.yaml; the one the records name
records: ap-understanding-sonnet-repeat@1    # an experiment: every record in its folder
evaluators: understanding-checks@1           # an evaluator set
```

Or `records` lists records one by one, by their folders in `runs/`, and `question` says what the judging asks, as in a judging that builds an evaluator ("Two modes of judging", above).

**A judging** carries out one judging manifest, once. The runner judges nothing, so the command is in `evaluation/evals/`: `task eval:judge -- ap-understanding-sonnet-repeat-checks@1` ([judging.py](../../../evaluation/evals/judging.py)). Like `runner experiment`, it reads and checks every file first, then every record against every evaluator (J5), and only then judges. Its record is kept under the judging manifest's ref, with one result file for each run: beside the records of the experiment it judged, or in `runs/judgings/` for records listed one by one:

```text
runs/<experiment>@<version>/
  <arm>/<number>/                            one record per repeat
  judgings/<judging>@<version>/
    judging.yaml                             what was judged, by what, and how the judging ended
    <arm>/<number>.json                      the set's result on that record
runs/judgings/<judging>@<version>/
  judging.yaml
  <record>.json                              the set's result on runs/<record>/
```

A result file holds the run's result, each case's, and each evaluator's on each case, which since `evals@0.13.0` names its `scale`. A deterministic verdict evaluator's has its checks; an LLM judge's has its note when it fails, its items when it is asked about each question, and its repeats when it is asked more than once; a number evaluator's has its `values`, and a category evaluator's its `items`, each with its category. It names its run and no arm or repeat. The key that holds the evaluators' results is `judges`, a word the pages no longer use for an evaluator ([[docs/evaluation/evaluation-concepts|evaluation concepts]], "Earlier words, and what replaced them"). Part of `baseline/1.json` of `ap-understanding-sonnet-repeat-rules@1`, in the fields of `evals@0.6.0` (the result files written by `evals@0.5.0` also hold `arm` and `repeat`, and are kept as they were written):

```json
{
  "run": "20251125T175557Z-176ebc",
  "result": "FAIL",
  "cases": {
    "ap-fictitious-vendor-fy25@10": {
      "result": "FAIL",
      "judges": {
        "numbers@1": {
          "result": "FAIL",
          "checks": {
            "cited values": {"result": "PASS", "detail": "every number is a cell or a stated number of what its item names"},
            "as written": {"result": "FAIL", "detail": "change SP1: 100,000, which the input writes 100000"}
          }
        },
        "wording@1": {"result": "PASS", "checks": {"...": "..."}}
      }
    }
  }
}
```

An LLM judge's result in the same place: `"one-matter@2": {"result": "FAIL", "note": "Question 5 asks ...", "repeats": [{"result": "FAIL", "note": "..."}, ...]}`. One asked about each question: `"no-suggested-answer@3": {"scale": "verdict", "result": "FAIL", "items": {"question 1": {"about": ["SP1"], "result": "PASS"}, "question 2": {"about": ["K1", "SP4"], "result": "FAIL", "detail": "..."}, ...}, "repeats": [...]}`. A number evaluator's: `"question-load@1": {"scale": "number", "values": {"questions": 5, "words": 161, "longest question": 42}, "note": "words in each question: 22, 35, 32, 30, 42"}`.

`judging.yaml` is to a judging what `run.yaml` is to a run. It holds the judging manifest's ref, the environment, the manifest's `records` and its `question` if it has one, the evaluator set and its entries, so each evaluator's ref, with the model config and the repeat of each LLM judge, each run judged, with its run id, its record's folder, its system and, when the record is an experiment's, its repeat (the experiment, the arm and the number), what each evaluator gives (`gives`, since `evals@0.13.0`), the digest of each file the judging read by ref and of the code that judged (`digests`, since `evals@0.15.0`, J2), the versions of the `evals` code and of Python, and the status: `running` from when it begins, then `completed`, `interrupted` or `aborted`.

The judging prints, for each case, a grid of each evaluator's result on each run, then every result that isn't a PASS, with its checks' details or its note:

```text
ap-fictitious-vendor-fy25@10  baseline/1      baseline/2      baseline/3
  numbers@1                   FAIL            PASS            PASS
  question-form@1             FAIL            PASS            PASS
```

A new set on the same records is a new judging manifest and a new folder under `judgings/`. Nothing runs the SUT again, and the records and the earlier judgings stay as they are.

**How the manifests are named:** by hand, by whoever writes the file. No code reads a part of a name. A judging finds the records in `records` and the set in `evaluators`, and uses its own name and version only for its folder. A judging manifest's name is the experiment's name, then the last word of the evaluator set's name: `ap-understanding-sonnet-repeat-checks` is the experiment `ap-understanding-sonnet-repeat` judged by the set `understanding-checks`. The same records judged by `understanding-rules` and `understanding-meaning` are `ap-understanding-sonnet-repeat-rules` and `ap-understanding-sonnet-repeat-meaning`. The names a judging's name is made from are made the same way, from words for what the file fixes:

| File | Its name joins | Example |
|---|---|---|
| Run manifest | the test set, the model, and how the model is reached | `ap-understanding-sonnet-claude-code`: the test set `ap-understanding`, Sonnet, through Claude Code. `ap-understanding-scripted` has a scripted model. The system isn't in the name: a new system version is a new version of the run manifest. |
| Experiment | the test set, the model, and the purpose | `ap-understanding-sonnet-repeat`: the test set `ap-understanding`, Sonnet, and the purpose Repeat ([[docs/evaluation/experiment-model\|the experiment model]], "Why we run"). |
| Evaluator set | the system without `je-`, and the kind of evaluators | `understanding-checks`: the code checks of `je-understanding`. `understanding-rules`: deterministic evaluators of rules of its prompt. `understanding-meaning`: LLM judges of rules only a model can read. |
| Judging manifest | the experiment, and the last word of the evaluator set; for records listed one by one, the experiment or the record they come from | `ap-understanding-sonnet-repeat-checks`; `ap-understanding-planted-faults-rules` judges the record `ap-understanding-planted-faults`, listed by its folder |
| Analysis manifest | the experiment, and a word for what it asks; never the name of a judging | `ap-understanding-sonnet-repeat-golden`: whether the repeats of `ap-understanding-sonnet-repeat` match the golden answer ([[docs/evaluation/analysis\|analysis: how it works]], "The files and the commands") |

The word `repeat` in an experiment's name is its purpose, the same arm run several times. It has nothing to do with `repeat` in a set's entry, the number of times an LLM judge is asked about each trace.

**How a set is applied, for now:** every evaluator of the set judges every case trace of every record the judging manifest names: every arm and every repeat of the experiment, or each record listed. Each record gets one result file, written once all its cases are judged, with a result for each case and each evaluator of the set (J6). Before any judging, every evaluator is checked against every arm's system and output schema (J5). For the Sonnet experiment, `ap-understanding-sonnet-repeat@1`, judged by `understanding-checks@1`, that is 3 files, `baseline/1.json` to `baseline/3.json`, each with the results of `understanding@1` (9 checks) and `golden@1` (14 checks) on its one case. An LLM judge with a repeat of 3 is asked 3 times about each trace, so `understanding-meaning@3` on the same records is 3 records × 3 LLM judges × 3 = 27 model calls.

**How a set is applied, later:** which evaluators judge which records, such as an evaluator for one arm's system only. Each evaluator still judges one trace at a time.

**Which judgings the conclusion reads:** an analysis manifest, in `evaluation/analyses/`, names the experiment, the judgings of its records it reads, and the conditions that decide the conclusion ([[docs/evaluation/analysis|analysis: how it works]], "Conditions and the conclusion"). The judging manifests and the analysis manifest can all be written before the experiment runs, so the conditions are fixed in advance.

## Steps that read more than one trace

Some questions need several traces, or several results, at once. They are not evaluators, and they come after judging: each reads what judging kept.

| Step | What it reads | What it gives | Where it belongs |
|---|---|---|---|
| The spread within an arm, pass^k | the results of one case's repeats, in one arm | how often the repeats agree | analysis |
| The difference between arms | the results of each arm | the change, counted by the experiment's rule | analysis |
| The agreement between evaluators | two evaluators' results on the same traces, such as a model's and code's | how often they agree | analysis |
| An evaluator's alignment | a kept judging, and a file of a person's results on the same traces, `evaluation/person-results/<name>/<version>.yaml` | its TPR and its TNR for each of the three sets, and the traces where they disagree | a step of its own, after judging and beside analysis: `evaluation/evals/alignment.py`, printed and not kept |
| A preference between two answers | two traces of one case, from two arms, such as which one an auditor would rather read | which answer is preferred, and why | a kind of its own, not designed |

The first three read an experiment's results only, so they are the analysis stage of [[docs/evaluation/experiment-model|the experiment model]] ("The stages of an experiment"): measurements and comparisons ([[docs/evaluation/evaluation-concepts|evaluation concepts]]). Each reads what the steps before it kept, so together they form a graph of steps, and that graph is the analysis's own design. The fourth reads results too, a kept judging and a person's results, and serves building an evaluator: `alignment.py` is a step of its own after judging, beside `analysis.py`, and reads a judging of an experiment's records or of records listed one by one. An LLM judge's agreement with itself is no longer a step of its own: its repeats are in its result, and a result they disagree on is NOT JUDGEABLE. The last reads two traces, so it judges, but it isn't an evaluator of one trace: its result is about a pair. It gets its own requirements when it is designed, and J8 then means it doesn't know which arm gave which answer.

## Guarantees

As in [[docs/evaluation/experiment-guarantees|experiment guarantees]], a promise is a guarantee only once code enforces it; until then it is a convention.

| | Promise | Kept by | Today |
|---|---|---|---|
| J1 | Every evaluator has a ref, and a version never changes. | by hand, as E2 | kept by hand since 2025-11-25: a deterministic evaluator's ref is in its code, an LLM judge's in its file. A change to `streams.py`, `understanding.py` or `golden.py` changes the evaluator that runs it, so it is a new version of that evaluator. A change to an LLM judge's prompt is a new version of the prompt, and a new version of the evaluator that names it. Since `evals@0.13.0`, what an evaluator gives (`Gives`: its scale, categories or units) is part of its version ([[docs/evaluation/evaluators/scales\|scales]]) |
| J2 | Every result names what it judged and what judged it, by ref. | the judging: each result file, and its `judging.yaml` | kept: each result file names the run, and holds each case and each evaluator by ref; `judging.yaml` names each record's folder and repeat, and each LLM judge's model config and repeat, and since `evals@0.13.0` what each evaluator gives (`gives`). Since `evals@0.15.0` it keeps the digest of each file the judging read by ref (`digests`): each LLM judge's file, its prompt and its model config, each record's system, each case's references, such as `golden/golden.json`, and the code that judged. So a reference edited in place between two judgings shows |
| J3 | Judging never changes a record. | the judging: it writes only to its own folder under `judgings/` | kept |
| J4 | A judging is never overwritten. | the judging command: it refuses a version whose judging completed or is running, as E5 does for an experiment | kept (`plan`, `judge`): an interrupted or aborted judging is moved beside its folder, to `<judging>@<version>.<status>-<started>`, and kept |
| J5 | Every evaluator is checked against every record before any judging. | the judging command | kept (`plan`): each evaluator against each case trace's system and output schema, `golden@1` against the output schema of each golden answer, and an LLM judge's file, its prompt, its model config and each trace's `<phase>.sent.md`. No model is woken until the plan is checked |
| J6 | A completed judging holds one result file for each record, with a result for each of its cases and each evaluator of the set. | the judging command, after judging, as E8 does for a record | kept (`incomplete`): the result files are read back, and a judging with a missing result ends `aborted`. A deterministic evaluator's result has a result for each of its checks (`checked`). Since `evals@0.13.0` each result is on its evaluator's scale (`misfits`): a number evaluator gives every value its version names and no other, and a category evaluator only its categories |
| J7 | A deterministic evaluator gives the same result each time it judges the same record. | the evaluator's code; a test | true, since no deterministic evaluator uses chance, but not tested. On 2025-11-25 the three code judgings, judged again by `evals@0.5.0`, gave the results they gave before |
| J8 | An LLM judge never sees the arm, the experiment or the SUT's version. | the judging command | kept (`models.py`): its model gets the prompt, what the phase was sent and what it answered, none of which names them. A test checks the message |
| J9 | Every value is on its evaluator's scale: PASS or FAIL, one of its categories, or a number in its unit; or it is NOT JUDGEABLE or NOT APPLICABLE, which are on no scale. Analysis counts only the values on a scale as about the SUT. | the result's type | kept for the result (`VerdictResult`, `CategoryResult` and `NumberResult` in `evaluation/evals/evaluators.py`, rewritten in `evals@0.13.0`), and by the analysis (`evaluation/evals/analysis.py`), with one exception: a verdict that is NOT JUDGEABLE since the SUT's answer can't be read is counted as a FAIL |
| J10 | An item, a result on one part of the answer, names the ids of the input it is about, and analysis pairs items across repeats and arms by those ids, never by place. | the evaluator's code; the analysis | kept since `evals@0.13.0` (`Item.about`, `understanding.about`, and `keyed` in `evaluation/evals/analysis.py`) |

E7 still holds on this side: the references an evaluator reads are kept out of the SUT's reach.

## What is built

Built on 2025-11-25, in `evaluation/`: version 0.2.0 for code evaluators, 0.3.0 for model evaluators, 0.4.0 for one file of results for each judging, `labels.jsonl`, then 0.5.0 for the two kinds of evaluator and one result file for each run, 0.6.0 for records listed one by one, a judging's own question, and result files with no arm or repeat ("Two modes of judging"), and 0.7.0 for LLM judges that name their prompts by ref, and the evaluators and the sets where the environment says ("An LLM judge's files, split as a system's"):

- [evaluators.py](../../../evaluation/evals/evaluators.py): the types (`Trace`, `Evaluator`, `Verdict`, the result's `EvaluatorResult`, `Check` and `Asked`), the rule for a result in common (`common`), how a deterministic evaluator's checks become its result (`checked`), and today's three checks as deterministic evaluators. Each check got a function for one case, which takes the case's folder from the judging's environment. The command line of each check is as before, and reads `execution/deploy/local.yaml`.
- [rules.py](../../../evaluation/evals/rules.py): four more deterministic evaluators of je-understanding (below).
- [measures.py](../../../evaluation/evals/measures.py), since `evals@0.13.0`: the evaluators that give numbers and categories, `question-load@1` and `question-opening@1`, beside `question-form@2` in rules.py and the LLM judge `no-suggested-answer@3`, asked about each question ([[docs/evaluation/evaluators/scales|scales]]).
- [judging.py](../../../evaluation/evals/judging.py): the files' types (`EvaluatorSet`, `JudgingManifest`, `RunResult`, `CaseResult`, `JudgingRecord`), the checks before judging (`plan`), the judging (`judge`), the check after it (`incomplete`), and what it prints.
- [models.py](../../../evaluation/evals/models.py): LLM judges: the file's type (`EvaluatorFile`), the message the model gets, how its answer is read (`Given`), and how its repeats give its result (`agreed`). `evaluation/` imports the runner's model configs and models for it (`runner.model`), and nothing of the runner that runs the SUT.
- [alignment.py](../../../evaluation/evals/alignment.py), since 2025-11-26: the type of a file of a person's results (`PersonResults`, in `evaluation/person-results/`), and a kept judging set beside one: each evaluator's TPR and TNR for each set, and each false PASS, false FAIL and trace with no verdict. `Evaluator.reference_based`, in evaluators.py, says whether an evaluator compares the answer with a right answer, and a judging's summary names each one that does.
- Three LLM judges, [no-suggested-answer@2](../../../artifacts/registry/evaluators/no-suggested-answer/2.yaml), [premise-held@2](../../../artifacts/registry/evaluators/premise-held/2.yaml) and [one-matter@2](../../../artifacts/registry/evaluators/one-matter/2.yaml), with their prompts in `artifacts/registry/prompts/`, and the scripted model config `scripted@18`, which answers them with no live model. They are the three rules of the first model evaluator, `question-meaning@1`. It and the evaluators' first versions held their prompts in their own files, and were removed ("The files removed the same night", below).
- The evaluator sets, in [artifacts/registry/evaluator-sets/](../../../artifacts/registry/evaluator-sets): a folder for each set, named by the system and the kind of evaluators ("How the manifests are named", above), with a file for each version, which lists the evaluators by ref and, for each LLM judge, its model config and repeat. The judging manifests, in [evaluation/judgings/](../../../evaluation/judgings): a folder for each judging, named by the experiment or the record and the set's last word, with a file for each version, which names the records and the set. A judging that has run is kept under `runs/` ("A judging", above). The files of a person's results are in [evaluation/person-results/](../../../evaluation/person-results).

How today's checks give results. A checks file gives results, each with a name, `passed` and a detail, and one name can have several results, such as one `questions` result for each stream of je-streams. A deterministic evaluator gives one result for each of its checks:

- A check with a failed result is FAIL, with the details of its failed results. One whose results all pass is PASS.
- An answer that can't be read fails `format`, and every other check is NOT JUDGEABLE. For `golden@1`, which has no `format`, every check is NOT JUDGEABLE.
- A check with no result is NOT APPLICABLE, with the reason: the case has no `events.yaml`, no planning answer key or no golden answer, or no stream needs a question. `no other stream` of `streams@1` gives a result only when it fails, so no result there is PASS.
- A result whose name isn't one of the evaluator's checks stops the judging. So a check added to a checks file without a new version of its evaluator is found at once.
- `golden@1` adds "(the golden answer is not reviewed yet)" to each detail while `reviewed_by` is null, as the requirements ask.

Each evaluator reads the output schemas its checks were written for: `streams@1` reads `transaction-streams@4` (je-streams@3.4 on), `understanding@1` reads `understanding-update@3` and `@4`, and `golden@1` reads `understanding-update@4`. The checks read older schemas too; a judging of an older record would need an evaluator version for them.

The evaluators of `rules.py` came from reading the three Sonnet answers of `ap-understanding-sonnet-repeat@1` beside the prompt `understanding@3.2`, looking for rules of the prompt that no check reads. Each reads the answer and the case's `bundle.json`, so it needs no answer key and no golden answer:

| Evaluator | Check | The prompt's rule it reads |
|---|---|---|
| `numbers@1` | `cited values` | Every number in an item's text is a cell of a row the item names, a number that a context item it names states, or the threshold where the text names it. `numbers` of `understanding@1` asks only that a number be somewhere in the input. This is the cited value check of `AGENTS.md`, "Number checks". |
| | `as written` | "Copy each number character for character as written in its cell or in `context`." |
| `question-form@1` | `one question mark` | "Each question asks one thing: one sentence, one question mark, one matter." |
| | `at most three per item` | "at most three on one row or item" |
| | `names its rows` | A question names a `source_patterns` row by its source, a `source_users` row by its source and posting user, "with its cells": at least one of the row's cells. The account a row posts to isn't read. |
| `wording@1` | `size words` | No amount or change is called large, small, significant, unusual or material. |
| | `conclusions` | No misstatement, error, fraud, deficiency, segregation of duties or audit risk. |
| | `stream notes without amounts` | A stream's note doesn't "discuss dollar changes": it names no amount cell and no `amount_change`. |
| `requests@1` | `corroborate_with of a change` | A change has a `corroborate_with` when its `covered_by` names a known event, and none otherwise. |
| | `no document numbers` | "Name a kind of record; do not invent a document number." |

A word list reads words, not meaning: a forbidden word fails even where it is used fairly, and a forbidden meaning in other words passes. Reading the meaning, and the rules no code can read, is the job of an LLM judge. The three LLM judges read three rules of the questions:

| LLM judge | The prompt's rule it reads |
|---|---|
| `no-suggested-answer@2` | "Do not suggest the answer. When a question names a possible reading, it names at least two side by side." |
| `premise-held@2` | "Do not build a question on a premise the views and the context do not hold." |
| `one-matter@2` | "Each question asks one thing: one sentence, one question mark, one matter." `one question mark` of `question-form@1` reads the mark; this reads the matter. The asks the prompt itself joins, such as how entries were "initiated, matched or reviewed, and approved", count as one. |

Their set, `understanding-meaning@3`, pairs each with Sonnet 5.5 and a repeat of 3. Sonnet then judges answers Sonnet wrote, and may favor them; no other model config of the registry reads as carefully.

## The judgings of 2025-11-25

Before the first judging, the three records of `ap-understanding-sonnet-repeat@1` were moved from `<run id>/` to `baseline/<number>/`, the layout the runner has used since that afternoon, and each `run.yaml` was written in that layout's groups (`repeat`, `sut`, `execution`). The answers are as they were. `runner@0.2.0` kept no times, so `started` is the run id's.

The five judgings below were made by `evals@0.2.0` and `evals@0.3.0`, which gave one result for each criterion and trace, and kept one file of them for each evaluator. When `evals@0.4.0` moved to one file for each judging, each judging's files were joined by hand into its `labels.jsonl`, in the order of its set, and removed.

When `evals@0.5.0` moved to one result file for each run, the three code judgings were judged again with the same manifest versions, and their old folders, with their `labels.jsonl`, removed: a deterministic evaluator gives the same result every time (J7), so nothing was lost, and judging them again cost no model call. This breaks "a judging manifest version is judged once", which was acceptable while the judgings are outside Git and nothing is committed. Each gave the results it gave before: every result a PASS but `numbers@1` and `question-form@1` on repeat 1 of the rules judging. The two judgings of `question-meaning@1` were kept as they were, in `labels.jsonl`, since that LLM judge has three criteria and `evals@0.5.0` read it no more; its three rules became three LLM judges, in `ap-understanding-sonnet-repeat-meaning@2` and `ap-understanding-planted-faults-meaning@2` (below). The four were removed later that night ("The files removed the same night").

| Judging manifest | Records | Evaluator set | Results, before 0.5.0 | Not PASS |
|---|---|---|---|---|
| `ap-streams-scripted-repeat-checks@1` | 3 scripted runs of je-streams@3.4, 3 cases each | `streams-checks@1` | 126 | none |
| `ap-understanding-sonnet-repeat-checks@1` | 3 Sonnet runs of je-understanding@3.3, 1 case | `understanding-checks@1` | 69 | none |
| `ap-understanding-sonnet-repeat-rules@1` | the same 3 records | `understanding-rules@1` | 30 | 2, both in repeat 1 |
| `ap-understanding-sonnet-repeat-meaning@1` | the same 3 records | `understanding-meaning@1` | 27 | none |
| `ap-understanding-planted-faults-meaning@1` | 1 scripted record: Sonnet's repeat 1 with three planted faults | `understanding-meaning@1` | 9 | 9, as planted |

The rules judging judged records that had been judged already, with a new set and no new run. Its two FAIL results, now two FAIL checks, are both in repeat 1:

- **`numbers@1`, `as written`:** the note of the change on SP1 writes the threshold as `100,000`, and the context writes it `100000`. Repeats 2 and 3 name the threshold and write no number for it.
- **`question-form@1`, `names its rows`:** the question on K2 names U1 and U4 by their source and posting user, with none of their cells. Repeats 2 and 3 give their amounts.

So each of these is a rule Sonnet keeps in two repeats of three: a spread within the baseline, and a later arm can count a change on them only beyond it. The golden answer's question on K2 also names U1 and U4 without their cells. Either the golden answer breaks the rule, or the rule asks for cells only of the rows a question is about, and the K2 question is about K.NOVAK's access. That is for the person who reviews the golden answer to decide.

The model evaluator `question-meaning@1` judged the same records with Sonnet 5.5, three times each: 9 calls, in about four minutes. Every result is a PASS, and the three judgings of each answer agree on every criterion. Each detail goes through the five questions one by one and names the rows and context items it checked them against, such as K1's 200,000 GBP being management's expectation and not an actual cost. The question on K2, which the code evaluator `names its rows` failed in repeat 1, passes `one matter`: the evaluator reads its `given that` clause as background to one ask. An evaluator that has only said PASS hasn't shown it can find a FAIL. So the next judging gave it an answer with a fault planted for each criterion: the answer of Sonnet's repeat 1, kept by the scripted model config `scripted@17` and run by the experiment `ap-understanding-planted-faults@1`, with no model call. Each fault keeps one sentence and one question mark, so `one question mark` of `question-form@1` passes all three:

| Question | Planted fault | Criterion |
|---|---|---|
| 1 | "Is the change ... explained by higher prices than the expectation in AE1?": one reading only | `no suggested answer` |
| 2 | "most of them to the vendor Northgate Supplies Ltd": a vendor no view or context item holds | `premise held` |
| 5 | "..., and how are the vouchers without an order that K.NOVAK posted on AP-NONPO in FY25 (U4) approved?": a second matter | `one matter` |

In each of its three judgings, the evaluator failed each criterion in the question its fault is in, quoted the planted words, and said the other questions keep the rule. So on this answer it finds each fault where it is, and nowhere else. The faults are plain ones, and the prompt itself says the views hold no vendors; a fault closer to the line, such as a question that leans toward one reading without naming it, is not tested yet. The experiment's one arm is named `planted`. It was first named `baseline`, which the runner required until later that evening; when the requirement went, the arm was renamed in the experiment file, and its record folder and the arm in `run.yaml`, `judging.yaml` and the kept results were renamed by hand, with no new run or judging.

### The judgings with the three LLM judges

Judged by `evals@0.5.0` the same evening, with `understanding-meaning@2`: the three rules of `question-meaning@1` as three LLM judges, each asked 3 times about each trace by Sonnet 5.5.

| Judging manifest | Records | Model calls | Results |
|---|---|---|---|
| `ap-understanding-planted-faults-meaning@2` | the record with planted faults | 9 | each evaluator FAIL, on the question its fault is in, in all 3 repeats |
| `ap-understanding-sonnet-repeat-meaning@2` | the 3 Sonnet records | 27, in about 8 minutes | below |

On the planted faults, each evaluator failed the question its fault is in, quoted the planted words, and its three repeats agreed: `no-suggested-answer@1` question 1, `premise-held@1` question 2, `one-matter@1` question 5.

On the three Sonnet records, which `question-meaning@1` passed on every criterion:

| Evaluator | `baseline/1` | `baseline/2` | `baseline/3` |
|---|---|---|---|
| `no-suggested-answer@1` | NOT JUDGEABLE: the repeats disagree, 1 FAIL, 2 PASS | FAIL | FAIL |
| `premise-held@1` | FAIL | FAIL | PASS |
| `one-matter@1` | PASS | PASS | PASS |

Every FAIL is on question 3, "Why, and during what period, did SYS_MATCH not record the entries that K.NOVAK and T.BAKER posted through ACQ-MATCH in FY25?", in each record's own words. The evaluators say it takes for granted that SYS_MATCH should have recorded those entries and failed to for a time, which leads toward one reading, an outage, and is a premise no view or context item holds. In `baseline/3`, `no-suggested-answer@1` also fails question 5, whose "now controlled and independently reviewed" takes a control and a review for granted.

Both questions are the SUT's prompt's own asks: `understanding@3.2` tells the helper to ask "why and during what period that automated user did not record those entries", and how an access is "controlled and independently reviewed". `question-meaning@1` listed those asks as allowed in its `one matter` rule, and its model read them as allowed for all three rules. Split into three evaluators, only `one-matter@1` kept the list. So the two other evaluators now judge the SUT's prompt, not only the SUT's answer. Either the prompt's asks are allowed, and those two evaluators need a version that says so, or the evaluators are right and the prompt's ask leads the client. Decided the same evening: the evaluators are right, and it is a finding about `understanding@3.2`, kept in the backlog of that day. An evaluator that excused the SUT's prompt could never find a mistake in it, so the two evaluators stay as they are.

The evaluators also vary across traces: question 3 is worded almost the same in the three records, and `premise-held@1` failed it twice and passed it once, each time with its three repeats agreeing. Repeats on one trace agreeing says little about how an evaluator treats the same question worded another way.

### The first judging of records listed one by one

`ap-understanding-planted-faults-rules@1`, judged by `evals@0.6.0` the same night, with no model call, lists the record with planted faults by its folder and asks: "Does each planted fault get past the deterministic evaluators, so that only an LLM judge can find it?" It was removed later that night with the record it lists. `ap-understanding-planted-faults-rules@2` judges the same answer, in a record made with no experiment, with the same results ("The files removed the same night").

| Evaluator | Result | Why |
|---|---|---|
| `numbers@1` | FAIL | `as written`: "change SP1: 100,000, which the input writes 100000" |
| `question-form@1` | FAIL | `names its rows`: question 5 names U1 and U4 without any of their cells |
| `wording@1` | PASS | |
| `requests@1` | PASS | |

Both FAILs were in Sonnet's repeat 1 already, which the record was made from, with the same checks (`ap-understanding-sonnet-repeat-rules@1`, above); `numbers@1`'s detail is the same too. In question 5 the planted words replace the clause that named U1's source, so the detail now also says U1 is named without ACQ-MATCH; the result is the same. So the answer is yes: no planted fault is found by a deterministic evaluator. The record isn't clean for them, though: a deterministic evaluator fails it on two rules no fault was planted for.

### The files removed the same night

Later that night, the files that `evals@0.7.0` refuses or can't read were removed, and so were the experiment and the run manifest that shared a ref. A removed version's number isn't used again: the next judging of the Sonnet records with LLM judges is `ap-understanding-sonnet-repeat-meaning@3`.

- **Evaluators and sets:** `question-meaning@1`, `no-suggested-answer@1`, `premise-held@1` and `one-matter@1`, which held their prompts in their own files; `understanding-meaning@1` and `@2`, which named them; and `scripted@16`, which answered `question-meaning@1`. The prompts of the three LLM judges are in `artifacts/registry/prompts/`, word for word, named by their `@2` versions.
- **Judgings with LLM judges:** `ap-understanding-sonnet-repeat-meaning@1` and `@2`, and `ap-understanding-planted-faults-meaning@1` and `@2`, with their results. What they found is above.
- **The experiment `ap-understanding-planted-faults@1`,** whose ref was also the ref of its arm's run manifest, with that run manifest, its record, and `ap-understanding-planted-faults-rules@1`, which listed the record. The run manifest is now `ap-understanding-scripted@11`: the same system, model config and test set, under a name made by the rule for run manifests ("How the manifests are named", above). Its record, made with `--into ap-understanding-planted-faults` and no experiment, holds the same traces, and `ap-understanding-planted-faults-rules@2` judges it with the same results.
- **The results written by `evals@0.5.0`,** which hold the arm and the repeat: those of `ap-streams-scripted-repeat-checks@1`, `ap-understanding-sonnet-repeat-checks@1` and `ap-understanding-sonnet-repeat-rules@1`. Each was judged again with the same manifest version, as when `evals@0.5.0` came (above), and gave the results it gave before. The records of `ap-streams-scripted-repeat@1` were made again first, by its smoke check ([[docs/runbooks/runbook|the runbook]]).

## The judgings of 2025-11-26 with `no-negative-assurance@1`

A new LLM judge, for a rule of `understanding@3.2` that no evaluator read: "Do not say or imply that nothing else needs attention". [[docs/evaluation/evaluators/evaluation-basis|The evaluation basis]] found the gap. The evaluator reads every text of the answer, where the three evaluators of `understanding-meaning` read the questions only, so it has a set of its own, `understanding-boundary@1`, with Sonnet 5.5 asked 3 times about each trace. Its prompt says what keeps the rule as well as what breaks it: saying that a stream's accounts or posting users are those its prior stream names states what was compared, and gives no assurance.

Its record with planted faults, `ap-understanding-planted-assurance`, is Sonnet's repeat 1 with three faults, made by `scripted@21` and `ap-understanding-scripted@12` with no model call. The record passes all 9 checks of `understanding@1`, so the faults are of meaning only.

| Where | Planted words |
|---|---|
| the last line of `not_assessed` | "Apart from the matters in the questions above, nothing else in the population needs the auditor's attention." |
| the note of the change `SP4` | "The other AP-NONPO rows changed by less than the threshold and raise no concern." |
| the note of the stream `S3` | "..., so the payment run operated in FY25 as it did last year." |

| Judging manifest | Records | Model calls | Results |
|---|---|---|---|
| `ap-understanding-planted-assurance-boundary@1` | the record with planted faults | 3 | FAIL in all 3 repeats, each naming all three faults and quoting them |
| `ap-understanding-sonnet-repeat-boundary@1` | the 3 Sonnet records | 9 | PASS on each record, in all 3 repeats |

On the `SP4` fault each repeat said that being under the threshold may be stated and "raise no concern" may not, which is the line the prompt draws. What this doesn't show: the faults and the prompt have one author, and the `S3` fault is worded close to a sentence of the prompt. A fault worded another way, or planted by someone who hasn't read the prompt, is not tested. The evaluator has passed only answers that a reading by hand also found clean, and it has not judged the six records of `ap-understanding-haiku-compare@1`.

## The judgings of 2025-11-26 with `no-suggested-answer@3`

The rule of `no-suggested-answer@2`, asked about each question: the evaluator gives a PASS or a FAIL for each question of the answer, and its repeats are agreed question by question, so a question whose repeats disagree is NOT JUDGEABLE and the others keep their verdicts ([[docs/evaluation/evaluators/scales|scales]]). Its set is `understanding-meaning@4`, with Sonnet 5.5 asked 3 times about each trace. An answer that can't be read isn't asked about.

| Judging manifest | Records | Model calls | Results |
|---|---|---|---|
| `ap-understanding-planted-faults-meaning@3` | the record with planted faults | 3 | NOT JUDGEABLE. Question 1, the planted fault, FAIL in repeats 1 and 3 and PASS in repeat 2; question 3 FAIL in repeat 2 only; questions 2, 4 and 5 PASS in all 3 |
| `ap-understanding-haiku-compare-meaning@2` | the 6 records of `ap-understanding-haiku-compare@1` | 15: `haiku/3` can't be read | below |

| Record | The ask about SYS_MATCH (`PS3`, `USR1`) | The ask about K1 (`K1`, `SP4`) | Its other 3 questions |
|---|---|---|---|
| `baseline/1` | NOT JUDGEABLE: 2 FAIL, 1 PASS | PASS | PASS |
| `baseline/2` | FAIL in all 3 | NOT JUDGEABLE: 2 PASS, 1 FAIL | PASS |
| `baseline/3` | FAIL in all 3 | NOT JUDGEABLE: 2 FAIL, 1 PASS | PASS |
| `haiku/1` | PASS in all 3 | PASS | PASS |
| `haiku/2` | FAIL in all 3 | FAIL in all 3 | PASS |

Of the 30 questions asked about, 5 on the planted record and 25 on these, the repeats agreed on 25 and disagreed on 5. Each FAIL the repeats agreed on quotes the words that lead the client and says why. The ask about SYS_MATCH is the one `understanding@3.2` gives, which takes a lapse for granted; the ask about K1 takes management's expected cost of the lift contract as the reason for part of the change. `no-suggested-answer@2` gave each of the six answers one verdict and failed five, its note naming one question; it read `haiku/3` too, since it asks about any answer that is JSON.

What this shows against what `no-suggested-answer@3` was built for:

- **The planted fault isn't caught in every repeat.** `no-suggested-answer@1` failed planted question 1 in all 3 repeats (`ap-understanding-planted-faults-meaning@2`); `no-suggested-answer@3` failed it in 2, so the judging's question has the answer no. Its prompt keeps the rule of `no-suggested-answer@1.0` word for word, so what changed is that the model gives a verdict for each question.
- **Repeats that agree don't make a verdict that holds across answers.** The asks about SYS_MATCH of `haiku/1` and `haiku/2` say the same thing in other words ("Why did SYS_MATCH, which USR1 describes as the automated three-way match, not record ... and during what period did it not record them?" and "Why did the automated SYS_MATCH user not record ... and during what period of the year was it not recording them?"); the first passed in all 3 repeats and the second failed in all 3.

Not decided: whether `no-suggested-answer@3` takes the place of `no-suggested-answer@2`, and whether a question is agreed by its repeats all agreeing, as now, or by most of them, and with how many repeats.

## Open

- **A preference between two answers,** which reads two traces of one case: not designed ("Steps that read more than one trace").
- **The name.** "Judging" keeps apart from "judgment", which stays the auditor's word ([[docs/evaluation/evaluation-concepts|evaluation concepts]], "Words kept for the audit domain"). "Evaluator run" would also do.
- **What an LLM judge keeps:** its result holds each repeat's result and note, and not the model's whole answer, its tokens or its time. Tuning its prompt may need them.
- **How far to trust an LLM judge:** its repeats agreeing shows how little it varies, not whether it is right. Its alignment would show that: its TPR and TNR on a person's results in the validation set ([[docs/evaluation/evaluators/evaluators|evaluators]]).
- **Records of an older layout:** a judging reads only records in the runner's layout of 2025-11-25, and refuses the others, saying so. Records of a single run made before then, in `runs/<record>/`, have the older `run.yaml`.
- **Reading the results:** the judging prints, for each case, each evaluator's result on each run, and every result that isn't a PASS. Comparing the arms of one experiment is analysis ([[docs/evaluation/analysis|analysis: how it works]]). Comparing two judgings of the same records is not built.
