## source
### 1. What a `source` is in plain English (and in ERP architecture)

In an accounting system (ERP), the **General Ledger (GL)** is a central hub surrounded by operational **subledgers** (Purchasing, Accounts Payable, Cash/Treasury, Payroll, Inventory, Billing) plus a direct screen for typing manual journal entries.

Whenever any module, automated batch job, external interface, or human screen writes a journal entry into the General Ledger, the ERP stamps a header field on that entry recording **which part of the system created it**.

In audit data analytics (like pwcHalo) and in `bundle.json`, that field is called the **journal source** (`source`).

As a software engineer, think of `source` as the **ingress controller / producer service ID** on an event log:

- **`posting_pattern`** (`Dr Inventory / Cr Accounts payable`) tells you **what state change** happened on the ledger.
- **`posting_user`** (`SYS_MATCH` or `T.BAKER`) tells you **which user/service account credentials** executed the write.
- **`source`** (`ACQ-MATCH`, `AP-NONPO`, `CD-RUN`, `MANUAL-JE`) tells you **which code path / module / UI screen** produced the entry -- and therefore **which validation rules ran before it hit the database**.

---

### 2. What `source` looks like in real ERPs (mapped to this repo's codes)

The codes in `bundle.json` (`ACQ-MATCH`, `AP-NONPO`, `CD-RUN`, `DM-JOURNAL`) are readable stand-ins for real ERP header fields:

| Repo `source`                             | Business / Software Path                                         | SAP S/4HANA (`BLART` Doc Type + `TCODE` / `AWTYP`)                                 | Oracle Financials (`JE_SOURCE` + `JE_CATEGORY`)     | NetSuite / Dynamics 365                                   |
| ----------------------------------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------- | --------------------------------------------------- | --------------------------------------------------------- |
| **`ACQ-MATCH`**                           | 3-way matched PO vendor invoice subledger feed                   | Doc Type `RE` via `MIRO` / `MRRL` (`AWTYP = RMRP`, Logistics Invoice Verification) | `Payables` / `Purchase Invoices` (PO-matched)       | `Vendor Bill` (linked to PO + Item Receipt)               |
| **`AP-NONPO`**                            | Direct non-PO expense voucher screen in AP subledger             | Doc Type `KR` via `FB60` (FI Vendor Invoice without MM PO)                         | `Payables` / `Purchase Invoices` (Non-PO)           | `Vendor Bill` (Expense tab, no PO) / `AP Invoice Journal` |
| **`DM-JOURNAL`**                          | Vendor debit/credit memo screen in AP subledger                  | Doc Type `KG` via `FB65` or `MIRO` Credit Memo                                     | `Payables` / `Credit Memos`                         | `Vendor Credit`                                           |
| **`CD-RUN`**                              | Automated treasury / check / EFT payment batch                   | Doc Type `ZP` via `F110` (Automatic Payment Program)                               | `Payables` / `Payments`                             | `Bill Payment` batch (`EFT`)                              |
| **`MANUAL-JE`** *(in multi-stream cases)* | Direct top-side General Ledger journal entry or CSV/Excel upload | Doc Type `SA` or `AB` via `FB50` / `FB01` / `Fiori Upload` (`AWTYP = BKPF`)        | `Manual` or `Spreadsheet` (`WebADI`) / `Adjustment` | `Journal Entry` (`General Journal`)                       |

*(Note: When audit tools like pwcHalo extract data from an ERP, their ETL scripts normalize the client's ERP-specific columns -- such as `JE_SOURCE + JE_CATEGORY` in Oracle or `Document Type + Reference Procedure` in SAP -- into the single `source` column you see in `je-population@5`.)*

---

### 3. Why auditors care so much about `source`

In an audit engagement, `source` is arguably the **single most important structural column** in a General Ledger extract, for three reasons:

1. **Internal controls live on the `source` path, not on the GL account (ISA 315):**
   - Look at `Accounts payable` in version 10 of the case: four completely different code paths write to the exact same GL account.
   - An entry arriving via `ACQ-MATCH` had to pass the ERP's automated 3-way match (`PO price & qty == Receiving Report qty == Invoice`). If the auditor tests IT General Controls (ITGCs) and one automated match configuration, they get comfort over thousands of `ACQ-MATCH` entries at once.
   - An entry arriving via `AP-NONPO` bypassed purchasing/receiving altogether and relies on a human supervisor (`R.HALE` in `CTL1`) reviewing a weekly voucher list.
   - An entry arriving via `MANUAL-JE` bypassed **the entire Accounts Payable subledger** -- it creates a payable balance in the GL without even creating a vendor invoice record!
2. **Separating routine subledger flows from non-routine / management-override risk (ISA 240 & ISA 330):**
   - **Formal standard:** **ISA 315 (Revised 2019)** requires understanding *"how journal entries are initiated, recorded, processed, and corrected"*, and **ISA 240** requires testing journal entries for **management override of controls**, distinguishing between *standard recurring subledger entries* and *non-standard / manual top-side adjustments*.
   - **Common audit practice:** Auditors stratify the GL by `source` first. Automated subledger sources (`ACQ-MATCH`, `CD-RUN`) are tested via walkthroughs + control reliance or targeted subledger analytics; manual GL sources (`MANUAL-JE`, `Spreadsheet`) are subjected to high-scrutiny fraud screening.
3. **Catching "broken pipes" and workarounds (`source × posting_user`):**
   - Because each `source` has an expected execution mechanism, pairing `source` with `posting_user` (`source_users`) immediately exposes operational anomalies.
   - In version 10, `ACQ-MATCH` is supposed to be posted solely by the batch service account `SYS_MATCH` (`PS3`). Seeing human clerks `T.BAKER` (`U3`) and `K.NOVAK` (`U1`) on `ACQ-MATCH` tells the auditor right away: *either the automated match stopped and clerks posted matched invoices manually, or users have manual posting rights into an automated source.*

---

### 4. One real-world pitfall software engineers should know

Never assume a `source` code alone *proves* an entry was automated!

- In some ERPs (like Oracle `JE_SOURCE = Payables`), the source is hard-stamped by the subledger posting engine and a user in the manual GL screen cannot spoof it.
- In other ERPs (famously SAP `BLART` Document Types, if IT permissions aren't locked down), a user running a manual journal entry T-code (`FB01`) might still be allowed to pick Document Type `KR` or `RE` from a dropdown.
- That is why `understanding@3.2` has two rules on this:
  1. Never call a `source` or a posting user automated beyond what `context` says of it (`PS*` / `USR*`), and ask when a new `source` appears.
  2. Work from `source_patterns` (`source` by `posting_pattern`) and check in `source_users` (`source` by `posting_user`) which posting users posted through each source, rather than trusting `source` in isolation.

## posting patterns
### 1. What a `posting_pattern` is in plain English (and in software terms)

Every double-entry journal entry is an atomic transaction containing **two or more lines** -- some **Debited (`Dr`)**, some **Credited (`Cr`)** -- whose total debits equal total credits.

If you strip away the date, amount, vendor, user, and journal source from a journal entry, and keep **only the ordered signature of which accounts were debited and which accounts were credited**, that signature is its **`posting_pattern`**.

In `bundle.json`, `posting_patterns` (`P1`-`P7`) looks like this:

| ID        | `accounts` (the pattern signature)                         | Economic meaning on `Accounts payable` (a liability)                                                    |
| --------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `P1`      | `Dr Inventory / Cr Accounts payable`                       | Buying goods on credit (**increases** AP liability)                                                     |
| `P2`-`P5` | `Dr <Expense account> / Cr Accounts payable`               | Buying services (`Freight`, `Prof fees`, `Repairs`, `Utilities`) on credit (**increases** AP liability) |
| `P6`      | `Dr Accounts payable / Cr Cash in bank`                    | Paying off a vendor (**decreases** AP liability)                                                        |
| `P7`      | `Dr Accounts payable / Cr Purchase returns and allowances` | Vendor credit/debit memo for returned goods (**decreases** AP liability)                                |

As a software engineer, think of a `posting_pattern` as a **structural hash of the state-transition shape** of a transaction:

- If a journal entry is a database transaction moving money from Account(s) $B$ to Account(s) $A$: $$\text{pattern}(JE) = \bigl(\text{sorted}(\text{Debit Accounts}),\; \text{sorted}(\text{Credit Accounts})\bigr)$$
- In `je_population.py`, code computes that exact signature on every entry, groups identical signatures together (`P1`, `P2`, ...), and sums their amounts and entry counts.

---

### 2. What auditors call this in real tools (pwcHalo, EY Helix, Deloitte)

In formal auditing standards (ISA 315 / ISA 240), auditors speak of **"double-entry account pairings"** or **"offsetting accounts."** In Big 4 general-ledger analytics tools, the exact concept has dedicated product names:

- **pwcHalo:** calls it a **JE Fingerprint** (which is where this repo originally got it -- renamed to `posting_pattern` in `docs/domain/domain-concepts.md` so prompts use clear domain words rather than proprietary PwC UI jargon).
	- **Level 1 Fingerprint** *(what this repo uses)*: exact GL account names (`Dr Repairs and maintenance / Cr Accounts payable`).
	- **Level 2 Fingerprint**: Financial Statement Line Item (FSLI) or account class (`Dr Operating Expenses + Dr Tax Receivable / Cr Trade Payables`), used when a client has 2,000 GL accounts so compound entries don't explode into thousands of tiny patterns.
- **EY Helix GL Analyzer:** calls it **Account Correlation / Monetary Flow Pairing** (visualized as a Sankey or chord diagram showing how each account flows into and out of `Accounts payable`).

### 3. How `posting_patterns` differs from `osje` ("Other Side of Journal Entry")

At first glance in version 10, `osje` and `posting_patterns` look almost identical -- both have 7 rows with the exact same numbers! That is **only** because every simulated entry in version 10 is a simple 2-line entry (`1 Dr` and `1 Cr`) with no reversals.

In real accounting data, `posting_patterns` gives you **three critical things `osje` loses**:

1. **Direction (`Dr` vs. `Cr` on the account under audit):**
   - `osje` only says *"Cash in bank was on the other side of Accounts payable for `19,366,419`."* Because `osje` reports unsigned gross activity, you cannot tell from `osje` alone whether the company **paid** cash (`Dr AP / Cr Cash` -- normal) or **received cash while crediting AP** (`Dr Cash / Cr AP` -- abnormal refund or loan misclassified in AP!).
   - `posting_patterns` explicitly preserves the sides: `Dr Accounts payable / Cr Cash in bank` (`P6`).
2. **Multi-legged ("compound") journal entries:**
   - Suppose one UK service invoice for `1,000 GBP + 200 GBP VAT` posts as a 3-line entry: `Dr Repairs and maintenance 1,000 + Dr VAT Receivable 200 / Cr Accounts payable 1,200`
   - `osje` splits that entry across two separate rows (`Repairs` and `VAT Receivable`), losing the fact that they happened together in one voucher.
   - `posting_patterns` keeps the whole accounting equation intact: `Dr Repairs and maintenance, VAT Receivable / Cr Accounts payable`.
3. **Normal vs. reversed / weird combinations:**
   - In **ISA 240** (Journal Entry Testing for fraud) and **ISA 315**, one of the classic red flags is an **unusual account pairing** -- for example:
     - `Dr Accounts payable / Cr Revenue` *(extinguishing a vendor liability straight into revenue!)*
     - `Dr Property, Plant & Equipment / Cr Accounts payable` posted through `AP-NONPO` when `PS1` says `AP-NONPO` is only for routine operating expenses *(unauthorized capital asset addition or misclassified repair expense)*.

---

### 4. How `source` + `posting_pattern` work together (`source_patterns`)

Now you can see why pairing the two into `source_patterns` (`SP1..SP7`) is the backbone of Stage 1, `streams`, and Stage 2, `changes`, of `understanding@3.2`:

- **`source` alone (`AP-NONPO = 2,196,958`)** tells you *how* entries entered the ledger, but lumps Freight, Legal Fees, Repairs, and Utilities into one number (hiding the `+387,656` spike in Repairs).
- **`posting_pattern` alone (`Dr Inventory / Cr AP = 17,384,854`)** tells you *what accounting entry* was booked, but in a real company wouldn't tell you whether it came through the automated 3-way match (`ACQ-MATCH`) or a manual year-end top-side adjustment (`MANUAL-JE`).
- **`source_pattern` (`source × posting_pattern`)** pins down **both the source and the accounting double-entry** (`AP-NONPO × Dr Repairs and maintenance / Cr Accounts payable = SP4`), which is the exact unit needed to:
  1. Group GL activity into business process `streams` and check `accounts_fit` against last year's process narrative (`PS*`), and
  2. Measure the change between the periods (`amount_change`) at the specific expense/flow level against `investigation_threshold`.

## source patterns

### 1. What `source_patterns` is (as a SQL / OLAP Fact Summary)

`source_patterns` in `je_population.py` is the **view by two attributes** connecting **how** journal entries arrive (`sources`) with **what accounting double-entry** they book (`posting_patterns`), enriched with monthly cadence and period-over-period change.

If the raw General Ledger postings for `Accounts payable` were a relational table `postings`, `source_patterns` is essentially this deterministic query:

```sql
SELECT
  source,
  posting_pattern,                                  -- foreign key to posting_patterns (P1..Pm)
  DISTINCT_MONTHS(date) FILTER (period = 'FY25') AS months_fy25,
  DISTINCT_MONTHS(date) FILTER (period = 'FY24') AS months_fy24,
  SUM(amount)           FILTER (period = 'FY25') AS amount_fy25,
  SUM(amount)           FILTER (period = 'FY24') AS amount_fy24,
  COALESCE(amount_fy25, 0) - COALESCE(amount_fy24, 0) AS amount_change,
  COUNT(*)              FILTER (period = 'FY25') AS entries_fy25,
  COUNT(*)              FILTER (period = 'FY24') AS entries_fy24
FROM postings
GROUP BY source, posting_pattern
HAVING COUNT(*) > 0;
```

Every row (`SP1`, `SP2`, ...) satisfies **two exact rollup invariants** against the views by one attribute:

1. Summing `amount_fy25` and `entries_fy25` across all `SP*` rows for a given `source` (`SP2 + SP3 + SP4 + SP5` for `AP-NONPO`) equals that source's row in `sources` (`2,196,958` and `269`).
2. Summing `amount_fy25` and `entries_fy25` across all `SP*` rows for a given `posting_pattern` (`P4`) equals `P4`'s row in `posting_patterns` (`884,536` and `83`).
   - *(In version 10 each `P*` happens to come from only one `source`, so `SP1..SP7` is 1-to-1 with `P1..P7`. As soon as **two sources book the same `Dr/Cr` pattern** -- for instance, both `ACQ-MATCH` and `MANUAL-JE` booking `P1: Dr Inventory / Cr Accounts payable` -- `posting_patterns` has **1 row** (`P1`) while `source_patterns` splits it into **2 rows** (`SP1: ACQ-MATCH × P1` and `SP8: MANUAL-JE × P1`).)*

---

### 2. Why every column of `source_patterns` is there

Looking at a real row from version 10 (`bundle.json`):

```json
["SP4", "AP-NONPO", "P4", "all", "all", 884536, 496880, 387656, 83, 64]
["SP7", "DM-JOURNAL", "P7", ["Jan","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov"], 129189, 108922, 20257, 23, 20]
```

Each column does a specific job for the auditor and the LLM:

| Column | Example (`SP4` / `SP7`) | Why it is on `source_patterns` |
|---|---|---|
| `source_pattern` | `"SP4"` | Stable citation key within the bundle so `streams`, `changes`, `questions`, and `evaluation/evals/understanding.py` can check exact row references deterministically. |
| `source` | `"AP-NONPO"` | Ties the row to its journal source (and lets you join to `source_users` on `source`). |
| `posting_pattern` | `"P4"` | Foreign key to `posting_patterns`, giving the other-side account (`Repairs and maintenance`) and direction (`Cr Accounts payable`) without repeating long account strings on every row. |
| `months_fy25`, `months_fy24` | `"all"` or `["Dec"]` or `null` | **Cadence & migration signal** that the `trend` view, by one attribute, hides: shows whether a row runs year-round (`"all"`), is sporadic (`SP7` purchase returns), is period-end only (`["Dec"]` accrual / `["Jan"]` reversal), or cut over mid-year (`["Jan","Feb","Mar"]` on old source -> `["Apr",...,"Dec"]` on new source). |
| `amount_fy25`, `amount_fy24` | `884536`, `496880` (`null` if 0 entries) | Period totals; `null` vs. non-null drives Stage 1 `activity` (`active`, `new`, `gone`). |
| `amount_change` | `387656` | Pre-computed `FY25 - FY24` so the LLM **never performs subtraction** when comparing against `investigation_threshold` (`100000`) or management's `K1` (`200,000`). |
| `entries_fy25`, `entries_fy24` | `83`, `64` | Distinguishes **volume growth** (more invoices) from **ticket-size change** (bigger invoices) -- e.g., `SP4` added only 19 entries (`64 -> 83`, +30%) while amount jumped `+78%` (`+387,656`), signaling higher-value vouchers rather than a flood of small bills. |

---

### 3. Five real-world audit patterns that `source_patterns` reveals immediately

Why is `(source, posting_pattern)` such a sweet spot for Phase I audit planning? Because nearly every structural or analytical anomaly at the account level leaves a distinct signature in `source_patterns`:

1. **Same economic transaction, another source (Subledger Bypass):**
   - `SP1`: `ACQ-MATCH × P1 (Dr Inventory / Cr AP)` -- routine 3-way matched inventory purchases.
   - `SP8`: `MANUAL-JE × P1 (Dr Inventory / Cr AP)` in `["Dec"]` -- someone booked inventory straight into `Accounts payable` via a manual top-side journal entry at year-end, bypassing PO, receiving report, and vendor subledger! `posting_patterns` (`P1`) and `osje` (`Inventory`) would completely hide `SP8` inside the `17.4M` `Inventory` total; `source_patterns` pops it out as its own row.
2. **Mid-year ERP / Interface Migration:**
   - `SP1`: `LEGACY-EDI × P1`, `months_fy25: ["Jan", "Feb", "Mar"]`
   - `SP8`: `CLOUD-EDI × P1`, `months_fy25: ["Apr", "May", ..., "Dec"]`, `months_fy24: null`
   - `source_patterns` immediately shows the handoff month (`Mar -> Apr`) on the exact same `posting_pattern`, prompting the auditor to plan **dual walkthroughs** (pre-April and post-April) and test cutover completeness.
3. **Coding / Classification Drift on an Existing Subledger (`accounts_fit = "unexpected_accounts"`):**
   - `AP-NONPO` is supposed to book only 4 operating expenses (`PS1`), and suddenly `SP8` (`AP-NONPO × Dr Software intangibles / Cr AP`) appears. That tells the auditor clerks are capitalizing assets directly through the routine service-voucher screen without fixed-asset controls.
4. **Isolating a Specific Expense Spike Inside a Shared Voucher Screen:**
   - In version 10, `AP-NONPO` as a whole rose `+357,802` across 4 expense accounts (`Freight -5,411`, `Prof fees -19,805`, `Utilities -4,638`, `Repairs +387,656`). Grouping by `(source, posting_pattern)` isolates the spike onto `SP4` (`Repairs`) alone so the auditor doesn't waste time investigating Utilities or Legal Fees.
5. **Stopped Sub-Process (`activity = "gone"`):**
   - If `SP7` (`DM-JOURNAL × Cr Purchase returns`) has `amount_fy24: 108922` and `amount_fy25: null`, the auditor immediately asks a **completeness** question: *Did vendor returns genuinely stop, or are credit memos sitting unrecorded in a warehouse inbox (overstating Accounts payable)?*

---

### 4. What `source_patterns` intentionally *does not* hold (and why)

Just as important is what `source_patterns` leaves out:

- **No `posting_user`:** Deliberately kept out (and put in `source_users` instead) because multiple AP clerks (`K.NOVAK`, `T.BAKER`) share `AP-NONPO` and cover each other's vacations. Including `posting_user` in `source_patterns` fragmented a single business flow into per-clerk slices whose `amount_change` fluctuated with who went on holiday.
- **No `vendor` or `voucher` / `po` document IDs:** Those live one level down in `population.lines` and subledgers. Keeping `source_patterns` at `(source, posting_pattern)` ensures the table stays compact (**5-30 rows** even when the underlying GL has **500,000 lines**), making it cheap and reliable for Phase I planning before drilling into `lines` in Phase II/III.
- **Positional IDs (`SP1..SPn`):** Notice `SP4` is assigned by row position in one bundle. When code (`outputs.py` or `planning.py`) compares two runs of the company, it joins on the natural composite key `(source, accounts)` rather than `"SP4"`.

## Joins inside the audit procedure
### Decoupling the forward pass from the audit procedure

[bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json) is a hard boundary between two unrelated parts of the repository ([[docs/evaluation/test-data|test data]], "The forward and the inverse"):

- **Forward pass (`evaluation/forward/` -- testbench and upstream extract simulation):** Simulates a company's books, builds `bundle.json` in the normalized table format an upstream analytics extract produces (`posting_patterns`, `source_patterns`, `source_users`, plus prose `context`), and writes [answer_key.json](../../data/cases/ap-fictitious-vendor-fy25/10/answer_key.json) from the simulated activities so `evaluation/` has an answer key. Using Python in `evaluation/forward/` to normalize `source_patterns` (`SP4 -> P4`) and to compute `answer_key.json` is ordinary test-fixture construction; the system under test never sees how `bundle.json` was made.
- **Audit procedure (`execution/engine/` and [je-understanding/3.3.yaml](../../artifacts/registry/systems/je-understanding/3.3.yaml) -- the system under test):** Starts strictly at `bundle.json`. It receives only `population.scope`, `population.views`, and `context`, and produces the planning update ([understanding-update/4.yaml](../../artifacts/registry/schemas/understanding-update/4.yaml)) from those inputs alone.

Everything below is strictly about what happens inside the audit procedure once `bundle.json` arrives.

### The three kinds of joins inside the audit procedure

To produce `streams`, `changes`, and `questions` under [[artifacts/registry/prompts/understanding/3.2|understanding/3.2.md]], the audit procedure connects facts stored in separate parts of `bundle.json`. Those connections are three distinct kinds of joins:

1. **Kind A -- Table-to-table key joins (`population.views` ⋈ `population.views`):** Exact identifier matches between structured aggregate tables:
   - *`source_patterns` ⋈ `posting_patterns` (on `posting_pattern`):* Dereferencing `SP4`'s `"P4"` to `"Dr Repairs and maintenance / Cr Accounts payable"` so the procedure knows `SP4`'s other-side accounts and debit/credit direction on `Accounts payable`.
   - *`source_patterns` ⋈ `source_users` (on `source`):* Connecting a stream's `source` (`"ACQ-MATCH"`) to its active current-period user rows (`U1`, `U2`, `U3`) in `source_users`.
2. **Kind B -- Text-to-table joins (`context` prose ⋈ `population.views`):** Matching natural-language notes of the working papers and client statements to structured GL rows and cells:
   - *`prior_streams` (`PS*`) ⋈ (`source`, other-side accounts, `posting_user`):* Reading `PS1`'s prose (*"K.NOVAK and T.BAKER enter them through AP-NONPO to Repairs and maintenance, Utilities..."*) and linking it to `source = "AP-NONPO"`, the other-side accounts resolved on `SP2` to `SP5`, and the users on `U4` and `U5`.
   - *`known_events` (`K*`) and `analytical_expectations` (`AE*`) ⋈ `source_patterns` and `source_users`:* Linking `K1` (*"...charged to Repairs and maintenance... about 200,000 GBP"*) to `SP4`, and linking `K2` (*"K.NOVAK became the backup for vendor master maintenance..."*) to every current-period row in `source_users` where `posting_user == "K.NOVAK"` (`U1`, `U4`).
3. **Kind C -- Text-to-text joins across the sections of the context (`context` ⋈ `context`):** Connecting two separate prose items when their risk meanings interact:
   - *`known_events` (`K2`) ⋈ `controls` (`CTL2`):* Recognizing that `K2` (granting an AP clerk backup vendor-master creation rights) bears directly on `CTL2` (*"nobody who enters vouchers does"*).
   - *`prior_streams` (`PS3`) ⋈ `users_and_roles` (`USR1`):* Recognizing that the expected user `SYS_MATCH` bypassed on `ACQ-MATCH` is described in `USR1` as an automated three-way match, which requires asking the system owner why the automated match did not post those entries.

### Why these are separate kinds of joins (not levels), and how to evaluate moving Kind A to Python

These three operations are not "levels" along one ladder; they are orthogonal joins that differ in input representation, ambiguity, failure mode, and ownership:

| Dimension | Table-to-table key joins (Kind A) | Text-to-table & text-to-text joins (Kinds B & C) |
|---|---|---|
| **What is matched** | Exact schema keys (`"P4" == "P4"`, `"ACQ-MATCH" == "ACQ-MATCH"`) | Unstructured English sentences against GL identifiers and control concepts |
| **Ambiguity** | Zero -- pure relational lookup | Linguistic and domain comprehension (paraphrases, scope of a client explanation, control interaction) |
| **Why the LLM does it in `je-understanding@3.3`** | **Deliberate baseline:** [phased.py](../../execution/engine/phased.py) runs no code before the model, so the normalized views go straight to it | **Core reason an LLM is in the system:** planning working papers and management inquiries arrive as prose, not pre-tagged IDs |
| **Failure mode under scale** | Pointer-lookup slips when `SPk != Pk` or when `source_patterns` and `source_users` have dozens of rows | Misreading the scope of an expectation, control, or management representation |
| **How to improve it** | Pre-join deterministically in Python before the prompt, with no change to prose reasoning | Prompt rules, the design of the context's schema ([audit-context/3.yaml](../../artifacts/registry/schemas/audit-context/3.yaml)), or model capability |

Keeping Kind A separate from Kinds B and C sets up a controlled optimization experiment:

- **Explicit baseline (`je-understanding@3.3`):** State directly that having the LLM perform Kind A table-to-table key joins alongside Kinds B and C is non-optimal; in version 10 (`SP1..SP7` matching `P1..P7` one-for-one), small table size and aligned row suffixes mask lookup errors.
- **Evaluation subset for Kind A:** Hold Kinds B and C constant (same clear prose style) while stressing Kind A -- shared `posting_patterns` across multiple sources so `SPk != Pk` (for example, `SP14 -> P3`), realistic row counts (30--50 `SP*` rows and 20--30 `U*` rows), and a row-binding check in [understanding.py](../../evaluation/evals/understanding.py) verifying that cell numbers and account names cited on a change or question belong to that specific `SP*` row (`SP*` ⋈ `P*`) rather than another row in `views`.
- **Justified optimization:** Compare `je-understanding@3.3` against a version where a step of code before the model pre-joins Kind A (`source_patterns` ⋈ `posting_patterns` and `source` ⋈ `source_users`) in Python while leaving Kinds B and C to the LLM, measuring pass rate, row-binding accuracy, token usage, and latency on the same test set.
