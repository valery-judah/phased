# WS001. From the streams of Phase I to the lines of Phase III: screening by stream, and the auditor's decisions

A design for the steps between Phase I and Phase III on an `Accounts payable` population of hundreds or thousands of lines: the streams that `je-streams` names on the views, code that extracts and screens the lines by stream, the decisions the auditor makes between, and a later `ap-details` system that reads the selected lines. Suggested on 2025-11-23, and not built. What exists today: Phase I, as `je-streams@3.4` and `je-understanding@3.3`; and in the simulated case `ap-fictitious-vendor-fy25@10`, a subpopulation of 600 lines that two rules extract ([selection.py](../../evaluation/forward/ap_simulation/selection.py)). No code selects items from a subpopulation, and no system reads the lines. The examples are from version 2 of the three cases built from events, in [`ap-streams@1.1`](../../artifacts/registry/testsets/ap-streams/1.1.yaml). The audit phases, and who does what in each, are in [[docs/workstreams/ws001_audit_procedures|the audit procedures]].

## 1. Why the streams come before screening the lines

In a real `Accounts payable` engagement, the streams found in Phase I are the map that tells the line rules of CAATs (computer-assisted audit techniques) what is routine and what needs a look, before Phase III inspects single vouchers (chapters 12 and 18 of [[#^arens-2017|Arens et al. 2017]]; [[#^iaasb-2019-isa315|IAASB 2019]]).

Rules run over 50,000 ledger lines with no streams behind them fail in two ways:

- **They flag routine lines.** Every payment run (`CD-JOURNAL`, `CD-BATCH`) and every carrier's EDI invoice (`EDI-FREIGHT`) has no purchase order for goods (`po: null`) and no receiving report (`receiving_report: null`). A rule for the three-way match that doesn't know a line's stream flags thousands of routine payments and freight bills.
- **They can't see a stream that stopped.** A purchase return or rebate stream that stopped (`DM-JOURNAL` in [ap-minimal-fy25/2/events.yaml](../../data/cases/ap-minimal-fy25/2/events.yaml), `DM-REBATE` in [ap-changed-fy25/2/events.yaml](../../data/cases/ap-changed-fy25/2/events.yaml)) has no FY25 line. No rule over FY25 lines can select a line that was never recorded. Only the comparison with the prior period in Phase I, or with last year's understanding, shows the missing credits, and they call for a completeness procedure outside the ledger.

## 2. The steps, and the auditor's decisions

```text
Full general ledger and payables subledger (5,000 - 500,000+ rows)
   │
   ├─► code adds them up ──► population.views (the views of totals)
   │
   ▼
PHASE I: the model (je-streams)
   names the streams, the changes between the periods, the manual entries and the
   entries in the other direction, and drafts the questions to management (ISA 315)
   │
   ▼
THE AUDITOR SETS THE PARAMETERS
   performance materiality and the amount for key items, the cutoff window
   (such as 20 December to 15 January), and for each stream how it is tested:
   every key item, rules by stream and a sample, or a search outside the ledger
   │
   ├─► code extracts the lines and selects by stream
   │      • specific items: every rule hit, every manual entry, every line at or over the amount
   │      • a sample (monetary unit or random) of the other routine lines
   │      (50,000+ rows ──► about 500 rows in the window ──► 25-75 selected rows, and a coverage table)
   │
   ▼
THE AUDITOR SIGNS OFF THE SELECTION
   reviews, for each stream, the population against what was selected, in counts and amounts;
   may add items of their own, and drops a rule hit only with a reason written down
   │
   ▼
PHASE III: the model (ap-details) on the 25-75 selected rows
   says what each item is tested for, from its stream, and drafts the exact
   requests for documents provided by the client (PBC)
   │
   ▼
THE AUDITOR INSPECTS THE DOCUMENTS AND CONCLUDES
   inspects the source documents (invoices, receiving reports, bills of lading,
   promissory notes, later bank statements) and decides whether an exception is a misstatement
```

Each follow-up drafted in Phase III names an audit procedure and the document that would corroborate it, where an inquiry alone would not: inquiry alone is usually not enough evidence for any audit objective (chapter 7 of [[#^arens-2017|Arens et al. 2017]]).

## 3. Who selects the specific items and the sample (ISA 500 and ISA 530)

ISA 500 allows three ways of selecting items for testing: all items, specific items (items of high value, key items, or items a rule flags), and audit sampling. ISA 530 governs how a sample is drawn, so that every sampling unit of the rest of the population has a chance of being selected ([[#^iaasb-2021-handbook|IAASB 2021]]). That settles who selects:

1. **The model never reads the whole line table to pick the items that look wrong.** Asking a model to read 500-5,000 rows and pick some is not repeatable and leaves no audit trail. If a reviewer asks how the team made sure no other December voucher had a January receiving date, "the model reviewed the extract" doesn't show that the whole population was covered.
2. **Code selects, under parameters the auditor sets.** The auditor sets performance materiality, the amount for key items, the cutoff window, and the confidence and tolerable misstatement of the sample. Code applies the rules to the whole population, and every selected row carries a `selection_reason` that code wrote.
3. **Specific items need a sample beside them.** Under ISA 500, selecting specific items is not audit sampling, and gives no basis for a conclusion on the items not selected ([[#^iaasb-2021-handbook|IAASB 2021]]; chapter 15 of [[#^arens-2017|Arens et al. 2017]]). Even when 4,500 routine `ACQ-POST` vouchers each hold a purchase order, a receiving report and an invoice in the ERP (`clean_three_way_match`), an invoice amount could still have been typed wrong (`accuracy`). Unless the controls over that stream are tested and relied on under ISA 330, code also draws a sample, such as a monetary unit sample, from the routine rows, and reports for each stream what was selected and what wasn't.

## 4. Each kind of stream in the three cases, and the rule it calls for

The 14 events of the three cases ([ap-minimal-fy25/2/events.yaml](../../data/cases/ap-minimal-fy25/2/events.yaml), [ap-changed-fy25/2/events.yaml](../../data/cases/ap-changed-fy25/2/events.yaml), [ap-multi-stream-fy25/2/events.yaml](../../data/cases/ap-multi-stream-fy25/2/events.yaml)) fall into seven kinds of stream. Each calls for its own rule in the selection code and its own procedure in Phase III. The amounts are in USD, and in GBP in `ap-changed-fy25`.

| Kind of stream, and where | What Phase I shows on the views | Assertions, and how much attention | The selection rule, and what Phase III does |
|---|---|---|---|
| **Payment runs** (`CD-JOURNAL` in `ap-minimal` and `ap-multi-stream`; `CD-BATCH`, 960,000 to 1,320,000, in `ap-changed`; `Dr Accounts payable / Cr Cash in bank`) | Routine EFT runs in every month (`SYS_AP`, `SYS_PAY`) that settle payables (debits). In `ap-changed` the runs rose at the same count of entries (12) | Low for the existence of FY25 payables; high in January FY26 for FY25 liabilities that weren't recorded (completeness, cutoff) | No alert for a missing purchase order or receiving report on FY25 payments. Agree the stream's FY25 total to the bank's payments; search the cash payments of January FY26 over the amount for obligations that existed at the year end with no FY25 credit to `Accounts payable` (the search for unrecorded liabilities of Table 18-5 in [[#^arens-2017\|Arens et al. 2017]]) |
| **Routine vouchers for goods, assets and policies** (`ACQ-JOURNAL` to `Inventory` or `Equipment`; `ACQ-POST` to `Inventory`, 500,000 to 1,200,000; `INS-VOUCHER` to `Prepaid insurance`; `Cr Accounts payable`) | Voucher streams of the subledger (`J.MILLER`, `M.PATEL`). `ACQ-POST` grew in its count of entries and in the size of each | Moderate: existence (a purchase nobody authorized), accuracy, and cutoff at the year end | Specific items: `po`, `receiving_report` or `invoice` blank (finds `VCH-3380`, `missing_purchase_order`, in `ap-changed`), and a December or January `posting_date` that doesn't match its `receiving_date`. A monetary unit sample of the other vouchers (such as `VCH-3104`, `VCH-2510`), each vouched to its purchase order, receiving report and vendor invoice (`clean_three_way_match`) |
| **A new EDI source for capital goods** (`EDI-INVOICE`, started, one December entry of 3,000,000 to `Equipment` in `ap-minimal`; `Cr Accounts payable`) | A new source, posted by the system account `SYS_AP`, with one entry at the year end to an asset account | High: cutoff (the December rise), existence (a new source), and classification (`Equipment` or expense) | Every line selected (a new stream, in the December window, over the amount): flags `L003` (`posting_date` 2025-12-30 before `receiving_date` 2025-01-03 on `RR-8902`). Phase III sets out FOB shipping point against FOB destination, and requests the carrier's shipping document with `PO-45150`, `EDI-99014` and `RR-8902` |
| **A new EDI source for carrier services** (`EDI-FREIGHT`, started, 900,000 in May and November to `Freight and distribution expense` in `ap-changed`; `Cr Accounts payable`) | A new automated carrier source (`SYS_PAY`) that charges distribution expense, where the goods vouchers charge `Inventory` | Moderate: existence (the shipments happened) and classification (inbound freight belongs in `Inventory`, outbound freight is an expense) | Since Phase I names this a stream of freight services, the selection code doesn't treat `po: null` and `receiving_report: null` on `VCH-3210` and `VCH-3412` as a missing purchase order for goods. It selects key items, or lines with a blank `invoice`, and Phase III requests the carrier's rate agreement and the shipment dispatch logs |
| **Supplier returns and rebates that stopped** (`DM-JOURNAL`, 600,000 to none, in `ap-minimal`; `DM-REBATE`, 680,000 to none, in `ap-changed`; `Dr Accounts payable / Cr Purchase returns and allowances`) | Debit memo streams of the prior year (`R.SINGH`, `L.GOMEZ`) with no FY25 entries | High: returns or rebates not recorded overstate `Accounts payable` and cost of sales (completeness of the supplier credits) | No FY25 line exists, so the selection code has nothing to select. Phase I hands a procedure outside the ledger to Phase III: inspect the warehouse's return shipping logs, the supplier rebate agreements, and the debit or credit memos of early FY26 for FY25 reductions not recorded |
| **A manual accrual at the year end and its January reversal** (`MANUAL-JE` in `ap-multi-stream`: `P3`, a December credit, 410,000 to 650,000; `P4`, a January debit, 220,000 in both years; to `Repairs and maintenance`) | A person (`A.CHEN`) posts through `MANUAL-JE` in December and January; the January FY25 reversal (220,000) didn't clear the December FY24 accrual (410,000) | Very high: the risk of management override under ISA 240 ([[#^iaasb-2021-handbook\|IAASB 2021]]), cutoff, accuracy (a remainder nobody explained), and classification (billed `Accounts payable` against unbilled `Accrued liabilities`) | Every line of `P3` and `P4` selected (`source == "MANUAL-JE"` or `voucher is null`), with no sampling. Phase III requests the reconciliation of the FY24 and FY25 accruals to their reversals for `L001` (`P4`), and inspects `RR-8895` (2025-12-27), `PO-45340` and the January invoice for `L005` (`P3`, `invoice: null`) |
| **A manual reclassification of a liability** (`MANUAL-JE` in `ap-multi-stream`: `P5`, started, 340,000 in September, `Dr Accounts payable / Cr Notes payable`) | One manual entry that moves an amount out of `Accounts payable` into `Notes payable` | High: classification, and the presentation and disclosure of debt (Table 18-5 in [[#^arens-2017\|Arens et al. 2017]]) | Every line selected (`MANUAL-JE` with an other-side account that isn't routine): `L003` (`voucher: null`, `vendor: V-2095`). Phase III requests the executed promissory note and the settlement agreement with the vendor, to check the interest terms, the maturity and the presentation in the balance sheet |

## 5. What each step would pass to the next

So that no phase of a model reads hundreds of rows or does arithmetic:

1. **Phase I's answer (`je-streams@3.4`)**, as [transaction-streams@4](../../artifacts/registry/schemas/transaction-streams/4.yaml) has it: `streams` (`id`, `source`, `posting_user`, `other_side_account`, `posting_pattern`, `direction`, `totals_view`, `months`, `amount`, `entries`, `status`, `inference_notes`) and `questions`.
2. **The auditor's parameters (a new input, `selection-policy`):** `key_item_threshold`, `cutoff_window` (`start_date`, `end_date`), `sample_size_per_routine_stream` (or the interval of a monetary unit sample), and a rule for each kind of stream (goods voucher, service EDI invoice, payment run, manual journal).
3. **The selection code's output (a step of code inside the system, or a step of its own):** it joins each row of `population.lines` to the `id` of its stream in Phase I's answer, and writes:
   - `selected_lines`: the 25-75 rows passed to Phase III, each with a `bucket` that code wrote (`specific_key_item` or `routine_sample`) and its `selection_reasons` (such as `["receiving_date_after_period_end", "above_key_item_threshold"]` or `["manual_je_no_voucher"]`);
   - `selection_summary`: for each stream, the count of rows and the gross amount of the population against those of the selection, and the streams with no FY25 row (`stopped`), so that the coverage is stated;
   - `external_populations_needed`: the populations outside the FY25 lines of `Accounts payable` that a stream's testing needs, such as the cash payments of January FY26, or the warehouse's return logs for a `DM-*` stream that stopped.
4. **Phase III (`ap-details`):** receives `[population.scope, streams, selected_lines, selection_summary]` and writes one item of the test of details for each selected row or stream that stopped: the balance-related audit `objective`, what the flag code raised means in accounting terms, and the exact documents and procedures for the auditor. An evaluator would compare it with `test_of_details` in `events.yaml`.

## Open

- **A case of full size.** The simulated case has 1,757 FY25 entries and a subpopulation of 600 lines extracted by two rules over the year, which serve Phase II ([[docs/domain/domain-concepts|the domain concepts]], "Phase and stage"). No case has a subpopulation around the period end of several hundred rows, or the cash payments of January FY26, for the selection code to narrow into `selected_lines`. Routes: a case built with the rules around the period end that [selection.py](../../evaluation/forward/ap_simulation/selection.py) already has (`last-month`, `unpaid-at-period-end`), a larger [case_from_events.py](../../evaluation/forward/case_from_events.py), or `Accounts payable` extracted from [[data/external/vynfi-group-audit-3yr-medium/README|vynfi-group-audit-3yr-medium]].
- **Where the selection code runs:** as a step of code inside one system of several phases (with `selection-policy` in the `context`), or as a step of its own between two runs that a person reviews (`je-streams`, then the auditor's parameters, then `ap-details`). The engine has no step that runs code between phases yet.
- **Whether a source is manual or automated** is in no view: a later version of `je-population` could say it in `sources`, so that the rule for a stream doesn't depend on matching `"MANUAL"` or `"EDI"` in the source's name ([[docs/workstreams/ws001_prompt_refactor|the prompt refactor]] suggested it). In the simulated case the context says in words, in `users_and_roles`, which posting users are system accounts.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; ISA 330, The Auditor's Responses to Assessed Risks; ISA 500, Audit Evidence; and ISA 530, Audit Sampling. ^iaasb-2021-handbook
