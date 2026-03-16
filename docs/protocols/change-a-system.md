# Protocol: change a system

## When

To change what a system does (a prompt, a phase's output limit, the input format, the phases) and find out whether the change helped, against the current version on the same model and cases ([[docs/evaluation/experiment-model|the experiment model]], "Every change replaces one ref"). It calls on [[docs/protocols/run-an-experiment|Run an experiment]], [[docs/protocols/judge-records|Judge records]] and [[docs/protocols/analyse-an-experiment|Analyse an experiment]]. The example is a change of the prompt of `je-understanding@3.3`, run on Sonnet.

## What it costs

Writing the files costs nothing. The experiment costs arms × repeats × cases × phases calls: 2 × 3 × 1 × 1 = 6 calls to `sonnet-5.5-claude-code@2` in the example. Judging its 6 records costs records × cases × LLM judges × repeat for each set of LLM judges: 6 × 1 × 3 × 3 = 54 calls for `understanding-meaning@3`, 6 × 1 × 1 × 3 = 18 for `understanding-meaning@4` and 18 for `understanding-boundary@1`, 90 in all; `understanding-checks@1`, `understanding-rules@2` and `understanding-measures@1` cost none. Each live call waits for the user's yes, given with the count.

## Steps

A new version's number is one more than the highest the name has had, removed versions included ([[docs/protocols/remove-a-version|Remove a version]], "Checks").

1. **The prompt:** write `artifacts/registry/prompts/understanding/3.3.md`, a copy of `3.2.md` with the change. A prompt's version has two parts.
2. **The system:** write `artifacts/registry/systems/je-understanding/3.4.yaml`, a copy of `3.3.yaml` whose phase names `prompt: understanding@3.3`, with a first comment that says so ("3.4 is 3.3 with understanding@3.3"). A new output schema is a new schema version too, and each evaluator that reads the old one (its `outputs`) needs a new version that reads the new one: judging refuses an evaluator that doesn't read a record's output schema.
3. **The golden answer, if the change alters it:** the golden answer is a file of the case's version, so the case's ref pins it ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Requirements"). Copy `data/cases/ap-fictitious-vendor-fy25/10/` to `11/`; in [golden_understanding.py](../../evaluation/forward/golden_understanding.py), change `CASE` and `PROMPT`, and the parts written by hand (`READING`, `wording()`) where the new prompt asks for something else; run `uv run --no-project --with pyyaml python -I evaluation/forward/golden_understanding.py` from the repository root. Then write `artifacts/registry/testsets/ap-understanding/3.3.yaml`, naming `ap-fictitious-vendor-fy25@11`.
4. **The run manifests:** write `artifacts/run-manifests/ap-understanding-sonnet-claude-code/12.yaml`, a copy of `11.yaml` with `system: je-understanding@3.4`; the baseline arm stays `@11`. With a new test set (step 3), write two, `@12` with `je-understanding@3.3` and `@13` with `je-understanding@3.4`, both naming `ap-understanding@3.3`, so the arms still differ in the system only.
5. **The experiment:** write `evaluation/experiments/ap-understanding-sonnet-compare/1.yaml` with its `question`, the arms `baseline: ap-understanding-sonnet-claude-code@11` and `candidate: ap-understanding-sonnet-claude-code@12` (`@12` and `@13` with a new test set), and `repeat: 3`. Its name joins the test set, the model and the purpose, Compare ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "How the manifests are named"). Write its analysis manifest now, before the runs, in `evaluation/analyses/`, with `baseline: baseline`, `rule: ranges@1`, `improved` on the evaluator or check the change is aimed at and `not worsened` on `others` ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]).
6. **Run it,** after the user's yes for its calls: [[docs/protocols/run-an-experiment|Run an experiment]].
7. **Judge it:** one judging manifest for each evaluator set, each with `records: ap-understanding-sonnet-compare@1` ([[docs/protocols/judge-records|Judge records]]): `evaluation/judgings/ap-understanding-sonnet-compare-checks/1.yaml` with `understanding-checks@1`, `-rules/1.yaml` with `understanding-rules@2`, `-measures/1.yaml` with `understanding-measures@1`, `-meaning/1.yaml` with `understanding-meaning@3`, `-meaning/2.yaml` with `understanding-meaning@4`, and `-boundary/1.yaml` with `understanding-boundary@1`. `understanding-meaning@4` holds `no-suggested-answer@3` alone, so `premise-held@2` and `one-matter@2` are judged by `understanding-meaning@3`, as in [ap-understanding-haiku-compare-meaning/1.yaml](../../evaluation/judgings/ap-understanding-haiku-compare-meaning/1.yaml) and [2.yaml](../../evaluation/judgings/ap-understanding-haiku-compare-meaning/2.yaml). The meaning and boundary judgings wait for the user's yes for their calls.
8. **Read the results** by case and evaluator, the candidate's repeats beside the baseline's. Baseline 3 of 3 against candidate 0 of 3 is a clear change; 2 of 3 against 1 of 3 may be chance, and says nothing yet ([[docs/evaluation/experiment-model|the experiment model]], "Decided on 2025-11-25"). `task eval:tables -- <experiment>`, from `evaluation/evals/`, prints these counts, and the analysis manifest of step 5 gives a conclusion from them; then write the finding ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]).

## Checks

- `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`: every ref in the new files names a file.
- `task runner:experiment` refuses arms that differ in more than one of system, model and test set, before it plans any arm. Each run ends with `capture: complete`.
- Each judging prints every result that isn't a PASS, with why.

## Done

The new system version has records beside the current version's, on the same model and cases, each evaluator set has judged both arms, and the analysis has given its conclusion.

## Written down

The finding of the experiment, in `docs/findings/` ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]). What the change was for, and what the results showed, in the workstream page of the system ([[docs/workstreams/ws001_phase_one_proposal|the phase one proposal]] for `je-understanding`).
