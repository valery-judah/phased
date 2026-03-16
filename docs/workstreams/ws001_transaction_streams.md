# WS001. The transaction streams system, `je-streams`

`je-streams` is a one-phase system of the report helper. From the five views of the journal entries posted to one account, it names the transaction streams that post to the account and writes questions for the client about them. It is built, at version 3.4: the prompt [[artifacts/registry/prompts/streams/3.3|streams@3.3]], the output [transaction-streams@4](../../artifacts/registry/schemas/transaction-streams/4.yaml) and the input `je-population@3`, on the three cases of [`ap-streams@1.1`](../../artifacts/registry/testsets/ap-streams/1.1.yaml). Version 3.4 has run with scripted answers only. The last model run is of 3.3, with Sonnet 5.5 on 2025-11-23, and it passed every check (section 8).

It was proposed on 2025-11-23, after [[docs/workstreams/ws001_claude_phase_suggestions|Claude's suggestions]], [[docs/workstreams/ws001_copilot_phase_suggestions|Copilot's suggestions]] and [[docs/workstreams/ws001_economic_activity|the Acquisition and payment cycle cases]], and built the same day. How its prompt changed from 2.1 to 3.3, and why, is in [[docs/workstreams/ws001_prompt_refactor|the prompt refactor]]. The second system, `je-understanding`, sets the streams against what the auditor knew at planning ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]]), and every experiment since 2025-11-25 but one smoke check is on it. The words are those of [[docs/domain/domain-concepts|the domain concepts]].

## 1. Where the step sits in the audit

Before an auditor tests anything in an account, they understand it: which streams of transactions post to it, how each is started, recorded and processed, and what changed from the prior year. ISA 315 (Revised 2019) requires this understanding of the information system for each significant class of transactions ([[#^iaasb-2019-isa315|IAASB 2019]]). The risks of material misstatement are assessed from it. The procedures that respond to those risks come after: choosing items, requesting documents, vouching (ISA 330, in [[#^iaasb-2021-handbook|IAASB 2021]]).

The five views serve the first step. Each adds up the population one way, and one stream shows up in several of them. A document request for selected lines, as in Copilot's option A, belongs to the later step: the auditor picks the lines once the streams are understood and the risks assessed. The selection of December entries and entries of 500,000 USD or more in `ap-minimal-fy25@2` has no assessment behind it.

In the textbook by Arens et al., understanding the streams is the first step inside a transaction cycle, and Accounts payable belongs to the acquisition and payment cycle ([[docs/sources/arens-audit-workflow|how that book organizes an audit]]).

A transaction stream is one kind of business activity that posts to the account. Under the rule of `je-streams`, a stream is one journal source with its posting user, its other-side account, its posting pattern, its direction on the account and the months it posts in ([[docs/domain/domain-concepts|the domain concepts]], "Streams", sets this rule beside those of `je-understanding` and of the answer keys). The views hold no link between their rows, so the model infers the streams from amounts, counts and names that match across views.

## 2. The task

The phase receives `population.scope` and `population.views`, with no context and no lines. It writes one JSON object with two parts, one for each stage of the prompt.

**Stage 1, `streams`.** One entry for each stream, with these fields: `id`, `source`, `posting_user`, `other_side_account`, `posting_pattern`, `direction` (`debit` or `credit` on the account under audit), `totals_view`, `months` (for each period: `"all"`, a list of months, or `[]`), `amount` and `entries` (for each period), `status` and `inference_notes`. `totals_view` is `sources` when the stream's row in `sources` holds that stream alone, and `posting_patterns` when one source carries several streams that `posting_patterns` separates; `amount` and `entries` are copied from that row. `inference_notes` states only the assumptions the links rest on, such as a shared posting user or equal entry sizes behind the months.

| `status` | When |
|---|---|
| `unchanged` | both periods have postings, with the same amount and entries |
| `changed` | both periods have postings, with a different amount or count of entries |
| `started` | only the current period has postings |
| `stopped` | only the prior period has postings |

**Stage 2, `questions`.** Questions for the client, for each stream that started, stopped or changed, that is on a source with several streams, or that shares its other-side account with a stream of the opposite direction. Each trigger names what to ask. A further question only where a cell points to it: a posting in the first or last month of a period points to cutoff, and an other-side account that could hold another kind of item to classification. At most four questions for a stream. Each question has `stream`, `related_streams`, `topic` (`nature`, `process_and_controls`, `reason_for_change` or `related_stream`), `assertion` (`null` for most), `ask` (the role to ask), `question` and `corroborate_with` (the kind of document or data that would support the answer).

## 3. The cases and their answer key

The three cases of `ap-streams@1.1` are built from their `events.yaml` by [case_from_events.py](../../evaluation/forward/case_from_events.py) ([[docs/workstreams/ws001_economic_activity|the Acquisition and payment cycle cases]]). Each event is one activity of the company, and `events.yaml` is the case's answer key, which the model never sees. Version 1 of each case, in [`ap-streams@1.0`](../../artifacts/registry/testsets/ap-streams/1.0.yaml), has the same rows and numbers, with the view `preparers` and the column `preparer`.

The smallest case is `ap-minimal-fy25@2` ([bundle.json](../../data/cases/ap-minimal-fy25/2/bundle.json), [events.yaml](../../data/cases/ap-minimal-fy25/2/events.yaml)), in USD. Its right answer:

| Event | source | posting_user | other_side_account | posting_pattern | direction | months FY25 | months FY24 | FY25 | FY24 | status |
|---|---|---|---|---|---|---|---|---|---|---|
| `cash-disbursements` | CD-JOURNAL | SYS_AP | Cash in bank | P1 | debit | all | all | 1,200,000, 12 entries | 1,200,000, 12 entries | `unchanged` |
| `inventory-acquisitions` | ACQ-JOURNAL | J.MILLER | Inventory | P2 | credit | Apr, Oct | Apr, Oct | 1,000,000, 2 entries | 1,000,000, 2 entries | `unchanged` |
| `edi-equipment-acquisition` | EDI-INVOICE | SYS_AP | Equipment | P3 | credit | Dec | none | 3,000,000, 1 entry | none | `started` |
| `purchase-returns` | DM-JOURNAL | R.SINGH | Purchase returns and allowances | P4 | debit | none | Mar, Sep | none | 600,000, 2 entries | `stopped` |

What the model has to work out, since the views hold no link between their rows:

- **Posting users.** SYS_AP, with 4,200,000 in 13 entries in FY25, is two streams: CD-JOURNAL (1,200,000, 12 entries) and EDI-INVOICE (3,000,000, 1 entry). In FY24 it's CD-JOURNAL alone. J.MILLER and R.SINGH each match one source by amount and count.
- **Other-side accounts and posting patterns.** Each posting pattern names its other-side account in its `accounts`, such as `Dr Equipment / Cr Accounts payable`, so a posting pattern links to an other-side row by name, and a source links to one by amount. The link by name holds because every entry in these cases posts to two accounts. In a ledger export an entry can post to several accounts on the other side: its posting pattern names them, and `osje` splits the entry's amount among them. Such a posting pattern matches several other-side rows, and none of them by amount.
- **Months.** They come from `trend`: December holds 3,100,000 in FY25 against 100,000 in FY24, April and October hold 600,000 in both years, and FY24's March and September hold 400,000. These fit the sources in one way only, if cash disbursements are 100,000 every month: 12 entries for 1,200,000, and no month holds less than 100,000. The views don't show that disbursements are even, so the months are an inference, and `inference_notes` says so.

The other two cases add what this one lacks. In `ap-changed-fy25@2`, in GBP, streams that recur with a new amount are `changed` (CD-BATCH, 960,000 in FY24 and 1,320,000 in FY25, 12 entries in each), and two posting users each post through two sources. In `ap-multi-stream-fy25@2`, in USD, one source, `MANUAL-JE`, carries three streams that only `posting_patterns` separates (`P3`, `P4` and `P5`), so their `totals_view` is `posting_patterns`; `P3` credits and `P4` debits the same other-side account, `Repairs and maintenance`.

In version 1.0 of the system the answer was a Markdown table with no direction, `linked_by` in place of `inference_notes`, and `recurring` in place of `unchanged`, with no `changed`. The scripted answer of [ap-minimal-scripted/1.yaml](../../artifacts/run-manifests/ap-minimal-scripted/1.yaml) is the table above in that format, on `ap-minimal-fy25@1`.

## 4. What the prompt says

What [[artifacts/registry/prompts/streams/3.3|streams@3.3]] tells the model, so its answer doesn't mislead an auditor. Why each rule came in is in [[docs/workstreams/ws001_prompt_refactor|the prompt refactor]].

- The amounts are gross activity: the sum of the absolute debit and credit postings. A payment adds to every total, though it reduces the payable. The direction is in the `accounts` text of the stream's posting pattern.
- The views hold no link between their rows, and they show the posting user only: not who approved an entry, who owns the process, or whether a person or a system keyed it.
- `amount` and `entries` are copied from one row. Every number in a note, a question or `corroborate_with` is one cell of the views. The model never writes a sum, a difference or a share it worked out, even one it used to link rows, such as 1,200,000 + 3,000,000 = 4,200,000.
- An empty amount means the row has no postings in that period. It's what makes a stream `started` or `stopped`.
- What a stream is as business, such as "returns of damaged goods", isn't stated as fact. A question may name a possible reading, beside another one. A source or posting user isn't called manual, automated, a person or a system from its name.
- No size words: with no threshold given, no amount is called large, small or significant. Materiality is the auditor's.
- No conclusion about misstatement, controls or fraud: those conclusions are the auditor's.
- A question asks one matter, with one question mark. The first question on a stream is open. A question that names a reading names at least two side by side, and no question rests on a premise the views don't show.
- Streams on both sides of a period end: a posting in the first month of the current period is set against the last month of the prior period. A posting that would answer the current period's last-month posting falls after the period end, outside the population, so the question asks for the following month's entries.

## 5. How the answer is checked

Code reads the answer into a type and compares it with the views and with `events.yaml`. No model judges the answer. The checks are in [streams.py](../../evaluation/evals/streams.py), which reads the answers of every version of `je-streams`. For a judging they run as the deterministic evaluator `streams@1` ([evaluators.py](../../evaluation/evals/evaluators.py)), the one evaluator of the evaluator set [streams-checks@1](../../artifacts/registry/evaluator-sets/streams-checks/1.yaml), which reads answers in `transaction-streams@4`. For each event, code works out the stream it should be found as: its source and posting user, the account on the other side of Accounts payable, the posting pattern whose `accounts` is the event's debit and credit, its direction, and the months of its dates in each year.

| Check | Passes when |
|---|---|
| `format` | the answer matches the output schema. If it doesn't, nothing else is checked |
| `event found once` | exactly one stream has the event's source, and on a source with several events, its posting pattern |
| `rows` | the stream's posting user, other-side account, posting pattern, `totals_view` and direction are the event's, character for character |
| `months` | the stream's months in each year are the months of the event's dates |
| `status` | the status follows from the event's dates and amounts |
| `topic and assertion` | each topic or assertion the answer key expects of the stream (its `audit_focus`) is named by a question on the stream, or by one that lists it in `related_streams` |
| `no other stream` | every stream of the answer matches an event |
| `numbers in the table` | each amount and count equals the cell of the stream's row in its `totals_view`, exactly: the cited value check, since the field names the cell |
| `tie-out` | for each row of `sources`, `posting_users`, `osje` and `posting_patterns`, in each period, the streams that name the row add up to its cells. It needs no answer key |
| `numbers in the text` | each number in a note, a question or `corroborate_with` is a cell of the views: the input check, since the text names no cell. The kind isn't compared |
| `questions` | each stream that a trigger of section 2 selects has a question, and every stream a question names exists |
| `one question each` | each question has one question mark |
| `questions per stream` | no stream has more than four questions |
| `related stream named` | a question whose topic is `related_stream` lists a stream in `related_streams` |

A case with no `events.yaml` gets the checks that need no answer key.

What no check reads:

- whether a sentence says something true about the cells it cites. The input check passes a number the model worked out when it also happens to be a cell: in `ap-minimal-fy25@2`, 4,200,000 less 3,000,000 is 1,200,000, which is CD-JOURNAL's amount. Only numbers written by code close that gap ([[docs/workstreams/ws001_numbers_by_code_suggestion|numbers written by code]]);
- whether a question asks one matter: two matters joined by a comma pass the one question mark;
- whether a business reading is stated as fact, or a question rests on a premise the views don't show. A person reads for these. For `je-understanding`, LLM judges ask some of these rules ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]); `je-streams` has none.

## 6. The files and the versions

| File | What |
|---|---|
| [je-streams/3.4.yaml](../../artifacts/registry/systems/je-streams/3.4.yaml) | the system: one phase, `streams`, which receives `population.scope` and `population.views`, with the prompt `streams@3.3`, the output `transaction-streams@4` and a limit of 40,000 output tokens |
| [[artifacts/registry/prompts/streams/3.3\|streams/3.3.md]] | the prompt: the task of section 2 and the rules of section 4 |
| [transaction-streams/4.yaml](../../artifacts/registry/schemas/transaction-streams/4.yaml) | the output schema |
| [scripted/8.yaml](../../artifacts/registry/models/scripted/8.yaml) and its answers in `scripted/8/` | the scripted answers on the three cases of `ap-streams@1.1`, no model call |
| [ap-streams-scripted/4.yaml](../../artifacts/run-manifests/ap-streams-scripted/4.yaml) | the smoke check: `je-streams@3.4` with `scripted@8` |
| [ap-streams-sonnet-claude-code/3.yaml](../../artifacts/run-manifests/ap-streams-sonnet-claude-code/3.yaml) | `je-streams@3.4` with Sonnet 5.5; no record of it yet |
| [ap-streams-scripted-repeat/1.yaml](../../evaluation/experiments/ap-streams-scripted-repeat/1.yaml) and its judging [ap-streams-scripted-repeat-checks/1.yaml](../../evaluation/judgings/ap-streams-scripted-repeat-checks/1.yaml) | the smoke check of `runner experiment` and of judging: three runs of `ap-streams-scripted@4`, judged by `streams-checks@1` |
| [streams.py](../../evaluation/evals/streams.py), [test_streams.py](../../evaluation/evals/tests/test_streams.py) | the checks of section 5, and their tests |

The smoke check, from `execution/runner/`, ends with `capture: complete`; then the checks run on its record, from `evaluation/evals/`:

```bash
task runner:run -- ap-streams-scripted@4 --into <name>
task eval:streams -- ../../runs/<name>
```

The versions. Each is a file in [artifacts/registry/systems/je-streams/](../../artifacts/registry/systems/je-streams/), and each names its prompt in [artifacts/registry/prompts/streams/](../../artifacts/registry/prompts/streams/).

| Version | Prompt | Output | What changed |
|---|---|---|---|
| 1.0 | `streams@1.0` | a Markdown table | the first version: statuses `recurring`, `started`, `stopped`; a limit of 6,000 output tokens |
| 2.0 | `streams@2.0` | `transaction-streams@1` | JSON; the four statuses of section 2; a source can carry several streams (`totals_view`) |
| 2.1 | `streams@2.1` | `transaction-streams@1` | a limit of 16,000 output tokens, for models that think at medium effort |
| 3.0 | `streams@3.0` | `transaction-streams@2` | two stages; `direction`; `inference_notes` in place of `linked_by`; questions on manual journal sources and on pairs of opposite direction; `related_streams`; `audit_focus` tags |
| 3.1 | `streams@3.1` | `transaction-streams@3` | a question asks one matter, with one `topic`, at most one `assertion`, `ask` and `corroborate_with`; no source read as manual from its name; the rule for streams on both sides of a period end; no figure of a test case in the prompt |
| 3.2 | `streams@3.1` | `transaction-streams@3` | a limit of 40,000 output tokens |
| 3.3 | `streams@3.2` | `transaction-streams@3` | how `months` is written; what each trigger calls for; one matter for each question; `assertion` `null` for most questions |
| 3.4 | `streams@3.3` | `transaction-streams@4` | the posting user: the view `posting_users` (`je-population@3`) and the field `posting_user`, on `ap-streams@1.1`. Versions 1.0 to 3.3 read `je-population@1`, with the view `preparers`, on version 1 of the cases |

## 7. What the other proposals became

| Proposal | What it became |
|---|---|
| Claude's open assessment, a one-phase system that describes what the data shows ([[docs/workstreams/ws001_claude_phase_suggestions\|Claude's suggestions]]) | Replaced by this system: "describe what the data shows" has no answer to check. Kept: the `kind` of each column in the population's schema, the cited value check, and the rules on gross activity, size words and conclusions. No check compares a number's kind: a count that equals an amount cell passes. Dropped: the rounding tolerance. Numbers match exactly |
| New and stopped rows, the minimal task of the economic activity page as written on 2025-11-23 (git keeps that text) | The `status` of a stream. It needs less code, since nothing is linked, and a filter does the same job without a model |
| Copilot's option A, the document request for each line ([[docs/workstreams/ws001_copilot_phase_suggestions\|Copilot's suggestions]]) | A later step: for the streams that need it, which items to pick and which documents to request, from `lines`. Not built. Three corrections apply: authorization is a control objective and not a financial statement assertion; an invoice with no purchase order is a question for the client, and calling it a control breakdown is an audit conclusion; a misclassification needs invoice descriptions, which no case holds |
| Copilot's option B, the three-way match of purchase order, invoice and entry | Not built. The lines of the cases hold the numbers of the purchase order, the receiving report and the invoice, and the simulated case has a vendor table, `vendors.json`; no case holds the documents themselves |

## 8. The model runs

Every model run of `je-streams` was on 2025-11-23, through isolated Claude Code calls. Their records were in `runs/` then and are no longer there, so the numbers below are as written that day. A count of checks is the count of results [streams.py](../../evaluation/evals/streams.py) prints for a run, one for each check and, for most checks, one for each stream, with the checks of that day's version.

| Version | Run manifest | Model | Record and run | Checks passed |
|---|---|---|---|---|
| 1.0 | `streams-haiku-claude-code@1`, now `ap-minimal-haiku-claude-code@1` | Haiku 5.5 | `runs/2025-11-23-streams-haiku`, `20251123T185932Z-3ba6aa` | 24 of 24 |
| 2.1 | `ap-streams-haiku-claude-code@3` | `haiku-5.5-claude-code@2`, medium effort | `runs/2025-11-23-ap-streams-v21-haiku-medium`, `20251123T235002Z-740bfe` | 84 of 84 (24, 31 and 29) |
| 3.0 | `ap-streams-haiku-claude-code@4` | the same | `runs/2025-11-23-ap-streams-v3-haiku-medium`, `20251124T001022Z-13b030` | 94 of 94 (26, 35 and 33) |
| 3.1 | `ap-streams-haiku-claude-code@5`, three runs | the same | `runs/2025-11-23-ap-streams-v31-haiku-medium` (`20251124T002506Z-1e28fb`), `-2` (`20251124T002930Z-cf9077`) and `-3` | of nine answers, five could be checked: 33 of 33, 41 of 42, 35 of 40, 32 of 33 and 38 of 41. Two were lost by the runner of that day, one was cut off at the limit, and one was invalid JSON |
| 3.2 | `ap-streams-sonnet-claude-code@1` | `sonnet-5.5-claude-code@1`, medium effort | `runs/2025-11-23-ap-streams-v32-sonnet-medium`, `20251124T004929Z-f36d3d` | every case fails `format`, for one defect of the prompt; with it set aside, 32 of 32, 41 of 41 and 39 of 39 |
| 3.3 | `ap-streams-sonnet-claude-code@2` | the same | `runs/2025-11-23-ap-streams-v33-sonnet-medium`, `20251124T005338Z-23a0ff` | 115 of 115 (33, 42 and 40) |

Version 2.0 ran with Haiku 5.5 too (`ap-streams-haiku-claude-code@1` and `@2`); at medium effort its answers needed more than its 6,000 output tokens, which is why 2.1 has 16,000. What the runs from 2.1 on show, and what reading their questions found, is in [[docs/workstreams/ws001_prompt_refactor|the prompt refactor]] and [[docs/workstreams/ws001_v21_vs_v30_comparison|the comparison of 2.1 and 3.0]].

Version 3.4 has scripted answers only. On 2025-11-26 its scripted run (`ap-streams-scripted@4`, record `runs/refs-typed-streams`, run `20251126T033154Z-fdaff0`) passed 115 of 115 (33, 42 and 40), and the three runs of the experiment `ap-streams-scripted-repeat@1`, judged by `ap-streams-scripted-repeat-checks@1`, give PASS on every check of every case.

**The first run, of 1.0.** One phase, answered in 28 seconds, capture complete. The case has been rebuilt since, with the events of section 3, so the sources the answer names, ZX-IMPORT and AP-INVOICE, aren't in `ap-minimal-fy25@1` now. Haiku found the four streams with the right rows, months and status, every number in its table is its cell and every number in its text is a cell, and it asked about the stream that started and the one that stopped. It stated no business reading as fact: its question on ZX-IMPORT asks what the source records and whether its entry belongs to FY25. Reading the answer finds two mistakes the checks pass:

| Mistake | Why the checks pass it |
|---|---|
| S1's `linked_by` says each of the twelve FY25 months holds 100000 in `trend`. Apr and Oct hold 600,000 and Dec 3,100,000 | 100000 is a cell, so the input check passes it. Nothing checks what a sentence says about a cell |
| The streams aren't in the order of `sources`, as the prompt asks: ZX-IMPORT is S2 and AP-INVOICE S3 | The checks match streams by source and don't check their order |

The order is a rule of form, and code could check it; no check does yet. The false sentence about the months needs a person, or a check that a sentence's claim about the cells it names is true.

## Open

- **No model run of 3.4.** `ap-streams-sonnet-claude-code@3` is written and has not run.
- **One run for each version.** No version has run several times with one model, so chance and the prompt can't be told apart on these runs. The step proposed in [[docs/workstreams/ws001_prompt_refactor|the prompt refactor]] (section 6.8): each version three times with Sonnet 5.5 and with Haiku 5.5. `runner experiment` can now do this.
- **No case on another account.** Every case of `ap-streams` is on Accounts payable, and the earlier prompts were tuned on them.
- **No column that says an entry is manual.** A source with one unchanged stream gets no question, since no trigger reads the name of a source.
- **The tie-out and a statement of what wasn't assessed** are not written into the answer. The tie-out is a check only. The engine has no step that runs code before or after a phase ([phased.py](../../execution/engine/phased.py)).
- **What makes one stream** differs between `je-streams`, `je-understanding` and the answer keys ([[docs/domain/domain-concepts|the domain concepts]], "Open").
- **The order of the streams** is a rule of the prompt that no check reads.

## References

- IAASB (2019). [ISA 315 (Revised 2019): Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 330, The Auditor's Responses to Assessed Risks. A revision of ISA 330 was proposed in August 2025. ^iaasb-2021-handbook
