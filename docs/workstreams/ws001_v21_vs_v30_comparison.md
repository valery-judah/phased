# WS001. The answers of `je-streams@2.1` and `je-streams@3.0` side by side

A reading, as an auditor would read them, of the answers Haiku 5.5 gave with `je-streams@2.1` and with `je-streams@3.0` on the three cases of [`ap-streams@1.0`](../../artifacts/registry/testsets/ap-streams/1.0.yaml), written on 2025-11-23. Both runs passed every check, and the reading found where 3.0 does better and where it does worse. Most of what 3.0 does worse was taken up in `je-streams@3.1` to `3.3` (section 4; [[docs/workstreams/ws001_prompt_refactor|the prompt refactor]]). The two records were in `runs/` that day and are no longer there, so what this page says of them is as written then. Quotes from the answers are as the model wrote them, and the cases are version 1, where the posting user is the column `preparer`.

## 1. The two runs

Both runs have the model config [haiku-5.5-claude-code/2.yaml](../../artifacts/registry/models/haiku-5.5-claude-code/2.yaml) at medium effort, the engine `phased@0.17.0`, a limit of 16,000 output tokens and the same three cases. They differ in the system only: [2.1.yaml](../../artifacts/registry/systems/je-streams/2.1.yaml) with [[artifacts/registry/prompts/streams/2.1|streams@2.1]], against [3.0.yaml](../../artifacts/registry/systems/je-streams/3.0.yaml) with [[artifacts/registry/prompts/streams/3.0|streams@3.0]] and [transaction-streams@2](../../artifacts/registry/schemas/transaction-streams/2.yaml).

| | `je-streams@2.1` | `je-streams@3.0` |
|---|---|---|
| Record and run | `runs/2025-11-23-ap-streams-v21-haiku-medium`, `20251123T235002Z-740bfe` | `runs/2025-11-23-ap-streams-v3-haiku-medium`, `20251124T001022Z-13b030` |
| Checks of [streams.py](../../evaluation/evals/streams.py) | 84 of 84 (24, 31 and 29) | 94 of 94 (26, 35 and 33) |
| Stage 1, the 14 streams | every stream, total, `totals_view`, `status` and month right | the same, and `direction` right |
| Text for each stream | `linked_by`, about 520 characters, restating cells | `inference_notes`, about 240 characters, naming assumptions only |
| Questions | 8 (2, 4 and 2), about 220 characters each | 9 (2, 4 and 3), about 500 characters each |

Since both pass every check and differ in what an auditor would get from them, they show what the checks can and can't measure.

## 2. Where 3.0 does better

1. **It asks about the January reversal.** In 2.1, `S4` of `ap-multi-stream-fy25@1` (`MANUAL-JE`, `P4`, `Dr Accounts payable / Cr Repairs and maintenance`, 220,000 in January of both periods, posting user `A.CHEN`) is `unchanged`, so 2.1 asked nothing about it and read `S3` (`P3`, the December credit, 410,000 then 650,000) alone. In 3.0, the triggers on manual sources and on pairs of opposite direction select `S4`, link `S3` and `S4` in `related_streams`, and ask with three readings side by side, the other explanations that Arens et al. advise weighing against a first belief ([[#^arens-2017|Arens et al. 2017]], chapter 6, Table 6-1): "Is this entry a reversal of a prior year-end accrual, a settlement against a specific invoice, or a reclassification?" Under ISA 240, entries at the period end and reversals that don't match call for inquiry whether or not the amount changed between the years ([[#^iaasb-2021-handbook|IAASB 2021]]).
2. **It asks the right cutoff question.** On `S3` of `ap-minimal-fy25@1` (`EDI-INVOICE` to `Equipment`, 3,000,000 in December), 2.1 asked "Does the Dec posting belong to FY25, and was the invoice received in that period?". In the audit of Accounts payable, cutoff turns on when goods were received (FOB shipping point or FOB destination) or services done, and not on when the invoice arrived ([[#^arens-2017|Arens et al. 2017]], chapter 18). 3.0 asks when the goods were received, what the shipping terms were, how the EDI feed was matched to an order, a receiving report or a contract, and what supported recording `Equipment` as an asset.
3. **It links streams across the cycle.** On `S4` of `ap-changed-fy25@1` (`EDI-FREIGHT`, 900,000 to `Freight and distribution expense`), 2.1 asked only whether the May and November postings were "a new arrangement or a one-off event". 3.0 links `S4` to `S3` (`ACQ-POST`, `Inventory`) and asks whether some of that freight is inbound cost that belongs in `Inventory`.
4. **It reads the reclassification to `Notes payable` correctly.** On `S5` of `ap-multi-stream-fy25@1` (`Dr Accounts payable / Cr Notes payable`, 340,000 in September), 2.1 read the debit to Accounts payable as "a newly arranged borrowing". 3.0 reads it as a trade payable moved into `Notes payable` and asks for the note, its authorization and its terms of interest and maturity, which govern its classification (Table 18-5 of [[#^arens-2017|Arens et al. 2017]]).
5. **It asks about completeness when debit memos stop.** Where 2.1 asked why the rebate activity stopped, 3.0 asks whether debit memos and rebates ceased, moved to another journal or account, or are now netted inside supplier invoices.
6. **Its Stage 1 text is shorter and has no false sentence.** `direction` shows which streams raise the liability without reading the `accounts` text, and `inference_notes` halves the text. 2.1's note on `S1` of `ap-minimal-fy25@1` said "The recurring trend cell of 100000 appears in every month of both periods". That is false: April, October and December of FY25 hold 600,000, 600,000 and 3,100,000. The input check passed it, since 100000 is a cell of the other nine months.

## 3. Where 3.0 does worse

1. **It states as fact what the views don't show.** 2.1 never did. In 3.0, with the richer words of its prompt, Haiku did three times: it called `A.CHEN` "the only manual preparer in the views" (the note of `S3` in `ap-multi-stream-fy25@1`), wrote "given that the entry bypassed the subledger" (a question on `S3`), and asked why `DM-REBATE` "was posted directly to the general ledger rather than through the purchase ledger" (a question on `S5` of `ap-changed-fy25@1`). Nothing in the views shows whether a source or a posting user is manual, or whether a subledger was used.
2. **It takes the posting user for the approver.** On `S3` of `ap-multi-stream-fy25@1` it asked "Was a supporting schedule or approval obtained from A.CHEN before posting", where `A.CHEN` is the posting user, and the question to ask is who reviewed and approved `A.CHEN`'s entry.
3. **It pairs the wrong periods.** On the same stream it set the January FY25 debit (220,000) against the December FY25 credit (650,000), and the January FY24 debit against the December FY24 credit (410,000). A January FY25 reversal clears the December FY24 accrual (410,000); the December FY25 accrual (650,000) would reverse in January FY26, outside the population. The input check passed this, since every number cited is a cell.
4. **Its questions hold several questions, and its tags are on everything.** The check passes a question when the tags the answer key expects are among its `audit_focus` tags, so Haiku put three tags on 8 of 9 questions and four to six questions in one paragraph. 2.1's questions were about two sentences and asked one thing at a time. An auditor can't send 3.0's question on `S3` of `ap-minimal-fy25@1` to one person: the EDI interface, receiving at the year end and the recording of `Equipment` have different owners.
5. **It asks for detail testing.** On `S3` of `ap-changed-fy25@1` (`ACQ-POST`) it asked, "For each FY25 entry, please provide the purchase order, receiving report and supplier invoice." On `S1` (`CD-BATCH`) it asked for the listings of all 12 payment runs. Vouching every entry of a stream is a test of details, a later phase under ISA 330; the understanding under ISA 315 asks for inquiry and a walkthrough of one transaction ([[#^iaasb-2019-isa315|IAASB 2019]]; [[#^iaasb-2021-handbook|IAASB 2021]]). 2.1 stayed with inquiry.
6. **Its prompt holds the test cases.** 2.1 named no account. `streams@3.0` names Accounts payable situations (EDI, FOB shipping point or FOB destination, `Notes payable` or `Accounts payable`, `Accrued liabilities`, rebates and debit memos) and quotes "Jan reversal of 220,000 against prior Dec posting of 410,000" from `ap-multi-stream-fy25@1`. So part of what 3.0 does better comes from the design of its answer, and part from hints taken from the test set, which belong in an input for the account or the cycle.

## 4. What was taken up

| Problem of 3.0 | Since |
|---|---|
| States as fact what the views don't show | `streams@3.1`: no question rests on a premise the views don't show, and no source or posting user is called manual from its name |
| Takes the posting user for the approver | `streams@3.1`: the field `ask`, and the prompt says the views name only the posting user |
| Pairs the wrong periods | `streams@3.1`: the rule for streams on both sides of a period end. Sonnet 5.5 paired them correctly with 3.2 and 3.3; Haiku 5.5 didn't with 3.1 ([[docs/workstreams/ws001_prompt_refactor\|the prompt refactor]], sections 6.6 to 6.9) |
| Several questions in one, tags on everything | `streams@3.1`: one question mark, one `topic` and at most one `assertion`; `streams@3.2`: one matter, and `assertion` `null` for most questions |
| Asks for detail testing | No rule of `streams@3.3` speaks of it, and no run after 3.0 is recorded as reading for it |
| Holds the test cases | `streams@3.1` has no figure, source name or situation of a case. The guidance for the account isn't an input of `je-streams`; `je-understanding` takes what the auditor knows as its context |

## 5. Evaluators these answers suggested

The page of 2025-11-23 proposed the two records as a pair to build evaluators on: evaluators of audit depth, of how well an assertion fits a question, and of rival readings should rank 3.0 above 2.1; evaluators of statements the views don't support, of the order of periods, of staying within the understanding, and of a question one person can answer should fail 3.0 where 2.1 passes.

What became of it: `je-streams` has no LLM judge. For `je-understanding`, LLM judges ask some of those rules of its answers, such as one matter for each question (`one-matter@2`), a premise the input holds (`premise-held@2`) and no suggested answer (`no-suggested-answer@3`) ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]). The two records can no longer be judged, since they are gone from `runs/`.

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements, and ISA 330, The Auditor's Responses to Assessed Risks. ^iaasb-2021-handbook
