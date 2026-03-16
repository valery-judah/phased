# How the evaluators changed, and why

## What this page is

The decisions about evaluators from 2025-11-24 to 2025-11-26, in the order they were made, with what each changed and why, kept to reflect on later. Written on 2025-11-26 from the transcripts of the sessions of those days (kept by Claude Code outside the repository), the history sections of [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], [[docs/evaluation/evaluators/scales|scales]] (first named "absolute evaluators"), [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], [[docs/findings/ap-understanding-haiku-compare@1|the finding of the Haiku comparison]], and the kept judgings in `runs/`. Times are local, UTC−3.

The decisions are in two layers:

- **The machinery:** how an evaluator is specified, kept, versioned and run, what kind of result it gives, and how results are combined. A decision here applies to every evaluator and says nothing about the audit.
- **The rules:** which requirement of the product or rule of the prompt is read, by which evaluator, and how a rule is split into evaluators, joined, or made more specific. Each decision here has a reason of its own: a rule of the prompt, a requirement of the framing, a failure seen on a kept record, or a source.

The layers depend on each other. "Where a change in one layer changed the other", near the end, lists the places where a decision about the machinery changed what an evaluator found.

## The sequence at a glance

| When | `evals` | Layer | Decision |
|---|---|---|---|
| 11-24 21:52 | none | rules | the golden answer is compared stage by stage |
| 11-25 16:31 | none | machinery | evaluators are specified with the patterns of the SUT |
| 11-25 16:35 | none | machinery | an evaluator set lists evaluators, as a test set lists cases |
| 11-25 16:42 | none | machinery | an evaluator reads one case trace; what reads several traces is analysis |
| 11-25 16:55 | none | machinery | judging is apart from running: the judging manifest |
| 11-25 17:13 | 0.2.0 | machinery | the check scripts become deterministic evaluators, each check a "criterion" |
| 11-25 17:13 | 0.2.0 | rules | four evaluators of the prompt's rules, from reading Sonnet's answers |
| 11-25 18:34 | 0.3.0 | machinery | an LLM judge is a file; its model config is in the set entry |
| 11-25 18:34 | 0.3.0 | rules | `question-meaning@1`: one LLM judge with three rules of the questions |
| 11-25 19:04 | 0.3.0 | rules | the LLM judge is tried on planted faults |
| 11-25 19:19 | 0.3.0 | machinery | an experiment no longer needs an arm named `baseline` |
| 11-25 20:08 | 0.4.0 | machinery | results are grouped by the evaluator set |
| 11-25 20:30 | 0.5.0 | machinery | "criterion" goes: a deterministic evaluator has checks, an LLM judge has one rule |
| 11-25 20:30 | 0.5.0 | rules | `question-meaning@1` is split into three LLM judges |
| 11-25 21:02 | 0.5.0 | rules | the FAILs on question 3 are a fault of the prompt; the evaluators stay |
| 11-25 21:19 | 0.6.0 | machinery | two modes of judging: an experiment's records, and building an evaluator |
| 11-25 22:01 | 0.7.0 | machinery | an LLM judge names its prompt by ref |
| 11-25 late | 0.12.0 | machinery | in analysis, an answer that can't be read counts as a FAIL |
| 11-26 00:01 | 0.12.0 | machinery | "result" replaces "label"; a verdict is PASS or FAIL only |
| 11-26 00:19 | 0.12.0 | rules | the evaluation basis maps the product's requirements to evaluators |
| 11-26 00:30 | 0.13.0 | machinery | result types: verdict, category, number; results for each item |
| 11-26 00:30 | 0.13.0 | rules | `question-form@2`, `question-opening@1`, `question-load@1`, `no-suggested-answer@3` |
| 11-26 00:35 | 0.13.0 | rules | `no-negative-assurance@1`, for the gap the basis put first |
| 11-26 07:11 | 0.14.0 | rules | `no-suggested-answer@3` is judged live |
| 11-26 07:32 | 0.14.0 | machinery | alignment with a person: TPR and TNR, on three sets |
| 11-26 08:29 | 0.14.0 | machinery | "evaluator" for the whole group, "LLM judge" for the model kind |
| 11-26 08:52 | 0.14.0 | machinery | `reference_based` in the code, and files of a person's results |
| 11-26 | 0.15.0 | machinery | `judging.yaml` keeps the digest of each file a judging reads by ref |

## The machinery

### 1. Evaluators specified with the patterns of the SUT (11-25 16:31)

- **What:** each part of the SUT got its counterpart: a system → an evaluator, a model config → the same model configs for an LLM judge, a scripted model config → one that answers LLM judges, a run manifest → a judging manifest, a test set → an evaluator set, the record → the judging's record, the capture contract → J6. Results are PASS or FAIL, with NOT JUDGEABLE and NOT APPLICABLE for a result that isn't about the SUT. The guarantees J1 to J9.
- **Why:** the user asked for binary results, code first and an LLM later, and to apply the patterns used to specify the SUT. The SUT's side already had refs, versions that never change, and checks before any model is woken.
- **Before it:** the check scripts `streams.py`, `understanding.py` and `golden.py` had no versions and changed in place with their system, gave true or false, printed their results and kept none, and were given one record by hand.

### 2. An evaluator set (11-25 16:35)

- **What:** a file that lists evaluators by ref, applied to the record of every repeat. How a set is applied beyond that, as a graph of steps, was left for a design of its own.
- **Why:** the user's "judge set". The name follows "test set", which lists cases the same way.

### 3. One case trace at a time (11-25 16:42)

- **What:** an evaluator reads one case of one record, with the record's `run.yaml` and the case's references, and nothing else. The spread, pass^k, the difference between arms, the agreement between evaluators and a preference between two answers moved to "Steps that read more than one trace", which became the analysis.
- **Why:** the user asked to concentrate on evaluators of one trace and to put the others in a class of their own. Judging one trace then never waits on judging another.

### 4. Judging apart from running (11-25 16:55)

- **What:** a judging manifest in `evaluation/judgings/` names the records and an evaluator set, and the judging's record is kept beside the records. The experiment file names no evaluators.
- **Why:** the user: a new set of evaluators should need no new experiment and no new run of the SUT. Two other ways were turned down: a new experiment version runs the model again, and a command with no file keeps no record of what judged what.
- **Paid off the same hour:** the four evaluators of decision 2 of the rules were written after the Sonnet runs, and judged their three records with no new run.

### 5. The check scripts become deterministic evaluators, each check a criterion (11-25 17:13, `evals@0.2.0`)

- **What:** `streams@1`, `understanding@1` and `golden@1` wrap the existing scripts. A deterministic evaluator has no file: its code is its checks. Each named check of a script became a "criterion" with its own verdict, kept as one label for each criterion, in a `.jsonl` file for each evaluator.
- **Why:** "criterion" was the assistant's choice, after "evaluation criterion" on the concepts page. It wasn't discussed with the user, who found it at 20:10 and didn't recognize it.

### 6. An LLM judge is a file; its model is in the set entry (11-25 18:34, `evals@0.3.0`)

- **What:** `artifacts/registry/evaluators/<name>/<version>.yaml` names the system, the phase and the output schemas, the criteria, and the prompt in full. It names no model: the set entry gives `model` and `repeat`, as a run manifest pairs a system with a model config. The model gets what the phase was sent and what it answered, and nothing that names the arm (J8). `evaluation/` calls the model through the runner's model code, scripted model configs included.
- **Why:** the user: an evaluator can be an LLM, and its prompt is in the evaluator. It is asked several times since an LLM's verdicts vary. Judging apart from running counts for more here, since each change to the prompt is a new version judged again on the same answers.

### 7. Results grouped by the evaluator set (11-25 20:08, `evals@0.4.0`)

- **What:** one `labels.jsonl` for each judging, where there had been one file for each evaluator.
- **Why:** the user: a judging applies a set, so its output is grouped by the set.

### 8. Two kinds of evaluator, and one rule for a result in common (11-25 20:30, `evals@0.5.0`)

- **What:**
  - "Criterion" and "label" are gone.
  - A deterministic evaluator runs named checks, each with a result and a detail, and gives their result in common.
  - An LLM judge has one rule, and answers PASS, or FAIL with a note. Its repeats must all agree, else its result is NOT JUDGEABLE.
  - One rule combines checks, repeats, evaluators and cases: FAIL if any part fails, else NOT JUDGEABLE if any part is, else PASS; NOT APPLICABLE only if every part is.
  - One result file for each run, for the whole set: `<arm>/<number>.json`.
- **Why:** the user counted 3 runs × 2 evaluators, expected 6 results, and found 69 lines. Their model: an evaluator is specialized, gives one result for a run, and writes a note when it fails. Two ways were put to them: split every check into an evaluator of its own (`rows@1`, `changes@1` and so on), or keep each evaluator whole with one result. The deterministic evaluators stayed whole, with their checks kept inside as results with names; the LLM judge was split (decision 5 of the rules).
- **The rule written into the requirements:** "A second rule is a second evaluator, so each result answers one question, and a FAIL says which rule was broken." For a deterministic evaluator the name of a failed check already says which rule broke.

### 9. Two modes of judging (11-25 21:19, `evals@0.6.0`)

- **What:** judging an experiment's records, where the question is about the SUT; and building an evaluator, where the question is about the evaluator, its records are picked one by one, and its results are compared with what it should give. A judging manifest can list records by their folders and have a `question` of its own. Result files lost `arm` and `repeat`, which `judging.yaml` keeps. At 19:19 the runner had stopped requiring an arm named `baseline` (`runner@0.4.0`).
- **Why:** the user: some experiments are only about the evaluators, or about seeing what the system does. The planted-faults experiment existed only to make a record for an evaluator, its question named `question-meaning@1` and went stale when that was split, and a run made by hand couldn't be judged.

### 10. An LLM judge names its prompt by ref (11-25 22:01, `evals@0.7.0`, `runner@0.5.0`)

- **What:** the prompt is a file in `artifacts/registry/prompts/`, named by the evaluator's file, as a phase of a system names its prompt. `execution/deploy/<env>.yaml` names the registries of the evaluators and the sets. A prompt's version has two parts (`one-matter@1.0`) and an evaluator's one (`one-matter@2`), so their refs never read the same. The `@1` evaluators were moved word for word into `@2` and the prompts `@1.0`, and every file `evals@0.7.0` couldn't read was removed at 22:07, with the judgings that used them.
- **Why:** to swap an evaluator's prompt as a phase's prompt is swapped. Two versions of one evaluator in one set give both prompts' results on the same traces, and their difference is a diff of two Markdown files.
- **Kept as it was:** the shape of an LLM judge's answer stays in code (`Given`), since every LLM judge answers in that one shape. A deterministic evaluator still has no file.

### 11. An answer that can't be read counts as a FAIL (11-25 late, `evals@0.12.0`)

- **What:** in analysis, a NOT JUDGEABLE caused by an SUT answer that can't be read is a FAIL of every evaluator and check of that trace. It is the one exception to J9.
- **Why:** Haiku's third answer wrote the key `" not_assessed"`. It made 32 of the 33 checks NOT JUDGEABLE, and the first analysis said "undetermined" where the results showed a worsening. The fault is the SUT's.

### 12. "Result" replaces "label" (11-26 00:01)

- **What:** an evaluator gives a result. PASS and FAIL are verdicts; NOT JUDGEABLE and NOT APPLICABLE are results with no value.
- **Why:** a review of the words of every page found "label" and "criterion" left from `evals@0.2.0` to `0.4.0`.

### 13. Result types (11-26 00:30, `evals@0.13.0`)

- **What:**
  - Each evaluator declares what it gives (`Gives`): a verdict, a category from a closed set, or numbers with their units. What it gives is part of its version (J1), and `judging.yaml` keeps it (J2).
  - A result can be given for each item, a question, a change or a row, with the ids of the input the item is about. Analysis pairs items across repeats and arms by those ids, never by their place (J10).
  - Nothing is combined across scales, and no score is made from several evaluators: a weight would say how many broken rules of one kind equal one of another, and nobody has decided that.
  - An LLM judge whose file says `asks: question` gives a verdict for each question, and its repeats are agreed question by question.
  - Every result kept before reads as a verdict, so no judging had to be made again.
- **Why:** the user asked for evaluators with other types of result, modeled in the types, and then set the direction: absolute evaluators, each deciding alone, with no golden answer and no answer key. Before, a count such as "5 questions" was only in a detail, where analysis can't read it.
- **Put aside:** ordered places such as 1 to 5, since people read neighboring places differently and LLM judges' ratings on them bunch together; a category or "can't tell" from an LLM judge, since each changes the answer the user chose for LLM judges; reason codes inside one rule; a number for each item.

### 14. Alignment with a person (11-26 07:32, built 08:52)

- **What:** an evaluator is measured against a person by two shares, kept apart: TPR, the share of the person's PASSes the evaluator passes too, and TNR, the share of the person's FAILs it fails too. They are measured on three sets that share no trace: the examples, the tuning set and the validation set. Built at 08:52: a file of a person's results in `evaluation/person-results/`, and [alignment.py](../../../evaluation/evals/alignment.py), which sets a kept judging beside one.
- **Why:** the chapter on automated evaluators ([[#^husain-2025b|Husain and Shankar 2025b]]). An evaluator stands in for a person's reading, so its results say as much as its agreement with a person. The first version of [[docs/evaluation/evaluators/evaluators|evaluators]] used another second share, the share of the evaluator's FAILs that the person agrees with; TPR and TNR don't move with how often the system fails.
- **Where it stands:** the first file, `understanding-planted@1`, holds only the planted faults and the decision on question 3. All are FAILs in the tuning set, so it gives a TNR and no TPR. No person has judged a trace.

### 15. "Evaluator" for the whole group (11-26 08:29)

- **What:** "evaluator" in the code, the files and the docs; "deterministic evaluator" and "LLM judge" for the two kinds; "judging" for the stage. `JudgeRef` became `EvaluatorRef`, and four pages were renamed.
- **History:** the files and folders said `evaluator` from the start. The docs moved to "judge" with `evals@0.5.0`, and came back.
- **Why:** it is the chapter's word for the group, and the user's framework's: the person, procedure or tool that applies a criterion. The versioned files already used it, so no version changed. It keeps clear of the auditor's "judgment".

### 16. Reference-free and reference-based in the code (11-26 08:52)

- **What:** `Evaluator.reference_based` is true for an evaluator that compares the answer with a right answer: `streams@1`, `understanding@1` and `golden@1`. All the others, the LLM judges among them, are reference-free. A judging's summary names each reference-based evaluator and what it compares with.
- **Why:** the chapter's split. A PASS against the input says the answer keeps a rule; a PASS against the golden answer says it agrees with one person's reading of the prompt.

### 17. Digests in `judging.yaml` (11-26, `evals@0.15.0`)

- **What:** `judging.yaml` keeps `digests`: the digest of each file a judging reads by ref, beside its ref, taken when the judging is planned (`JudgingDigests` in [judging.py](../../../evaluation/evals/judging.py)). They cover each LLM judge's file, the prompt it names and the model config of its entry; the system of each record; for each case, each reference an evaluator of the set reads that the case's folder has, such as `bundle.json`, `answer_key.json` or `golden/golden.json`; and the code that judged: the source of `evals` with its `pyproject.toml`, its `uv.lock` and `evaluation/forward/case_events.py`, and the runner, the engine and the `artifacts` library. A deterministic evaluator has no file, so its digest is the code's. A YAML file's digest is of its content as `yaml.safe_load` reads it, so an edit of its `#` comments leaves it the same. A judging kept before has no `digests`, and nothing refuses a digest that changed.
- **Why:** a version is kept from changing only by hand (J1). With the digests, two judgings that name the same refs and the same digests read the same content, and a reference edited in place between two judgings, such as a golden answer, shows (J2). The runner keeps the same for a run in `run.yaml` since `runner@0.8.0`, with the type `Digest` from `artifacts@0.8.0`.

## The rules

### 1. The golden answer, stage by stage (11-24 21:52)

- **What:** `golden.py` compares a run with the golden answer in 14 comparisons, from Stage 1 to Stage 4 of the prompt. Before them it gives one more result, `golden`, which names the golden answer and says whether it is reviewed, so its output counts 15 results on an answer it can read. It became `golden@1`, whose 14 checks are the comparisons (`GOLDEN_CHECKS` in [evaluators.py](../../../evaluation/evals/evaluators.py)).
- **Why:** one verdict on a whole answer hides where a difference starts ([[docs/log|the log]], "Symptoms of comparing whole answers"). Each detail says "not reviewed yet" while no person has reviewed the golden answer.

### 2. Four evaluators of the prompt's rules (11-25 17:13)

- **What:** `numbers@1` (cited values, numbers as written), `question-form@1` (one question mark, at most three per item, a question names its rows), `wording@1` (size words, conclusions, stream notes without amounts) and `requests@1` (what a change asks to corroborate it, no invented document numbers). Each reads only the answer and `bundle.json`.
- **Why:** they came from reading the three Sonnet answers beside `understanding@3.2`, looking for rules of the prompt that no check read. `numbers@1` is the next of the number checks of `AGENTS.md`: `understanding@1` asks only that a number be somewhere in the input, and `numbers@1` that it equal the cell it names.
- **What they found:** two FAILs, both in repeat 1, so each is a rule Sonnet keeps in two repeats of three. The golden answer breaks `names its rows` too, so either it or the rule is wrong; that is left to the person who reviews the golden answer.

### 3. One LLM judge for three rules of the questions (11-25 18:34)

- **What:** `question-meaning@1`, with three criteria in one prompt: `no suggested answer`, `premise held` and `one matter`. Its `one matter` rule listed as allowed the asks that the SUT's prompt itself joins, such as "why and during what period an automated user did not record entries".
- **Why:** these rules are about meaning, and code can't read them: a word list reads words. It had three criteria because the deterministic evaluators had criteria (decision 5 of the machinery).
- **Result:** PASS on every criterion of the three Sonnet answers, its repeats agreeing.

### 4. Planted faults (11-25 19:04)

- **What:** Sonnet's repeat 1 with one fault for each rule, kept by `scripted@17` and run with no model call. The LLM judge failed each fault in its question, in all three repeats, and nothing else.
- **Why:** an evaluator that has only said PASS hasn't shown it can find a FAIL. The limits were written down then: the faults are plain ones, and the faults and the prompt have one author.

### 5. The split into three LLM judges (11-25 20:30)

- **What:** `no-suggested-answer@1`, `premise-held@1` and `one-matter@1`, each with one rule, in the set `understanding-meaning@2`. Only `one-matter@1` kept the list of allowed asks.
- **Why:** decision 8 of the machinery: one rule for each LLM judge, so a FAIL says which rule broke. The cost: three calls for each trace where there had been one.
- **Result on the three Sonnet answers,** which the joined judge had passed: `no-suggested-answer@1` NOT JUDGEABLE, FAIL, FAIL; `premise-held@1` FAIL, FAIL, PASS; `one-matter@1` PASS in all three. Every FAIL is on question 3, "Why, and during what period, did SYS_MATCH not record the entries…?", which takes a lapse of SYS_MATCH for granted.

### 6. Question 3 is a fault of the prompt, and the evaluators stay (11-25 21:02)

- **What:** `understanding@3.2` asks for that wording, so the FAILs are a finding about the prompt. The two evaluators weren't given the list of allowed asks.
- **Why:** "An evaluator that excused the SUT's prompt could never find a mistake in it." On 11-26 it got the chapter's name, a fault of the prompt (a specification failure). A fault of the prompt is fixed in the prompt, and an evaluator is built for a fault of the model only, so these evaluators stay as they are, to show when the prompt is fixed.
- **Also seen:** `premise-held@1` failed question 3 twice and passed it once, worded almost the same each time, with its three repeats agreeing each time. Repeats that agree show how little an evaluator varies, and say nothing about whether it is right.

### 7. The evaluation basis: from the product's requirements (11-26 00:19)

- **What:** a page that maps each requirement to the rule of the prompt that states it and to the evaluator that reads it. Of 25 requirements, 8 are read, 13 partly and 4 by nothing.
- **Why:** every evaluator had been written from the prompt's rules, so the evaluation measured whether an answer follows the prompt, and no page said whether the prompt and the evaluators together cover what the product requires.
- **What it changed:** the reason for a new evaluator was until then "a rule of the prompt that no check reads", and from here it can also be "a requirement that nothing reads".

### 8. Questions read by item, by category and by count (11-26 00:30)

- **`question-form@2`:** the checks of `@1`, with a verdict for each question, row or change, and a new check, `open question first`, from the prompt's "Ask the open question first". Why: to follow one question through the repeats; and the new check fails planted fault 1 with no model call, which until then only an LLM judge had found. It gives the result of `@1` on every check of every kept answer.
- **`question-opening@1`:** a category for each question (what, why, how, yes/no and others), with no pass mark. The same code applies the rule in `question-form@2`. Why: a category becomes a verdict only where the prompt says which category breaks a rule.
- **`question-load@1`:** questions, words and the longest question, with no pass mark. Why: the prompt says to write the fewest questions and names no count, so the numbers describe an answer for a person to read beside the verdicts.
- **`no-suggested-answer@3`:** the rule of `@2` word for word, with a verdict for each question. Why: on the kept results the notes of `@2` named different questions in different repeats, repeats that agreed on FAIL could disagree on which question, and a question's place moves between answers.
- **Put aside, `coverage-rule@1`:** all 30 changes of the ten answers that can be read keep the coverage rule, and an evaluator with no observed failure costs effort and doesn't help improve the product ([[#^user-2025|the user 2025]]). Lines 68 and 78 of the prompt also disagree on the rule, which is a person's choice.

### 9. `no-negative-assurance@1` (11-26 00:35)

- **What:** one LLM judge for "do not say or imply that nothing else needs attention", reading every text of the answer: the notes, the questions and `not_assessed`. It has its own set, `understanding-boundary@1`, since the evaluators of `understanding-meaning` read the questions only. Its prompt also says what keeps the rule: saying that a stream's accounts are those its prior stream names states what was compared.
- **Why:** the first gap of the evaluation basis, and the framing's main worry.
- **Result:** FAIL in all 3 repeats on the planted record of `scripted@21`, naming all three faults, and PASS on the three Sonnet answers. One fault is worded close to a sentence of the prompt.

### 10. `no-suggested-answer@3` judged live (11-26 07:11)

- **Result:** planted question 1 failed in 2 repeats of 3, so it is NOT JUDGEABLE, where `@1` failed it in all 3. Two questions about SYS_MATCH that say the same in other words, in `haiku/1` and `haiku/2`, passed in all 3 repeats and failed in all 3. Of the 30 questions asked about, the repeats agreed on 25.
- **Open:** whether `@3` takes the place of `@2`, whether a question is agreed by all its repeats or by most, and with how many repeats. `premise-held` and `one-matter` for each question wait on this.

## Where a change in one layer changed the other

- **The criteria came from the scripts, and the joined LLM judge from the criteria.** `question-meaning@1` had three rules because the code evaluators had criteria. When the criteria went, the judge was split.
- **The split moved a list of exceptions into one prompt of three.** A decision about the machinery, one rule for each LLM judge, changed what two evaluators read, and they began to fail question 3. That FAIL became a finding about the SUT's prompt. The joined judge had applied the list to all three rules, and nobody had decided that either.
- **Asking about each question changed what the same rule found.** `no-suggested-answer@3` keeps the rule word for word and caught the planted fault in 2 repeats of 3, where `@1` caught it in 3. The shape of the answer the model is asked for is part of the evaluator.
- **A rule moved from an LLM judge to code.** `open question first` finds, with no model call, a fault that only `no-suggested-answer` had found. The category result type made that check possible.
- **Counting an answer that can't be read as a FAIL** changed what NOT JUDGEABLE means in analysis, for that one cause.
- **"A version never changes" was broken several times** while nothing was committed: labels joined by hand, code judgings judged again under the same manifest version, an arm renamed by hand in a record, versions removed. Each time the docs say what was done. A code judging gives the same results each time (J7), so nothing was lost there. The judgings with the first LLM judges were removed with their results, and what they found is only in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]].

## Where the reasons came from

| The reason | Decisions |
|---|---|
| The patterns of the SUT | evaluators specified as the SUT is, the judging manifest, the prompt by ref, prompt versions in two parts |
| The user's model of an evaluator | one trace at a time, results grouped by the set, an evaluator with one rule, PASS or FAIL with a note, evaluators that decide alone |
| A rule of the SUT's prompt | the four evaluators of `rules.py`, the three LLM judges, `open question first`, `question-load@1` |
| A requirement of the product | the evaluation basis, `no-negative-assurance@1` |
| A failure seen on a kept record | `no-suggested-answer@3`, an unreadable answer counted as a FAIL, `coverage-rule@1` put aside |
| Outside sources | verdicts with no scale of places, TPR and TNR, the three sets, a fault of the prompt or of the model, reference-free and reference-based, the word "evaluator" |
| Cost | judging apart from running, scripted model configs; the split costs three calls for each trace |

## Open on 2025-11-26

- No person has judged a trace. No evaluator's TPR is known, and its TNR only on plain faults planted by the author of its prompt.
- Whether `no-suggested-answer@3` takes the place of `@2`, and how its repeats agree.
- No LLM judge's prompt shows an example, and each asks for the result before the note; the chapter asks for examples and for a short reasoning first.
- Which reference an evaluator follows where the answer key and the golden answer disagree, on `SP1` and `SP6` of `ap-fictitious-vendor-fy25@10`.
- Sonnet judges answers Sonnet wrote, and may favor them.
- The fault of the prompt on question 3 is recorded, and the prompt hasn't changed.

## References

- Husain, H. and Shankar, S. (2025b). Implementing Automated Evaluators. Chapter 5 of the course reader of their AI evals course. ^husain-2025b
- The user (2025). Evaluation failure modes and workbench design. A note kept outside the repository. ^user-2025
