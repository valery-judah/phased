# Scales: verdicts, categories and numbers

## What this page is

What an evaluator can give besides one PASS or FAIL for the trace: which scales there are, which evaluators give each, how an evaluator says its scale, how results are combined, and what analysis does with each scale. Built on 2025-11-26, in `evals@0.13.0`, and the charts in `evals@0.14.0`. Why evaluators are needed and their kinds are in [[docs/evaluation/evaluators/evaluators|evaluators]]; the analysis's own design is in [[docs/evaluation/analysis-model|the analysis model]], "Scales".

The page was `absolute-judges.md` until 2025-11-26. Its record of how the scales were built, step by step, and the values its evaluators gave on each kept answer were cut when it was renamed. What the live judging of `no-suggested-answer@3` found is in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "The judgings of 2025-11-26 with `no-suggested-answer@3`".

## The three scales

| Scale    | A value                                           | Which end is better                                   | Evaluators                        |
| -------- | ------------------------------------------------- | ----------------------------------------------------- | --------------------------------- |
| Verdict  | PASS or FAIL                                      | PASS                                                  | every evaluator but the two below |
| Category | one of a closed set the evaluator's version names | none: a category has no order                         | `question-opening@1`              |
| Number   | a count in its unit: questions, words             | none: only the SUT's prompt could say, and it doesn't | `question-load@1`                 |

NOT JUDGEABLE and NOT APPLICABLE are on no scale (J9 in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]). Each scale has them beside its values: a number is never 0 in their place, and neither is ever one of an evaluator's categories.

A category becomes a verdict only where the SUT's prompt says which category breaks a rule. `question-opening@1` sorts questions with no pass mark; `question-form@2` applies the prompt's rule "Ask the open question first" with the same code, as a verdict.

## Items

An evaluator gives its values once for the trace, or once for each item. An item is a part of the answer the evaluator reads one by one: a question, a change, or a row or context item named in the questions. An item is kept under its place in the answer ("question 5", "change SP1"), with the ids of the input it is about (`CTL2, K2, U1, U4`).

Analysis pairs the items of two repeats, or of two arms, by those ids, never by their place (J10): a question moves between answers, as the question about PS3 and USR1 is question 3 in one Sonnet answer and question 4 in the next. `question-form@2` and `no-suggested-answer@3` give a verdict for each item, and `question-opening@1` a category for each item.

## The evaluators that give each scale

All four read the answer of je-understanding, `understanding.json`; `question-form@2` reads the case's input too, and `no-suggested-answer@3` the input the phase was sent.

- **`question-load@1`, numbers** ([measures.py](../../../evaluation/evals/measures.py)): for the trace, `questions`, `words` (of all the questions) and `longest question` (in words). understanding@3.2 asks for "the fewest questions that cover this" and names no count or length, so the numbers describe an answer for a person to read beside the verdicts, and set no pass mark. NOT JUDGEABLE in place of each number when the answer can't be read; NOT APPLICABLE for `longest question` when there are no questions.
- **`question-opening@1`, a category for each question** ([measures.py](../../../evaluation/evals/measures.py)): `what`, `why`, `how`, `who`, `when`, `where`, `which`, `yes/no` or `other`. The question is split into clauses at commas, colons and semicolons, and the first clause that opens with a question word, or a preposition and one ("On what date"), gives that word; one that opens with an auxiliary verb (is, does, can and the others) gives `yes/no`; any other clause is read past. It reads words, and no meaning: "When the vouchers were matched, why ...?" is sorted `when`.
- **`question-form@2`, a verdict for each item** ([rules.py](../../../evaluation/evals/rules.py)): the three checks of `question-form@1`, each now with its items, and one more, `open question first`: the first question on a change isn't sorted `yes/no` by the rule of `question-opening@1`. A change with no question is NOT APPLICABLE on it. The new check fails the planted yes/no question with no model call, which before only an LLM judge found.
- **`no-suggested-answer@3`, an LLM judge's verdict for each question** ([no-suggested-answer/3.yaml](../../../artifacts/registry/evaluators/no-suggested-answer/3.yaml), with `asks: question`): the rule of `no-suggested-answer@2`, word for word, with a prompt that asks for one result for each question, PASS, or FAIL with a note. Code adds each question's `about`, so the answer must read as `understanding-update@4`; NOT JUDGEABLE, with no model call, when it doesn't.

Why an LLM judge is asked about each question: a result for the trace hides two things its notes show. An evaluator that fails every repeat of three answers can fail one question in every answer and another in one answer of three (`no-suggested-answer@2` on Sonnet's answers of `ap-understanding-haiku-compare@1`). And repeats that agree on FAIL can disagree on which questions fail (`premise-held@2` names questions 4 and 5, then 5, then 3, 4 and 5 on Haiku's first answer). `premise-held` and `one-matter` would be asked the same way in versions of their own.

A phase's seconds need no evaluator: `run.yaml` keeps how long each phase waited for its answer ([[docs/evaluation/run-model|the run model]]), and `analysis.py --tables` prints them under their own heading. They aren't observations yet, so no condition or comparison reads them.

## How an evaluator says its scale

An evaluator's version fixes what it gives (J1): its `Gives`, the scale, a category evaluator's categories, and a number evaluator's values with their units. It is a verdict unless the evaluator's code says otherwise, so every evaluator built before the scales is unchanged. The types are in [evaluators.py](../../../evaluation/evals/evaluators.py):

| Type | What it is |
|---|---|
| `Scale` | verdict, category or number |
| `Gives` | what an evaluator gives: its `scale`, and its `categories` or its `units`. It refuses a category that is a verdict word, and a number evaluator with no units |
| `NoValue` | NOT JUDGEABLE or NOT APPLICABLE, in place of a number or a category |
| `Item`, `CategoryItem` | a verdict, or a category, on one part of the answer, with the ids it is about (`about`) and a detail |
| `VerdictResult`, `CategoryResult`, `NumberResult` | one evaluator's result on one trace, on its scale; a verdict's has its `checks`, `items`, `note` and `repeats` |
| `EvaluatorResult` | one of the three, told apart by `scale`. A result written before the scales has no `scale` and reads as a verdict |

- **Building one:** `checked()` makes a verdict evaluator from its checks, `counted()` a number evaluator, and `sorted_into()` a category evaluator; each raises ValueError for a check, a value or a category its version doesn't name. An LLM judge's file says `asks: question` for one asked about each question; its scale is always a verdict.
- **Kept with the judging:** `judging.yaml` copies each evaluator's `Gives` under `gives` (J2), so analysis knows each scale before it reads a value. A judging written before has none, and each of its evaluators gives verdicts.
- **Checked when read back:** each result is on its evaluator's scale, with every number its version names and only its categories (J6, `misfits`).

## How results are combined

Only verdicts are combined, inside one evaluator, by the rule of `common()`: FAIL if any part fails, else NOT JUDGEABLE if any part is, else PASS, unless every part is NOT APPLICABLE.

- **A check with items** gives its items' result in common, and a deterministic evaluator its checks'.
- **An LLM judge asked about each question** gives each question the result every repeat gives it, else NOT JUDGEABLE, with no majority and no tie-break; its result is its questions' in common. This is stricter than asking about the trace: it gives NOT JUDGEABLE whenever the repeats fail different questions, so a judging of it may leave more conclusions undetermined, and it says which question it is unsure of.
- **A category or a number evaluator** has no result in common: nobody has said which category or which count is a pass. A case's and a run's result in a result file are made from the verdict evaluators only, and analysis reads neither.
- **Nothing is combined across scales,** and no score is made from several evaluators: a weight would say how many broken rules of one kind equal one of another, which nobody has decided.

## What analysis does with each scale

The levels of [[docs/evaluation/analysis-model|the analysis model]] are the same for each scale: observations, case summaries, measurements, comparisons, conditions and the conclusion. Each level has a rule for each scale, in [analysis.py](../../../evaluation/evals/analysis.py). An observation holds its `scale`, from `gives`; its `item`, the item's ids, or none for a value of the trace; and its `place`, for a person to read. A category evaluator's items also give, for each trace, how many items are in each category, and those counts are numbers.

| Level | Verdict | Category | Number |
|---|---|---|---|
| Case summary | the repeats that pass: all pass, all fail, mixed or incomplete | for each item, each repeat's category: the same, when every repeat gives one | each repeat's value, from the lowest, and their median |
| Measurement | the cases that are all pass, and those that are mixed | none for items, since an item belongs to one case | in the tables, the median of the cases' medians |
| Comparison, by `ranges@1` | improved, worsened, the same, within the spread or undetermined | for each item in both arms: the same, changed, within the spread or undetermined | higher or lower when every value of one arm is below every value of the other and every repeat has one; the same when every repeat gives one value; within the spread otherwise; undetermined when the ranges are apart and a repeat has no value, which could fall between them |
| Conditions | as for verdicts | refused (N5) | refused (N5) |

A category has no order, so it has no median, no mean and no better end ([[#^stevens-1946|Stevens 1946]]). A number is summed up by its median, since one long answer pulls a mean of three.

On every scale, a case summary is mixed when the repeats that have a value give two values; otherwise a missing value or NOT JUDGEABLE makes it incomplete, and a case NOT APPLICABLE in every repeat is left out (N3, N4). An answer that can't be read counts as a FAIL of every verdict that needs it; its numbers and categories stay NOT JUDGEABLE, since neither scale has a FAIL.

- **An item** is absent from a repeat whose answer gave items of the same check but not this one, and missing from a repeat that gave none, such as one that can't be read; a case summary counts the two apart. An item found in one arm only is undetermined in a comparison.
- **No rate over items yet.** The items of one answer come from one model call, so they aren't independent, and a rate over them needs its error clustered by case ([[#^miller-2024|Miller 2024]]). With one case, the case stays the unit (N6).
- **No condition on a number or a category yet.** Two batches of three Sonnet answers to the same sent input gave 162 to 191 words, then 145 to 153, so `ranges@1` counts the second as lower. Six values from one distribution fall into two ranges that don't overlap 1 time in 10, so a condition on a number waits for the smallest difference that counts, and where that is written. A condition on a category waits for a rule for an item found in one arm only.
- **The tables** of `analysis.py --tables` show, under each check, a row for each item that fails or is NOT JUDGEABLE in some repeat, a row for each number, and for a category evaluator a row for each category some trace counts, then each item whose category isn't the same everywhere.

### The charts

[charts.py](../../../evaluation/evals/charts.py) writes one HTML page for each kept analysis, `charts.html`, beside its `result.json`, from that file and the units in its judgings' `judging.yaml` (N1); `analysis.py` writes it when it keeps an analysis, and `task eval:charts -- <analysis>@<version>` writes it again. Each page links to `runs/charts.html`, an index of every kept analysis.

- **Verdicts:** a grid with a row for each evaluator, check and item the tables show, and a column for each repeat, grouped by arm, with each arm's case summary and the comparison at the end of the row.
- **Categories:** for each case, a bar for each repeat, split by category and grouped by arm, then the item rows with each repeat's category. `yes/no` has no color of its own, since in red beside `why` in orange it failed the palette's check.
- **Numbers:** a dot for each repeat, a line for each arm, a tick at the median when every repeat has a value, and NOT JUDGEABLE as a hollow mark at the end of the axis. Every value is shown, and no bar of a mean, which at three repeats hides the spread ([[#^weissgerber-2015|Weissgerber et al. 2015]]).

## Put aside

- **`coverage-rule@1`,** which would apply Stage 2's coverage rule to each change, failing a change given more coverage than its context items allow. All 30 changes of the ten answers that can be read keep the rule, and an evaluator with no observed failure costs effort and doesn't help improve the product ([[#^user-2025|the user 2025]]). It comes back when an answer breaks the rule.
- **Ordered places,** such as 1 to 5. A scale of an evaluator's own is a rubric nobody chose: people read its neighboring places differently ([[#^husain-2025|Husain and Shankar 2025]]), and LLM judges' ratings on it bunch together ([[#^dhinakaran-2025|Dhinakaran and Chavali 2025]]). Places come only where the SUT's prompt defines them, as coverage's `covered`, `partly_covered` and `not_covered`.
- **A category from an LLM judge, or an LLM judge that answers "can't tell".** Each changes the answer chosen for LLM judges: PASS, or FAIL with a note.
- **Reason codes inside one rule,** such as the two ways a question suggests the answer: it names one reading only, or it leads the client toward one. They come when building an evaluator needs them counted apart.
- **A number for each item,** such as each question's words, and the same evaluators for je-streams, which need evaluators of their own, since an evaluator names one system.

## Open

- **Whether `no-suggested-answer@3` takes the place of `no-suggested-answer@2`,** and whether a question's result needs every repeat to agree, as now, or most of them, and with how many repeats: it failed the planted question in 2 of 3.
- **The smallest difference that counts on a number,** and where it is written, before any condition reads a number.
- **Conditions on a category,** and what `unchanged` does with an item found in one arm only.

## References

- Dhinakaran, A. and Chavali, S. (2025). [Testing Binary vs Score Evals on the Latest Models](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/). Arize. ^dhinakaran-2025
- Husain, H. and Shankar, S. (2025). [Why do you recommend binary (pass/fail) evaluations instead of 1-5 ratings (Likert scales)?](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html). ^husain-2025
- Miller, E. (2024). [Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations](https://arxiv.org/abs/2411.00640). arXiv:2411.00640. ^miller-2024
- Stevens, S. S. (1946). [On the Theory of Scales of Measurement](https://www.jstor.org/stable/1671815). Science 103(2684), 677-680. ^stevens-1946
- The user (2025). Evaluation failure modes and workbench design. A note kept outside the repository. ^user-2025
- Weissgerber, T. L., Milic, N. M., Winham, S. J. and Garovic, V. D. (2015). [Beyond Bar and Line Graphs: Time for a New Data Presentation Paradigm](https://pubmed.ncbi.nlm.nih.gov/25901488/). PLOS Biology 13(4). ^weissgerber-2015
