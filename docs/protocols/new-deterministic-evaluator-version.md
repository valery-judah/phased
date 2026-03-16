# Protocol: make a new version of a deterministic evaluator

## When

To change a deterministic evaluator: code that runs several checks and gives their result in common, with its ref in its code, in [evaluators.py](../../evaluation/evals/evaluators.py) (`streams@1`, `understanding@1`, `golden@1`) or [rules.py](../../evaluation/evals/rules.py) (`numbers@1`, `question-form@1`, `question-form@2`, `wording@1`, `requests@1`), or code that measures an answer and gives numbers or categories with no result in common, in [measures.py](../../evaluation/evals/measures.py) (`question-load@1`, `question-opening@1`). An evaluator's scale (`gives`) is part of its version ([[docs/evaluation/evaluators/scales|scales]]). A change to its checks, or to code it runs, such as `streams.py`, `understanding.py` or `golden.py`, is a new version of every evaluator that runs that code (J1 in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]). It calls on [[docs/protocols/judge-records|Judge records]], and on [[docs/protocols/check-an-evaluator|Check an evaluator]] when the change is meant to catch a fault.

## What it costs

No model call.

## Steps

A new version's number is one more than the highest the name has had, removed versions included ([[docs/protocols/remove-a-version|Remove a version]], "Checks").

1. **Change the code,** and give each evaluator it changes a new ref in its code: `evaluator("numbers@2", ...)` in `rules.py`, or `ref=EvaluatorRef.parse("golden@2")` in `evaluators.py`, and the same ref in the module's docstring. The new ref replaces the old one, unless the old version is kept to judge beside it, as `question-form@1` is kept beside `question-form@2` in `rules.py`: judging finds an evaluator by its ref in today's code (`EVALUATORS` in [judging.py](../../evaluation/evals/judging.py)), and the old version's code is in the version of `evals` that each old `judging.yaml` names.
2. **Give `evals` a new version:** `version` in `evaluation/evals/pyproject.toml`. Each `judging.yaml` records it.
3. **The sets:** write the next version of each set that names an old ref, with the new ref in its place, such as `artifacts/registry/evaluator-sets/understanding-rules/3.yaml`. A set that names an old ref whose code is gone can't be judged any more; the judgings made with it are kept as they are.
4. **The judging manifests:** write the next version of each judging manifest whose records are to be judged again, naming the new set, such as `evaluation/judgings/ap-understanding-sonnet-repeat-rules/3.yaml`. If the set of the smoke check's judging, `ap-streams-scripted-repeat-checks@1`, changes, its next version takes its place in [[docs/runbooks/runbook|the runbook]], "Smoke checks". An analysis manifest that is to read the new judgings gets a new version too, naming them and, in its conditions, the new ref ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]).
5. **The tests:** change the tests in `evaluation/evals/tests/` that name an old ref, and run `task quality:verify`, from `evaluation/evals/`.
6. **Judge the kept records again:** `task eval:judge -- <judging>@<version>`, from `evaluation/evals/`, for each new judging manifest.
7. **Compare** each new judging's results with the old judging's, case by case: the printed list of results that aren't a PASS, and the result files (`<arm>/<number>.json` or `<record>.json`) of the two judgings.

## Checks

- `task quality:verify`, from `evaluation/evals/`, passes.
- The results differ from the old ones only where the change meant them to.
- `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`: every ref in the new sets and judging manifests names a file.
- `node vscode-refs/check.js` lists each old ref among the refs that name no file, named only in history passages and in old judgings' `judging.yaml`.

## Done

The new evaluator version is in code, every set and judging manifest still in use names it, and its results on the kept records are beside the old version's.

## Written down

What changed in the checks and in the results, in the history of [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]. Each passage that describes the old version as current, such as "What is built" there, names the new one.
