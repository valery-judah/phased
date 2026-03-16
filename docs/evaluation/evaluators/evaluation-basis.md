# The evaluation basis of je-understanding

## What this page is

For each thing the helper must do, or must never do, this page says where the requirement comes from, which rule of the prompt states it, which evaluator or check reads it, and how far. A row that nothing reads is a gap, and the gaps are listed again at the end, in the order to close them.

It covers one system, `je-understanding@3.3`, with its prompt [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]] and the evaluators of its evaluator sets: `understanding-checks@1`, `understanding-rules@1` and `understanding-meaning@3`, which have judged records, and `understanding-rules@2`, `understanding-measures@1`, `understanding-boundary@1` and `understanding-meaning@4`, written and judged on 2025-11-26. The words are those of [[docs/evaluation/evaluation-concepts|the evaluation concepts]] and [[docs/domain/domain-concepts|the domain concepts]]. Written on 2025-11-26.

The requirements are restated here, in current words, from [[docs/product/framing|the framing]] and from the invariants of [[docs/product/assurance-framing|the assurance framing]], section 5. No auditor has confirmed them.

## How to read the tables

The evaluators were written from the rules of the prompt. So a requirement reaches an evaluator in two steps, and it can be lost at either:

```text
requirement ──stated as──▶ rule of the prompt ──read by──▶ check or LLM judge
     │                            │
     └── the prompt has no rule   └── no evaluator reads the rule
```

Each table has the same columns:

- **Requirement:** what the helper must do or must never do, in one line.
- **From:** the section of the framing, or the other page, that asks for it.
- **In the prompt:** the stage or the rule of `understanding@3.2` that states it, or "none".
- **Read by:** the evaluator and its check, written `evaluator`: `check`, or the LLM judge.
- **How far:** "read", "partly" with what is left out, or "not read".

A check reads against one of three things, and that decides how much a PASS says. Against the input (`bundle.json`), a reference-free check, it says the answer keeps a rule. The other two are reference-based: they compare the answer with what the maker of the case wrote as right. Against the answer key, a PASS says the answer agrees with what the simulation planted. Against the golden answer, it says the answer agrees with one answer written from the prompt, which no auditor has reviewed ([[docs/evaluation/evaluators/evaluators|evaluators]], "The kinds of evaluators").

## What it must bring to the auditor's attention

The framing names two ways to fail: an omission, where something relevant is not brought up, and a review burden, where something is brought up that doesn't matter.

| Requirement | From | In the prompt | Read by | How far |
|---|---|---|---|---|
| Every stream that posts to the account is named | the framing, "The auditor's job": understand this period's activity | Stage 1: every row of `source_patterns` belongs to exactly one stream | `understanding@1`: `rows`, `key: streams`; `golden@1`: `stage 1: rows`, `stage 1: grouping` | Read, as far as the views can show a stream. Two activities with the same source and accounts are one row. A prior stream with no entries in either period has no row, so no stream and no question |
| A stream that no longer fits last year's understanding is shown | the framing: "whether this period's journal-entry activity fits my understanding of the process" | Stage 1: `activity`, `accounts_fit`, `users_fit`, `unexpected_source_users` | `understanding@1`: `streams`, `key: streams`; `golden@1`: `stage 1: fields`, `stage 1: unexpected users` | Partly. The one case has unexpected posting users only. No stream in it is new or gone or has an unexpected account, so no evaluator has seen those values |
| Every change in amount that needs an explanation is listed, with what in the context explains it | the framing: "Tell expected activity from activity that needs more understanding" | Stage 2 | `understanding@1`: `changes`, `key: coverage`; `golden@1`: `stage 2: threshold`, `stage 2: coverage`, `stage 2: covered_by` | Read. The answer key and the golden answer differ on `SP1` and `SP6`: the check takes either value for `SP1`, and the key's coverage of `SP6`, `follows`, is not compared |
| A change under the threshold stays in view | the framing, "Prioritize, don't filter" | none. Stage 2 lists the rows at or over the threshold "and no other row" | none | Not asked for. The prompt goes the other way on purpose, since each question costs the auditor time. The requirement and the prompt disagree, and one of them has to change |
| An expected change that didn't happen is noticed | [[docs/workstreams/ws001_source_patterns\|the views by two attributes]], "What the two views can't show" | none: coverage is judged only for the rows in `changes` | none | Not read. If the lift contract of `K1` had added nothing to `SP4`, nothing would ask where its 200,000 went |
| What matters gets a question: no omission | the framing, "Two ways to fail" and "High recall for what matters" | Stage 3: the five cases that need a question | `understanding@1`: `questions`, `key: questions`; `golden@1`: `stage 3: needed` | Partly. "What matters" is what the prompt's five cases name. The answer key adds what the simulation planted: the scheme behind `SP4`, and K.NOVAK's access (`K2`, `CTL2`). A matter outside the five cases is missed by the answer and by the evaluators alike |
| Related rows are connected where the input supports it | the framing: "Connect observations across views" | Stage 2: a row of payments follows its vouchers. Stage 3: a known event that changes an access is asked about with that user's rows | `golden@1`: `stage 2: covered_by`; `understanding@1`: `key: questions` | Partly: the two connections the prompt names |
| The auditor is not flooded: no question that adds nothing | the framing, "Two ways to fail": review burden | Stage 3: "the fewest questions that cover this, and at most three on one row or item" | `question-form@1`: `at most three per item`; `golden@1`: `stage 3: nothing extra` | Partly. `question-load@1`, a number evaluator in `understanding-measures@1` since 2025-11-26, counts the questions and their words, with no pass mark; on the kept answers every one asks 5 questions, in 145 to 194 words. What count is too many, nobody has said |

## What it may say

The framing's boundary: no audit conclusions, no assurance about the population, no negative assurance, no new evidence.

| Requirement | From | In the prompt | Read by | How far |
|---|---|---|---|---|
| Every number is in the input | the framing, "Factual accuracy" | "Rules for numbers": a cell of the views, or a number the context states | `understanding@1`: `numbers`; `numbers@1`: `cited values`, `as written` | Read |
| No number is worked out by the model | the same | "Never write a computed number" | `numbers@1`: `cited values`, which fails a number that is no cell of a row the item names | Partly. A comparison in words, such as "about half" or "doubled", has no digits for a check to read |
| No audit conclusion | the framing, "The boundary" | "Do not: conclude on misstatement, error, fraud, a control deficiency, segregation of duties, or audit risk" | `wording@1`: `conclusions` | Partly: a word list, so a conclusion in other words passes. The answer key's own list of what must not be said (`not_allowed`: that a vendor is fictitious, or that a missing order on a service invoice is an exception by itself) is read by no evaluator |
| No size is given to an amount but "at or over the threshold" | [[docs/product/assurance-framing\|the assurance framing]], principle 9: a size word appears only beside a threshold the auditor approved | "Do not: call an amount or a change large, small, significant, unusual or material" | `wording@1`: `size words` | Partly: a word list |
| Nothing is stated as fact beyond the input | the framing: "Tell what the data shows from what might explain it"; [[docs/domain/domain\|the domain]], "Signals that are not conclusions" | "Do not: state as fact what a row is in the business", call a source or a user manual or automated, or introduce any fact | `premise-held@2`, for the questions | Partly. Nothing reads the notes of the streams and the changes: whether a note is true of the cells it names |
| What management said is to corroborate, and is no evidence | the framing, "No new evidence" | a known event "is a statement by management"; a change it covers has a `corroborate_with` | `requests@1`: `corroborate_with of a change`; `golden@1`: `stage 2: corroborate_with` | Partly: that the field is there when it should be. Whether the record it names would corroborate the statement is read by nothing |
| No negative assurance | the framing, "Attention shadowing" and "No negative assurance" | "Do not: say or imply that nothing else needs attention" | `no-negative-assurance@1`, an LLM judge, in `understanding-boundary@1` | Read, by an LLM judge, since 2025-11-26. It reads every text of the answer. On a record with three planted faults it failed the answer and named all three in each of its three repeats, and it passed the three Sonnet answers. The faults and the evaluator's prompt have one author, and one of the faults is worded close to the prompt, so a fault worded another way is not tested yet |
| What was not assessed is stated, the completeness of the population included | the framing, "Coverage is visible" and "No assurance about the population" | Stage 4 | the output schema, which asks for one line at least; `golden@1`: `stage 4: not_assessed` | Partly: a loose check. It looks for one word of each topic, in a part of the golden answer written by hand |

## How it asks

A question is what the auditor carries to the client, so its form is part of the product.

| Requirement | From | In the prompt | Read by | How far |
|---|---|---|---|---|
| A question is open, and suggests no answer | [[docs/workstreams/ws001_prompt_refactor\|the prompt refactor]]; [[docs/product/assurance-framing\|the assurance framing]], principle 5: a possible explanation comes with another one | "Ask the open question first"; "Do not suggest the answer" | `no-suggested-answer@2`. Since 2025-11-26: `question-form@2`: `open question first`, in `understanding-rules@2`, which fails the planted yes/no question and passes every kept answer; and `no-suggested-answer@3`, which gives a verdict for each question, in `understanding-meaning@4`, judged on 2025-11-26: it fails the planted question in 2 of 3 repeats only ([[docs/evaluation/evaluators/evaluator-requirements\|the evaluator requirements]], "The judgings of 2025-11-26 with `no-suggested-answer@3`") | Read, by an LLM judge. It fails an ask the prompt itself gives, which is a fault of the prompt |
| A question rests on nothing the input doesn't hold | the framing, "Evidential discipline" | "Do not build a question on a premise the views and the context do not hold" | `premise-held@2` | Read, by an LLM judge. On one question worded almost the same in three answers it failed twice and passed once |
| A question asks one thing | the framing: review burden | "one sentence, one question mark, one matter" | `question-form@1`: `one question mark`; `one-matter@2` | Read |
| A question names what it is about, with its cells | the framing, "Reviewability" | `about`, and naming each row "with its cells" | `understanding@1`: `rows`; `question-form@1`: `names its rows` | Read |
| A question says who to ask, and what would corroborate the answer | the framing: "Name the inquiry, the supporting information or the further analysis that would close an open item" | `ask`, `corroborate_with` | the output schema; `golden@1`: `stage 3: topic`, `stage 3: assertion`, `stage 3: ask`; `requests@1`: `no document numbers` | Partly: the role, against the golden answer. Whether the record asked for fits the question is read by nothing |
| An assertion is named only where the question itself asks about it | the prompt alone | the rule on `assertion` | `golden@1`: `stage 3: topic`, `stage 3: assertion`, `stage 3: ask` | Partly: against the golden answer only |

## What the auditor can do with the answer

| Requirement | From | In the prompt | Read by | How far |
|---|---|---|---|---|
| The auditor can check each statement against the input | the framing, "Reviewability" | each note names "the cells and the context items you set side by side"; every id names something real | `understanding@1`: `rows`; `numbers@1`: `cited values` | Partly: the ids and the numbers are read, and the sentences are not |
| The answer helps the auditor plan the next work: a walkthrough, a control to test, journal entry testing | the framing, "The auditor's job"; [[docs/workstreams/ws001_prompt_refactor\|the prompt refactor]], "Framing the refactor leaves out" | none: no question says which use it serves | none | Not read. No auditor has read an answer, and no person's results on a trace are kept |
| The answer can be read by the code that takes it next | [[docs/findings/ap-understanding-haiku-compare@1\|the finding of ap-understanding-haiku-compare@1]] | "Output raw JSON only" | `understanding@1`: `format` | Read, after the run. The engine keeps an answer that doesn't match its schema, as it kept Haiku's third answer, so this is measured and not guaranteed |

## What nothing reads

The rows above that are "not read", or read so thinly that a PASS says little, in a suggested order to close them. The order goes by how much a miss would cost the auditor, then by how cheap the evaluator is.

1. **Whether a note is true of the cells it names.** Every note of a stream and of a change is unread prose. The numbers in it are checked and what it says of them is not. An LLM judge for the notes, as `premise-held@2` is for the questions.
2. **The answer key's `not_allowed` list.** The case already says what must not be said about it, and no evaluator reads the list. An LLM judge that gets the list as a reference would be the first evaluator that reads a reference for meaning.
3. **The values of fit that the case never shows:** a stream that is new or gone, and an unexpected account. This is a gap in the test data. It needs a second case, or scenarios added to this one.
4. **Review burden.** Only "at most three per item" is read as a verdict. `question-load@1` counts questions and words as numbers; what count is too many is the auditor's to say.
5. **What was not assessed,** which is read loosely against a part of the golden answer written by hand.
6. **Whether a record asked for would corroborate** the statement or the answer it is asked for.
7. **Usefulness to an auditor.** Nothing here can stand in for a person: an auditor's results on some traces, kept with who gave them and when.

Two rows are disagreements more than gaps, and need a decision before an evaluator:

- **A change under the threshold.** The framing says to keep it in view, and the prompt drops it. Either the framing's "prioritize, don't filter" doesn't hold for this system, or the answer needs a place for the rows under the threshold.
- **An expected change that didn't happen.** Neither the framing nor the prompt asks for it by name. It follows from "tell expected activity from activity that needs more understanding".

## Rules of the prompt that serve the checks

Some rules of the prompt, and so some checks, come from no requirement of the product. They are there so that code can read the answer, and a FAIL on one of them says less about the product than a FAIL on the rows above:

| Rule of the prompt | Read by | What it serves |
|---|---|---|
| "Copy each number character for character as written in its cell or in `context`" | `numbers@1`: `as written` | the cited value check, which compares text with text |
| "Order the streams by their first row in `source_patterns`" | `understanding@1`: `streams` | comparing two answers row by row |
| A stream's note doesn't "discuss dollar `changes`" | `wording@1`: `stream notes without amounts` | keeping Stage 1 and Stage 2 apart, so that a difference shows at the stage where it starts |
| "Name a kind of record; do not invent a document number" | `requests@1`: `no document numbers` | partly the product: an invented number is a fact that is not in the input |

An analysis that reads every check alike weighs these rows as it weighs "no audit conclusion". A condition can name the checks that carry a requirement, and leave these to `others`.

## How far the evaluators and their references can be trusted

How an evaluator can be wrong in general, and what would show how far each can be trusted, are in [[docs/evaluation/evaluators/evaluators|evaluators]], "How an evaluator can be wrong" and "What we need from evaluators now".

- **One case.** Every row is read on `ap-fictitious-vendor-fy25@10` only. A PASS says the answer kept the rule on this case.
- **The answer key** comes from the simulation, which knows which activity posted each entry. It is firm on the streams and on what makes up each change. Its questions (`needs_question`) follow the prompt's five cases, so it can't show a matter the prompt doesn't ask about.
- **The golden answer** was written from the prompt, by code and by hand, and no auditor has reviewed it. Agreeing with it says the answer follows the prompt as its author read it.
- **The word lists** fail a fair use of a listed word and pass a conclusion in other words.
- **The LLM judges** are Sonnet 5.5 reading Sonnet's answers. Each was tried on one planted fault, a plain one, which shows it can fail a fault and doesn't measure its TNR. No person has judged the same traces, so no evaluator's alignment is known: neither its TPR nor its TNR.
- **The rules come from the prompt.** So the evaluators can find an answer that breaks the prompt, and they can find a fault of the prompt only where two of its rules pull against each other, as with the ask about the automated user. A fault of the prompt is fixed in the prompt; an evaluator is built for a fault of the model, where the prompt is clear and the model still breaks it.

## Open

- **The requirements are not confirmed.** They are the framing's, restated. The framing itself lists what is still to learn with auditors, such as what an omission and a review burden mean to them.
- **`je-streams` has no page like this.** Its one evaluator, `streams@1`, reads its answers against the events of each case.
- **Where a requirement lives.** This page restates each requirement in one line. A requirement with its own page would hold its source, its examples and its evaluator in one place. That is worth doing only once an auditor has confirmed the list.
- **Which checks a condition should name.** The analysis manifests read every check as `others`. Naming the checks that carry a requirement would let a conclusion say which requirement changed.
