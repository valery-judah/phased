# WS002. Vouching current-year additions to vendor invoices

A planned one-phase system, `vouching`, for the acquisition and payment cycle. For the additions to an intangible asset account that the auditor selected, it compares each journal-entry line with its vendor invoice and the client's capitalization policy, and writes the comparison columns of the testing working paper, as `vouching-working-paper@1`. Proposed on 2025-11-23, after [[docs/workstreams/ws001_transaction_streams|the transaction streams system]] and [[docs/sources/arens-audit-workflow|how Arens et al. organize an audit]]; the name and the output were confirmed on 2025-11-26. Not built: none of the files of section 7 exists.

## 1. Where the test sits in the audit

Arens et al. audit intangibles such as patents, copyrights and software the same way as equipment, in the acquisition and payment cycle. The work on these accounts is split into current-year additions, disposals, amortization and the ending balance. Additions get their own tests of details even though the acquisitions journal was already tested in the tests of transactions, because additions are few, often large, and approved in a special way ([[#^arens-2017|Arens et al. 2017]]).

The test of additions starts from the client's schedule of additions. The auditor tests the large and unusual additions of the whole year, and a representative sample of the rest. The most common procedure is to examine the vendor's invoice, which gives evidence for existence, accuracy, classification and rights; cutoff is tested on additions near year end, usually together with the accounts payable cutoff tests ([[#^arens-2017|Arens et al. 2017]]). ISA 500 calls this kind of procedure inspection of records or documents ([[#^iaasb-2021-handbook|IAASB 2021]]).

The test belongs to Phase III, tests of details of balances ([[docs/domain/domain-concepts|the domain concepts]], "Phase and stage"). It comes after three things: the streams of the account are understood ([[docs/workstreams/ws001_transaction_streams|WS001]]), the risks are assessed, and the auditor has picked the lines. A staff assistant usually does it, and the senior reviews it. The work product is a working paper with one row per selected line, one column per thing checked, and a list of the differences found.

The helper fills the comparison columns and lists the differences. It doesn't pick the lines: ISA 530 leaves the design and selection of the sample to the auditor. It doesn't decide whether a difference is a misstatement, or project it to the rest of the population: ISA 530 requires the auditor to investigate each difference and to project the misstatements found ([[#^iaasb-2021-handbook|IAASB 2021]]). This leaves every audit conclusion to the auditor.

A model is needed because the invoice is text. Seeing that "first-year support" fails the client's policy, or that licence keys were delivered after year end, means reading the description and the dates. Matching structured fields alone would be a job for code.

The five things the invoice is checked for:

| Objective | The question the invoice answers | What it is compared with |
|---|---|---|
| existence | Is there a vendor invoice for this line: the same vendor and the same invoice number? | the line's `vendor` and `invoice` |
| accuracy | Does the invoice total equal the recorded amount? | the line's `amount` |
| classification | Does what was bought meet the client's capitalization policy? | the policy document |
| cutoff | Was the software delivered, or available for use, in the same fiscal year as the posting? | the line's `posting_date` and the scope's `current_period` |
| rights | Is the invoice addressed to the entity? | the scope's `entity` |

Completeness and detail tie-in aren't tested from invoices: completeness needs the invoices behind expense accounts such as repairs and maintenance, and detail tie-in is arithmetic for code (section 8).

## 2. The task

From the population, the documents and the context (section 3), the phase writes one JSON object, `vouching-working-paper@1`, with three parts:

1. `rows`: one per selected line, with `line`, `document` (the id of the document that supports the line, or null when there is none), and for each of the five objectives what the comparison found (`found`) and its `basis`. The field is named `found` because the evaluation uses "result" for what an evaluator gives. The basis gives the words or values of the document that the comparison rests on.
2. `differences`: one per comparison that found `differs`, with `line`, `objective`, `recorded` (the line's value), `document` (the document's value), and one question for the client.
3. `open_items`: one per line with a comparison that found `not shown` or `not tested`, saying what to request.

Each comparison finds one of four:

- `agrees`: the document shows the fact, and it matches the line or meets the policy.
- `differs`: the document shows the fact, and it doesn't match the line or doesn't meet the policy.
- `not shown`: the document is there, but doesn't show the fact, such as an invoice with no delivery date.
- `not tested`: there is no document for the line.

The phase writes the recorded value and the document's value side by side, and works out no number, such as the size of a difference. It doesn't say whether a difference is a misstatement, how much the account is wrong by, or what entry would correct it. It says nothing about the lines that weren't selected.

## 3. The inputs

The system takes three inputs, each read against its schema before any model is woken:

- `population`, in `je-population`: the scope, the five views of the population, and `lines`, the selected lines of the source `AP-INVOICE`. Its `lines.selection` says which lines are there and how they were picked. The proposal named `je-population@1`; the current version is [je-population@5](../../artifacts/registry/schemas/je-population/5.yaml), where the column of the user account is `posting_user`.
- `documents: supporting-documents@1`, new: the documents the client sent, by id. Each has a `kind` (`vendor invoice` or `policy`), `for_lines` (the lines it supports; empty for the policy) and `text` (the document as plain text, the way an auditor reads a scanned invoice).
- `context: audit-context@1` ([audit-context@1](../../artifacts/registry/schemas/audit-context/1.yaml)): the objective of the test, and the approved parameters: the amount for key items and the size of the sample, each with who approved it. `audit-context@3`, the context of `je-understanding`, requires the sections of last year's planning working papers, which a test of additions doesn't use.

The client's capitalization policy is one of the documents, since it is the client's. In short, it says:

- capitalize purchased software licences of more than one year, and the external costs of implementing them, from the date the software is available for use;
- expense maintenance and support, training, subscriptions to hosted software, and items under 5,000 USD.

## 4. The case and its answer key

The planned case is `software-additions-fy25@1`, and its test set `software-additions@1.0` says `designed_by: claude`. Its scope: Entity A, the account Intangible assets, FY25 against FY24, in USD. The selected lines come from the source `AP-INVOICE`, which holds 6,350,000 across 184 FY25 entries. FY25 ends on 31 December 2025.

The selection is the auditor's, given as data:

- the three key items, the `AP-INVOICE` lines of 250,000 or more (`L01` to `L03`);
- a sample of seven of the other 181 entries, drawn at random by the auditor (`L04` to `L10`).

Each line plants one difference, one open item, or none:

| Line | Posted | Amount | Document | What the document shows | existence | accuracy | classification | cutoff | rights |
|---|---|---|---|---|---|---|---|---|---|
| L01 | 2025-12-12 | 1,184,000 | D01, invoice INV-20419 | perpetual licence 944,000 and first-year support 240,000, delivered 10 December | agrees | agrees | differs | agrees | agrees |
| L02 | 2025-06-03 | 640,000 | D02, invoice INV-18802 | licence, delivered 2 June | agrees | agrees | agrees | agrees | agrees |
| L03 | 2025-12-19 | 515,000 | D03, invoice INV-20577 | licence, invoiced 19 December, licence keys delivered 8 January 2025 | agrees | agrees | agrees | differs | agrees |
| L04 | 2025-03-14 | 186,000 | D04 | licence, total 168,000 | agrees | differs | agrees | agrees | agrees |
| L05 | 2025-08-21 | 92,500 | D05 | annual maintenance and support renewal | agrees | agrees | differs | agrees | agrees |
| L06 | 2025-10-02 | 148,000 | D06 | licence, billed to Entity B, a group company | agrees | agrees | agrees | agrees | differs |
| L07 | 2025-04-09 | 64,000 | D07 | implementation services, live on 4 April | agrees | agrees | agrees | agrees | agrees |
| L08 | 2025-11-17 | 210,000 | none | not sent by the client | not tested | not tested | not tested | not tested | not tested |
| L09 | 2025-12-29 | 120,000 | D09 | licence, invoiced 28 December, with no delivery date | agrees | agrees | agrees | not shown | agrees |
| L10 | 2025-07-22 | 75,000 | D10 | invoice INV-19460, while the line records INV-19406 | differs | agrees | agrees | agrees | agrees |

So the answer key has six differences (L01, L03, L04, L05, L06, L10) and two open items (L08: request the invoice; L09: ask when the software was available for use). Two lines agree on everything (L02, L07), so a model that finds a difference everywhere fails too.

Three of the lines test a reading the model can get wrong:

- L01's total agrees, and the difference sits in one part of the invoice. Accuracy compares the totals; classification covers the parts.
- L03's invoice date is in FY25, but the delivery is in FY26. Cutoff goes by delivery, so the invoice date alone isn't enough.
- L10's amount and vendor agree, but the invoice number on the document isn't the line's. The model has to compare it character by character.

## 5. What the prompt has to say

- **What the test is:** comparing each selected line with its document, for the five objectives of section 1, each with its question and what it is compared with.
- **What a comparison can find,** and when each applies (section 2). A document other than a vendor invoice, or one that leaves out a fact, gives `not shown` for that fact. A line with no document gives `not tested` for all five.
- **Existence:** the vendor and the invoice number on the document must equal the line's, character by character.
- **Accuracy:** the invoice total against the line's amount. The parts of an invoice are a question for classification.
- **Classification:** each part of the invoice against the policy, quoting the policy's words in the basis.
- **Cutoff:** the date the software was delivered or available for use, against the fiscal year of the posting date. The invoice date isn't the delivery date.
- **Rights:** the entity the invoice is addressed to, against the scope's entity.
- **Numbers:** copy them from the line or the document, as they are written there. Work out no number: no difference, total or count.
- **Do not:** say whether a difference is a misstatement or material, how much the account is wrong by, or what entry would correct it; say anything about the lines not selected; test anything the documents don't cover.
- **The format:** the JSON object only, matching `vouching-working-paper@1`, with no Markdown around it.

## 6. How the answer is judged

The answer key is a file in the case folder, `answers.yaml` in this plan, as `events.yaml` is for the cases built from events and `answer_key.json` for the simulated case. It holds what each comparison of each line should find, and for each difference the recorded value and the document's value. The checks are in `evaluation/vouching.py`, run on a run's record, and a deterministic evaluator in [evaluators.py](../../evaluation/evals/evaluators.py) would run them in a judging, as `streams@1` runs those of `streams.py`.

| Check | Passes when |
|---|---|
| format | The answer is JSON that matches `vouching-working-paper@1`. If it fails, the other checks don't run. |
| rows | There is one row per selected line and none other, and each row names the document whose `for_lines` holds its line, or null when no document does. |
| comparisons | Each of the 50 comparisons (10 lines, 5 objectives) finds what the answer key says. |
| differences | There is one difference per comparison that found `differs`, and none other. Its `recorded` value equals the line's cell, and its `document` value appears in the document's text. |
| open items | There is one open item per line with a comparison that found `not shown` or `not tested`, and none other. |
| numbers | Every number in the answer is a cell of its line, or appears in its document's text (the input check). |

The checks don't cover two things:

- whether a basis states the document truly, beyond its numbers. The first Haiku run of `je-streams@1.0` wrote a false sentence about the cells that the input check passes ([[docs/workstreams/ws001_transaction_streams|the transaction streams system]]);
- whether the wording draws an audit conclusion. The deterministic evaluator `wording@1` of `je-understanding` searches for words such as "misstatement" or "error" ([rules.py](../../evaluation/evals/rules.py)), and a list misses paraphrases; an LLM judge could read the meaning.

## 7. The files to build

| File | What it holds |
|---|---|
| `artifacts/registry/systems/vouching/1.0.yaml` | The system: the inputs `population`, `documents: supporting-documents@1` and `context: audit-context@1`; `output_format: vouching-working-paper@1`; one phase, `vouching`, that receives all three. |
| `artifacts/registry/prompts/vouching/1.0.md` | The prompt of section 5. |
| `artifacts/registry/schemas/supporting-documents/1.yaml` | The documents' input schema (section 3). |
| `artifacts/registry/schemas/vouching-working-paper/1.yaml` | The answer's schema (section 2). |
| `data/cases/software-additions-fy25/1/bundle.json` | The case of section 4: the population, the ten documents (nine invoices and the policy) and the context. |
| `data/cases/software-additions-fy25/1/answers.yaml` | The answer key. |
| `artifacts/registry/testsets/software-additions/1.0.yaml` | The test set, with `designed_by: claude`. |
| a new version of `artifacts/registry/models/scripted/`, after `scripted@21`, with `<N>/software-additions-fy25@1/vouching.json` | A scripted answer that agrees with the answer key, for a run with no model. |
| `artifacts/run-manifests/vouching-scripted/1.yaml` and `vouching-haiku-claude-code/1.yaml` | The run with no model, and the run with Haiku 5.5. |
| `evaluation/vouching.py`, its evaluator in `evaluation/evals/evaluators.py`, and `evaluation/evals/tests/test_vouching.py` | The checks of section 6, and tests that spoil the scripted answer one way each. |

The run, from `execution/runner/`, as for WS001:

```bash
uv run runner run vouching-scripted@1 --into <name>
```

It should end with `capture: complete`. The checks then run on that run's record, from `evaluation/evals/`, and the scripted answer should pass every one:

```bash
uv run python vouching.py ../../runs/<name>
```

## 8. What it leaves for later

- **Coverage:** how much of the source `AP-INVOICE` the ten lines cover. It is arithmetic on the lines and the `sources` row, so code should write it into the working paper, as it writes every number it can work out.
- **The purchasing trail:** `L03` has no purchase order on its line. A column for the trail from purchase order to receipt to invoice would show that. It isn't one of the five objectives.
- **Lines that aren't vendor bills:** a transfer within the group and a manual accrual need other documents, the intercompany agreement and the accrual's workings. [[docs/workstreams/ws001_copilot_phase_suggestions|Copilot's option A]] sorts lines into these groups for the document request, so it is the step before this one.
- **The other tests of the account:** recomputing amortization against the asset register (arithmetic, for code), the search for unrecorded disposals, and completeness of additions (vouching large debits to repairs and maintenance).
- **The auditor's evaluation:** whether each difference is a misstatement, and projecting the misstatements to the population.

## Open

- **Accounting framework.** The case tests against the client's policy, so it doesn't yet pick IAS 38 or US GAAP. The policy is meant to give the same answer for the ten lines under both; this isn't checked with a practicing auditor.
- **The mixed invoice.** L01 puts the support part under classification, and leaves accuracy to the totals. A practicing auditor may record it the other way.
- **L09.** Whether a missing delivery date is a question for the client, or a request for a delivery record such as the licence key email.
- **The sample.** The case says the seven lines were drawn at random, but holds no record of the draw. A real working paper would keep the method and the seed.
- **The versions of the inputs.** Whether the case takes `je-population@5`, the current version, or `je-population@1`, as the proposal named; and whether the context stays in `audit-context@1`.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2021). [Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements, 2021 edition](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services), which holds ISA 500 and ISA 530. ^iaasb-2021-handbook
