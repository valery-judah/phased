# Evaluation concepts

The evaluation's words: what each concept is called here, what stands for it in the code and the files, and which page defines it. Rewritten on 2025-11-26 around the stages of an experiment. The page of 2025-11-05 covered one run, when judging and analysis were not built; its words that changed are in "Earlier words, and what replaced them", below. The four examples at the end follow the records of one experiment through every stage. The words for the product and its data are in [[docs/domain/domain-concepts|the domain concepts]].

The companion page [evaluation-concepts.html](evaluation-concepts.html) draws the stages and steps through the four examples, in the words of this page.

## Sources

| Short name | Document | What we take from it |
|---|---|---|
| Concepts | [`wallet-evals/docs/product/concepts.md`][concepts] | the stages of execution, judgment and evaluation, and the words of a run: case execution, trajectory, case trace, execution result |
| Evidence model | [`evaluation/framework/evidence-model.md`][evidence] | the capture contract, the four questions kept apart, the label and its verdicts, measurement and comparison, and failure analysis for later |
| Conceptual model | [`evaluation/framework/conceptualization.md`][conceptual] | where evaluation sits: the question, the evaluation basis, and the SUT as a configured system |
| Automated evaluators | the owner's notes on the course reader, not published | checking an evaluator against a person: alignment, TPR and TNR, and a person's results in three sets; reference-free and reference-based evaluators; a fault of the prompt beside a fault of the model. Chapter 5 of the AI evals course reader, by Husain and Shankar |

The concepts are in the [wallet-evals](https://github.com/valery-judah/wallet-evals) repository, and the evidence model and the conceptual model are on [valery.tech](https://valery.tech/ai-engineering/evaluation/framework-v1/). The notes on automated evaluators are not published, so their links lead to this table. The words of an experiment (purpose, arm, slot, repeat) and of an analysis (case summary, condition, conclusion) are this project's own. Their sources are on the pages that define them: [[docs/evaluation/experiment-model|the experiment model]] and [[docs/evaluation/analysis-model|the analysis model]].

## The stages

An experiment goes through five stages. Each stage reads only what the stages before it kept, so a later stage can be done again without the earlier ones: a record judged again by a new evaluator, or results analysed again under new conditions, with no model woken ([[docs/evaluation/experiment-model|the experiment model]], "The stages of an experiment").

| Stage | Its question | What it produces | Who carries it out |
|---|---|---|---|
| Design | What do we need to know, and what would show it? | the experiment file, and the judging and analysis manifests | a person |
| Execution | What did the SUT do? | one record for each run, with each case's trace | the runner: `runner experiment`, `runner run` |
| Judging | Does this trace keep this check or this rule, or what number or category describes it? | results, in one result file for each run | `evaluation/evals/judging.py` |
| Analysis | What do the results say, for each case and then for each arm, and is what the question expected met? | with `--tables <experiment>`: each judging's case summaries and measurements, printed and kept nowhere. From an analysis manifest: case summaries, measurements, comparisons, each condition's result and the conclusion, kept in `runs/<experiment>@<version>/analyses/<analysis>@<version>/` | `evaluation/evals/analysis.py` |
| Finding | What do the results support, what don't they, and how far can the evaluators be trusted? | the finding of the experiment, a page in `docs/findings/` | a person, from the tables |

The conclusion belongs to analysis: code computes it from the conditions of an analysis manifest. An analysis manifest may leave the conditions out: its analysis is kept all the same, with its tables and charts, and has no conclusion. An experiment with no analysis manifest, such as one that only observes or repeats, has none either. Each experiment still ends in a finding.

The outside sources name three stages: execution, judgment and evaluation. Here the second is called judging, since "judgment" is the auditor's word, and the third is carried out as two: analysis, which code computes, and the finding, which a person writes.

```text
experiment ──names──▶ arms, a run manifest each ──each run `repeat` times──▶ runs
                                                                              │ each leaves
case ──case execution──▶ case trace ──kept in──▶ record ◀────────────────────┘
                              │ an evaluator applies its checks or its one rule, or measures
                              ▼
                           result ──kept in──▶ result file, one for each run
                              │ the repeats, then the cases, then the arms
                              ▼
     case summary ──▶ measurement ──▶ comparison ──▶ condition ──▶ conclusion ──▶ finding
```

A run only executes. Its record says what happened, never whether it was right. Judging a record later, by a new evaluator or under a changed check, never changes it, and neither does an analysis.

Guarantees and measured properties of a run fall on the line between execution and judging:

- **A guarantee is enforced during execution:** by code the runner runs, which refuses a run before it starts or fails it, such as E5 and E8 in [[docs/evaluation/experiment-guarantees|the experiment guarantees]]. Judging and analysis have guarantees of their own, J and N, which their code enforces the same way ("Words with more than one meaning").
- **A measured property is judged after the run,** by an evaluator. Code that reads a record after the run and stops nothing is a deterministic evaluator: it measures, and guarantees nothing.

## Design

What is written before anything runs.

| Word | What it is | In the code and the files | Defined in |
|---|---|---|---|
| Evaluation question | What a person needs to know. It decides what must be recorded and judged, and only then the cases and the evaluators. | `question` in an experiment file; a judging that builds an evaluator has its own, about the evaluator | [Conceptual model][m-needs]; [[docs/evaluation/experiment-model\|the experiment model]], "The question" |
| Purpose | Why an experiment is run: Observe, Repeat, Try an evaluator, Compare, Sweep, Widen or Check, in four groups (look, trust the measure, make a claim, test how far the claim holds). | no field: a comment in the experiment file, and a word of its name (`ap-understanding-sonnet-repeat`) | [[docs/evaluation/experiment-model\|the experiment model]], "Why we run" |
| Evaluation basis | The stated expectations that checks and rules are drawn from. The evaluation does not invent them: the specialist and the auditor supply them. | for `je-understanding`: [[docs/evaluation/evaluators/evaluation-basis\|the evaluation basis]], which maps each requirement to the rule of the prompt and the check that read it | [Conceptual model][m-connects] |
| Experiment | Several runs and the question they answer. | `Experiment`; `evaluation/experiments/<name>/<version>.yaml`; `runner experiment <ref>` | [[docs/evaluation/experiment-model\|the experiment model]] |
| Arm | One side of an experiment: a run manifest, under a name such as `baseline` or `candidate`. An experiment may have one arm. | `arms`, arm name to run manifest ref | the same, "The experiment file" |
| Baseline | The arm the other arms are compared with. The runner gives no arm name a meaning: the analysis manifest says which arm it is. By custom that arm is named `baseline`. | `baseline` in an analysis manifest | [[docs/evaluation/analysis-model\|the analysis model]], "Decisions, and why" |
| Slot | One field of a run manifest that names what runs: `system`, `model` or `testset`. The arms of one experiment differ in one slot at most. The environment is no slot: every arm of an experiment names the same one. | `Slot`; checked by `check_arms` | [[docs/evaluation/experiment-model\|the experiment model]], "Every change replaces one ref" |
| Run manifest | What one run runs: the environment by name, and the system, the model config and the test set by ref. It has no parameters, so every run of it runs the same plan. | `RunManifest`; `artifacts/run-manifests/<name>/<version>.yaml` | [[docs/evaluation/run-model\|the run model]] |
| Test set | An ordered list of cases, by ref. | `TestSet`; `artifacts/registry/testsets/` | the same |
| Case | One test situation, and a specification: its inputs (the population and the context), and beside them its references, which the SUT never sees. It is not an execution. Every case here is standalone: one bundle goes in, and nobody steps in during the run. | `Case`; `data/cases/<name>/<version>/bundle.json` | [Concepts][c-case], [Evidence model][e-case]; [[docs/evaluation/test-data\|the test data]] |
| Artifact, ref, registry | Anything kept so it can be found again, its name and version (`name@version`), and the place that holds one kind. A version never changes. | a ref type for each kind (`SystemRef`, `EvaluatorRef`); `artifacts/registry/` | [[docs/var/artifacts\|the artifacts]] |

## Execution

What the runner does, and what it leaves. It decides nothing about correctness.

| Word | What it is | In the code and the files | Defined in |
|---|---|---|---|
| SUT (the system under test) | What a run invokes: the system, the model config and the engine, in one environment. Changing any of them tests another setup. The system's ref is the SUT's version; the rest is its configuration. The record names the engine that ran, the installed one. A system names only the oldest engine it runs on (`phased@0.13.0` for `je-understanding@3.3`), and the runner refuses an older one, so no manifest pins the engine and no arm can change it. An edit to the engine's code made without a new version shows in the record's `digests.code`, since `runner@0.8.0`. | `sut` in `run.yaml`: `system`, `model`, `engine`, `environment`; `digests.code` | [Concepts][c-run], [Conceptual model][m-system]; [[docs/evaluation/run-model\|the run model]] |
| Run | One execution of a run manifest: the SUT on every case of one test set. Also called an invocation of the SUT. In an experiment it is one repeat of one arm. | `RunId`; `runner run <ref>` | [Concepts][c-run], [Evidence model][e-execution]; [[docs/evaluation/run-model\|the run model]] |
| Repeat | One run of an arm, known by its number, and the count of such runs for each arm. One repeat is a whole run: every case of the test set, with its own run id and record. | `repeat: 3` in an experiment; `Repeat`, and `repeat` in `run.yaml`: `experiment`, `arm`, `number` | [[docs/evaluation/experiment-model\|the experiment model]], "What a repeat is" |
| Case execution | One case, carried out by the engine with the model. | `execute_case` | [Concepts][c-case-execution] |
| Trajectory | Everything that happened in a case execution, including what nothing records, such as the tokens and the server that answered. It is what happened, never a file. | none: never stored | [Concepts][c-trajectory], [Evidence model][e-trajectory] |
| Case trace | What was recorded of one case execution: for each phase, the message it was sent and its answer. It is never a complete account of the trajectory, and it holds no result. | `<case>@<version>/<phase>.sent.md` and `<phase>.md`, or `<phase>.json`; `Trace` in `evaluation/` | [Concepts][c-trace], [Evidence model][e-trace] |
| Record | What a run leaves behind: `run.yaml` and every case's trace. The sources call it the execution result; it is also the invocation result. A record is not an experiment's result: it holds what one run did. | `RunRecord`; `runs/<record>/`, or `runs/<experiment>@<version>/<arm>/<number>/` | [Concepts][c-result]; [[docs/evaluation/run-model\|the run model]] |
| Provenance | The ref of every artifact a run used, in its record, and since `runner@0.8.0` the digest beside each. | `run.yaml` | [[docs/evaluation/experiment-guarantees\|the experiment guarantees]] |
| Execution status | What happened to the run mechanically: `running`, then `completed`, `interrupted`, `timed-out` or `aborted`. It says nothing of whether the answers were acceptable. | `execution.status` in `run.yaml` (`ExecutionStatus`) | [Evidence model][e-execution] |
| Capture contract | What every completed record must hold: `run.yaml`, and every phase's message and answer for every case. | checked after every completed run (E8) | [Evidence model][e-capture]; [[docs/evaluation/run-model\|the run model]], "The capture contract" |
| Capture status | Whether a record holds everything the capture contract asks for, and if not, what it lacks. A question apart from the execution status. | `env.capture(run_id)`, a `Capture`; printed as `capture: complete` | [Evidence model][e-statuses] |

## Judging

What reads the records and gives results, one case trace at a time. All of it is defined in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], unless a row names another page. The scales other than the verdict, and the item, are designed in [[docs/evaluation/evaluators/scales|scales]]. They are in the code since 2025-11-26, and the first judgings with a category evaluator and a number evaluator, the `-measures@1` judgings, ran the same night.

| Word | What it is | In the code and the files | The sources' word |
|---|---|---|---|
| Judging | One evaluator set applied to records: every evaluator of the set on every case trace. A judging manifest says which records and which set, and one version of it is judged once. It is also how an evaluator is built and tried, on records chosen for the evaluator. | `JudgingManifest`, `evaluation/judgings/<name>/<version>.yaml`; `judging.py <ref>`; its record: `judging.yaml` (`JudgingRecord`) and the result files | judgment, the stage ([Concepts][c-boundary]) |
| Evaluator | What reads one case trace and gives one result for it. It never changes the trace, and it never reads another trace or another result. The pages, the code and the files all say evaluator, and an LLM judge is one kind of evaluator. Why evaluators are needed, their kinds, and how an evaluator can be wrong: [[docs/evaluation/evaluators/evaluators\|evaluators]]. | `Evaluator`, `EvaluatorRef`; `artifacts/registry/evaluators/`; `kind: evaluator` | evaluator ([Evidence model][e-reusable]; [Automated evaluators][automated]), judge ([Concepts][c-judge]) |
| Deterministic evaluator | An evaluator that is code. No file holds it: its ref, what it gives and its references are in its code. One that gives verdicts runs several named checks, and its result is theirs in common. One that gives numbers or categories measures the answer and applies no rule: it has no checks and no result in common, since nobody has said which number or category is a pass ([[docs/evaluation/evaluators/scales\|scales]]). | `Evaluator`; verdicts in `evaluation/evals/evaluators.py` and `evaluation/evals/rules.py`, such as `golden@1`; numbers and categories in `evaluation/evals/measures.py`, `question-load@1` and `question-opening@1` | |
| LLM judge | An evaluator that is a model asked one rule, from the prompt its file names. It is asked about each trace several times, and its result is the one all its answers give. It gives verdicts: one for the trace, or, when its file says `asks: question`, one for each question. | `EvaluatorFile`, `artifacts/registry/evaluators/<name>/<version>.yaml`, such as `one-matter@2`, and `no-suggested-answer@3` for each question | |
| Check | One named test inside a deterministic evaluator that gives verdicts, with its own result and a detail that says what it found. | `Check`; written `numbers@1/as written` | evaluation criterion |
| Rule | What an LLM judge is asked: one rule, in its prompt, most often a rule of the SUT's prompt. A second rule is a second evaluator. | the evaluator's prompt, `artifacts/registry/prompts/<name>/<version>.md` | evaluation criterion |
| Evaluation criterion | The sources' word for what an evaluator applies to a trace. Here it is a check or a rule. Always written in full: a criterion alone, such as a materiality threshold, is the SUT's. | none | [Concepts][c-criterion], [Evidence model][e-reusable] |
| Reference | A file of the case's version that an evaluator compares the trace with. An evaluator names its references. The SUT sees none of them but the case's own inputs (E7 in [[docs/evaluation/experiment-guarantees\|the experiment guarantees]]). | `Evaluator.references`: `bundle.json`, `answer_key.json`, `events.yaml`, `golden/golden.json` | |
| Answer key | A reference that holds what the maker of the case knows about it, written when the case is built: which activity posted each entry, and from that the streams, what explains each change, and the questions that fit. | `answer_key.json` of a simulated case; `events.yaml` of a case built from events | |
| Golden answer | A reference that holds the whole answer the SUT's prompt asks for on one case, with the result of each stage of the prompt, so a run is compared stage by stage. It says whether an auditor has reviewed it. | `golden/` in the case's folder, built by `evaluation/forward/golden_understanding.py`; `reviewed_by` | |
| Result | What an evaluator gives for one case trace, on the evaluator's scale. A case trace has one result for each evaluator, and several evaluators can disagree on one trace. It is kept in the run's result file, with the run, the case and the evaluator it belongs to. | `EvaluatorResult`: a `VerdictResult`, a `CategoryResult` or a `NumberResult`, told apart by `scale` | label ([Evidence model][e-reusable]), judgment ([Concepts][c-judgment]) |
| Scale | What an evaluator's values are: verdicts, categories or numbers. An evaluator's version fixes it. | `Scale`; `scale` in a result | |
| What an evaluator gives | An evaluator's scale, with a category evaluator's categories or a number evaluator's units. It is part of the evaluator's version, and `judging.yaml` copies it, so an analysis knows each evaluator's scale before it reads a value. | `Gives` | |
| Verdict | PASS or FAIL: the two values that are about the SUT, and the only scale with a better end. A verdict evaluator's result has its checks, or an LLM judge's note and its repeats. | `VerdictResult`; the type `Verdict` names PASS, FAIL and the two results with no value | [Evidence model][e-judgment] |
| Category | One of a closed set that the evaluator's version names, with no order and no pass mark, such as the way a question opens. It becomes a verdict only where the SUT's prompt says which category breaks a rule. | `CategoryResult`, `CategoryItem`; `question-opening@1` | |
| Number | A count in its unit, such as questions or words. Neither end is better unless the SUT's prompt says so. | `NumberResult`, with its `values`; `question-load@1` | |
| Item | A part of the answer that an evaluator reads one by one, such as a question or a change. An evaluator gives a value for the trace or for each item. An item is kept under its place ("question 5") with the ids of the input it is about, and an analysis pairs the items of two repeats or two arms by those ids, never by place. | `Item`, `CategoryItem`, with `about`; `items` in a result | |
| No value | NOT JUDGEABLE or NOT APPLICABLE: what an evaluator gives in place of a value. Neither is on a scale: a number is never 0 in their place, and neither is one of an evaluator's categories. | `NoValue` | |
| NOT JUDGEABLE | A result that is not about the SUT's answer: the trace can't support a result, or the evaluator can't give one. It has three uses today, listed in "Open". A missing or unclear check is a problem of definition, never NOT JUDGEABLE. | `Verdict` | [Evidence model][e-judgment], [Conceptual model][m-e3] |
| NOT APPLICABLE | The check doesn't apply to the case, such as a comparison with a golden answer the case doesn't have. It is about the case and the check; NOT JUDGEABLE is about the trace or the evaluator. | `Verdict` | |
| Result in common | The result of several parts, by one rule at every level (an evaluator's checks, a case's evaluators, a run's cases): FAIL if any part fails; else NOT JUDGEABLE if any part is; else PASS, unless every part is NOT APPLICABLE. | `common` | |
| Judgeability | Whether the trace holds enough for this check. One of four questions kept apart: the execution status, the capture status, judgeability and the result. A run can complete and meet its capture contract and still not be judgeable by a check that needs what the contract did not ask for. | a NOT JUDGEABLE result | [Evidence model][e-statuses] |
| Result file | One file for each run, from the whole evaluator set: the run's result, each case's, and each evaluator's on each case. It is kept beside the records, never in them, and names the run it judged. | `RunResult`; `<arm>/<number>.json`, or `<record>.json` | |
| Evaluator set | The evaluators that go together, by ref. An LLM judge's entry also names its model config and how many times it is asked about each trace. | `EvaluatorSet`; `artifacts/registry/evaluator-sets/<name>/<version>.yaml` | |
| Planted fault | A fault written into a scripted answer on purpose, to see whether the evaluator it was planted for fails it. | a scripted model config's answers, and a record made from them | [[docs/protocols/check-an-evaluator\|check an evaluator]] |
| Reference-free evaluator | An evaluator that needs no right answer: it reads the answer against the input, or by itself, so it can read any case. | `Evaluator.reference_based` false; `numbers@1`, `question-form@2`, `wording@1`, `requests@1`, `question-load@1`, `question-opening@1`, every LLM judge; the checks of `understanding@1` that don't start with `key:` | reference-free metric ([Automated evaluators][automated], 5.1) |
| Reference-based evaluator | An evaluator that compares the answer with what the maker of the case wrote as right: the answer key or the golden answer. It reads only cases that have one, and says no more than that reference does. | `Evaluator.reference_based`, with its right answers in `answers`; `streams@1`, `golden@1`; the `key:` checks of `understanding@1` | reference-based metric ([Automated evaluators][automated], 5.1) |
| Alignment | An evaluator's agreement with a person who knows the domain, on traces both have judged, measured by its TPR and its TNR, kept apart. Defined in [[docs/evaluation/evaluators/evaluators\|evaluators]]. | `evaluation/evals/alignment.py`, which prints it for each evaluator and set | alignment ([Automated evaluators][automated], 5.4 to 5.5) |
| False PASS, false FAIL | An evaluator's PASS on a trace the person fails, and its FAIL on a trace the person passes. | listed by `evaluation/evals/alignment.py` | false pass, false fail ([Automated evaluators][automated], 5.5) |
| TPR, TNR | Of the traces a person passes, the share the evaluator passes too (true positive rate, PASS counted as the positive); of the traces a person fails, the share the evaluator fails too (true negative rate). A low TNR means false PASSes. | printed by `evaluation/evals/alignment.py` | TPR, TNR ([Automated evaluators][automated], 5.5) |
| Examples, tuning set, validation set | A person's results for one evaluator, in three sets that share no trace: the few traces the evaluator's prompt may show, the traces it is run on after each change to its prompt, and the traces held back to measure its TPR and TNR once its prompt is final. Never "test set", which is the SUT's cases. | `set` of each result in `evaluation/person-results/<name>/<version>.yaml`: `examples`, `tuning`, `validation` | training, development and test set ([Automated evaluators][automated], 5.4) |
| File of a person's results | The results a person gives traces on evaluators' rules, with who gave them and when: for each, the record, the case, the evaluator's name with no version, the item when it judges one, the set, and PASS or FAIL with a note. Planted faults are kept the same way. | `PersonResults`, `PersonResultsRef`; `evaluation/person-results/<name>/<version>.yaml`, such as `understanding-planted@1` | human labels ([Automated evaluators][automated], 5.4) |
| Fault of the prompt, fault of the model | A fault of the answer that the SUT's prompt causes, by being unclear or by asking for it, and a fault the model makes where the prompt is clear. The first is fixed in the prompt; an evaluator is built for the second. | none | specification failure, generalization failure ([Automated evaluators][automated], 5.1) |

## Analysis

What sums the results of an experiment's judgings up, in a fixed order (the repeats of a case, then the cases of an arm, then two arms side by side), and answers the experiment's question with a conclusion when an analysis manifest sets conditions. It calls no model and starts no run. All of it is defined in [[docs/evaluation/analysis|analysis: how it works]], and reasoned in [[docs/evaluation/analysis-model|the analysis model]].

| Word | What it is | In the code and the files | The sources' word |
|---|---|---|---|
| Analysis | The stage, and one carrying out of an analysis manifest, which names an experiment and the judgings to read, and, when it has them, the baseline, the rule that counts a change and the conditions. One version of a manifest is analysed once, and its analysis is kept. The tables alone, for every judging of an experiment, are printed and kept nowhere. | `AnalysisManifest`, `evaluation/analyses/<name>/<version>.yaml`; `analysis.py <ref>`, kept as `analysis.yaml`, `result.json` and `charts.html`; `analysis.py --tables <experiment>` for the tables alone | evaluation, the stage ([Concepts][c-boundary]) |
| Observation | The lowest level of an analysis: one evaluator's result, or one check's, on one case trace of one repeat of one arm. | `Observation` | |
| Case summary | The repeats of one case in one arm, for one evaluator or check: all pass, all fail, mixed, incomplete or not applicable. The case is the unit: three repeats of a case are three looks at one case. | `CaseSummary`, `Agreement` | |
| Measurement | A summary over the cases of one arm, for one evaluator or check: how many cases are all pass, all fail or mixed. It is made from case summaries, never from observations. The share of cases that are all pass is what τ-bench calls pass^k. | `Measurement` | measurement ([Evidence model][e-reusable]) |
| Spread | How much the results of one arm's repeats differ with nothing changed. It shows as a mixed case summary. | `mixed`; `within the spread` | |
| Comparison | An arm beside the baseline, case by case: improved, worsened, the same, within the spread or undetermined. A change counts only where it is bigger than the spread. | `Comparison`, `Change` | comparison ([Evidence model][e-reusable]) |
| Rule that counts a change | How a comparison decides that a case changed. The one rule today, `ranges@1`: every repeat of each arm agrees, and the two arms differ. | `rule` in an analysis manifest; `Rule` | |
| Condition | One thing the experiment's question expects of one evaluator or check: `stable` or `all pass` of one arm, or `improved`, `not worsened` or `unchanged` against the baseline. It is met, opposite, neither or undetermined. Conditions are written before the runs; a manifest written after the results were read says `exploratory: true`. The word is "condition" since a criterion is what an evaluator applies. | `conditions` in an analysis manifest: `reads`, `expect`; `Condition`, `Outcome` | finding rule, in the framework's page on judgment and findings since 2025-11-25 |
| Conclusion | The answer the conditions give, one word: undetermined if any condition is undetermined; else contradicted if any is opposite; else supported if every one is met; else inconclusive. An analysis manifest with no conditions gives none, and its analysis ends in its tables and charts; an experiment with no analysis manifest has none either. | `Conclusion`; `result.json` in `runs/<experiment>@<version>/analyses/<analysis>@<version>/` | |

## Finding

What a person writes from the tables of the analysis, and what is done with it. Each experiment ends in a finding, with a conclusion or without one.

| Word | What it is | In the code and the files | The sources' word |
|---|---|---|---|
| Finding of an experiment | The experiment's result, in words: what the results support, what they don't, and how far the evaluators can be trusted. A person writes it from the tables. Written out as "the finding of an experiment", never the bare word, which is the audit domain's ("Words kept for the audit domain"). | a page, `docs/findings/<experiment>@<version>.md`; no type | finding ([Evidence model][e-decision]); evaluation result ([Concepts][c-eval-result]) |
| Decision | What the responsible people choose to do with a finding. It is theirs, and no file here holds one yet. | a row of the finding's page | [Evidence model][e-decision] |

"The experiment's result" always means the finding, with its conclusion when it has one. The records are what the runs left, and the result files are what the evaluators gave: neither is the experiment's result.

## Words with more than one meaning

Each of these names several things in the pages and the code. The first meaning is the one the bare word has; write the others out in full.

| Word | The bare word | Also, written out |
|---|---|---|
| repeat | one run of an arm, and the count of them | "an LLM judge's repeats": how many times it is asked about one trace, and those answers (`repeat` in an evaluator set's entry) |
| record | a run's record: `run.yaml` and the case traces | "a judging's record": `judging.yaml` and its result files; "an analysis's record": `analysis.yaml`, `result.json` and `charts.html` |
| result | an evaluator's result on one case trace | "a check's result"; "a condition's result" (met, opposite, neither, undetermined); "the experiment's result", its finding |
| check | one named test inside a deterministic evaluator | "the capture check" and other code that runs during a run, which enforces a guarantee; "Check", the purpose of an experiment; "the number checks" of `AGENTS.md` |
| rule | what an LLM judge is asked | "a rule of the prompt", the SUT's; "the rule that counts a change" (`ranges@1`); "the rule for a result in common"; "the rule of a name" or "of a version", what text a name or a version may hold (`NAME_RULE`, `VERSION_RULE` and the `RULE` of each `Text` type in `execution/artifacts/artifacts.py`) |
| reference | a file of the case that an evaluator compares a trace with | "ref", never "reference", for `name@version`; "the reference answer", a scripted model's answer in `ap-understanding-scripted-compare@1` |
| summary | a case summary | the grid a judging prints |
| stage | a stage of an experiment | "Stage 1" to "Stage 4" of the prompt of `je-understanding`; the stages in time of an audit are its phases ([[docs/domain/domain-concepts\|the domain concepts]]) |
| comparison | an arm beside the baseline, in an analysis | a check of `golden@1` that compares one stage with the golden answer |
| guarantee | a property of runs, records, result files or analyses that the runner's, judging's or analysis's code enforces: E1 to E8 in [[docs/evaluation/experiment-guarantees\|the experiment guarantees]], J1 to J10 in [[docs/evaluation/evaluators/evaluator-requirements\|the evaluator requirements]], N1 to N9 in [[docs/evaluation/analysis-model\|the analysis model]] | "a guarantee of the system", in [[docs/product/assurance-framing\|the assurance framing]], section 6: an automated control that runs on every run of the system and keeps one invariant, by preventing its failure, or by detecting the failure and rejecting the case or repairing the answer. By that meaning two guarantees hold today, both on the input |
| measurement, measure | a measurement: a summary over the cases of one arm, for one evaluator or check (`Measurement` in `evaluation/evals/analysis.py`) | "an evaluator that measures": one that gives numbers or categories and applies no rule (`evaluation/evals/measures.py`, the evaluator set `understanding-measures@1`); "a measure of a view": a number a view adds up, the amount or the count of entries (`measure` of a column in `je-population@5`, [[docs/domain/domain-concepts\|the domain concepts]]) |
| alignment | an evaluator's agreement with a person, by its TPR and TNR (`evaluation/evals/alignment.py`) | "structural alignment", or "structural process alignment", of the prompt `understanding@3.2`: how a stream this year stands against its prior stream, which [[docs/domain/domain-concepts\|the domain concepts]] calls fit |
| coverage | a change's coverage, in the answer of `je-understanding`: whether the context explains the change, `covered`, `partly_covered` or `not_covered` (`coverage` in `understanding-update@4`) | "the limits of coverage", in [[docs/product/framing\|the framing]] and [[docs/evaluation/test-data\|the test data]]: what part of the population the helper reviewed, and what it says it did not assess; "observation coverage" (B1 of the framing): how many of the observations an auditor considers relevant the helper finds. How far evaluators read a requirement is "how far" in [[docs/evaluation/evaluators/evaluation-basis\|the evaluation basis]], never coverage |

## Words kept for the audit domain

The SUT and the auditor already use these words, so the evaluation does not use them bare:

| Word | What it means in the audit domain | The evaluation says |
|---|---|---|
| evidence | audit evidence. A case's ledger input is the population, which is no evidence on its own | trace, record, result |
| judgment | the auditor's | judging, for the stage; result, for what an evaluator gives |
| assessment | the auditor's risk assessment; the prompt of `je-understanding` calls its work part of the risk assessment procedures of ISA 315 | result |
| criterion | an audit criterion, such as a materiality threshold | check, rule, or evaluation criterion in full |
| expectation | an item of the auditor's understanding from last year, or an amount predicted before comparing | what a condition expects (`expect`) |
| finding | an audit finding; also the field `finding` of the answer key of `ap-fictitious-vendor-fy25`, which names what the lines show for a vendor | the finding of an experiment, never the bare word |
| observation | a kind of audit evidence: watching a process or a procedure as it is done. In [[docs/product/framing\|the framing]] and [[docs/evaluation/test-data\|the test data]], also something the helper notices in the views and points the auditor to, such as the 7 observations an auditor would consider relevant that a case plants | an observation of an analysis; for the plain meaning, what the trace shows |

"Judge" was on this list until this page was rewritten, as too close to the auditor's judgment. From `evals@0.5.0` to 2025-11-26 the pages said judge for every evaluator; since then they say evaluator, which stays clear of "judgment", and keep "LLM judge" for the model kind and "judging" for the stage.

## Earlier words, and what replaced them

The page of 2025-11-05 and the outside sources use these:

| Earlier word | Now | Why |
|---|---|---|
| label | result | the code and the result files say `result` since `evals@0.5.0` |
| verdict, for all four values | result; a verdict is PASS or FAIL, one of three scales | NOT JUDGEABLE and NOT APPLICABLE are on no scale |
| judge, for every kind | evaluator; LLM judge for the model kind | the pages said judge from `evals@0.5.0` to 2025-11-26. Evaluator is the word of the chapter on automated evaluators and of the evidence model for code, models and people alike, and the code and the files already said it, so no versioned file changed. `JudgeRef` became `EvaluatorRef` |
| judgment, the stage | judging | "judgment" is the auditor's |
| evaluation, the stage | analysis, then the finding | analysis computes, ending in the conclusion when the question sets conditions, and a person writes the finding |
| evaluation result | the finding of an experiment, with its conclusion | two things are produced, one computed and one written |
| evaluation criterion, in most places | check, or rule | a deterministic evaluator applies several checks, an LLM judge one rule |
| human labels, a person's labels | a person's results | "label" was replaced by "result" with `evals@0.5.0` |
| code-based evaluator, LLM-as-Evaluator | deterministic evaluator, LLM judge | the pages' words since `evals@0.5.0` |
| training, development and test set, of an evaluator | examples, tuning set, validation set | "test set" is the SUT's cases, in `artifacts/registry/testsets/` |
| specification failure, generalization failure | fault of the prompt, fault of the model | plain words for what each failure is of |
| absolute evaluator | reference-free evaluator | an evaluator that reads one trace and needs no right answer; the two words named the same evaluators, and the page named after the first became [[docs/evaluation/evaluators/scales\|scales]] on 2025-11-26 |

No page says "label" for an evaluator's result any more; the one file name that did, `labels.jsonl` of `evals@0.4.0`, is in the history of [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]. [[docs/evaluation/test-data|The test data]] called a case's references its "oracle"; since 2025-11-26 it says references.

## Later, at another level

- **A person as an evaluator,** such as the specialist who reviews a golden answer, and a preference between two answers of one case. Neither is designed ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Steps that read more than one trace" and "Open").
- **Execution modes** ([Concepts, "Standalone"][c-standalone]): standalone, fixed sequence and response-adaptive. Every case here is standalone. Needed only if a participant, such as a simulated auditor, ever answers the SUT; then what the participant sees and what an evaluator sees must be kept apart too.
- **Production sample** ([Evidence model][e-sample]): live executions chosen for review. We have no live use.
- **Failure analysis** ([Evidence model][e-failure]): failure incident, category, taxonomy and failure model; operational failure mode (PRESENT, ABSENT); cause hypothesis and root cause.
- **The wider frame** ([Conceptual model][conceptual]): product context and production commitments ([product intent][m-product]), the [evaluation goals E1-E6][m-goals], and the [three feedback routes][m-routes] (product improvement, evaluation knowledge, evaluation infrastructure).

## Open

- **The references have more names than kinds.** The pages say answer key, golden answer, golden truth, reference answer, right answer, expected answers and oracle. This page keeps three words: reference, answer key and golden answer. Not decided: which reference an evaluator follows where two disagree. For `ap-fictitious-vendor-fy25@10` the answer key and the golden answer differ on `SP1` and `SP6`, and the answer key has a coverage value, `follows`, that the prompt and [[docs/domain/domain-concepts|the domain concepts]] don't have.
- **The evaluation basis is written down for one system.** [[docs/evaluation/evaluators/evaluation-basis|The evaluation basis]] of `je-understanding` says, for each thing the helper must do or must never do, which evaluator reads it and which none does. No auditor has confirmed its requirements, and `je-streams` has no such page.
- **NOT JUDGEABLE has three uses,** and the code handles each its own way:
  - **The trace lacks what a check needs.** The type `Verdict` allows it, and no evaluator gives it for that reason today: an evaluator that can't judge a record says so before any judging, and the judging is refused (J5); an answer file that is missing is read as one that can't be read. Analysis would keep such a result as a missing value.
  - **An LLM judge's repeats disagree.** Its result on the trace is NOT JUDGEABLE, with a note on how the repeats split; with `asks: question`, each question's result is (`agreed` and `agreed_by_question` in `evaluation/evals/models.py`). An LLM judge's own answer that can't be read is NOT JUDGEABLE too. Analysis keeps both as missing values.
  - **The SUT's answer can't be read.** Most evaluators record NOT JUDGEABLE with the detail or note UNREADABLE. `understanding@1` and `streams@1` fail their check `format` and record their other checks so. An LLM judge asked about the trace reads any answer that is JSON, so it judged `haiku/3`, whose answer doesn't match its schema. `evaluation/evals/analysis.py` counts a verdict that is NOT JUDGEABLE with UNREADABLE as a FAIL, and keeps a number or a category of such an answer as a missing value.
  - The evaluation framework gives the disagreement of repeats its own status, `disagreed`, counted apart in every measurement ([Judgment and findings, "Raw results, labels, and disagreement"][j-disagreement]). This project hasn't adopted it.
- **One word left in the kept files:** a result file lists each evaluator's result under `judges`, and an analysis's `result.json` names it as `judge`. Both are in records already kept, so they stay.
- **"Reference" means two things:** in "reference-based" it is a right answer (the answer key or the golden answer), and in an evaluator's `references` it is any file of the case it reads, `bundle.json` included. `Evaluator.answers` names the first kind.
- **"Repeat" for an LLM judge.** The same word as an arm's repeat, for another thing. A word of its own would end the need to write it out.
- **The capture status of any record,** not only right after a completed run, is shown by nothing yet; a command such as `runner record <run id>` would show it.
- **The words for statistics over repeats** that [[docs/adr/0001-running-one-plan-several-times|ADR 0001]] uses: of them only the spread is in the code.

## Examples, on the records of one experiment

Four examples follow one case, `ap-fictitious-vendor-fy25@10`, through every concept above, on the records of one experiment, `ap-understanding-haiku-compare@1`: from one run to the experiment's result. They use real records and real result files only. The same four, to step through and try, are in [evaluation-concepts.html](evaluation-concepts.html). It ends in a sandbox, where the reader adds repeats that are made up.

The experiment asks: "Does je-understanding@3.3 on Haiku 5.5 keep every check and rule it keeps on Sonnet 5.5?" It has two arms and runs each three times, the arms taking turns. Its six records were made on 2025-11-25 (their run ids are in UTC, already 2025-11-26), and are in `runs/ap-understanding-haiku-compare@1/`, one of the experiments published in Git:

| Record | Run | Model config | Seconds |
|---|---|---|---|
| `baseline/1` | `20251126T021532Z-a1af38` | `sonnet-5.5-claude-code@2`: Sonnet 5.5 through Claude Code, at effort medium | 41.7 |
| `haiku/1` | `20251126T021613Z-7a1c1a` | `haiku-5.5-claude-code@3`: Haiku 5.5 through Claude Code, at effort medium | 58.2 |
| `baseline/2` | `20251126T021712Z-7d866d` | Sonnet | 44.7 |
| `haiku/2` | `20251126T021756Z-814d67` | Haiku | 55.2 |
| `baseline/3` | `20251126T021851Z-49e426` | Sonnet | 42.0 |
| `haiku/3` | `20251126T021934Z-9d9f22` | Haiku | 13.9 |

### 1. One run, from its manifest to its record (execution)

`task runner:experiment -- ap-understanding-haiku-compare@1`, from `execution/runner/`, made the six runs. The concepts appear in the order the first of them, `baseline/1`, meets them:

| Concept | In this run |
|---|---|
| Experiment, arm, repeat | `ap-understanding-haiku-compare@1` names two arms, `baseline` and `haiku`, each a run manifest, and `repeat: 3`. This run is repeat 1 of `baseline`. |
| Run manifest | `ap-understanding-sonnet-claude-code@11` names the environment `local`, the system `je-understanding@3.3`, the model config `sonnet-5.5-claude-code@2` and the test set `ap-understanding@3.2`. It is one fixed point: each start makes another run with another id, as repeats 2 and 3 did. |
| The SUT: its version | `je-understanding@3.3`: one phase, `understanding`, which names its prompt `understanding@3.2` and receives the population's scope and views and the context. Its inputs must fit `je-population@5` and `audit-context@3`, and its answer `understanding-update@4`. It names no model and no file location. |
| The SUT: its configuration | What the runner handed in: the model config `sonnet-5.5-claude-code@2`, the engine `phased@0.18.0` and the environment `local`. The system names `phased@0.13.0`, the oldest engine it runs on; the record names the one that ran. |
| Case | `ap-fictitious-vendor-fy25@10`, the only case of `ap-understanding@3.2`. Its inputs, in `bundle.json`, are the `population` of the account Accounts payable of Calder Distribution Ltd, FY25 against FY24, in GBP (its scope, seven views and 600 lines), and the `context`: the objective, four prior streams, two controls, six users and roles, one analytical expectation, two known events and one parameter, an investigation threshold of 100,000 GBP. Beside `bundle.json` are its references, `answer_key.json` and the golden answer in `golden/`, which no run is sent. It is a specification: nothing in it says how any run went. |
| Run | `20251126T021532Z-a1af38`, the id the runner made for this run, in UTC. It is the key of the record. |
| Case execution | The engine sends the phase `understanding` its message and gets an answer. The message holds what `receives` names, each between tags: `<population.scope>`, `<population.views>` and `<context>`. The lines are not sent. |
| Trajectory | Everything that happened, including what no file keeps: the tokens, the model id the server reports, and why the answer stopped. Of the time, the record keeps how long the phase waited for its answer: 41.7 seconds. |
| Case trace | `ap-fictitious-vendor-fy25@10/`, two files: `understanding.sent.md` (15,762 bytes), the message, and `understanding.json` (6,926 bytes), the answer, in JSON since the system names an output format. |
| Record (the execution result) | `runs/ap-understanding-haiku-compare@1/baseline/1/`: `run.yaml` and the case trace. |
| Provenance | `run.yaml`, below: the ref of every artifact the run used. A record made since `runner@0.8.0` also keeps the digest beside each ref (`digests`). |
| Execution status | `completed`: the run reached its end. It says nothing of whether the answer is right. |
| Capture contract, capture status | As the run ended, the runner checked the record against the contract and printed `capture: complete`: `run.yaml` reads as a `RunRecord`, and the one phase has both its files. A record that lacked one would have failed the run and stopped the experiment. |

```yaml
run: 20251126T021532Z-a1af38
manifest: ap-understanding-sonnet-claude-code@11
repeat:
  experiment: ap-understanding-haiku-compare@1
  arm: baseline
  number: 1
sut:
  system: je-understanding@3.3
  model: sonnet-5.5-claude-code@2
  engine: phased@0.18.0
  environment: local
testset: ap-understanding@3.2
cases:
- ap-fictitious-vendor-fy25@10
runner: runner@0.6.1
python: python@3.12.11
execution:
  status: completed
  started: '2025-11-26T02:15:32Z'
  ended: '2025-11-26T02:16:13Z'
  phases:
  - case: ap-fictitious-vendor-fy25@10
    phase: understanding
    seconds: 41.7
```

Nothing in the record is a result. It says what ran and how the run ended. Whether the answer is right is the question of example 3, and the answer to it is kept elsewhere.

### 2. A run that completes and can't be read: four questions, four answers

`haiku/3`, run `20251126T021934Z-9d9f22`, was the fastest of the six: 13.9 seconds. Its `run.yaml` says `status: completed`, and its trace holds both files, so the runner printed `capture: complete`. Its answer is JSON, but its last key is `" not_assessed"`, with a space before the name, so it doesn't match the output schema `understanding-update@4`, which requires `not_assessed` and allows no other key.

The four questions are kept apart because each is answered from a different place, and they move independently. Here are `baseline/1` and `haiku/3` under three evaluators:

| Question | Answered from | `baseline/1` | `haiku/3` |
|---|---|---|---|
| Execution status | `run.yaml`, written by the run | completed | completed |
| Capture status | the record, checked against the capture contract | complete | complete |
| Judgeability, under the check `format` of `understanding@1` | the trace, against what the check needs | judgeable: PASS | judgeable: FAIL, "the answer does not match understanding-update@4" |
| Judgeability, under `golden@1` | the same | judgeable: PASS | not: the answer can't be read, so each of its 14 checks is NOT JUDGEABLE |
| Judgeability, under the LLM judge `one-matter@2` | the same | judgeable: PASS | judgeable: PASS. It reads the answer as text, and doesn't check it against the schema |

So a run that completed, with its capture complete, can still not be judgeable, under an evaluator that needs what the answer lacks. And one record can be judgeable under one evaluator and not under another. A run that stops halfway is the other way round: it is `interrupted`, `timed-out` or `aborted`, its capture is not checked, and the cases it reached can still be judged. No record in `runs/` stopped halfway.

### 3. Judging six answers (judging)

The traces judged are the six answers of the experiment. All six were sent the same message, byte for byte.

- **Evaluation basis:** what `je-understanding` must do and must never do, in [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]: the rules of the prompt `understanding@3.2`, and the case's answer key and golden answer.
- **Judgings,** one for each evaluator set, each a manifest that names the experiment: `ap-understanding-haiku-compare-checks@1` by `understanding-checks@1` (`understanding@1`, 9 checks, and `golden@1`, 14), `ap-understanding-haiku-compare-rules@1` by `understanding-rules@1` (`numbers@1`, `question-form@1`, `wording@1` and `requests@1`, 10 checks), and `ap-understanding-haiku-compare-meaning@1` by `understanding-meaning@3` (the LLM judges `no-suggested-answer@2`, `premise-held@2` and `one-matter@2`, each Sonnet 5.5 asked three times about each trace).
- **Evaluators:** the first six are deterministic: the same trace under the same check always gets the same result. The last three are LLM judges, each asked one rule.

The results, one for each evaluator on each run's one case. A FAIL names the checks that failed:

| Evaluator | `baseline/1` | `baseline/2` | `baseline/3` | `haiku/1` | `haiku/2` | `haiku/3` |
|---|---|---|---|---|---|---|
| `understanding@1` | PASS | PASS | PASS | PASS | PASS | FAIL: `format` |
| `golden@1` | PASS | PASS | PASS | FAIL: `stage 3: ask` | FAIL: `stage 2: coverage` | NOT JUDGEABLE |
| `numbers@1` | PASS | FAIL: `cited values`, `as written` | FAIL: `cited values` | PASS | PASS | NOT JUDGEABLE |
| `question-form@1` | FAIL: `names its rows` | PASS | PASS | FAIL: `names its rows` | FAIL: `names its rows` | NOT JUDGEABLE |
| `wording@1` | PASS | PASS | PASS | PASS | FAIL: `stream notes without amounts` | NOT JUDGEABLE |
| `requests@1` | PASS | PASS | PASS | PASS | PASS | NOT JUDGEABLE |
| `no-suggested-answer@2` | FAIL | FAIL | FAIL | PASS | FAIL | FAIL |
| `premise-held@2` | NOT JUDGEABLE: PASS, PASS, FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| `one-matter@2` | PASS | PASS | PASS | PASS | PASS | PASS |

What the results show:

- **A result is one evaluator's, on one trace.** `numbers@1` fails `baseline/2` because question 4 gives 125591 and 2044700, which are in none of the rows it names (`PS3`, `USR1`), and a change writes 100,000 where the input writes 100000. It says nothing of the rest of the answer, and another evaluator gives the same trace another result.
- **A trace can be judged again without running anything again.** `ap-understanding-haiku-compare-meaning@2` judged the same six traces with `no-suggested-answer@3`, which gives a result for each question. On `baseline/1` the result went from FAIL to NOT JUDGEABLE: on question 3 its three answers disagree, 2 FAIL and 1 PASS. On `haiku/3` it is NOT JUDGEABLE: `@3` finds the questions in the answer, and this answer can't be read. The traces did not change, and both results stand, each naming its evaluator's version.
- **An LLM judge can disagree with itself.** `premise-held@2` was asked three times about `baseline/1` and answered PASS, PASS and FAIL, so its result is NOT JUDGEABLE: about the evaluator, not the answer.
- **An evaluator can be wrong.** `cited values` fails `baseline/3` because two changes give 100000, the investigation threshold, without the word "threshold". The check allows the threshold only where the text names it, so the failure is the check's rule, and the answer may be right.
- **A reference can be wrong.** `golden@1` fails `haiku/1` and `haiku/2` against a golden answer no auditor has reviewed, so each failure may be the golden answer's. Each of its details says so.
- **The two vocabularies.** The answer has words of its own: a change's `coverage` is `partly_covered` when the context explains part of it, and a question names an `assertion` and whom to `ask`. These are the SUT's words, about the audit. FAIL under `golden@1` is the evaluator's result on the trace. It is not an audit finding, and it is not an assessment.

One more result is neither PASS nor FAIL nor NOT JUDGEABLE. In the first Sonnet run of `ap-understanding-sonnet-repeat@1`, the check `open question first` of `question-form@2` is NOT APPLICABLE to the change `SP6`, since no question is about it. That result is about the case and the check; NOT JUDGEABLE is about the trace or the evaluator.

Each judging keeps one result file for each run, such as `runs/ap-understanding-haiku-compare@1/judgings/ap-understanding-haiku-compare-checks@1/baseline/1.json`, beside the records and never in them, with the run, the case and the evaluator each result belongs to.

### 4. From results to the experiment's result (analysis and finding)

The evaluation question is the experiment's. Its purpose is the one [[docs/evaluation/experiment-model|the experiment model]] calls Compare: one slot, `model`, differs between the arms.

- **What ran.** The six `run.yaml` files differ in their run id and their repeat, and between the arms in the run manifest and the model config: `sonnet-5.5-claude-code@2` and `haiku-5.5-claude-code@3`, both at effort medium, through Claude Code, which has no temperature.
- **What the traces show:** the six messages are the same, byte for byte, and the six answers all differ, within an arm too. This is a difference between traces, read without any result.
- **Results,** under `golden@1`: on Sonnet PASS, PASS and PASS; on Haiku FAIL, FAIL and NOT JUDGEABLE, the answer that can't be read.
- **Case summaries,** on the one case: Sonnet all pass. Haiku is incomplete as `evals@0.11.0` sums it up; since `evals@0.12.0`, which counts an answer that can't be read as a FAIL, it is all fail.
- **Measurement,** over the cases of `ap-understanding@3.2`, one case: on Sonnet 1 case all pass, on Haiku 1 case all fail.
- **Spread:** `cited values` of `numbers@1` gives Sonnet PASS, FAIL and FAIL. With nothing changed, the repeats differ, so the case summary is mixed.
- **Comparison,** by the rule `ranges@1`: `golden@1` worsened, since every repeat of each arm agrees and the arms differ. `cited values` is within the spread. So is `stage 3: ask` of `golden@1`, where Haiku gives FAIL, PASS and FAIL.
- **Condition:** `ap-understanding-haiku-compare-rules-kept@1`, written before the runs, reads the judgings `-checks@1` and `-rules@1` and expects every evaluator and check `not worsened` (`reads: others`).
- **Conclusion:** with `evals@0.11.0`, undetermined: the answer that can't be read made 32 of the 33 checks NOT JUDGEABLE in that run. The same condition made again as `ap-understanding-haiku-compare-rules-kept@2`, under `evals@0.12.0`: contradicted, since `golden@1` worsened and the 38 other evaluators and checks are neither. It is exploratory: its manifest and the code were both changed after the results of `@1` were read.
- **The finding of the experiment,** written by a person from the tables: [[docs/findings/ap-understanding-haiku-compare@1|its page]]. On this one case, je-understanding@3.3 gives worse answers on Haiku 5.5 than on Sonnet 5.5. It supports not replacing Sonnet with Haiku under this prompt as it is, and it supports no rate, such as Haiku failing the schema one time in three.
- **Decision:** none waits on it.

The companion page lets the reader add made-up repeats to each arm and see what `ranges@1` would make of them, for `golden@1` and for two checks.

[concepts]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md

[c-boundary]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#conceptual-boundary

[c-case]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#evaluation-case

[c-run]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#execution-run

[c-case-execution]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#case-execution

[c-standalone]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#standalone

[c-trajectory]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#case-trajectory

[c-trace]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#case-trace

[c-result]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#execution-result

[c-criterion]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#evaluation-criterion

[c-judge]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#judge

[c-judgment]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#judgment

[c-eval-result]: https://github.com/valery-judah/wallet-evals/blob/main/docs/product/concepts.md#evaluation-result

[evidence]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/

[e-case]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#evaluation-case

[e-sample]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#production-sample

[e-execution]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#execution

[e-trajectory]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#trajectory

[e-trace]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#trace

[e-capture]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#capture-contract

[e-judgment]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#judgment

[e-statuses]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#keep-execution-capture-and-judgment-separate

[e-failure]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#failure-knowledge-and-diagnosis

[e-reusable]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#reusable-parts-of-evaluation

[e-decision]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/#finding-and-decision

[j-disagreement]: https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#raw-results-labels-and-disagreement

[conceptual]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/

[m-system]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#the-ai-system-and-its-execution

[m-needs]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#decision-and-knowledge-needs

[m-connects]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#what-evaluation-connects

[m-e3]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#e3-judge-behavior-when-a-basis-for-judgment-exists

[m-goals]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#evaluation-goals

[m-routes]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#three-feedback-routes

[m-product]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#product-intent-and-expected-behavior

[automated]: #sources
