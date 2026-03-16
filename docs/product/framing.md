# Report helper: product framing

> The product helps the auditor review a population: it directs attention to matters that may be relevant, develops follow-up, and documents a preliminary understanding, while keeping visible what was and was not assessed.

This page holds for the two systems of WS001, `je-streams` and `je-understanding`. The words are those of [[docs/domain/domain-concepts|the domain concepts]]. [[docs/evaluation/evaluators/evaluation-basis|The evaluation basis]] restates the requirements of this page for `je-understanding`, and names the evaluator that reads each.

Both systems write an answer in JSON: `je-streams` its streams and its questions, and `je-understanding` its streams, its changes, its questions and what it did not assess. The answer is one artifact of the auditor's process, so the framing starts from the helper's place in that process.

Words used below: a **stream** is one kind of business activity that posts to the account, such as service invoices entered without a purchase order, or the weekly payment run; a **significant class of transactions** is a class such as purchases or payroll that the auditor judges significant, so the helper names streams and leaves significance to the auditor; a **ROMM** is a risk of material misstatement; a **JE** is a journal entry; the **population** is the journal entries posted to the account in the periods compared; a **view** is a table of totals over the population; a **posting user** is the user account an entry was posted under. **pwcHalo** is the analytics platform that gives the auditor views of that population. The domain itself, with its words and what the views can and cannot show, is in [[docs/domain/domain|the domain]].

## Where it sits in the audit

An audit runs from the financial statements down to the auditor's conclusion:

```text
Financial statement
  → Account or disclosure → Assertion → Significant account or significant class of transactions
  → ROMM → Control → Audit procedure → Audit evidence
  → Finding or unresolved issue → Further audit procedure
  → Auditor conclusion
```

The report helper works in the middle of that chain. It reads the views of a journal-entry population, finds changes and unexpected relationships, and raises questions for the auditor. It feeds the audit procedures and the follow-up; the conclusion at the end stays the auditor's. In a textbook's terms it does a preliminary analytical procedure at planning, which directs attention and gives no assurance ([[docs/product/assurance-framing|the assurance framing]]).

## Who uses it, and when

An auditor reviewing a selected account in pwcHalo, as part of planning, risk assessment, or updating their understanding of the process. pwcHalo gives several views of the population: the account's activity in total, and by journal source, posting user, other-side account, month and posting pattern. The auditor has to read them together and decide what is expected, what has changed, what is still unexplained, and what needs follow-up. They use that understanding for risk assessment, walkthroughs, control work and JE testing.

## The auditor's job

When I update my understanding of the transactions that post to an account, help me see whether this period's journal-entry activity fits my understanding of the process, find the changes and patterns I need to understand better, and organize them into an update of my understanding that I can review and use to plan follow-up work.

Underneath it:

- Understand this period's activity and how it differs from the prior period.
- Find changes in sources, posting users, other-side accounts, timing or posting patterns that may affect a stream.
- Connect observations across views, such as a new source that appears together with a new other-side account and period-end activity.
- Tell expected activity from activity that needs more understanding.
- Tell what the data shows from what might explain it.
- Name the inquiry, the supporting information or the further analysis that would close an open item.
- Produce documentation the auditor can check, edit and use in their own work.

## Its role: directing the auditor's attention

> The report helper acts as a preliminary analytical reviewer of the population it is given. It helps the auditor identify, prioritize and investigate the changes, patterns and exceptions relevant to the audit objective. It should raise the chance that relevant matters get attention, while keeping visible the scope, the coverage, the limits and the unresolved areas of its review.

It sits early in the part of the chain that ends in the auditor's judgment:

```text
Population
   ↓
Preliminary review (the report helper)
   ↓
Candidate items and patterns that need attention
   ↓
Prioritized review by the auditor
   ↓
Investigation, sampling, other procedures
   ↓
Auditor judgment
```

So part of its job is to make sure the auditor's attention goes to the right places: a problem of allocating attention. Both systems behave this way for streams, and conclude nothing: neither that a ROMM exists nor that a class of transactions changed. `je-streams` names each stream and says whether it is unchanged, changed, started or stopped; `je-understanding` sets each stream against last year's understanding, lists the changes at or over the threshold with what in the context covers them, and writes questions for the client ([[docs/domain/domain-concepts|the domain concepts]], "Streams" and "What the helper writes: the answer").

## Two ways to fail

```text
A relevant matter exists     →  it is surfaced      =  useful detection
A relevant matter exists     →  it is not surfaced  =  omission (false negative)
Nothing meaningful exists    →  something surfaced  =  review burden (false positive)
```

A miss deserves more concern here than in an ordinary recommendation system. A polished answer can give the impression that the population has been examined well enough, so what it left out is less likely to be looked at.

## Attention shadowing

Our name for it, until the auditors give theirs:

> By presenting a coherent set of findings, the report helper can reduce attention to the parts of the population it failed to identify or analyze.

The dangerous state:

```text
The report helper found:   A  B  C
The auditor reads:         "These are the important things."
The population holds:      A  B  C  D  E
                                     ↑
                           missed, and now less likely to be noticed
```

It is related to automation bias, but more precise for this product: the findings it surfaces can hide the search space it did not surface. So the helper takes on a responsibility:

> Direct the auditor's attention toward relevant observations while making the limits of its coverage visible, so that the surfaced findings are not read as evidence that no other relevant matter exists.

And, stated apart, what it must avoid:

> It should not lead the auditor to treat the surfaced findings as all the relevant matters there are, unless the system can support that claim of coverage.

## Five behaviors that follow from the role

| | Behavior | What it means |
|---|---|---|
| 1 | High recall for what matters | For the categories it claims to inspect, missing a new source or an unexplained other-side account that an auditor would follow up is a serious failure |
| 2 | Prioritize, don't filter | Every candidate observation is assessed for relevance; the high-priority ones lead, and the lower-priority ones stay there to inspect, instead of being dropped silently below a model's threshold |
| 3 | Coverage is visible | It says what it reviewed and what was not available or not assessed (below) |
| 4 | Uncertainty and open items stay visible | An unexplained item does not disappear because the model could not tell a good story about it |
| 5 | No negative conclusion from a missing finding | "The report helper did not identify an issue" never becomes "there is no issue". This could be a hard rule on the product's language |

For `je-understanding`, [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]] maps each behavior to the rule of the prompt that states it and the evaluator that reads it. Behavior 5 is a rule of its prompt ("say or imply that nothing else needs attention" is among what it must not do), and behavior 3 is its Stage 4, `not_assessed`.

Behavior 2 and `je-understanding` disagree. Its prompt lists the changes at or over the threshold and no other row, so a change under the threshold is left out of the answer. Either behavior 2 doesn't hold for that system, or its answer needs a place for the rows under the threshold; the owner of the product decides which ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], "What nothing reads").

Coverage, eventually in the auditor's terms, might read:

```text
Reviewed:
- source activity, this period and the prior one
- changes in posting users
- other-side accounts
- monthly trends
- posting patterns

Not available, or not assessed:
- support at the level of single transactions
- approver roles
- whether the source data is complete
```

## What the auditor gets, part by part

The one phase of `je-understanding` does its work in four stages of one prompt, each writing one part of the answer ([[docs/domain/domain-concepts|the domain concepts]], "What the helper writes: the answer" and "Phase and stage"):

| Part of the answer | What it holds | Value to the auditor |
|---|---|---|
| `streams` | each stream that posts to the account, with its prior stream, its source patterns and its fit: whether its accounts and posting users are the ones last year's understanding names | One account of many views, set against what the auditor knew at planning |
| `changes` | each source pattern whose change in amount is at or over the threshold, with what in the context covers it | What changed, with numbers that can be checked against the view, and which changes the context already explains |
| `questions` | an inquiry for the client about each change that isn't covered, each fit that breaks, and each known event that changes a control or an access, with the role to ask and the record that would corroborate the answer | Open items become concrete next steps |
| `not_assessed` | what it could not assess from what it was given: at least what the views don't hold, and whether the population is complete | The surfaced findings don't hide what was never looked at |

`je-streams` writes `streams` and `questions`. Both connect observations only where the prompt names the link, such as a row of payments that follows the voucher rows it pays, and neither writes a draft in prose for the auditor to edit.

## The boundary

- **No audit conclusions.** It never concludes that a ROMM, a new or changed significant class of transactions, a segregation-of-duties issue, a control deficiency or an accounting error exists. It can say a matter deserves consideration.
- **No assurance about the population.** It does not establish that the data is complete, accurate or reliable. It reports what it was given, and any defects it can see.
- **No negative assurance.** "No issue found" never means "there is no issue".
- **No new evidence.** It does not carry out the follow-ups it proposes, and never reports their expected result as observed.

For `je-understanding`, the prompt's list of what it must not do states the boundary, and [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], "What it may say", says which evaluator reads each part.

## The difficulty, as a hypothesis

Auditors can get the views from pwcHalo, but turning separate views into one understanding of the account's streams still takes much interpretation and documentation: deciding which changes matter, relating findings across views, avoiding unsupported conclusions, keeping track of what is unresolved, and deciding what to investigate next. The opportunity is to cut the work from analyzer output to a preliminary understanding, while the auditor stays responsible for the judgment.

Not yet checked: where the auditor's effort actually goes today. It may be finding observations, checking numbers, connecting views, deciding significance, writing follow-ups, documenting, reviewing someone else's work, or a mix.

## Opportunities, before any solution

- Find the changes in the population that matter most for understanding the account's streams.
- Tell a meaningful change from noise or an expected pattern of the process.
- Connect related observations across pwcHalo's views.
- Make every important number easy to check against its view.
- Keep apart what is known, what is inferred and what is unresolved.
- Turn unresolved observations into precise follow-up questions or targeted further analysis.
- Remove duplicate observations and duplicate follow-ups.
- Help a reviewer see why an observation was surfaced and what supports it.
- Learn which observations auditors add, remove, downgrade or rewrite.

None of these commits to one model call or several, to one model or several, or even to a generated prose report. `je-streams` and `je-understanding` have one phase each.

## A bounded system

The request hardly varies: the auditor picks one of a few predefined tasks, such as naming the streams that post to an account (`je-streams`) or updating the understanding of them (`je-understanding`). The data varies a great deal: the accounting data, and the relationships inside it, make the large space of situations. So most of the difficulty is in the state of the data, not in the request, and test data is organized by data situation, not by prompt ([[docs/evaluation/test-data|the test data]]).

## The behavior to claim, and how to evaluate it

Provisional claims, each bounded by the auditor, the situation and the input supplied:

| | Claim | What it says |
|---|---|---|
| B1 | Observation coverage | It finds the observations an auditor considers relevant to understanding the account's streams |
| B2 | Factual accuracy | Quantities, comparisons, classifications, account relationships and periods match the supplied data |
| B3 | Evidential discipline | An observed pattern never becomes an unsupported explanation or audit conclusion |
| B4 | Integrated reasoning | Related activity in different views is connected, where that is supported and useful |
| B5 | Follow-up quality | Each material or unexpected open item gets a specific next question or investigation |
| B6 | Reviewability | The auditor can see what was observed, what supports it, what is uncertain and what needs more work |

For `je-understanding` the claims are restated in [[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]. Code can check parts of B2, B3 and B6 on every run. B1 and B4 are about whether an answer got this case right, and only evaluation can say.

The role changes what is evaluated. The question is no longer only "did it write the right report?" but how it detects: what it surfaces, what it misses and what it leaves visible. A case built for that is not "input -> expected report"; it is an audit situation, the population and context supplied, what an auditor should notice, what must not be concluded, what stays unresolved and what follow-up fits. It holds a known mix ([[docs/evaluation/test-data|the test data]], "The detection mix"). The simulated case of WS001 holds part of such a mix in its answer key: its streams, what explains each change, the questions that fit and what must not be said ([[docs/workstreams/ws001_phase_one_proposal|the Phase I proposal]], "The answer key of a Phase I case"). The mix might look like this:

```text
The case's population holds:
- 7 observations relevant to the auditor
- 12 changes that look plausible but do not matter
- 3 deliberately ambiguous items

Evaluate:
- relevant observations surfaced
- relevant observations missed
- irrelevant observations surfaced
- the order of priority
- unsupported conclusions
- whether the ambiguity is visible
- whether the limits of coverage are visible
```

That gives measures like precision and recall, but those words are ours, not the auditors'.

An auditor's own work product on a case would be one acceptable answer, and no ground truth. It would be useful as a picture of what a good answer can look like, as a source of the auditor's words and reasoning, as a source of behavior to require, and, where auditors agree on a single observation, as a test of that one point. Several equally good answers can say the same thing in different words, so evaluation is never "how similar is the text to the example".

## Still to learn, with auditors

- Where their effort goes today, and so which part of the job is worth helping with first.
- Their words for what the helper does, for the population and for sampling.
- Which observations they add, remove, downgrade or rewrite in a draft: the feedback that would tell us what the helper misses.
- Whether a generated prose report is the right form at all.
- What a useful detection, an omission and a review burden mean to them. Questions to ask:
  - What should an experienced auditor notice in this population?
  - Which of these would you expect to investigate?
  - Which could reasonably be left out of the helper's answer?
  - What would be concerning if the report helper failed to bring it to your attention?
  - If the report helper showed you this list, what might it make you overlook?

## Open

- Prioritization (behavior 2): no system ranks observations, and `je-understanding` drops every change under the threshold, against behavior 2. Whether the behavior or the system changes is the owner's decision ("Five behaviors that follow from the role", above).
- Evaluating detection needs to know what a case's population holds. For a case built on purpose, the planted mix says it; for real data, someone has to decide it, and how to do that for an answer that differs on every run is still open.

## Where it came from

The owner's notes on assurance work and on analytical review: the chain of audit concepts, the auditor and the job, the boundary, the opportunities and the behavior claims, the role and attention shadowing, and a bounded system with high data variability.
