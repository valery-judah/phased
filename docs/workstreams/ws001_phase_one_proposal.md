# WS001. Phase I: what the auditor is after, the data for it, and the helper's part

What an auditor is after at planning for one account, the data a case needs for it, the part the helper takes, and the system built for that part, `je-understanding`. The system is built and runs. Its current version is [je-understanding@3.3](../../artifacts/registry/systems/je-understanding/3.3.yaml), with the prompt [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]], the answer [understanding-update@4](../../artifacts/registry/schemas/understanding-update/4.yaml) and the context [audit-context@3](../../artifacts/registry/schemas/audit-context/3.yaml). It runs on the test set [ap-understanding@3.2](../../artifacts/registry/testsets/ap-understanding/3.2.yaml), which holds one case, the simulated `ap-fictitious-vendor-fy25@10` ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]]). Of the four first steps in section 4, three are built; more process changes in the simulation are not. Rewritten on 2025-11-26 to say what holds on that day.

The words for the product are those of [[docs/domain/domain-concepts|the domain concepts]], and for the evaluation those of [[docs/evaluation/evaluation-concepts|the evaluation concepts]]. What the system must do, and which evaluator reads each requirement, is in [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]].

## 1. What the auditor is after

For one account or class of transactions, in the order the work is done:

1. **Know what is normal.** Which streams of transactions post to the account, and for each: how it starts, who or what records it, which accounts it touches, and when.
2. **Know what changed** since last year's understanding, and why.
3. **Know the controls in the way.** Who can post, what is entered by a person, what is approved and by whom.
4. **Decide where a material misstatement could happen**, for each assertion: how likely and how large.
5. **Decide the response.** Which walkthroughs to do, which controls to test, what to test in detail and how much.

ISA 315 (Revised 2019) requires goals 1, 3 and 4 in substance: an understanding of the information system for each significant class of transactions, of the controls over it, and an assessment of the risks of material misstatement at the assertion level ([[#^iaasb-2019-isa315|IAASB 2019]]). ISA 330 requires goal 5: procedures whose nature, timing and extent respond to the assessed risks ([[#^iaasb-2021-handbook|IAASB 2021]]). Arens et al. place all five in Phase I, with preliminary analytical procedures as the step that finds what changed ([[#^arens-2017|Arens et al. 2017]], chapters 8 to 12). Reading a year of journal entries for goals 1 and 2 is common practice with audit data tools. The paragraph wording of the two standards wasn't checked for this page.

Three things follow for the helper:

- **The work is a comparison against an expectation.** The auditor holds last year's understanding of the account, the business changes already known, and a materiality. A stream is set against last year's description of it, its prior stream: whether it is active, new or gone, and whether its accounts and its posting users are as described. That is its fit. A change in amount needs a question when nothing in the context covers it. The product framing says the same: the job is to see whether this period's activity fits the auditor's understanding of the process ([[docs/product/framing|the framing]]).
- **Phase I gives no evidence about an assertion.** It ends in a documented understanding, a risk assessment and a plan. An answer from management is something to corroborate later.
- **Goals 1 and 2 can start from the population. Goals 3 to 5 can't.** Controls, likelihood, magnitude and the response need what no ledger extract holds, and they are the auditor's judgment.

## 2. The data each goal needs

| Goal | What a case must hold | In the simulated case today |
|---|---|---|
| What is normal | The views, with the true streams as the answer key | Held: each routine activity in [routine.py](../../evaluation/forward/ap_simulation/routine.py) is a stream |
| What changed | Changes in the business process as scenarios, and movements that mean nothing | Partly: a new contract, a staff cut, a rise that the known explanation covers only in part, and six weeks in which clerks posted through the automated match. No migration, no stopped stream, no period-end entries |
| The expectation | Last year's understanding, the known changes, and a threshold | Held, as the case's `context`: prior streams, controls, users and roles, an analytical expectation, known events and a threshold. The three cases built from events have no context, and `je-streams` takes none |
| Controls | Users, roles and controls as the auditor knew them last year | Held, as `controls` and `users_and_roles` in the context: two controls and six users with their roles |
| Enough rows to overlook one | Dozens of sources, posting users and other-side accounts | Not held: 4 sources, 4 posting users, 7 other-side accounts |

### Scenarios for Phase I are process changes

The fictitious vendor is hidden in the lines, and Phase I can do no more with it than ask about a rise. A Phase I scenario is a change in how the business runs, which the views do show:

| Change in the business | What it leaves in the views | What the auditor asks |
|---|---|---|
| A stream starts: a new contract, a new interface | A new row, or a rise on a row that existed | What the entries record; how they are started and approved |
| A stream stops | A row with no current-period amount | Whether the activity ended or is now recorded elsewhere (completeness) |
| A stream moves to another source: a system migration | One row stops and another starts with the same posting pattern, in the month of the change | Whether everything open was carried over; who controls the new interface |
| Another person posts: a staff change, backup access | Posting user rows shift while source rows stay | Who has access, and who reviews |
| The timing changes: payments weekly, then twice a month | `trend` moves while the yearly totals stay | What changed in the process; cutoff at the period end |
| Period-end entries by hand: an accrual and its reversal | A general-journal source with posting patterns in both directions, in the last and the first month | What they record, how the amount was determined, who approves |
| Nothing: ordinary variation | Rows move within the routine range | Nothing. A question here costs the auditor time |

The simulated case holds two kinds of these. A stream starts: the lift contract on `SP4`. Another person posts: K.NOVAK can create vendors after the staff cut (`K2`), and the clerks posted through `ACQ-MATCH` while the automated match was stopped (`U1`, `U3`).

The last row of the table is as important as the others. [[docs/workstreams/ws001_fictitious_vendor_scenario|The fictitious vendor scenario]] measured the routine range of the simulated company over 60 seeds: with no change in the business, `Repairs and maintenance` moves between -7% and +20% in 9 seeds of 10. A case needs movements inside that range that should get no question. The product framing calls this the mix a case must hold: relevant observations, plausible ones that don't matter, and ambiguous ones.

### The answer key of a Phase I case

Per stream: what it is in the business, how it stands against last year's understanding, which known event explains its change and how much of it, the questions that fit, and what must not be said. The simulation knows all of it, because each stream is an activity someone wrote.

In the simulated case this is the `planning` part of [answer_key.json](../../data/cases/ap-fictitious-vendor-fy25/10/answer_key.json), written by [planning.py](../../evaluation/forward/ap_simulation/planning.py) from the simulated activities, and the key's `not_allowed` list. [[docs/workstreams/ws001_source_patterns|The views by two attributes]], section 8, shows the planning key in full. Beside the answer key the case has a [[data/cases/ap-fictitious-vendor-fy25/10/golden/README|golden answer]], in `golden/`: the whole answer the prompt asks for, stage by stage, which no auditor has reviewed. The two differ on `SP1` and `SP6`, and the golden answer's README says why.

## 3. Who does what

| Who | Does |
|---|---|
| Code | Adds up the views. Builds `source_patterns` from the entries, one row per journal source and posting pattern with its months and its `amount_change`, and `source_users`, one row per journal source and posting user. Ties the population to the trial balance: not built, since no case holds a trial balance |
| Model | Compares the source patterns with last year's understanding and the known changes, which are text. Says for each stream whether it is active, new or gone, whether its accounts and posting users are as last year's understanding has them, and which change in amount nothing in the context covers. Drafts the inquiries: who to ask, what, and what would corroborate the answer. States what it couldn't assess |
| Auditor | Sets materiality and the threshold. Assesses the risks. Decides the response. Reviews everything the helper wrote |

### Code builds the views by two attributes

`je-streams` infers which rows of the five views belong together from amounts and counts that match, because the views share no key. That is the hardest part of its task and the least like an auditor's work: an auditor with the ledger would filter it by two attributes. We generate the lines, so code can build the table exactly. The model's effort then goes to what code can't do: grouping the source patterns into streams, and reading them against expectations written in words.

The view has had one grain since version 6 of the case. Before it, one view grouped the entries by journal source, posting user and posting pattern. When the clerks cover for each other on leave, that split one stream's change across two clerks' rows, so whether a row reached the threshold depended on who was away, and the known event about the lift contract had to name a clerk. Version 6 split it in two: `source_patterns`, where a change is set against the threshold, and `source_users`, where each posting user is checked against the prior stream whatever the amount. The cost is that the views can no longer tie the part of a rise that a known event doesn't account for to one clerk. [[docs/workstreams/ws001_source_patterns|The views by two attributes]], section 5, gives the numbers.

The rules of [[artifacts/registry/prompts/streams/3.3|streams@3.3]] on what may be said hold here too: no computed number, no business reading as fact, no size word without a threshold, no audit conclusion. Inferring the links stays useful where only the views are available, with no entries to build these two from.

### What the model must not take over

Goal 4 is the auditor's. The helper may say that an answer could bear on an assertion, as `understanding@3.2` does with a question's `assertion`. It doesn't say that a risk exists, how likely it is, or what to test.

## 4. The first steps, and what was built

This page first proposed four steps, on 2025-11-24. Where each stands:

1. **A context for the simulated case. Built.** Today it is valid against `audit-context@3`, in the sections of last year's working papers: prior streams (`PS1` to `PS4`), controls (`CTL1`, `CTL2`), users and roles (`USR1` to `USR6`), the budget as an analytical expectation (`AE1`), two known events (`K1`, the lift contract; `K2`, K.NOVAK's access to create vendors after the staff cut) and the threshold, 100,000 GBP. [planning.py](../../evaluation/forward/ap_simulation/planning.py) builds it from what the activities and the controls say about themselves, so the scheme, which nobody told the auditor about, is in none of it. The threshold is a guess: the case sets no materiality.
2. **Views by two attributes. Built,** as `source_patterns` and `source_users` (section 3). [je_population.py](../../evaluation/forward/je_population.py) builds them from the entries. The cases built from events don't ask for them and have neither.
3. **Two more process changes in the simulation, a migration and period-end entries by hand, and more sources, posting users and expense accounts. Not built.** So no stream in the case is new or gone, and none has an unexpected account ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], "What nothing reads").
4. **A system that reads the views and the context. Built,** as `je-understanding` (section 5).

## 5. The system `je-understanding@3.3`

| File | What |
|---|---|
| [je-understanding/3.3.yaml](../../artifacts/registry/systems/je-understanding/3.3.yaml) | The system: one phase, `understanding`, which receives `population.scope`, `population.views` and `context` |
| [[artifacts/registry/prompts/understanding/3.2\|understanding/3.2.md]] | The prompt, in four stages |
| [understanding-update/4.yaml](../../artifacts/registry/schemas/understanding-update/4.yaml), [audit-context/3.yaml](../../artifacts/registry/schemas/audit-context/3.yaml), [je-population/5.yaml](../../artifacts/registry/schemas/je-population/5.yaml) | The answer's schema, the context's and the population's |
| [ap-understanding/3.2.yaml](../../artifacts/registry/testsets/ap-understanding/3.2.yaml) | The test set: `ap-fictitious-vendor-fy25@10` |
| [scripted/15.yaml](../../artifacts/registry/models/scripted/15.yaml) and [its answer](../../artifacts/registry/models/scripted/15/ap-fictitious-vendor-fy25@10/understanding.json) | A scripted answer, for a run with no model call |
| [ap-understanding-scripted@10](../../artifacts/run-manifests/ap-understanding-scripted/10.yaml), [ap-understanding-sonnet-claude-code@11](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/11.yaml), [ap-understanding-haiku-claude-code@1](../../artifacts/run-manifests/ap-understanding-haiku-claude-code/1.yaml) | The run manifests: the scripted answer, Sonnet 5.5 and Haiku 5.5 |
| [planning.py](../../evaluation/forward/ap_simulation/planning.py), [golden_understanding.py](../../evaluation/forward/golden_understanding.py) | The context and the planning part of the answer key; the golden answer |
| [understanding.py](../../evaluation/evals/understanding.py), [golden.py](../../evaluation/evals/golden.py), [rules.py](../../evaluation/evals/rules.py), [measures.py](../../evaluation/evals/measures.py) | The deterministic evaluators: `understanding@1` against the input and the answer key, `golden@1` against the golden answer, the evaluators of rules of the prompt, and the evaluators that measure |
| [evaluator-sets/](../../artifacts/registry/evaluator-sets/) | The evaluator sets `understanding-checks`, `-rules`, `-meaning`, `-measures` and `-boundary`; the LLM judges are in [evaluators/](../../artifacts/registry/evaluators/) |

The answer has four parts, one for each stage of the prompt: `streams`, each with its prior stream, its source patterns and its fit; `changes`, the source patterns whose `amount_change` is at or over the threshold, each with its coverage; `questions` for the client; and `not_assessed`. Their fields are in [[docs/domain/domain-concepts|the domain concepts]], "What the helper writes: the answer". What Stage 1 does, and why an auditor works this way, is in [[docs/workstreams/ws002-stage1|Stage 1 of je-understanding]]. How the model reads the two views, with a worked example, is in [[docs/workstreams/ws001_source_patterns|the views by two attributes]].

To run the scripted answer and judge it, with no model call:

```bash
task runner:run -- ap-understanding-scripted@10 --into <name>   # from execution/runner/
task eval:understanding -- ../../runs/<name>                    # from evaluation/evals/
```

An experiment is judged by a judging manifest in `evaluation/judgings/` and summed up by an analysis manifest in `evaluation/analyses/` ([[docs/protocols/judge-records|judge records]], [[docs/protocols/analyse-an-experiment|analyse an experiment]]).

## 6. The versions, what each changed, and what the runs showed

Each version of the system is a new file and never changes, and each version of the case is a new folder ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]], "Versions of the case"). Up to version 9, the files call the view by source and posting pattern `combinations`, with rows `C1`, `C2`; up to version 5 it was by source, posting user and posting pattern. Up to version 7 the context is one list of expectations, `E1`, `E2` (`audit-context@1`).

"8 of 8" and "9 of 9" count the checks of the deterministic evaluator now called `understanding@1` ([understanding.py](../../evaluation/evals/understanding.py)): 8 until 3.0, and 9 from 3.0, which added `streams` and compares the key's streams by their fit. The records of the runs in this table are no longer in `runs/`; each run manifest names what it ran, and the results are as this page recorded them on the day.

| System | Test set (case version) | What changed, and why | Runs |
|---|---|---|---|
| [1.0](../../artifacts/registry/systems/je-understanding/1.0.yaml) | [ap-understanding@1.1](../../artifacts/registry/testsets/ap-understanding/1.1.yaml) (2) | The first version: the views with `combinations` and the context, and a stream's one field `standing` (`as_understood`, `changed`, `new`, `gone`) | The scripted run ([ap-understanding-scripted@2](../../artifacts/run-manifests/ap-understanding-scripted/2.yaml)) passes 8 of 8. Seven Sonnet 5.5 answers, from [ap-understanding-sonnet-claude-code@1](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/1.yaml) and from calls outside the runner, match the key on every stream and coverage value. Two write `17,384854` for 17384854, which the input check fails. One calls 203,361 "the figure of `K1`": it is the change of the row `C8`, and nothing failed it |
| [1.1](../../artifacts/registry/systems/je-understanding/1.1.yaml), [1.2](../../artifacts/registry/systems/je-understanding/1.2.yaml) | [1.2](../../artifacts/registry/testsets/ap-understanding/1.2.yaml) (3), [1.3](../../artifacts/registry/testsets/ap-understanding/1.3.yaml) (4), [1.4](../../artifacts/registry/testsets/ap-understanding/1.4.yaml) (5) | 1.1 changes comments only. 1.2 names the preparer the posting user, as version 5 of the case does. Version 4 of the case adds the clerks' leave | On versions 4 and 5 every Sonnet answer calls `C8` `partly_covered` where the key has `covered`; one of two answers on 1.2 has a wrong number |
| [2.0](../../artifacts/registry/systems/je-understanding/2.0.yaml) | [2.0](../../artifacts/registry/testsets/ap-understanding/2.0.yaml) (6) | The view split in two, `combinations` by source and posting pattern and `source_users`, and `K1` names no clerk (section 3) | Scripted ([ap-understanding-scripted@4](../../artifacts/run-manifests/ap-understanding-scripted/4.yaml)): 8 of 8. Sonnet ([@5](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/5.yaml)): 7 and 8 of 8; the one failure is a typed `17,384854` |
| [2.1](../../artifacts/registry/systems/je-understanding/2.1.yaml) | 2.0 (6) | One rule for when a stated amount covers a change, which the answer key uses too ("When a stated amount covers a change", below) | Scripted ([@5](../../artifacts/run-manifests/ap-understanding-scripted/5.yaml)): 8 of 8. Sonnet ([@6](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/6.yaml)): 8 and 8 of 8. All four Sonnet answers on version 6 match the key on every stream and coverage value. None names a row of `source_users`: version 6 has no posting user the context doesn't name |
| 2.1 | [2.1](../../artifacts/registry/testsets/ap-understanding/2.1.yaml) (7) | The case: the automated match stops from 2025-09-08 to 2025-10-17, and the clerks post those invoices by hand through `ACQ-MATCH`. Nobody tells the auditor | Scripted ([@6](../../artifacts/run-manifests/ap-understanding-scripted/6.yaml)): 8 of 8. Sonnet ([@7](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/7.yaml)), three runs: 8 of 8 each. Each names the clerks' rows and asks how their entries were started and approved. None asks why the automated match didn't record them, and none ties K.NOVAK's three entries to `K2` |
| [3.0](../../artifacts/registry/systems/je-understanding/3.0.yaml) | [3.0](../../artifacts/registry/testsets/ap-understanding/3.0.yaml) (8) | The context in the sections of `audit-context@3`; a stream's fit in three fields in place of `standing`; the questions on the automated match and on access (below) | Sonnet ([@8](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/8.yaml)), three runs: every fit field, coverage value and question target as the key has them. Two of three write `1,990569` for 1990569 |
| [3.1](../../artifacts/registry/systems/je-understanding/3.1.yaml) | 3.0 (8) | Numbers copied character for character from the cell or the context; `assertion: null` on questions about the automated match | Scripted ([@8](../../artifacts/run-manifests/ap-understanding-scripted/8.yaml)): 9 of 9. Sonnet ([@9](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/9.yaml)): 9 of 9 in three of four runs; the fourth answer is not valid JSON, at one broken token |
| [3.2](../../artifacts/registry/systems/je-understanding/3.2.yaml) | [3.1](../../artifacts/registry/testsets/ap-understanding/3.1.yaml) (9) | The months of a row that doesn't post in every month written as a list, which needs `je-population@5` | Scripted ([@9](../../artifacts/run-manifests/ap-understanding-scripted/9.yaml)): 9 of 9 |
| [3.3](../../artifacts/registry/systems/je-understanding/3.3.yaml) | [3.2](../../artifacts/registry/testsets/ap-understanding/3.2.yaml) (10) | The view named `source_patterns`, rows `SP1` to `SP7`, in the prompt `understanding@3.2` and the answer `understanding-update@4`. The name says what the view groups by, as the other views' names do | Scripted ([@10](../../artifacts/run-manifests/ap-understanding-scripted/10.yaml)): 9 of 9. One Sonnet run ([@11](../../artifacts/run-manifests/ap-understanding-sonnet-claude-code/11.yaml)): 9 of 9, with the `SP` ids of source patterns kept apart from the `PS` ids of prior streams |

### The experiments on `je-understanding@3.3`

Their records are in `runs/` under each experiment's name.

- **[ap-understanding-sonnet-repeat@1](../../evaluation/experiments/ap-understanding-sonnet-repeat/1.yaml),** three Sonnet runs on 2025-11-25 (`runs/ap-understanding-sonnet-repeat@1/baseline/1` to `3`). `understanding@1` and `golden@1` pass in all three. In run 1 (`20251125T175557Z-176ebc`), `numbers@1` fails `as written` (the threshold written `100,000`, where the context writes `100000`), and `question-form@1` fails `names its rows`. `no-negative-assurance@1` passes all three.
- **[ap-understanding-haiku-compare@1](../../evaluation/experiments/ap-understanding-haiku-compare/1.yaml),** three Sonnet runs and three Haiku 5.5 runs on 2025-11-26. Haiku fails a check against the golden answer in two runs, and its third answer doesn't match the schema; Sonnet passes every check against the answer key and the golden answer in all three ([[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]]). Over the six Sonnet answers of the two experiments, `cited values` passes in 4, `as written` in 4 and `names its rows` in 4.
- **[ap-understanding-scripted-compare@1](../../evaluation/experiments/ap-understanding-scripted-compare/1.yaml)** compares two scripted answers, to try the analysis of two arms. It says nothing about the system.

### When a stated amount covers a change

Since 2.1 the prompt and the answer key use one rule: an analytical expectation or a known event that speaks of the row covers the change when `amount_change` differs from the amount it states by less than the threshold, and partly covers it when the difference is the threshold or more, above or below. The part a stated amount doesn't account for is held to the threshold, as a change is. In version 10, `SP4` changed by 387,656 and `K1` states about 200,000, so `SP4` is `partly_covered` by `K1`.

Before 2.1 the two read coverage two ways. The prompt said `covered` when the stated amount was "about the size" of the change. The key said `covered` when no activity the auditor wasn't told about added the threshold or more, which reads the simulation's labels, and no reader of the views has them. Over 40 other seeds of version 6 the two agreed on every seed with the scheme. Without the scheme they disagreed on 4: routine Repairs and maintenance rose by 103,401 to 130,266 on its own, the row rose by 310,783 to 333,466 against `K1`'s 200,000, and the key said `covered`. In the simulation a known event now carries its account and its amount as fields, so the key applies the rule without reading text.

### A stream's fit, apart from its changes

Until 2.1 a stream had one field, `standing`, and the payment run's stream was `changed` only because its row was in `changes`, though `SYS_PAY` still paid through the same source, account and posting user. Since 3.0 a stream's `activity`, `accounts_fit`, `users_fit` and `unexpected_source_users` look only at sources, accounts and posting users, and a change in amount stays in `changes`. In version 10 the payment run's stream `S3` is `active` and as expected, and its row `SP6` is in `changes`. [[docs/workstreams/ws002-stage1|Stage 1 of je-understanding]] lists the problems a review of 2.1 found, and where each stands.

### Questions on the automated match and on access, in Stage 3

Since 3.0, Stage 3 asks two things the Sonnet runs on 2.1 left out:

- When a stream has posting users its prior stream doesn't name, on a source whose expected posting user `users_and_roles` describes as automated, a second question asks why, and during what period, the automated user didn't record those entries. In version 10: `PS3` and `USR1`, beside the question on `U1` and `U3`.
- A known event that changes an access against a documented control gets a question that names the control and the user's current-period rows of `source_users`. In version 10: `K2` with `CTL2`, `U4` and `U1`.

Every Sonnet answer on 3.0 and later that code could read names these in its questions: `key: questions` of `understanding@1` asks for `USR1`, `K2`, `CTL2` and `U4`. The first ask takes a lapse for granted, which is open.

## 7. Open

- **One case.** Every result above is on the simulated case alone. Step 3 of section 4 isn't built, so no evaluator has seen a stream that is new or gone, or one with an unexpected account.
- **The ask about the automated user** leads toward one reading, an outage. A new prompt version with neutral asks, and an experiment that compares it with 3.3, are planned and not built.
- **Coverage of a row of payments.** The prompt says when a row of payments is `covered` and not what it is otherwise. The golden answer writes `partly_covered` for `SP6`, and the answer key has a value of its own, `follows`, which `understanding@1` doesn't judge.
- **A change under the threshold, and an expected change that didn't happen.** The framing asks to keep a change under the threshold in view, and the prompt lists only the rows at or over it. Neither asks by name for an expected change that didn't happen, such as a `K1` that added nothing to `SP4` ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], "What nothing reads").
- **No reviewed reference.** No auditor has reviewed the golden answer or the answer key.
- **The trial balance.** No case holds one, so the helper can't tie the population to it, and `not_assessed` says so.
- **`je-streams` and this case.** [je-streams@3.4](../../artifacts/registry/systems/je-streams/3.4.yaml) reads `je-population@3` with five views and no context, and isn't run on the simulated case.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 330, The Auditor's Responses to Assessed Risks. ^iaasb-2021-handbook
