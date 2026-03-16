# WS001. Numbers written by code in the understanding system: suggestion

A suggestion from Claude, made on 2025-11-24 after the runs of `je-understanding@1.0`: in the text it writes, the model names a cell of the views, and code writes the number in its place. **The suggestion isn't built.** No prompt, schema, engine step or evaluator uses cells, and `je-understanding@3.3` has the model type every number. Two other changes were built since, and cover part of what it was for: the cited value check, `numbers@1`: `cited values`, and the rule to copy each number as its cell writes it, with its check `as written` (section 2).

The three number checks, loosest first, are those of `AGENTS.md`: the input check (the number is somewhere in the input), the cited value check (it equals a cell of what it names), and numbers written by code (the model writes only the source). The words are those of [[docs/domain/domain-concepts|the domain concepts]] and [[docs/evaluation/evaluation-concepts|the evaluation concepts]]. Rewritten on 2025-11-26 in the names of version 10 of the simulated case.

## 1. What the runs showed

The Sonnet answers that code could read matched the answer key on the streams, and on the coverage values everywhere but on versions 4 and 5 of the case, where the prompt and the key read coverage two ways until `je-understanding@2.1`. Most other failures were in the numbers. The runs and their run manifests are in [[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], section 6.

- **`je-understanding@1.0`, version 2 of the case.** Seven Sonnet 5.5 answers. Two wrote `17,384854` for 17384854, and the input check failed both. One called 203,361 "the figure of `K1`": it is the change of the row `C8` in that version's files, and `K1` states about 200,000. The input check passed it, since 203,361 is a cell.
- **`je-understanding@2.0` and `@3.0`.** One answer on 2.0 typed `17,384854` again. On 3.0 two of three answers wrote `1,990569` for 1990569. So 3.1 asked the model to copy each number character for character.
- **`je-understanding@3.3`, version 10 of the case.** Six Sonnet answers, judged by `numbers@1` (the records are those of `ap-understanding-sonnet-repeat@1` and of the baseline arm of `ap-understanding-haiku-compare@1`). `as written` fails in two: each writes the threshold `100,000`, where the context writes `100000`. `cited values` fails in two. One question gives 125591 and 2044700, the cells of `U1` and `U3`, while its `about` names only `PS3` and `USR1`. The other gives the threshold, 100000, in two changes without the word "threshold", which the evaluator's rule doesn't allow, so that answer may be right ([[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]]).

An auditor's reviewer agrees each figure in a working paper to its source. That is common practice, and the answer should make it possible without a search: a reader should see which cell a number is.

## 2. What was built since

| What | Where | What it does |
|---|---|---|
| The rule to copy numbers as written | [[artifacts/registry/prompts/understanding/3.2\|understanding@3.2]], "Rules for numbers", since `understanding@3.1` | The model copies each number character for character from its cell or from the context: a cell `1990569` stays `1990569` |
| The check `as written` | `numbers@1` in [rules.py](../../evaluation/evals/rules.py), in the evaluator sets `understanding-rules@1` and `@2` | Fails a number written otherwise than its cell or the context writes it |
| The cited value check, `cited values` | the same evaluator | Every number in a text is a cell of a row the text names, a number that a context item it names states, or the threshold where the text says "threshold". A text names the rows and items in its fields (`about`, `covered_by`, the stream) and the ids in its words, and a stream named stands for its rows. It reads every text: notes, questions, `corroborate_with` and `not_assessed` |
| Numbers written by code in the golden answer | [golden_understanding.py](../../evaluation/forward/golden_understanding.py) | The notes and questions of the golden answer are worded by hand, and code writes every number in them from a cell. It is a reference, and no system does this |
| A known event's account and amount as fields | `KnownEvent` in [planning.py](../../evaluation/forward/ap_simulation/planning.py) | The answer key applies the coverage rule to these fields. The context the model reads states them in words only |

The cited value check reads what the suggestion's third check was for (section 4), with one difference: it matches by value. A typed number that equals by chance a cell of a row the text names passes, whatever the cell. With cells, the evaluator would read the row and the column the model named.

Not built: the form of a cell, the code that fills it, and a step in the engine. The engine has no step that runs code before or after a phase ([phased.py](../../execution/engine/phased.py)).

## 3. The suggestion

In the text it writes, the model names a cell of the views, and code writes the number in its place. The model never types a number of the views.

What the model writes for the change on `SP4`:

```text
SP4, AP-NONPO to Repairs and maintenance, rose from {source_patterns.SP4.amount_fy24} to {source_patterns.SP4.amount_fy25} (amount_change {source_patterns.SP4.amount_change}).
```

What code makes of it, from [bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json) of version 10:

```text
SP4, AP-NONPO to Repairs and maintenance, rose from 496,880 to 884,536 (amount_change 387,656).
```

Both are kept. The first is the model's answer and says where each number comes from. The second is what an auditor reads.

A cell is written `{view.row.column}`:

- `view` is a view of the population, such as `source_patterns` or `trend`.
- `row` is the row's value in the view's dimension: `SP4`, `U3`, `ACQ-MATCH`, `K.NOVAK`, `Mar`.
- `column` is a column of kind amount or count: `amount_fy25`, `entries_fy24`, `amount_change`.

View names and column names hold no dot, so code reads the view up to the first dot and the column after the last one. What is between is the row, and it may hold dots and spaces, as `K.NOVAK` does.

Rules for the model:

- **A number of the views is always a cell.** No digits typed for it, with or without separators.
- **A number the context states in words is quoted as the context writes it:** `about 200,000 GBP` from `K1`, `about 7%` from `AE1`. The context is prose, so these have no cells, and the cited value check stays for them.
- **The threshold is a value of `context.parameters`,** so it can be named as a cell too, such as `{parameters.investigation_threshold.value}`. That would end the false failure of section 1, where the threshold stood in the notes of two changes without the word "threshold".
- **Ids and dates are text:** `SP4`, `AE1`, `FY25`, `2025-02-17`.
- **No computed number,** as today.

One form for every view is the simplest rule to state and to check. The cost is length: nearly every cell an answer names is in `source_patterns` or `source_users`, and `{source_patterns.SP4.amount_change}` is long. A short form, `{SP4.amount_change}`, would work, since the ids of the two views (`SP*`, `U*`) say which view they are in.

## 4. What the evaluators would do then

`numbers@1` would read the answer with cells in three checks:

| Check | Fails when | Finds |
|---|---|---|
| Every cell exists | a `{...}` names no view, no row of it, or a column that is no amount or count | a made-up or mistyped source |
| No number of the views is typed | a number in the text is not one the context states in words, whether or not it equals a cell | a number written by hand, such as `17,384854` |
| A cell belongs to what the text names | a cell's row is not one the text names in its fields or its words | a number set beside the wrong row, such as the cells of `U1` and `U3` in a question about `PS3` and `USR1` |

The third is the cited value check, read from the cell's name in place of its value. The input check of `understanding@1` and `as written` would have nothing left to read in a text with cells: `as written` moves to the code that fills them.

The third check needs one rule more than `cited values` has. Today a text names every id in its words. A cell writes its row's id, so the cell's own id must not count as named, or every cell would belong to its text. A text with no other id, such as a line of `not_assessed`, would then fail any cell in it.

## 5. Where the code that fills the numbers runs

A system is config with no code, so code that is part of the product belongs to the engine. The engine has no step that runs code before or after a phase.

| | In `evaluation/` first | In the engine |
|---|---|---|
| What is built | A function that fills the cells of an answer; the evaluator uses it and can print the filled answer | A step after a phase answers; the run's record keeps the model's answer and the filled one |
| What changes | One file in `evaluation/` and its test | The engine, the runner's record, the names of kept files, the generated schemas, and their tests |
| What it answers | Whether a model names cells correctly, and whether its streams and coverage values stay right | The same, and the record holds what an auditor would read |

The suggestion is `evaluation/` first. The open question is about the model: whether it names cells correctly, and whether doing so costs anything in its streams and coverage values. That question needs no change to the engine. If the answer is yes, the function moves into the engine as a step after the phase.

## 6. How to tell whether it worked

A new version of the system, made by [[docs/protocols/change-a-system|change a system]]: a prompt with the rules for numbers written for cells and no other change, an output schema whose header says a text may hold cells, the system that names both, a scripted answer with cells, its run manifests, and a new version of `numbers@1` that fills the cells and reads them ([[docs/protocols/new-deterministic-evaluator-version|a new version of a deterministic evaluator]]). Each takes the next free version when it is built.

Then an experiment with two arms that differ in the system only: the baseline [ap-understanding-sonnet-claude-code@11](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/11.yaml), which runs `je-understanding@3.3` on Sonnet 5.5, and the new version on the same model config and test set. It is judged by `understanding-checks@1` and the evaluator set with the new evaluator, and its conditions are written before it runs:

- **Numbers:** the new evaluator is `all pass` on the new arm. On the baseline, `cited values` and `as written` each pass in 4 of 6 Sonnet answers so far.
- **Streams and coverage:** every check of `understanding@1` and `golden@1` is `not worsened`. Sonnet passes all of them in 6 of 6 answers on 3.3.
- **Text:** a person reads the filled answers. Naming cells may make the notes longer or stiffer, and no evaluator reads that.

Three runs of each arm show a fault that happens often. They don't show one that happens once in fifty, and by the rule that counts a change, `ranges@1`, a drop from 3 of 3 to 2 of 3 is within the spread ([[docs/evaluation/analysis|analysis: how it works]]).

## 7. Left out, and open

Left out of this change, so that a difference between the two systems has one cause:

- **The link between `SP4` and `K2`:** K.NOVAK, the user of the known event about access, posts on `AP-NONPO`, the source of the row that rose. The views can't tie the two ([[docs/workstreams/ws001_source_patterns|the views by two attributes]], section 10).
- **The coverage of a row of payments** when a row it follows isn't covered. The golden answer writes `partly_covered` for `SP6`, and the answer key `follows`.
- **The two comparisons the model does:** a change against the threshold, and a change against the amount a known event states. They need a step of code before the phase, and the second needs the context to state a known event's amount and period as fields. The simulation already holds the account and the amount for the current period as fields. With that, the context's numbers become cells too.

For the owner to decide:

1. **Where the filling runs first:** `evaluation/` (suggested) or the engine.
2. **The form of a cell:** one form for every view, `{source_patterns.SP4.amount_change}` (suggested), or a short form, `{SP4.amount_change}`.
3. **A cell that doesn't exist:** left in the filled text as written, where a reader sees it and the evaluator fails it (suggested for now), or the run fails.
4. **How a filled number looks:** with thousands separators, `387,656`, which is easier for an auditor to read (suggested), or as the cell writes it, `387656`, as the prompt asks the model to copy numbers today. The evaluator reads the model's text with cells, so the choice is only about what the auditor reads.
