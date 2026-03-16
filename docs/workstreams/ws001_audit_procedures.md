# WS001. Audit procedures on a case bundle, by audit phase: Phase I on the views, Phase III on the lines

Which audit procedures the auditor and the report helper perform on a case bundle, split by audit phase, and who does each part: code, the model or the auditor. Phase I reads `population.views`, and is built: `je-streams@3.4` reads the views alone, and `je-understanding@3.3` reads them with the auditor's context. Phase III reads `population.lines`, and is not built: no system in the registry is sent the lines. The examples are from version 2 of the three cases built from events, in [`ap-streams@1.1`](../../artifacts/registry/testsets/ap-streams/1.1.yaml) and `je-population@3`, and from the simulated case `ap-fictitious-vendor-fy25@10`. The words are those of [[docs/domain/domain-concepts|the domain concepts]], where "Phase and stage" says how an audit phase differs from a phase of a system.

## 1. The two audit phases a bundle serves

Arens et al. divide an audit into four phases in time ([[#^arens-2017|Arens et al. 2017]]; [[docs/sources/arens-audit-workflow|how Arens et al. organize an audit]]). Every bundle holds three keys under `population`, `scope`, `views` and `lines`, and serves two of the four phases:

| | Phase I: plan and design the audit approach | Phase III: tests of details of balances |
|---|---|---|
| Standard | ISA 315 (Revised 2019), identifying and assessing risks ([[#^iaasb-2019-isa315\|IAASB 2019]]) | ISA 330, responses to assessed risks, which covers the procedures of Phase II as well ([[#^iaasb-2021-handbook\|IAASB 2021]]) |
| Auditor's question | Which streams post to `Accounts payable`, who or what posts them, and what changed from the prior period? | Is the year-end `Accounts payable` balance right for cutoff, completeness, existence, accuracy and classification? |
| Bundle keys read | `population.scope`, `population.views` | `population.scope`, `population.lines`, and Phase I's answer |
| Data in a real engagement | the full population, 5,000-500,000+ lines, read only as five views of totals | a subpopulation of 200-1,000 lines, narrowed by code to 25-75 selected items |
| Data in the cases built from events | 15-18 FY25 entries, read as the same five views | 4-5 lines |
| Data in the simulated case | 1,757 FY25 entries, read as seven views | 600 lines, picked by two rules over the year |
| System | `je-streams@3.4`, judged by `streams@1` ([streams.py](../../evaluation/evals/streams.py)); with a context, `je-understanding@3.3` (section 2.5) | `ap-details`, a suggested name; not built |
| On this page | section 2 | section 3 |

Both phases start from the same full population: Phase I reads it only as totals, and Phase III reads lines extracted from it. Section 4 shows how Phase I's answer tells Phase III which lines to test. No system covers Phase II (tests of controls and substantive tests of transactions) or Phase IV (completing the audit), so the page leaves them out.

Which phase the lines serve depends on the rule that selects them and on the question asked of them. The three cases built from events select by period end, by size or by source, and their answer keys ask about the balance at the year end: cutoff, and what belongs in `Accounts payable`. Section 3 describes that, as Phase III work. The simulated case selects over the whole year, the entries of vendors created in FY25 and the vouchers without a purchase order, with their payments, and asks whether each recorded transaction occurred. That prepares substantive tests of transactions, which Arens et al. place in Phase II.

The engine keeps the two audit phases apart through the dotted paths of a phase's `receives` ([phased.py](../../execution/engine/phased.py)): a phase doing Phase I work declares `receives: [population.scope, population.views]` and never sees a line, and a phase doing Phase III work would declare `receives: [population.scope, population.lines]`, with the answers of earlier phases, on the same `bundle.json`.

## 2. Phase I: understanding the streams in `Accounts payable` (`population.views`)

### 2.1 What the auditor does

Under ISA 315 (Revised 2019) ([[#^iaasb-2019-isa315|IAASB 2019]]) and chapters 6, 13 and 18 of Arens et al. ([[#^arens-2017|Arens et al. 2017]]), before testing any voucher the auditor identifies the streams that post to `Accounts payable`, who or what posts them, and what changed from the prior period, such as a new supplier EDI interface or a debit memo stream that stopped. The auditor asks management about each change. The streams and management's replies feed the assessment of risks for each assertion, and that assessment decides where Phase III tests and how much (section 4).

### 2.2 The data: the full population, read as views

In a real `Accounts payable` audit the full population is every debit and credit posted to the account in the fiscal year: 5,000-500,000+ lines (chapters 12 and 18 in [[#^arens-2017|Arens et al. 2017]]). Code (pwcHalo, SQL or Python) adds up all of it into the five views, `sources`, `posting_users`, `osje`, `trend` and `posting_patterns`, each with totals for the current and the prior year. Phase I reads these totals and no single line, so the number of rows the model reads depends on how many sources, posting users, months and posting patterns the account has, whatever the number of lines.

In the three cases built from events the full population is 15-18 FY25 entries, so a person can check every total of a view in their head. The simulated case has 1,757 FY25 entries, 4 sources and 4 posting users ([[docs/workstreams/ws001_fictitious_vendor_scenario|the fictitious vendor scenario]]).

### 2.3 What `je-streams@3.4` writes from the views

`je-streams` ([3.4.yaml](../../artifacts/registry/systems/je-streams/3.4.yaml)) does the Phase I work on `[population.scope, population.views]`, and the deterministic evaluator `streams@1` ([streams.py](../../evaluation/evals/streams.py)) judges its answer:

```bash
task runner:run -- ap-streams-sonnet-claude-code@3 --into my-ap-run   # from execution/runner/: the three cases
task eval:streams -- ../../runs/my-ap-run                             # from evaluation/evals/
```

From the five views alone, `je-streams@3.4` writes one JSON object that matches [transaction-streams@4](../../artifacts/registry/schemas/transaction-streams/4.yaml):

- **The streams (`streams`).** The model links rows of views that share no key (`sources`, `posting_users`, `osje`, `trend`, `posting_patterns`) into streams, even when one posting user (`SYS_AP`, `SYS_PAY`, `M.PATEL`) posts through several sources, or one general journal source (`MANUAL-JE`) holds cutoff accruals (`P3`), reversals (`P4`) and a reclassification to `Notes payable` (`P5`).
- **A status for each stream, tied to cells.** Each stream is `unchanged`, `changed`, `started` or `stopped`. The cited value check compares each stream's `amount` and `entries` with the cells of the row it names in `totals_view` (`sources` or `posting_patterns`); the input check looks for every number of the text among the cells of the views; and a tie-out checks that the streams that name a row of a view add up to that row.
- **Questions for management (`questions`).** On every stream that changed, started or stopped, each asking one thing and naming its `topic`, the role to `ask` and what would `corroborate_with` the answer: for example what the new December `EDI-INVOICE` source records, why `DM-REBATE` stopped, or why only 220,000 reversed in January against 410,000 accrued in December. No question states a business reading or an audit conclusion as fact.

### 2.4 Who does what in Phase I

| Who | Does | Never does |
|---|---|---|
| **Code** (`case_from_events.py`, `streams.py`) | Adds up the full population into the views; checks the answer against its schema; the cited value check on each stream's `amount` and `entries`, the input check on the numbers of the text, and the tie-out to the views | Interpret what a source, a posting user or a change means in the client's business |
| **The model** (`je-streams`) | Links rows of the views into streams a person can read; gives each stream its status; drafts questions for management on every stream that changed, started or stopped, with numbers that are cells | Arithmetic; invent numbers; state a business reading, a risk or an audit conclusion as fact |
| **The auditor** (staff, senior, manager) | Sets overall and performance materiality; reviews the streams; sends the questions to management and reads the replies; assesses risks for each assertion and chooses the Phase III procedures that respond to them | Add up totals of the views again by hand |

### 2.5 With a context: `je-understanding@3.3`

`je-streams` compares the two periods and knows nothing else. An auditor at planning also holds last year's understanding of the account, what management said has changed, and a threshold. A case can supply these as its `context` ([audit-context@3](../../artifacts/registry/schemas/audit-context/3.yaml)), and `je-understanding` ([3.3.yaml](../../artifacts/registry/systems/je-understanding/3.3.yaml), prompt `understanding@3.2`, answer `understanding-update@4`) reads them beside the views. Among the evaluators of its answer are the deterministic evaluators `understanding@1` and `golden@1`; [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]] says which evaluator reads each requirement. Why it was built, and what its runs showed: [[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]].

What differs from `je-streams`:

- **Code gives it two views by two attributes**: `source_patterns`, one row for each journal source and posting pattern that have entries together, with `amount_change`, and `source_users`, one row for each journal source and posting user ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]). The model doesn't infer which rows of the five views belong together.
- **A stream is set against its prior stream.** Its fit is three fields, `activity`, `accounts_fit` and `users_fit`, where `je-streams` gives a `status` from the two periods' totals.
- **A change is a source pattern whose `amount_change` is at or over the threshold**, and the answer says whether an analytical expectation or a known event covers it.
- **Questions are for what the context doesn't cover.** A known event that covers a change gets what would corroborate it, since a statement by management is no audit evidence.

Only the simulated case has a context and the views by two attributes, so only it runs under `je-understanding`, in [`ap-understanding@3.2`](../../artifacts/registry/testsets/ap-understanding/3.2.yaml).

## 3. Phase III: tests of details of balances on `Accounts payable` (`population.lines`)

### 3.1 What the auditor does

Under ISA 330 ([[#^iaasb-2021-handbook|IAASB 2021]]) and chapter 18 (Objective 18-6, Table 18-5) of Arens et al. ([[#^arens-2017|Arens et al. 2017]]), the auditor tests the balance-related audit objectives of `Accounts payable`, among them cutoff, completeness, existence, accuracy and classification. The auditor checks selected ledger lines against the documents of Table 18-1 that the lines name (`voucher`, `vendor`, `po`, `receiving_report`, `receiving_date`, `invoice`, `debit_memo`, `payment`) and requests supporting documents from the client. No system reads `population.lines` yet; this section describes the work a later `ap-details` system would take on.

### 3.2 The data: from the full population to the selected items

Phase III reads lines at two sizes, both extracted from the full population that Phase I read as views (chapters 12, 15, 17 and 18 in [[#^arens-2017|Arens et al. 2017]]):

| Data | What it holds | Typical row count | Who reads it, and why |
|---|---|---|---|
| **Subpopulation** | The lines a rule extracts from the full population: all December and early January postings, all manual entries, all vouchers above an amount, or all unpaid vouchers at the year end | **200-1,000 lines** | **Code only**: CAATs (computer-assisted audit techniques), such as ACL-style rules. Sending 600 rows to a model to compare dates or look for blank fields is slow and unreliable; Python checks all 600 for `receiving_date > period_end`, `po is null`, `source == 'MANUAL-JE'` or a duplicate invoice number (section 3.3) |
| **Selected items** | Every item the screening flags or that is over a stated amount, and a statistical or monetary unit sample of the routine vouchers (chapter 17 and Table 18-5) | **25-75 lines** | **The model and the auditor.** The model explains what each flag means in accounting terms and drafts the request list of documents provided by the client (PBC) (section 3.4); the auditor reviews and sends it |

In a case of full size, `population.lines` holds the subpopulation, and code narrows it to the selected items before any model call. The simulated case is the first of that size: its 600 lines are the subpopulation that two rules extract ([selection.py](../../evaluation/forward/ap_simulation/selection.py)), and the narrowing to selected items isn't built. In the three cases built from events, `population.lines` holds 4-5 of the 15-18 FY25 entries, picked by a rule that the bundle states in `lines.selection` (for `ap-minimal-fy25@2`: December FY25 entries and FY25 entries of 500,000 USD or more). At that size every line of the subpopulation is also a selected item.

### 3.3 Screening every line by code

Code checks every row of `population.lines`, 5 rows or 5,000, without calling a model. In version 2 of the cases built from events:

- **Cutoff at the year end (`cutoff`):** `posting_date <= 2025-12-31` while `receiving_date > 2025-12-31` flags `L003` in `ap-minimal-fy25@2`: 3,000,000 USD through `EDI-INVOICE`, posted 2025-12-30, with `RR-8902` received 2025-01-03.
- **An incomplete three-way match (`existence`):** an acquisition source (`ACQ-*`, `EDI-*`) where `po`, `receiving_report` or `invoice` is blank flags, in `ap-changed-fy25@2`, `L004` (`VCH-3380`, merchandise received with no purchase order) and `L002` and `L005` (`EDI-FREIGHT`, carrier invoices with no purchase order and no receiving report).
- **An entry that bypasses the subledger (`classification`, `accuracy`, `cutoff`):** `voucher is null` or `source == "MANUAL-JE"` flags, in `ap-multi-stream-fy25@2`, `L003` (340,000 debited to `Accounts payable` against `Notes payable`), `L001` (the 220,000 January reversal) and `L005` (650,000 credited on 2025-12-29 for a repair received on 2025-12-27, with no invoice).

### 3.4 What each flag means, and what to request

A flag says which line needs attention. Accounting rules say what the flag means and which client or third-party documents resolve it (chapter 18 in [[#^arens-2017|Arens et al. 2017]]). This is the model's part of Phase III:

| Flagged line | What code sees | What accounting adds, for the auditor and the request | Answer key in `events.yaml` (`objective` / `finding`) |
|---|---|---|---|
| `ap-minimal-fy25@2` `L003` (`EDI-INVOICE`, 3,000,000) | `posting_date` (2025-12-30) before `receiving_date` (2025-01-03) | Whether `Accounts payable` is overstated depends on the shipping terms: title passes at shipment under FOB shipping point (a valid FY25 payable if shipped by 31 December) and at delivery under FOB destination (an FY26 payable). Request the carrier's shipping document with `PO-45150`, `EDI-99014` and `RR-8902` | `cutoff` / `received_after_year_end` |
| `ap-changed-fy25@2` `L004` against `L002`, `L005` | `po is null` on `VCH-3380` (`Inventory`) and on `VCH-3210` and `VCH-3412` (`Freight and distribution expense`) | Merchandise received (`RR-4510`) with no purchase order raises a question of purchase authorization. A carrier's EDI freight invoice has no goods receiving report by its nature, and is vouched to the carrier's rate agreement and the shipment dispatch logs | `existence` / `missing_purchase_order` against `service_edi_without_po_or_receiving_report` |
| `ap-multi-stream-fy25@2` `L003` (`MANUAL-JE`, 340,000) | `voucher is null`, `other_side_account == "Notes payable"`, `vendor == "V-2095"` | Table 18-5 (classification) keeps interest-bearing obligations out of `Accounts payable`. Request the executed promissory note and the settlement agreement with `V-2095` | `classification` / `reclassified_to_interest_bearing_note` |
| `ap-multi-stream-fy25@2` `L005` (`MANUAL-JE`, 650,000) | `voucher is null`, `invoice is null`, `RR-8895` dated 2025-12-27 | Chapter 18 keeps `Accounts payable` to known billed obligations, and puts unbilled estimates in `Accrued liabilities`. Request `RR-8895`, `PO-45340` and the vendor's invoice of the following January | `cutoff` / `unbilled_receipt_recorded_manually_in_ap` |

### 3.5 Who does what in Phase III

| Who | Does | Never does |
|---|---|---|
| **Code** (a screener, and a later evaluator in `evaluation/`) | Extracts the subpopulation from the full population; screens every line for dates, blank fields, duplicates and manual entries; draws the statistical sample; checks the answer against its schema, and every number against `population.lines` and `test_of_details` in `events.yaml` | Judge what a missing document means in the client's business, or whether an exception is a misstatement |
| **The model** (a later `ap-details`) | Tells accounting situations apart on the selected items (FOB shipping terms, a service EDI invoice against a purchase order for goods, `Notes payable` against `Accrued liabilities` against `Accounts payable`); drafts the requests with the exact document ids and amounts of `population.lines` | Arithmetic; scan tables of hundreds of rows; invent numbers or document ids; call an amount material without a threshold; conclude on control effectiveness, fraud or misstatement |
| **The auditor** (staff, senior, manager) | Sets the sample parameters, such as tolerable misstatement drawn from the performance materiality set in Phase I; reviews and sends the requests; inspects the source documents (invoices, receiving reports, bills of lading, promissory notes); concludes whether an item is an exception or an audit adjustment | Type voucher numbers again or add up ledger totals again by hand |

## 4. How Phase I's answer points Phase III to lines

ISA 330 asks the auditor to design further audit procedures whose nature, timing and extent respond to the risks assessed at the assertion level ([[#^iaasb-2021-handbook|IAASB 2021]]). So a later `ap-details` phase would receive `je-streams`' answer beside `population.lines`. In the three cases, each stream that Phase I finds changed or started leads to the lines Phase III tests:

| Case | Phase I: the stream's status on the views | Phase III: lines, with `objective` from `events.yaml` |
|---|---|---|
| `ap-minimal-fy25@2` | `EDI-INVOICE` started in December FY25: a new source of supplier EDI invoices, posted by the system account `SYS_AP` | `L003` (3,000,000, posted 2025-12-30): `cutoff` |
| `ap-changed-fy25@2` | `EDI-FREIGHT` started in FY25; merchandise acquisitions (`ACQ-POST`) changed, more entries and larger | `L002`, `L005` (`EDI-FREIGHT`) and `L004` (`VCH-3380`, no purchase order): `existence`; `L001`, `L003`: `accuracy` |
| `ap-multi-stream-fy25@2` | `MANUAL-JE` holds three streams: cutoff accruals (`P3`, changed from 410,000 to 650,000), January reversals (`P4`, unchanged at 220,000) and a reclassification to `Notes payable` (`P5`, started) | `L005` (the 650,000 accrual): `cutoff`; `L001` (the 220,000 reversal of the 410,000 FY24 accrual): `accuracy`; `L003` (340,000): `classification` |

A stream that stopped has no FY25 lines to test: `DM-JOURNAL` in `ap-minimal-fy25@2` and `DM-REBATE` in `ap-changed-fy25@2`. Its question to management stays open, and testing it needs evidence outside `population.lines`, such as vendor statements.

[[docs/workstreams/ws001_stream_to_details_pipeline|The stream-to-details pipeline]] sketches the steps between the two phases: the auditor's decisions, and the code that selects the lines.

## Open

- **Phase III, the selection:** narrowing a subpopulation of several hundred lines to 25-75 selected items, by code, under parameters the auditor sets. The simulated case has such a subpopulation, 600 lines extracted by two rules; the cases built from events hold 4-5 lines. Other routes to a case of full size are to extend [case_from_events.py](../../evaluation/forward/case_from_events.py) with routine vouchers and payments, or to extract `Accounts payable` from [[data/external/vynfi-group-audit-3yr-medium/README|vynfi-group-audit-3yr-medium]].
- **Phase III, the system:** the screener in code, and a runnable `ap-details` phase that receives `je-streams`' answer, judged against `test_of_details` (`objective`, `finding`, `procedure`) in `events.yaml`.
- **Phase III, the search for unrecorded liabilities:** cash payments of January FY26 and December receiving reports with no voucher, to model chapter 18's search for unrecorded `Accounts payable` (completeness). The simulation already has goods received in December whose voucher comes in January (7 in the generated case), but its clock stops on 31 December, and no version of `je-population`, up to `je-population@5`, has a place for a record that is not an entry of the two periods: a January payment, or a receiving report with no voucher.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 330, The Auditor's Responses to Assessed Risks. ^iaasb-2021-handbook
