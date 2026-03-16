# The auditor's domain

What the report helper works on, in the auditor's words: the classes of transactions and the streams in them, the population of journal entries, the views of it the helper is given, what those views can and cannot show, the people behind the entries, and the decisions the auditor makes with them. What the helper is for is in [[docs/product/framing|the framing]]; where it sits in an audit, and the principles that follow, in [[docs/product/assurance-framing|the assurance framing]]. This page is the ground both stand on.

The example throughout is the simulated case of WS001, `ap-fictitious-vendor-fy25@10` ([bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json)), the Accounts payable of Calder Distribution Ltd, in GBP. This page uses the words of [[docs/domain/domain-concepts|the domain concepts]]; that page has more examples from the same case.

## From the statements down to an entry

An auditor's work runs from the financial statements down to the documents behind a single entry:

```text
Financial statements and account balances
  ↓
Trial balance and general ledger accounts
  ↓
The journal-entry population of an account
  ↓
Single journal-entry lines
  ↓
Transaction and subledger records
  ↓
Source documents, and evidence of the process and its controls
```

The report helper works on one level only, the population, and only through views of it. No system of the helper is sent a single entry, a subledger record or a document. Everything it can say is bounded by that. The cases also hold journal-entry lines (`population.lines`), a selection of the period's entries for later test work and for code to build views from; no system receives them today ([[docs/domain/domain-concepts|the domain concepts]], "Phase and stage").

## A class of transactions

A **class of transactions** is a group of transactions that share a business process (sales, purchasing, payroll, fixed assets). A **significant class of transactions** is one that is material to the financial statements and is subject to specific controls over financial reporting. Understanding each significant class of transactions is required at planning, under PCAOB AS 2110 and ISA 315.

Whether a class is significant is the auditor's judgment, so the helper doesn't name significant classes of transactions. It names the **streams** that post to one account: a stream is one kind of business activity, such as service invoices entered without a purchase order, or the weekly payment run, and one class of transactions can hold several. A stream is a reading of the views ([[docs/domain/domain-concepts|the domain concepts]], "Streams").

To understand the transactions that post to one account or group of accounts, the auditor looks at its population and asks:

- Which systems generate the postings?
- Who prepares and approves them?
- Which accounts are on the other side of each posting?
- How has activity changed since the prior period?
- Do the posting patterns fit the expected business process?
- Have new sources, posting users or other-side accounts appeared that need investigation?

The **critical path** is the route a transaction takes from the business event to the financial statements: where it starts, the systems it passes through, and where it is recorded. A new source or a changed pattern matters when it may mean the path has changed.

The auditor uses this understanding to plan walkthroughs, to choose which controls to test, and to design journal-entry testing (under AS 2401, testing for management override of controls). The understanding concludes nothing by itself: it gives no evidence that controls work, and it does not establish that a risk of material misstatement (a **ROMM**) exists.

## The population and its views

The **population** is the set of journal entries posted to the account in the periods compared. pwcHalo, the analytics platform, gives the auditor views of it. Each is a table of totals by one attribute, for this period and the prior one. Every case holds five such views:

| View | What a row is | In the example | What it is used for |
|---|---|---|---|
| Sources (`sources`) | a journal source: the journal, subledger interface or batch that posted the entries | `AP-NONPO`: 2,196,958 GBP in 269 entries in FY25, from 1,839,156 in 240 | new, recurring and inactive sources; changes in how transactions arrive |
| Posting users (`posting_users`) | a posting user | `T.BAKER`: 3,297,262 GBP in 241 entries, from 1,024,101 in 136 | who posts; concentration; new posting users, and ones that stopped |
| Other side (`osje`) | the account on the other side of the postings | `Repairs and maintenance`: 884,536 GBP, from 496,880 | other-side accounts that are expected, and ones that need understanding |
| Trend (`trend`) | a month | January: 3,523,756 GBP against 2,695,632 | timing, period-end concentration, cutoff |
| Posting patterns (`posting_patterns`) | a posting pattern: entries that post to the same accounts with the same debit and credit pattern | `P4`, Dr Repairs and maintenance / Cr Accounts payable: 884,536 GBP in 83 entries | how entries are booked, processing alternatives, unidentified classes |

The simulated case of WS001 adds two views by two attributes, which code builds from its lines: `source_patterns`, by journal source and posting pattern, and `source_users`, by journal source and posting user. So it has seven views ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]). Whether pwcHalo gives such views isn't known.

A **posting pattern** (pwcHalo calls it a JE fingerprint) records only the pattern of accounts, never the date, the source or the posting user. pwcHalo builds it in two ways, which it calls levels: level 1 groups entries by GL account, level 2 by account class or sub-class, from the account mapping set up in the General Ledger Analyzer project. The cases build posting patterns by GL account only, and their views don't use the word level. The prompts behind pwcHalo's own summary page look closer at posting patterns with a high value, a large negative movement, or many entries but a small or zero net effect. The cases' `posting_patterns` views hold gross amounts, like the other views: the sum of the absolute debits and credits to the account. When an entry posts to the account on one side only, its net effect is that amount, and the side the account is on in the `accounts` text gives the sign. When an entry posts to the account on both sides, the gross amount counts both, and the net effect, which can be zero, is not shown. So the check for a small or zero net effect can't be done from these views.

The amounts in the cases are gross activity: the sum of the absolute debits and credits posted to the account, as the scope of each case says in a note. Gross activity says how much moved, not in which direction; the net movement is a different number, and the views do not hold it.

## What the views can and cannot show

The views are aggregates: they come from the client's systems, through extraction, a data model and aggregation, and each one adds up the same table of entries by a single attribute. That table is hidden from the system: it is sent the views and none of the entries. So the views by one attribute fix each total, and only bound how the totals combine. In the example, FY25 holds 39,077,420 GBP in all, and:

- December holds 3,236,313 GBP and `AP-NONPO` 2,196,958 GBP, but how much of December is `AP-NONPO` is anything from 0 to 2,196,958: the other sources together could account for all of December, or `AP-NONPO` could have posted all its activity in December.
- `CD-RUN` and `SYS_PAY` each hold 19,366,419 GBP in 864 entries. The equal totals suggest they are the same entries, but by the views by one attribute the part of `CD-RUN` that `SYS_PAY` posted is anything from none of it to all of it, since the two together are less than the year's total.

Questions that totals by one attribute cannot answer:

- which transactions, and how many of them, make up a movement;
- who posted a given entry, and when;
- whether an entry was manual or automated, or reversed later;
- whether a new interface or a new user is behind a change;
- whether the population is complete, and traceable to the ledger;
- what business process produced the entries.

The two views by two attributes of the simulated case answer part of the first question and of the fourth: which source patterns make up a movement, and which posting users post on each source. `source_users` settles the bound on `CD-RUN` above: all of it was posted by `SYS_PAY` (`U6`). The bound on December stays open, since `source_patterns` says in which months a source pattern posts and not how much. The rest of the list holds for them too, and they still can't separate two activities that share a source and a posting pattern ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]).

The data is produced by the client's systems and has not been tested: it is information produced by the entity, and no audit evidence on its own. Analytical procedures are not reliable evidence if the controls that produced the data are not ([ch. 7](../../var/arens-16/11-ch07.md); [[#^arens-2017|Arens et al. 2017]]). That an extract is incomplete, or was filtered without saying so, is always a possible explanation, and reformatting an aggregate cannot recover the detail it left out. This is why `je-understanding` states what it did not assess (`not_assessed`), and why the helper never claims that nothing else is there. Saying that nothing came to one's attention is the form of a review, which gives limited assurance ([ch. 25](../../var/arens-16/33-ch25.md); [[#^arens-2017|Arens et al. 2017]]), and the helper gives none.

## What else the auditor knows

Beyond the views, the auditor brings what no table holds:

- **The process:** how transactions start, which systems and interfaces they pass through, which steps are manual or automated, who is responsible, the approvals and controls, and what changed in systems, people or process.
- **The audit context:** the relevant assertions, the risks identified, materiality, the prior year's understanding, the expected flows, known business changes, accounting policies, and earlier findings.
- **Supporting evidence:** invoices, contracts, reconciliations, approvals, system reports, walkthroughs, and the answers to inquiries.

A case gives the helper a small part of the audit context. The simulated case has it under `audit-context@3`, with an id on every item: the objective, last year's prior streams, controls, and users and roles, then the analytical expectations, the known events and the parameters ([[docs/domain/domain-concepts|the domain concepts]], "What the auditor brings: the context"). In the example, the auditor expects about 7% more merchandise orders and about 4% more service invoices than in FY24 (`AE1`), knows of a lift maintenance contract that started in March 2025 (`K1`), and has an investigation threshold of 100,000 GBP approved by the engagement manager. The cases built from events have no context, and `je-streams` takes none. Context helps read the views; it is never reported as something the data showed. It is closest to inquiry, what the auditor was told or expects, and an answer to inquiry is not from an independent source, so it needs corroborating evidence ([ch. 7](../../var/arens-16/11-ch07.md); [[#^arens-2017|Arens et al. 2017]]). A known event is a statement by management, to corroborate.

## The people behind the entries

- **Posting user:** the user account an entry was posted under: a person, or a system account such as `SYS_PAY`. It says who posted the entry, and nothing of who prepared, reviewed or approved it. pwcHalo calls it the preparer; the cases name the view `posting_users` and its column `posting_user`.
- **Preparer:** the person who prepares an entry, beside its reviewer and approver. The ledger doesn't record who that was, so the views can't show it. It is one of the roles a question can ask (`ask`).
- **Approver:** who authorizes it. The views hold no approver data, so they show nothing about approvals.
- **Process owner:** who is responsible for the process the entries come from, and the person to ask about it.
- **System owner:** who is responsible for an interface or a batch, and the person to ask how it runs.
- **Management:** who explains what happened. Management's explanation is something to corroborate, not evidence that settles a question.

## The auditor's decisions

Behind every view the auditor makes the same decision, over and over:

```text
Is this activity what we expected?
  ├─ yes → it stays part of the understanding of the stream
  └─ no, or unclear
       ↓
     Is it a meaningful change?
       ↓
     Could it affect the transaction flow, the critical path,
     the process, the people, the systems or the posting pattern?
       ↓
     Is there enough to understand it?
       ├─ yes → update the understanding
       └─ no  → decide the follow-up: an inquiry, a drill-down
                in an analyzer, more data, or other work
```

And within it, a few recurring pairs:

- expected, or needs more understanding;
- routine, or changed and non-routine;
- a change in activity, or a change in who is responsible;
- an expected other-side account, or an unexpected one;
- a recurring timing pattern, or a period-end matter;
- an ordinary posting pattern, or one to investigate;
- enough understanding to go on, or more work needed.

One decision is not made here: whether a ROMM exists. The question at this stage is whether an observation deserves further consideration for its possible effect on a stream, on the class of transactions it belongs to, or on the risk assessment. That is where the helper stops: risk assessment procedures help the auditor understand the entity in order to assess risk, and never give enough evidence for an opinion ([ch. 9](../../var/arens-16/13-ch09.md); [[#^arens-2017|Arens et al. 2017]]).

## Signals that are not conclusions

What the views show often looks like more than it is:

- **A name is not a nature.** A source called `AP-NONPO` does not show that its vouchers have no purchase order, and a posting user called `SYS_PAY` does not show that its entries are automated.
- **Concentration is not a segregation-of-duties issue.** One posting user with most of the activity says nothing about access or approvals without role and approval data.
- **An unexpected other-side account needs understanding, not a verdict.** It may be a compound entry, a reclassification, a processing alternative, another stream, or a changed one. An explanation that fits what the auditor expected is not yet evidence for it: against that trap the book asks the auditor to make the opposing case and consider other explanations ([ch. 6](../../var/arens-16/10-ch06.md), Table 6-1; [[#^arens-2017|Arens et al. 2017]]).
- **Appearing together is not a cause.** A new source and a December spike in the same year do not show that one caused the other.

## Words

| Word | Meaning here |
|---|---|
| Significant class of transactions | as above: the auditor judges which classes are significant, and the helper names none |
| Stream | one kind of business activity that posts to the account, such as the weekly payment run; a reading of the views |
| ROMM | risk of material misstatement: the auditor's to assess, never the helper's |
| JE | journal entry |
| Population | the journal entries posted to the account in the periods compared: information produced by the entity, and no audit evidence on its own |
| View | a table of totals over the population by one attribute or by two; in data modeling, an aggregate |
| Posting user | the user account an entry was posted under; pwcHalo's preparer |
| OSJE | other side of the journal entry: the account on the other side of a posting, the other-side account |
| Posting pattern | a group of entries with the same pattern of accounts debited and credited |
| Critical path | the route from a business event to the financial statements |
| Walkthrough | following one transaction through the process to confirm the understanding of it |
| JE testing | selecting entries from the ledger and examining their support |
| Materiality | the size of misstatement that would matter to a reader of the statements; the auditor's to set ([ch. 8](../../var/arens-16/12-ch08.md)) |
| pwcHalo | the analytics platform that gives the views |

## Open

- What auditors actually consult, and in what order, for two or three processes. The views add up a small part of the records an auditor can consult, and which part auditors use first is not known.
- Whether pwcHalo offers views across two attributes, such as December by source, which would answer questions the single views cannot. Code builds two such views for the simulated case of WS001.
- Which fields of the audit context to add next. Since `audit-context@3` a case can carry the prior year's understanding (prior streams, controls, users and roles); assertions, risks and materiality are what the auditor has and a case does not yet carry.
- Whether auditors want the helper's answer organized by audit area, as the executive summary of pwcHalo's own summary page is.
- A broader product, an evidence workspace that follows an investigation through the subledger and the documents, is not the goal. The helper is the first, bounded step: one population, through its views, once.

## Where it came from

- The owner's notes on the PCAOB domain: the hierarchy, the views, the posting pattern, the critical path, the client's roles, and signals that are not conclusions.
- The owner's transcription of the prompts behind pwcHalo's summary page: the definition of a significant class of transactions, how the page is used, and the two ways posting patterns are built.
- The owner's notes on the data from the statements down, the fields of an entry, what else the auditor knows, and what a few views cannot answer; and on the auditor's jobs: the decision flow and the recurring pairs.
- A report on views as totals of one hidden table, and the bounds that follow.
- [[docs/domain/domain-concepts|The domain concepts]]: the current words, and the views by two attributes.
- The textbook, for inquiry, risk assessment procedures, judgment traps, materiality and negative assurance ([[#^arens-2017|Arens et al. 2017]]).

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
