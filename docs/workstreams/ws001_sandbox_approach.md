# WS001. An agent in a sandbox over the journal-entry lines: analysis of the approach

An analysis, written on 2025-11-23. Nothing here is built, and the experiment it proposes (section 6) hasn't run. The approach: a coding agent (a model that writes and runs code in a loop) works beside the auditor in a sandbox (an isolated environment). The agent has read access to the engagement's data. It writes queries and scripts, creates temporary tables and combines them. This page compares that with `je-streams@3.4` (one model call, no tools, five views) and with [[docs/workstreams/ws001_prompt_splitting|splitting the prompt]]. The idea of starting open and fixing only what repeats comes from the note `sandbox_first_capability_discovery_llm_agents.md`, kept outside this repository.

## 1. Position

- What is hard for `je-streams` comes from its input. With the entry lines in a table, the table of streams is a query with an exact answer. The lines bring this gain, with or without an agent.
- The agent adds three things beyond fixed code: it adapts to an extract it hasn't seen, it answers the auditor's next question, and its record of queries shows us which analyses to build as fixed tools.
- It puts four things at risk: getting the same answer twice, query mistakes nobody notices, client data at the level of rows sent to a model, and the firm's approval of the tool.
- Recommendation: code builds the table of streams and checks the control totals, the model writes the inquiries, and the agent is free for follow-up questions, each result kept with its query. Before fixing any of this, run the open version once and read what the agent does (section 6).

## 2. Why the entry lines change the problem

Each of the five views is the population grouped by one column. Linking the views means recovering how the columns combine from totals that were added up separately. More than one combination can fit the same totals, so the model infers, and `inference_notes` exists to state what it assumed. This job takes most of the output tokens ([[docs/workstreams/ws001_prompt_refactor|the prompt refactor]], section 6.8).

With the lines in a table, the same job is one query. A sketch:

```sql
SELECT source, posting_user, other_side_account, posting_pattern, period,
       count(DISTINCT entry) AS entries, sum(abs(amount)) AS amount, list(DISTINCT month) AS months
FROM lines
GROUP BY source, posting_user, other_side_account, posting_pattern, period
```

`direction` comes from the posting pattern and `status` from comparing the two periods. Nothing is assumed, so `inference_notes` has nothing to state. One rule still has to be chosen: which other-side account an entry gets when it has several other-side lines. The views already apply some rule for this upstream, and we don't know which.

Fixed code already does part of this for the simulated case `ap-fictitious-vendor-fy25@10`. When the case is built, code groups all its entries into two views by two attributes, `source_patterns` and `source_users`, with each row's months and `amount_change` ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]). The model of `je-understanding` reads those views, and the bundle's `lines` hold only a selection: 600 lines of the 1,757 FY25 entries.

Does the auditor have the lines? ISA 240 requires the auditor to test journal entries ([[#^iaasb-2021-handbook|IAASB 2021]]). In common practice the team obtains the whole journal-entry extract for the period for that test, and reconciles it to the trial balance first. The requirement behind the reconciliation is ISA 500 paragraph 9: when using information produced by the entity, the auditor evaluates whether it is reliable enough, including its accuracy and completeness. The pwcHalo views are built from that extract. Whether the helper may read the lines is the first question of section 5.5 of the prompt refactor, and the first thing to ask.

## 3. What the auditor gains

| Gain | Why |
|---|---|
| An exact table of streams | Months, entry counts and amounts come from a query. No inference and no assumption |
| Numbers that can be reperformed | Each number is a saved query and its result on a named extract. ISA 230 paragraph 8 requires documentation that lets an experienced auditor with no connection to the audit understand the procedures performed and their results ([[#^iaasb-2021-handbook\|IAASB 2021]]). A saved query serves that better than a model's sentence. Auditors already review scripts written by data specialists (common practice), so the review step exists |
| Control totals as queries | The extract against the trial balance, and the streams against the account's total activity. The statement of what was covered, what wasn't supplied and what wasn't assessed is computed |
| Follow-up questions | The work goes back and forth: the client answers an inquiry, and the auditor checks the answer against the data. If the client says a stopped stream now posts through another source, the agent can list the current-period entries with that other-side account by source. `je-streams` returns one table and stops |
| Columns the five views lack | A flag for manual or system entries, the posting date beside the document date, descriptions, vendors, posting users by source. These close limits recorded in the prompt refactor: a manual source with one unchanged stream, cutoff questions with no dates, and whether a January reversal matches a December accrual entry by entry |
| Scale | A view keeps 12 rows and adds the rest into "other". Fifty thousand lines don't fit a prompt and do fit a table |
| Selection for journal entry testing | The characteristics of entries that the application material of ISA 240 lists, such as entries at the period end or by users who seldom post, are filters over the lines. This reaches into Phase III ([[docs/workstreams/ws001_stream_to_details_pipeline\|streams to details]]) |
| For us: what to build | The record of an agent's queries shows which analyses repeat. Those become fixed tools and phases. It also measures what a model can do with access to the data, which a prompt with no tools can't show |

ISA 315 (Revised 2019) calls this kind of work "automated tools and techniques" ([[#^iaasb-2019-isa315|IAASB 2019]]). What is new is that the agent writes the technique during the engagement.

## 4. What can go wrong

| Risk | What happens | What limits it |
|---|---|---|
| A different answer each run | The agent may group by other columns, pick another rule for the other-side account, or take the month from another date. How a stream is defined is part of the method: it has to be the same for both periods and for next year | The table of streams comes from one saved, versioned query. The agent doesn't redefine it |
| Query mistakes nobody notices | A join repeats rows, a filter drops empty values, signed amounts are added where absolute ones were meant. A wrong number that looks exact is harder to notice than an unsure sentence | Code outside the agent checks every result table against the control totals. The query is shown beside its result |
| Something found because enough was searched | With enough cuts, something always looks odd, and no threshold is given. The more the agent chooses what to look at, the more it steers the auditor's attention | The agent states what it queried and what it left out. It reports observations and questions, never conclusions, and never reports not finding something as its absence |
| Client data sent to the model | Query results hold vendor names, user ids and descriptions. The views held none | No network in the sandbox. Totals returned by default, rows on request. Firm policy and the engagement terms decide; to check |
| The firm's approval of the tool | ISQM 1 paragraph 32(f) requires a firm to obtain or develop, implement, maintain and use appropriate technological resources ([[#^icaew-isqm1-resources\|ICAEW]]). My reading: a tool that writes a new procedure on each run is harder to approve than a fixed one | Fixed queries for the core, and a bounded free part |
| Harder evaluation and higher cost | Many turns per case, a record of queries to keep, and repeated runs to trust a result. The runner has no model call with tools and no sandbox | The final answer can keep the format of `transaction-streams@4`, so the evaluator `streams@1` still checks it |
| Smaller models may do worse | The source note reports that weaker models sometimes did worse with a sandbox than without ([[#^cheng-2025\|Cheng et al. 2025]]); not checked here | Measure each model before choosing one |

## 5. Three ways to fix the same problem

| | Split the prompt | Fixed code builds the table | Agent in a sandbox |
|---|---|---|---|
| Needs the entry lines | No | Yes | Yes. With the views only, it can compute and still has to infer |
| Table of streams | Inferred | Exact | Exact when the query is right |
| Same answer every run | No | Yes | Only if the query is fixed |
| An extract or account not seen before | New prompt rules | New code | Adapts; how well is to be measured |
| Follow-up questions | No | No | Yes |
| Cost per case | Two or more calls | Close to none for the table | Many turns |
| What goes in the audit file | The model's text | Code and result | Query and result, different in each run |

The first two columns are [[docs/workstreams/ws001_prompt_splitting|splitting the prompt]] and section 4 of the prompt refactor. They combine: code builds the table, and what is left for the model may fit in one prompt, as it does for `je-understanding` (section 2).

## 6. Proposal

Recommended shape (my recommendation, untested):

1. **Code:** load the extract, check the control totals, build the table of streams with one versioned query.
2. **Model, no tools:** write the inquiries from the table of streams, as Stage 2, `questions`, of `streams@3.3` does.
3. **Agent in a sandbox:** follow-up questions from the auditor, and checks behind an inquiry. Read access to the extract, writes only to temporary tables, every result kept with its query.

Before fixing that shape, one open experiment:

- **Data.** [[data/external/vynfi-group-audit-3yr-medium/README|vynfi-group-audit-3yr-medium]] is a synthetic ledger with entry lines. Code would have to build the five views from it in `je-population` before one account can go to both systems. [case_from_events.py](../../evaluation/forward/case_from_events.py) builds every entry of the three Accounts payable event cases and writes only some of them into `lines`; it could write all.
- **Two systems.** `je-streams@3.4` on the views, and an agent with the lines, the goal and the format of the answer, with no method prescribed. The reference is the table of streams from our own query.
- **Measured.** The result against the reference, over three to five repeats; time and tokens; which queries the agent wrote; what it reported that the views can't show.
- **Decided from it.** Which queries to fix as code, and whether the follow-up part gives auditors something they want.
- **To build first.** A kind of model config in the runner that allows tools inside a container or an empty folder holding a database file, and a record that keeps the queries. Not started: the runner's Claude Code call allows no tools ([model.py](../../execution/runner/src/runner/model.py)).

## 7. To check with auditors

- May a tool read the journal-entry lines, and where: inside pwcHalo only, or on an export?
- Who runs ad hoc queries today, the audit team or data specialists, and how is such an analysis documented and reviewed?
- What are the rules for sending client data at the level of rows to a model?
- Are follow-up questions against the data a need at this step, or do they belong to journal entry testing later?
- How does pwcHalo assign the other-side account of an entry with several other-side lines?

## References

- Cheng, Huang, Gu, Song, Chen, Dong, Zhao, Wen and Wei (2025). [Computer Environments Elicit General Agentic Intelligence in LLMs](https://arxiv.org/abs/2601.16206v3). arXiv:2601.16206v3. ^cheng-2025
- IAASB (2019). [ISA 315 (Revised 2019), Identifying and Assessing the Risks of Material Misstatement](https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement). ^iaasb-2019-isa315
- IAASB (2021). [2021 Handbook of International Quality Control, Auditing, Review, Other Assurance, and Related Services Pronouncements](https://www.iaasb.org/publications/2021-handbook-international-quality-control-auditing-review-other-assurance-and-related-services). Holds ISA 230, Audit Documentation; ISA 240, The Auditor's Responsibilities Relating to Fraud in an Audit of Financial Statements; and ISA 500, Audit Evidence. ^iaasb-2021-handbook
- ICAEW (undated). [ISQM 1: Use of resources obtained from service providers](https://www.icaew.com/technical/audit-and-assurance/audit/quality-management-in-audit-firms/isqm-1-use-of-resources-obtained-from-service-providers). Quotes paragraph 32(f) of ISQM 1. ^icaew-isqm1-resources
