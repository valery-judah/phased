# How Arens et al. organize a financial statement audit: phases, cycles and transaction flows

How one US auditing textbook splits an engagement over time (four phases), across the trial balance (five transaction cycles plus cash), and inside a long-lived asset account, and how auditors pair deterministic audit software with professional inquiry ([[#^arens-2017|Arens et al. 2017]]). Read on 2025-11-23 from the 16th edition, chapters 2, 6-10, 12-14 and 18-23 (AICPA and PCAOB standards; firms layer their own terminology on top).

## 1. Three levels of segmentation

Arens et al. divide an audit at three levels so different kinds of economic activity are never tested the same way ([[#^arens-2017|Arens et al. 2017]]):

- **Phases (in time, ch. 6, 13):** four stages from planning and risk assessment (`Phase I`) to issuing the audit report (`Phase IV`).
- **Cycles (across the statements, ch. 6):** five transaction cycles plus cash, keeping closely related classes of transactions and the account balances they feed in the same segment.
- **Sub-areas inside a long-lived asset (within one account, ch. 19):** finite-lived capital assets -- property, plant and equipment, patents, copyrights and capitalized software -- are split into *current-year acquisitions*, *current-year disposals or write-offs*, *periodic depreciation or amortization*, and *ending balance tie-in*.

## 2. The four phases and who performs them

In chapters 2, 6, 8 and 13, Phase I has eight planning parts, and the results of Phase II govern how much year-end detail testing is needed in Phase III ([[#^arens-2017|Arens et al. 2017]]):

| Phase | What the auditor does | Typical timing (31 Dec year end) |
|---|---|---|
| I. Plan and design an audit approach | Accept or continue the client; understand the business and industry; run preliminary analytical procedures to spot areas that changed; set overall and performance materiality; identify significant and fraud risks; assess inherent risk; understand internal controls and assess control risk; write the audit strategy and **audit program**. | August |
| II. Tests of controls and substantive tests of transactions | Test whether key controls operated effectively and verify monetary amounts on sampled transactions, often on the same sample. Low assessed misstatement likelihood permits reliance on analytical procedures in Phase III; medium or high adds key-item and detail balance tests. | September (first nine months) |
| III. Substantive analytical procedures and tests of details of balances | Compare recorded amounts or ratios with expectations, confirm third-party balances, test year-end cutoff, and vouch key or sampled balance items. | October to early January |
| IV. Complete the audit and issue an audit report | Review disclosures, contingent liabilities and subsequent events; run final analytical procedures; evaluate going concern; obtain management's representation letter; report to the audit committee and issue the opinion. | February |

Staff assistants (0-2 years) prepare schedules and perform detailed vouching, seniors (2-5 years) adapt the audit program and review staff workpapers, and managers and partners approve the mix of procedures and significant judgments, with each rank reviewing the rank below it ([[#^arens-2017|Arens et al. 2017]]).

## 3. The five cycles -- and why one ledger account crosses them

The **cycle approach** groups closely related classes of transactions and balances together because cycles follow the journals where transactions are recorded and allow one part of the team to audit linked accounts together ([[#^arens-2017|Arens et al. 2017]]):

| Cycle                             | Chapters | Classes of transactions                                                  | Main balances                                                                                  | Audit character                                                                                                                        |
| --------------------------------- | -------- | ------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Sales and collection              | 14-17    | Sales, cash receipts, sales returns, bad-debt write-offs and estimate    | Accounts receivable, allowance                                                                 | Presumed fraud risk in revenue recognition; primary teaching cycle in the book.                                                        |
| Acquisition and payment           | 18-19    | Acquisitions of goods and services, cash disbursements, purchase returns | Accounts payable, PP&E, finite-lived intangibles, prepaids, accrued liabilities, most expenses | Touches the widest set of accounts; splits vendor processing (ch. 18) from capital asset additions, allocations and accruals (ch. 19). |
| Payroll and personnel             | 20       | Payroll and timekeeping                                                  | Accrued payroll and payroll taxes                                                              | High annual flow, small year-end balance; emphasis on controls, payroll allocation and analytical procedures.                          |
| Inventory and warehousing         | 21       | Raw materials to work in process to finished goods                       | Inventory, cost of goods sold                                                                  | Physical observation, cost accounting allocations and valuation.                                                                       |
| Capital acquisition and repayment | 22       | Issuing and repaying debt, issuing shares, dividends and interest        | Debt, equity, accrued interest                                                                 | Few, large nonroutine transactions -- often audited 100% rather than sampled.                                                             |
| Cash and financial instruments    | 23       | None of its own -- every cycle moves cash                                   | Cash in bank, investments                                                                      | Audited last because every other cycle flows through it.                                                                               |

On the book's simplified hardware-store trial balance (Figure 6-5), only cash and inventory carry more than one cycle letter. In a general ledger, however, **a single long-lived asset account receives postings from multiple cycles and non-cycle processes**: vendor software bills enter through *Acquisition and payment* (`Trade payables`), capitalized developer salaries enter through *Payroll and personnel* (`Payroll clearing`), monthly amortization is an internal *allocation*, group transfers enter through *related-party interfaces*, and accruals or write-offs enter through *general-journal adjustments*.

## 4. The steps inside a cycle

Sources: [chapter 14, the method for sales](../../var/arens-16/19-ch14.md#methodology-for-designing-tests-of-controls-and-substantive-tests-of-transactions-for-sales), [chapter 13, design of the audit program](../../var/arens-16/17-ch13.md#design-of-the-audit-program).

Chapter 14 sets out these steps for sales, and chapters 18 to 22 repeat them for each cycle:

1. List the cycle's **classes of transactions** and the accounts each one affects.
2. Map the **business functions** and the **documents and records** each one produces. For sales, the chain runs from the customer order, through credit approval, the shipping document and the invoice, to the sales journal and the receivables master file.
3. Understand the controls from flowcharts, an internal control questionnaire and a walkthrough, which follows one transaction from start to end.
4. Build a **control risk matrix**. For each transaction-related audit objective, it marks the key controls and the deficiencies, and ends with the assessed control risk for that objective.
5. Design a test for each key control, and substantive tests of transactions for each objective, more of them where controls are weak.
6. Run substantive analytical procedures for the whole cycle, on data split by month or by line of business.
7. Run tests of details of balances on each account.

The audit objectives that frame these steps ([chapter 6, transaction-related objectives](../../var/arens-16/10-ch06.md#transaction-related-audit-objectives); [balance-related objectives](../../var/arens-16/10-ch06.md#balance-related-and-presentation-and-disclosure-related-audit-objectives)):

- **Six transaction-related:** occurrence, completeness, accuracy, posting and summarization, classification, timing.
- **Eight balance-related:** existence, completeness, accuracy, classification, cutoff, detail tie-in (the detail lists agree with the general ledger), realizable value, rights and obligations.
- **Four presentation and disclosure-related.**

The objectives one by one, and the tables that apply them to each audit area, are in [[docs/sources/audit-objectives|the audit objectives note]].

Each cycle has its own audit programs. For sales and collection, the book lists three: one of tests of controls and substantive tests of transactions for sales and cash receipts, one of substantive analytical procedures for the whole cycle, and one of tests of details for each balance.

## 5. Who does what

Sources: [chapter 2, structure of CPA firms](../../var/arens-16/05-ch02.md#structure-of-cpa-firms), [chapter 13, design of the audit program](../../var/arens-16/17-ch13.md#design-of-the-audit-program).

- **Staff assistant** (0 to 2 years): does most of the detailed testing.
- **Senior or in-charge auditor** (2 to 5 years): proposes the mix of tests, writes or adapts the audit program, and supervises and reviews the assistants' work.
- **Manager and senior manager** (5 to 10 years): help the in-charge plan and manage the audit, approve the mix of tests, review the in-charge's work, and manage relations with the client. A manager may run several engagements at once.
- **Partner** (10 years or more): reviews the overall work, takes part in the significant decisions, and has the final responsibility for the audit.

Each level reviews the work of the level below it.

## 6. What this means for the helper

- **The WS001 test set's cycle.** [[docs/workstreams/ws001_economic_activity|The WS001 Acquisition and payment cycle cases]] (`ap-streams@1.1`, and the simulated case of `ap-understanding@3.2`) use **Accounts payable** as the hub account of the cycle ([chapter 18, accounts and classes of transactions](../../var/arens-16/24-ch18.md#accounts-and-classes-of-transactions-in-the-acquisition-and-payment-cycle)), where acquisitions of goods and services, cash disbursements, purchase returns and allowances, and period-end cutoff entries all meet. Each case also carries a selection of journal-entry lines in `population.lines`, with Table 18-1 documents (`voucher`, `po`, `receiving_report`, `receiving_date`, `invoice`, `debit_memo`, `payment`). Each selection is picked by a rule the bundle states (`lines.selection`): in the cases built from events, a few entries such as the December ones or those over an amount; in the simulated case, 600 entries, such as the vouchers without a purchase order and their payments. Lines selected around the period end serve the Phase III tests of year-end cutoff and voucher tie-in ([chapter 18, tests of details of balances for accounts payable](../../var/arens-16/24-ch18.md#methodology-for-designing-tests-of-details-of-balances-for-accounts-payable)), and lines selected by a rule over the year serve the Phase II tests of transactions ([[docs/domain/domain-concepts|the domain concepts]], "Phase and stage"). No system is sent the lines yet; how those procedures, data scales, and deterministic vs. LLM steps fit together is in [[docs/workstreams/ws001_audit_procedures|the WS001 audit procedures]].
- **The transaction streams step.** [[docs/workstreams/ws001_transaction_streams|The transaction streams system]], `je-streams`, does Phase I work close to steps 1 and 2 of section 4: it names the streams that post to one account and how they are recorded. A stream is one kind of business activity, read from the views, and it is narrower than the book's class of transactions: service invoices and merchandise invoices are two streams, and both are acquisitions of goods and services ([[docs/domain/domain-concepts|the domain concepts]], "Streams"). The book's argument that cycles follow the journals matches using the journal sources as the starting point. ISA 315 (Revised 2019) speaks of significant classes of transactions, and of the flows of transactions in them ([[#^iaasb-2019-isa315|IAASB 2019]]); whether a class is significant is the auditor's judgment, so no stream is named by it.
- **Journal entries across cycles.** The book has no cycle for the period-end close. The general journal appears in every cycle's table, and the testing of journal entries is in [chapter 10, responding to the risk of fraud](../../var/arens-16/14-ch10.md#responding-to-the-risk-of-fraud), where entries from a source other than the cycle's usual journal are one thing to search for. The helper's population, all entries to one account, crosses these lines.

## Open

- Not checked: how the 18th edition (2023) orders the same material; [[docs/sources/audit-sources|the audit sources page]] says its chapter numbers differ.
- Not checked: how an ISA-based firm such as PwC names its cycles or business processes. Firm methods are not public, so this needs a practicing auditor.
- Sampling (chapters 15 and 17), cash (chapter 23) and completing the audit (chapter 24) were read only for their place in the phases.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
