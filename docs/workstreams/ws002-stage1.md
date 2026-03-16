# WS002. Stage 1, `streams`, of `je-understanding`: what it does, why an auditor works this way, and what is open

What Stage 1 (`streams`) of [je-understanding@3.3](../../artifacts/registry/systems/je-understanding/3.3.yaml) does, why an auditor works this way, and what is still open. The stage is built and runs: the prompt is [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]], the context [audit-context@3](../../artifacts/registry/schemas/audit-context/3.yaml), the answer [understanding-update@4](../../artifacts/registry/schemas/understanding-update/4.yaml), and the examples are from version 10 of the simulated case ([bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json)). The page began on 2025-11-24 as a review of Stage 1 of `understanding@2.1`; its suggestions were built in `je-understanding@3.0`, and section 3 says where each problem it found stands. Rewritten on 2025-11-26.

The words are those of [[docs/domain/domain-concepts|the domain concepts]]. [[docs/workstreams/ws001_source_patterns|The views by two attributes]] describes the views, and [[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]] records the versions and their runs.

## 1. What Stage 1 does

In `je-streams` ([[artifacts/registry/prompts/streams/3.3|streams@3.3]]) there is no context from last year and no view by two attributes, so finding the streams means linking five views that share no key: `sources`, `posting_users`, `osje`, `trend` and `posting_patterns`. In `je-understanding`, code has made those links. It builds `source_patterns` (`SP1`, `SP2`, ...), one row per journal source and posting pattern with its months and `amount_change`, and `source_users` (`U1`, `U2`, ...), one row per journal source and posting user with the amounts and entry counts of both periods.

So Stage 1 finds no links. It sets the rows against last year's process narratives, the items of `context.prior_streams` (`PS1` to `PS4` in version 10), in two steps.

**It puts every row of `source_patterns` in exactly one stream.** The rule goes by journal source:

| Case | Rule | In version 10 |
|---|---|---|
| One prior stream names the source | every row on that source is in its stream, even a row to an account the prior stream doesn't name | `PS1` names `AP-NONPO`, so its stream `S2` holds `SP2` to `SP5`, one row for each of four expense accounts |
| Several prior streams share the source, such as a general journal | each row goes to the prior stream that names its account; a row whose account none names is a stream of its own, with `prior_stream: null` | no source is shared |
| No prior stream names the source | one stream per source with `prior_stream: null`, split by posting pattern when rows debit and credit the account | none |

**It sets each stream against its prior stream in four fields.** Amounts don't change them.

| Field | Values | What decides it |
|---|---|---|
| `activity` | `active`, `new`, `gone` | `new` when no prior stream describes it; `gone` when none of its rows has a current-period amount |
| `accounts_fit` | `as_expected`, `unexpected_accounts`, `not_applicable` | whether every current-period row posts to an account the prior stream names |
| `users_fit` | `as_expected`, `unexpected_users`, `not_applicable` | whether every current-period row of `source_users` on the stream's source has a posting user the prior stream names |
| `unexpected_source_users` | `U*` rows | the rows of `source_users` that don't |

In version 10 the four streams are `active` and their accounts are as expected. Only `S1` differs from last year: `PS3` has SYS_MATCH record matched invoices through `ACQ-MATCH`, and in FY25 the clerks T.BAKER (`U3`) and K.NOVAK (`U1`) also posted through it, so `users_fit` is `unexpected_users`. The answer key ([answer_key.json](../../data/cases/ap-fictitious-vendor-fy25/10/answer_key.json), `planning.streams`) and the golden answer hold the same. The evaluator `understanding@1` ([understanding.py](../../evaluation/evals/understanding.py)) compares every field with the key in its check `key: streams`, and `golden@1` with the golden answer in `stage 1: fields`. Every Sonnet 5.5 answer on version 10 that code could read passes both.

## 2. Why an auditor works this way

**A stream is the unit of process work.** ISA 315 (Revised 2019) asks the auditor to understand how information flows through the information system: how transactions are initiated, recorded, processed and incorporated in the general ledger (paragraph 25(a)). It also asks the auditor to identify the controls that address the risks, and to evaluate their design and whether they are implemented (paragraph 26) ([[#^iaasb-2019-isa315|IAASB 2019]]). AS 2110 asks the same of an understanding of the information system ([[#^pcaob-2010-as2110|PCAOB 2010]]). A service invoice without a purchase order goes the same way whether it is charged to Utilities (`SP5`) or Repairs and maintenance (`SP4`): through `AP-NONPO`, entered by the same two clerks, under the same approval control (`CTL1`). An auditor would plan one walkthrough and one set of controls for `PS1`, not four. So a stream can hold several source patterns.

**Last year's understanding is the starting point.** On a continuing audit the team doesn't describe the flows from nothing. ISA 315 lets the auditor use what was learned in earlier audits, and asks the auditor to evaluate whether it is still relevant and reliable for the current audit (paragraph 16) ([[#^iaasb-2019-isa315|IAASB 2019]]). Setting each stream against its prior stream is that evaluation, at the level the ledger shows: the source, the accounts and the posting users.

## 3. The problems found in 2.1, and where each stands

In 2.1 the context was one list of expectations (`E1` to `E8`) that mixed process narratives, controls, roles and the budget, and each stream had one field, `standing`: `as_understood`, `changed`, `new` or `gone`. The review of 2.1 found five problems. 3.0 changed the context to `audit-context@3` and the answer to `understanding-update@3`, and 3.3 keeps those rules.

| Problem in 2.1 | What 3.0 to 3.3 do | Where it stands |
|---|---|---|
| `standing: "changed"` mixed a change in the process with a change in amount. The payment run (`CD-RUN`) was `changed` only because its row was in `changes`, though SYS_PAY still paid through the same source, account and user | the four fields of section 1 look only at source, accounts and posting users. An amount change stays in `changes`, which names its stream. In version 10, `S3` is `active` and as expected, and `SP6` is in `changes` | closed |
| The rules on an unexpected account contradicted each other. A stream held only rows to the accounts its expectation named, yet `changed` included a row to an account it didn't name | when one prior stream names the source, every row on the source is in its stream, and `accounts_fit` records the account. The answer key builds streams the same way, by source ([planning.py](../../evaluation/forward/ap_simulation/planning.py)) | closed for a source with one prior stream. The rule for a shared source has no case (section 7) |
| `gone` and `changed` overlapped: a stream that stopped had a change at or over the threshold and no current amount | `activity: gone` is its own value, and the amount change is only in `changes` | closed |
| A prior stream with no entries in either period can't be written: a stream needs at least one row | unchanged: `source_patterns` of a stream needs one row or more, and such a prior stream has no row | open (section 7) |
| `users_fit` reads `source_users` by source, so on a source that carries several streams it can't tell which stream a user posted to | unchanged | open (section 7) |

The evaluator of the day didn't read `standing` either. Today `understanding@1` tests in its check `streams` that the four fields agree with each other and that streams and rows are in table order, and in `key: streams` compares each field with the key.

## 4. Three questions kept apart

`standing` in 2.1 answered three questions at once. The answer now has a place for each:

| Question | Standards it comes from | Grain | Where the answer is |
|---|---|---|---|
| How do transactions reach the account: through which source, posted by whom, to which accounts? | ISA 315, paragraph 25(a) ([[#^iaasb-2019-isa315\|IAASB 2019]]) | one stream, a business activity | `streams`: `prior_stream` and `source_patterns` |
| Did the path, the posting users or a control change from last year's understanding? | ISA 315, paragraphs 16 and 26; ISA 240 on entries by people who don't usually post them ([[#^iaasb-2021-handbook\|IAASB 2021]]) | a stream against its prior stream, and a known event against a control | `activity`, `accounts_fit`, `users_fit`, `unexpected_source_users`, and the questions on a `K*` item with its `CTL*` item |
| Which rows changed by the threshold or more, and what explains them? | ISA 315, paragraph 14(b), analytical procedures; ISA 520 for the idea of a difference that needs no further investigation ([[#^iaasb-2021-handbook\|IAASB 2021]]) | one source pattern | `changes`: `coverage`, `covered_by` and `corroborate_with` |

The answers lead to different work. A change that isn't covered leads to inquiry and to records that break the row down, such as vouchers by vendor. A change in posting users or controls bears on whether the auditor can rely on a control, and for which part of the year. ISA 330 asks for evidence that a control the auditor relies on operated throughout the period of reliance ([[#^iaasb-2021-handbook|IAASB 2021]]).

## 5. Working papers and client records at this stage

ISA 315 requires the risk assessment procedures to include inquiry, analytical procedures, and observation and inspection (paragraph 14) ([[#^iaasb-2019-isa315|IAASB 2019]]). A statement by management is an inquiry, and the helper asks for a record to corroborate it.

The auditor's working papers, and where each is in the case's context:

| Working paper | What it holds | In `audit-context@3` |
|---|---|---|
| Process narratives, flowcharts and walkthrough memos of the prior year | how entries are started and recorded, through which source, by which users and systems, to which accounts | `prior_streams` (`PS*`) |
| Risk and control matrix | what could go wrong, by assertion, the controls that address it, and prior deficiencies | `controls` (`CTL*`): two controls, with no assertions or deficiencies |
| Users and roles | the system accounts and people in the process | `users_and_roles` (`USR*`) |
| Budget and non-financial data | expected volumes and rates | `analytical_expectations` (`AE*`) |
| Notes of inquiries of management at planning | what has changed this year | `known_events` (`K*`) |
| Completeness of the population | the extract tied to the trial balance: opening balance, plus credits, less debits, equals closing balance. ISA 500 asks the auditor to evaluate whether information the entity produces is complete and accurate enough for its use ([[#^iaasb-2021-handbook\|IAASB 2021]]) | none: the case holds no balances, and `not_assessed` says the population's completeness isn't assessed |
| Planning analytics | the population broken down, with explanations of the changes | the views, and `changes` in the answer |

The client records the answer asks for, by what raised the question. The records are the `corroborate_with` of the scripted answer, [scripted/15](../../artifacts/registry/models/scripted/15/ap-fictitious-vendor-fy25@10/understanding.json):

| What raised it | What the auditor does | Records |
|---|---|---|
| Posting users the prior stream doesn't name, on a source whose posting user `users_and_roles` describes as automated (`U1`, `U3` on `ACQ-MATCH`; `USR1`) | finds out why the automated match didn't post and what control replaced it, and considers reliance on the match for those weeks (ISA 330) | the IT change and incident log of the matching interface; approval or walkthrough records for those vouchers, with their orders, receiving reports and invoices |
| A known event that changes access against a control (`K2` against `CTL2`, with K.NOVAK's rows `U4` and `U1`) | evaluates the segregation of duties and the review that makes up for it, and the risk of a fictitious vendor on each source K.NOVAK posts through (ISA 240) | the log of vendors created and changed since 2025-02-17, with user ids; K.NOVAK's access approval; the record of independent review |
| A known event that explains part of a change (`K1` on `SP4`) | corroborates management's statement | the executed lift maintenance contract with Pennine Lift Maintenance Ltd and its FY25 invoice summary |
| A change that isn't covered, or is partly covered (`SP4` beyond `K1`; `SP1` against the rate in `AE1`) | breaks the row down to find what drives it, before any selection for Phase II | voucher activity by vendor for both periods, with vendor creation dates; purchases by vendor and supplier price agreements |
| A stream as expected (`S3` on `CD-RUN`, `S4` on `DM-JOURNAL`) | confirms that the design and implementation of its controls still hold (ISA 315, paragraph 26) | a walkthrough of one transaction, such as one debit memo, or one payment run traced to the bank statement. The helper asks no question here; the auditor plans the walkthrough |

## 6. What the model does that code doesn't

Code adds up `source_patterns` and `source_users`, writes `amount_change`, and the check `changes` of `understanding@1` tests which rows are at or over `investigation_threshold`. The context is text, so the model's part is reading it against the rows:

1. **Which prior stream describes a source, and which accounts and posting users it names.** `PS3` is a sentence; the model reads from it that `ACQ-MATCH` should carry SYS_MATCH only, to Inventory. The answer key gets the same from the simulated activities' fields, so a run tests the reading.
2. **Links across the sections of the context.** `USR1` says SYS_MATCH is automated, so the clerks on `ACQ-MATCH` get a second question, to the system owner: why, and during what period, SYS_MATCH didn't record those invoices. `K2` gives K.NOVAK access that `CTL2` keeps from anyone who enters vouchers, so the question on `K2` names `CTL2` and K.NOVAK's current-period rows, `U4` and `U1`. Sonnet on 2.1 asked neither. The prompt asks for both from 3.0 ([[artifacts/registry/prompts/understanding/3.2|understanding@3.2]], Stage 3, `questions`), and every Sonnet answer on version 10 that code could read asks both: `key: questions` asks for `USR1`, `K2`, `CTL2` and `U4`.
3. **The record that would corroborate an answer**, by the kind of matter: an IT incident log, a vendor master log, vouchers by vendor, or a contract (section 5).

The model doesn't decide what follows. It doesn't call an entry manual, a control failed, or a duty unsegregated; it says what needs an answer and what would support one.

## 7. Open points

- **A source shared by several prior streams has no case.** The prompt has a rule for it, and no case tests it: in the simulated case each source has one prior stream, and the answer key maps one prior stream to each source (`prior_by_source` in [planning.py](../../evaluation/forward/ap_simulation/planning.py)), so it couldn't state the rule's answer. `ap-multi-stream-fy25` has three activities on `MANUAL-JE`, and it has no context and no `source_patterns`.
- **Posting users on a shared source.** `source_users` has no posting pattern, so a user on a shared source is checked against every stream on it. A view by source, posting user and posting pattern would answer it, and it would bring back the split by clerk that version 6 removed ([[docs/workstreams/ws001_source_patterns|the views by two attributes]], section 5).
- **A prior stream with no entries in either period.** It has no row, so it has no stream, and nothing asks where it went. It would need a stream with no rows, which `understanding-update@4` doesn't allow, or a check for `PS*` items that no stream names.
- **The kind of procedure.** A question has `topic`, `assertion`, `ask` and `corroborate_with`, and doesn't say whether the work is an inquiry, the inspection of a log or a walkthrough. The review of 2.1 suggested a field for it; it isn't built.
- **Changes by stream. Settled.** The review of 2.1 suggested listing a stream's changes in the stream. What was built is the other way round: each change names its stream (`changes[].stream`), and the check `changes` of `understanding@1` tests that it is the stream its row is in.
- **The ask about the automated user** takes a lapse for granted: "why and during what period" leads toward one reading, an outage. The LLM judges `no-suggested-answer@1` and `premise-held@1` failed it in 4 of their 6 results on three Sonnet answers. A neutral ask is planned for the next prompt version and isn't built.
- **Completeness of the population.** No case holds the trial balance, so the helper can't tie the population to it.

## References

- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; ISA 330, The Auditor's Responses to Assessed Risks; ISA 500, Audit Evidence; and ISA 520, Analytical Procedures. ^iaasb-2021-handbook
- PCAOB (2010). [AS 2110, Identifying and Assessing Risks of Material Misstatement](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2110). Adopted as Auditing Standard No. 12. ^pcaob-2010-as2110
