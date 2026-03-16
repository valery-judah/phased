# WS001. Number provenance and a one-phase system: Claude's suggestions of 2025-11-23

Suggestions from Claude, written on 2025-11-23 before `je-streams@1.0`: a one-phase system that describes what the views and some lines show, a schema of the population with lines beside the views, five kinds of number, and checks of where each number the helper writes comes from. The one-phase system was not built: [[docs/workstreams/ws001_transaction_streams|the transaction streams system]], `je-streams@1.0`, took its place. The schema with lines was built, as `je-population@1`, and is now at `je-population@5`. The cited value check was built, in the evaluators `streams@1` and `numbers@1`. The kinds of number are stated on the columns of every case, and no check compares them yet. Section 1 lists each suggestion and what became of it.

## 1. What became of each suggestion

| Suggestion | What became of it |
|---|---|
| A one-phase system that describes what the data shows (section 6) | Not built. Replaced by `je-streams@1.0`, since "describe what the data shows" has no answer to check ([[docs/workstreams/ws001_transaction_streams\|the transaction streams system]]). The rules of its prompt on gross activity, size words and conclusions went into `streams@1.0`, and are in `streams@3.3` and `understanding@3.2` |
| Lines beside the views, in a new schema with a kind for every column (section 2) | Built as [je-population@1](../../artifacts/registry/schemas/je-population/1.yaml), now [je-population@5](../../artifacts/registry/schemas/je-population/5.yaml). Every case of WS001 has `lines`; no system is sent them yet |
| Five kinds of number, each checked its own way (section 3) | The kinds are on the columns of the schema. No type `NumberKind` was built, and no check compares a number's kind: [streams.py](../../evaluation/evals/streams.py) says a count that equals an amount cell passes |
| The cited value check first (section 4) | Built for the cells a stream names in `je-streams` (`streams@1`, "numbers in the table"), and for the text of `je-understanding`'s answer (`numbers@1`, "cited values", in [rules.py](../../evaluation/evals/rules.py)). The text of `je-streams`' answer gets the input check |
| A rounding tolerance for amounts (section 3) | Dropped: numbers match exactly. `numbers@1`, "as written", also asks that a number be written as its cell writes it |
| Numbers written by code (section 4) | Not built. Suggested again for `je-understanding` in [[docs/workstreams/ws001_numbers_by_code_suggestion\|numbers written by code]] |
| `quantity`, a value code computes from cells (section 4) | Not built for any system |
| Scripted answers for the smoke check | Built for every system that runs, such as `scripted@2` for `je-streams@1.0` and `scripted@8` for `je-streams@3.4` |

## 2. The input, and the lines behind it

A case is one file, `bundle.json`, and its views are totals: they hold no invoice number, no purchase order number and no journal entry number. To get those, the helper has to drill down from a total to the journal-entry lines it was added up from. Each line holds the numbers of the records behind it. The levels of data, and the words for moving between them, are in [[docs/domain/domain-concepts|the domain concepts]].

One drill down, to the table `lines` of the general ledger, gives the invoice and purchase order numbers written on each line, and none of the invoices or purchase orders themselves. Reaching a subledger record by its number is agreeing to the subledger: it compares one record of the client's with another. Vouching goes from the recorded entry to the document that supports it, to test that the entry happened.

On 2025-11-23 the one-phase system was to take `population` only, and no `context`, since it wasn't clear yet what the auditor knows before opening the views. `je-understanding` has taken a context since version 1.0 ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]]).

## 3. Kinds of number

Every number the helper writes is one of five kinds, and the kind decides how the number may be checked:

| Kind | What it is | Examples | How it would be checked |
|---|---|---|---|
| `amount` | money, in a currency | 17,384,854 GBP; 59,250 GBP | equals a value of the input. The suggestion allowed half a unit of the precision shown (`17.4m` for 17,384,854); the checks built match exactly |
| `count` | a number of entries, lines or documents | 601 entries | equals a value of the input |
| `percent` | a share or a change, computed from two other numbers | 222.0%; 2.0% | passes only as a `quantity` that code computed (section 4); the model never computes it |
| `identifier` | a code or number that names one thing | source `ACQ-MATCH`, posting user `T.BAKER`, posting pattern `P1`, vendor `V-882`; invoice `INV-75329`, purchase order `PO-250021`, journal entry `JE-250122` | equals an identifier of the input, character for character; never rounded, never computed |
| `period` | a period or a date | FY25, Sep, 2025-09-11 | equals a period or date of the input |

The examples are from the simulated case `ap-fictitious-vendor-fy25@10` ([bundle.json](../../data/cases/ap-fictitious-vendor-fy25/10/bundle.json)), whose amounts are in GBP.

Why the kind is needed: a check that reads every number the same way, as the input check of `streams@1` does, would pass an amount of 864 GBP in this case, since `CD-RUN` posted 864 entries in FY25. It also skips digits inside a word, so it never reads an invented invoice number such as `INV-75330`. Once the helper reads lines, an invented invoice number is a likely failure, and only an exact match by the kind `identifier` catches it. This holds for the planned `vouching` system, whose existence check compares invoice numbers character by character ([[docs/workstreams/ws002_vouching_additions|vouching additions]]).

## 4. Where a number comes from (its provenance)

Each number the helper writes names one source:

| Source | What it names | Example |
|---|---|---|
| `cell` | a table, a row key and a column of the population | `sources / ACQ-MATCH / amount_fy25` = 17,384,854; `lines / L036 / po` = `PO-250021` |
| `quantity` | a value code computed from cells, with how it was computed | `Q1`: the change of the `T.BAKER` amount in `posting_users`, FY25 against FY24, in percent = 222.0% |

The three number checks, loosest first:

1. **The input check:** the number is somewhere in the input, of the same kind.
2. **The cited value check:** the number equals the value of the cell or source it names.
3. **Numbers written by code:** the model writes only the source (`Q1`, a cell, an invoice id), and code writes the number.

The suggestion was to start with the cited value check: the input check passes 222.0% on the wrong row, and numbers written by code change the format of the answer, so they can come later. Where each stands today is in section 1.

## 5. The names suggested, and the names used

| Thing | Suggested | Used |
|---|---|---|
| The idea | number provenance | the number checks of `AGENTS.md`: the input check, the cited value check, numbers written by code |
| One number the helper wrote, its kind, its source | `NumberUse`, `NumberKind`, `NumberSource` | none built |
| The check | `number_provenance` | the checks of `streams@1` and the evaluator `numbers@1` |
| The schema of the population | `je-population@1`, with `views` and `lines` | the same, now at `je-population@5` |
| The table of lines | `lines`, beside `views` | the same. Its column of the user account is `posting_user` since `je-population@3`; in `je-population@1` it was `preparer` |

## 6. The one-phase system that was sketched

The one-phase system was to have one phase, `assessment`, with the prompt `assessment@1.0`, receiving the whole `population` in `je-population@1`. It was never written to `registry/`. Its sketch is in this page as committed in `6267df8`.

What its prompt was to tell the model, so that its text doesn't mislead an auditor. The rules on lines, the second and the third, wait for a system that is sent the lines; the others went into `streams@1.0`:

- The amounts are gross activity, the sum of the absolute debit and credit postings: not balances, additions or net changes.
- `lines` holds only the lines its `selection` states, picked by a rule and not sampled, so they say nothing about the other lines.
- A blank invoice, purchase order or vendor field means the line holds no such number. It doesn't show that no invoice or purchase order exists.
- Every number names one cell of the population (section 4). No sum, difference, percent or ranking that the model works out.
- No size words: with no threshold given, no amount is called large, small or significant. Materiality is the auditor's.
- No conclusion about misstatement, controls or fraud: those conclusions are the auditor's.

## 7. An example on the lines of the simulated case

The lines of `ap-fictitious-vendor-fy25@10` are 600 lines of its 1,757 FY25 entries, picked by two rules: the entries of vendors created in FY25, and the vouchers without a purchase order, with their payments. Each holds the numbers of its journal entry, voucher, vendor, purchase order, receiving report, invoice and payment, where the transaction has them. No system is sent them yet. The example shows the checks a system that reads lines would need on identifiers.

One statement the helper could write, and the source of each number:

> On 2025-09-11, T.BAKER posted JE-251202 for 59,250 GBP through ACQ-MATCH, for invoice AT-33926 of vendor V-882. CD-RUN paid it on 2025-10-17, in JE-251387.

| Number as written | Kind | Source |
|---|---|---|
| 2025-09-11 | `period` | `lines / L401 / posting_date` |
| JE-251202 | `identifier` | `lines / L401 / je` |
| 59,250 | `amount` | `lines / L401 / amount` |
| AT-33926 | `identifier` | `lines / L401 / invoice` |
| V-882 | `identifier` | `lines / L401 / vendor` |
| 2025-10-17 | `period` | `lines / L463 / posting_date` |
| JE-251387 | `identifier` | `lines / L463 / je` |

Statements a check by kind and source fails:

| Statement | Why it fails |
|---|---|
| "Invoice INV-75329 has PO-250022." | `PO-250022` is no identifier of the input: the purchase order on `L036` is `PO-250021`. An identifier is matched character for character |
| "JE-251202 was for 59,250 GBP (L462)." | The value is right and its named source is wrong: `L462` holds 50,200. The input check passes it; the cited value check fails it |
| "JE-251202 is 2.0% of September." | A `percent` the model computed. It passes only if code computed it as a `quantity` and the statement names that quantity |
| "Vendor V-825 billed 17,915 GBP in January." | A sum of `L006` and `L037` that the model did itself, at the grain of one vendor, which no table has. It also misleads: `lines` holds only the vouchers of V-825 recorded without a purchase order, so V-825 may have more |

## 8. Open

- **Which lines a real export gives:** all lines, the lines over an amount, or a sample. The cases hold the lines that a stated rule picks (`lines.selection`): in the simulated case, the entries of vendors created in FY25 and the vouchers without a purchase order, with their payments. What a pwcHalo extract gives is not known.
- **Whether `quantity` is built,** or every system allows `cell` only and tells the model to write no percent. Every WS001 system allows `cell` only today. The suggestion was to keep it so first.
- **A check that compares a number's kind** is built nowhere (section 1).
