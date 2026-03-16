# WS001. The views `source_patterns` and `source_users`: how code builds them, and how the model and the auditor use them

The two views that code adds to the simulated case, `source_patterns` and `source_users`: what they hold, how [je_population.py](../../evaluation/forward/je_population.py) builds them, how the prompt [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]] of `je-understanding@3.3` has the model read them, and how an auditor can use them at planning and after. Both views are built, and every version of the simulated case since version 6 has them; no other case does. Whether pwcHalo offers such views isn't known.

The examples are from version 10 of the simulated case ([bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json), [answer_key.json](../../data/cases/ap-fictitious-vendor-fy25/10/answer_key.json)), described in [[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]], with version 5 for the earlier grain (section 5). Amounts are gross activity in GBP: the sum of absolute debit and credit postings to Accounts payable. The words are those of [[docs/domain/domain-concepts|the domain concepts]]. Rewritten on 2025-11-26.

## 1. Why the two views exist

Five of a case's views each add the postings up by one attribute: `sources`, `posting_users`, `osje` (the other-side account), `trend` (the month) and `posting_patterns`. They share no key. So they can't say which source, posting user and posting pattern go together. In version 10:

- `sources` has `AP-NONPO` at 2,196,958 and `posting_patterns` has `P4` (Dr Repairs and maintenance / Cr Accounts payable) at 884,536. Nothing in the five views says that all of `P4` came through `AP-NONPO`.
- `posting_users` has `T.BAKER` at 3,297,262. Nothing says how much of it came through `AP-NONPO`, how much through `DM-JOURNAL`, and that some came through `ACQ-MATCH`, the source of the automated match.

`je-streams` infers such links from amounts and counts that match across the views. That is the hardest part of its task and the least like an auditor's work: an auditor with the ledger would filter it by two attributes. The case generator has every entry, so code builds the two-attribute tables exactly, and the model's work goes to what code can't do: reading the rows against last year's understanding and management's statements, which are text ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], section 3).

The two views answer two questions:

- **`source_patterns`: what posts to the account, and how much did it change?** One row per journal source and posting pattern. It is the grain at which a change is set against the threshold, and from which the model builds streams.
- **`source_users`: who posted through each source?** One row per journal source and posting user. It is judged against the posting users each prior stream names, whatever the amount.

A case built from `events.yaml` by [case_from_events.py](../../evaluation/forward/case_from_events.py) has neither view.

## 2. The names

In code, data and prompts the view by journal source and posting pattern is `source_patterns`, and one of its rows is a source pattern: `SP1`, `SP2` and so on, in the column `source_pattern`. Its pair is `source_users`, with rows `U1`, `U2`. Each is named after what it groups by, as the five views are. In versions 1 to 9 of the case, and in the systems up to `je-understanding@3.2`, the files call the first view `combinations`, with rows `C1`, `C2`.

To an auditor, a source pattern is a posting path: the journal source the entries come through and the accounts they post to. `SP4` is the path from `AP-NONPO` to Repairs and maintenance. Said alone, a posting path can be read as the source only, as in [[docs/workstreams/ws001_naming_streams|the naming note]], so a text for an auditor names both ends: the source and the accounts. A stream is one business activity and can take several paths: the service invoices (`PS1`) take four, `SP2` to `SP5`, one for each expense account. Neither "source pattern" nor "posting path" is a term of the auditing standards. ISA 315 asks the auditor to understand how transactions are initiated, recorded and processed and how they flow into the general ledger ([[#^iaasb-2019-isa315|IAASB 2019]]). The stream is the closer match to that flow, and a source pattern is the part of it that the ledger shows.

## 3. What each view holds

`source_patterns` has one row for each journal source and posting pattern that have entries together. Its grain, as the view states it: "one journal source and one posting pattern that have entries together".

| Column | Holds |
|---|---|
| `source_pattern` | the row's id: `SP1`, `SP2` and so on |
| `source` | the journal source |
| `posting_pattern` | the posting pattern's id in `posting_patterns`, such as `P4`; its accounts are there |
| `months_fy25`, `months_fy24` | the months of the period the row posts in: `all`, or the list of months, such as `["Jan", "Apr", "May"]`; `null` when none. Version 8 and earlier write the list as one text, `"Jan, Apr, May"` |
| `amount_fy25`, `amount_fy24` | gross activity in each period; `null` when none |
| `amount_change` | `amount_fy25` less `amount_fy24`, a missing amount counted as 0 |
| `entries_fy25`, `entries_fy24` | the number of entries in each period |

Version 10 in full:

| Row | Source | Pattern (accounts) | FY25 | FY24 | Change | Entries FY25 / FY24 |
|---|---|---|---|---|---|---|
| `SP1` | `ACQ-MATCH` | `P1` Dr Inventory | 17,384,854 | 15,732,822 | 1,652,032 | 601 / 560 |
| `SP2` | `AP-NONPO` | `P2` Dr Freight and distribution expense | 278,806 | 284,217 | -5,411 | 36 / 27 |
| `SP3` | `AP-NONPO` | `P3` Dr Professional fees | 590,570 | 610,375 | -19,805 | 85 / 85 |
| `SP4` | `AP-NONPO` | `P4` Dr Repairs and maintenance | 884,536 | 496,880 | 387,656 | 83 / 64 |
| `SP5` | `AP-NONPO` | `P5` Dr Utilities | 443,046 | 447,684 | -4,638 | 65 / 64 |
| `SP6` | `CD-RUN` | `P6` Cr Cash in bank | 19,366,419 | 17,375,850 | 1,990,569 | 864 / 791 |
| `SP7` | `DM-JOURNAL` | `P7` Cr Purchase returns and allowances | 129,189 | 108,922 | 20,267 | 23 / 20 |

The other side of `P1` to `P5` is Cr Accounts payable, and of `P6` and `P7` Dr Accounts payable. Every row but `SP7` posts in all months of both periods.

`source_users` has one row for each journal source and posting user that have entries together. It has the amounts and the entry counts of both periods, and no months and no `amount_change`.

| Row | Source | Posting user | FY25 | FY24 | Entries FY25 / FY24 |
|---|---|---|---|---|---|
| `U1` | `ACQ-MATCH` | `K.NOVAK` | 125,591 | null | 3 / null |
| `U2` | `ACQ-MATCH` | `SYS_MATCH` | 15,214,563 | 15,732,822 | 522 / 560 |
| `U3` | `ACQ-MATCH` | `T.BAKER` | 2,044,700 | null | 76 / null |
| `U4` | `AP-NONPO` | `K.NOVAK` | 1,073,585 | 923,977 | 127 / 124 |
| `U5` | `AP-NONPO` | `T.BAKER` | 1,123,373 | 915,179 | 142 / 116 |
| `U6` | `CD-RUN` | `SYS_PAY` | 19,366,419 | 17,375,850 | 864 / 791 |
| `U7` | `DM-JOURNAL` | `T.BAKER` | 129,189 | 108,922 | 23 / 20 |

Both views are built from the same postings as the five views, so their totals agree: the rows of `source_patterns` for `AP-NONPO` add up to its row in `sources` (2,196,958), and the rows of `source_users` for `T.BAKER` add up to its row in `posting_users` (3,297,262). [check_bundles.py](../../evaluation/forward/check_bundles.py) checks that every view adds up to the same total in each period. It doesn't check the totals of one source or one posting user.

## 4. How code builds them

The simulation ([case_from_scenario.py](../../evaluation/forward/case_from_scenario.py)) runs a company day by day and keeps its ledger. [outputs.py](../../evaluation/forward/ap_simulation/outputs.py) turns each entry that posts to the account into a `Posting`: its date, source, posting user, the accounts it debits and credits, and its gross amount. It takes the entries of both periods and sorts the postings by source, posting user and other-side account, so the order of the rows, and with it their ids, doesn't depend on the order of posting. Then `population(..., with_source_views=True)` in [je_population.py](../../evaluation/forward/je_population.py) builds the five views and adds the two.

Every view is built by one function, `view()`. It takes a key for each posting, adds the amounts and counts the entries for each key and period, and writes a row per key in the order in which the sorted postings first show that key. A key with no posting in a period gets `null` there.

`source_patterns()`:

1. Adds up by the key (source, accounts), where accounts is the Dr/Cr text of the posting pattern.
2. Collects, for each key and period, the months its postings fall in. Twelve months are written `all`; fewer are written as a list in calendar order. A list in a cell needs the schema [je-population@5](../../artifacts/registry/schemas/je-population/5.yaml): a cell of `je-population@4` can't hold one.
3. Looks up the id of the posting pattern (`P1`, ...) by its accounts in `posting_patterns`.
4. Writes `amount_change` as the current amount less the prior one, with a missing amount counted as 0.
5. Numbers the rows `SP1`, `SP2`, ... by their place.

`source_users()` adds up by the key (source, posting user) and numbers the rows `U1`, `U2`, ... by their place. It writes no months and no change.

An id is only a place in one bundle. Two runs of the company, such as the one with the scheme and the one without, can number the same row differently. So code that compares two populations names a row by what it is: `row_name` in [outputs.py](../../evaluation/forward/ap_simulation/outputs.py) names a row of `source_patterns` by its source and accounts (`AP-NONPO / Dr Repairs and maintenance / Cr Accounts payable`) and a row of `source_users` by its source and posting user (`ACQ-MATCH / T.BAKER`). The answer key uses these names to say what the scheme added to each cell, and to find which simulated activities a row's change came from.

The case's context names the grain too. The parameter `investigation_threshold` (100,000 GBP) has the purpose "A change in a row of source_patterns between the periods of this amount or more needs an explanation, unless an analytical expectation or a known event covers it." The amount is a guess: an engagement team sets its threshold from performance materiality, and the case sets no materiality.

## 5. How the grain changed in version 6

In versions 1 to 5 the view, `combinations` in those files, had one row per source, posting user and posting pattern, and there was no `source_users`. Version 10 can't show this grain, so the example is from version 5, which had 11 rows. The service invoices posted to Repairs and maintenance were two of them:

| Version 5 | Source | Posting user | Pattern | Change | What the simulation put in the change |
|---|---|---|---|---|---|
| `C4` | `AP-NONPO` | `K.NOVAK` | `P4` | 237,907 | the scheme 220,010; routine business 17,897 |
| `C8` | `AP-NONPO` | `T.BAKER` | `P4` | 149,749 | the lift contract 201,750; routine business -52,001 |

The two add up to 387,656, the change of `SP4` in version 10. The split by posting user mixed two questions:

- **How much did the stream change?** The clerks cover for each other on leave ([routine.py](../../evaluation/forward/ap_simulation/routine.py), `ServiceVouchers`), so some of a vendor's invoices move from one clerk's row to the other's. A row of one clerk held a slice of a stream, and whether that slice reached the threshold depended in part on who was away when. The known event `K1` had to say which clerk entered the lift contract's invoices ("T.BAKER enters its invoices."), or it couldn't speak of a row at all.
- **Who posted through the source?** That question has no threshold. A user the prior stream doesn't name needs a question whatever the amount.

So version 6 split the view in two, and the split holds today. `source_patterns` groups by source and posting pattern, where the change is set against the threshold. `source_users` groups by source and posting user, where the posting users are checked against what was understood. `K1` no longer names a clerk. Every number of the five views stayed the same, since the company and its seed didn't change. The runs on each version are in [[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], section 6.

The split has a cost. In version 5 the scheme sat alone on K.NOVAK's row, which no known event spoke of, so its change was `not_covered`. From version 6 it sits in the same row as the lift contract, and the views can no longer tie the part of the rise that `K1` doesn't account for to one clerk (section 10).

## 6. How the model uses them

The system [je-understanding@3.3](../../artifacts/registry/systems/je-understanding/3.3.yaml) gives the model the population and a context of [audit-context@3](../../artifacts/registry/schemas/audit-context/3.yaml): last year's process narratives as prior streams (`PS1` to `PS4`), last year's controls (`CTL1`, `CTL2`), users and roles (`USR1` to `USR6`), the budget as an analytical expectation (`AE1`), what management told the auditor as known events (`K1`, `K2`), and `investigation_threshold`. The prompt [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]] tells it to work from `source_patterns` for the streams and their changes, to use `source_users` to check which posting users posted through each source, and to use `posting_patterns` and `trend` to read a pattern's accounts or a month. It writes four parts.

**Streams.** When one prior stream names a journal source, its stream holds every row of `source_patterns` with that source. Every row is in exactly one stream. In version 10, `PS1` describes the service invoices, so its stream holds `SP2` to `SP5`: one source and four expense accounts. Four fields set the stream against its prior stream: `activity` (`active`, `new` or `gone`); `accounts_fit`, whether every current-period row posts to an account the prior stream names; `users_fit`, whether every current-period row of `source_users` on the source has a posting user the prior stream names; and `unexpected_source_users`, the `U*` rows that don't. Amounts don't change these fields. They belong to the changes.

**Changes.** Every row of `source_patterns` whose `amount_change` is at or over the threshold, up or down, and no other row. Rows of `source_users` never go in `changes`. Code has written `amount_change`, so the model compares a given number with the threshold and does no subtraction. For each change the model says what in the context covers it:

| Coverage | When |
|---|---|
| `covered` | an analytical expectation or a known event speaks of the row, states an amount for the current period, and `amount_change` differs from that amount by less than the threshold |
| `partly_covered` | an item speaks of the row, and `amount_change` differs from the amount it states by the threshold or more, above or below; or it states no amount, or only a rate |
| `not_covered` | nothing in the context speaks of the row |

A known event covers only the rows it names: `K1` names Repairs and maintenance, so it speaks of `SP4` and of no other row of the same stream. The budget (`AE1`) is a rate for a whole stream: it covers a stream of one row at most as `partly_covered`, and no single row of a stream of several. The payment run's row (`SP6`) follows the rows of the vouchers it pays, and the model names `PS4` and those rows in `covered_by`.

**Questions.** A question for each change that isn't `covered`. For each stream with unexpected posting users, a question on how their entries were started and approved, and, when `users_and_roles` describes the expected posting user as automated, a second question on why that user didn't record them. A question for each stream with unexpected accounts, for each known event that changes who can do what (naming the control it affects and that user's current-period rows of `source_users`), and for each stream that is new or gone. A question names a row of `source_patterns` by its source and account, or a row of `source_users` by its source and posting user, with its cells, and lists the ids in `about`.

**Numbers.** Every number the model writes is a cell of the views or a number the context states, copied as it is written there. It writes no computed number. To set a change against a stated amount, it names both numbers and says whether they differ by less than the threshold, or by that much or more; it doesn't write the difference.

The model doesn't say what a row is in the business beyond what the context says, doesn't call a user a person or a system beyond what `users_and_roles` says, and draws no conclusion on misstatement, fraud or controls. A row tells it which source and posting pattern go together, and the context tells it what was understood last year and what management said. It reads one against the other; the auditor decides what follows.

## 7. How the auditor uses them

The helper's answer is a draft of planning work. The auditor reviews it, assesses the risks and decides the response. The two views serve that work in five ways.

**Updating the understanding of the flows of transactions.** ISA 315 (Revised 2019) asks the auditor to understand the information system, including how transactions are initiated, recorded and processed and how they flow into the general ledger ([[#^iaasb-2019-isa315|IAASB 2019]]). `source_patterns` is a map of the posting paths into one account: each row ties a journal source to the accounts it posts to, with its months and its size in both periods. Set against last year's understanding, it shows which streams are as understood, which are new or gone, and which post to accounts the understanding doesn't name. The streams the model writes are the auditor's update of that understanding, in draft.

**Comparing the two periods at planning.** Analytical procedures are one of the risk assessment procedures of ISA 315. At planning, a comparison of this year with last at the grain of `source_patterns` points to the rows the auditor needs an explanation for. ISA 315 sets no threshold for this. The threshold is the engagement team's choice, borrowed from the idea in ISA 520 of a difference from the expected amount that is acceptable without further investigation, which ISA 520 sets for substantive analytical procedures ([[#^iaasb-2021-handbook|IAASB 2021]]). So a change in `changes` is a matter to ask about. It isn't evidence of a misstatement, and a row under the threshold isn't evidence that nothing changed.

**Corroborating management's explanations.** A known event is an inquiry of management. It can explain a change, and it isn't evidence that the explanation is right. When `covered_by` names a known event, `corroborate_with` says what would support it, such as the contract and its invoices. `partly_covered` tells the auditor that part of the change is outside what management said, and the question asks what is behind that part.

**Checking who posted through each source.** `source_users` shows, for each source, the user accounts that posted through it. The auditor compares them with the prior streams and with `users_and_roles`. A person posting through a source whose posting user `users_and_roles` describes as automated (`USR1`, SYS_MATCH) means the automated process didn't post those entries. If the auditor plans to rely on that control, ISA 330 asks for evidence that it operated throughout the period of reliance, so the weeks it didn't run need their own answer ([[#^iaasb-2021-handbook|IAASB 2021]]). The same row bears on journal entry testing: the application material of ISA 240 lists entries made by people who don't usually make journal entries among the characteristics of inappropriate ones ([[#^iaasb-2021-handbook|IAASB 2021]]). The check is by role, whatever the amount, which is why `source_users` has no threshold.

**Drilling down to the lines.** A row's id is a reference the working paper can cite, and the move from a row to the entries behind it is a drill down ([[docs/domain/domain-concepts|the domain concepts]], moving between levels). The lines in a bundle are a selection, so how far the auditor can drill depends on the selection's rules. In version 10 the lines hold every FY25 voucher without a purchase order, so the 83 FY25 lines of `SP4` are all there and add up to its 884,536. Of the 79 entries the clerks posted by hand through `ACQ-MATCH` (`U1` and `U3`), only the 6 for vendors created in FY25 are in the lines. To vouch the hand-posted entries, the auditor needs a new selection: every `ACQ-MATCH` entry with a posting user other than `SYS_MATCH`. That is Phase II work, a substantive test of transactions or a test of controls, and the helper doesn't do it.

## 8. How the answer key and the evaluators read an answer

`answer_key` in [planning.py](../../evaluation/forward/ap_simulation/planning.py) writes the `planning` part of the case's answer key from the simulated activities, which say what each one posts through and who posts it (`posts_through`, `posted_by`):

| Key | What it holds | Version 10 |
|---|---|---|
| `prior_stream_of` | for each row of `source_patterns`, the prior stream of the activity that posts through its source | `SP2` to `SP5` under `PS1` |
| `streams` | each expected stream in table order, with its `prior_stream`, `source_patterns`, `activity`, `accounts_fit`, `users_fit` and `unexpected_source_users` | the stream of `PS3` holds `SP1`, is `active`, and has `unexpected_users`: `U1`, `U3` |
| `changes` | for each row at or over the threshold: `amount_change`, what each simulated activity added to it (`by_label`), its coverage, and the known events that speak of it | `SP1` `not_covered`; `SP4` `partly_covered` by `K1`; `SP6` `follows` |
| `needs_question` | the changes that aren't `covered` (other than `follows`), the unexpected posting users, the automated role of their source, and each known event about a control, with that control and the user's current-period rows | `SP1`, `SP4`, `U1`, `U3`, `USR1`, `K2`, `CTL2`, `U4` |

The coverage in the key follows the prompt's rule. A known event speaks of a row when the account it names is the row's other-side account, and a known event in the simulation carries that account and its amount as fields, so the key needs no reading of text. `by_label` is there for a person reading the key: it shows, for `SP4`, that routine business fell by 34,104 while the lift contract added 201,750 and the scheme 220,010. No evaluator reads it.

The deterministic evaluator `understanding@1` ([understanding.py](../../evaluation/evals/understanding.py)) reads an answer against the case's bundle and this key. Besides `format`, its checks are:

| Check | Fails when |
|---|---|
| `rows` | a row of `source_patterns` is in no stream or in two, or an id in the answer names nothing, including a `U` id that isn't in `source_users` |
| `streams` | a stream's four fields don't agree with each other, such as `users_fit` `as_expected` with rows in `unexpected_source_users`, or the streams or their rows aren't in table order |
| `changes` | a row at or over the threshold is missing from `changes`, a row under it is listed, or a change names a stream its row isn't in |
| `questions` | a change that isn't `covered` has no question on it or on a row it follows, or a new or gone stream, or a row in `unexpected_source_users`, has none |
| `numbers` | a number in the text is neither a cell of the views nor a number in the context (the input check) |
| `key: streams` | a row is under another prior stream than the key's, or a stream's fields differ from the key's |
| `key: coverage` | the key has `covered` and the answer doesn't; the key has `not_covered` and the answer has `covered`; or the key has `partly_covered` and the answer has another value, doesn't name the key's known events in `covered_by`, or has no `corroborate_with` |
| `key: questions` | an id in `needs_question` is in the `about` of no question |

The evaluator allows some room. Where the key has `not_covered`, an answer that calls the change `partly_covered` passes: the scripted answer calls `SP1` `partly_covered` by `AE1`, the budget, and the prompt allows that for a stream of one row. A row the key marks `follows`, `SP6`, isn't judged for coverage. The evaluator doesn't read the wording of a question, only what it is about. For a case before version 10 it reads `combinations` as `source_patterns` (`renamed` in [understanding.py](../../evaluation/evals/understanding.py)), so earlier records are judged as before.

Two other deterministic evaluators read the same answer. `golden@1` ([golden.py](../../evaluation/evals/golden.py)) compares it with the case's golden answer, stage by stage; the golden answer has `partly_covered` for both `SP1` and `SP6`. `numbers@1` ([rules.py](../../evaluation/evals/rules.py)) checks that every number in a text is a cell of a row the text names (`cited values`), and is written as its cell writes it (`as written`). Which requirement each evaluator reads, and how far, is in [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]].

## 9. A worked example: version 10

Two matters from version 10, from the row to what the auditor does next. The answer quoted is the scripted answer, [scripted/15](../../artifacts/registry/models/scripted/15/ap-fictitious-vendor-fy25@10/understanding.json), which writes the numbers of cells as they are written there, without commas. Every Sonnet 5.5 answer on version 10 that code could read passes the same 9 checks of `understanding@1` ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], section 6).

### Repairs and maintenance rose by more than management said

| Step | Who | What |
|---|---|---|
| Row | code | `SP4`: `AP-NONPO`, `P4` (Dr Repairs and maintenance), 496,880 in 64 entries to 884,536 in 83, `amount_change` 387,656 |
| Stream | model | `SP4` is one of four rows of `S2`, the stream of `PS1`, the service invoices. `S2` is `active`, and its accounts and posting users are as expected |
| Change | model | 387,656 is over the threshold of 100,000, so `SP4` is in `changes` |
| Coverage | model | `K1` names Repairs and maintenance and states about 200,000 GBP for FY25. 387,656 and 200,000 differ by the threshold or more, so `SP4` is `partly_covered` by `K1` |
| Question | model | "Beyond the lift maintenance contract expected to cost about 200,000 GBP in K1, what is behind the 387656 rise in AP-NONPO postings to Repairs and maintenance, ...?", to the process owner, with the voucher activity by vendor behind the row in both periods and each vendor's creation date |
| Corroboration | model | the executed lift maintenance contract and its FY25 invoice summary |
| Next | auditor | gets the contract and the vendor list; the part beyond `K1` is where the scheme's 220,010 sits, and a vendor created in FY25 by K.NOVAK, the backup for vendor master maintenance since `K2`, would show there |

The question asks for the vendors and for the date each was created. The views hold neither, and that list is what links the rise to the scheme. A separate question, on `K2` and `CTL2`, asks how the vendors K.NOVAK creates are reviewed, and names K.NOVAK's rows `U4` and `U1`.

### Clerks posted through the automated match

| Step | Who | What |
|---|---|---|
| Rows | code | `U3`: `ACQ-MATCH`, `T.BAKER`, 2,044,700 in 76 entries in FY25 and none in FY24. `U1`: `ACQ-MATCH`, `K.NOVAK`, 125,591 in 3 entries in FY25 and none in FY24 |
| Prior stream | context | `PS3`: when a vendor's invoice agrees with its order and receiving report, SYS_MATCH records it through `ACQ-MATCH` to Inventory. `USR1` describes SYS_MATCH as the automated three-way match; `USR3` and `USR4` describe K.NOVAK and T.BAKER as clerks who enter vouchers that have no order |
| Stream | model | `S1` (`SP1`, the stream of `PS3`) is `active` with its accounts as expected, and its `users_fit` is `unexpected_users`, with `U1` and `U3` |
| Questions | model | to the process owner: "PS3 has SYS_MATCH record matched invoices through ACQ-MATCH, yet in FY25 T.BAKER posted 2044700 in 76 entries and K.NOVAK posted 125591 in 3 entries through ACQ-MATCH: how were those entries initiated, matched and approved?", with approval or walkthrough records and the orders, receiving reports and invoices. To the system owner: why, and during what period, SYS_MATCH didn't record those invoices, with the IT change and incident log of the matching interface |
| Next | auditor | learns that an upgrade stopped the match from 2025-09-08 to 2025-10-17 and the clerks posted the invoices by hand; considers what that means for any reliance on the match for those weeks; selects the hand-posted entries to vouch to their orders and receiving reports |

`U3` is 2,044,700, over the threshold, and `U1` is 125,591. Neither goes in `changes`, and each would need its question at any amount. The answer doesn't call the entries manual or the match broken: the views show only the posting user, and `users_and_roles` is all the context says of the users.

`SP1` itself rose by 1,652,032, over the threshold. The budget (`AE1`) speaks of about 7% more merchandise orders, a rate, so it covers `SP1` at most as `partly_covered`. The entries the clerks posted by hand are inside `SP1`, and `source_patterns` doesn't separate them: only `source_users` shows them.

## 10. What the two views can't show

What the two views can't show, what the prompt doesn't ask for, and what is open:

- **Which user a change came from.** `source_patterns` has no posting user and `source_users` has no posting pattern, so the views can't split `SP4`'s rise by clerk. `U4` (K.NOVAK on `AP-NONPO`) rose from 923,977 to 1,073,585 and `U5` (T.BAKER) from 915,179 to 1,123,373, each over all four expense accounts. Nothing ties the part of `SP4` that `K1` doesn't account for to K.NOVAK, and so to `K2`: the question on `K2` names `U4` and not `SP4`. A third view by source, posting user and posting pattern would show it, and it would bring back the split of section 5 if the model read changes from it.
- **When in the year a user posted.** `source_users` has no months. The views show that `U1` and `U3` are FY25 only, and not that they fall in six weeks. The dates are in the lines, for the entries the selection holds, or come from the client's answer.
- **Two activities with the same source and accounts.** They fall in one row of `source_patterns`, and the views can't separate them. The stream rule assumes a prior stream's source and accounts pick out its rows.
- **An expected change that didn't happen.** Coverage is judged only for the rows in `changes`. If `SP4` hadn't risen, it wouldn't be in `changes`, and nothing would ask where the lift contract's 200,000 went.
- **Ids are places.** `SP4` in one bundle and `SP4` in another can be different rows. Code compares runs by `row_name`; an auditor comparing two years' working papers would need the same.
- **`SP` and `PS`.** The ids of source patterns and of prior streams use the same two letters in reverse order: `SP1` and `PS1`. The scripted answer and every Sonnet answer on version 10 judged so far keep them apart. A mix-up in a stream's `source_patterns` or `prior_stream` fails the format check, since the schema gives each its letters; in `about` or `covered_by` both are allowed, and a mix-up there fails only when it drops an id the key needs.
- **Gross amounts.** A row adds up debits and credits to the account as absolute amounts, so `amount_change` mixes more entries with larger ones. The entry counts beside it help to tell the two apart.
- **The threshold is a guess.** The case sets no materiality, and 100,000 GBP stands in for a threshold the engagement team would set from performance materiality.
- **pwcHalo.** Whether pwcHalo offers views by two attributes isn't known. If it doesn't, the helper would need the entries to build them, or the model would go back to inferring links across the five views, as `je-streams` does.

## References

- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; ISA 330, The Auditor's Responses to Assessed Risks; and ISA 520, Analytical Procedures. ^iaasb-2021-handbook
