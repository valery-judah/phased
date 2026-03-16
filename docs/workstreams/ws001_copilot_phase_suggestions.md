# WS001. A document request for selected lines, and the economic chain behind an entry: Copilot's suggestions of 2025-11-23

Suggestions from Copilot, written on 2025-11-23 from an auditor's point of view, before `je-streams@1.0`: how a business action becomes a purchase order, an invoice and a journal entry, which assertions break where that chain breaks, and two systems to build on the lines. Neither system was built. Option A, a request for the documents behind selected lines (`vouching-prep@1.0`), was placed after the streams are understood: [[docs/workstreams/ws001_transaction_streams|the transaction streams system]], `je-streams`, came first, and the planned `vouching` system ([[docs/workstreams/ws002_vouching_additions|vouching additions]]) names Option A as the step before it. Option B, a three-way match of purchase order, invoice and entry, waits for tables of purchase orders and invoices. The examples are from the lines of `ap-multi-stream-fy25@2` and `ap-changed-fy25@2`.

## 1. What became of each suggestion

| Suggestion | What became of it |
|---|---|
| Option A, a document request memo for selected lines (`vouching-prep@1.0`, section 3) | Not built. It belongs after the streams are understood and the risks assessed, since the auditor picks the lines then; the lines of a case are picked by a stated rule, with no assessment behind it. The planned `vouching` system takes the lines' documents a step further, and names Option A as the step before it |
| Option B, the three-way match of purchase order, invoice and entry (section 4) | Not built. It needs tables of purchase orders and invoices, which no case has. The lines of every Accounts payable case now hold the numbers of those documents |
| The minimal task of listing the rows of the views that are new or stopped felt empty, since a filter does it | Agreed. It became the `status` of a stream in `je-streams`, beside linking the views into streams, which a filter can't do |
| Sorting lines by the economic action behind them, where a filter on `po IS NULL` can't (section 2) | Kept as the reason a model reads the lines: the planned `vouching` system reads the invoice's text, and [[docs/workstreams/ws001_stream_to_details_pipeline\|the stream-to-details pipeline]] selects lines by their stream |

Three corrections were made to the suggestions when `je-streams` was chosen ([[docs/workstreams/ws001_transaction_streams|the transaction streams system]]): authorization is a control objective, and no financial statement assertion; an AP invoice with no purchase order is a question for the client, and calling it a control breakdown is an audit conclusion; and a misclassification needs the invoice's description, which no case holds. The planned case of the `vouching` system holds the invoices as text.

## 2. The economic chain behind an entry, and the assertions it bears on

In a company an account changes only at the end of a chain, and each kind of number is made at one step of it:

| Step | Who | Numbers it makes |
|---|---|---|
| Commitment | operations or purchasing authorizes a purchase at an agreed price | purchase order number, vendor id, order date, authorized amount |
| Obligation | the vendor delivers and bills, or another event happens with no vendor | invoice number and date, billed amount, the purchase order it cites |
| Recording | an ERP batch or an accountant posts balanced lines | journal entry number, posting date, source, posting user, other-side account, the invoice and purchase order numbers |
| Statement | the posted lines add up to the balance | the balance, the count of entries |

Not every action that posts to `Accounts payable` goes through every step. Five kinds, in the lines of two cases:

| Action | Purchase order and invoice | Example line |
|---|---|---|
| A purchase from a vendor, with a purchase order | both | `L002` of `ap-multi-stream-fy25@2`: `ACQ-JOURNAL`, purchase order `PO-45201`, invoice `INV-71004`, 500,000 USD, against `Equipment` |
| A vendor's bill with no purchase order | an invoice only, which is a question for the client | `L004` of `ap-changed-fy25@2`: `ACQ-POST`, invoice `INV-89105`, vendor `V-309`, 400,000 GBP, against `Inventory` |
| A manual accrual at the year end, before the bill | a purchase order and a receiving report, and no invoice yet: an estimate | `L005` of `ap-multi-stream-fy25@2`: `MANUAL-JE`, purchase order `PO-45340`, receiving report `RR-8895`, 650,000 USD, against `Repairs and maintenance`, on 2025-12-29 |
| The reversal of an accrual | neither, by its nature: it reverses an earlier entry | `L001` of `ap-multi-stream-fy25@2`: `MANUAL-JE`, 220,000 USD, against `Repairs and maintenance`, on 2025-01-15 |
| A reclassification to another liability | neither: a note agreement | `L003` of `ap-multi-stream-fy25@2`: `MANUAL-JE`, vendor `V-2095`, 340,000 USD, against `Notes payable`, on 2025-09-25 |

A vendor's bill for a repair, an expense by its nature, posted to `Equipment` would look like `L002`: both numbers are recorded, and only the invoice's description shows the misclassification. The cases hold no descriptions. A payment, such as the monthly runs of `CD-JOURNAL`, settles a voucher and has no purchase order or invoice of its own.

A filter on `po IS NULL` flags `L004` of `ap-changed-fy25@2` and `L001` and `L003` of `ap-multi-stream-fy25@2` alike. An auditor knows from the action that `L004` is a vendor's bill with no purchase order, a question for the client, while `L001` and `L003` never have a purchase order and need other documents. Where the chain breaks, an assertion is at stake: occurrence, when an entry has no transaction behind it, such as an accrual with no support; accuracy, when an invoice differs from the line; classification, when a repair is posted to an asset; and cutoff or completeness, when an entry belongs to another period or an invoice was left out.

## 3. Option A: a document request for selected lines (`vouching-prep@1.0`)

The suggestion: from the views and the selected lines of an account in `je-population@1`, the helper sorts each line by the trail it records and writes a memo of the documents to request from the client, for vouching, with the activity of the views that the selection leaves out. A staff or senior auditor would use it before the request list goes to the client, so that no mistyped number reaches the client and no vendor invoice is asked for on a reversal or a reclassification.

What the helper may write is bounded three ways: a number on a line points to a record and proves nothing on its own; a blank `po` on a vendor's line is a gap in the trail, which stays open until vouched; and the selected lines say nothing of the lines not selected.

The memo has four sections:

| Section | Lines | What to request |
|---|---|---|
| A complete trail | `invoice` and `po` both recorded, as on the purchase (`L002` of `ap-multi-stream-fy25@2`) | the vendor invoice, the purchase order, and support for delivery or acceptance |
| A partial trail | `invoice` recorded, `po` blank, as on the bill with no purchase order (`L004` of `ap-changed-fy25@2`) | the vendor invoice, and evidence that the purchase was authorized, saying that no purchase order is recorded on the line without saying why |
| No invoice | `invoice` blank, as on the accrual, the reversal and the reclassification (`L005`, `L001` and `L003` of `ap-multi-stream-fy25@2`) | documents that fit the source, the other-side account and the date: the accrual's workings, its approval and the invoice or reversal after the period end; the accrual that the reversal clears; the note agreement |
| Activity not selected | each source with FY25 activity in `sources` | its FY25 amount and entries, copied from the cells, and the ids of its selected lines, with no count or difference worked out |

The checks suggested: every number and identifier of a sentence matches a cell of the row it cites, exactly, with no rounding and no sum; every selected line appears in exactly one of the first three sections; and, for an evaluator that reads meaning, that the documents requested fit each kind of line, that cutoff is noted on the lines near the year end, that no audit conclusion is drawn, and that the activity not selected is stated.

Not built. If it is, its names need a change: it named its phase `vouching` and its prompt `vouching@1.0`, which the planned `vouching` system's own prompt would be. The full manifest and prompt sketch are in this page as committed in `6267df8`.

The suggestion also noted that the numbers of a selection (400,000, 5 and 18 in `ap-changed-fy25@2`) sit only in the text of `lines.selection`, where a check can't read them as cells. `je-population@5` still keeps `selection` as text.

## 4. Option B: the three-way match

Extending [case_from_events.py](../../evaluation/forward/case_from_events.py) to write tables of purchase orders and invoices beside `lines`, for the three-way match of purchase order, invoice and entry. Not built. The lines of the Accounts payable cases hold the numbers of those documents (`po`, `receiving_report`, `receiving_date`, `invoice`), and the simulated case has its vendors in `vendors.json` beside the bundle, but no case holds the purchase orders or invoices themselves.

## Open

- Option A is named as the step before `vouching`. Whether it is built, and under which name, isn't decided.
- Option B needs tables of purchase orders and invoices in a case, and a version of `je-population` with a place for them.
