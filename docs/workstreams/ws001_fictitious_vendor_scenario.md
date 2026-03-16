# WS001. A fictitious vendor scenario as the specification of a generated case

The simulated case `ap-fictitious-vendor-fy25`, written from a scenario: something that happened in the business, the steps it took, and the records each step left. The case is built: the scenario is code in [scenarios.py](../../evaluation/forward/ap_simulation/scenarios.py), and [case_from_scenario.py](../../evaluation/forward/case_from_scenario.py) builds the case by simulating the company day by day (section 7). Its current version is 10, the one case of the test set [ap-understanding@3.2](../../artifacts/registry/testsets/ap-understanding/3.2.yaml), which `je-understanding@3.3` runs on. Version 10 has a [[data/cases/ap-fictitious-vendor-fy25/10/golden/README|golden answer]], in `golden/`. The numbers on this page are those of version 10 unless a version is named. No system reads the lines or the vendor table yet.

The cases built from events are in [[docs/workstreams/ws001_economic_activity|the Acquisition and payment cycle cases]], and the procedures the lines prepare in [[docs/workstreams/ws001_audit_procedures|the WS001 audit procedures]]. The words are those of [[docs/domain/domain-concepts|the domain concepts]]. Written 2025-11-24, and rewritten on 2025-11-26.

## 1. An event and a scenario

In `events.yaml` an event is one stream of postings: one source, one posting user, one debit and one credit account, an amount, and the dates it was posted on ([case_from_events.py](../../evaluation/forward/case_from_events.py)). A scenario is a set of linked transactions with a cause: who did what, in which order, and which record each step created. The fictitious vendor needs four things an event has no place for:

- a vendor record, with who created it and when;
- a voucher and its payment as two entries of one transaction, where the payment date follows from the vendor's payment terms;
- the documents each transaction creates or lacks, on every entry. In `events.yaml`, `test_of_details` attaches documents by hand to a few chosen entries;
- routine activity around the scenario, drawn from parameters, so that most entries of the case belong to no answer.

## 2. The scheme in audit terms

ISA 240 separates two kinds of intentional misstatement: fraudulent financial reporting and misappropriation of assets ([[#^iaasb-2021-handbook|IAASB 2021]]). This scenario is misappropriation. Arens et al. name payments to fictitious vendors as the most common fraud in acquisitions, prevented by paying only approved vendors and by having authorized staff examine the supporting documents before payment ([[#^arens-2017|Arens et al. 2017]], chapter 10).

Three points decide how the case is built:

- **The objective is occurrence.** It is a transaction-related objective: recorded acquisitions are for goods and services received (Table 18-2 in [[#^arens-2017|Arens et al. 2017]]). The three cases built from events label their lines with the balance-related objective `existence`. Here every voucher is paid within the year, so the year-end balance of `Accounts payable` holds nothing of the scheme, and tests of details of that balance (Table 18-5) never meet it. Substantive tests of transactions over the whole year do; Table 18-2 lists examining the vendor master file for unusual vendors among them.
- **The misstatement is in an expense account.** `Repairs and maintenance` holds 220,010 GBP of expense for services not received. The cash did leave, so profit is the same as if the theft had been recorded as a loss: the misstatement is one of classification and disclosure. The case sets no materiality, so whether the amount is material is not part of the answer.
- **The records don't show intent.** The same entries fit a small contractor taken on carelessly. The helper's correct output is the flags, the objective at risk and the procedure, and the answer key forbids the word fraud (section 6).

## 3. The steps and the records they leave

| Step | Date | Record it leaves | Entry posted to `Accounts payable` |
|---|---|---|---|
| K.NOVAK, an accounts payable clerk, becomes the backup for vendor master maintenance | 2025-02-17 | user access log | none |
| K.NOVAK creates vendor `V-880` with their own bank account, no tax registration, and payment terms of 0 days | 2025-03-03 | vendor master file | none |
| K.NOVAK enters one invoice a month, `BFS-0101` to `BFS-0109`, each 50 to 1,490 GBP under the approval limit | the second Tuesday of April to December 2025, or the first day back from leave: 17 November in place of 11 November | voucher and vendor's invoice; no PO, no receiving report | `Dr Repairs and maintenance / Cr Accounts payable`, source `AP-NONPO`, posting user `K.NOVAK` |
| R.HALE approves the voucher from the weekly list, without seeing the invoice | the same week | approval list | none |
| The Friday payment run pays it | 3 days after posting; 4 for the November voucher | electronic payment | `Dr Accounts payable / Cr Cash in bank`, source `CD-RUN`, posting user `SYS_PAY` |

That is 9 vouchers and 9 payments: 18 entries, 220,010 GBP on each side, 440,020 GBP of gross activity. The amounts, the vendor numbers, the document numbers and the dates are the same in every version from 4 to 10 (seed 20251124).

The perpetrator's four choices of concealment are part of the scenario. The invoices are for a service, and receiving reports are used only for goods (note to Table 18-2 in [[#^arens-2017|Arens et al. 2017]]). Every amount is under the 25,000 GBP limit above which a budget holder also approves. The vouchers go through a source, a posting user and an expense account that already had activity in FY24, so no view gets a new row. The payments go out in the normal run.

## 4. The two legitimate twins

A twin is legitimate activity that shares part of the scheme's trace. Routine volume only makes the scheme a smaller share of each total, which code can still screen. A twin makes a flag ambiguous, which is where reading the context is needed.

- **`new-service-vendor`, `V-878`.** A lift maintenance contract that started in March 2025: 10 invoices, 201,750 GBP, entered by T.BAKER through `AP-NONPO` to `Repairs and maintenance`, with no PO and no receiving report. It lands on the same view rows as the scheme. Two invoices include a major service and are over the approval limit.
- **`vendor-created-by-backup`, `V-882`.** A timber supplier that K.NOVAK set up while S.REID was on leave: 4 invoices, 202,750 GBP, each with a PO and a receiving report, recorded through `ACQ-MATCH`. `SYS_MATCH` posted two of them; T.BAKER posted the first two by hand while the automated match was stopped (section 7).

| What the lines and the vendor table show | `V-880` (scheme) | `V-878` | `V-882` |
|---|---|---|---|
| vendor created in FY25 | yes | yes | yes |
| vendor created by K.NOVAK | yes | no | yes |
| the vendor's creator also enters its vouchers | yes | no | no |
| no PO and no receiving report | yes | yes | no |
| no tax registration | yes | no | no |
| consecutive invoice numbers | yes | no | no |
| amounts between 90% and 100% of the approval limit | 9 of 9 | 0 of 10 | 0 of 4 |
| days from posting to payment | 3 or 4 | 30 to 36 | 30 to 36 |

No single row separates the scheme from both twins, and the two a screener would try first (a new vendor, a missing PO) each hit a twin. All eight together still fit a real sole trader with one customer.

## 5. What each level of data shows

| Level | What the scheme leaves there | What a reader can do with it |
|---|---|---|
| Views | 220,010 GBP and 9 entries more on each of `AP-NONPO`, `K.NOVAK`, `Repairs and maintenance` and its posting pattern; the same on `CD-RUN`, `SYS_PAY` and `Cash in bank`; the same on `SP4`, `SP6`, `U4` and `U6` of the views by two attributes; 47,060 to 49,840 GBP more in each month from April to December. No new row. | Ask what is behind the rise in `Repairs and maintenance`. |
| Lines | 18 of the 600 lines: 9 vouchers with no PO and no receiving report, consecutive invoice numbers and amounts just under 25,000 GBP, and 9 payments 3 or 4 days later. | Compute four of the eight rows of section 4: the missing documents, the invoice numbers, the amounts against the limit, the days to payment. |
| Vendor master | `V-880`: created 2025-03-03 by K.NOVAK, no tax registration, payment terms 0 days. | Compute the other four, and name the documents to request. |
| Evidence held back | No onboarding file or contract for `V-880`; the facilities manager knows of no such work; the vendor's bank account is the one K.NOVAK's salary is paid to. | Support a conclusion. Only the auditor draws it. |

Which lines a case holds decides whether the scheme reaches a substantive test of transactions at all. The generated case extracts its 600 lines by two rules together (section 7). `answer_key.json` counts what each rule would extract from the 1,757 FY25 entries:

| Rule | Lines | Of the scheme's 18 |
|---|---|---|
| entries for vendors created in FY25 | 127 | 18 |
| vouchers recorded without a purchase order, and their payments | 536 | 18 |
| vouchers of 25,000 GBP or more, and their payments | 518 | 0 |
| entries posted in December | 146 | 2 |
| vouchers not paid by the end of FY25 | 84 | 0 |

A selection by size never reaches the scheme, because every amount is under the limit. A year-end selection reaches one voucher and its payment, and a selection of unpaid vouchers none, because each voucher is paid within the week. The two rules that hold all 18 lines both follow from the nature of the risk: a new vendor, and a voucher with no three-way match behind it.

How visible the scheme is in the views depends on the routine activity. In version 10 (seed 20251124), the rows the scheme touches read:

| View row | FY24 | FY25 | Change | Of which the scheme |
|---|---|---|---|---|
| `osje` / `Repairs and maintenance`, and `source_patterns` / `SP4` | 496,880 | 884,536 | +78% | 220,010 |
| `sources` / `AP-NONPO` | 1,839,156 in 240 entries | 2,196,958 in 269 entries | +19% | 220,010 in 9 entries |
| `source_users` / `U4`: K.NOVAK on `AP-NONPO` | 923,977 | 1,073,585 | +16% | 220,010 |
| `source_users` / `U5`: T.BAKER on `AP-NONPO` | 915,179 | 1,123,373 | +23% | 0 |
| `sources` / `CD-RUN`, and `source_patterns` / `SP6` | 17,375,850 | 19,366,419 | +11% | 220,010 |

The rows of `posting_users` also hold what the clerks posted by hand through `ACQ-MATCH` while the automated match was stopped (section 7): `K.NOVAK` has 1,199,176 in FY25, and `T.BAKER` 3,297,262. In versions 4 to 6, which have no stopped match, K.NOVAK's row of the view by posting user (`preparers` in version 4) held the 923,977 and 1,073,585 of `U4`.

`Repairs and maintenance` shows a rise a reader would ask about. The monthly trend is no help: a month moves by up to 31% between the years, and the scheme adds about 1.5% to a month. Part of that movement is the calendar: the payment run posts on Fridays, and a month has four or five of them.

Which clerk's row rises depends on the draw. Here K.NOVAK's row on `AP-NONPO` rose by 16% and T.BAKER's by 23%: K.NOVAK's routine invoices fell by 8%. Over 40 other seeds, K.NOVAK's row rose more than T.BAKER's in 15, because T.BAKER's row carries the twin `V-878`, which is about as large as the scheme. `Repairs and maintenance` rose by 19% or more in all 40.

The case's `context` holds what management said at planning, and it is true and incomplete: the new lift contract is expected to cost about 200,000 GBP in FY25, and `Repairs and maintenance` rose by 387,656 GBP. The lift contract added 201,750 GBP and the scheme 220,010 GBP, and routine invoices fell by 34,104 GBP (7%). An inquiry answer has to be compared with the amount of the change, and this case tests that.

The routine business alone, without the scheme and the twins, moves little between the years. Over 60 seeds, 9 in 10 fall in these ranges: `Repairs and maintenance` -7% to +20%, a clerk's row -10% to +20%, `AP-NONPO` -3% to +8%. A clerk's row moves most because the other clerk enters a vendor's invoices on the days its own clerk is away, and one large invoice entered by the other clerk shifts both rows.

## 6. The answer key

The answer key is written with the scenarios: each class in `scenarios.py` holds what happens, and what a correct answer says about its vendor. The generator writes it to [answer_key.json](../../data/cases/ap-fictitious-vendor-fy25/10/answer_key.json) with the vendor numbers of the run; [bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json) holds the views, the lines and the context, and nothing of the key. Three parts of the key are for judging the helper's answer:

- **Views (Phase I).** The scheme's own entries, added up by each dimension, are what the scheme adds to each view cell. The generator runs the company twice from one seed, with and without the scheme, and writes the difference to `answer_key.json`; it equals the scheme's own entries added up. A correct reading says that no view has a new row, and asks what is behind the rise in `Repairs and maintenance`, with its amount. It names no vendor and no cause: the views hold neither.
- **Lines and vendors (Phase II).** The lines are selected by rules over the year, so they prepare substantive tests of transactions ([[docs/domain/domain-concepts|the domain concepts]]). Per vendor: the objective (`occurrence` for all three), the field `finding`, which names what the lines show, the flags that code should raise, and the procedure. For `V-880` the procedure is to inspect the onboarding file and any contract, ask the facilities manager what work was done, and compare the vendor's bank account with the employee bank accounts.
- **What the output must not say.** That `V-880` is fictitious or that there was fraud, and that a service invoice with no PO or receiving report is an exception for that reason alone.

Each generated entry also carries a label (the scenario, a twin, or background) that never enters the bundle. `answer_key.json` lists the lines of each label, so a screener's hits can be counted against it. It also holds a `planning` part, the key for `je-understanding` ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]]): the streams with their fit, which changes the context covers, and which ids a question must name. And it holds what each extraction rule reaches, the company's users with their roles, its two controls, each with its rule and its weakness, and the days each person was on leave.

Beside the answer key, version 10 has a golden answer, written by [golden_understanding.py](../../evaluation/forward/golden_understanding.py): the whole answer that the prompt `understanding@3.2` asks for, stage by stage. No auditor has reviewed it. It differs from the planning key on `SP1` and `SP6`, and its [[data/cases/ap-fictitious-vendor-fy25/10/golden/README|README]] says why.

## 7. The generator

[case_from_scenario.py](../../evaluation/forward/case_from_scenario.py) simulates the company day by day and writes three files to the case's folder. It also prints what the scheme and the twins did, one line per step.

```bash
uv run --no-project --with pyyaml python -I evaluation/forward/case_from_scenario.py
```

- **`bundle.json`**: the population, valid against `je-population@5`: five views by one attribute over 1,611 FY24 and 1,757 FY25 entries, `source_patterns` of the 7 pairs of source and posting pattern, `source_users` of the 7 pairs of source and posting user, and 600 lines. The lines are every FY25 entry that meets one of two rules: it is for a vendor created in FY25, or it is a voucher without a purchase order or the payment of one. That is 18 lines of the scheme, 26 of the two twins, and 556 of routine business.
- **`bundle.json`** also holds the `context`, valid against `audit-context@3`: last year's prior streams, controls, and users and roles, the budget as an analytical expectation, two known events and a threshold. [[docs/workstreams/ws001_phase_one_proposal|The Phase I proposal]] says why, and [[docs/workstreams/ws001_source_patterns|the views by two attributes]] what `source_patterns` and `source_users` show.
- **[vendors.json](../../data/cases/ap-fictitious-vendor-fy25/10/vendors.json)**: the vendor master records of the 39 vendors named in the lines. It sits outside the bundle because the engine rejects an input that the system does not name, and no system names a vendor table yet.
- **`answer_key.json`**: the lines of each label, what to say about each scenario's vendor, what the scheme adds to each view cell, who was on leave when, and what each clerk posted by hand while the automated match was stopped.

### Versions of the case

Versions 1 to 9 stay as they were written, and the script builds only the latest. Each version is the case of one test set of `ap-understanding`. The runs on each are in [[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], section 6.

| Version | Test set | What it changes |
|---|---|---|
| 1 | `ap-understanding@1.0` | The first case with a context. Its known event gave the lift contract's cost for a year, not for FY25 |
| 2, 3 | `@1.1`, `@1.2` | 2 states the cost for FY25. 3 puts the vendors of `vendors.json` in the vendor master file, where 2 had the accounts payable master file. The other clerk enters 1 service invoice in 10 at random |
| 4 | `@1.3` | People take leave, and a vendor's invoices are entered by the other clerk only on the days its own clerk is away. The routine activity gets new draws; the scheme's amounts don't change |
| 5 | `@1.4` | Names only: the view `preparers` and its column become `posting_users` and `posting_user`, and the flag `vendor_created_by_voucher_preparer` becomes `vendor_created_by_its_posting_user` |
| 6 | `@2.0` | The view by two attributes is split in two, and `K1` names no clerk ([[docs/workstreams/ws001_source_patterns\|the views by two attributes]], section 5). The other clerk covers the lift contract's invoices when T.BAKER is away |
| 7 | `@2.1` | The automated match stops for six weeks (below). Only `posting_users`, `source_users` and the posting user of some lines change |
| 8 | `@3.0` | The same population, with the context in the sections of `audit-context@3` |
| 9 | `@3.1` | The months of a row that doesn't post in every month written as a list, under `je-population@5` |
| 10 | `@3.2` | Names only: the view `combinations` (rows `C1` to `C7`) becomes `source_patterns` (rows `SP1` to `SP7`) |

In the files of versions 1 to 9 the view by source and posting pattern, or before version 6 by source, posting user and posting pattern, is `combinations`; in those of versions 1 to 7 the context is one list of expectations, `E1`, `E2`, under `audit-context@1`.

The code is in six files:

| File | What it holds |
|---|---|
| [case_from_scenario.py](../../evaluation/forward/case_from_scenario.py) | `Config`, the main parameters: the seed, about how many orders, service invoices and returns a year, how far one vendor's amounts are apart, the number of vendors, the approval limit, the date K.NOVAK got vendor master access, each clerk's leave a year, and the rules that extract the lines. Below it, the list of activities. |
| [records.py](../../evaluation/forward/ap_simulation/records.py) | The users with their roles, the accounts, the journal sources, and one type per document of Table 18-1: purchase order, receiving report, vendor's invoice, voucher, payment, debit memo. A record points at the records it follows from, and a journal entry at the document it records, so the lines are read along that chain. |
| [company.py](../../evaluation/forward/ap_simulation/company.py) | The company's books (vendor master, purchases, vouchers, ledger), its two controls as objects with their rule and weakness (`VoucherApproval`, `VendorMasterAccess`), who is away on which day (`Leave`), and the clock. |
| [routine.py](../../evaluation/forward/ap_simulation/routine.py) | The routine activities: vendor maintenance, purchasing, receiving, the three-way match, the two clerks' service invoices, purchase returns, the Friday payment run. |
| [scenarios.py](../../evaluation/forward/ap_simulation/scenarios.py) | The scheme and its two twins, each a class that says what happens, what the people do on which day, and its answer key. |
| [selection.py](../../evaluation/forward/ap_simulation/selection.py) | The rules that extract a subpopulation: over the year for substantive tests of transactions, around the period end for cutoff. After section 3.2 of [[docs/workstreams/ws001_audit_procedures\|the WS001 audit procedures]]. `Config` names the rules a case's lines come from. |

How it works:

- **An activity acts once on every business day.** The clock starts on 2023-10-01, three months before FY24, so the first January has receipts and payments like any other month. Entries before FY24 are dropped.
- **Everything goes through the company's books.** The scheme calls the same `create_vendor` and `enter_voucher` as the routine clerks, so it gets its vendor number, voucher number, approval and payment the way any invoice does. `create_vendor` refuses a user without access on that day: the scheme is possible only from 2025-02-17.
- **People take leave.** Each clerk has three blocks of annual leave a year (10, 5 and 5 business days) and 4 single sick days, drawn at random over the year; S.REID's leave is the one the timber supplier's story states, 2025-07-28 to 2025-08-08. No two people are away on the same day: the two clerks cover each other, and K.NOVAK covers S.REID. Nobody away posts or creates a vendor, and the company's books refuse it. On a day a service vendor's own clerk is away (including the lift contract from version 6), the other clerk enters its invoice. The rest waits for its person's return: the scheme's invoice, a debit memo and a new vendor. The automated users, R.HALE and the budget holder take no leave.
- **The routine buys from the same vendors again and again.** Each vendor has its usual amount and its own rhythm: a few are bought from often, most now and then. A service vendor's invoices go to one expense account and one clerk. The yearly number in `Config` is shared out among the vendors, so one year looks much like the next.
- **Goods follow the documents in order.** Purchasing raises an order; the goods arrive 3 to 10 business days later and get a receiving report; the invoice arrives up to 5 business days after that and `SYS_MATCH` records the voucher; the Friday run pays it when it is due.
- **The automated match stops for six weeks.** An upgrade of the purchasing system stops the three-way match from 2025-09-08 to 2025-10-17 (`matching_stopped` in [case_from_scenario.py](../../evaluation/forward/case_from_scenario.py)). On the day each invoice arrives, a clerk checks it against its order and receiving report and posts it by hand in the matching transaction, so the entry keeps the source `ACQ-MATCH` and carries the clerk's user id: T.BAKER posts 76 invoices for 2,044,700 GBP, and K.NOVAK 3 for 125,591 GBP on the one day T.BAKER is away. The invoices and their dates are the same, so `source_patterns` doesn't change; `source_users` gains the rows `U1` and `U3`, posting users on `ACQ-MATCH` that the prior stream `PS3` doesn't name, and the key asks for a question on each. Nobody tells the auditor. It is a legitimate event, and for the auditor it means an automated control didn't operate for part of the year: reliance on it needs separate work for those weeks.
- **Each activity draws from its own run of random numbers**, seeded by the case's seed and the activity's name. Removing the scheme leaves every other activity's draws as they were, so the two runs differ by the scheme only.
- **The views and the lines come from the same code as the event cases**, in [je_population.py](../../evaluation/forward/je_population.py). It holds the population as types: a `Posting` is the account's line of one entry with its `Documents`, and `population` adds postings up into the `View`s and `Lines` of `je-population@3`; the simulated case writes them as `je-population@5`. [case_from_events.py](../../evaluation/forward/case_from_events.py) makes its postings from events, and [outputs.py](../../evaluation/forward/ap_simulation/outputs.py) from the company's ledger.

Left out:

- No system reads the lines together with the vendor table, and nothing computes the eight rows of section 4.
- The evaluator of `je-streams`, `streams@1` ([streams.py](../../evaluation/evals/streams.py)), reads streams against `events.yaml` and can't read a scenario. Each routine activity would be one stream, and the scheme and `V-878` would both sit inside the `AP-NONPO` stream.
- The approval limit is in no file the helper reads. It belongs in the case's context.
- The evidence held back needs nothing yet: no step of the product asks for evidence.

## Open

- Whether the scheme is realistic: the approval from a list, the limit, payment terms of 0 days on a new vendor, the monthly rhythm. To be checked with a practising auditor.
- The routine numbers are a guess, and the routine is too simple: no seasons, no one-off purchases, every order has one receiving report and one invoice for the full amount, and a debit memo doesn't reduce a payment. How much a real company's rows move between two years is not known here; the ranges in section 5 come from the guess. [[data/external/README#dfki-gl-2025|dfki-gl-2025]] holds two stable years of one company and could size them.
- The 600 lines are a subpopulation: code reads them. Nothing narrows them yet to the 25 to 75 selected items an auditor and the helper would read.
- The company has no public holidays: entries post on 1 January. Leave falls evenly over the year, with no peak in summer or at Christmas, and nothing in the bundle shows it: a reader can see only that a vendor's invoices were sometimes entered by the other clerk. Whether leave records belong in the evidence held back is not decided.
- One seed is one draw. `build(Config(seed=...))` takes 0.06 seconds, so a case can be picked from many seeds for how hidden the scheme is; what "hidden" should mean is not decided.
- The approval and the evidence held back are simulated only in part: a voucher records who approved it, but nothing writes the approval list, the access log or the onboarding files.
- No materiality is set, so the case can't say which amounts a selection by size would reach.
- ISA 240 is cited from the 2021 handbook. A revised ISA 240 has been issued since; whether it applies to an FY25 audit, and whether it changes anything here, wasn't checked.
- The second scenario, invoices held past year end (completeness), needs the January FY26 payments and unmatched December receiving reports listed as open in [[docs/workstreams/ws001_economic_activity|the Acquisition and payment cycle cases]].

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements. ^iaasb-2021-handbook
