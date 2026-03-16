# Architecture

Which module of evals does what, and which write files. Paths are from `evaluation/evals/`. How evaluators are specified and run on records is in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]; how an analysis sums up its judgings is in [[docs/evaluation/analysis|analysis: how it works]].

## Modules

- [`streams.py`](../../streams.py): the checks of the transaction streams system, on one record. It also gives `REPO` and puts `evaluation/forward/` on the import path, for the types of `events.yaml` in `evaluation/forward/case_events.py`.
- [`understanding.py`](../../understanding.py): the checks of the understanding system, on one record.
- [`golden.py`](../../golden.py): the comparison of an understanding run with a case's golden answer, stage by stage.
- [`evaluators.py`](../../evaluators.py): the three above as deterministic evaluators (`streams@1`, `understanding@1`, `golden@1`), the result types (`VerdictResult`, `CategoryResult`, `NumberResult`) and `common`, the result of several verdicts.
- [`rules.py`](../../rules.py): deterministic evaluators of rules of the understanding prompt (`numbers@1`, `question-form@1`, `question-form@2`, `wording@1`, `requests@1`).
- [`measures.py`](../../measures.py): deterministic evaluators that measure an answer and apply no rule, giving numbers and categories (`question-load@1`, `question-opening@1`).
- [`models.py`](../../models.py): LLM judges. Each is a file in `artifacts/registry/evaluators/` that names by ref the prompt in `artifacts/registry/prompts/` that asks its one rule; its model is called as the runner calls one, with `runner.model`.
- [`judging.py`](../../judging.py): the judging of a judging manifest, with one result file for each run, and `judging.yaml`, which keeps this code's version and digest.
- [`analysis.py`](../../analysis.py): the analysis of an experiment's judgings, which sums up each case's repeats and then each arm's cases, as tables or, from an analysis manifest, with conditions and a conclusion.
- [`charts.py`](../../charts.py): the charts of a kept analysis, one HTML page beside its `result.json`, and their index, `runs/charts.html`.
- [`alignment.py`](../../alignment.py): a kept judging beside a file of a person's results, with each evaluator's TPR and TNR.
- [`tests/`](../../tests/): a test file for each module, and `test_refs.py`, which reads each file of the registry and of the manifests as its kind and finds the file of every ref in it.

Only `judging.py`, `analysis.py` and `charts.py` write files, all in `runs/`: a judging and an analysis each add a new folder, and `charts.py` writes a kept analysis's page and the index, `runs/charts.html`. The other modules print what they find. Evals imports two packages: the runner, for the environment and the records (`runner.files`), the kinds of file (`runner.domain`) and the models of LLM judges (`runner.model`), and the artifacts package, for refs and reading kept files.

## Where its files come from

Every folder evals reads comes from an environment's file, through the runner's `Environment`: the manifests from this machine's (`files.local()`, `environments/local.yaml`), and a judging's or an analysis's records, cases, systems, LLM judges, evaluator sets, model configs and prompts from the environment its manifest names (`judging.environment`). Only the layout under the records stays in code: an experiment's `judgings/` and `analyses/` folders, and `runs/judgings/`.
