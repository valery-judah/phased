# Protocol: analyse an experiment

## When

To answer an experiment's question from the results of its judgings: the tables, for every experiment, and a conclusion, for an experiment that expects something ([[docs/evaluation/analysis|analysis: how it works]], "What each purpose gets"). The analysis manifest is written before the runs, so this protocol starts before [[docs/protocols/run-an-experiment|Run an experiment]] and ends after [[docs/protocols/judge-records|Judge records]]. It is called on by [[docs/protocols/change-a-system|Change a system]]. The example is the smoke check of [[docs/runbooks/runbook|the runbook]], [ap-understanding-scripted-compare-as-written@1](../../evaluation/analyses/ap-understanding-scripted-compare-as-written/1.yaml).

An analysis reads only the judgings of an experiment's records. A judging of records listed one by one, such as one that tries an evaluator on planted faults, is read in the judging itself ([[docs/protocols/check-an-evaluator|Check an evaluator]]).

## What it costs

No model call. Analysis reads result files, calls no model and starts no run. The runs and the judgings it reads cost what their protocols say.

## Steps

A new version's number is one more than the highest the name has had, removed versions included ([[docs/protocols/remove-a-version|Remove a version]], "Checks").

1. **What the experiment expects,** decided with its question, before the runs. An Observe, or a Repeat, expects nothing: it has no analysis manifest and no conclusion, and skips steps 2, 3 and 6. A Compare or a Check expects something of the evaluators and checks it is aimed at, and of the others ([[docs/evaluation/analysis|analysis: how it works]], "What each purpose gets").
2. **The analysis manifest, before the runs:** `evaluation/analyses/<name>/<version>.yaml`, with `kind: analysis`, `id`, `version`, `experiment` (its ref), `judgings` (one or more, each a judging manifest of that experiment's records, and no evaluator in two of them), and `conditions`. Each condition has `reads`, an evaluator's ref (`golden@1`), one of a deterministic evaluator's checks (`numbers@1/as written`) or `others`, which reads every evaluator and check that no other condition names; `expect`, one of `improved`, `not worsened` and `unchanged`, which compare an arm with the baseline, or `stable` and `all pass`, which read one arm; and `arm`, left out when only one arm can be meant. A condition that compares needs `baseline`, the arm the others are compared with, and `rule: ranges@1`, how a change is counted: the two come together, and are left out when nothing is compared. A condition reads only an evaluator that gives verdicts, or one of its checks: one on a category evaluator or a number evaluator is refused. A first comment says when the manifest was written and what was known of the results then, as in the example. Its name is the experiment's name, then a word for what it asks, such as `ap-understanding-scripted-compare-as-written`, and never the name of a judging ([[docs/evaluation/analysis|analysis: how it works]], "The files and the commands").
3. **A manifest written after the results were read** says `exploratory: true`, since its conditions could be fitted to the results; the finding says so. Nothing records when a manifest was written, so this rests on whoever writes it (N9 in [[docs/evaluation/analysis-model|the analysis model]]). A changed condition is a new version of the manifest, such as [ap-understanding-sonnet-repeat-golden@2](../../evaluation/analyses/ap-understanding-sonnet-repeat-golden/2.yaml), whose first comment says what changed and why.
4. **Run and judge:** [[docs/protocols/run-an-experiment|Run an experiment]], then a judging for each judging manifest the analysis names ([[docs/protocols/judge-records|Judge records]]). Each must be completed.
5. **The tables:** `task eval:tables -- <experiment>@<version>`, from `evaluation/evals/`. For each completed judging of the experiment, it prints each case's summaries and the measurements over the cases, and writes nothing. It can be run at any time, as often as needed.
6. **The analysis:** `task eval:analyse -- <analysis>@<version>`, from `evaluation/evals/`, such as `ap-understanding-scripted-compare-as-written@1`. It reads and checks everything first: each judging is a completed judging of the experiment's records, no evaluator is in two of them, the baseline is an arm and comes with a rule, each condition reads an arm of the experiment and an evaluator one of the judgings has, and this version was not analysed before. If anything is wrong, it lists every problem and writes nothing. Then it prints the conclusion, each condition's result and the tables, and keeps `analysis.yaml` and `result.json` in `runs/<experiment>@<version>/analyses/<analysis>@<version>/`. Then it writes the charts there, `charts.html`, from `result.json`, and the index of every analysis's charts, `runs/charts.html`: open either in a browser. `task eval:charts -- <analysis>@<version>` writes the page again.
7. **The finding:** write `docs/findings/<experiment>@<version>.md` from the tables and the conclusion: what the results support, what they don't, and how far the evaluators can be trusted, with a record of the experiment as in [[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]]. A conclusion is one word, so the finding says what it rests on: "supported" on `not worsened` means no change the experiment could have shown was seen, and at 3 repeats that is only a case that passes every time in one arm and fails every time in the other.

## Checks

- `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`: the manifest reads as an `AnalysisManifest`, and every ref in it names a file.
- The analysis ends with its conclusion, one of `supported`, `contradicted`, `inconclusive` and `undetermined`, and its folder holds `result.json` and `analysis.yaml`, which says `completed`. Nothing is written before everything is computed, so a folder that is there holds a whole analysis.
- A version that was analysed is refused: its folder is there. A new version of the manifest, with `exploratory: true` if the results were read first, takes its place.
- The smoke check of the runbook concludes `supported`.

## Done

Every analysis manifest of the experiment has its record, and the finding of the experiment is written.

## Written down

The finding, in `docs/findings/<experiment>@<version>.md`, linked from [[docs/README|the docs index]] when it is the first of its kind. What the analysis showed about the system goes in the workstream page of the system, as in [[docs/protocols/change-a-system|Change a system]], "Written down". A decision taken on a finding is a row of the finding's page.
