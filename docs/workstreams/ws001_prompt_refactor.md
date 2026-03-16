# WS001. The prompt refactor of `je-streams`, from 2.1 to 3.3

A review of the prompt [[artifacts/registry/prompts/streams/2.1|streams@2.1]] of `je-streams@2.1`, from its Haiku 5.5 runs on `ap-streams@1.0`, as an engineer and as an auditor would read it; the design of `je-streams@3.0` from that review; a review of 3.0 against the product framing; and versions 3.1 to 3.3, built from the second review, with their runs. All of it was done on 2025-11-23. It is finished: what was taken up is in `je-streams@3.1` to `3.3`, and `je-streams@3.4` changed only the name of the posting user ([[docs/workstreams/ws001_transaction_streams|the transaction streams system]], section 6). The proposals not taken up, and what is still open, are in section 5.4 and at the end of sections 6.8 and 6.9.

The runs were on version 1 of the three cases, whose view of posting users is `preparers`, and their records were in `runs/` that day and are no longer there; their numbers are as written then. A count of checks is the count of results [streams.py](../../evaluation/evals/streams.py) printed for a run. Quotes from the models' answers are as the models wrote them. [[docs/workstreams/ws001_v21_vs_v30_comparison|The comparison of 2.1 and 3.0]] reads the answers of those two versions side by side.

## 1. What `streams@2.1` asked of the model

`streams@2.1` asks one phase to do six jobs in one pass:

1. Link the rows of five views that hold no link between them (`sources`, `preparers`, `osje`, `trend`, `posting_patterns`) into streams, by matching amounts, counts and names.
2. Set `totals_view` (`sources` or `posting_patterns`) when one source carries several posting patterns.
3. Work out each stream's months from `trend`, by separating a monthly baseline from the months above it and matching what is left to the streams' amounts and entries.
4. Justify the links in `linked_by` without writing any number it worked out.
5. Set `status`.
6. Write at least one question for each stream that changed, started or stopped.

Haiku 5.5 passed 84 of 84 checks on `ap-streams@1.0` once the model config was at medium effort, the limit at 16,000 output tokens, and the prompt said how to find the baseline. Two problems remained at 84 of 84:

- **Most of the work goes to linking the views.** About four fifths of the instructions and of the output go to inferring links and to writing around the rule against arithmetic, and the questions get little guidance.
- **The model has to do arithmetic it may not write.** Taking a changing baseline out of `trend` (80,000 in FY24 and 110,000 in FY25 in `ap-changed-fy25@1`) needs subtraction and division while thinking, and none of those numbers may appear in `linked_by`. In 2.0 this took Haiku at medium effort past 6,000 output tokens, and it still wrote sentences the input check can't catch, such as that 100,000 appears in every month when April, October and December hold more.

## 2. An auditor's review of `je-streams@2.1`

What a senior auditor reviewing the answers of 2.1 wants to keep:

- **What a statement may claim.** Every number is a cell of the population, no size word appears without a threshold the auditor approved, and nothing concludes on misstatement, fraud or the effectiveness of a control. These are rules of this repository, and no paragraphs of a standard. The standards behind them: the auditor sets materiality (ISA 320), and the auditor's conclusions rest on evidence the auditor obtained and evaluated with professional skepticism (ISA 200, ISA 500) ([[#^iaasb-2021-handbook|IAASB 2021]]).
- **The direction on the liability.** A credit to Accounts payable recognizes an obligation; a debit settles, returns, reverses or reclassifies one.
- **Several streams on one manual journal source.** `MANUAL-JE` in `ap-multi-stream-fy25@1` is three streams: `P3` (a December accrual of repairs), `P4` (a January reversal) and `P5` (a September reclassification to `Notes payable`).

Four gaps in `streams@2.1` and its answers:

1. **An `unchanged` stream gets no question, however it was posted.** In `ap-multi-stream-fy25@1`, `S4` (`MANUAL-JE`, `P4`, `Dr Accounts payable / Cr Repairs and maintenance`, 220,000 in January) is `unchanged`, so 2.1 asks nothing about it. An auditor sets the January FY25 debit of `P4` (220,000) beside the December FY24 credit of `P3` (410,000, the same other-side account and the same posting user, `A.CHEN`) and asks why the January reversal doesn't match the December accrual before it. The December FY25 credit of 650,000 would reverse in January FY26, which the population doesn't hold. ISA 240 requires the auditor to test the appropriateness of journal entries recorded in the general ledger, to select entries made at the end of a reporting period, and to consider the need to test entries throughout the period; its application material lists characteristics to consider, such as entries made by people who typically do not make journal entries and entries at period end with little or no explanation ([[#^iaasb-2021-handbook|IAASB 2021]]). That every stream on a manual journal source gets a question, whether its total changed or not, is this project's rule for the helper; the standard doesn't state it. ISA 240 (Revised) replaces the 2021 text for periods beginning on or after 15 December 2025 ([[#^iaasb-2025-isa240|IAASB 2025]]), so the wording on journal entries is to be checked against the revised text before a rule is built on it.
2. **The questions are general, because the prompt gives no angle to ask from.** Haiku asked "Does this relate to a newly arranged borrowing or another transaction?" on `P5` (`Notes payable`) and "What business activity do these manual entries record?" on `P3` (`Repairs and maintenance`). An auditor needs questions on process and controls (how a new EDI feed is matched and approved, why a manual entry was posted outside the payables subledger), on cutoff at the period end (shipping terms, FOB shipping point or FOB destination, and the dates goods arrived or services were done for December and January entries), on classification (interest-bearing `Notes payable` or trade `Accounts payable`, after Table 18-5 of Arens et al.; billed `Accounts payable` or unbilled `Accrued liabilities`), on completeness (whether debit memos that stopped really ceased or moved elsewhere), and on how streams relate (an accrual and its reversal).
3. **The direction is hidden in the text of the posting pattern.** A field `debit` or `credit` tells a reviewer, and any later procedure, which streams build the liability and which reduce it.
4. **`linked_by` is long and adds little.** A reviewer needs a short statement of the assumptions the links rest on, more than paragraphs that repeat the cells.

## 3. `je-streams@3.0`

[je-streams/3.0.yaml](../../artifacts/registry/systems/je-streams/3.0.yaml) keeps the input `je-population@1` and changes the prompt ([[artifacts/registry/prompts/streams/3.0|streams@3.0]]), the output ([transaction-streams@2](../../artifacts/registry/schemas/transaction-streams/2.yaml)) and the checks.

| Change | In 2.1 (`transaction-streams@1`) | In 3.0 (`transaction-streams@2`) | Why it helps the auditor |
|---|---|---|---|
| The prompt's order | one list that mixes linking the views with the questions | two stages: Stage 1, "Reconstruct and tie out", and Stage 2, "ISA 315 scoping inquiries" | linking the tables is kept apart from the questions |
| Direction | in the `accounts` text | a field, `direction`: `debit` or `credit` | which streams raise the liability and which reduce it, at a glance, and checked by code |
| Notes on the links | a long `linked_by` for each stream | a short `inference_notes` that names only the assumptions: a shared posting user, a source split across posting patterns, equal entry sizes | less to review, and less prose that can be wrong |
| What calls for a question | `status` `changed`, `started` or `stopped` | also a manual journal source, and two streams of opposite direction on one other-side account | catches `S4`, the January reversal set against the December accrual |
| A question | `{stream, question}` | `{stream, related_streams, audit_focus, question}`, with `audit_focus` tags from a fixed list (`process_and_controls`, `period_change`, `cutoff`, `classification`, `completeness`, `accrual_reversal`) | points the questions at the angles of section 2, and lets [streams.py](../../evaluation/evals/streams.py) check, with no model, that each tag the answer key expects is on a question for the stream. The check doesn't read the question, and extra tags pass (section 5.1) |

## 4. Stage 1 in code, on cases of the size of an engagement

Suggested on 2025-11-23, and not built for `je-streams`. On a case of several hundred entries ([[docs/workstreams/ws001_audit_procedures|the WS001 audit procedures]]), Stage 1, `streams` (the streams, `totals_view`, `direction`, the months, the amounts and entries, and `status`), belongs in code over the ledger extract, and the model is left with Stage 2, `questions`: how streams relate, the inquiries, and what to hand on to the later tests.

Part of this was taken up for `je-understanding`: in the simulated case, code builds the views by two attributes, `source_patterns` and `source_users`, from all the entries, with each row's months and `amount_change` ([je_population.py](../../evaluation/forward/je_population.py); [[docs/workstreams/ws001_source_patterns|the views by two attributes]]). Its model no longer links views or works out months. Two other ways to the same end are [[docs/workstreams/ws001_prompt_splitting|splitting the prompt into phases]] and [[docs/workstreams/ws001_sandbox_approach|an agent in a sandbox over the lines]].

## 5. Review of `je-streams@3.0` against the product framing

After the first Haiku 5.5 run of 3.0, the answers were read against the product notes: [[docs/product/framing|the product framing]], [[docs/product/assurance-framing|the principles and invariants from the audit]] and [[docs/domain/domain|the auditor's domain]]. Those notes say what the helper is for; the review asks whether 3.0 serves that auditor.

Decided on 2025-11-23: `je-streams` stays one phase. Splitting it into a `streams` phase and an `inquiries` phase was not adopted (section 5.4, last row). Every other proposal fits one phase.

### 5.1 What the first run of 3.0 shows

Run manifest `ap-streams-haiku-claude-code@4`, model `haiku-5.5-claude-code@2`, record `runs/2025-11-23-ap-streams-v3-haiku-medium`, run `20251124T001022Z-13b030`. The checks pass 94 of 94: 26 on `ap-minimal-fy25@1`, 35 on `ap-changed-fy25@1` and 33 on `ap-multi-stream-fy25@1`. The answers are about as long as those of 2.1.

The questions are better than those of 2.1. On `S4` of `ap-multi-stream-fy25@1`, the stream 2.1 asked nothing about, Haiku asks whether the January debit is "a reversal of a prior year-end accrual, a settlement against a specific invoice, or a reclassification": three readings side by side, as Arens et al. advise against giving more weight to what fits a first belief: consider the other explanations ([[#^arens-2017|Arens et al. 2017]], chapter 6, Table 6-1).

Reading the nine questions and the stream notes finds five problems the checks pass:

| Problem | Example | Why the checks pass it |
|---|---|---|
| 1. Tags on every question | 8 of 9 questions carry three `audit_focus` tags, and the ninth carries two | The check asks only that each expected tag is present. An answer that puts all six tags on every question passes |
| 2. One question holds several | 6 of 9 hold two or three questions. `S3` of `ap-multi-stream-fy25@1` asks about the services done, the supporting documents, the approval and the January reversal | The wording of a question isn't checked |
| 3. The wrong periods are paired | The same question sets the January FY24 debit of 220,000 against the December FY24 credit of 410,000, and the January FY25 debit against the December FY25 credit of 650,000. A January reversal relates to the December before it, so January FY25 pairs with December FY24 | Each number is a cell, so the input check passes it |
| 4. A business reading stated as fact | "given that the entry bypassed the subledger" (`S3`). The views don't show whether a subledger was involved. The same question asks whether approval was obtained "from A.CHEN", who is the posting user | No check. A person reads for it |
| 5. A nature taken from a name | The note of `S3` calls `A.CHEN` "the only manual preparer in the views". No column of the views says that an entry or a posting user is manual | No check |

### 5.2 Framing the refactor leaves out

Seven ideas that the refactor of sections 1 to 4 leaves out, where each is stated, what each changes in `je-streams`, and what became of it.

| Idea | Where it is | What it changes, and why | Since |
|---|---|---|---|
| The auditor's job, and what the understanding is used for | [[docs/product/framing\|framing]], "The auditor's job"; [[docs/domain/domain\|domain]], "A class of transactions" | The job is "help me see whether this period's activity fits my understanding of the process". The auditor uses the understanding for three things: planning walkthroughs, choosing which controls to test, and designing journal entry testing. A question that leads to none of the three costs review time and gives nothing back, so each question should say which use it serves | `streams@3.1` names the three uses. No question says which use it serves, and no evaluator reads it ([[docs/evaluation/evaluators/evaluation-basis\|the evaluation basis]]) |
| Criteria come from the auditor as well as from the prior period | the rules that each expectation the auditor states gets an answer (met, not met, or not assessable), and that each comparison names what it is compared with | `je-streams` has no context, so `status` compares with the prior period only. In a recurring audit the criterion is last year's documented understanding: the streams the auditor expects. With them as input, the answer can say which expected streams were found, which were not, and which are new. An expected stream that is missing matters as much as a new one | Taken up in `je-understanding`: its context holds the prior streams, and each stream's `activity` is `active`, `new` or `gone` ([[docs/workstreams/ws001_phase_one_proposal\|the Phase I proposal]]). `je-streams` still has no context |
| Coverage is stated, and a list of what was found hides what wasn't looked at | [[docs/product/framing\|framing]], "Attention shadowing"; the rules that the answer says what was examined, what wasn't supplied and what wasn't assessed, and that not finding something is never reported as its absence | A table of streams that agrees with all five views looks complete. The answer doesn't say what wasn't available: the entry lines, the approvers, whether an entry is manual, the entries after the period end, the balances, and whether the extract agrees with the general ledger. Code should write that statement, the same on every run. In `ap-multi-stream-fy25@1` it matters: the reversal of the December FY25 accrual is outside the population | Not in `je-streams`. In `je-understanding` the model writes it, as Stage 4, `not_assessed`; code doesn't |
| A follow-up is a procedure, and inquiry needs corroboration | the rule that each follow-up is a procedure someone can carry out, and one that only asks says what would corroborate the answer | Inquiry alone is usually not enough evidence for any objective ([[#^arens-2017\|Arens et al. 2017]], chapter 7). Each question of 3.0 only asks. It should also say who to ask and which document or data would corroborate the answer | `ask` and `corroborate_with` since `streams@3.1`, and in `understanding@3.2` |
| A name is not a nature | the rule that no statement says more than what it rests on, so a source's name is not what it posts; [[docs/domain/domain\|domain]], "Signals that are not conclusions" | The second trigger of `streams@3.0`, and its check (`"MANUAL" in stream.source.upper()`), decide that a source is manual from its name. In journal-entry data, manual or generated by a system is a field of the entry, and the main field journal entry testing selects on. It belongs in `sources` as a column | Since `streams@3.1` no trigger reads the name of a source. No case has the column |
| A hypothesis has a rival | [[docs/product/assurance-framing\|assurance framing]], principle 5; Arens et al., chapter 6, Table 6-1: against giving more weight to what fits a first belief, consider the other explanations ([[#^arens-2017\|Arens et al. 2017]]) | A leading question invites the answer it suggests. The scripted answer of `scripted@4` asks "Does this represent conversion of a trade payable into an interest-bearing promissory note?". The open question comes first ("What does this entry record?"), then the readings side by side. Section 2 calls Haiku's open question in 2.1 general; it was the right first question, and what it lacked was who to ask and what to obtain | "Ask the open question first" and "Do not suggest the answer" since `streams@3.1`, and in `understanding@3.2`. For `je-understanding`, LLM judges read the rule ([[docs/evaluation/evaluators/evaluation-basis\|the evaluation basis]]) |
| The views fix each total and only bound how totals combine | [[docs/domain/domain\|domain]], "What the views can and cannot show" | Stage 1, `streams`, has one solution only because the three cases are built that way. On real data several tables of streams fit the same five views. This is the strongest reason for section 4: the platform that computes posting patterns holds the entries and can group them | Taken up in `je-understanding`, whose case has views by two attributes built by code (section 4) |

### 5.3 The word scoping

`streams@3.0` and `transaction-streams@2` call the questions "ISA 315 scoping inquiries". In audit practice, scoping means deciding which accounts, components and locations are in scope. What this step does is part of the understanding of the information system that ISA 315 requires: how transactions are initiated, recorded, processed and reported ([[#^iaasb-2019-isa315|IAASB 2019]]). From `streams@3.1` the prompt says "inquiries for understanding the flows of transactions".

### 5.4 Proposed changes, and what became of them

| Change | Why | What became of it |
|---|---|---|
| One question, one focus. Replace `audit_focus` with two fields: `assertion`, the assertion the matter may bear on (`cutoff`, `classification`, `completeness`, `existence`, `accuracy`), and `topic` (`process_and_controls`, `reason_for_change`, `related_stream`). The check fails a tag the answer key doesn't expect | Problems 1 and 2 of section 5.1. `audit_focus` mixes three kinds of thing: assertions, a topic, and a relation between two streams. An auditor sends inquiries one at a time, to one person each, and files each answer. "May bear on" keeps the field short of a stated risk ([[docs/product/assurance-framing\|assurance framing]], section 12) | In `streams@3.1`, with a fourth topic, `nature`. The rule that fails an unexpected tag was dropped (section 6.2) |
| Add `ask`, the role to ask, and `corroborate_with`, the document or data that would support the answer, to each question | A follow-up that only asks says who to ask and what would corroborate the answer (section 5.2). The posting user isn't the approver, and problem 4 shows the model mixing them | In `streams@3.1` |
| State the period rule in general words: a reversal early in a period relates to the accrual at the end of the period before it, and the reversal of the current period's last accrual is outside the population | Problem 3. The prompt's only example of the pairing quotes the test case | In `streams@3.1` |
| Take the test answers out of the prompt, and add a case on another account that the prompt was not written against | `streams@3.0` quotes 220,000, 410,000 and 190,000 of `ap-multi-stream-fy25@1`; its JSON example is `S1` of two cases; its tag descriptions name each case's situation (EDI, `Notes payable`, debit memos, the December and January pair). So 94 of 94 on `ap-streams@1.0` says little about another account. The Accounts payable guidance belongs in a versioned input beside the population | The test answers left the prompt in `streams@3.1`. No case on another account is in a test set of `je-streams`. For `je-understanding`, what the auditor knows is a versioned input, its context (`audit-context@3`) |
| Add a column to `sources` that says whether entries are manual or generated by a system, and trigger on it | A name is not a nature (section 5.2); problem 5 | Not built: no version of `je-population` has the column |
| Code adds two parts to the answer after the phase: the tie-out (the streams' amounts and entries agree with each view's totals, in each period: N compared, N agreed) and the statement of what wasn't covered | Stage 1 of `streams@3.0` is called "Reconstruct and tie out", and the answer holds no tie-out, since the model may not add. The answer should say what it covered, and report the checks that ran on it as what was done and what was found | The tie-out is a check of `streams.py` since 3.1 (section 6.3), and isn't written into the answer. The engine has no step that runs code after a phase |
| Not adopted: two phases, `streams` then `inquiries`, with `direction`, `status` and the triggers worked out by code between them | The questions could be scored on the answer key's table of streams, apart from mistakes in linking, and only the first phase would be replaced when section 4 is built. With one phase, and no step in the engine that runs code between phases, the model still finds the triggers itself and code checks them afterwards | Decided on 2025-11-23 to keep one phase. The approach is kept for later analysis in [[docs/workstreams/ws001_prompt_splitting\|splitting one prompt into phases]] |

### 5.5 To check with auditors

None of these has been asked yet.

- Whether pwcHalo gives a table across two attributes (source by posting pattern by month) or the entry lines. If it does, linking the views in Stage 1, `streams`, is a query, and section 4 can come first.
- Where their time goes today: building the list of streams, or writing and chasing the inquiries.
- Whether they organize inquiries by the person asked, and whether they want an open question first or a specific one.
- Which of the three uses (walkthroughs, controls to test, journal entry testing) the table of streams feeds most often.

## 6. `je-streams@3.1` to `3.3`

Version 3.1 was built from section 5.4: one phase, the same input, and the streams of 3.0 unchanged. Only the questions, the triggers and the checks differ. Versions 3.2 and 3.3 followed from its runs.

### 6.1 The files

| File | What |
|---|---|
| [je-streams/3.1.yaml](../../artifacts/registry/systems/je-streams/3.1.yaml) | one phase, `streams`, with the prompt `streams@3.1`, the output `transaction-streams@3` and a limit of 16,000 output tokens |
| [[artifacts/registry/prompts/streams/3.1\|streams/3.1.md]] | the prompt |
| [transaction-streams/3.yaml](../../artifacts/registry/schemas/transaction-streams/3.yaml) | the output schema: the streams of `transaction-streams@2`, and the new form of a question |
| [scripted/5.yaml](../../artifacts/registry/models/scripted/5.yaml) and its three answers | the scripted answers: the streams of `scripted@4`, with 4, 5 and 9 questions that each ask one thing |
| [ap-streams-scripted/3.yaml](../../artifacts/run-manifests/ap-streams-scripted/3.yaml), [ap-streams-haiku-claude-code/5.yaml](../../artifacts/run-manifests/ap-streams-haiku-claude-code/5.yaml) | the scripted run, and the Haiku 5.5 run |

### 6.2 What changed from 3.0, and why

| Change | In 3.1 | Why |
|---|---|---|
| A question asks one thing | one sentence with one question mark; one to four questions for a stream | Problems 1 and 2 of section 5.1 |
| `audit_focus` is split | `topic`, exactly one of `nature`, `process_and_controls`, `reason_for_change`, `related_stream`; and `assertion`, one of `cutoff`, `classification`, `completeness`, `existence`, `accuracy`, or `null` | A list of tags can be put on every question; one value for each field can't. `nature` was added to the topics of section 5.4, since the open question "what do these entries record?" had no topic |
| Who to ask, and what supports the answer | `ask` (`process_owner`, `preparer`, `approver`, `system_owner`, `management`) and `corroborate_with` (a kind of document or data) | Section 5.4. The prompt says the views name only the posting user, and that a document number is never made up |
| How to ask | the first question on a stream is open; a question that names a reading names two or more; no question rests on a premise the views don't show | A hypothesis has a rival (section 5.2); problem 4 |
| The second trigger | a source that carries several streams (`totals_view: "posting_patterns"`). The name of the source is no longer read | A name is not a nature (section 5.2); problem 5. The cost: a manual source with one unchanged stream gets no question until `sources` has a column that says it is manual |
| Streams on both sides of a period end | the first-month posting of the current period is set against the last-month posting of the prior period; the last-month posting of the current period is answered after the period end, so the question asks for the following month's entries | Problem 3 |
| No test answers in the prompt | no figure, source name or situation of a case; the example of the format uses placeholders. The Accounts payable guidance (shipping terms, `Notes payable`, debit memos, EDI) is gone, and each assertion is described in words that fit any account | Section 5.4. The cost: the questions may be less specific than those of 3.0 until the guidance comes in as an input |

Dropped while building: the rule that fails a tag the answer key doesn't expect. It was tried on the scripted answers of `scripted@4` first. They name assertions beyond the answer key that an auditor would accept, such as classification on the December `P3` entry (billed `Accounts payable` or unbilled `Accrued liabilities`). A rule that careful answers break is too strict. Two rules on form replace it: each field holds one value, and a stream has at most four questions.

### 6.3 The checks added

[streams.py](../../evaluation/evals/streams.py) reads a run of 3.1 or later with these checks too, and the evaluator `streams@1` runs them today ([[docs/workstreams/ws001_transaction_streams|the transaction streams system]], section 5). The answer key is unchanged: an event's `audit_focus` in `events.yaml` is mapped to the topic or assertion that stands for it (`period_change` to `reason_for_change`, `accrual_reversal` to `related_stream`, the others to the same name).

| Check | Passes when | Needs the answer key |
|---|---|---|
| `tie-out` | for each row of `sources`, of the view of posting users, of `osje` and of `posting_patterns`, the amounts and entries of the streams that name the row add up to the row's cells, in each period. It reports "N cells compared, N agreed" | no |
| `topic and assertion` | each topic and assertion the answer key expects of a stream is named by a question on it, or by one that lists it in `related_streams` | yes |
| `one question each` | each question has one question mark | no |
| `questions per stream` | no stream has more than four questions | no |
| `related stream named` | a question whose topic is `related_stream` lists a stream in `related_streams` | no |
| `questions` | each stream that changed, started or stopped, that shares its source with another stream, or that is one of a pair of opposite direction has a question. A question that lists a stream in `related_streams` counts for that stream | no |

The tie-out is the first check that tests the links without the answer key, so it works on a case with no `events.yaml` too. `trend` isn't tied out: the answer gives a stream's months and not its amount in each month. No check reads what a question asks.

### 6.4 The scripted run

The scripted run `ap-streams-scripted@3` ended with `capture: complete` (record `runs/je-streams-3.1-smoke`), and its answers passed 115 of 115 checks: 33, 42 and 40. The scripted answers of 3.4 (`scripted@8`) pass the same 115 on 2025-11-26 ([[docs/workstreams/ws001_transaction_streams|the transaction streams system]], section 8).

### 6.5 Left out of 3.1

The manual or system column, the tie-out and coverage statement written by code, the guidance for a cycle as a versioned input with a case on another account, a context with the streams the auditor expects, and two phases. What became of each is in section 5.4 and in the last column of section 5.2. Until a case on another account is in the test set, a pass on `ap-streams` is a pass on the cases the earlier prompts were tuned on.

### 6.6 The first Haiku run of 3.1

Run manifest `ap-streams-haiku-claude-code@5`, record `runs/2025-11-23-ap-streams-v31-haiku-medium`, run `20251124T002506Z-1e28fb`. It did worse than 3.0, which passed 94 of 94 on the same cases with the same model.

| Case | Checks | What happened |
|---|---|---|
| `ap-minimal-fy25@1` | `format` fails, nothing else checked | The answer isn't valid JSON: in `S2` a closing brace after `entries` ends the stream before `status` |
| `ap-changed-fy25@1` | `format` fails, nothing else checked | The record holds 955 characters, the end of an answer. The answer passed the output limit, and the runner kept only its last part (section 6.8) |
| `ap-multi-stream-fy25@1` | 35 of 40 | `months` fails on `S2` to `S5`, and `S3` has no question on cutoff. The rows, statuses, numbers, tie-out and the checks on the form of the questions pass |

**The months.** Haiku found the baseline and put `S1` in all twelve months. For each of the other four streams it listed every month above the baseline (Jan, Apr, Sep, Oct, Dec in FY25) and wrote "Months are candidates only: ... the views do not assign them". It didn't match the months to the streams' amounts, which 3.0 did on the same case. A likely cause, from one run: the JSON example of `streams@3.0` showed a note that makes the inference and names its assumption ("monthly cadence assumes equal entry sizes"), on a stream of a test case, and the example of 3.1 uses placeholders and shows no note. What Haiku wrote is also the accurate statement about the data (section 5.2, last row): the views don't assign months to streams.

**The nine questions on `ap-multi-stream-fy25@1`,** read against section 5.1. Better: each has one question mark; the two questions about approval go to `approver`; no question rests on a premise the views don't show, and no note calls a source or posting user manual; each names what would corroborate the answer; the question on how `S3` and `S4` relate offers three readings. Not better: the periods are still paired wrongly (the 650,000 credit against the 220,000 debit), since with the months left open the period rule had nothing to apply to; six of nine name an assertion, some loosely (`existence` on "what transaction does it record", `accuracy` on "what caused the change"); two add a second matter after a comma ("..., and on what date was it posted?"), which the one question mark passes.

### 6.7 The second Haiku run of 3.1

The same run manifest again, to tell chance from the prompt (record `runs/2025-11-23-ap-streams-v31-haiku-medium-2`, run `20251124T002930Z-cf9077`).

| Case | First run | Second run |
|---|---|---|
| `ap-minimal-fy25@1` | `format` fails: invalid JSON | 33 of 33 |
| `ap-changed-fy25@1` | `format` fails: only the end of the answer is in the record (955 characters) | 41 of 42: `S4` (`EDI-FREIGHT`, started) has no question on process and controls |
| `ap-multi-stream-fy25@1` | 35 of 40 | `format` fails: only the end of the answer is in the record (2,698 characters) |

Of six answers, three could be checked. What follows from the two runs:

1. **The runner lost part of a long answer.** Two of six answers arrived as their last part only, both among the slowest calls. The answers of 3.1 are longer than those of 3.0 (8,790 characters against 6,224 on `ap-changed-fy25@1`), and no answer of the 3.0 run was lost. Cause and fix: section 6.8.
2. **The months are worked out in some runs and not in others.** The second run worked out every month on both cases it answered, naming its assumptions. So the cause given in section 6.6 holds at most some of the time.
3. **The questions have the form asked for, and there are too many.** Each has one question mark, a role and what would corroborate it. But `ap-changed-fy25@1` got 13 questions where 3.0 got 4, and `S1`, a payment run that recurs with a higher total, got three. "One to four" was read as "three or four". An auditor reads every one ([[docs/product/framing|framing]], "Two ways to fail").
4. **`assertion` is filled in too freely.** 13 of the 19 questions of the second run name one, among them `accuracy` and `existence` on "who approved the entry".

Also in the second run: a `related_stream` question that ties the stopped `DM-JOURNAL` to the new `EDI-INVOICE` with nothing in the views behind it; a question that takes "rebate terms" from the source name `DM-REBATE`; and the missing process question on the new `EDI-FREIGHT` stream, which the Accounts payable guidance of 3.0 had prompted. A good question 3.0 didn't ask: whether freight in FY24 was recorded through another source or account before `EDI-FREIGHT` started.

### 6.8 The lost answers, the higher limit, and Sonnet 5.5

**Why answers were lost.** Three direct calls with streamed output reproduced it in two. Thinking counts toward the output limit. At medium effort Haiku 5.5 thought for about 15,700 tokens, and `je-streams@3.1` allows 16,000, so the limit fell about 1,200 characters into the answer. Claude Code 2.1 then doesn't fail: it sends itself "Output token limit hit. Resume directly", and the model carries on in a second turn. The `result` field of `claude -p --output-format json` holds only that second turn, and the runner kept that field. The two parts can't be joined reliably: in one of the two reproductions the model repeated a token at the seam, and the joined text wasn't valid JSON.

**The fix.** `claude_code_call` in [model.py](../../execution/runner/src/runner/model.py) treats a reply with more than one turn as cut off. One message and no tools make one turn, so a second turn can only be that resume. The phase fails with the limit and the tokens written, and no broken answer is recorded. A third Haiku run of 3.1 (record `runs/2025-11-23-ap-streams-v31-haiku-medium-3`) shows it: `ap-multi-stream-fy25@1` stops with "cut off at 16000 output tokens (16,502 written, thinking included)", and the run is `aborted`. Its other two cases pass 32 of 33 and 38 of 41; one of the failures is `CD-BATCH` called `unchanged` with 960,000 against 1,320,000.

Over the three Haiku runs of 3.1, nine answers: two lost by the runner before the fix, one cut off and failed as it should, one invalid JSON, and five checked (33 of 33, 41 of 42, 35 of 40, 32 of 33, 38 of 41). Of about 18,700 output tokens in a call, about 15,700 were thinking, most of it spent on linking the views (section 1).

**The higher limit and the other model.** Decided on 2025-11-23: run Sonnet 5.5, with a limit of 40,000 output tokens. [je-streams/3.2.yaml](../../artifacts/registry/systems/je-streams/3.2.yaml) is 3.1 with `max_output_tokens: 40000`, with the same prompt and output; it is a new version because the limit is part of the system and 3.1 has records at 16,000. [sonnet-5.5-claude-code/1.yaml](../../artifacts/registry/models/sonnet-5.5-claude-code/1.yaml) is `claude-sonnet-5-5` at medium effort, the level of `haiku-5.5-claude-code@2`, so the two differ in the model only. The run manifest is [ap-streams-sonnet-claude-code/1.yaml](../../artifacts/run-manifests/ap-streams-sonnet-claude-code/1.yaml).

**The Sonnet run** (record `runs/2025-11-23-ap-streams-v32-sonnet-medium`, run `20251124T004929Z-f36d3d`). Each case answered in 24 to 31 seconds, against 42 to 77 for Haiku, and none was cut off.

- **As recorded, all three cases fail `format`, for one reason.** `S1` has `"months": {"current": ["all"], "prior": ["all"]}`, and the schema wants the string `"all"` or a list of months. This is a defect of `streams@3.1`: the prompt mentions `"all"` only in "never output `"all"` when `entries < 12`", and its example shows lists. The example of 3.0 showed `"all"` on a stream of a test case, and taking the test case out took the format with it.
- **With `["all"]` read as `"all"`, every other check passes: 32 of 32, 41 of 41 and 39 of 39.** Every stream, month, status and tie-out is right, and each note names its assumption.
- **The periods are paired correctly.** "Does the Jan P4 posting relate to the Dec P3 posting of 410000 in FY24, for example as a reversal, a settlement or a separate matter?", corroborated with "the entries of the month after the FY25 period end for the Dec P3 posting of 650000". This is problem 3 of section 5.1, which no Haiku run got right.
- **Two questions no earlier run asked:** whether freight posted by `EDI-FREIGHT` belongs in `Freight and distribution expense` or in `Inventory`, which `ACQ-POST` also uses; and whether the activity behind the new `P5` entry was recorded in FY24 through another source or account.

What the checks pass and a reader wouldn't, in the 26 questions: about half join two matters with a comma and "and"; 17 of 26 name an assertion, several loosely (`accuracy` and `existence` on who approved an entry, `cutoff` on who reviewed the December entry); 26 questions where the 3.0 run had 9; one `related_streams` entry with nothing behind it (`DM-JOURNAL` listing `CD-JOURNAL`). So the model and the limit settle the linking and the pairing, and the form of the questions is the prompt's to fix.

Next steps, as decided that day:

1. `streams@3.2`, in a new system version: say how `months` is written; one matter for each question, with no second clause after a comma; at most two questions for each trigger; `assertion` `null` unless the question is about a date, an account or a missing posting; a stream that started gets a question on how its entries are started and approved. Done: section 6.9.
2. Run it three times with Sonnet 5.5 and three times with Haiku 5.5 at the 40,000 limit, and 3.0 three times with each, so that versions and models are compared on more than one run. Not done. `runner experiment` can run an arm several times since 2025-11-25; the one experiment of `je-streams`, `ap-streams-scripted-repeat@1`, is a smoke check with scripted answers.

### 6.9 `streams@3.2` in `je-streams@3.3`, with Sonnet 5.5

[[artifacts/registry/prompts/streams/3.2|streams/3.2.md]] is `streams@3.1` with five changes, and [je-streams/3.3.yaml](../../artifacts/registry/systems/je-streams/3.3.yaml) is 3.2 with that prompt. The system is 3.3 because 3.2 already has a record with the old prompt, so from here the prompt's number and the system's differ by one.

| Change in `streams@3.2` | Why |
|---|---|
| `months` is the string `"all"`, a list of months, or `[]`; the prompt says "never `["all"]`" and "decide the months: do not list every month a stream could have posted in" | The defect of section 6.8, and the first Haiku run of section 6.6 |
| Each trigger names what to ask: a stream that started (what it records, how its entries are started and approved), stopped (why, with `completeness`), changed (what changed), a source with several streams (what it records, how its entries are started and approved), a pair of opposite direction (how the two relate, asked once) | "One to four questions" was read as three or four. The process question on a new stream was missed twice once the Accounts payable guidance had gone |
| A further question only when a cell points to it: a posting in the first or last month of a period points to `cutoff`, an other-side account that could hold another kind of item to `classification`. Fewest questions; at most four for a stream | 26 questions in the Sonnet run of 3.2 |
| One sentence, one question mark, one matter, with two examples of a second matter added after a comma | About half the questions of that run joined two matters |
| `assertion` is `null` for most questions, and each assertion is described by what the question must ask about | 17 of 26 questions named an assertion |

The mapping from trigger to question is general audit logic: a new stream raises what it is and how it is controlled, a stopped one raises completeness, a posting at a period end raises cutoff. It also matches what the answer key of these three cases expects, so a pass on them says less than a pass on a case the prompt was not written beside.

**The run** (`ap-streams-sonnet-claude-code@2`, record `runs/2025-11-23-ap-streams-v33-sonnet-medium`, run `20251124T005338Z-23a0ff`): 115 of 115 checks as recorded, with nothing set aside (33, 42 and 40), in 26 to 30 seconds a case.

| | Sonnet on 3.2 (`streams@3.1`) | Sonnet on 3.3 (`streams@3.2`) |
|---|---|---|
| Checks as recorded | 0 of 3 cases pass `format` | 115 of 115 |
| Questions | 26 | 20 |
| Questions that name an assertion | 17 | 6 |
| Questions with a second matter | about half | 1 |

Read against section 5.1:

- Each of the six assertions fits its question: three `cutoff` on a question about a date, two `completeness` on a stream that stopped, one `classification` on "which account does the item belong in: Accounts payable, Notes payable, or another account?".
- The periods are paired correctly again: January FY25 against December FY24, and December FY25 against "any entry after the period end". That question is the one that still holds two matters.
- No question rests on a premise the views don't show. "Given that" appears three times, each time before a cell or a row.
- Both new streams (`EDI-INVOICE`, `EDI-FREIGHT`) get the process question, and approvals go to `approver` or `system_owner`.
- One question is on a stream no trigger covers: `INS-VOUCHER`, unchanged, posts in January and is asked when its cover period starts. The first-month rule produced it.
- The two questions section 6.8 singled out are gone: freight in expense or in `Inventory`, and whether the new `Notes payable` activity was recorded another way in FY24. Fewer questions cost those two, in this run.
- A corroborating document is twice taken from a source or account name ("supplier rebate or return agreements" for `DM-REBATE`, "the insurance policy schedule" for `Prepaid insurance`).

This is one run. Step 2 of section 6.8 is still open, and so is a case on another account. `je-streams@3.4` is 3.3 with the posting user named in the view, the prompt and the output; it has run with scripted answers only.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 200, Overall Objectives of the Independent Auditor; ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; ISA 320, Materiality in Planning and Performing an Audit; and ISA 500, Audit Evidence. ^iaasb-2021-handbook
- IAASB (2025). [ISA 240 (Revised), The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements](https://www.iaasb.org/publications/isa-240-revised-auditor-s-responsibilities-relating-fraud-audit-financial-statements). Effective for audits of periods beginning on or after 15 December 2025. ^iaasb-2025-isa240
