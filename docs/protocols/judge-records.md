# Protocol: judge records

## When

To judge records with an evaluator set: every record of an experiment, or records listed one by one by their folders in `runs/`, such as while an evaluator is built ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Two modes of judging"). Judging changes no record and needs no new run, so a new evaluator can judge records that exist. It is called on by [[docs/protocols/change-a-system|Change a system]], [[docs/protocols/check-an-evaluator|Check an evaluator]], [[docs/protocols/analyse-an-experiment|Analyse an experiment]] and the protocols for a new evaluator version.

## What it costs

A deterministic evaluator costs nothing. An LLM judge costs records × cases × repeat calls, on the model config its entry in the set names. `understanding-meaning@3` on the three Sonnet records is 3 records × 1 case × 3 LLM judges × 3 repeats = 27 calls to `sonnet-5.5-claude-code@2`. Each live call waits for the user's yes, given with the count.

## Steps

1. **The judging manifest:** `evaluation/judgings/<name>/<version>.yaml`, with `kind: judging`, `id`, `version`, `environment` (the one every record names), `records` and `evaluators`, the set's ref. `records` is an experiment's ref, or a list of record folders in `runs/`, such as `ap-understanding-planted-faults` or `ap-understanding-sonnet-repeat@1/baseline/1`. A judging that builds an evaluator asks its own `question`; a judging of an experiment's records needs none. Its name is the experiment's, then the last word of the set's name, such as `ap-understanding-sonnet-repeat-checks`; for records listed one by one, the experiment or the record they come from, such as `ap-understanding-planted-faults-rules` ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "How the manifests are named").
2. **Its version:** a judging manifest version is judged once, so its number is one more than the highest the name has had, removed versions included ([[docs/protocols/remove-a-version|Remove a version]], "Checks").
3. **Count the calls,** and ask the user, with the count, if any is live.
4. **Judge:** `task eval:judge -- <judging>@<version>`, from `evaluation/evals/`. It reads every file and checks every record against every evaluator first (J5); if anything is wrong, it lists every problem and stops before any model is woken.
5. **Read the results:** the judging prints, for each case, each evaluator's result on each run, then every result that isn't a PASS: each failing check with its detail, or the LLM judge's note, and each repeat's answer when they disagree. An LLM judge whose repeats disagree is NOT JUDGEABLE on that trace.

## Checks

- The judging ends with a grid of each evaluator's result on each run and `kept in <folder>`: `runs/<experiment>@<version>/judgings/<judging>@<version>/`, with `<arm>/<number>.json` for each run, or `runs/judgings/<judging>@<version>/`, with `<record>.json` for each record listed. `judging.yaml` beside them says `completed`.
- The result files are read back after judging: each run has one, with a result for each of its cases and each evaluator of the set (J6). A judging that lacks any is aborted.
- A completed judging is refused, and so is one whose `judging.yaml` says `running`: if no judging is running, move its folder away. An interrupted or aborted one is moved beside its folder, to `<judging>@<version>.<status>-<started>`, and judged again from the start.
- A model that gives no answer aborts the judging; the result files of the runs judged so far are kept.

## Done

Every run has its result file, and `judging.yaml` says `completed`.

## Written down

What the results showed, in the history of [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], as in "The judgings of 2025-11-25". What a judging shows about the system goes in the workstream page of the system, as what was found about the prompt `understanding@3.2` is in [[docs/workstreams/ws001_phase_one_proposal|the phase one proposal]]. The finding of an experiment is a page of its own in `docs/findings/`, written once its judgings are analysed ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]).
