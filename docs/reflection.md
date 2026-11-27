# Reflection: why the product needs an evaluation subsystem



## The goal: a product that helps auditors

The goal is a product that auditors use in their work. [[docs/product/framing|The framing]] says what it is for: when an auditor reviews the journal entries posted to one account, the report helper directs their attention to the changes and patterns that need understanding, writes the questions that would close each open item, and keeps visible what it did not assess. 

Today the product is two systems, each an LLM pipeline declared in `artifacts/registry/systems/`: `je-streams` and `je-understanding`, both on Accounts payable cases. Each version of a system is a candidate: one way the product could work.

## To build it, we need to know how good it is

Building the product is a series of changes: a new rule in the prompt, another model, one phase split into stages. Each change raises the same question: is the product better or worse after it, and in which part of its answer?

The prompt and the code don't answer it. The answer of a system depends on the data of the case, which varies a great deal from one account to another ([[docs/product/framing|the framing]], "A bounded system"), and a model gives different answers to the same input: Sonnet 5.5 kept the rule `as written` in 2 runs of 3 on one case ([[docs/evaluation/evaluators/evaluators|evaluators]]). So the only way to know how the product behaves is to run it on cases and read what it did.

What "good" means comes from the framing, in three parts:

- **What it brings to the auditor's attention.** A miss is the costliest failure: a polished answer makes the auditor less likely to look at what it left out, which the framing calls attention shadowing. Too much is a failure too: a review burden.
- **What it says.** Every number matches its view; an observed pattern never becomes an explanation or an audit conclusion; "no issue found" never means "there is no issue".
- **What the auditor can do with it.** The auditor can check each statement against its view and act on each question.

The questions we need answered, as the owner of the product:

1. Does an answer do the task, in each of its parts: the streams, the changes, the questions and what was not assessed?
2. Where does it fail, how often, and is it the same failure each time?
3. Is a new version better than the one before it, on the same cases?
4. Can a cheaper or smaller model do the same work?
5. What does it miss?

Each of these is asked again after every change, so answering them once by hand isn't enough.

## So the evaluation subsystem is the next layer

The log sets out the work in four layers, each depending on the one before: the product; an evaluation framework that turns what's important for the product into what we check and how; the tools and agreements that do the checking; and the experiments that use them ([[docs/log|the log]], "Next step in four layers"). The evaluation subsystem is the second and third layers.

Its job, in the words of the framework: "Evaluation shows how the product actually behaves in defined situations, so teams can make better product decisions" ([the conceptual model](https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#purpose-and-scope)).

The steps it follows, with the part of this repository that does each:

```text
The framing: what the product must do and must never do
        ↓
The evaluation basis: each requirement, and what reads it    docs/evaluation/evaluators/evaluation-basis.md
        ↓
Cases: the situations to run the product on                  data/cases/, artifacts/registry/testsets/
        ↓
Runs: the product run on the cases, each with a record       execution/runner/, runs/
        ↓
Judgings: evaluators read each record                        evaluation/evals/judging.py
        ↓
Analysis: the results summed up, two versions compared       evaluation/evals/analysis.py
        ↓
Finding: what the results support, in words                 docs/findings/
        ↓
A decision about the product
```

The subsystem is kept apart from the product. The runner runs a system and judges nothing, and an evaluator reads records after the runs, so a new evaluator can judge old records ([[docs/evaluation/evaluators/evaluators|evaluators]], "Why we need evaluators"). It serves decisions about the product and doesn't make them: a finding says what the results support, and the owner of the product decides.

A finding doesn't always change the product. The fault can be in a case, an evaluator, a reference answer, or the tools that run and keep the records, and each is fixed in its own place ([the conceptual model](https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#three-feedback-routes), "Three feedback routes").

## Where we are

We are in discovery: we don't yet know what a right answer is in every part, or which version is better ([[docs/log|the log]], "second-step"). We work offline, on cases we wrote or simulated, and nothing reaches a live auditor. Of the uses of offline evaluation, we build for two:

- **Reading what the product does,** to find its failures and the assumptions it's missing.
- **Experiments that test a hypothesis:** the same cases run on a candidate and on the version before it, several times each, judged and compared.

Regression checks and evidence for a release belong to delivery, when auditors depend on the product, and come later.

Built by 2025-11-26: the runner and its experiments, deterministic evaluators and LLM judges, judging with one result file for each run, analysis with conditions written before the runs, and the first finding, Haiku 5.5 beside Sonnet 5.5 on `je-understanding` ([[docs/findings/ap-understanding-haiku-compare@1|the finding of ap-understanding-haiku-compare@1]]).

What it can't tell us yet:

- **How `je-understanding` does on other accounts.** Its experiments run on one case, `ap-fictitious-vendor-fy25@10`.
- **Whether an LLM judge agrees with a person.** The LLM judges are checked on planted faults only, so a PASS from one says little ([[docs/evaluation/evaluators/evaluators|evaluators]], "What we need from evaluators now").
- **Whether the references are right.** The golden answer was written from the prompt, and no person has reviewed it or the answer key.
- **What the product misses, beyond one case, and whether it helps an auditor.** Misses are read against that case's answer key, and usefulness to an auditor is read by nothing ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]], "What nothing reads").

## What follows for how we work

- **Start each piece of evaluation work from a question about the product.** An evaluator, a case or a tool is built when an experiment needs it, and an evaluator for a rule no answer has broken waits ([[docs/evaluation/evaluators/evaluators|evaluators]], "What we don't need yet").
- **Write the question and its conditions before the runs,** so a result can contradict what we expected ([[docs/protocols/analyse-an-experiment|analyse an experiment]]).
- **Say in each finding how far its results can be trusted,** with the status of each evaluator and reference it reads.
- **Bring auditors in.** Only auditors can say what an auditor should notice in a population and what they would not want missed, and their results on traces are what the evaluators are checked against.

## What we advocate

We advocate an evaluation subsystem built beside the product, because it makes experiments faster and more reliable (decided on 2025-11-27). It matters most in discovery, and for a team still learning to build AI products, and it serves the later phases too.

**Why experiments.** In discovery we don't yet know what a right answer is in every part, or which version is better ("Where we are"). So we learn by trying: each idea becomes a candidate, run on the same cases as the version before it, judged and compared. How fast a team learns depends on how many experiments it can run and how far it can trust each result. A team learning AI development is in the same place: it doesn't know yet what to try or how an AI system fails, and it learns from what its experiments show.

**Faster** ([[docs/log|the log]], "What isolating the system gives us"):

- To try an idea, we make a new version of one part, such as the prompt or the model config, and run the experiment again.
- A scripted model config answers with answers written in advance, so the runner, the evaluators and the analysis can be tried with no model call.
- A new evaluator judges the records we already have, with no new run.
- A mistake costs only a run: nothing reaches an auditor, and no record is overwritten.

**More reliable:**

- Only the new part changes, so when the answers differ, we know what changed.
- Each arm of an experiment runs several times, so a change can be told from chance.
- Each record names every part the run used by its ref and the digest of its file, so a result leads back to what produced it.
- The question and its conditions are written before the runs, so a result can contradict what we expected.

**In the later phases.** In delivery, the same cases, records and evaluators give regression checks, the comparison of a change with the version in use, and evidence for a release. In production, cases taken from real use go back into the experiments ([the introduction to the framework](https://valery.tech/ai-engineering/evaluation/framework-v1/introduction/#evaluation-in-discovery-and-delivery); [production learning](https://valery.tech/ai-engineering/evaluation/framework-v1/production-learning/#reuse-production-evidence-in-later-evaluations)).

The limit: the experiments run only on our cases, so they say nothing about how the product does with a live auditor.

## Demonstrating the project

As advocates of the approach ("What we advocate"), we show the project to others and demonstrate it, so they understand the approach and see why it's needed. The main audience is AI engineers and product managers who have taken an AI system past its first demo and got stuck: a fail stops saying what's wrong, and after a change to the prompt they can't tell whether it helped ([[docs/log|the log]], "Where comparing whole answers gets stuck"). They already know their way of working falls short, and look for another. The report helper for auditors is the example the approach is shown on. The demonstration gives them three things (decided on 2025-11-26):

1. **How it's built, and why.** How we build the product and its evaluation subsystem, step by step, the problems we met on the way, and why we answered each the way we did, with the evidence and the sources behind it.
2. **A way to try it by hand.** It starts where most teams start: one golden answer, each answer compared with it as a whole, one run of each case. They get stuck the same way, and then try the approach: run the product on a case, judge the run, change one thing, such as a rule of the prompt, a case or the model, and compare the runs before and after the change, to see what the evaluation tells them about it. The scripted runs need no model and no key (the run manifest `ap-streams-scripted@4`, the experiment `ap-understanding-scripted-compare@1`), so the part they try by hand can start with them.
3. **What it gives a team that builds AI systems.** The problems it solves for such a team and its benefits, first of all faster and more reliable experiments ("What we advocate"), shown on examples from the cases and the findings, together with what it can't tell us yet ("Where we are").

Talking about an approach is not enough. From our experience, when we only talk about an approach, people listen and go on working without it. Someone who hasn't got stuck yet won't take up the approach from a description either, so the part they try by hand begins with getting stuck. So we demonstrate it: we show the approach working on a product, let the audience use it by hand, and say what it gives their team.

None of the three is written yet. The commands exist in [AGENTS.md](../AGENTS.md) and [the runbook](runbooks/runbook.md), but no page takes the audience through trying the product and the evaluation, and no page says what the approach gives a team that builds AI systems. The start of the second needs a comparison of whole answers that the audience can run, and none is built: `evaluation/evals/golden.py` compares an answer with the golden answer stage by stage.

For the first, we make a map for the reader. The repository holds many folders, versions and pages, and a reader who starts from the folder list can't tell what to read first, or why any part exists. The map is a short list of focused topics, such as the goal of the product, why it needs an evaluation subsystem, what isolating the system gives us, and working with an auditor. For each topic it gives:

- **The motivation:** the problem the topic answers, in the product's terms.
- **The justification:** why we answered it the way we did, with the evidence and the sources behind it.
- **What to read:** the pages and files of the topic, in the order to read them.

This page already does that for one topic: it goes from the goal of the product to the evaluation subsystem and links to the pages that describe each part. [[docs/README|The docs index]] lists the current documents; the map orders them by topic and says why each one is there.

## To do: other problems to show

Comparing whole answers with one golden answer is one problem the audience can get stuck on. The evaluation framework names others. These are the main ones; for each, decide whether the demonstration shows it, and whether the audience can meet it by hand. We work offline, so the problems of production can only be described or simulated here.

Before release:

- [ ] **Looking only at the final answer hides where it failed.** A failure early in the work, such as a wrong stream, shows only through its later effects ([failure understanding](https://valery.tech/ai-engineering/evaluation/framework-v1/20-error-analysis/#purpose)).
- [ ] **One run can't tell a change from chance.** A live model varies between repeats, so a difference between two versions counts only when it's larger than the spread within each ([repeat and spread](https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/)).
- [ ] **Nobody knows how often an LLM judge is wrong** until it's checked against judgments people made, on boundary cases as well as clear ones ([validate evaluators](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#validate-evaluators)).
- [ ] **Missing evidence is counted as a pass.** A criterion may not apply, or the trace may not hold enough to judge it, and both differ from a pass ([check whether a judgment is possible](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#check-whether-a-judgment-is-possible-before-judging-correctness)).
- [ ] **A small set of cases, tuned on again and again.** It covers only the situations chosen, tuning can fit the product to those cases, and its rates say nothing of how often a failure happens in use ([limits of coverage](https://valery.tech/ai-engineering/evaluation/framework-v1/coverage-and-case-design/#limits); [cases and production samples](https://valery.tech/ai-engineering/evaluation/framework-v1/coverage-and-case-design/#keep-cases-and-production-samples-separate)).
- [ ] **A fail doesn't say what must change, or why.** The fault can be in the product, a case, an evaluator or a reference, and a finding shows where the behavior failed, not its cause ([route findings](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#route-findings-by-what-must-change); [a finding does not establish a cause](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#a-finding-does-not-establish-a-cause)).
- [ ] **The evaluation itself goes wrong.** Cases fall out of date, labels follow an old criterion, results from versions that can't be compared are compared, and a review too slow or costly to repeat stops being done ([reliability of the subsystem](https://valery.tech/ai-engineering/evaluation/framework-v1/evaluation-subsystem/#reliability-of-the-subsystem)).

In production:

- [ ] **Behavior changes after release,** because the users, the data, a model, a prompt or an evaluator changed, and a metric that moved doesn't say which ([detect change](https://valery.tech/ai-engineering/evaluation/framework-v1/production-learning/#detect-change-without-calling-every-change-drift)).
- [ ] **Good behavior doesn't show that the product helps.** Whether it behaves as promised, whether users can complete the work, whether they keep using it, whether their situation changes and whether the wider result follows are five questions, and one score hides them ([five questions](https://valery.tech/ai-engineering/evaluation/framework-v1/production-learning/#keep-five-questions-separate)).
- [ ] **Production evidence misleads** when the capture is incomplete, the users seen are not typical, or users avoid the situations where the product fails ([production evaluation is not enough](https://valery.tech/ai-engineering/evaluation/framework-v1/production-learning/#production-evaluation-is-not-enough-by-itself)).
