# Analysis: how it works

## What this page is

How the results of an experiment's judgings are summed up, compared and concluded, as built in [analysis.py](../../evaluation/evals/analysis.py). It is the short page. Why it is built this way, what was tried and what is open are in [[docs/evaluation/analysis-model|the analysis model]].

An experiment has five stages: Design, Execution, Judging, Analysis and Finding ([[docs/evaluation/experiment-model|the experiment model]], "The stages of an experiment"). In Execution a run leaves a record, and in Judging a judging leaves one result file for each run. Analysis reads those result files, sums them up and, from the conditions of an analysis manifest, reaches the conclusion. It calls no model and starts no run. The finding, after it, is a page a person writes from the tables ("The finding", below).

## The levels

Every result is summed up in the same order: first the repeats of a case, then the cases of an arm, then two arms side by side.

```text
observations     one evaluator's result on one case of one run, or one check's
   │ collapse the repeats
case summaries   for one arm, case and evaluator: "2 of 3 pass"
   │ collapse the cases
measurements     for one arm and evaluator: "2 of 3 cases all pass, 1 mixed"
   │ set an arm beside the baseline, case by case
comparisons      for each case: improved, worsened, the same, within the spread
   │ apply what the manifest expects
conditions       met, opposite, neither, undetermined
   │ apply the rule
conclusion       supported, contradicted, inconclusive, undetermined
```

Three rules hold at every level:

- **The case is the unit.** Three repeats of one case are three looks at one case, never three cases.
- **An evaluator's own result and each of its checks are read apart.** A check shows which rule changed. An evaluator's own result shows an answer that fails somewhere every time.
- **An answer that can't be read is a FAIL.** Any other NOT JUDGEABLE, such as an LLM judge whose answers disagree, is a missing value.

## A case summary

| Case summary | When |
|---|---|
| all pass | every repeat is a PASS |
| all fail | every repeat is a FAIL |
| mixed | at least one PASS and one FAIL |
| incomplete | a repeat is missing or NOT JUDGEABLE, and the others agree |
| not applicable | every repeat is NOT APPLICABLE; the case is left out |

These are the summaries of verdicts. An evaluator that gives numbers or categories, or a result for each question, has its own summaries, and no condition reads it yet: its rows show each repeat's values and their median, or each repeat's category ([[docs/evaluation/evaluators/scales|scales]], "What analysis does with each scale").

## A comparison

One rule, `ranges@1`, says what became of a case between the baseline and another arm:

| Baseline | Other arm | The case |
|---|---|---|
| all fail | all pass | improved |
| all pass | all fail | worsened |
| all pass | all pass | the same |
| all fail | all fail | the same |
| mixed, in either arm | | within the spread |
| incomplete, in either arm | | undetermined |

So a change counts only when every repeat of each arm agrees and the two arms differ.

## Conditions and the conclusion

A condition says what the experiment's question expects of one evaluator or check:

| `expect` | It reads | Met | Opposite |
|---|---|---|---|
| `improved` | the comparison with the baseline | at least one case improved, and none worsened | at least one case worsened, and none improved |
| `not worsened` | the comparison with the baseline | no case worsened, and none is within the spread | at least one case worsened |
| `unchanged` | the comparison with the baseline | every case is the same | at least one case improved or worsened |
| `stable` | one arm | no case is mixed | at least one case is mixed |
| `all pass` | one arm | every case is all pass | at least one case is all fail |

A condition that is not met and not opposite is neither. It is undetermined when a case it reads is incomplete. `reads: others` reads every evaluator and every check that no other condition names.

The conclusion is the first line that applies:

1. **Undetermined,** if any condition is undetermined.
2. **Contradicted,** if any condition is opposite.
3. **Supported,** if every condition is met.
4. **Inconclusive,** otherwise.

## What each purpose gets

An experiment is run for one of the purposes of [[docs/evaluation/experiment-model|the experiment model]], "Why we run". The analysis gives two kinds of result, and the purpose decides which:

- **A description:** the tables. The experiment expects nothing, so it has no conditions and no conclusion. The tables are printed, or kept with their charts by an analysis manifest that has no conditions.
- **A tested expectation:** an analysis manifest, written before the runs, whose conditions give a conclusion.

| Purpose | What its result is | What the analysis gives | Conditions |
|---|---|---|---|
| Observe | what the system does on these cases, and where it goes wrong | the tables | none |
| Repeat, with a live model | the spread: which evaluators and checks are all pass, mixed or all fail | the tables | none |
| Repeat, with a scripted model | the runner sends and keeps the same in every run | the tables: every case summary is all pass. No evaluator compares the messages sent. | none |
| Try an evaluator | whether an evaluator gives the results it should | nothing from `analysis.py`. After the judging, [alignment.py](../../evaluation/evals/alignment.py), beside it in `evaluation/`, reads the kept judging and a file of a person's results, `evaluation/person-results/<name>/<version>.yaml`, and prints each evaluator's TPR and TNR ([[docs/evaluation/evaluators/evaluators\|evaluators]], "How an evaluator can be wrong"): of the traces the person passes, the share the evaluator passes too, and of those the person fails, the share it fails too. It keeps nothing. | none |
| Compare | whether the change helped, or whether a guess about a cause is right | the comparison with the baseline, and a conclusion | `improved` on the evaluator or check the change is aimed at, `not worsened` on `others` |
| Compare, asking whether anything that worked broke | whether the other arm keeps what the baseline keeps | the comparison with the baseline, and a conclusion | `not worsened` on `others` |
| Sweep | which value is best | a comparison of each arm with the baseline, and one conclusion over all the conditions. It doesn't rank the arms, and nothing has tried it. | as Compare, one condition for each arm |
| Check | nothing changed | the comparison with the baseline, and a conclusion | `unchanged` on `others` |
| Widen | whether the system works on cases it was not tuned on | each arm's measurements, in the tables. Not built: no case is in both arms, so nothing is compared. | none yet |

Three things to read with the table:

- **A condition on one arm, `stable` or `all pass`, is for an experiment that expects it,** such as a baseline that must be steady on a check before a comparison reads that check. The two analyses of `ap-understanding-sonnet-repeat@1` were made to try these two words. The result of that experiment is its spread, in the tables.
- **"Supported" on `not worsened` or `unchanged` means no change was seen that the experiment could have shown.** At 3 repeats that is only a case that passes every time in one arm and fails every time in the other. It doesn't show that the two arms are the same.
- **Whatever the purpose, the result in words is the finding** ("The finding", below).

## The files and the commands

The tables need no file. From `evaluation/evals/`:

```text
task eval:tables -- ap-understanding-sonnet-repeat@1
```

It prints, for each completed judging of the experiment, each case's summaries and the measurements over the cases, and writes nothing.

A conclusion needs an analysis manifest, `evaluation/analyses/<name>/<version>.yaml`, written before the experiment runs. [The one of the Haiku comparison](../../evaluation/analyses/ap-understanding-haiku-compare-rules-kept/2.yaml), without its comments:

```yaml
kind: analysis
id: ap-understanding-haiku-compare-rules-kept
version: "2"
experiment: ap-understanding-haiku-compare@1
judgings:
  - ap-understanding-haiku-compare-checks@1
  - ap-understanding-haiku-compare-rules@1
baseline: baseline          # the arm every other arm is compared with
rule: ranges@1              # how a change is counted
exploratory: true           # written after the results were read
conditions:
  - reads: others           # or an evaluator, golden@1, or a check, numbers@1/as written
    expect: not worsened
```

```text
task eval:analyse -- ap-understanding-haiku-compare-rules-kept@2
```

It prints the conclusion, each condition's result and the tables (with a manifest that has no conditions, "no conclusion" and the tables), and keeps `result.json` and `analysis.yaml` in `runs/<experiment>@<version>/analyses/<analysis>@<version>/`, then writes its charts there, `charts.html`, from `result.json` (`charts.py`; [[docs/evaluation/evaluators/scales|scales]], "The charts"). Each page links to an index of every kept analysis's page, by experiment, `runs/charts.html`, written again with each page. The page can be written again with `task eval:charts -- <analysis>@<version>`, such as after `charts.py` changes; an analysis kept before `evals@0.11.0` is in a layout it can't read. One version of a manifest is analysed once. An analysis's name is the experiment's name, then a word for what it asks, and it is never the name of a judging.

## The finding

The conclusion is one word, and an experiment that expects nothing has none. The experiment's result is its finding, the last stage of an experiment: a page in `docs/findings/`, written by a person from the tables, which says what the results support, what they don't, and how far the evaluators can be trusted. The first is [[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]].

## What to expect at today's size

The test sets have one to three cases, and each arm three repeats. A check that is mixed in either arm makes its comparison "within the spread", so most comparisons end "inconclusive". That is the honest answer at this size. More cases will say more than more ways of counting.
