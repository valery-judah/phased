# WS001. Naming the systems and their unit: `je-streams`, `stream`, and `ap-details`

An auditor's review of the names of WS001, written on 2025-11-23: why the systems are named `je-` and not for the significant class of transactions, why their unit is called a stream, and why a later system of tests of details should be named for its account, such as `ap-details`. The first two are decided and in use: the systems `je-streams` and `je-understanding`, and the word stream in their prompts, schemas and checks. `ap-details` is a suggested name, and no such system is built. The words are those of [[docs/domain/domain-concepts|the domain concepts]].

## 1. Why the systems are named `je-`

Big 4 audit methodology has a short name of its own for a significant class of transactions. Deciding whether a class of transactions is significant takes materiality, risk assessment and professional judgment under ISA 315 (Revised 2019) ([[#^iaasb-2019-isa315|IAASB 2019]]).

Neither WS001 system makes that judgment. `je-streams` gets no threshold, and its prompt forbids calling any amount or stream significant, unusual or material. `je-understanding` gets a threshold in its context, `investigation_threshold`, which says which changes need an explanation, and its prompt says only whether a change is at or over it. A name taken from the significant class of transactions would claim a judgment the system never makes. The `je-` names say what the systems read: the journal-entry population (`je-population`). They keep the line between adding up the data and the auditor's judgment in plain sight.

## 2. What one stream stands for in audit practice

A stream of `je-streams` joins five attributes of the views: the journal source, the posting user (a person or a system account), the other-side account, the posting pattern (the accounts debited and credited) and the months it posts in.

Under ISA 315 (Revised 2019) ([[#^iaasb-2019-isa315|IAASB 2019]]) and PCAOB AS 2110 ([[#^pcaob-as2110|PCAOB 2010]]), the risks of material misstatement and the controls attach to the way a transaction is processed, and not only to the line of the statements or to the broad class of transactions. Within one class, such as acquisitions in Accounts payable, an EDI feed from suppliers (`EDI-INVOICE`) relies on controls over the application and the interface, a routine voucher journal (`ACQ-JOURNAL`) on a manual three-way match, and a manual entry at the period end (`MANUAL-JE`) skips the controls of the subledger and carries the risk of management override under ISA 240 ([[#^iaasb-2021-handbook|IAASB 2021]]). So a stream sits one level below a class of transactions in ISA 315: a set of postings that share a way of processing, a pair of accounts and a timing.

Since 2025-11-24 a stream is one kind of business activity, and it can hold several source patterns, the rows of the view `source_patterns`: a journal source with a posting pattern. In the simulated case `ap-fictitious-vendor-fy25@10`, the service invoices are one stream on four source patterns, `SP2` to `SP5`: one source, `AP-NONPO`, and four expense accounts ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]). In the three event cases, which have no view `source_patterns`, each stream is one source with one posting pattern. `je-streams` and `je-understanding` turn the meaning into different rules over the views ([[docs/domain/domain-concepts|the domain concepts]], "Streams").

## 3. Words auditors use in place of stream, and why stream is kept

Neither the ISAs nor the PCAOB standards define stream, though auditors say transaction stream when they scope an audit and analyse a general ledger. The words an auditor could use, against what a stream is:

| Word | Where auditors use it | How it fits a stream | For | Against |
|---|---|---|---|---|
| transaction stream, stream (kept) | Big 4 scoping and analysis of general ledger data; beside Arens's cycles | It is the unit: postings that share a source, a posting user, a pair of accounts and a timing | Says the streams were found from the ledger, and claims no walkthrough of the process; the prompts, schemas and checks already use it | Not a defined word of the ISAs |
| transaction flow, flow | ISA 315, the flow of transactions through the information system (initiated, recorded, processed, reported), and walkthroughs | Very close: each stream is one flow that reaches Accounts payable | The wording of ISA 315, which every senior auditor knows | A flow is traced from initiation to the statements; the views show only the posting end in the ledger, and nothing of purchasing or the warehouse |
| class of transactions | ISA 315 and chapter 18 of Arens et al. (acquisitions, cash disbursements, purchase returns) | Too wide: several streams sit in one class | The word of the standards | Puts `ACQ-JOURNAL`, `EDI-INVOICE` and `INS-VOUCHER` in one class, though their controls and risks differ |
| subclass of transactions | ISA 315's split of a class into routine, non-routine and estimates | Close in meaning | Ties to how auditors split risk inside a class | Awkward to say; a January reversal (`P4` in `ap-multi-stream-fy25@2`) is the second half of an accrual, and no subclass of its own |
| posting path | analysis of general ledger data | Since 2025-11-24 it is this project's word to an auditor for a source pattern: a source and the accounts it posts to | Stays with what the ledger shows | Narrower than a stream: one stream can take several paths, as the service invoices take four |
| account activity | ISA 520 analytical procedures, and headings of working papers | Good for the title of a report, too vague for one row | A heading an auditor expects in the file | Says nothing of which activity |
| posting pattern | pwcHalo's JE fingerprint | Too narrow | Says exactly which accounts are debited and credited | Taken by the view `posting_patterns`; two activities on one source and one posting pattern fall in one source pattern, as the scheme and the lift contract do in `SP4` of `ap-fictitious-vendor-fy25@10` ([[docs/workstreams/ws001_fictitious_vendor_scenario\|the fictitious vendor scenario]]) |

**Decision:** keep stream for the unit, the prompts, the schemas and the checks. Of the two strongest words, stream and flow, stream says less than the helper can show: these are the streams inferred from the ledger's views, and no ISA 315 walkthrough from initiation to the statements was done. If a working paper needs a heading for the audit file, it can be "Account activity disaggregation (transaction streams)", with the system named `je-streams` in its manifest.

## 4. Why a later system of tests of details should be `ap-details`, not `je-details`

`je-` fits `je-streams` and `je-understanding`, since they read any account's `je-population`. On a system of tests of details, `je-details` would mix up two procedures that different standards govern:

- **Journal entry testing (ISA 240):** a procedure for the risk of fraud through management override of controls, over the whole general ledger: entries posted at the top level, at weekends or holidays, by users who seldom post, in round amounts, or just below approval limits ([[#^iaasb-2021-handbook|IAASB 2021]]).
- **Tests of details of balances (ISA 330; Arens et al., chapter 18, objective 18-6 and Table 18-5):** a procedure for one account, built on that account's balance-related audit objectives ([[#^arens-2017|Arens et al. 2017]]; [[#^iaasb-2021-handbook|IAASB 2021]]). For Accounts payable the rules are those of payables: cutoff under FOB shipping point or FOB destination, the three-way match of purchase order, receiving report and vendor's invoice, `Notes payable` apart from trade `Accounts payable`, and `Accrued liabilities` apart from billed `Accounts payable` ([[docs/workstreams/ws001_audit_procedures|the WS001 audit procedures]]).

So such a system should be named for its account and its procedure, such as `ap-details` or `ap-cutoff-vouching`, just as [[docs/workstreams/ws002_vouching_additions|WS002]] tests additions to an intangible asset account and not journal entries in general. Which phase it serves depends on its lines: lines selected around the period end prepare the cutoff tests of Phase III, and lines selected by a rule over the year, as in the simulated case, prepare substantive tests of transactions, which Arens et al. place in Phase II ([[docs/domain/domain-concepts|the domain concepts]], "Phase and stage").

## 5. The names in use

| What | Name | Why |
|---|---|---|
| The ledger input and its schema | `population`, `je-population` (`@3` for `je-streams@3.4`, `@5` for `je-understanding@3.3`) | The client's ledger extract is information produced by the entity, the population under audit, and no audit evidence on its own under ISA 500 ([[docs/domain/domain-concepts\|the domain concepts]]) |
| The systems | `je-streams`, `je-understanding` | No claim of significance, and the same prefix as `je-population` |
| The unit, in the prompts, schemas and checks | stream, `streams` (`transaction-streams@4`, `understanding-update@4`) | Fits the grain without claiming a walkthrough under ISA 315 |
| Test sets and run manifests | `ap-streams`, `ap-understanding`, `ap-streams-*`, `ap-understanding-*` | They name the account under test, Accounts payable, and the system |
| A system of tests of details (not built) | `ap-details`, not `je-details` | Tests of details of one account under ISA 330, kept apart from journal entry testing under ISA 240 |

## References

- Arens, A. A., Elder, R. J., Beasley, M. S. and Hogan, C. E. (2017). Auditing and Assurance Services: An Integrated Approach, 16th edition. Pearson. ISBN 978-0-13-406736-0. ^arens-2017
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; ISA 330, The Auditor's Responses to Assessed Risks; and ISA 500, Audit Evidence. ^iaasb-2021-handbook
- PCAOB (2010). [AS 2110: Identifying and Assessing Risks of Material Misstatement](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2110). ^pcaob-as2110
