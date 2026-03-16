# WS001. Plain-language explanation: the views, the pipeline, and how streams are built
## 1. What the auditor is looking at: one account, two years, seven views

When a company buys inventory, pays utility and repair bills, records supplier credit notes, and runs weekly electronic payments, every event posts a journal entry to **`Accounts payable`** in its ERP general ledger. In the simulated case `ap-fictitious-vendor-fy25@10` ([bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json)), `Calder Distribution Ltd` has 1,611 entries posted to `Accounts payable` in `FY24` and 1,757 in `FY25` (3,368 entries in total).

At planning under ISA 315 (Revised 2019) ([[#^iaasb-2019-isa315|IAASB 2019]]), an auditor does not read 3,368 individual entries first. Instead, audit analytics software (such as `pwcHalo` or SQL scripts over the ledger extract) profiles 100% of the account's gross activity across both years in small summary tables (**views**):

- **Five one-attribute views:** `sources` (the journal source the entry came through, such as `ACQ-MATCH` or `AP-NONPO`), `posting_users` (which system or human user ID posted it, such as `SYS_MATCH` or `K.NOVAK`), `osje` (the account on the other side of the entry, such as `Inventory` or `Repairs and maintenance`), `trend` (monthly totals `Jan` to `Dec`), and `posting_patterns` (`P1` to `P7`, each naming the exact `Dr ... / Cr ...` account pair).
- **Two two-attribute views** ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]): `source_patterns` (`SP1` to `SP7`, grouped by `source` and `posting_pattern`, with posting months and `amount_change = current - prior`) and `source_users` (`U1` to `U7`, grouped by `source` and `posting_user`, showing who posted through each source without splitting a change in amount across clerks who cover each other on leave).

Alongside `population.views`, the auditor brings **planning context** from prior-year working papers and client planning meetings ([audit-context/3.yaml](../../artifacts/registry/schemas/audit-context/3.yaml)):

- `prior_streams` (`PS1` to `PS4`): last year's process narratives describing how each expected flow starts, which `source` it uses, who posts it, and which other-side accounts it hits.
- `controls` (`CTL1`, `CTL2`): internal controls from the Risk and Control Matrix (voucher approval rules and vendor-master segregation of duties).
- `users_and_roles` (`USR1` to `USR6`): the roster of automated jobs (`SYS_MATCH`, `SYS_PAY`) and human staff (`K.NOVAK`, `T.BAKER`, `S.REID`, `R.HALE`).
- `analytical_expectations` (`AE1`): budget or non-financial volume expectations.
- `known_events` (`K1`, `K2`): what management told the auditor at planning -- representations to corroborate under ISA 500, never standalone evidence ([[#^iaasb-2021-handbook|IAASB 2021]]).
- `parameters`: `investigation_threshold` (`100,000` GBP), borrowed at planning from the ISA 520 threshold concept for differences requiring explanation ([[#^iaasb-2021-handbook|IAASB 2021]]).

## 2. Pipeline: forward simulation, extract boundary, and solution pipeline

In this repository, deterministic Python runs on **both** sides of `bundle.json`, and keeping those two sides distinct prevents test-data generation from being confused with the product under test ([[docs/evaluation/test-data|test data]], "The forward and the inverse"). Today [case_from_scenario.py](../../evaluation/forward/case_from_scenario.py), [outputs.py](../../evaluation/forward/ap_simulation/outputs.py), [je_population.py](../../evaluation/forward/je_population.py), and [phased.py](../../execution/engine/phased.py) span three distinct stages:

```text
1. FORWARD SIMULATION (Testbench only — simulates client reality and the answer key)
   Config + scenarios (evaluation/forward/case_from_scenario.py, evaluation/forward/ap_simulation/)
     ──► Simulated ERP books (3,368 FY24+FY25 GL entries, POs, RRs, invoices, vendors)
     ──► Answer key (answer_key.json — never shown to the system under test)

2. UPSTREAM EXTRACT & AGGREGATION (Simulates pwcHalo / engagement ERP SQL export)
   evaluation/forward/ap_simulation/outputs.py + evaluation/forward/je_population.py:
     • Normalizes each ledger entry to a Posting and sorts deterministically
     • Runs views(), source_patterns(), and source_users() across all 3,368 entries
     ──► Writes the 7 aggregate views into bundle.json
         (bundle.json keeps only 600 filtered FY25 lines and 0 FY24 lines, so nothing
          downstream of bundle.json can recompute the two-year views from bundle.json alone.)

══════════════════ [ bundle.json — Input Boundary of System Under Test ] ══════════════════

3. INVERSE / SOLUTION PIPELINE (Product under test: execution/engine/ + artifacts/registry/systems/)
   • No step of code before the model: the engine has none for deterministic product
       calculations over the input (such as `amount_change`, threshold flags
       `abs(amount_change) >= investigation_threshold`, and view tie-outs).
       So today `amount_change` is pre-computed in Step 2.
   • The phase `understanding` (the one model call of je-understanding@3.3):
       Reads [population.scope, population.views, context]
     ──► Writes structured JSON (`understanding-update@4`): `streams`, `changes`,
         `questions`, and `not_assessed`.
   • Post-run evaluation (`evaluation/evals/understanding.py`):
       Deterministic checks on JSON schema, cell/context number provenance, internal stream
       consistency, and, in its `key:` checks, comparison with `answer_key.json`.
```

Where `source_patterns()` and `source_users()` belong in a real deployment depends on which input boundary a firm's audit platform provides:

- **Boundary A (Upstream platform exports aggregate cubes):** If `pwcHalo` or a standard engagement extract exports both the one-way and two-way aggregate tables, then building `views`, `source_patterns`, and `source_users` stays upstream of `bundle.json` (Step 2), while `amount_change` and threshold flags move into a step of code in the engine, before the model's phase, which [phased.py](../../execution/engine/phased.py) doesn't have yet.
- **Boundary B (Upstream platform exports raw two-year GL lines):** If the upstream tool exports only the raw two-year journal-entry extract (or only the five one-way views without two-way cubes), then giving pre-built `source_patterns` and `source_users` in `bundle.json` would assume an upstream feature that does not exist; under Boundary B, `views()`, `source_patterns()`, `source_users()`, and `amount_change` all move into a step of code in the solution pipeline, over the full two-year GL extract, before the LLM phase runs.

## 3. Algorithm: how `streams` are built from `source_patterns` and context

In `je-understanding@3.3` ([[artifacts/registry/prompts/understanding/3.2|understanding/3.2.md]], checked by [understanding.py](../../evaluation/evals/understanding.py)), Stage 1 (`streams`) sets each stream against its prior stream under ISA 315, its **fit** -- whether each flow documented last year still runs through its expected source, posts to its expected other-side accounts, and is posted only by its expected users -- completely separate from Stage 2 (`changes`), which sets changes in amount against `investigation_threshold`.

Given `source_patterns` (`SP1..SPn`), `posting_patterns` (`P1..Pm`), `source_users` (`U1..Uk`), and `context.prior_streams` (`PS1..PSp`), the stream-construction logic has four steps:

1. **Step A -- Extract the source, accounts and posting users each `prior_stream` (`PS*`) names *(the prose-reading step)*:** From each natural-language narrative `PSi` in `context.prior_streams`, extract `(source, expected_accounts, expected_users)`. For example, `PS1` names source `"AP-NONPO"`, other-side accounts `{"Repairs and maintenance", "Utilities", "Professional fees", "Freight and distribution expense"}`, and posting users `{"K.NOVAK", "T.BAKER"}`. Once those three fields are extracted from prose, Steps B to D are pure set and table logic.
2. **Step B -- Resolve each `source_patterns` row `SPj` via `posting_patterns` (`source_patterns` ⋈ `posting_patterns`):** Join `SPj.posting_pattern` (`Pk`) to `posting_patterns` and read `Pk.accounts` (`"Dr X / Cr Y"`) to obtain `direction` on `scope.account` (`"debit"` or `"credit"`) and the `other_side_account` on the other side.
3. **Step C -- Partition `source_patterns` (`SP1..SPn`) into `streams` (`S1..Sq`) in table order:** Every `SP*` row belongs to **exactly one** stream, bucketed by how many `PS*` items claim `SPj.source` and ordered by each bucket's first `SP*` row:
   - *Dedicated source (`1` `PS*` claims `SPj.source`):* Assign every `SP*` row on that `source` to that `PS*` stream -- even if a row posts to an unexpected other-side account -- so Step D flags the unexpected account on that stream rather than splitting a separate stream off a source of one prior stream.
   - *Shared source (`> 1` `PS*` items share `SPj.source`, such as `MANUAL-JE`):* Match `SPj` to the `PS*` item whose `expected_accounts` contains `SPj.other_side_account`; if none matches, open a new stream with `prior_stream: null`.
   - *Unreferenced source (`0` `PS*` items claim `SPj.source`):* Group by `(SPj.source, SPj.direction)` into a stream with `prior_stream: null` so opposite-direction legs do not merge silently.
4. **Step D -- Compute the four fields of fit for each stream `Sm`:** Let `active_rows` be the rows in `Sm.source_patterns` whose current-period amount is not `null`:
   - If `Sm.prior_stream` is `null`: `activity = "new"`, `accounts_fit = "not_applicable"`, `users_fit = "not_applicable"`, and `unexpected_source_users = []`.
   - Else if `active_rows` is empty: `activity = "gone"`, `accounts_fit = "not_applicable"`, `users_fit = "not_applicable"`, and `unexpected_source_users = []`.
   - Else (`activity = "active"`): set `accounts_fit = "as_expected"` if every other-side account in `active_rows` is in `PS.expected_accounts` (otherwise `"unexpected_accounts"`), collect `unexpected_source_users` as every `U*` row on `Sm.source` with a non-null current-period amount whose `posting_user` is not in `PS.expected_users`, and set `users_fit = "unexpected_users"` when that list is non-empty (otherwise `"as_expected"`).

On [bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json), Steps A to D produce four streams (`S1` to `S4`):

| Stream | `prior_stream` & `source_patterns` | FY25 other-side accounts vs. `PS*` | FY25 `source_users` vs. `PS*` | Fit |
|---|---|---|---|---|
| `S1` (`ACQ-MATCH`) | `PS3`, `["SP1"]` | `Inventory` $\subseteq$ `{Inventory}` | `U1` (`K.NOVAK`), `U2` (`SYS_MATCH`), `U3` (`T.BAKER`) vs. `{SYS_MATCH}` | `active`, `accounts_fit: as_expected`, `users_fit: unexpected_users`, `unexpected_source_users: ["U1", "U3"]` |
| `S2` (`AP-NONPO`) | `PS1`, `["SP2", "SP3", "SP4", "SP5"]` | 4 service expense accounts $\subseteq$ `PS1` | `U4` (`K.NOVAK`), `U5` (`T.BAKER`) vs. `{K.NOVAK, T.BAKER}` | `active`, `accounts_fit: as_expected`, `users_fit: as_expected`, `unexpected_source_users: []` |
| `S3` (`CD-RUN`) | `PS4`, `["SP6"]` | `Cash in bank` $\subseteq$ `{Cash in bank}` | `U6` (`SYS_PAY`) vs. `{SYS_PAY}` | `active`, `accounts_fit: as_expected`, `users_fit: as_expected`, `unexpected_source_users: []` |
| `S4` (`DM-JOURNAL`) | `PS2`, `["SP7"]` | `Purchase returns and allowances` $\subseteq$ `PS2` | `U7` (`T.BAKER`) vs. `{T.BAKER}` | `active`, `accounts_fit: as_expected`, `users_fit: as_expected`, `unexpected_source_users: []` |

## 4. Why an LLM is in the loop, and what is guaranteed

Deterministic Python and SQL own every sum, grouping, difference (`amount_change`), and every check after the run. The LLM owns what table code cannot do without brittle hand-coded parsers: reading the text of last year's working papers (`PS*`, `CTL*`, `USR*`, `AE*`) and client planning statements (`K*`) against the views, connecting items across the sections of the context, and drafting focused client inquiries with concrete Phase I corroborating records:

- **Posting users on the automated match (`ISA 315` / `ISA 330`):** Seeing `U1` (`K.NOVAK`) and `U3` (`T.BAKER`) on `ACQ-MATCH` (`S1`) while `USR1` describes `SYS_MATCH` as an automated three-way match, the helper asks the process owner how those 79 entries were initiated and approved, and asks the system owner a separate question on *why and during what period* `SYS_MATCH` did not record them, requesting the IT change and incident log ([[#^iaasb-2019-isa315|IAASB 2019]]; [[#^iaasb-2021-handbook|IAASB 2021]]).
- **Segregation-of-duties interaction (`ISA 240`):** Seeing `K2` grant `K.NOVAK` backup vendor-master access against `CTL2`, the helper cross-references every current-period `source_users` row posted by `K.NOVAK` (`U4` on `AP-NONPO` and `U1` on `ACQ-MATCH`) and requests the vendor-master creation log since `2025-02-17` with user IDs and evidence of independent review ([[#^iaasb-2021-handbook|IAASB 2021]]).
- **A change partly covered by a known event (`ISA 315` / `ISA 520`):** Setting `SP4`'s `387,656` GBP rise in `Repairs and maintenance` against `K1`'s `~200,000` GBP lift contract without doing mental subtraction, the helper marks `SP4` `partly_covered`, requests the executed contract to corroborate `K1`, and asks for a vendor-by-vendor voucher breakdown (with vendor creation dates) to explain the remaining rise.

Nothing guarantees that an LLM "understands" accounting in general, so the architecture separates three kinds of check:

| Kind | What it checks | What it does not check |
|---|---|---|
| **1. Deterministic checks after the run** ([understanding.py](../../evaluation/evals/understanding.py), without the answer key; they measure and stop nothing) | Valid JSON matching [understanding-update/4.yaml](../../artifacts/registry/schemas/understanding-update/4.yaml); every `SP*` row placed in exactly one stream in table order; internal consistency across `activity`, `accounts_fit`, `users_fit`, and `unexpected_source_users`; exact threshold membership in `changes`; every number in prose present in `views` or `context`; required questions present on uncovered changes, new/gone streams, and unexpected `U*` rows. | Whether a prose note misattributes a valid number to the wrong cell (until [[docs/workstreams/ws001_numbers_by_code_suggestion\|numbers written by code]] is built), or whether a question's phrasing is incisive rather than generic. |
| **2. Checks against the answer key** (the `key:` checks of `evaluation/evals/understanding.py`, against [answer_key.json](../../data/cases/ap-fictitious-vendor-fy25/10/answer_key.json), which the system never sees) | That the fields of each stream's fit, the coverage values, and the question targets (`SP1`, `SP4`, `U1`, `U3`, `USR1`, `K2`, `CTL2`, `U4`) match the answer key, written from the simulated company's ledger, on the one case of `ap-understanding@3.2`. | Generalization to chart-of-accounts structures or process edge cases not yet represented in the test set. |
| **3. Product boundary** ([[docs/product/framing\|the framing]]) | Phase I produces a preliminary planning draft -- each stream's fit and client inquiries -- never audit evidence or an assertion conclusion. The human auditor sets thresholds, reviews every inquiry, inspects client documents, and assesses risk. | Relies on active review by a qualified auditor. |

## Open

- **Choosing Boundary A vs. Boundary B (a step of code in [phased.py](../../execution/engine/phased.py)):** Confirming whether `pwcHalo` exports two-attribute cubes (`source_patterns` and `source_users`) directly (Boundary A, where only `amount_change` and threshold flags move into that step) or whether that step should aggregate `views`, `source_patterns`, and `source_users` from a two-year GL line extract inside the solution pipeline (Boundary B).
- **Shared manual journal sources (`MANUAL-JE`) with multiple `PS*` streams:** `source_users` (`source` by `posting_user`) cannot tell which stream on a shared manual journal a user posted to; checking user alignment per stream on `MANUAL-JE` requires a three-way `(source, posting_pattern, posting_user)` lookup table used only for checks of who posts and never for the threshold of Stage 2, `changes`.
- **Unposted expectations:** A `PS*` stream (or announced `K*` flow) with zero entries in both `FY24` and `FY25` produces no `SP*` row in `source_patterns`, so surfacing completely absent expected flows would require a final pass over unmatched `PS*` IDs and allowing `source_patterns: []` in a future schema version.

## References

- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; ISA 330, The Auditor's Responses to Assessed Risks; ISA 500, Audit Evidence; and ISA 520, Analytical Procedures. ^iaasb-2021-handbook

