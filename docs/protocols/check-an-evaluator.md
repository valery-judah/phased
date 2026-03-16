# Protocol: check an evaluator

## When

To see whether an evaluator, new or changed, gives the results it should ([[docs/evaluation/evaluators/evaluators|evaluators]], "How we check evaluators today"): on a record whose answer has faults planted in it, each planted fault should fail on the evaluator it was planted for. This is building an evaluator, one of the two modes of judging ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Two modes of judging"). Planted faults show whether an evaluator fails the faults it was written for. They don't measure its alignment, its TPR and TNR on a person's results in the tuning set and the validation set, which has no protocol yet ([[docs/evaluation/evaluators/evaluators|evaluators]], "What we need from evaluators now"). It calls on [[docs/protocols/judge-records|Judge records]], and is called on by the protocols for a new evaluator version.

## What it costs

Making the record costs nothing: a scripted model answers. Judging it costs nothing with deterministic evaluators, and records × cases × LLM judges × repeat calls with LLM judges, after the user's yes, given with the count.

## Steps

The record `ap-understanding-planted-faults` holds one fault for each LLM judge of `understanding-meaning@3`, made by `ap-understanding-scripted@11`, and `ap-understanding-planted-assurance` three faults for `no-negative-assurance@1`, made by `ap-understanding-scripted@12`. To check those evaluators again, start at step 4.

1. **Plant the faults:** write the next version of the scripted model config, `artifacts/registry/models/scripted/<version>.yaml` (`kind: model`, `id: scripted`, `version`, `api: scripted`), and its answer, `artifacts/registry/models/scripted/<version>/<case>@<version>/<phase>.json` (`.md` for a system with no output schema). Start from a kept answer, such as a Sonnet repeat's, and plant one fault for each evaluator, each in a part of the answer no other fault touches. Its comments say where each fault is and which evaluator should fail it, as [scripted/17.yaml](../../artifacts/registry/models/scripted/17.yaml) does. Where an evaluator could fail a fair answer, such as a fair use of a word in a word list, write a fair wording too, in a part no fault touches, and say in the comments that it should pass: a FAIL on it is a false FAIL.
2. **The run manifest:** write the next version of `artifacts/run-manifests/ap-understanding-scripted/`, a copy of the latest, such as `12.yaml`, with the new scripted model config, and comments that say what its record is for.
3. **The record:** `task runner:run -- ap-understanding-scripted@<version> --into <record>`, from `execution/runner/`, with a record name that says what it holds. It ends with `capture: complete`; a name already in `runs/` is refused before anything runs. No experiment is needed: a scripted model gives the same answer every time.
4. **The judging:** a judging manifest that lists the record by its folder, names a set with the evaluator, and asks a `question` about the evaluator, such as whether each planted fault fails on its evaluator ([[docs/protocols/judge-records|Judge records]]). Its name is the record's, then the last word of the set's name, such as `ap-understanding-planted-faults-meaning`.
5. **Judge it,** after the user's yes if any evaluator is an LLM judge: `task eval:judge -- <judging>@<version>`, from `evaluation/evals/`.
6. **Compare** each evaluator's result with the faults: an LLM judge's note should name the question with its fault, and a deterministic evaluator's failing check should name the part of the answer with its fault. For an LLM judge, write the result each planted fault should get into the next version of a file of a person's results, `evaluation/person-results/<name>/<version>.yaml`, each in the tuning set, since the faults were written beside the evaluator's prompt, as [understanding-planted@1](../../evaluation/person-results/understanding-planted/1.yaml) does. Then `task eval:align -- <judging>@<version> <person-results>@<version>`, from `evaluation/evals/`, prints the evaluator's TNR on the faults and each fault it passes.

## Checks

- Each planted fault fails on the evaluator it was planted for. A planted fault the evaluator passes is a false PASS.
- Each fair wording passes. A FAIL on it is a false FAIL.
- Every other result that isn't a PASS has a reason: a fault of the answer the faults were planted in, as `numbers@1` and `question-form@1` find in Sonnet's repeat 1, or a mistake of the evaluator.
- A fault the evaluator passes, or a mistake of the evaluator, is a reason for its next version ([[docs/protocols/new-llm-judge-version|LLM judge]], [[docs/protocols/new-deterministic-evaluator-version|deterministic evaluator]]).

## Done

Each evaluator checked fails the faults planted for it and passes the fair wordings, or the reason it doesn't is written down. The faults and the evaluator's prompt have one author, so an evaluator that passes this check can still be wrong on traces written by someone else.

## Written down

The results against the faults, in the history of [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]. The results a record should give, in its scripted model config's comments and in a file of a person's results, which `alignment.py` compares with the results.
