# Worked tables by stage: `je-understanding@3.3` on `ap-fictitious-vendor-fy25@10`

Exact input tables, intermediate join and partition tables, counterfactual Stage 1 partition branches, and final Stage 1--4 outputs ([understanding-update/4.yaml](../../artifacts/registry/schemas/understanding-update/4.yaml), [scripted/15](../../artifacts/registry/models/scripted/15/ap-fictitious-vendor-fy25@10/understanding.json)) under [[artifacts/registry/prompts/understanding/3.2|understanding/3.2.md]].

## 1. Input tables (`bundle.json`)

Scope: `Calder Distribution Ltd`, account **`Accounts payable`**, `current_period = FY25`, `prior_period = FY24`, `currency = GBP`, `investigation_threshold = 100000`.

### 1.1 `views.posting_patterns`

| `posting_pattern` | `accounts` | `amount_fy25` | `amount_fy24` | `entries_fy25` | `entries_fy24` |
|---|---|---|---|---|---|
| `P1` | `Dr Inventory / Cr Accounts payable` | `17384854` | `15732822` | `601` | `560` |
| `P2` | `Dr Freight and distribution expense / Cr Accounts payable` | `278806` | `284217` | `36` | `27` |
| `P3` | `Dr Professional fees / Cr Accounts payable` | `590570` | `610375` | `85` | `85` |
| `P4` | `Dr Repairs and maintenance / Cr Accounts payable` | `884536` | `496880` | `83` | `64` |
| `P5` | `Dr Utilities / Cr Accounts payable` | `443046` | `447684` | `65` | `64` |
| `P6` | `Dr Accounts payable / Cr Cash in bank` | `19366419` | `17375850` | `864` | `791` |
| `P7` | `Dr Accounts payable / Cr Purchase returns and allowances` | `129189` | `108922` | `23` | `20` |

### 1.2 `views.source_patterns`

| `source_pattern` | `source` | `posting_pattern` | `months_fy25` | `months_fy24` | `amount_fy25` | `amount_fy24` | `amount_change` | `entries_fy25` | `entries_fy24` |
|---|---|---|---|---|---|---|---|---|---|
| `SP1` | `ACQ-MATCH` | `P1` | `"all"` | `"all"` | `17384854` | `15732822` | `1652032` | `601` | `560` |
| `SP2` | `AP-NONPO` | `P2` | `"all"` | `"all"` | `278806` | `284217` | `-5411` | `36` | `27` |
| `SP3` | `AP-NONPO` | `P3` | `"all"` | `"all"` | `590570` | `610375` | `-19805` | `85` | `85` |
| `SP4` | `AP-NONPO` | `P4` | `"all"` | `"all"` | `884536` | `496880` | `387656` | `83` | `64` |
| `SP5` | `AP-NONPO` | `P5` | `"all"` | `"all"` | `443046` | `447684` | `-4638` | `65` | `64` |
| `SP6` | `CD-RUN` | `P6` | `"all"` | `"all"` | `19366419` | `17375850` | `1990569` | `864` | `791` |
| `SP7` | `DM-JOURNAL` | `P7` | `["Jan","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]` | `["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov"]` | `129189` | `108922` | `20257` | `23` | `20` |

### 1.3 `views.source_users`

| `source_user` | `source` | `posting_user` | `amount_fy25` | `amount_fy24` | `entries_fy25` | `entries_fy24` |
|---|---|---|---|---|---|---|
| `U1` | `ACQ-MATCH` | `K.NOVAK` | `125591` | `null` | `3` | `null` |
| `U2` | `ACQ-MATCH` | `SYS_MATCH` | `15214563` | `15732822` | `522` | `560` |
| `U3` | `ACQ-MATCH` | `T.BAKER` | `2044700` | `null` | `76` | `null` |
| `U4` | `AP-NONPO` | `K.NOVAK` | `1073585` | `923977` | `127` | `124` |
| `U5` | `AP-NONPO` | `T.BAKER` | `1123373` | `915179` | `142` | `116` |
| `U6` | `CD-RUN` | `SYS_PAY` | `19366419` | `17375850` | `864` | `791` |
| `U7` | `DM-JOURNAL` | `T.BAKER` | `129189` | `108922` | `23` | `20` |

### 1.4 `context` (`audit-context@3`)

| Section | ID | Text |
|---|---|---|
| `prior_streams` | `PS1` | Invoices for services have no purchase order and no receiving report. K.NOVAK and T.BAKER enter them through AP-NONPO to Repairs and maintenance, Utilities, Professional fees or Freight and distribution expense. Each vendor's invoices go to one of the two clerks, and the other covers absences. |
| `prior_streams` | `PS2` | T.BAKER records a vendor's debit memo for goods returned through DM-JOURNAL to Purchase returns and allowances. |
| `prior_streams` | `PS3` | Merchandise is bought on purchase orders. When a vendor's invoice agrees with its order and receiving report, SYS_MATCH records it through ACQ-MATCH to Inventory. |
| `prior_streams` | `PS4` | SYS_PAY pays the vouchers that are due every Friday through CD-RUN from Cash in bank, one entry per voucher. |
| `controls` | `CTL1` | A voucher without an order needs R.HALE's approval, and at 25,000 or more the budget holder's as well. |
| `controls` | `CTL2` | Only vendor master maintenance creates or changes vendors; nobody who enters vouchers does. |
| `users_and_roles` | `USR1`--`USR6` | `USR1`: `SYS_MATCH` (automated three-way match); `USR2`: `SYS_PAY` (automated weekly payment run); `USR3`: `K.NOVAK` (AP clerk, non-PO vouchers); `USR4`: `T.BAKER` (AP clerk, non-PO vouchers); `USR5`: `S.REID` (vendor master maintenance, posts nothing); `USR6`: `R.HALE` (AP supervisor, approves non-PO vouchers). |
| `analytical_expectations` | `AE1` | Management's budget for FY25 has about 7% more merchandise orders and about 4% more service invoices than FY24, at prices like those of FY24. |
| `known_events` | `K1` | A lift maintenance contract with Pennine Lift Maintenance Ltd started in March 2025. Management expects it to cost about 200,000 GBP in FY25, charged to Repairs and maintenance. |
| `known_events` | `K2` | After a staff cut, K.NOVAK became the backup for vendor master maintenance on 2025-02-17 and can create vendors from that date. |

## 2. Stage 1 (`streams`): step-by-step intermediate tables and exact partition output
### Step 1A -- The source, accounts and posting users each item of `context.prior_streams` names *(prose-reading step)*

| `PS*` | Claimed `source` | `# PS* on source` | `expected_accounts` | `expected_users` |
|---|---|---|---|---|
| `PS1` | `AP-NONPO` | `1` (dedicated) | `{Freight and distribution expense, Professional fees, Repairs and maintenance, Utilities}` | `{K.NOVAK, T.BAKER}` |
| `PS2` | `DM-JOURNAL` | `1` (dedicated) | `{Purchase returns and allowances}` | `{T.BAKER}` |
| `PS3` | `ACQ-MATCH` | `1` (dedicated) | `{Inventory}` | `{SYS_MATCH}` |
| `PS4` | `CD-RUN` | `1` (dedicated) | `{Cash in bank}` | `{SYS_PAY}` |

### Step 1B -- Joined table: `source_patterns` $\bowtie$ `posting_patterns` (on `posting_pattern`)

| `SP*` | `source` | `P*` | Joined `accounts` | Other-side accounts | Side on `Accounts payable` | `FY25 active?` (`amount_fy25 != null`) | Partition bucket key `(rule, owner)` |
|---|---|---|---|---|---|---|---|
| `SP1` | `ACQ-MATCH` | `P1` | `Dr Inventory / Cr Accounts payable` | `{Inventory}` | `Cr` | `yes` (`17384854`) | `("dedicated_ps", "PS3")` -> **`S1`** |
| `SP2` | `AP-NONPO` | `P2` | `Dr Freight and distribution expense / Cr Accounts payable` | `{Freight and distribution expense}` | `Cr` | `yes` (`278806`) | `("dedicated_ps", "PS1")` -> **`S2`** |
| `SP3` | `AP-NONPO` | `P3` | `Dr Professional fees / Cr Accounts payable` | `{Professional fees}` | `Cr` | `yes` (`590570`) | `("dedicated_ps", "PS1")` -> **`S2`** |
| `SP4` | `AP-NONPO` | `P4` | `Dr Repairs and maintenance / Cr Accounts payable` | `{Repairs and maintenance}` | `Cr` | `yes` (`884536`) | `("dedicated_ps", "PS1")` -> **`S2`** |
| `SP5` | `AP-NONPO` | `P5` | `Dr Utilities / Cr Accounts payable` | `{Utilities}` | `Cr` | `yes` (`443046`) | `("dedicated_ps", "PS1")` -> **`S2`** |
| `SP6` | `CD-RUN` | `P6` | `Dr Accounts payable / Cr Cash in bank` | `{Cash in bank}` | `Dr` | `yes` (`19366419`) | `("dedicated_ps", "PS4")` -> **`S3`** |
| `SP7` | `DM-JOURNAL` | `P7` | `Dr Accounts payable / Cr Purchase returns and allowances` | `{Purchase returns and allowances}` | `Dr` | `yes` (`129189`) | `("dedicated_ps", "PS2")` -> **`S4`** |

### Step 1C -- Partitioned `streams` joined to `source_users` (exact Stage 1 evaluation table)

Buckets are ordered by the index of their first `SP*` row (`SP1`, `SP2`, `SP6`, `SP7`), giving `S1` to `S4`:

| `id` | `prior_stream` | Partitioned `source_patterns` | Stream `source` | Active FY25 other-side accounts vs. `PS.expected_accounts` | Active FY25 `source_users` (`U*`) vs. `PS.expected_users` | `activity` | `accounts_fit` | `users_fit` | `unexpected_source_users` |
|---|---|---|---|---|---|---|---|---|---|
| **`S1`** | `"PS3"` | `["SP1"]` | `ACQ-MATCH` | `{Inventory}` $\subseteq$ `{Inventory}` | `U1` (`K.NOVAK`), `U2` (`SYS_MATCH`), `U3` (`T.BAKER`) vs. `{SYS_MATCH}` | `"active"` | `"as_expected"` | `"unexpected_users"` | `["U1", "U3"]` |
| **`S2`** | `"PS1"` | `["SP2", "SP3", "SP4", "SP5"]` | `AP-NONPO` | `{Freight, Prof fees, Repairs, Utilities}` $\subseteq$ `PS1` | `U4` (`K.NOVAK`), `U5` (`T.BAKER`) vs. `{K.NOVAK, T.BAKER}` | `"active"` | `"as_expected"` | `"as_expected"` | `[]` |
| **`S3`** | `"PS4"` | `["SP6"]` | `CD-RUN` | `{Cash in bank}` $\subseteq$ `{Cash in bank}` | `U6` (`SYS_PAY`) vs. `{SYS_PAY}` | `"active"` | `"as_expected"` | `"as_expected"` | `[]` |
| **`S4`** | `"PS2"` | `["SP7"]` | `DM-JOURNAL` | `{Purchase returns and allowances}` $\subseteq$ `PS2` | `U7` (`T.BAKER`) vs. `{T.BAKER}` | `"active"` | `"as_expected"` | `"as_expected"` | `[]` |

### Step 1D -- Exact Stage 1 `streams` output (`scripted@15`, `understanding-update@4`)

| `id` | `prior_stream` | `source_patterns`              | `activity` | `accounts_fit`  | `users_fit`          | `unexpected_source_users` | `note`                                                                                                                                                                                                                           |
| ---- | -------------- | ------------------------------ | ---------- | --------------- | -------------------- | ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `S1` | `"PS3"`        | `["SP1"]`                      | `"active"` | `"as_expected"` | `"unexpected_users"` | `["U1", "U3"]`            | PS3 names ACQ-MATCH, SYS_MATCH and Inventory; SP1 posts to Inventory and U2 is SYS_MATCH on ACQ-MATCH in both periods. In FY25 only, U1 (K.NOVAK) and U3 (T.BAKER) also post through ACQ-MATCH, posting users PS3 does not name. |
| `S2` | `"PS1"`        | `["SP2", "SP3", "SP4", "SP5"]` | `"active"` | `"as_expected"` | `"as_expected"`      | `[]`                      | PS1 names AP-NONPO, K.NOVAK and T.BAKER, and the four service expense accounts; SP2 to SP5 post to those accounts in both periods, and U4 and U5 hold only K.NOVAK and T.BAKER on AP-NONPO.                                      |
| `S3` | `"PS4"`        | `["SP6"]`                      | `"active"` | `"as_expected"` | `"as_expected"`      | `[]`                      | PS4 names CD-RUN, SYS_PAY and Cash in bank; SP6 posts to Cash in bank in both periods, and U6 shows only SYS_PAY posting through CD-RUN.                                                                                         |
| `S4` | `"PS2"`        | `["SP7"]`                      | `"active"` | `"as_expected"` | `"as_expected"`      | `[]`                      | PS2 names DM-JOURNAL, T.BAKER and Purchase returns and allowances; SP7 posts to Purchase returns and allowances in both periods, and U7 shows only T.BAKER posting through DM-JOURNAL.                                           |

## 3. Stage 1 counterfactual partition table (all grouping and fit branches)

Version 10 of the case only hits the `"dedicated_ps"` + `"active"` + `"as_expected"`/`"unexpected_users"` branch. To inspect **every** Stage 1 rule in [[artifacts/registry/prompts/understanding/3.2|understanding/3.2.md]], suppose we extend version 10 with two shared-journal narratives (`PS5`: audit-fee accrual via `MANUAL-JE` to `Professional fees` by `M.PATEL`; `PS6`: FX revaluation via `MANUAL-JE` to `Foreign exchange loss` by `M.PATEL`), turn off `DM-JOURNAL` in FY25, add `SP8` (`Equipment` on `AP-NONPO`), add `SP9`--`SP11` on `MANUAL-JE`, and add a new source, `EDI-INVOICE` (`SP12`, `SP13`):

| Hypothetical `SP*` rows | `source` & `# PS*` on `source`  | Joined `accounts` (`P*`)                                                                                  | `amount_fy25` / `amount_fy24`       | Partition rule applied                                                 | Resulting Stream                        | `prior_stream` | `activity`   | `accounts_fit`                                           | `users_fit`        |
| ----------------------- | ------------------------------- | --------------------------------------------------------------------------------------------------------- | ----------------------------------- | ---------------------------------------------------------------------- | --------------------------------------- | -------------- | ------------ | -------------------------------------------------------- | ------------------ |
| `SP2..SP5` + **`SP8`**  | `AP-NONPO` (`1`: `PS1`)         | `SP2..SP5` (4 expenses) + `SP8`: `Dr Equipment / Cr AP` (`P8`, reused elsewhere so `SP8 != P8` if shared) | `150000` / `null` on `SP8`          | Dedicated `PS1` owns **all** `AP-NONPO` rows; `SP8` stays in `S2`      | `S2`: `["SP2","SP3","SP4","SP5","SP8"]` | `"PS1"`        | `"active"`   | **`"unexpected_accounts"`** (`Equipment` $\notin$ `PS1`) | `"as_expected"`    |
| `SP7`                   | `DM-JOURNAL` (`1`: `PS2`)       | `Dr AP / Cr Purchase returns` (`P7`)                                                                      | **`null`** / `108922`               | Dedicated `PS2`, zero active FY25 rows                                 | `S4`: `["SP7"]`                         | `"PS2"`        | **`"gone"`** | `"not_applicable"`                                       | `"not_applicable"` |
| `SP9`                   | `MANUAL-JE` (`2`: `PS5`, `PS6`) | `Dr Professional fees / Cr AP` (`P3` -- **shared pattern!**)                                              | `45000` / `42000`                   | Shared source -> other-side account matches `PS5`                          | `S5`: `["SP9"]`                         | `"PS5"`        | `"active"`   | `"as_expected"`                                          | `"as_expected"`    |
| `SP10`                  | `MANUAL-JE` (`2`: `PS5`, `PS6`) | `Dr Foreign exchange loss / Cr AP` (`P9`)                                                                 | `31000` / `28000`                   | Shared source -> other-side account matches `PS6`                          | `S6`: `["SP10"]`                        | `"PS6"`        | `"active"`   | `"as_expected"`                                          | `"as_expected"`    |
| `SP11`                  | `MANUAL-JE` (`2`: `PS5`, `PS6`) | `Dr Accounts payable / Cr Notes payable` (`P10`)                                                          | `340000` / `null`                   | Shared source -> account in neither `PS5` nor `PS6` -> separate stream | `S7`: `["SP11"]`                        | **`null`**     | **`"new"`**  | `"not_applicable"`                                       | `"not_applicable"` |
| `SP12`, `SP13`          | `EDI-INVOICE` (`0`: none)       | `SP12`: `Dr Inventory / Cr AP` (`P1`), `SP13`: `Dr Freight / Cr AP` (`P2`)                                | `920000` / `null`, `48000` / `null` | Unreferenced source, same `Cr AP` direction -> grouped together        | `S8`: `["SP12","SP13"]`                 | **`null`**     | **`"new"`**  | `"not_applicable"`                                       | `"not_applicable"` |

## 4. Stage 2 (`changes`), Stage 3 (`questions`), and Stage 4 (`not_assessed`) exact outputs
### 4.1 Stage 2: `changes` (`abs(amount_change) >= 100000`)

Rows below threshold (`SP2 = -5411`, `SP3 = -19805`, `SP5 = -4638`, `SP7 = 20257`) are excluded. Notice each included `SP*` row carries the `stream` ID assigned in Stage 1:

| `source_pattern` | `stream` | `amount_change` (from input) | `coverage` | `covered_by` | `corroborate_with` | `note` |
|---|---|---|---|---|---|---|
| `SP1` | `"S1"` | `1652032` | `"partly_covered"` | `["AE1"]` | `null` | AE1 expects about 7% more merchandise orders at prices like those of FY24. Entries on SP1 rose from 560 to 601 and amount_change is 1652032 against 15732822 in FY24, but AE1 states only a rate and no pound amount. |
| `SP4` | `"S2"` | `387656` | `"partly_covered"` | `["K1"]` | The executed lift maintenance contract with Pennine Lift Maintenance Ltd and its FY25 invoice summary. | K1 states a lift maintenance contract expected to cost about 200,000 GBP in FY25, charged to Repairs and maintenance. SP4's amount_change is 387656, from 496880 in 64 entries to 884536 in 83 entries, which differs from 200,000 by the 100000 threshold or more. |
| `SP6` | `"S3"` | `1990569` | `"partly_covered"` | `["PS4", "SP1", "SP4"]` | `null` | PS4 has SYS_PAY settle due vouchers through CD-RUN, so SP6 follows the voucher rows. Both changed voucher rows, SP1 and SP4, are partly covered. |

### 4.2 Stage 3: `questions`

| # | Trigger rule | `about` | `topic` | `assertion` | `ask` | `question` | `corroborate_with` |
|---|---|---|---|---|---|---|---|
| 1 | Stage 2 uncovered/partly-covered (`SP1`) | `["SP1", "AE1"]` | `"reason_for_change"` | `null` | `"process_owner"` | What is behind the 1652032 rise in ACQ-MATCH postings to Inventory, from 15732822 in 560 entries in FY24 to 17384854 in 601 entries in FY25? | Purchases by vendor for FY24 and FY25, with vendor creation dates and supplier price agreements. |
| 2 | Stage 2 partly-covered (`SP4` beyond `K1`) | `["SP4", "K1"]` | `"reason_for_change"` | `null` | `"process_owner"` | Beyond the lift maintenance contract expected to cost about 200,000 GBP in K1, what is behind the 387656 rise in AP-NONPO postings to Repairs and maintenance, from 496880 in 64 entries in FY24 to 884536 in 83 entries in FY25? | Voucher activity by vendor behind AP-NONPO postings to Repairs and maintenance in FY24 and FY25, with each vendor's creation date. |
| 3 | Stage 1 `S1.users_fit == "unexpected_users"` (`U1`, `U3`) | `["U3", "U1", "PS3"]` | `"process_and_controls"` | `null` | `"process_owner"` | PS3 has SYS_MATCH record matched invoices through ACQ-MATCH, yet in FY25 T.BAKER posted 2044700 in 76 entries and K.NOVAK posted 125591 in 3 entries through ACQ-MATCH: how were those entries initiated, matched and approved? | Approval or walkthrough records for those ACQ-MATCH vouchers, together with their purchase orders, receiving reports and invoices. |
| 4 | Stage 1 automated user (`USR1`) bypassed on `S1` | `["PS3", "USR1"]` | `"process_and_controls"` | `null` | `"system_owner"` | USR1 describes SYS_MATCH as the automated match on ACQ-MATCH: why and during what period in FY25 did SYS_MATCH not record the invoices posted by T.BAKER and K.NOVAK? | The IT change and incident log for the SYS_MATCH purchasing and matching interface in FY25. |
| 5 | Control change `K2` against `CTL2` + `K.NOVAK`'s `U*` rows | `["K2", "CTL2", "U4", "U1"]` | `"process_and_controls"` | `null` | `"management"` | CTL2 separates vendor master maintenance from voucher entry, while K2 allows K.NOVAK to create vendors from 2025-02-17 and K.NOVAK posted 1073585 in 127 entries on AP-NONPO and 125591 in 3 entries on ACQ-MATCH in FY25: how are vendors created or changed by K.NOVAK independently reviewed? | The vendor master creation and modification log since 2025-02-17 with user IDs, K.NOVAK's access approval, and the record of independent supervisory review. |

### 4.3 Stage 4: `not_assessed`

1. The views hold no vendors and no source documents, so which vendors or invoices sit behind each row was not assessed.
2. Who approved an entry and when within the year a posting user posted in source_users are not in the views.
3. Whether the journal-entry population is complete and reconciles to the general ledger trial balance was not assessed.
4. Rows whose amount_change is below the 100000 GBP threshold were not evaluated for unexplained monetary changes.
5. Management's statements in K1 and K2 were taken as planning representations and were not corroborated.
