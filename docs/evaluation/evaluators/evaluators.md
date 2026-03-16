# Evaluators: why we need them, their kinds, and what we need from them now

## What this page is

The short page about evaluators: why the evaluation needs them, the kinds there are, the evaluators we have, how an evaluator can be wrong, and what we need from evaluators now. It doesn't say how to design or build an evaluator. The details are on other pages:

- [[docs/evaluation/evaluators/evaluator-requirements|The evaluator requirements]]: how evaluators are specified and run, the two modes of judging, what judging promises, and the history of each judging.
- [[docs/evaluation/evaluators/scales|Scales]]: verdicts, categories and numbers, and evaluators that give a value for each question or other item.
- [[docs/evaluation/evaluators/evaluation-basis|The evaluation basis of je-understanding]]: which evaluator reads which requirement, and what nothing reads.
- The protocols: [[docs/protocols/check-an-evaluator|check an evaluator]], [[docs/protocols/judge-records|judge records]], [[docs/protocols/new-llm-judge-version|a new LLM judge version]], [[docs/protocols/new-deterministic-evaluator-version|a new deterministic evaluator version]].

## Why we need evaluators

A run only executes. Its record says what ran and what the system answered, and never whether the answer was right ([[docs/evaluation/run-model|the run model]]). An evaluator reads one case trace and gives a result about it, such as PASS or FAIL on one rule. Every question an experiment asks, such as "did the new prompt help?" or "is Haiku as good as Sonnet?", is answered from those results.

A person could read the answers instead, and for now a person does read some. Evaluators are needed for four reasons:

- **There are too many answers to read.** An experiment has arms × repeats × cases answers. The repeats are needed because a model's answers vary: Sonnet kept the rule `as written` in two repeats of three. One reading of one answer can't show that.
- **Every answer is read the same way.** An evaluator is fixed by its version, so the two arms of a comparison are read by the same rule. A person reading 30 answers drifts, and two people read a rule differently.
- **A new evaluator reads old records.** Judging is apart from running, so an evaluator made today judges the records of last week with no new run of the system ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Two modes of judging").
- **A requirement is read only where an evaluator reads it.** The evaluation basis lists what the helper must do and must never do; a row that no evaluator reads is a gap.

An evaluator stands in for a person's reading. So a result from an evaluator says as much as the evaluator's agreement with a person, and that agreement has to be measured. The rest of this page comes back to that.

## The kinds of evaluators

Evaluators differ in four ways, and each evaluator has a place on all four.

**How it judges.**

- **A deterministic evaluator** is code in `evaluation/`. It runs several named checks, each with a result and a detail, and gives the same result every time, so it judges once. It suits a rule code can read: a number equals its cell, a question has one question mark, a listed word is absent.
- **An LLM judge** is a model asked one rule, from a prompt in `artifacts/registry/prompts/`. It answers PASS, or FAIL with a note saying why. Its answers vary, so it is asked several times about each trace, and its result is NOT JUDGEABLE when the repeats disagree. It suits a rule about meaning: a question leads toward one reading, a premise isn't in the input.

**What it gives** ([[docs/evaluation/evaluators/scales|scales]]).

- **A verdict:** PASS or FAIL, about the system. Two more results say the result isn't about the system: NOT JUDGEABLE, when the trace can't support a result or the evaluator can't give one, and NOT APPLICABLE, when the rule doesn't apply to the case.
- **A category,** such as the word each question opens with.
- **Numbers,** such as how many questions an answer has. A number or a category applies no rule. A person reads it beside the verdicts.

**What it reads the answer against** ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]). This decides how much a PASS says. A **reference-free evaluator** needs no right answer: it reads the answer against the input, or by itself. A **reference-based evaluator** compares the answer with what the maker of the case wrote as right ([[#^husain-2025b|Husain and Shankar 2025b]], section 5.1).

- **The input** (`bundle.json`), reference-free: a PASS says the answer keeps a rule, such as every number being in its cell.
- **The answer key,** reference-based, from the simulation that made the case: a PASS says the answer agrees with what was planted in the data.
- **The golden answer,** reference-based, written from the prompt: a PASS says the answer agrees with one answer, as its author read the prompt.

A reference-free evaluator can read any answer, on any case. A reference-based evaluator reads only cases that have an answer key or a golden answer, and says no more than that reference does. `understanding@1` is both: its `key:` checks read the answer key, and its other checks the input. In the code, `Evaluator.reference_based` says which ([evaluators.py](../../../evaluation/evals/evaluators.py)), and a judging's summary names each reference-based evaluator and the right answer it compares with.

**What it judges at once.** Most evaluators give one result for the whole answer. An LLM judge whose file says `asks: question` gives one result for each question, and its result for the answer is theirs in common.

One kind is named in the docs and not built: a preference between two answers of one case, which reads two traces at once. A person's results are kept as an evaluator's are, with who and when, in `evaluation/person-results/` (below).

## The evaluators we have

On 2025-11-26. The deterministic evaluators are in [evaluators.py](../../../evaluation/evals/evaluators.py), [rules.py](../../../evaluation/evals/rules.py) and [measures.py](../../../evaluation/evals/measures.py); the LLM judges are files in [artifacts/registry/evaluators/](../../../artifacts/registry/evaluators). Every LLM judge is Sonnet 5.5, asked 3 times about each trace.

| Evaluator | How | Gives | Reads against | What it reads |
|---|---|---|---|---|
| `streams@1` | code | a verdict | the answer key (`events.yaml`) | je-streams: the streams, numbers, tie-out, questions |
| `understanding@1` | code | a verdict | the input and the answer key | je-understanding: format, rows, streams, changes, questions, numbers |
| `golden@1` | code | a verdict | the golden answer | je-understanding, stage by stage |
| `numbers@1` | code | a verdict | the input | cited values, and numbers copied as written |
| `question-form@1`, `@2` | code | a verdict | the input | one question mark, at most three per item, a question names its rows; `@2` by item |
| `wording@1` | code | a verdict | word lists | size words, conclusions, stream notes without amounts |
| `requests@1` | code | a verdict | the input | what a change asks to corroborate it, no invented document numbers |
| `question-load@1` | code | numbers | none | questions, words, the longest question |
| `question-opening@1` | code | a category for each question | none | the word each question's ask opens with |
| `no-suggested-answer@2`, `@3` | LLM | a verdict; `@3` for each question | the input | a question doesn't lead toward one answer |
| `premise-held@2` | LLM | a verdict | the input | a question takes for granted nothing the input doesn't hold |
| `one-matter@2` | LLM | a verdict | the input | a question asks about one matter |
| `no-negative-assurance@1` | LLM | a verdict | the input | no text says or implies that nothing else needs attention |

## How an evaluator can be wrong

An evaluator is wrong in two ways: it fails an answer a person would pass (a false FAIL), or it passes an answer a person would fail (a false PASS). An evaluator's **alignment** is its agreement with a person who knows the domain, measured on traces both have judged by two shares, kept apart:

- of the traces the person passes, the share the evaluator passes too: its true positive rate, **TPR**, with PASS counted as the positive;
- of the traces the person fails, the share the evaluator fails too: its true negative rate, **TNR**.

A low TPR means many false FAILs; a low TNR means many false PASSes, which is the costlier error here, since a false PASS lets a fault reach the auditor. One share of agreement over all traces hides which way the evaluator is wrong, and it moves with how often the system fails. An evaluator whose results disagree with the person it stands in for gives an experiment a wrong conclusion, and nothing in the judging shows it. So far nothing has gone wrong that we know of, but no evaluator has been compared with a person, so we wouldn't know.

**A deterministic evaluator** reads the letter of a rule.

- It fails a fair answer: a word list fails a fair use of a listed word, and `numbers@1` failed Sonnet for writing the threshold `100,000` where the input writes `100000`.
- It passes an unfair one: a word list passes a conclusion in other words. Code can't read meaning, so no planted fault of meaning was found by a deterministic evaluator.
- It reads its rule as its author read the prompt. `question-form@1` fails a question that names rows without their cells, and the golden answer has such a question too: either the answer or the rule is wrong, and a person has to decide.

**An LLM judge** reads meaning, with the faults of a model.

- **It varies between repeats** of one trace. We handle this: a result its repeats disagree on is NOT JUDGEABLE.
- **It varies between traces** that differ a little. `premise-held@1` failed question 3 in two records and passed it in a third, with the question worded almost the same each time, and its three repeats agreeing each time. Repeats that agree show how little an evaluator varies, and say nothing about whether it is right.
- **It reads the rule otherwise than the person who wrote it.** `question-meaning@1` read the asks the system's prompt itself makes as allowed under all three of its rules, where its prompt allowed them under one ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "The judgings with the three LLM judges").
- **It has known biases.** LLM judges favour the answer shown first and the longer answer ([[#^zheng-2023|Zheng et al. 2023]]), and a model favours text of its own ([[#^panickssery-2024|Panickssery et al. 2024]]). Our LLM judges are Sonnet reading Sonnet's answers.
- **Its prompt shows no examples.** Each of our four evaluator prompts states its rule and what PASS and FAIL mean, and none shows a clear PASS and a clear FAIL, which the chapter names as the most common mistake in an LLM judge's prompt. Each also asks for the result first and the note after it, where the chapter asks for a short reasoning first and the answer after it ([[#^husain-2025b|Husain and Shankar 2025b]], sections 5.3 and 5.9).

**Both kinds** depend on what stands behind them.

- **The reference.** The golden answer was written from the prompt, and no auditor has reviewed it. The answer key and the golden answer disagree on `SP1` and `SP6` of `ap-fictitious-vendor-fy25@10`, and it isn't decided which an evaluator follows.
- **The rule.** Every rule comes from the system's prompt. An evaluator finds an answer that breaks the prompt. It finds a fault of the prompt only where two of the prompt's rules pull against each other.
- **The person's own rule moves.** People need a rule to grade answers, and grading answers is how they find the rule, so an evaluator's rule is defined and refined while a person grades ([[#^shankar-2024|Shankar et al. 2024]]). An evaluator fixed before anyone has read the answers keeps the first reading of the rule.

## How we check evaluators today

One way: planted faults ([[docs/protocols/check-an-evaluator|check an evaluator]]). A scripted model gives a kept answer with a fault written into it for each evaluator, and each evaluator should fail the fault planted for it, and nothing else. Every LLM judge has failed its planted fault and quoted the planted words; `no-suggested-answer@3` did so in 2 repeats of 3.

What this shows: the evaluator can find a FAIL, and it finds a plain one where it is. An evaluator that has only said PASS hasn't shown that.

What it doesn't show:

- **Its TNR: how often it finds a fault close to the line.** Each evaluator was tried on one or three faults, each a plain one, and the faults and the prompt have one author.
- **Its TPR: how often it fails a fair answer.** The clean answers it passed were also read by hand, by one person, with no results kept.
- **Whether it agrees with an auditor.** No auditor has judged a trace.
- **How it does on traces it wasn't written for.** The person who wrote an evaluator's prompt also planted its faults, and the evaluator is checked on that record only. The chapter calls this overfitting the evaluator's prompt: it looks right on the traces its author had in mind, and nothing shows how it does on others ([[#^husain-2025b|Husain and Shankar 2025b]], section 5.9).

Since 2025-11-26 the results an evaluator should give on the planted records are also in a file of a person's results, [understanding-planted@1](../../../evaluation/person-results/understanding-planted/1.yaml), and `task eval:align -- <judging>@<version> understanding-planted@1`, from `evaluation/evals/`, sets a kept judging beside it ([alignment.py](../../../evaluation/evals/alignment.py)). The file holds FAILs only, all in the tuning set, so it gives a TNR on the planted faults and no TPR. On it, `no-negative-assurance@1` fails its planted record, a TNR of 1 of 1, and `no-suggested-answer@3` gives no verdict on its three results, since its repeats disagree.

## What we need from evaluators now

In order. The first three decide how far any result can be trusted; the rest widen what is read.

1. **A person's results on traces, in three sets.** For each LLM judge, a person who knows the domain, such as an auditor or the specialist who reviews the golden answer, judges traces on the evaluator's rule: PASS, or FAIL with a note. Their results are kept in a file of a person's results, `evaluation/person-results/<name>/<version>.yaml`, with who gave them and when, each result on one evaluator's rule, for the trace or one item of it, in one of the three sets. The file and the command that compares it with a judging are built; no person has judged a trace into one yet. The chapter splits them into three sets that share no trace ([[#^husain-2025b|Husain and Shankar 2025b]], section 5.4):
   - **the examples:** a few clear PASSes and clear FAILs, the only traces the evaluator's prompt may show;
   - **the tuning set:** the traces the evaluator is run on after each change to its prompt, to see where it still disagrees with the person;
   - **the validation set:** traces held back until the prompt is final, and read once, to measure the evaluator's TPR and TNR.

   The chapter calls these the training, development and test sets; here "test set" is the system's cases (`artifacts/registry/testsets/`), so the three sets take the names above. It suggests 30 to 50 PASSes and as many FAILs in each of the tuning and validation sets, a tenth to a fifth of the traces as examples, and a TPR and a TNR each over 90% before an evaluator is trusted, set higher where an error costs more. With `asks: question`, each answer gives about five results, so a few dozen answers fill the sets.
2. **The evaluator tuned on the tuning set,** a new version of its prompt for each change ([[docs/protocols/new-llm-judge-version|a new LLM judge version]]). Each version shows examples from the example set, asks for a short reasoning before the result, and is run on the tuning set; the person reads each false PASS and false FAIL, and either the prompt changes or the person's rule does. If the shares stop rising, the chapter's next steps are a stronger model, the rule split into two evaluators, or better results from the person. When the prompt is final, the evaluator is run once on the validation set, and its TPR and TNR are kept with its version.
3. **A file of the results each record should give,** which code compares with an evaluator's results. Built on 2025-11-26: the file of a person's results holds the planted faults and a person's results alike, and `alignment.py` prints each evaluator's TPR and TNR for each set, and each false PASS, false FAIL and trace with no verdict. The planted faults of `scripted@17` and `scripted@21` are its first file. Not built: keeping its output beside the judging.
4. **Harder traces for each evaluator,** added to all three sets: faults close to the line, written by someone who hasn't read the prompt, and fair answers that a careless evaluator would fail, such as a fair use of a listed word. Each evaluator needs both, so its TPR and its TNR are both measured.
5. **The evaluator measured again after a change:** another model for the evaluator, another model or prompt for the system, or a kind of fault no set holds yet. A TPR and a TNR hold only for the evaluator's version, its model and the kind of answers they were measured on.
6. **A second model as LLM judge** on the same traces, such as Haiku beside Sonnet. Where the two disagree, a person reads the trace. This doesn't replace step 1: two models can agree and both be wrong.
7. **A decision on which reference an evaluator follows** where the answer key and the golden answer disagree, and a review of the golden answer by a person.
8. **Evaluators for what nothing reads,** in the order of [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], "What nothing reads": first whether a note is true of the cells it names, then the answer key's `not_allowed` list.

Until steps 1 and 2 are done, the finding of an experiment should say, for each LLM judge it reads, that the evaluator has been checked on planted faults only.

## What we don't need yet

- **Scales of places,** such as 1 to 5. People read neighboring places differently ([[#^husain-2025a|Husain and Shankar 2025a]]), and LLM judges' ratings on them bunch together ([[#^dhinakaran-2025|Dhinakaran and Chavali 2025]]). A verdict is easier to agree on ([[docs/evaluation/evaluators/scales|scales]], "Put aside").
- **A preference between two answers.** It needs its own design, and the comparisons we run now are read from verdicts by arm.
- **A corrected pass rate.** With an evaluator's TPR and TNR, the share of answers an evaluator passes on many traces no person has judged can be corrected for the evaluator's errors, with a bootstrap interval around it; the chapter shows that an evaluator's errors mostly widen that interval and move the corrected share little ([[#^husain-2025b|Husain and Shankar 2025b]], section 5.6). It needs many traces of many cases, and we read one case by its repeats. Until then the two shares and the traces behind them say more.
- **An evaluator for a rule no answer has broken.** An evaluator with no observed failure costs effort and doesn't help improve the product ([[#^user-2025|the user 2025]]).
- **An evaluator for a fault of the prompt.** The chapter tells apart a fault of the prompt, where the system's prompt is unclear or asks for the fault itself (a specification failure), and a fault of the model, where the prompt is clear and the model still breaks it (a generalization failure). A fault of the prompt is fixed in the prompt, and an evaluator is built for a fault of the model only ([[#^husain-2025b|Husain and Shankar 2025b]], section 5.1). Question 3 of the Sonnet records is a fault of the prompt: `understanding@3.2` asks for its wording, as [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]] say, in "The judgings with the three LLM judges". The evaluators that fail it stay as they are, so they show when the prompt is fixed.

## References

- Dhinakaran, A. and Chavali, S. (2025). [Testing Binary vs Score Evals on the Latest Models](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/). Arize. ^dhinakaran-2025
- Husain, H. and Shankar, S. (2025a). [Why do you recommend binary (pass/fail) evaluations instead of 1-5 ratings (Likert scales)?](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html). ^husain-2025a
- Husain, H. and Shankar, S. (2025b). Implementing Automated Evaluators. Chapter 5 of the course reader of their AI evals course. ^husain-2025b
- Panickssery, A., Bowman, S. R. and Feng, S. (2024). [LLM Evaluators Recognize and Favor Their Own Generations](https://arxiv.org/abs/2404.13076). arXiv:2404.13076. ^panickssery-2024
- Shankar, S. et al. (2024). [Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences](https://arxiv.org/abs/2404.12272). arXiv:2404.12272. ^shankar-2024
- The user (2025). Evaluation failure modes and workbench design. A note kept outside the repository. ^user-2025
- Zheng, L. et al. (2023). [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685). arXiv:2306.05685. ^zheng-2023
