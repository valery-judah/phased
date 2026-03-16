# Protocol: make a new version of an LLM judge

## When

To change an LLM judge: its prompt, which asks its one rule and gives the shape of the answer, or what its file says it judges. An LLM judge is a file, `artifacts/registry/evaluators/<name>/<version>.yaml` ([models.py](../../evaluation/evals/models.py), `EvaluatorFile`), that names the system and the phase it judges, the output schemas it reads, and its prompt by ref; its model config and its repeat are in its entry of the set. Another prompt is a new version of the prompt and a new version of the evaluator ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "An LLM judge's files, split as a system's"). An evaluator whose file says `asks: question` is asked about each question at once, and its prompt asks for one result for each question ([[docs/evaluation/evaluators/scales|scales]]); its scripted answers are in that shape too, as in [scripted/20.yaml](../../artifacts/registry/models/scripted/20.yaml). It calls on [[docs/protocols/judge-records|Judge records]] and [[docs/protocols/check-an-evaluator|Check an evaluator]]. The example is a new prompt of `one-matter@2`.

## What it costs

Writing the files costs nothing. Each judging costs records × cases × LLM judges × repeat calls, on the model config of the set's entries. With `understanding-meaning@5` below, the planted faults cost 9 calls to `sonnet-5.5-claude-code@2`, and the three Sonnet records 27; listing both versions of the evaluator in the set (step 3) makes them 12 and 36. Each judging waits for the user's yes, given with the count.

## Steps

A new version's number is one more than the highest the name has had, removed versions included ([[docs/protocols/remove-a-version|Remove a version]], "Checks").

1. **The prompt:** write `artifacts/registry/prompts/one-matter/1.1.md`, a copy of `1.0.md` with the change. A prompt's version has two parts, so it never reads as its evaluator's ref. The prompt ends with the shape of the answer: `{"result": "PASS"}`, or `{"result": "FAIL", "note": "..."}`; for an evaluator asked about each question, `{"questions": [...]}` with one of those for each question. An LLM judge's prompt has four parts: its one rule, what PASS and FAIL mean, a clear PASS and a clear FAIL shown as examples, and a short reasoning before the result. Our prompts have the first two ([[docs/evaluation/evaluators/evaluators|evaluators]], "How an evaluator can be wrong", with its source). A version that adds examples takes them from a person's examples only, never from the tuning set or the validation set, and never from a planted record it will be checked on.
2. **The evaluator:** write `artifacts/registry/evaluators/one-matter/3.yaml`, a copy of `2.yaml` with `version: "3"` and `prompt: one-matter@1.1`, and a first comment that says so ("3 is 2 with one-matter@1.1").
3. **The set:** write `artifacts/registry/evaluator-sets/understanding-meaning/5.yaml`, a copy of `3.yaml` with `one-matter@3` in place of `one-matter@2`. Two versions of one evaluator can be in one set, and one judging then gives both results on each trace: list both when the old version has no results on the same records to compare with. `one-matter@2` has results on the records of `ap-understanding-haiku-compare@1` only ([ap-understanding-haiku-compare-meaning/1.yaml](../../evaluation/judgings/ap-understanding-haiku-compare-meaning/1.yaml)), and none on the planted faults or the Sonnet records judged below.
4. **The judging of the planted faults:** write `evaluation/judgings/ap-understanding-planted-faults-meaning/4.yaml`. It lists the record `ap-understanding-planted-faults`, names `understanding-meaning@5`, and asks whether each planted fault fails on its evaluator. Its version is 4: version 3 is the judging by `understanding-meaning@4`, and versions 1 and 2 were removed; a removed version's number isn't used again.
5. **Check what can be checked with no model call:** `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`, and the count: 1 record × 1 case × 3 LLM judges × 3 repeats = 9 calls. `judging.py` checks everything else before it wakes the model (J5), and if anything is wrong it lists every problem and stops, at no cost. If nothing is wrong it judges, so it runs only after the user's yes.
6. **With the user's yes, judge the planted faults:** `task eval:judge -- ap-understanding-planted-faults-meaning@4`, from `evaluation/evals/`. Each LLM judge should fail the answer, with a note that names the question with its fault: [scripted/17.yaml](../../artifacts/registry/models/scripted/17.yaml) says which question has which fault ([[docs/protocols/check-an-evaluator|Check an evaluator]]).
7. **With the user's yes, judge the Sonnet records:** write `evaluation/judgings/ap-understanding-sonnet-repeat-meaning/3.yaml`, with `records: ap-understanding-sonnet-repeat@1` and `evaluators: understanding-meaning@5`, and judge it: 3 records, so 27 calls. Read the results of `one-matter@3` beside those of `one-matter@2` on the same traces.

## Checks

- Each judging's `judging.yaml` says `completed`, and each result file has a result for each case and each evaluator.
- On the planted faults, `no-suggested-answer@2` names question 1, `premise-held@2` question 2, and `one-matter@3` question 5. A note may name another question too: questions 3 and 4 are as Sonnet wrote them, and on Sonnet's answers question 3 failed `no-suggested-answer@1` and `premise-held@1`, which had the same prompts as their version 2: a fault of the prompt, since `understanding@3.2` asks for that wording ([[docs/evaluation/evaluators/evaluators|evaluators]], "What we don't need yet"). Each such note is read before the evaluator is used on an experiment's records.
- An LLM judge whose repeats disagree is NOT JUDGEABLE on that trace, with each repeat's answer.
- Once a person has judged traces for the evaluator: the new version's TPR and TNR on the tuning set, beside the old version's, and each false PASS and false FAIL read. The validation set is judged only once the prompt is final.

## Done

The new evaluator version has results on the planted faults and on the kept records, beside the old version's, and, once a person has judged traces for it, its TPR and TNR on the tuning set.

## Written down

What the new prompt changed in the results, and why, in the history of [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]].
