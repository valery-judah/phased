# Finding: ap-understanding-haiku-compare@1

## What this page is

The finding of one experiment, in words: what its results support, what they don't, and how far the evaluators can be trusted. It is kept in Git, since `runs/` is not. Written by hand on 2025-11-25 from the result files, before the analysis code was changed; the LLM judges' results on Haiku's third answer, and the section "After the analysis changed", were added the same night. Its fields are those of the minimum judgment record in the evaluation framework's page on judgment and findings ([Judgment and findings](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/)), with four added: when the conditions were written, the judgings not read, what the design could and couldn't have shown, and the status of each evaluator and reference.

The experiment is [1.yaml](../../evaluation/experiments/ap-understanding-haiku-compare/1.yaml). How its results are summed up is in [[docs/evaluation/analysis|analysis: how it works]].

## The finding

On this one case, je-understanding@3.3 gives worse answers on Haiku 5.5 than on Sonnet 5.5.

- **Every Haiku run fails the checks against the answer key and the golden answer, and every Sonnet run passes them all.** Haiku fails a different check each time: `stage 3: ask` in run 1, `stage 2: coverage` in run 2, and in run 3 an answer that doesn't match the output schema.
- **One Haiku answer in three can't be read by code.** It writes the key `" not_assessed"`, with a space before the name.
- **On the rules of the prompt, both models fail some check in every run.** Haiku fails `names its rows` in both answers that can be read, and Sonnet in one of three.
- **On the three LLM judges the two arms don't differ in a way that can be counted.** Sonnet fails `no-suggested-answer@2` in all three runs, and Haiku passes it once and fails it twice. Both fail `premise-held@2` wherever it gave a result, and both pass `one-matter@2` every time.

It supports: not replacing Sonnet 5.5 with Haiku 5.5 under this prompt as it is. It doesn't support any rate, such as "Haiku fails the schema one time in three": that is one answer of three, on one case.

## The record

| Field | What it holds |
|---|---|
| Decision or uncertainty | No decision waits on it. The experiment was made to try the comparison of two arms on answers a model gives. The uncertainty it reads: whether je-understanding@3.3, written and tuned on Sonnet 5.5, gives answers as good on Haiku 5.5. |
| Assumption examined, and the consequence if false | That the prompt holds on a smaller model. If it doesn't, a smaller model needs changes to the prompt, or checks in the engine that reject an answer, before it can replace Sonnet. |
| Evaluation basis | The rules of the prompt `understanding@3.2`, and the planning answer key and the golden answer of the case. |
| Criteria and scope | The 33 checks of six deterministic evaluators, and three LLM judges, on the one phase, `understanding`. |
| Cases | One: `ap-fictitious-vendor-fy25@10`, the test set `ap-understanding@3.2`. |
| System and evaluation versions | `je-understanding@3.3`, `phased@0.18.0`, `runner@0.6.1`. The arms: `sonnet-5.5-claude-code@2` and `haiku-5.5-claude-code@3`, both at effort medium, through Claude Code, which has no temperature. Judged by `understanding-checks@1`, `understanding-rules@1` and `understanding-meaning@3`, with `evals@0.11.0`. |
| Repeats | 3 runs of each arm, the arms taking turns. |
| When the conditions were written | Both analysis manifests were written on 2025-11-25, before the experiment ran. Each has one condition: every check and LLM judge is expected to be `not worsened`, counted by `ranges@1`. Nothing but the files' times shows when: none of them was in Git yet. |
| The rule's answer | `ap-understanding-haiku-compare-rules-kept@1`, with `evals@0.11.0`: undetermined. The answer that can't be read made 32 of the 33 checks NOT JUDGEABLE in that run. `ap-understanding-haiku-compare-meaning-kept@1`, with `evals@0.12.0`: undetermined, since one LLM judge's three answers disagree on Sonnet 1. |
| Decision rule, decision taken and owner | None. |

## The results, run by run

Each cell is an evaluator's result on one run. A FAIL names the checks that failed.

| Evaluator | Sonnet 1 | Sonnet 2 | Sonnet 3 | Haiku 1 | Haiku 2 | Haiku 3 |
|---|---|---|---|---|---|---|
| `understanding@1` | PASS | PASS | PASS | PASS | PASS | FAIL: `format` |
| `golden@1` | PASS | PASS | PASS | FAIL: `stage 3: ask` | FAIL: `stage 2: coverage` | NOT JUDGEABLE |
| `numbers@1` | PASS | FAIL: `cited values`, `as written` | FAIL: `cited values` | PASS | PASS | NOT JUDGEABLE |
| `question-form@1` | FAIL: `names its rows` | PASS | PASS | FAIL: `names its rows` | FAIL: `names its rows` | NOT JUDGEABLE |
| `wording@1` | PASS | PASS | PASS | PASS | FAIL: `stream notes without amounts` | NOT JUDGEABLE |
| `requests@1` | PASS | PASS | PASS | PASS | PASS | NOT JUDGEABLE |
| `no-suggested-answer@2` | FAIL | FAIL | FAIL | PASS | FAIL | FAIL |
| `premise-held@2` | NOT JUDGEABLE: PASS, PASS, FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| `one-matter@2` | PASS | PASS | PASS | PASS | PASS | PASS |

The time each run took, in seconds: Sonnet 42, 45 and 42; Haiku 58, 55 and 14. The answer that can't be read is the one written in 14 seconds. The LLM judges read that answer as they read the others: it is JSON, and they don't check it against the schema.

## Failures, one by one

- **Haiku 3, `format`:** the answer is JSON, and its last key is `" not_assessed"`. The schema `understanding-update@4` requires `not_assessed` and allows no other key.
- **Haiku 1, `stage 3: ask`:** the question on K2, CTL2, U1 and U4 is addressed to the process owner, and the golden answer addresses it to management.
- **Haiku 2, `stage 2: coverage`:** SP6 is `not_covered`, and the golden answer has `partly_covered`.
- **Haiku 1 and 2, and Sonnet 1, `names its rows`:** a question names a row of `source_users` without any of its cells.
- **Sonnet 2, `cited values`:** question 4 gives 125591 and 2044700, which are in none of the rows it names.
- **Sonnet 3, `cited values`:** two changes give 100000, the threshold, without the word "threshold". The evaluator allows the threshold only where the text names it, so this failure is the evaluator's rule, and the answer may be right.

## How far the baseline holds

The Sonnet arm is the same system, model config and case as the three runs of `ap-understanding-sonnet-repeat@1`, made that afternoon. Over the six Sonnet answers:

| Check | That afternoon | This experiment | Of six |
|---|---|---|---|
| `cited values` | 3 of 3 | 1 of 3 | 4 of 6 |
| `as written` | 2 of 3 | 2 of 3 | 4 of 6 |
| `names its rows` | 2 of 3 | 2 of 3 | 4 of 6 |
| the 23 checks against the key and the golden answer | 3 of 3 each | 3 of 3 each | 6 of 6 each |

So three runs didn't fix the baseline on `cited values`. On the 23 checks Sonnet passes every time, no arm can improve.

## What the evaluators and their references are

| Evaluator | What it is | How it was checked | Its reference |
|---|---|---|---|
| `understanding@1` | code, 9 checks | by tests | the case's `bundle.json` and `answer_key.json`; no file says a person reviewed the key |
| `golden@1` | code, 14 checks | by tests | the golden answer, whose `reviewed_by` is null: not reviewed |
| `numbers@1`, `question-form@1`, `wording@1`, `requests@1` | code, 10 checks, written from three Sonnet answers | by tests, and on one record with planted faults | `bundle.json` |
| `no-suggested-answer@2`, `premise-held@2`, `one-matter@2` | Sonnet 5.5, asked 3 times about each trace | their first versions, on one record with three planted faults; never against a person's results | none |

Limits that bear on the finding:

- **The golden answer is not reviewed,** so each of Haiku's two failures against it may be a fault of the golden answer.
- **`cited values` fails a right use of the threshold,** as in Sonnet 3.
- **The LLM judges are Sonnet judging Sonnet and Haiku.** They fail a question the prompt itself asks for, which is why Sonnet fails `no-suggested-answer@2` every time.
- **An LLM judge's three answers on one trace can disagree,** as `premise-held@2` did on Sonnet 1.

## What the design could and couldn't have shown

- **It could show:** a check that Sonnet passes in all three runs and Haiku fails in all three. By `ranges@1` nothing else counts as worsened.
- **It couldn't show a drop from 3 of 3 to 2 of 3,** which is within the spread.
- **It couldn't show a failure that moves.** Haiku fails `golden@1` in every run it can be judged in, on a different check each time, so no single check worsened. The analysis read checks only.
- **It couldn't show an improvement** on the 23 checks Sonnet always passes.
- **It says nothing beyond one case.**

## Judgings not read

`ap-understanding-haiku-compare-rules-kept@1` read the judgings by `understanding-checks@1` and `understanding-rules@1`. The judging by `understanding-meaning@3` has an analysis of its own, `ap-understanding-haiku-compare-meaning-kept@1`. Between them the three judgings of the experiment are read, and no analysis reads all three.

## Remaining uncertainty

- Whether Haiku's unreadable answer is one in three or rarer: one case, three runs.
- Whether the golden answer is right where Haiku differs from it.
- How wide Sonnet's spread is on the three rule checks: 4 of 6 so far.

## After the analysis changed

The first analysis said "undetermined" where the results above show a worsening. Three changes to the analysis followed the same night, in `evals@0.12.0` ([[docs/evaluation/analysis-model|the analysis model]], "The first comparison of two models"): an answer that can't be read is counted as a FAIL, a condition on `others` reads each evaluator's own result beside its checks, and `not worsened` gives neither when a case is within the spread.

The same condition, made again as `ap-understanding-haiku-compare-rules-kept@2`, gives:

```text
ap-understanding-haiku-compare-rules-kept@2: contradicted, exploratory
  others  haiku  not worsened  opposite  39 judges and checks, 39 not met
      opposite  golden@1: 1 case: 1 worsened
      neither  38 of them, each with a case within the spread or mixed: see the tables
```

It is exploratory: the manifest and the code were both changed after these results were read, to give the answer a person reads from them. So it shows that the changed rule agrees with this finding, and it is no test of the rule. The next comparison, with its conditions written before its runs, will be.
