# Domain concepts

The words of the product's domain: the levels of data, from the financial statements down to a single document, the views, the streams the helper names, what the auditor knows before looking, the parts of the helper's answer, and moving between the levels. Each term is given in the auditor's words and, where there is one, in the words of data modeling. The words of the evaluation, such as run, evaluator and result, are in [[docs/evaluation/evaluation-concepts|the evaluation concepts]].

The examples are from the simulated case `ap-fictitious-vendor-fy25@10` ([bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json)), described in [[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]]. Its amounts are in GBP.

"Down" means toward more detail, and "up" toward totals. An auditor's work runs from the statements down to the documents behind one entry.

## The levels of data

| Level                                  | What one row is                                                                    | Kept in                                                    | In the example                                                 |
| -------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------- | -------------------------------------------------------------- |
| Financial statements, account balances | one line of the statements                                                         | the client's reporting                                     | Accounts payable                                               |
| Trial balance                          | one account, with its balance                                                      | the ERP's general ledger                                   | the account `Accounts payable`; the cases hold no balance      |
| Population                             | the journal entries posted to the account in the periods compared                  | the ERP's general ledger                                   | the 1,757 FY25 entries and the 1,611 FY24 entries              |
| Views                                  | one value of one attribute, or of two, with totals for this year and the prior one | pwcHalo, from the engagement's extract of the ERP          | `sources / AP-NONPO`: 2,196,958 GBP in 269 entries in FY25     |
| Journal-entry lines                    | one line of one entry                                                              | the ERP's general ledger                                   | `lines / L144`: entry `JE-250450`, 24,220 GBP                  |
| Subledger records                      | one voucher, one invoice, one purchase order, one payment                          | the ERP's payables and purchasing parts                    | voucher `VCH-250223`, invoice `BFS-0101`, payment `EFT-250235` |
| Master data                            | one vendor, one user, one account                                                  | the ERP                                                    | vendor `V-880`, in `vendors.json` beside the bundle            |
| Source documents                       | one document                                                                       | the client's document stores, or requested from the client | the invoice itself, a contract; no case holds one              |

The views sit between the population and its lines: they're the population added up. The other levels hold records the lines point to, kept in other parts of the client's systems.

A case's `bundle.json` holds two inputs. The `population` is the account's scope, its views and its lines. The `context` is what the auditor brings. The ledger input is named `population` since the client's ledger extract is the population under audit, and no audit evidence on its own ("Words this project doesn't use for these", below).

## The views

| Term | Audit or pwcHalo meaning | Data modeling meaning |
|---|---|---|
| Account under audit | the one general ledger account a case is about: `Accounts payable` | the filter every table of the case shares: `scope.account` |
| View | a table of totals over the population by one attribute or by two | an aggregate: the journal-entry lines grouped by one or two dimensions, with the measures added up in each group |
| Dimension | the attribute a view groups by: journal source, posting user, other-side account, month, posting pattern | the same word: a column you group, filter or label by. In `je-population@5`, a view names it as its `dimension` |
| Measure | the numbers a view adds up: the amount and the count of entries | the same word: a number that can be added up. In `je-population@5`, a column that holds one names its `measure` and its `period`. The evaluation's evaluators that measure an answer, and its measurements, are other things ([[docs/evaluation/evaluation-concepts\|the evaluation concepts]], "Words with more than one meaning") |
| Cell | one number of a view: `sources / AP-NONPO / amount_fy25` | one row and one measure column of an aggregate. A number the helper writes should be a cell ([[docs/workstreams/ws001_numbers_by_code_suggestion\|numbers written by code]]) |
| Journal source, source | the journal, subledger interface or batch that posted an entry: `AP-NONPO` is the entry of vouchers without a purchase order, `CD-RUN` the weekly payment run | a dimension: one column of each line, `source` |
| Posting user | the user account an entry was posted under: a person, such as the clerk `K.NOVAK`, or a system account, such as the payment run `SYS_PAY`. It says who posted the entry, and nothing of who prepared, reviewed or approved it. pwcHalo calls it a preparer; use that name only to point an auditor to a pwcHalo screen | a dimension: one column of each line, `posting_user` |
| Other-side account | the account on the other side of an entry from the account under audit: `Repairs and maintenance` for a repair invoice. pwcHalo's view of it is OSJE, the other side of the journal entry | a dimension: `other_side_account`, in the view `osje` |
| Posting pattern | a group of entries that debit and credit the same accounts: `P4` is `Dr Repairs and maintenance / Cr Accounts payable`. Its `accounts` text gives the direction on the account under audit and the other-side account. pwcHalo calls it a JE fingerprint; use that name only to point an auditor to a pwcHalo screen | a dimension derived from each entry's set of accounts |
| Source pattern | one row of the view `source_patterns`: a journal source and a posting pattern that have entries together. `SP4` is `AP-NONPO` with `P4`. To an auditor it is a posting path: the source the entries come through and the accounts they post to. Neither name is a term of the auditing standards | a row of an aggregate by two dimensions |
| Source user | one row of the view `source_users`: a journal source and a posting user that have entries together. `U3` is `ACQ-MATCH` with `T.BAKER` | a row of an aggregate by two dimensions |
| Gross activity | what an amount in a view is: the absolute debits and credits to the account, added. The direction is in the posting pattern's accounts | a measure that adds absolute values, so a debit and a credit don't cancel |
| Amount change | the current period's amount of a source pattern less the prior period's, worked out by code: `387656` for `SP4` | a derived measure, `amount_change` |

In databases, "view" means any saved query, of any shape. The views here are one kind: aggregates. A case has seven. Five group the lines by one attribute: `sources`, `posting_users`, `osje`, `trend` (months) and `posting_patterns`. Those five stand for the views pwcHalo gives.

A view by one attribute can't answer a question about two. In the example, the other-side account `Repairs and maintenance` holds 884,536 GBP in FY25 and the posting user `K.NOVAK` 1,199,176 GBP. How much of `Repairs and maintenance` is K.NOVAK's can be anything from 0 to 884,536. Fixing one value of a dimension, such as March only, is a **slice**.

So code builds two **views by two attributes** from the entries, which in data modeling are aggregates by two dimensions. `source_patterns` groups by journal source and posting pattern, with the months each row posts in, the totals of both periods and `amount_change`. `source_users` groups by journal source and posting user. They are kept apart so that a stream's totals are not split across clerks. [[docs/workstreams/ws001_source_patterns|The views by two attributes]] describes how code builds them, and how the model and the auditor use them. Whether pwcHalo offers such views isn't known.

## Grain

The **grain** of a table is what one of its rows stands for. Every row of a table has the same grain ([[#^ross-2009|Ross 2009]]). In `je-population@5`, every view and `lines` state theirs as `grain`.

| Table | Grain |
|---|---|
| `sources` | one journal source, with its FY25 and FY24 totals |
| `posting_users` | one posting user, with its FY25 and FY24 totals |
| `osje` | one other-side account, with its FY25 and FY24 amounts |
| `trend` | one month, with its FY25 and FY24 amounts |
| `posting_patterns` | one posting pattern, with its FY25 and FY24 totals |
| `source_patterns` | one journal source and posting pattern that have entries together, with the totals of both periods |
| `source_users` | one journal source and posting user that have entries together, with the totals of both periods |
| `lines` | one journal-entry line posted to the account, FY25 only |

In the two views by two attributes, `dimension` names the column of row ids (`source_pattern`, `source_user`), where the other views name the attribute they group by.

Grain tells you what a table can answer. A number stated at a grain no table has can't be checked against a cell. "Vendor V-880 was paid 220,010 GBP" is a number at the grain of one vendor. No table in the bundle has that grain: `lines` holds nine payments for `V-880`, and their sum is the work of whoever adds them.

## Streams

| Term | Meaning |
|---|---|
| Transaction stream, stream | one kind of business activity that posts to the account, such as service invoices entered without a purchase order, or the weekly payment run. Auditors also say flow of transactions, the wording of ISA 315 (Revised 2019) ([[#^iaasb-2019-isa315\|IAASB 2019]]). "Stream" is no defined term of the standards; [[docs/workstreams/ws001_naming_streams\|the naming note]] says why it was kept. A stream is a reading of the data, and one stream can hold several source patterns |
| Prior stream | last year's description of one stream, in the context: how its entries are started and recorded, through which journal source, by which posting users, and to which accounts. Ids `PS1`, `PS2` |
| Fit | how a stream this year stands against its prior stream, in three fields that amounts never change: `activity`, `accounts_fit` and `users_fit`. The prompt calls it structural alignment, and structural process alignment. In the evaluation, alignment is an evaluator's agreement with a person ([[docs/evaluation/evaluation-concepts\|the evaluation concepts]], "Words with more than one meaning") |

In the example, service invoices are one stream, `S2`, and four source patterns, `SP2` to `SP5`: one source, `AP-NONPO`, by four expense accounts. `source_users` holds the two clerks on that source, `U4` and `U5`.

The meaning in the table is the one to use. Each system has to turn it into a rule over the views, and the rules differ:

| Where | What makes one stream |
|---|---|
| `je-streams` ([[artifacts/registry/prompts/streams/3.3\|streams@3.3]]) | one journal source with its posting user, its other-side account, its posting pattern, its direction and its months. One source carries several streams when its entries have several posting patterns |
| `je-understanding` ([[artifacts/registry/prompts/understanding/3.2\|understanding@3.2]]) | the source patterns on the journal source that one prior stream names. Where several prior streams share a source, each row goes to the prior stream that names its account. A source that no prior stream names is a stream of its own, with no prior stream |
| A case's answer key | one activity of the company that the case was built from: an event of `events.yaml`, or a routine of the simulation |

So one population can have more streams under the first rule than under the second: `AP-NONPO` has four posting patterns, which the first rule would read as four streams and the second reads as one.

A stream has a state, and the two systems name it by what they compare:

| Word | System | Compares | Values |
|---|---|---|---|
| `status` | `je-streams` | the two periods' totals of the stream | `unchanged`, `changed`, `started` (current period only), `stopped` (prior period only) |
| `activity` | `je-understanding` | the stream with its prior stream | `active` (described, with a current-period amount), `new` (no prior stream describes it), `gone` (described, with no current-period amount) |
| `accounts_fit` | `je-understanding` | the accounts its rows post to with the accounts its prior stream names | `as_expected`, `unexpected_accounts`, `not_applicable` (the stream is new or gone) |
| `users_fit` | `je-understanding` | the posting users on its source with the posting users its prior stream names | `as_expected`, `unexpected_users`, `not_applicable` |

The systems can differ for one stream. Purchase returns in the example moved by 20,267 GBP between the periods: that is `changed` as a status in `je-streams`, and `active` and `as_expected` in `je-understanding`. Merchandise invoices, `S1`, are `active` with `unexpected_users`: the prior stream `PS3` names `SYS_MATCH`, and `U1` and `U3` are the clerks on its source.

## What the auditor brings: the context

The population says what was posted. The **context** is what the auditor knows before reading it. Under [audit-context@3](../../artifacts/registry/schemas/audit-context/3.yaml) it has four sections taken from last year's planning working papers, then what management said about this year, and the approved numbers. Every item has an id and a text in words.

| Term | Meaning | In the example |
|---|---|---|
| Objective | what this planning work is for, in one sentence | update the understanding of the flows of transactions that post to `Accounts payable` for FY25 |
| Prior stream | last year's narrative of one stream ("Streams", above). Ids `PS1`, `PS2` | `PS1`: invoices for services have no purchase order, and K.NOVAK and T.BAKER enter them through `AP-NONPO` |
| Control | one of last year's internal controls over those streams, from the risk and control matrix. It is the client's control. Ids `CTL1`, `CTL2` | `CTL2`: only vendor master maintenance creates or changes vendors |
| Users and roles | last year's list of the system accounts and the people in the process, with what each does. Ids `USR1`, `USR2` | `USR1`: SYS_MATCH is the automated three-way match |
| Analytical expectation | a budget, or a volume or rate the auditor expects for the current period. It speaks of a stream's volume as a whole. Ids `AE1` | `AE1`: about 7% more merchandise orders and about 4% more service invoices than FY24 |
| Known event | something management told the auditor at planning. It is a statement to corroborate; it supports nothing on its own. It can explain a change in an amount, or report a change in the process, such as who has an access. Ids `K1`, `K2` | `K1`: a lift maintenance contract started in March 2025 and is expected to cost about 200,000 GBP in FY25. `K2`: K.NOVAK can create vendors from 2025-02-17 |
| Parameter | an approved number the helper may use, with its unit, its purpose and who approved it | `investigation_threshold` |
| Threshold | the amount of change in a source pattern at or over which the change needs an explanation. It is the parameter `investigation_threshold` | 100,000 GBP, a guess: the case sets no materiality |

Two of these words have a narrower meaning in the standards, and one had a wider meaning here:

- **Expectation.** In analytical procedures it is the amount or ratio the auditor predicts before comparing it with the recorded one (ISA 520, in [[#^iaasb-2021-handbook|IAASB 2021]]). An analytical expectation here is close to that, though `AE1` is a rate and no amount. Until version 7 of the case, an expectation (`E1`) was any item of last year's understanding; `audit-context@1`, which `je-understanding` read until version 2.1, keeps that list.
- **Threshold.** For substantive analytical procedures, ISA 520 has the auditor set the difference from the expectation that is acceptable without further investigation. The threshold here is used the same way, at planning. A real one would be set from performance materiality.

## What the helper writes: the answer

The **answer** is what a phase of a system writes for one case. For `je-understanding@3.3` it is one JSON object that matches [understanding-update@4](../../artifacts/registry/schemas/understanding-update/4.yaml), the update of the understanding of the flows of transactions. It has four parts: `streams`, `changes`, `questions` and `not_assessed`. The answer of `je-streams` has two, `streams` and `questions`. The examples below are from [[data/cases/ap-fictitious-vendor-fy25/10/golden/README|the golden answer]] of the case, which no auditor has reviewed yet.

| Term | Meaning | In the example |
|---|---|---|
| Stream, in the answer | a stream with its prior stream, its source patterns, its fit and a note. Ids `S1`, `S2` | `S2`: `PS1`, `SP2` to `SP5`, `active`, `as_expected` for accounts and for users |
| Unexpected posting user | a source user with current-period entries whose posting user the stream's prior stream doesn't name. It is judged against the roles, whatever its amount, and it needs a question on how those entries were started and approved. The answer lists them as `unexpected_source_users` | `U3`: T.BAKER on `ACQ-MATCH`, 2,044,700 GBP in 76 entries, where `PS3` names SYS_MATCH |
| Unexpected account | a source pattern with a current-period amount that posts to an account the stream's prior stream doesn't name. It makes the stream's `accounts_fit` `unexpected_accounts` | none in the example |
| Change | a source pattern whose `amount_change` is at or over the threshold, up or down. No other row is a change, and a source user never is | `SP4`: 387,656 GBP |
| Coverage | whether the context explains a change: `covered` (an analytical expectation or a known event speaks of the row, states an amount, and the change differs from that amount by less than the threshold), `partly_covered` (an item speaks of it, and the change differs from the amount it states by the threshold or more, above or below, or it states no amount, or only a rate), `not_covered` (nothing speaks of it). A row of payments follows the rows of the vouchers it pays: it is covered only if every one of those that changed is. The coverage that [[docs/product/framing\|the framing]] asks to be visible is another thing: what part of the population the helper reviewed, and what it didn't assess (`not_assessed`) | `SP4` is `partly_covered` by `K1`, which states about 200,000 GBP |
| Covered by | the items that cover a change: analytical expectations and known events and, for a row of payments, its prior stream and the voucher rows it follows | `SP6`, the payments: `PS4`, `SP1`, `SP4` |
| Question | an inquiry for the client about a change that isn't covered, a fit that breaks, a known event that changes a control or an access, or a stream that is new or gone. It asks one thing, and names what it is about by id (`about`) | about `K2`, `CTL2`, `U1` and `U4`: how K.NOVAK's access to create vendors is controlled and reviewed now |
| Topic | what a question asks about: `nature` (what the entries record), `process_and_controls` (how they are started, recorded, reviewed and approved, and by whom), `reason_for_change` (why a row or a stream changed, started or stopped) or `related_stream` (how one stream relates to another) | `reason_for_change`, for the question on `SP4` and `K1` |
| Assertion | the assertion a question's answer may bear on: `cutoff`, `classification`, `completeness`, `existence` or `accuracy`. Most questions name none. Naming one says the answer may bear on it, and says nothing of a risk | none in the example |
| Role to ask | who at the client a question is for (`ask`): `process_owner`, `preparer`, `approver`, `system_owner` or `management`. Here a preparer is the person who prepares an entry, which is the one use of that word | `system_owner`, for why SYS_MATCH didn't record the clerks' entries |
| Corroboration | the kind of client record that would support a known event, or the answer to a question (`corroborate_with`): a contract, a subledger extract by vendor, a change log. An answer to an inquiry is not enough on its own. It names a kind of record and never a document number | for `K1`, the executed contract and the vendor's invoice summary for FY25 |
| Not assessed | what the helper could not assess from what it was given (`not_assessed`): at least what the views don't hold, and whether the population is complete and reconciles to the trial balance. The auditor must not read the answer as covering more than it does | vendors, source documents, approvals |

Three things are called a change in these pages, and only the first is a change in the sense of the table:

- **A change in amount** between the periods, at or over the threshold: the defined term.
- **A change in fit:** a stream that is new or gone, or that has unexpected accounts or unexpected posting users. It is read from which rows exist, whatever their amounts.
- **A process change:** what happened in the business, such as a staff cut or a new contract. A known event may report one, and the scenarios of a case are built from them ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], "Scenarios for Phase I are process changes"). The views show only its effects.

## Phase and stage

"Phase" means two things in this project, and "stage" a third:

- **An audit phase** is one of the four parts in time of an audit in Arens et al.: plan and design the approach (Phase I); tests of controls and substantive tests of transactions (Phase II); analytical procedures and tests of details of balances (Phase III); complete the audit and report (Phase IV) ([[#^arens-2017|Arens et al. 2017]]; [[docs/sources/arens-audit-workflow|how Arens et al. organize an audit]]). The ISAs don't use these names.
- **A phase of a system** is one model call ([phased.py](../../execution/engine/phased.py)). `je-streams` and `je-understanding` have one each, and both do Phase I work.
- **A stage** is a part of one prompt and the part of the answer it writes, in order. In `understanding@3.2`: Stage 1 `streams`, Stage 2 `changes`, Stage 3 `questions`, Stage 4 `not_assessed`. In `streams@3.3`: Stage 1 `streams`, Stage 2 `questions`. Since the numbers differ between the two prompts, name a stage with its part: "Stage 2, `changes`". The golden answer keeps a file for each stage. A stage of an experiment is another thing ([[docs/evaluation/evaluation-concepts|the evaluation concepts]]).

Which audit work each part of a case serves:

| Part of a case | Serves | Why |
|---|---|---|
| The views and the context | Phase I: risk assessment procedures under ISA 315 (Revised 2019) | Reading totals and asking about changes builds the understanding. It gives no audit evidence about an assertion |
| The lines, selected by a rule over the year, such as vouchers without a purchase order | Phase II: the selection for substantive tests of transactions | Each line is a recorded transaction to vouch to its documents |
| The lines, selected around the period end, such as December entries | Phase III: the selection for cutoff, one of the tests of details of balances | The question is whether the balance at the year end holds the right transactions |

The lines hold the numbers of the documents, never the documents. So a bundle prepares a test and holds no evidence of its own. ISA 330 covers the procedures of both Phase II and Phase III: they respond to the risks assessed in Phase I ([[#^iaasb-2021-handbook|IAASB 2021]]).

## Moving between levels

| Move | Audit word | Data modeling word | Example | What it shows |
|---|---|---|---|---|
| From a total to the lines it was added up from | drill down | drill down ([[#^kimball-2003\|Kimball 2003]]) | from `source_patterns / SP4` to its lines, such as `L144` | which lines make up a total |
| From the lines back to a total | reconcile the lines to the total | roll up | the 600 lines are part of the 1,757 FY25 entries, and `selection` says which part | whether the lines are complete, or which part of a total they cover |
| From an entry to the record or document behind it | vouching ([[#^accountingtools-2025-vouching\|AccountingTools 2025a]]) | a join on a key: the line holds the invoice number, and the invoice table is looked up by it | from `lines / L144` to invoice `BFS-0101` and vendor `V-880` | that the entry is backed by a real transaction (occurrence) |
| From a document to the entry that records it | tracing ([[#^accountingtools-2025-tracing\|AccountingTools 2025b]]) | the same join, the other way | from a receiving report to the voucher that records the purchase | that the transaction was recorded at all (completeness) |
| Putting totals from two tables side by side, by a dimension they share | (no single word) | drill across ([[#^kimball-2003\|Kimball 2003]]) | per vendor: the amount of the vouchers in the ledger against the amount on the vendor's statement | whether two records agree |

The **audit trail** is the chain that makes the moves possible: the links from a number in the statements to the transactions and documents behind it ([[#^accountingtools-2025-trail|AccountingTools 2025c]]). A line's voucher, invoice and payment numbers are links in that chain. In `je-population@5`, a column of `lines` that holds such a link says what it `refers_to`, and a column that the views group by names its `view`.

The lines of a bundle are a **selection**: the part of the period's entries that a stated rule picks, such as vouchers recorded without a purchase order. The bundle states the rule in `lines.selection`. The items an auditor picks from those lines for a test are the auditor's own selection, and no case holds one.

Drilling down stays in one table, the ledger, and changes only the grain. Vouching and tracing cross from the ledger to other records. So the levels above are two kinds of step. Lines -> subledger -> master data -> documents isn't a chain of totals. It's a chain of references.

## The records along the audit trail

| Term | Meaning |
|---|---|
| General ledger | the client's record of every posting to every account |
| Journal entry (JE) | one posting event: a JE number, a date, and two or more lines that balance |
| Journal-entry line | one account, one amount, debit or credit, within an entry |
| Subledger | a detailed record behind one part of the ledger, such as payables or fixed assets, whose totals post to the ledger |
| Master data | the lists the ERP keeps: accounts, vendors, users, cost centers |
| Source document | the paper or file behind a transaction: an invoice, a contract, an approval |

The documents of the Acquisition and payment cycle are the columns of `lines` in the `Accounts payable` cases, after Table 18-1 of Arens et al. ([[#^arens-2017|Arens et al. 2017]]):

| Term | Meaning |
|---|---|
| Purchase order | the company's order to a vendor for goods or services |
| Receiving report | the record that goods arrived, with its date |
| Vendor's invoice | the vendor's bill |
| Voucher | the company's own record of an invoice approved for payment, and the entry that records the payable |
| Debit memo | a reduction of what is owed to a vendor, for a return or an allowance |
| Payment | a check or an electronic transfer that settles a voucher |

The AICPA publishes voluntary Audit Data Standards that name these files and their fields: one for the general ledger, and one for the procure-to-pay subledger, which covers purchasing and payables ([[#^aicpa-2015-gl|AICPA 2015a]]; [[#^aicpa-2015-p2p|AICPA 2015b]]). They're a source for the column names of `lines`. Their fields weren't read for this page.

## Words this project doesn't use for these

| Word | Why not |
|---|---|
| Evidence (for the ledger input) | Under ISA 500 ([[#^iaasb-2021-handbook\|IAASB 2021]]) and Arens ch. 7 ([[#^arens-2017\|Arens et al. 2017]]), the client's ledger extract is information produced by the entity: the population under audit. It is no audit evidence on its own, so cases name the input `population` |
| JE fingerprint | pwcHalo's name. Say "posting pattern" |
| Preparer (for the user an entry was posted under) | In audit work the preparer is the person who prepares an entry or a working paper, beside its reviewer and approver. The ledger records only the user account the entry was posted under. That can be a system account such as `SYS_PAY`, or a person who posts what someone else prepared. Say "posting user". "Preparer" stays one of the roles a question can ask (`ask`) |
| Contra-account | Say "other-side account", the name of the column and of pwcHalo's view. In accounting a contra account is also an account that offsets another, such as accumulated depreciation |
| Combination | The name of a source pattern until version 9 of the case. In journal entry testing an account combination often means the debit and credit accounts of an entry, which here is a posting pattern |
| Channel, workflow (for a journal source or a stream) | A journal source is where an entry came from in the ledger, and a stream is the business activity. Each of these two words is used for both |
| Variance, flux (for a change) | Say "change", which is defined by the threshold. A variance in audit work is a difference from an expectation or a budget |
| Standing | The one field of a stream until `je-understanding@2.1`. It mixed fit with changes in amount. Say which of the two is meant |
| Significant class of transactions | Whether a class is significant is the auditor's judgment. The helper doesn't make it, so no stream and no system is named by it ([[docs/workstreams/ws001_naming_streams\|the naming note]]) |
| Stream table | In the notes of 2025-11-23 it is the table of streams, which code was to build from the lines. What code builds is the view `source_patterns`. The streams are a reading of it, and the answer lists them |
| Layer | It suggests that each level abstracts over the one under it. That's true only of the views and their lines. An invoice isn't an abstraction of anything |
| Lens | No established meaning in audit work or in data modeling. Say "view", or "slice" for one value of a dimension |
| Projection | In databases it keeps columns and drops none of the rows. The views add rows up, so they're aggregates |

## Names in earlier versions

Earlier pages, records and versions of the case use these names. Versions are those of `ap-fictitious-vendor-fy25` unless a system is named.

| Now | Earlier | Where |
|---|---|---|
| the view `posting_users` and its column `posting_user` | `preparers`, `preparer` | versions 1 to 4 |
| the view `source_patterns`, rows `SP1`, `SP2` | `combinations`, rows `C1`, `C2` | versions 6 to 9 |
| the views `source_patterns` and `source_users` | one view, `combinations`, by source, posting user and posting pattern: `C4` in version 2 is `AP-NONPO`, `K.NOVAK`, `P4` | versions 1 to 5 |
| the context's sections of `audit-context@3`: `prior_streams`, `controls`, `users_and_roles`, `analytical_expectations` | one flat list, `expectations` (`E1`, `E2`), of `audit-context@1` | versions 1 to 7 |
| a stream's `activity`, `accounts_fit` and `users_fit` | `standing`: `as_understood`, `changed`, `new`, `gone` | `je-understanding@1.0` to `@2.1`. Payment runs moved by 1,990,569 GBP: that made their stream `changed` in `standing`, and since `@3.0` the stream is `as_expected` while the row stays in `changes` |
| `covered`: the change differs from the stated amount by less than the threshold | `covered`: an item "states about that amount" | until `understanding@2.1` |

## Open

- pwcHalo's own names for its screens, and for moving between them. No public PwC page gives them.
- Whether pwcHalo has a view by two attributes, as `source_patterns` is.
- The field names of the AICPA Audit Data Standards, for the columns of `lines`.
- Whether practicing auditors would say posting path for a source pattern, or have a word of their own for it.
- **What makes one stream** differs between `je-streams`, `je-understanding` and the answer keys ("Streams", above). A later version of `streams@3.3` can take the wider wording. Two activities with the same source and accounts fall in one source pattern, and no rule over the views can separate them ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]).
- **Coverage of a row of payments.** The prompt has three values of coverage. The answer key of version 10 has a fourth, `follows`, for the payments, where the golden answer writes `partly_covered`.
- **The assertions a question can name** include `existence`, a word for balances, while a stream is transactions, and the answer key's scenarios name `occurrence` ([[docs/sources/audit-objectives|the audit objectives]]).
- **The answer has no name an auditor would use.** The schema calls it an update of the understanding. The product is called a report helper, and no system writes a report.
- **Words in `understanding@3.2`** that a next version can change: "transaction flows" for streams, "monetary variances" and "dollar `changes`" for changes in a case in GBP, and "workpapers", where this page says working papers.
- **Earlier names remain only where a page describes an earlier version,** and the page says which: the tables of versions in [[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], section 6, in [[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]] and in [[docs/workstreams/ws001_transaction_streams|the transaction streams system]], the example from version 5 in [[docs/workstreams/ws001_source_patterns|the views by two attributes]], section 5, the review of `je-streams@2.1` in [[docs/workstreams/ws001_prompt_refactor|the prompt refactor]], and the first part of `docs/var/stage-1.md`. The workstream pages were rewritten on 2025-11-26 to say what holds on that day.
- **Words the pages use that this page doesn't define:** a twin, or look-alike, for a legitimate activity built to resemble the scheme; an event case, for a case built from `events.yaml`; a subpopulation, beside a selection; and a word for a step of a system that code carries out, which is no phase.
- The paragraphs of ISA 315, ISA 330, ISA 500 and ISA 520 weren't read for this page. What it says of them is their general content.

## References

- AccountingTools (2025a). [Vouching definition](https://www.accountingtools.com/articles/vouching). Undated web page, read 2025-11-23. ^accountingtools-2025-vouching
- AccountingTools (2025b). [Tracing definition](https://www.accountingtools.com/articles/tracing). Undated web page, read 2025-11-23. ^accountingtools-2025-tracing
- AccountingTools (2025c). [Audit trail definition](https://accountingtools.com/articles/audit-trail). Undated web page, read 2025-11-23. ^accountingtools-2025-trail
- AICPA (2015a). [Audit Data Standards: General Ledger Standard](https://www.aicpa-cima.com/resources/download/general-ledger-standard-audit-data-standards). ^aicpa-2015-gl
- AICPA (2015b). [Audit Data Standards: Procure to Pay Subledger Standard](https://www.aicpa-cima.com/resources/download/procure-to-pay-subledger-standard-audit-data-standards). ^aicpa-2015-p2p
- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 330, The Auditor's Responses to Assessed Risks; ISA 500, Audit Evidence; and ISA 520, Analytical Procedures. ^iaasb-2021-handbook
- Kimball, R. (2003). [The Soul of the Data Warehouse, Part Two: Drilling Across](https://www.kimballgroup.com/2003/04/the-soul-of-the-data-warehouse-part-two-drilling-across/). ^kimball-2003
- Ross, M. (2009). [Kimball University: The 10 Essential Rules of Dimensional Modeling](https://www.informationweek.com/software/information-management/kimball-university-the-10-essential-rules-of-dimensional-modeling/d/d-id/1080009). ^ross-2009
