A draft from a chat. The first part, to "Concrete walkthrough on version 8", describes the prompt [[artifacts/registry/prompts/understanding/3.1|understanding@3.1]] of `je-understanding@3.1` on version 8 of the case, where `source_patterns` was named `combinations`, with rows `C1` to `C7`; the parts from "examples" describe [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]] of `je-understanding@3.3` on version 10. The two prompts differ only in those names.

## The Algorithm to Build `streams` from Inputs

To turn those inputs into `streams`, the algorithm takes **four tables/lists**:

- `combinations` (`C1..Cn`): `(combination, source, posting_pattern, months_fy25, months_fy24, amount_fy25, amount_fy24, amount_change, entries_fy25, entries_fy24)`
- `posting_patterns` (`P1..Pm`): `(posting_pattern, accounts)` -> gives the **other-side account** and **debit/credit direction** on the account under audit
- `source_users` (`U1..Uk`): `(source_user, source, posting_user, amount_fy25, amount_fy24, entries_fy25, entries_fy24)`
- `context.prior_streams` (`PS1..PSp`): natural-language process narratives from last year's working papers

Here is the exact **4-step algorithm** of `understanding@3.1` (and mirrored in `answer_key` of `planning.py`):

#### Step A -- Extract the expected footprint of each `prior_stream` (`PS*`) *(the LLM's text-reading step)*

From each prose narrative `PSi` in `context.prior_streams`, extract three expected sets:

- `PSi.source`: the journal source named in the narrative (e.g., `"AP-NONPO"`)
- `PSi.expected_accounts`: the other-side accounts named in the narrative (e.g., `{"Repairs and maintenance", "Utilities", "Professional fees", "Freight and distribution expense"}`)
- `PSi.expected_users`: the `posting_user` IDs named as posting entries in that flow (e.g., `{"K.NOVAK", "T.BAKER"}`)

> Note: this is the **only** part of Stage 1 that requires reading English prose. Once `(source, expected_accounts, expected_users)` is known for each `PS*`, Steps B-D below are 100% deterministic set logic.)

#### Step B -- Resolve every `combinations` row `Cj` to `(source, other_side_account, direction)`

Join `Cj.posting_pattern` (`Pk`) to `posting_patterns`:

- Parse `Pk.accounts` (`"Dr X / Cr Y"`):
  - `direction = "debit"` if `X == scope.account` else `"credit"`
  - `other_side_account` = the account on the other side of `scope.account` (or set of other-side accounts if a compound journal entry touches multiple accounts).

#### Step C -- Partition `combinations` (`C1..Cn`) into `streams` (`S1..Sq`)

Group every row `Cj` into a bucket key `group_key(Cj)` depending on how many `PS*` items claim `Cj.source`:

```python
for C in combinations:  # preserves combinations table order
    claiming_ps = [PS for PS in prior_streams if PS.source == C.source]

    if len(claiming_ps) == 1:
        # Case 1: Source named by one prior stream (e.g. ACQ-MATCH, AP-NONPO, CD-RUN, DM-JOURNAL).
        # One business process owns this source. Even if C hits an unexpected other-side account,
        # keep C inside this stream so Step D flags `accounts_fit = "unexpected_accounts"`.
        bucket = ("prior", claiming_ps[0].id)

    elif len(claiming_ps) > 1:
        # Case 2: Shared source (e.g. MANUAL-JE carrying both payroll accruals and debt reclasses).
        # Disambiguate by other_side_account (and direction if needed).
        matching_ps = [PS for PS in claiming_ps if C.other_side_account in PS.expected_accounts]
        if len(matching_ps) == 1:
            bucket = ("prior", matching_ps[0].id)
        else:
            # New unrecognized activity posted through the shared manual journal
            bucket = ("new_on_shared_source", C.source, C.posting_pattern)

    else:  # len(claiming_ps) == 0
        # Case 3: A journal source no prior stream names (e.g. a new EDI source).
        # Group by (source, direction) so opposite-direction legs don't merge silently.
        bucket = ("new_source", C.source, C.direction)
```

Order the resulting buckets by the table index of their **first `C*` row**, and number them `S1, S2, ..., Sq`. Every `C*` row now belongs to **exactly one** stream.

#### Step D -- Compute the 4 fields of fit per stream `Sm`

For each stream `Sm` with `prior_stream = PS` (`PS` or `null`), `source = Sm.source`, and rows `Sm.combinations`:

```python
active_rows = [C for C in Sm.combinations if C.amount_fy25 is not None]

if PS is None:
    activity = "new"
    accounts_fit = "not_applicable"
    users_fit = "not_applicable"
    unexpected_source_users = []

elif len(active_rows) == 0:
    # Existed in FY24 (`amount_fy24 != null`), zero postings in FY25 (`amount_fy25 == null`)
    activity = "gone"
    accounts_fit = "not_applicable"
    users_fit = "not_applicable"
    unexpected_source_users = []

else:
    activity = "active"

    # 1. Check other-side accounts of active current-period rows against PS.expected_accounts
    observed_accounts = {C.other_side_account for C in active_rows}
    accounts_fit = (
        "as_expected"
        if observed_accounts.issubset(PS.expected_accounts)
        else "unexpected_accounts"
    )

    # 2. Check current-period posting users on this source against PS.expected_users
    unexpected_source_users = [
        U.id
        for U in source_users
        if U.source == Sm.source
        and U.amount_fy25 is not None
        and U.posting_user not in PS.expected_users
    ]
    users_fit = "unexpected_users" if unexpected_source_users else "as_expected"
```

---

### 3. Concrete walkthrough on version 8 (`ap-fictitious-vendor-fy25@8`)

Applying Steps A-D to `bundle.json`:

| Step C Bucket (in `combinations` order) | `combinations` rows | Active FY25 Other-side accounts vs. `PS` | Active FY25 `source_users` vs. `PS` | Resulting Stream Record |
|---|---|---|---|---|
| **1st row `C1`** (`ACQ-MATCH`) -> `PS3` | `["C1"]` | `{"Inventory"}` $\subseteq$ `{"Inventory"}` -> **`as_expected`** | `U1` (`K.NOVAK`), `U2` (`SYS_MATCH`), `U3` (`T.BAKER`) vs. `{"SYS_MATCH"}` -> **`["U1", "U3"]`** | `S1`: `active`, `accounts_fit: as_expected`, `users_fit: unexpected_users`, `unexpected_source_users: ["U1", "U3"]` |
| **2nd row `C2`** (`AP-NONPO`) -> `PS1` | `["C2", "C3", "C4", "C5"]` | `{Freight, Prof fees, Repairs, Utilities}` $\subseteq$ `PS1` -> **`as_expected`** | `U4` (`K.NOVAK`), `U5` (`T.BAKER`) vs. `{K.NOVAK, T.BAKER}` -> **`[]`** | `S2`: `active`, `accounts_fit: as_expected`, `users_fit: as_expected`, `unexpected_source_users: []` |
| **6th row `C6`** (`CD-RUN`) -> `PS4` | `["C6"]` | `{"Cash in bank"}` $\subseteq$ `{"Cash in bank"}` -> **`as_expected`** | `U6` (`SYS_PAY`) vs. `{"SYS_PAY"}` -> **`[]`** | `S3`: `active`, `accounts_fit: as_expected`, `users_fit: as_expected`, `unexpected_source_users: []` |
| **7th row `C7`** (`DM-JOURNAL`) -> `PS2` | `["C7"]` | `{"Purchase returns and allowances"}` $\subseteq$ `PS2` -> **`as_expected`** | `U7` (`T.BAKER`) vs. `{"T.BAKER"}` -> **`[]`** | `S4`: `active`, `accounts_fit: as_expected`, `users_fit: as_expected`, `unexpected_source_users: []` |

---

# examples
## Part 1: Step-by-Step Stage 1 (`streams`) Algorithm in `understanding@3.2` (with Examples)

Stage 1 takes four inputs (`context.prior_streams`, `views.posting_patterns`, `views.source_patterns`, `views.source_users`) plus `scope.account` (`"Accounts payable"`) and `scope.current_period` (`"FY25"`). Monetary `amount_change` and `investigation_threshold` are **ignored** in Stage 1.

---

### Step 1 -- Parse each `prior_stream` (`PS*`) into the source, accounts and posting users it names *(LLM prose step)*

From the English text of each `PS*` in `context.prior_streams`, extract `(source, expected_accounts, expected_users)`:

| `PS*` in version 10 | Prose excerpt | `source` | `expected_accounts` | `expected_users` |
|---|---|---|---|---|
| `PS1` | *"K.NOVAK and T.BAKER enter them through AP-NONPO to Repairs and maintenance, Utilities, Professional fees or Freight and distribution expense."* | `AP-NONPO` | `{Repairs and maintenance, Utilities, Professional fees, Freight and distribution expense}` | `{K.NOVAK, T.BAKER}` |
| `PS2` | *"T.BAKER records a vendor's debit memo ... through DM-JOURNAL to Purchase returns and allowances."* | `DM-JOURNAL` | `{Purchase returns and allowances}` | `{T.BAKER}` |
| `PS3` | *"SYS_MATCH records it through ACQ-MATCH to Inventory."* | `ACQ-MATCH` | `{Inventory}` | `{SYS_MATCH}` |
| `PS4` | *"SYS_PAY pays ... through CD-RUN from Cash in bank..."* | `CD-RUN` | `{Cash in bank}` | `{SYS_PAY}` |

Also count how many `PS*` items claim each `source`:

- `claims("ACQ-MATCH") = [PS3]` (count = 1 -> **dedicated source**)
- `claims("AP-NONPO") = [PS1]` (count = 1 -> **dedicated source**)
- `claims("CD-RUN") = [PS4]` (count = 1 -> **dedicated source**)
- `claims("DM-JOURNAL") = [PS2]` (count = 1 -> **dedicated source**)

---

### Step 2 -- Join each `source_patterns` (`SP*`) row to `posting_patterns` (`P*`)

Look up `SP.posting_pattern` in `posting_patterns` to get the **other-side account(s)** (every account in `accounts` other than `Accounts payable`) and the **direction** on `Accounts payable` (`Dr` vs. `Cr`), plus whether `amount_fy25` is non-null:

| `SP*` | `source` | `P*` | `posting_patterns.accounts` | Other-side account(s) | Direction on AP | `amount_fy25` | `amount_fy24` |
|---|---|---|---|---|---|---|---|
| `SP1` | `ACQ-MATCH` | `P1` | `Dr Inventory / Cr Accounts payable` | `{Inventory}` | `Cr` | `17384854` | `15732822` |
| `SP2` | `AP-NONPO` | `P2` | `Dr Freight and distribution expense / Cr Accounts payable` | `{Freight and distribution expense}` | `Cr` | `278806` | `284217` |
| `SP3` | `AP-NONPO` | `P3` | `Dr Professional fees / Cr Accounts payable` | `{Professional fees}` | `Cr` | `590570` | `610375` |
| `SP4` | `AP-NONPO` | `P4` | `Dr Repairs and maintenance / Cr Accounts payable` | `{Repairs and maintenance}` | `Cr` | `884536` | `496880` |
| `SP5` | `AP-NONPO` | `P5` | `Dr Utilities / Cr Accounts payable` | `{Utilities}` | `Cr` | `443046` | `447684` |
| `SP6` | `CD-RUN` | `P6` | `Dr Accounts payable / Cr Cash in bank` | `{Cash in bank}` | `Dr` | `19366419` | `17375850` |
| `SP7` | `DM-JOURNAL` | `P7` | `Dr Accounts payable / Cr Purchase returns and allowances` | `{Purchase returns and allowances}` | `Dr` | `129189` | `108922` |

---

### Step 3 -- Partition `SP*` rows into `streams` (`S1..Sq`) in table order

`understanding@3.2` defines **three mutually exclusive grouping rules** based on how many `PS*` items name `SP.source`:

#### In version 10 (Rule 1 only -- single `PS*` claims the `source`)

Scan `SP1` through `SP7` in table order:

1. `SP1` (`ACQ-MATCH`) -> claimed only by `PS3` -> opens **Stream `S1`** (`prior_stream: "PS3"`, `source_patterns: ["SP1"]`). *(Notice `S1` maps to `PS3`, not `PS1`, because streams are ordered by their **first row in `source_patterns`**.)*
2. `SP2` (`AP-NONPO`) -> claimed only by `PS1` -> opens **Stream `S2`** (`prior_stream: "PS1"`, `source_patterns: ["SP2"]`).
3. `SP3`, `SP4`, `SP5` (`AP-NONPO`) -> same dedicated source `AP-NONPO` -> appended in table order to **`S2`** (`["SP2", "SP3", "SP4", "SP5"]`).
4. `SP6` (`CD-RUN`) -> claimed only by `PS4` -> opens **Stream `S3`** (`prior_stream: "PS4"`, `source_patterns: ["SP6"]`).
5. `SP7` (`DM-JOURNAL`) -> claimed only by `PS2` -> opens **Stream `S4`** (`prior_stream: "PS2"`, `source_patterns: ["SP7"]`).

#### Examples of the other grouping branches in `understanding@3.2` (not in version 10)

- **Branch 1b -- Dedicated `source` posts to an unexpected account:** Suppose `SP8` appears on `AP-NONPO` with `P8: Dr Equipment / Cr Accounts payable` (`150,000` in FY25).
  - Because **only one** `PS*` (`PS1`) names `AP-NONPO`, `SP8` does **not** become a new stream. It stays inside `S2` (`["SP2", "SP3", "SP4", "SP5", "SP8"]`), and Step 4 sets `S2.accounts_fit = "unexpected_accounts"`.
- **Branch 2 -- Shared `source` (`MANUAL-JE` named by both `PS5` and `PS6`):** Suppose `PS5` says *"Accrue audit fees via `MANUAL-JE` to `Professional fees`"* and `PS6` says *"Record FX revaluation via `MANUAL-JE` to `Foreign exchange loss`"*, and `source_patterns` has:
  - `SP8`: `MANUAL-JE` / `Dr Professional fees / Cr AP` -> matches `PS5` -> stream with `prior_stream: "PS5"`, `["SP8"]`.
  - `SP9`: `MANUAL-JE` / `Dr Foreign exchange loss / Cr AP` -> matches `PS6` -> stream with `prior_stream: "PS6"`, `["SP9"]`.
  - `SP10`: `MANUAL-JE` / `Dr Notes payable / Cr AP` -> named by **neither** `PS5` nor `PS6` -> forms a **separate stream** with `prior_stream: null`, `["SP10"]`, `activity: "new"`.
- **Branch 3 -- Unreferenced `source` (no `PS*` names `EDI-IMPORT`):**
  - If `EDI-IMPORT` has `SP8` (`Dr Inventory / Cr AP`) and `SP9` (`Dr Freight / Cr AP`) -- **same direction (`Cr AP`)** -> **one** stream (`prior_stream: null`, `source_patterns: ["SP8", "SP9"]`, `activity: "new"`).
  - If `EDI-IMPORT` has `SP8` (`Dr Inventory / Cr AP`) and `SP10` (`Dr AP / Cr Inventory`) -- **opposite directions on AP** -> split so opposite legs do not merge (`prior_stream: null`, `activity: "new"`).

---

### Step 4 -- Evaluate the 4 fields of fit (`activity`, `accounts_fit`, `users_fit`, `unexpected_source_users`)

For each stream `Sm`:

1. **`activity`:**
   - If `prior_stream is null` -> `"new"`, and immediately set `accounts_fit = "not_applicable"`, `users_fit = "not_applicable"`, `unexpected_source_users = []`.
   - Else check `active_rows = [SP for SP in Sm.source_patterns if SP.amount_fy25 is not null]`:
     - If `active_rows` is empty (only `amount_fy24` had postings, e.g., a row with `null` in FY25 and an amount in FY24; no row of version 10 is like that) -> `"gone"`, with `accounts_fit = "not_applicable"`, `users_fit = "not_applicable"`, `unexpected_source_users = []`.
     - Otherwise -> `"active"`.
2. **`accounts_fit` (only when `activity == "active"`):**
   - Collect other-side accounts across **`active_rows` only** (note: if an unexpected-account row existed in FY24 with `amount_fy25: null`, it does **not** trigger `"unexpected_accounts"` in FY25).
   - Every other-side account $\in$ `PS.expected_accounts` -> `"as_expected"`; otherwise `"unexpected_accounts"`.
3. **`users_fit` & `unexpected_source_users` (only when `activity == "active"`):**
   - Filter `source_users` to rows where `U.source == Sm.source` **and** `U.amount_fy25 is not null` (again, an FY24-only user with `amount_fy25: null` is ignored).
   - Collect `U.source_user` IDs (in table order) whose `posting_user` $\notin$ `PS.expected_users`.
   - On version 10:
     - **`S1` (`ACQ-MATCH`, `PS3` expects `{SYS_MATCH}`):** `source_users` has `U1` (`K.NOVAK`, `125591`), `U2` (`SYS_MATCH`, `15214563`), `U3` (`T.BAKER`, `2044700`). `K.NOVAK` and `T.BAKER` are not in `{SYS_MATCH}` -> `unexpected_source_users: ["U1", "U3"]`, `users_fit: "unexpected_users"`.
     - **`S2` (`AP-NONPO`, `PS1` expects `{K.NOVAK, T.BAKER}`):** `U4` (`K.NOVAK`), `U5` (`T.BAKER`) -> `[]`, `"as_expected"`.
     - **`S3` (`CD-RUN`, `PS4` expects `{SYS_PAY}`):** `U6` (`SYS_PAY`) -> `[]`, `"as_expected"` *(even though `SP6` jumped by `1990569`, Stage 1 stays `"as_expected"`!)*.
     - **`S4` (`DM-JOURNAL`, `PS2` expects `{T.BAKER}`):** `U7` (`T.BAKER`) -> `[]`, `"as_expected"`.

# partitioning
### 1. What "Partitioning into `streams`" Means

After Step 2 in `stage-1.md` (joining `source_patterns` with `posting_patterns`), you have a flat list of rows `SP1..SPn`. Each `SP*` row is **one `(source, account-pairing)` slice of the ledger**:

- `SP2`: `AP-NONPO` $\times$ `Freight and distribution expense`
- `SP3`: `AP-NONPO` $\times$ `Professional fees`
- `SP4`: `AP-NONPO` $\times$ `Repairs and maintenance`
- `SP5`: `AP-NONPO` $\times$ `Utilities`

**Partitioning** `{SP1..SPn}` into `streams` `{S1..Sq}` means dividing all `SP*` rows into **non-empty, non-overlapping buckets** whose union is the entire table:

1. **Exhaustive (no orphans):** Every `SP*` row goes into a stream (`0` streams is not allowed).
2. **Mutually exclusive (no overlap):** No `SP*` row can belong to two streams (checked by `placed.count(c) != 1` in `understanding.py`).

Conceptually, partitioning **changes the unit of analysis** from *source patterns* (`SP*`) to **streams** (`S*`), each one kind of business activity:

```text
Source patterns (Step 2)                   Streams (Step 3)
──────────────────────────                 ─────────────────────────────────────
SP1 (ACQ-MATCH × Inventory)           ──►  S1 (PS3: matched purchase-order invoices)

SP2 (AP-NONPO  × Freight)             ─┐
SP3 (AP-NONPO  × Professional fees)    ├──► S2 (PS1: service invoices without an order)
SP4 (AP-NONPO  × Repairs & maint.)     │
SP5 (AP-NONPO  × Utilities)           ─┘

SP6 (CD-RUN    × Cash in bank)        ──►  S3 (PS4: Weekly EFT payment run)
SP7 (DM-JOURNAL × Purchase returns)   ──►  S4 (PS2: vendor debit memos)
```

Notice why `stream` is **neither** the same thing as `SP*` **nor** the same thing as `source`:

- **Many `SP*` $\rightarrow$ 1 `stream` (collapsing expense-account fan-out):** One stream (`AP-NONPO`) lets clerks pick from 4 (or 40) expense accounts in a dropdown. That is 4 `SP*` rows, **1** stream.
- **1 `source` $\rightarrow$ Many `streams` (splitting a shared general journal):** One generic screen (`MANUAL-JE`) can be used by Payroll to book bonus accruals (`PS5`), by Treasury to reclassify debt (`PS6`), and by someone booking a one-off adjustment (`prior_stream: null`). That is 1 `source`, **3** completely different streams.

---

### 2. WHY Auditors Partition `SP*` Rows into `streams` (4 Reasons)
#### Reason 1: Controls and walkthroughs attach to the *stream*, not to the expense account (ISA 315)

In a real audit under **ISA 315 (Revised 2019)**, for each stream the engagement team maintains **one process narrative (`PS*`)**, performs **one end-to-end walkthrough**, and tests **one set of internal controls (`CTL*`)**.

- Whether `K.NOVAK` enters a water bill (`Utilities`, `SP5`), a legal bill (`Professional fees`, `SP3`), or a repair bill (`Repairs`, `SP4`) in `AP-NONPO`, the initiation step, the entry screen, the user permissions, and `R.HALE`'s weekly approval (`CTL1`) are **identical**.
- If you kept each `SP*` as its own stream, the audit file would demand 4 duplicate walkthroughs (or 40 in a real chart of accounts) for the exact same process, and every process/user question would be repeated 4 times.

#### Reason 2: Strict partitioning guarantees 100% population completeness (no "dark corners")

Before designing substantive tests (ISA 330), an auditor has to account for **every pound flowing through `Accounts payable`**.

- Forcing `{S1..Sq}` to be a mathematical **partition** of `{SP1..SPn}` guarantees that **no row can be silently dropped** just because no `PS*` mentioned it or because its amount was small.
- Any leftover `SP*` row that doesn't fit last year's flows is forced into a stream with `prior_stream: null` (`activity: "new"`), which automatically triggers questions in Stage 3, `questions`.

#### Reason 3: Distinguishing *coding drift inside an existing stream* from *a brand-new stream*

Look at the subtle rule in `understanding@3.2` (Case 1 above):

- Suppose `SP8` appears: `AP-NONPO` $\times$ `Dr Equipment / Cr Accounts payable`.
- Why keep `SP8` inside `S2` (`PS1`) instead of making `SP8` a `"new"` stream?
- Because `AP-NONPO` is the source of one prior stream (`PS1`). The client did **not** build a new transaction system -- an AP clerk inside the existing `PS1` stream coded a voucher to a capital-asset account (`Equipment`) that `PS1` isn't supposed to touch!
- Putting `SP8` inside `S2` sets `S2.accounts_fit = "unexpected_accounts"` and asks a **classification** question about `SP8` under `PS1`, instead of asking from scratch what `AP-NONPO` is and how `AP-NONPO` entries are initiated and approved.

#### Reason 4: Joining `source_users` (`U*`) at the grain of a stream

`source_users` tells you who posted through `AP-NONPO` (`U4`, `U5`) or `ACQ-MATCH` (`U1`, `U2`, `U3`), **not** which expense account they hit. Grouping `SP2..SP5` into a single `AP-NONPO` stream `S2` gives `source_users` a single stream to check `users_fit` against `PS1` once.

---

### 3. What Comes Immediately After Partitioning (Step 4 in `stage-1.md`)

Once Step 3 puts every `SP*` row into its stream `Sm` (paired with `PS*` or `null`), **Step 4** becomes a clean 3-question check of fit on each stream `Sm`:

1. **`activity` (`active` / `new` / `gone`):** Did this stream post in `FY25`, appear for the first time (`prior_stream: null`), or stop completely (`amount_fy25 == null` on all its `SP*` rows)?
2. **`accounts_fit` (`as_expected` / `unexpected_accounts`):** Did its active `FY25` `SP*` rows stay inside `PS.expected_accounts`?
3. **`users_fit` & `unexpected_source_users`:** Did only `PS.expected_users` post active `FY25` entries on its `source` in `source_users`?

*(And changes in amount like `SP4`'s `+387,656` stay down at the individual `SP*` grain for Stage 2, `changes`, because `Repairs` spiked while `Utilities` and `Freight` in the same stream `S2` did not.)*

# partitioning - detailed

Let's break this into three concrete questions:

1. **What does setting a stream against its prior stream mean in plain English?**
2. **How do we build the partition (`S1..S4`) and the fields of its fit mechanically, step by step?**
3. **What do we actually *do* with the fit (both in Stages 2 and 3 of the prompt, `changes` and `questions`, and in the real audit)?**

## 1. First: what does setting a stream against its prior stream mean?

In software, imagine you join a team maintaining a production system. You have **last year's architecture diagram** (`PS1`-`PS4`), and you have **this year's production traffic logs** (`source_patterns` and `source_users`).

Before investigating traffic spikes, your first question is: **Does last year's architecture diagram still match reality?**

- Are the same 4 services still running, or did one shut down (`gone`) or a new undocumented service appear (`new`)?
- Are they still writing to the same database tables (`accounts_fit`)?
- Are they still being called by the same service accounts / human roles (`users_fit`)?

In auditing, bringing last year's documented streams (`PS1`-`PS4`) into this year's audit file and checking whether each still operates the same way is updating the understanding: ISA 315 lets the auditor use what was learned in earlier audits, if it is still relevant. An auditor never re-interviews the whole company from scratch in Year 2 if last year's stream didn't change -- they carry it forward and focus only on where reality diverged from last year's notes. This project calls the result the stream's **fit**.

---

## 2. How We Get the Partition and the Fit Step by Step (version 10)
### Step A -- Turn last year's 4 notes (`PS1..PS4`) into a lookup table

Read the English text of `PS1..PS4` in `stage-examples.md`:

- `PS1` $\rightarrow$ source `AP-NONPO` | accounts `{Freight, Professional fees, Repairs, Utilities}` | users `{K.NOVAK, T.BAKER}`
- `PS2` $\rightarrow$ source `DM-JOURNAL` | accounts `{Purchase returns and allowances}` | users `{T.BAKER}`
- `PS3` $\rightarrow$ source `ACQ-MATCH` | accounts `{Inventory}` | users `{SYS_MATCH}`
- `PS4` $\rightarrow$ source `CD-RUN` | accounts `{Cash in bank}` | users `{SYS_PAY}`

Notice each `source` is owned by **at most one** `PS*` note here.

---

### Step B -- Walk top-to-bottom down `SP1..SP7` and drop each row into a folder (`S1..S4`)

First resolve each `SP*` row's account via `posting_patterns` (`SP1 -> P1 -> Inventory`, ..., `SP4 -> P4 -> Repairs`, etc.). Now walk from `SP1` to `SP7` in table order:

1. **Row `SP1`** has `source = "ACQ-MATCH"`.
   - Which `PS*` note owns `"ACQ-MATCH"`? **`PS3`**.
   - Do we have a stream folder for `PS3` yet? No $\rightarrow$ create **`S1`** (`prior_stream: "PS3"`) and put `SP1` inside: `["SP1"]`.
2. **Row `SP2`** has `source = "AP-NONPO"`.
   - Which `PS*` note owns `"AP-NONPO"`? **`PS1`**.
   - Do we have a stream folder for `PS1` yet? No $\rightarrow$ create **`S2`** (`prior_stream: "PS1"`) and put `SP2` inside: `["SP2"]`.
3. **Rows `SP3`, `SP4`, `SP5`** all have `source = "AP-NONPO"`.
   - `"AP-NONPO"` is owned by `PS1`, which **already has folder `S2`**!
   - Drop `SP3`, `SP4`, and `SP5` into **`S2`**: `["SP2", "SP3", "SP4", "SP5"]`.
   - *(Why? Because in the ERP, entering a Freight bill, Legal bill, Repair bill, or Utility bill in `AP-NONPO` is **one stream**, just picking 4 different expense accounts from a dropdown.)*
4. **Row `SP6`** has `source = "CD-RUN"` $\rightarrow$ owned by **`PS4`** $\rightarrow$ create **`S3`** (`prior_stream: "PS4"`, `["SP6"]`).
5. **Row `SP7`** has `source = "DM-JOURNAL"` $\rightarrow$ owned by **`PS2`** $\rightarrow$ create **`S4`** (`prior_stream: "PS2"`, `["SP7"]`).

*(What if a row's `source` was a shared manual screen like `MANUAL-JE` used by two `PS*` notes? Then we match by other-side account too. What if **no** `PS*` note mentioned the row's `source`, like a new `EDI-INVOICE` feed? Then we open a folder with `prior_stream: null`.)*

That gives the exact partition: every row in `SP1..SP7` is in **one and only one** of `S1, S2, S3, S4`.

---

### Step C -- Compute the 4 Fields of Fit for Each Folder (`S1..S4`)

Now open each folder `S1..S4` and check three facts about **FY25** (`amount_fy25 != null`) -- **ignoring changes in amount completely**:

1. **`activity` -- Did this stream run in FY25?**
   - If `prior_stream` is `null` $\rightarrow$ `"new"` (and the next two fields become `"not_applicable"`).
   - Else if every `SP*` row in the folder has `amount_fy25 == null` (ran in FY24, zero entries in FY25) $\rightarrow$ `"gone"`.
   - Else (`amount_fy25` has numbers) $\rightarrow$ **`"active"`**.
   - *In version 10:* `S1`, `S2`, `S3`, `S4` all have `prior_stream != null` and FY25 postings $\rightarrow$ all four are **`"active"`**.
2. **`accounts_fit` -- Did it stay inside the accounts `PS*` listed?**
   - Compare the other-side accounts of the folder's active FY25 `SP*` rows against `PS.expected_accounts`:
   - `S1` (`PS3`): `{Inventory}` vs. `{Inventory}` $\rightarrow$ **`"as_expected"`**.
   - `S2` (`PS1`): `{Freight, Prof fees, Repairs, Utilities}` vs. those exact 4 in `PS1` $\rightarrow$ **`"as_expected"`**.
   - `S3` (`PS4`): `{Cash in bank}` vs. `{Cash in bank}` $\rightarrow$ **`"as_expected"`**.
   - `S4` (`PS2`): `{Purchase returns}` vs. `{Purchase returns}` $\rightarrow$ **`"as_expected"`**.
   - *(If an AP clerk had coded a laptop purchase to `Equipment` in `AP-NONPO` as `SP8`, `S2` would become **`"unexpected_accounts"`**.)*
3. **`users_fit` & `unexpected_source_users` -- Did only the expected users post on this `source` in FY25?**
   - Look up the folder's `source` in `source_users` (`U1..U7`) where `amount_fy25 != null`, and compare `posting_user` against `PS.expected_users`:
   - **`S1` (`source = ACQ-MATCH`):** `PS3` expects **only `{SYS_MATCH}`**.
     - In `source_users` for `ACQ-MATCH`:
       - `U1` = `K.NOVAK` (`125,591` in FY25) $\rightarrow$ **unexpected!**
       - `U2` = `SYS_MATCH` (`15,214,563` in FY25) $\rightarrow$ expected.
       - `U3` = `T.BAKER` (`2,044,700` in FY25) $\rightarrow$ **unexpected!**
     - Result: `users_fit = "unexpected_users"`, `unexpected_source_users = ["U1", "U3"]`.
   - **`S2` (`source = AP-NONPO`):** `PS1` expects `{K.NOVAK, T.BAKER}`; `U4` and `U5` are `K.NOVAK` and `T.BAKER` $\rightarrow$ **`"as_expected"`**, `[]`.
   - **`S3` (`source = CD-RUN`):** `PS4` expects `{SYS_PAY}`; `U6` is `SYS_PAY` $\rightarrow$ **`"as_expected"`**, `[]`.
   - **`S4` (`source = DM-JOURNAL`):** `PS2` expects `{T.BAKER}`; `U7` is `T.BAKER` $\rightarrow$ **`"as_expected"`**, `[]`.

---

## 3. How Is the Fit Actually *Used*?

It is used in **two places**: immediately inside Stages 2 & 3 of this prompt, and right afterward by the human auditor to plan Phase II/III testing.

### Use 1 -- Inside this system (`understanding@3.2` and `understanding.py`)

1. **Separates "bigger volume" from "broken process" (look at `S3` / `CD-RUN`):**
   - In Stage 2 (`changes`), `SP6` (`CD-RUN` payments) jumped by **`+1,990,569` GBP**.
   - In the old prompt (`2.1`), that change in amount forced `S3` to be marked `"changed"`, making it look like the payment process itself changed.
   - Now, Stage 1, `streams`, tells us `S3` is **`active` / `as_expected` / `as_expected`**: `SYS_PAY` still pays vouchers from `Cash in bank` the exact same way; `SP6` simply rose in Stage 2 because voucher volume (`SP1` and `SP4`) rose! So zero wasted questions get asked about `CD-RUN`.
2. **Drives Stage 3, `questions`, deterministically without a threshold:** Every non-expected Stage 1 value automatically triggers specific Stage 3 client inquiries (and `understanding.py` fails the run if any is missing):
   - `S1.users_fit == "unexpected_users"` (`["U1", "U3"]`) **triggers Questions #3 and #4** in `stage-examples.md`:
     - **Question #3** (to `process_owner`): How were `T.BAKER`'s 76 entries (`U3`) and `K.NOVAK`'s 3 entries (`U1`) on `ACQ-MATCH` initiated, matched, and approved? *(Note: `U1` is `125,591`, and even if `U1` had been `500 GBP` -- way below the `100,000` threshold -- Stage 1 still catches it and forces the question!)*
     - **Question #4** (to `system_owner`, cross-referencing `USR1`): Since `SYS_MATCH` is automated, *why and during what dates* did `SYS_MATCH` fail to post those invoices?
   - Similarly, in other cases:
     - `accounts_fit == "unexpected_accounts"` $\rightarrow$ triggers a classification inquiry on the unexpected `SP*` row.
     - `activity == "new"` $\rightarrow$ triggers nature + initiation/approval inquiries on the new stream.
     - `activity == "gone"` $\rightarrow$ triggers a `completeness` inquiry (*did returns stop, or are credit memos sitting unrecorded?*).

---

### Use 2 -- How the Human Auditor Uses It Next (Phase II Audit Plan)

Why does a real auditor need `S1..S4` on their planning working paper? Because **each stream's fit decides how the team will test millions of pounds of transactions in Phase II**:

| Stream | Fit, from Stage 1 | What the Auditor Does Next in Phase II (ISA 330) |
|---|---|---|
| **`S3` (`CD-RUN`, £19.37M)** & **`S4` (`DM-JOURNAL`, £129k)** | Clean (`active`, `as_expected`, `as_expected`) | Roll forward last year's narrative as-is; perform a standard 1-item walkthrough; keep routine planned testing. |
| **`S1` (`ACQ-MATCH`, £17.38M)** | **`users_fit = "unexpected_users"` (`U1`, `U3`)** | **Major change to the audit plan:** Last year, the auditor tested the automated `SYS_MATCH` control once to cover 100% of `ACQ-MATCH`. Because `SYS_MATCH` did not post `U1` + `U3` (`79` entries, `£2.17M`), the auditor **cannot** rely on automated 3-way match over those 6 weeks -- they must **split `ACQ-MATCH` into two subpopulations**: rely on IT controls for `U2` (`SYS_MATCH`, `522` entries) and pull a **manual substantive sample** from the `79` clerk-posted entries (`U1` + `U3`). |
| **`S2` (`AP-NONPO`, £2.20M)** | `as_expected` in Stage 1, **plus** the change of `SP4` in Stage 2 and the question on `K2` and `CTL2` in Stage 3 | Same stream as last year (no new system walkthrough needed), **but** because `K.NOVAK` gained vendor-master access (`K2`) and `Repairs` (`SP4`) rose `+387,656` beyond `K1`'s `200,000`, the auditor targets Phase II substantive detail testing straight at **non-PO `Repairs` vouchers and FY25-created vendors** (where the fictitious vendor `V-880` sits). |