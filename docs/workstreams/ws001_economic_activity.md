# WS001. The Acquisition and payment cycle behind the test cases

How the three cases built from events model Accounts payable as the hub of a company's acquisition and payment cycle ([[#^arens-2017|Arens et al. 2017]]): what happens in the business, which journals and which documents of Table 18-1 record it, and how a case's `events.yaml` produces both `population.views` and `population.lines` in its `bundle.json`. The three cases are built. Version 2 of each, in `je-population@3`, is in [`ap-streams@1.1`](../../artifacts/registry/testsets/ap-streams/1.1.yaml), which `je-streams@3.4` runs ([[docs/workstreams/ws001_transaction_streams|the transaction streams system]]). Version 1, in `je-population@1`, has the same events, rows and numbers, with the view `preparers` and the key `preparer`; it is in `ap-streams@1.0`, and `ap-minimal-fy25@1` is also the one case of `ap-minimal@1.0` and `@1.1`. The simulated case of `je-understanding` is built another way, by simulating a company ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]]).

The words for the data are those of [[docs/domain/domain-concepts|the domain concepts]]. What the auditor, code and the model each do with a bundle, and how many lines a real audit holds, are in [[docs/workstreams/ws001_audit_procedures|the WS001 audit procedures]]. How Arens et al. organize an audit is in [[docs/sources/arens-audit-workflow|their audit workflow]].

## 1. The cycle and its hub account

Arens et al. divide the audit of financial statements into transaction cycles that follow the journals where transactions are recorded ([[#^arens-2017|Arens et al. 2017]]). In their chapters 18 and 19, the acquisition and payment cycle covers obtaining goods and services from vendors and paying for them, and Accounts payable is at its center: nearly every acquisition on account credits Accounts payable, and every payment to a vendor or purchase return debits it.

Accounts payable is a liability, so its direction is the opposite of an asset's:

- **Credits (`Cr Accounts payable`)** recognize new unpaid obligations for goods and services received before the balance sheet date.
- **Debits (`Dr Accounts payable`)** reduce or settle obligations: cash disbursements, debit memos for purchase returns and allowances, reversals and reclassifications.

In the five views of an event case, amounts are gross activity: the sum of absolute debit and credit postings to Accounts payable. Cash disbursements and acquisitions both add to a row's total, and only `posting_patterns` shows whether Accounts payable was debited or credited.

## 2. Classes of transactions, business functions and documents

Chapter 18 defines three classes of transactions inside the cycle, and chapters 10 and 18 add general-journal entries at the period end that skip the routine processing of the subledger ([[#^arens-2017|Arens et al. 2017]]). Each event of `events.yaml` names its class (`transaction_class`) and its business function (`business_function`):

| Class of transactions | Business function (Table 18-1) | Journal sources in the cases | Effect on Accounts payable | Documents and records on the audit trail |
|---|---|---|---|---|
| `acquisitions` (goods and services) | processing purchase orders, receiving goods and services, recognizing the liability | `ACQ-JOURNAL`, `ACQ-POST`, `INS-VOUCHER`, `EDI-INVOICE`, `EDI-FREIGHT` | `Cr Accounts payable` against `Inventory`, `Equipment`, `Prepaid insurance` or an expense account | purchase order (`po`), receiving report (`receiving_report`, `receiving_date`), vendor's invoice (`invoice`), voucher (`voucher`), the vendor master file (`vendor`) |
| `cash_disbursements` | processing and recording cash disbursements | `CD-JOURNAL`, `CD-BATCH` | `Dr Accounts payable / Cr Cash in bank` | the check or electronic payment (`payment`), the voucher (`voucher`) and invoice (`invoice`) it settles |
| `purchase_returns` (returns and allowances) | recognizing the liability, here its reduction | `DM-JOURNAL`, `DM-REBATE` | `Dr Accounts payable / Cr Purchase returns and allowances` | the vendor's debit memo (`debit_memo`), the voucher (`voucher`), the vendor (`vendor`) |
| `general_journal` (adjustments at the period end; function `period_end_adjustment`) | cutoff or reclassification at the period end | `MANUAL-JE` | either side: accruals at the year end (`Cr`), January reversals (`Dr`), or reclassifications such as `Cr Notes payable` (`Dr`) | a general-journal working paper; often no voucher, purchase order or vendor's invoice, and it may cite a receiving report or a note agreement |

Each entry posted to Accounts payable carries its `source`, `posting_user`, posting date, `other_side_account` and amount. The selected lines in `population.lines` also carry the document numbers above.

## 3. How the entries are added up into the five views

`population.views` adds up every entry posted to Accounts payable in both periods by five attributes, with no link from the rows of one view to those of another:

| View | Groups postings by | What it shows about the business |
|---|---|---|
| `sources` | journal, batch or EDI interface | which journals and supplier interfaces posted to Accounts payable |
| `posting_users` | posting user: a person or a system account | which system accounts (`SYS_AP`, `SYS_PAY`) or staff (`J.MILLER`, `M.PATEL`, `A.CHEN`) the entries were posted under |
| `osje` | other-side account | what Accounts payable was paired with: `Cash in bank`, `Inventory`, `Equipment`, `Prepaid insurance`, `Notes payable` or an expense |
| `trend` | calendar month | how activity spread across the twelve months of each year |
| `posting_patterns` | the accounts debited and credited | which postings credited Accounts payable (new obligations) and which debited it (disbursements, returns, reversals, reclassifications) |

## 4. The three cases

`ap-minimal-fy25@2` ([events.yaml](../../data/cases/ap-minimal-fy25/2/events.yaml), [bundle.json](../../data/cases/ap-minimal-fy25/2/bundle.json)), Entity A, in USD, covers the three classes of transactions over two years, with one system account, `SYS_AP`, as the posting user of two events:

| Event | Class | FY24 | FY25 | Source | Posting user | Other side | Status |
|---|---|---|---|---|---|---|---|
| `cash-disbursements` | `cash_disbursements` | 100,000 each month | 100,000 each month | `CD-JOURNAL` | `SYS_AP` | `Cash in bank` | `unchanged` |
| `inventory-acquisitions` | `acquisitions` | 500,000 in Apr and Oct | 500,000 in Apr and Oct | `ACQ-JOURNAL` | `J.MILLER` | `Inventory` | `unchanged` |
| `edi-equipment-acquisition` | `acquisitions` | none | 3,000,000 on 2025-12-30 | `EDI-INVOICE` | `SYS_AP` | `Equipment` | `started` |
| `purchase-returns` | `purchase_returns` | 300,000 in Mar and Sep | none | `DM-JOURNAL` | `R.SINGH` | `Purchase returns and allowances` | `stopped` |

The other two cases of `ap-streams@1.1`:

- `ap-changed-fy25@2` ([events.yaml](../../data/cases/ap-changed-fy25/2/events.yaml), [bundle.json](../../data/cases/ap-changed-fy25/2/bundle.json)), Northstar Retail Ltd, in GBP. It tests two kinds of recurring change: a monthly payment run that rises (`CD-BATCH`, 960,000 to 1,320,000, 12 entries in each year) and merchandise purchases that grow in number and size (`ACQ-POST`, 500,000 in 2 entries to 1,200,000 in 3), which change by different amounts (360,000 and 700,000). It also holds an annual insurance voucher that doesn't change (`INS-VOUCHER`, 300,000, chapter 19), a carrier's EDI feed that started (`EDI-FREIGHT`, 900,000), and supplier rebates by debit memo that stopped (`DM-REBATE`, 680,000). Two posting users each post through two sources: `SYS_PAY` (`CD-BATCH`, `EDI-FREIGHT`) and `M.PATEL` (`INS-VOUCHER`, `ACQ-POST`).
- `ap-multi-stream-fy25@2` ([events.yaml](../../data/cases/ap-multi-stream-fy25/2/events.yaml), [bundle.json](../../data/cases/ap-multi-stream-fy25/2/bundle.json)), Entity A, in USD. One general-journal source, `MANUAL-JE`, posted by `A.CHEN`, carries three streams that only `posting_patterns` separates: `P3`, accruals of repairs at the December cutoff (`Dr Repairs and maintenance / Cr Accounts payable`, 410,000 in FY24 and 650,000 in FY25); `P4`, January reversals (`Dr Accounts payable / Cr Repairs and maintenance`, 220,000 in each year); and `P5`, a September reclassification of an overdue supplier balance into an interest-bearing `Notes payable` (`Dr Accounts payable / Cr Notes payable`, 340,000, the classification objective of Table 18-5).

## 5. The FY25 lines and the documents they point to

`population.lines` holds a selection of the FY25 lines posted to Accounts payable, each with the numbers of its documents (`voucher`, `vendor`, `po`, `receiving_report`, `receiving_date`, `invoice`, `debit_memo`, `payment`). The bundle states the rule of each selection in `lines.selection`: in `ap-minimal-fy25@2`, the December entries and the entries of 500,000 USD or more, 4 of 15; in `ap-changed-fy25@2`, the acquisitions of 400,000 GBP or more, 5 of 18; in `ap-multi-stream-fy25@2`, every `MANUAL-JE` and `ACQ-JOURNAL` entry, 5 of 17.

| Case and line | Posting | Documents on the line | What happened in the client's process |
|---|---|---|---|
| `ap-minimal-fy25@2` `L001`, `L002` | `ACQ-JOURNAL`, 500,000 in April and October, `Cr Accounts payable` | `VCH-2501` and `VCH-2502`, `PO-45011` and `PO-45089`, `RR-8104` and `RR-8520` dated before posting, `INV-61022` and `INV-64890` | routine seasonal purchases of inventory, with order, receipt, invoice and voucher in the same month |
| `ap-minimal-fy25@2` `L003` | `EDI-INVOICE`, 3,000,000 on 2025-12-30, `Cr Accounts payable` | `VCH-2590`, `PO-45150`, `EDI-99014`, `RR-8902` with `receiving_date` 2025-01-03 | the supplier sent an electronic invoice on 30 December that posted to Accounts payable, and the warehouse logged the goods on 3 January |
| `ap-minimal-fy25@2` `L004` | `CD-JOURNAL`, 100,000 on 2025-12-31, `Dr Accounts payable` | `VCH-2584`, `INV-65110`, payment `EFT-2512` | an electronic transfer at month end settling an earlier voucher |
| `ap-changed-fy25@2` `L002`, `L004`, `L005` | `EDI-FREIGHT` and `ACQ-POST`, 450,000 and 400,000, `Cr Accounts payable` | `VCH-3380` has `RR-4510` and `INV-89105` with `po` empty; `VCH-3210` and `VCH-3412` have `EDI-4401` and `EDI-4498`, with `po` and `receiving_report` empty | one shipment of merchandise was vouchered without a purchase order; the carrier billed freight electronically under a rate contract, with no purchase order or receiving report |
| `ap-multi-stream-fy25@2` `L001`, `L003`, `L005` | `MANUAL-JE`, 220,000, 340,000 and 650,000 | `L001` has no document numbers; `L003` moves vendor `V-2095` to `Notes payable` with no voucher; `L005` records 650,000 on 2025-12-29 with `PO-45340` and `RR-8895` (2025-12-27) and no invoice | manual entries at the close, posted in the general journal: a partial January reversal, a supplier balance turned into a note, and repairs done in December whose bill had not yet arrived |

Why these cases hold 15 to 18 entries a year and 4 or 5 lines, and how code and the model would use the lines in later phases, is in [[docs/workstreams/ws001_audit_procedures|the WS001 audit procedures]]. No system is sent the lines yet.

## 6. Building `bundle.json` from `events.yaml`

[case_from_events.py](../../evaluation/forward/case_from_events.py) turns a case's `events.yaml` into its `bundle.json`, in `je-population@3`:

1. Each event and date makes one journal entry of two lines, numbered by date (`JE-2401` and on for FY24, `JE-2501` and on for FY25), that posts to Accounts payable.
2. The five views are added up from those entries, so every view agrees with the others by construction.
3. Each item of `test_of_details` finds its current-period entry by event and posting date, adds its document numbers, and is written to `population.lines`. The annotations (`transaction_class`, `business_function`, `what`, `objective`, `finding`, `procedure`, `audit_focus`) stay in `events.yaml`, the case's answer key, which the system never sees.

The script reads `events.yaml` into the types of [case_events.py](../../evaluation/forward/case_events.py) (`Events`, `Event`, `DetailItem`), the same ones [streams.py](../../evaluation/evals/streams.py) checks answers with. Reading fails on a key the types don't name, a value outside its list, an event that doesn't post to the case's account, or a date outside the case's two years. The views and the lines are built in [je_population.py](../../evaluation/forward/je_population.py), which [case_from_scenario.py](../../evaluation/forward/case_from_scenario.py) shares. From the repository root:

```bash
uv run --no-project --with pyyaml --with-editable ./execution/artifacts python -I evaluation/forward/case_from_events.py data/cases/ap-minimal-fy25/2/events.yaml
```

## Open

- **A case of the size of an engagement.** The event cases hold 15 to 18 entries a year. The simulated case, `ap-fictitious-vendor-fy25@10`, holds 1,757 FY25 entries and is built by simulating a company. Routine vouchers and disbursements could also be added to `case_from_events.py`, or Accounts payable taken from [[data/external/vynfi-group-audit-3yr-medium/README|vynfi-group-audit-3yr-medium]]; neither is done.
- **Liabilities not recorded at the year end.** Cash disbursements in January FY26 and December receiving reports with no voucher, to stand for unrecorded liabilities in the extract. No case has them; [[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]] needs them for its second scenario.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
