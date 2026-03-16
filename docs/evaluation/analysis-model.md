# The analysis model

## What this page is

The design record of the analysis stage of an experiment, which ends in the conclusion: what was decided and why, what the first experiments showed, what is proposed and not built, and what is open. How analysis works today is on a shorter page, [[docs/evaluation/analysis|analysis: how it works]]. Read that one first.

Written on 2025-11-25, and built the same day in [analysis.py](../../evaluation/evals/analysis.py), from `evals@0.9.0` to `evals@0.12.0`: the tables, an analysis manifest with conditions and a conclusion, and the comparison of each arm with a baseline. The page was shortened the same night, when it was agreed to keep the analysis simple. Since then it has grown only where an experiment asked for something it didn't have: the scales and items in `evals@0.13.0`, and the trial of an evaluator against a person's results in `evals@0.14.0`.

The page fills three items other pages left open: "the steps that read more than one trace" and "the rule that decides the conclusion" in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], and "which arm the analysis compares with" in [[docs/evaluation/experiment-model|the experiment model]].

## Decisions, and why

- **The levels are fixed, and each is a type.** Analysis is the order in which the keys of a result are collapsed: the repeats, then the cases, then the arms. The order is the same for every experiment, so the graph of calculations is a few types and the functions between them, in Python. Each value keeps the values it was made from, so a count leads back to the run ids it counts.
- **The case is the unit.** The repeats of a case are collapsed before the cases are summed, and two arms are compared case by case, on the same cases.
- **An evaluator's result and each check are read; a run's result in common is not.** That result mixes every evaluator of a set, so it can't say which rule changed.
- **An analysis has a manifest of its own,** as a judging has. A second analysis of the same results needs no new experiment, run or judging. The manifest names the baseline, which the experiment file doesn't.
- **The conditions are written before the runs,** so they can't be fitted to the results. A manifest written after the results were read says `exploratory: true`.
- **A manifest holds no number of its own.** The numbers are in the rule and in each word's definition, in code with a version. A number in a manifest is one more thing that can be fitted to the results.
- **Counts, and no p-value.** The test sets have 1 to 3 cases and each arm 3 repeats. At that size a count says all there is to say: "2 of 3", never "67%". The pass rate is shown only from 20 cases on.
- **The first rule is `ranges@1`:** a case changed when the ranges of the two arms' repeats don't overlap. One rule would serve other scales too. It is the rule of [[docs/evaluation/experiment-model|the experiment model]], "How the repeats are compared".
- **Each condition names one evaluator or check.** Nothing adds several evaluators into one score: a sum needs weights nobody has decided.
- **Undetermined comes before contradicted** in the conclusion's rule, so a missing result stops every answer.
- **The word is "condition".** An evaluation criterion is already the rule an evaluator applies to a trace ([[docs/evaluation/evaluation-concepts|the evaluation concepts]]).
- **A condition's field is `reads`.** It was first `on`, which YAML reads as the boolean true.
- **An analysis isn't named as a judging is.** A ref names one file, and `node vscode-refs/check.js` lists a ref that names two.

Three more were decided after the first comparison of two models, below, and built in `evals@0.12.0`:

- **An answer that can't be read is a FAIL** of every evaluator and check of that trace. The fault is the SUT's, and the answer kept no rule it couldn't be read for.
- **A case within the spread gives neither** for `not worsened` and `unchanged`. It may have worsened by less than the rule can count, such as from 3 of 3 to 2 of 3. Until then `not worsened` was met by default.
- **`others` reads each evaluator's own result beside its checks.** An arm can fail somewhere in every repeat, on a different check each time, and then no check worsened.

One was decided for the planned comparison of a prompt with neutral asks: the two LLM judges it is about are read as `all pass` on the candidate alone, since Sonnet's baseline is mixed or all fail on them, and every other evaluator and check as `not worsened`. The conclusion then says the new prompt keeps the two rules in every repeat. It doesn't say the new prompt is better than the old one.

## What a conclusion depends on

A conclusion is reached through a chain of choices, and some of them change the answer. Reasoned on 2025-11-25; the chances are worked out from the rule, by hand, and none is measured.

| The choice | Where it is made | What changing it can do |
|---|---|---|
| Which conditions are listed | the manifest | Every condition must be met, so adding one can only take "supported" away, and leaving one out can only give it. |
| What a condition reads: an evaluator, or one check | the manifest, `reads` | An evaluator's result can hide a change in one check, and a check can hide a failure that moves. |
| The rule that counts a change | the manifest, `rule` | A looser rule, such as 2 of 3 against 0 of 3, gives fewer inconclusive answers and more supported and contradicted ones, some of them by chance. |
| How many repeats | the experiment file | Under `ranges@1` a range only widens with more repeats, so more repeats can take "supported" or "contradicted" away and can't give either. |
| The cases | the test set | Each added case is one more chance for a case to improve and one more for a case to worsen. |
| Which arm is the baseline | the manifest, `baseline` | It swaps improved and worsened. |
| The evaluators, their versions, and an LLM judge's model | the evaluator set | Anything. An evaluator that reads the same answer differently from one trace to the next makes a case mixed, and the analysis can't tell that from the SUT's own spread. |
| What a missing or NOT JUDGEABLE repeat does | the rule | It makes the case undetermined. Counting the repeats that are left would give an answer where there is none. |

What `ranges@1` does with three repeats, for one case and one evaluator. The case counts as improved when all three repeats of the baseline fail and all three of the other arm pass:

| What is true | Chance the case counts as improved |
|---|---|
| No difference, and each repeat passes half the time | 1 in 64 |
| The baseline always fails, the other arm always passes | certain |
| The baseline always fails, the other arm passes 9 times in 10 | 73 in 100 |
| The baseline passes 1 time in 3, the other arm always passes | 30 in 100 |
| The same, with 5 repeats in each arm | 13 in 100 |

So the rule rarely counts a change that isn't there, and often misses one that is. More repeats make it miss more. A mixed case can't be settled by more repeats under this rule: it needs a rule over counts, such as 1 of 10 against 9 of 10, with its margin written before the runs. So the rule and the number of repeats are chosen together, and the spread of the baseline is worth reading before the conditions are written.

## What the first experiments showed

Four analyses are kept in `runs/`, of three experiments, all on 2025-11-25.

| Experiment | Analysis | Conclusion | What it showed |
|---|---|---|---|
| `ap-understanding-sonnet-repeat@1`: Sonnet 5.5, 3 repeats, 1 arm | `ap-understanding-sonnet-repeat-golden@2`: `golden@1` is `all pass` | supported, exploratory | Version 1 expected `stable`, which three runs that all fail would meet too, so version 2 asks what the question asks. The rules judging of the same records has two mixed checks, `as written` and `names its rows`, each 2 of 3. |
| `ap-understanding-scripted-compare@1`: two scripted answers, 3 repeats each | `ap-understanding-scripted-compare-as-written@1`: `as written` `improved`, the others `not worsened` | supported | The first manifest written before its runs. A scripted answer never varies, so nothing is within the spread. It is the smoke check of a comparison in [[docs/runbooks/runbook\|the runbook]]. |
| `ap-understanding-haiku-compare@1`: Haiku 5.5 beside Sonnet 5.5, 3 repeats each | `ap-understanding-haiku-compare-rules-kept@1` and `@2`; `ap-understanding-haiku-compare-meaning-kept@1` | undetermined; contradicted, exploratory; undetermined | below |

### The first comparison of two models

Both analysis manifests of `ap-understanding-haiku-compare@1` were written before it ran, each with one condition: the others are `not worsened`. Its finding, in words, with every result, is [[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]].

- **The first conclusion was "undetermined", where the answers were worse.** One Haiku answer wrote the key `" not_assessed"`, with a space, so it didn't match its schema. `format` failed, and the 32 other checks of that repeat were NOT JUDGEABLE, which the analysis read as missing.
- **Counting those as FAIL alone would have given "supported".** Most checks would be 2 of 3 on Haiku against 3 of 3 on Sonnet: within the spread, which `not worsened` then counted as met.
- **No single check worsened.** Haiku failed the checks against the key and the golden answer in every run, on a different check each time.
- **Sonnet's spread is wider than its first three runs showed.** `cited values` passed 3 of 3 that afternoon and 1 of 3 that night. One of the two new failures is the evaluator's own rule.
- **An LLM judge whose three answers disagree made the second conclusion undetermined.** `premise-held@2` answered PASS, PASS and FAIL about one Sonnet answer.

The first three led to the three decisions of `evals@0.12.0`, above. Made again with them, the same condition gives "contradicted": `golden@1`'s own result is all fail on Haiku and all pass on Sonnet. That analysis is exploratory, since the manifest and the code were changed after the results were read. So it shows the changed rule agrees with the finding, and it is no test of the rule.

What the changes cost: one check that is mixed in either arm makes a condition on `others` neither, so the conclusion can't be "supported". Sonnet is mixed on three rule checks, in 4 of 6 answers each. So the comparison the backlog plans will be inconclusive at best while it reads those checks through `others`, with `ranges@1` at 3 repeats.

## Proposed, and not built

Each waits until an experiment needs it. None is agreed in detail.

- **Conditions on numbers and categories, and ordered places:** "Scales", below.
- **A rule over counts,** for arms with more than 3 repeats: a table of counts fixed before the runs, such as 5 against 1 or fewer at 5 repeats. A missing or NOT JUDGEABLE repeat would be filled the way that works against the change, so one LLM judge that can't settle wouldn't stop the answer.
- **The conclusion under each other choice.** An analysis costs nothing to make again, so beside the conclusion it could print the conclusion with each condition left out in turn, with each repeat left out in turn, and under each other rule. Where a row differs, the conclusion depends on that choice.
- **Making an analysis again to check it:** `analysis.py --again <analysis>` would compute it in memory and list every difference from what is kept.
- **More in `result.json`:** the completed judgings an analysis didn't read, and for each evaluator whether it is code, an LLM judge tried only on planted faults, or checked by a person.
- **Other pairings.** The purposes of [[docs/evaluation/experiment-model|the experiment model]], "Why we run", pair different things. What each purpose gets from what is built is in [[docs/evaluation/analysis|analysis: how it works]], "What each purpose gets":

| Purpose | What is set beside what | Built |
|---|---|---|
| Observe | nothing: a table for a person to read | yes, the tables |
| Repeat | the repeats of one arm | yes: the tables, and `stable` and `all pass` for an experiment that expects one |
| Compare, Sweep, Check | each arm with the baseline, case by case | yes, and tried with one arm beside the baseline; several arms each get a comparison, which nothing has tried |
| Widen | groups of cases, with no case in two groups | no |
| Try an evaluator | an evaluator's results with the results it should give, trace by trace | yes, beside `analysis.py`: [alignment.py](../../evaluation/evals/alignment.py) reads a kept judging and a file of a person's results, `evaluation/person-results/<name>/<version>.yaml`, and prints each evaluator's TPR and TNR, the shares of the person's PASSes and of the person's FAILs it agrees with; it keeps nothing |
| The agreement between two evaluators | two evaluators' results on the same traces | no |

## Scales

Since `evals@0.13.0` an evaluator gives its values on one of three scales, which its judging's `judging.yaml` says (`gives`), once for the trace or once for each item, a part of the answer kept with the input's ids it is about. The evaluators and the rule of each level for each scale are in [[docs/evaluation/evaluators/scales|scales]].

| Scale | A value | Case summary | Over the cases |
|---|---|---|---|
| PASS and FAIL | PASS or FAIL | how many repeats pass | how many cases are all pass, all fail or mixed; the pass rate from 20 cases on |
| Category | one of a closed set, with no order | each repeat's category: the same, or mixed | how many of a trace's items are in each category, as numbers |
| Number | a count or a measure with its unit: questions, words, seconds | each repeat's value from the lowest, and their median | the median of the cases' medians, in the tables |
| Ordered places, such as 1 to 5 | not built: places come only where the SUT's prompt defines them | | |

- **No mean,** of ordered places or of three numbers: one long answer pulls a mean of three.
- **A number and a category have no better end** until the SUT's prompt gives one, so `ranges@1` says higher, lower or changed where a verdict improves or worsens.
- **NOT JUDGEABLE and NOT APPLICABLE are on no scale,** and in no median.
- **A condition on a number or a category is refused** before anything is computed (N5), until a person sets the smallest difference that counts.

The seconds each phase took, which `run.yaml` keeps, are shown in `--tables`, with no evaluator.

## The order to build

1. **The tables.** Built.
2. **The analysis manifest, for one arm,** with a conclusion. Built.
3. **Comparisons.** Built, and tried on a scripted experiment and on Haiku 5.5 beside Sonnet 5.5.
4. **Other scales:** numbers and categories, and items, built in `evals@0.13.0` ([[docs/evaluation/evaluators/scales|scales]]). Not built: conditions on them, and ordered places.
5. **Try an evaluator:** a file of the results an evaluator should give, and the pairing of an evaluator's results with it. Built in `evals@0.14.0`: `evaluation/person-results/<name>/<version>.yaml` and `alignment.py`.
6. **A second rule,** over counts, once a comparison has more than 3 repeats or a test set about 20 cases.

The rest of step 4, and step 6, wait for an experiment that needs them.

## Guarantees

As in [[docs/evaluation/experiment-guarantees|the experiment guarantees]], a promise is a guarantee only once code enforces it. They are numbered N, beside the E of the experiment guarantees and the J of judging ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]).

| | Promise | Today |
|---|---|---|
| N1 | Analysis reads records and result files only. It calls no model, starts no run, and writes only to its own folder, `runs/<experiment>@<version>/analyses/<analysis>@<version>/`, and to the index of every kept analysis's charts, `runs/charts.html`, which `charts.py` writes again with each page. | kept by the command |
| N2 | The same files give the same output. | true, since the code uses no chance; nothing checks it |
| N3 | A repeat, case or evaluator with no result is counted as missing and makes what depends on it undetermined. Nothing is left out silently. | kept: an arm with no result still gets its summaries |
| N4 | Every count says out of how many, and how many were NOT JUDGEABLE or NOT APPLICABLE. | kept by what a case summary and a measurement show |
| N5 | A summary or a condition that doesn't fit its scale is refused before anything is computed. | kept since `evals@0.13.0`: a condition on an evaluator that gives numbers or categories is refused (`plan`) |
| N6 | The repeats of a case are collapsed before the cases are summed. | kept by the types: a measurement is made from case summaries |
| N7 | Two arms are compared on the same cases, by the same evaluator in the same version. | kept: one judging applies one evaluator set to every record |
| N8 | Every number can be followed back: a condition to its comparison, to the case summaries, to the run ids. | kept by the types, and in `result.json` |
| N9 | The conditions and the rule are written before the runs, or the analysis says it is exploratory. | a convention: nothing records when a manifest was written |

## What was put aside

- **A graph of calculations written in a file,** each node with its inputs and its operation, run by an engine. The levels are fixed, so a manifest only has to say what is read and what is expected. A step the levels don't have is added as a function first.
- **The conditions in the experiment file.** A second analysis of the same results would then need a new version of the experiment, and one version of an experiment runs once.
- **One score from several evaluators.** It needs weights nobody has decided, and a change in the score doesn't say which rule changed.
- **A pass rate over every trace of an arm,** such as "8 of 9 traces pass" for 3 cases with 3 repeats. It counts the repeats of one case as if they were cases.
- **A p-value or an interval at today's size.**
- **An LLM judge's own repeats, read here.** They are settled inside the evaluator's result.
- **A word for "keeps what the baseline keeps".** `others` reading each evaluator's own result gave the answer it was wanted for.

## Open

Before the next comparison:

- **A mixed baseline makes every `not worsened` on `others` neither.** The ways out: more repeats with a rule over counts, the mixed checks named in conditions of their own, or the answer accepted as inconclusive.
- **One LLM judge whose answers disagree makes the conclusion undetermined.** A rule over counts would tolerate one.

Later:

- **Several arms beside the baseline,** as in a Sweep: whether the conclusion is one for each arm or one for the experiment.
- **Widen:** groups of cases can't be compared case by case, and no rule says when two measurements differ.
- **An evaluator's own variation from trace to trace** shows as a mixed case, as the SUT's spread does. Telling them apart is part of building an evaluator.
- **A preference between two answers:** an evaluator of a pair of traces ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Steps that read more than one trace").
- **A review of a golden answer** is a field in a file of the case's version, which never changes. It would need a file of its own that names the ref, the reviewer and the date.
- **Records listed one by one:** an analysis of a judging in `runs/judgings/` has no arms and no repeats.
