# Protocol: run an experiment

## When

To run the arms of an experiment, each a run manifest, several times each, and keep each run's record for judging. The purposes (Repeat, Compare, Sweep, Widen, Check, Observe) are in [[docs/evaluation/experiment-model|the experiment model]], "Why we run". A record made only for an evaluator, from a scripted model, needs no experiment: [[docs/protocols/check-an-evaluator|Check an evaluator]]. It is called on by [[docs/protocols/change-a-system|Change a system]] and [[docs/protocols/analyse-an-experiment|Analyse an experiment]].

## What it costs

Arms × repeats × cases × phases model calls, each on its arm's model config. A scripted model (`api: scripted`) costs nothing. A Claude Code model config, such as `sonnet-5.5-claude-code@2`, uses the Claude subscription; a Pod is billed by the minute ([[docs/runbooks/runbook-pod-mode|Pod mode]]). Each live call waits for the user's yes, given with the count and the model config; for a Pod, also with what `task runner:pod -- plan <model config>` prints, which changes nothing.

## Steps

A new version's number is one more than the highest the name has had, removed versions included ([[docs/protocols/remove-a-version|Remove a version]], "Checks").

1. **The arms:** each arm is a run manifest that exists as a file, `artifacts/run-manifests/<name>/<version>.yaml`, with `kind: run`, `id`, `version`, `environment`, `system`, `model` and `testset`. Its name joins the test set, the model and how the model is reached, such as `ap-understanding-sonnet-claude-code`; a new system version is a new version of the run manifest. Every arm names the same environment, the arms differ in one of `system`, `model` and `testset` at most, and no two arms run the same three refs.
2. **The experiment:** `evaluation/experiments/<name>/<version>.yaml`, with `kind: experiment`, `id`, `version`, `question`, `arms` (each arm's name and the ref of its run manifest) and `repeat`. Its name joins the test set, the model and the purpose, such as `ap-understanding-sonnet-repeat`. By custom the arm the others are compared with is named `baseline`; the runner gives no name a meaning, and an analysis manifest says which arm it is. No arm is named `judgings` or `analyses`. Start with `repeat: 3`, for a scripted model too: a scripted model gives the same answers every time, and 3 repeats give each case summary repeats to agree, as the comment of [ap-understanding-scripted-compare@1](../../evaluation/experiments/ap-understanding-scripted-compare/1.yaml) says.
3. **What it expects,** before it runs: for an experiment that expects something, such as a Compare or a Check, its analysis manifest, written now ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]).
4. **Count the calls,** and ask the user, with the count, before any live call.
5. **Run it:** `task runner:experiment -- <experiment>@<version>`, from `execution/runner/`. It reads and checks every arm before it plans any, plans every arm before it wakes any model, and wakes each arm's model once. The arms take turns: the first repeat of each, then the second of each.
6. **If it stops,** the records made so far are kept, and the runner names the repeats not run. Running the missing ones into the same folder isn't built: the experiment gets a new version.

## Checks

- Each run ends with `capture: complete`, and the command exits with 0.
- The records are in `runs/<experiment>@<version>/<arm>/<number>/`, one for each arm and repeat, each with its `run.yaml` and every case's trace.
- An experiment version runs once: the runner refuses one whose folder in `runs/` is there already, before any model is woken. Only the smoke check in [[docs/runbooks/runbook|the runbook]] moves its experiment's folder away and runs it again.
- `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`: every ref in the new files names a file.

## Done

Every arm has `repeat` completed records, ready to judge: [[docs/protocols/judge-records|Judge records]], then [[docs/protocols/analyse-an-experiment|Analyse an experiment]].

## Written down

The experiment's question is in its file, and what it expects in its analysis manifest. What its results show is its finding, a page in `docs/findings/` ([[docs/protocols/analyse-an-experiment|Analyse an experiment]], "Written down").
