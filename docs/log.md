# Log
## 2025-11-25: One golden truth for the whole answer

When a team starts to design and evaluate an AI system, it usually writes a golden truth: the whole answer a case should get, written once by someone who knows the task ([[#golden-truth|what a golden truth is]]). It writes one for each case, or a small set for the whole system, and compares each answer of the system with it as a whole: by an exact match, by a similarity score, or by asking a model whether the two agree.

That works for the first few cases. After that, a fail doesn't tell the team what's wrong, for three reasons: one verdict covers the whole answer, the golden truth holds one right answer where the task allows several, and it holds the values without the rules behind them. And with one run of one case, the team can't tell whether a change to the prompt helped ([[#Symptoms of comparing whole answers|the symptoms]]).

We started the same way. Our system, `je-understanding`, reads the journal entries posted to one account against what the auditor knew at planning, and writes the streams of transactions, the changes from the prior year, the questions for the client, and what it can't assess. We wrote one golden truth, for one simulated case: a company that pays a fictitious vendor.

## Unknown Unknowns

Besides the symptoms listed above, we have a problem in how we work, and it's an unknown unknown: we don't know what we could improve in our development approach and method, or how. We work ad hoc, and we can't tell it apart from other ways of working, because we don't know what the other ways are. So we can't say whether working ad hoc comes with building AI systems, or whether there are more effective ways to build them. This is unconscious incompetence: we don't yet know what we're doing wrong, or what better looks like.

Possible way forward: step back and see clearly where we are. Group the symptoms, choose the problems they point to, find out what we can do and what we need, and set goals. That uncovers our blind spots and shows our hidden baseline, the real starting point ([[#application-uncover|uncover]]).
## Next step in four layers

We'll work in four layers, from the top down. Each layer depends on the one before it.

1. **The product.** Settle the framing and the vision of the product: what's important for us and what isn't ([[docs/product/framing|the product framing]]).
2. **The evaluation framework.** Choose a framework that turns what's important for the product into what we check and how, for example [this evaluation framework](https://valery.tech/ai-engineering/evaluation/framework-v1/).
3. **Tools and agreements.** Build the parts that do the work, each one separate: the runner, which runs a system on cases and keeps the records; the evaluation, which evaluators those records; the artifacts and their schemas; and the documents and agreements on how we manage all of them.
4. **Experimentation.** Decide how we use the runner and the evaluation to understand the product: what we run, how many times, and what we compare.

## reasoning

We have a system. What do we as a team, or I as the product owner, need?

### First Attempt

First: understand is our system working or not? What does it mean for it to work, or to function properly? This question has several aspects. They aren't layers; they're directions.

The first aspect is the answer the system gives. We run the system against the data set and take its answer. How can we tell whether it's right or wrong, good or not, how good it is, and in which parts? In short, does it solve the task or not?

The next aspect is the system itself. It may not be deployed yet, or it may be deployed to production, and whether it's working there is another serious question.

### second-step

First, we should take the reasoning and the justification from discovery and delivery, and check whether we can apply them to our system ([discovery and delivery](https://valery.tech/ai-engineering/evaluation/framework-v1/introduction/#evaluation-in-discovery-and-delivery)).

We concentrate on discovery: we learn what we don't know yet. We don't yet know what a right answer is in every part, or which version of the system is better. So we try a candidate system, compare alternatives, find where it stops working, and find failures and missing assumptions. Delivery comes later, when auditors depend on the system.

We work on discovery in the offline plane: we run the system on cases we wrote or simulated, with a fixed configuration, and nothing reaches a live auditor or a live engagement ([offline plane](https://valery.tech/ai-engineering/evaluation/framework-v1/evaluation-subsystem/#where-evaluation-runs)). The offline plane serves several purposes: discovery, fast experiments, regression checks, comparing candidates, evidence for a release, checking evaluators, and failure analysis. Its limit is coverage: it shows only what our cases contain.

From these purposes we take two, and build the runner, the evals and control panels for them:

1. **Discovery.** Run the system on cases and read what it does, to find failures, missing assumptions and where it stops working.
2. **Experiments that check a hypothesis.** State a hypothesis, make a candidate, run it offline, judge it, and then revise it or keep it ([offline feedback path](https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/)). This needs the same cases run on the candidate and on the version before it.

The other purposes, such as regression checks and evidence for a release, belong to delivery and come later.

Our framework also says the first evaluation doesn't need a platform, a large data set or automated evaluators ([start with the smallest useful evaluation](https://valery.tech/ai-engineering/evaluation/framework-v1/introduction/#start-with-the-smallest-useful-evaluation)). So we build the parts the next experiment needs, and add more when we have to repeat the same experiment.

---
So far we've built the layer underneath: the infrastructure, the artifacts, and the method for building them. That layer isolates the product, the system under test, and the isolation is one of the reasons we spent so much time on it: it lets us experiment with the system and work with it quickly ([[#What isolating the system gives us|what isolation gives us]]). Next we work with the product, to learn what it is, what it can become, and what's important for us in it. This work has many sides, and these words name them: evaluate, explore, understand, examine, start, build, deploy, experiment with, access.

One of the first things we need is traceability: a way to follow the product from start to end. The path starts at the system itself: its code, its config, and how it's deployed and run. From there it follows each step the system takes on a case, and ends at the results. The path should also go back, from a result to the step that produced it and to the code and config behind that step. And it should be easy to follow, because we'll follow it each time we try to understand an answer.

---
To explore the product, we need tools for looking at what it does, such as a UI for reviewing the records of its runs. We could build one such UI ourselves, and it would show the records in the way we think is best. But one UI is hard to fit to everything it has to show: each system writes its own output and changes it from version to version, and each person who reads the records comes with their own question. So we can ship the UI another way: as a skill, written instructions that a coding agent follows to build the UI for the data and the person at hand. The same way works for other custom tools, with or without a UI ([[#Shipping a tool as a skill|shipping a tool as a skill]]).

---
The next step comes from building a real product: the people it's for have to tell us whether it helps them. We need an auditor who reads what the helper writes and tells us what's right, what's wrong and why. Until we find one, we read the answers the way an auditor would, or ask a model to read them as an auditor, and treat what we learn as a draft for an auditor to check. So far no auditor has seen the golden answer or any answer of the system, so every rule and every expected answer we have comes from our own reading of the task ([[#Working with an auditor|working with an auditor]]).

---




## What isolating the system gives us

The system under test runs apart from everything around it. It's declared in config, and every part it depends on has a version. The runner hands it only the inputs of a case, runs it on cases we wrote or simulated, and keeps a record of what was sent to the model and what came back. Nothing it writes reaches an auditor or an engagement, and nothing judges it while it runs: judging comes later, from the records.

Together with the guarantees of the runner and the registry ([[docs/evaluation/experiment-guarantees|experiment guarantees]]), this isolation gives us these benefits:

- **Quick experiments.** To try an idea, we make a new version of one part, such as the prompt or the model config, and run it on the same cases as the version before it. Everything else stays the same, so when the answers differ, we know what changed, and repeated runs tell the change from chance.
- **Mistakes cost little.** Nothing reaches an auditor, so a wrong prompt or a broken system costs only a run. A record is never overwritten, so a bad run never erases a good one.
- **Cheap runs.** A scripted model config answers with answers written in advance, so we can try the runner, the evaluators and the analysis without any model call. The same system runs on a small local model or on a larger one on a rented GPU, and only the model config changes.
- **Judging apart from running.** A run only executes and keeps its record. So a new evaluator, or a new version of one, judges records we already have, with no new run, and two evaluators can judge the same answers.
- **Traceability.** The record names every part the run used by its ref, with the digest of its file, so a result leads back to the exact prompt, config and code behind it. This is the path back from a result that the paragraph on traceability above asks for.
- **A fair test.** The runner hands the system only the inputs its config names, so the system doesn't get the case's answer key or golden answer. This is a convention today: nothing stops the engine from reading files.
- **The product can change.** The runner and the evaluation know the system only through its config and its records. A new system, or another product, runs on the same runner and is judged and analysed the same way; it needs only its own cases and evaluators.

Its limit is the limit of the offline plane: the system meets only our cases, so isolation says nothing about how it does with a live auditor.

## Shipping a tool as a skill

A skill is a file of written instructions that a coding agent, such as Claude Code or Codex, reads and follows. To ship a tool as a skill, we write down how to build the tool and what it has to get right, and the agent builds the tool when someone needs it, from the data they have and for the question they ask.

Husain and Shankar ship their review app this way ([[#^husain-2025a|Husain and Shankar 2025a]]). Their `error-discovery` skill tells the agent to read 5 to 10 records of a file of outputs or traces, work out what kind of content they hold, and design the display around what changes from one record to the next. The agent then builds an HTML page served by a small Python server, picks a varied first sample of records, and, while the person reads and writes notes, sorts the notes into failure modes and looks for more records that show each one. A simpler skill of theirs, `build-review-interface`, builds a page that shows one trace at a time with Pass and Fail buttons and a field for notes.

Shipping a tool this way gives us these benefits:

- **The tool fits the data.** The agent reads the records before it builds anything, so the page shows what this system writes: the streams of `je-streams`, or the streams, changes and questions of `je-understanding`. When a new version of a system changes its output, the next build follows the change, and there's no UI code to update.
- **The tool fits the person and the question.** A developer looking for the failures of a prompt and an auditor checking the streams of one case need different pages. Each one asks the agent for the page they need, and asks for changes in plain words.
- **We keep less code.** We keep the instructions, a page or two of text. The code the agent writes can be thrown away and built again, which suits a prototype.
- **What we learn goes into the skill.** The skill holds what we learned about the work: what to show first, how to pick records, which mistakes to avoid. That part carries over from one data set to the next, and everyone who uses the skill gets it.
- **It works for any custom tool.** The same way works for tools we need for one task or for a short time, with a UI or without one: a page that sets two runs side by side, a page that shows one case's views of its journal entries, a script that finds every run where a stream is missing. Each one can be a skill that the agent follows when the task comes up.

It has limits too. Each build can come out differently, so two people may see the same records in different ways. Each build costs the agent's time and model calls. And the agent can build the page wrong, for example by hiding a field the person needs, so the person checks the page against a raw record before relying on it.

## Working with an auditor

No auditor has reviewed the golden answer or judged a trace ([[docs/evaluation/evaluators/evaluators|evaluators]]). The prompt's rules, the golden answer, the evaluators' rules and the planted faults all come from our own reading of the task. The file for a person's results and the command that compares it with a judging are built, and no auditor has used them yet.

Husain's first step is to find the principal domain expert: one, or at most two, people whose judgment decides whether the product succeeds, because they know the domain well or stand for its users ([[#^husain-2024|Husain 2024]]). His examples are a psychologist for a mental health assistant and a lawyer for a tool that reads legal documents. Ours would be an auditor who reviews the journal entries of an account at planning. His reasons:

- **They set the standard.** They decide what's acceptable, and they show whether we're building something auditors want.
- **They bring out expectations nobody wrote down.** An expert can't state every expectation up front, and judging answers brings them out.
- **One person judges consistently.** People disagree about what's acceptable, and following one expert keeps the judgments in line with each other.
- **They take ownership.** An expert who shaped the product has a stake in it, and is more likely to approve it.

For most teams one expert is enough: a "benevolent dictator" who has the final word on quality, takes input from others and drives the process ([[#^husain-2025b|Husain and Shankar 2025b]]). Several people judge only when the product needs it, and then their agreement is measured. Husain warns against a developer acting as the expert, or a stand-in chosen because it's convenient, such as a manager. When a stand-in can't be avoided, the team checks the stand-in's assumptions against real users' feedback ([[#^husain-2024|Husain 2024]]).

The expert's time is short, so the team spends it where it shows the most ([[#^husain-2025c|Husain and Shankar 2025c]]; [[#^husain-2025b|Husain and Shankar 2025b]]):

- **A small, varied sample.** The expert reviews a few varied traces in depth, which shows more patterns than labelling thousands quickly.
- **Thinking aloud.** The expert says what they're thinking while they review a handful of traces. One session of an hour can show a lot.
- **Watching how the expert reads.** The expert walks through one answer and says why it's good or bad, and the team notes what they check and which evidence they need. What the team learns goes into the review page, which is where shipping the page as a skill helps.
- **Work that needs no expert.** People without the domain knowledge find many plain problems, and leave the judgments that need it to the expert.

Husain stands in for users in one place only: what they send to the product. A team with no users can start with made-up test inputs, where an LLM writes only the inputs, so the expected answers don't take on the model's mistakes, and the inputs follow the system's real constraints ([[#^husain-2025a|Husain 2025a]]). We do this already: our cases come from simulated companies. For the expert's judgment, these notes give no stand-in: the standard comes from the expert, and anyone who stands in is checked against real users.

So what we do:

1. **Find one auditor to be our principal domain expert.** They read the golden answer and the system's answers, and say for each one what's right, what's wrong and why. We keep what they say in a file of a person's results.
2. **Until we find one, read the answers as an auditor would.** We do it ourselves, or ask a model that has the case and the audit standards to read them as an auditor. This finds plain problems and gives us first drafts of rules. We keep these results under the name of whoever gave them, like any person's results, so an auditor can check them later, and none of them sets the standard until an auditor agrees with it.

## smallest-evaluation

So we are working now on the minimal experiment model. What is the result? And what is the result of an experiment.





# applications
## golden-truth

- The whole answer a case should get, written or approved by people who know the task, and kept as the reference for every answer of the system. Also called a gold standard or a reference answer; this repository's files call it the golden answer.
- It names the case and its version, holds the expected answer in the system's output format, and says who made it, by which rules, and who reviewed it.
- It records people's judgment of the right answer. A ground truth records what happened, and the two can differ. The case's `answer_key.json` is a ground truth: the [simulation](../evaluation/forward/ap_simulation/planning.py) that writes it knows the activity behind each entry, so it knows the scheme, which the views don't show.

## application-uncover

**unawareness** -- being in a situation without realizing it, and then discovering there is room to improve.

### Realizing where you are so you can improve

- **Uncover a blind spot:** Discovering a hidden flaw or area for growth you didn't even know existed (_"The feedback helped us uncover a major blind spot"_).
- **Gain perspective / step back and see clearly:** Pulling back far enough to recognize your true starting point and spot what needs work.

### Terms for "not even knowing you can improve"

- **Unknown unknowns:** Gaps or problems you aren't even aware you have yet.
- **Unconscious incompetence:** The stage where you don't yet know what you're doing wrong -- or what better looks like.
- **Hidden baseline:** Your real starting point that only becomes visible once you pause and examine it.


## Symptoms of comparing whole answers

The symptoms fall into four groups: judging one answer, the golden truth itself, reading many results together, and the set of cases. These are four parts of an evaluation in the [evaluation framework](https://valery.tech/ai-engineering/evaluation/framework-v1/). The framework doesn't list the symptoms; each link below points to the part of it that explains the symptom.

### Judging one answer

- **A fail doesn't say where the answer is wrong.** Our answer has four parts: the streams, the changes, the questions, and what the system can't assess. One fail or one score covers a row put in the wrong stream, a missed question and a note in other words alike. A mistake early in the answer, such as a wrong stream, also makes the later parts wrong, so the fail shows the effects and hides where they started ([failure understanding](https://valery.tech/ai-engineering/evaluation/framework-v1/20-error-analysis/#purpose)).
- **Right answers fail.** A task often has more than one right answer. Ours can number the streams in another order, and word each question in its own way. An exact match fails all of these ([reference-based judgment](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#judgment-methods)).
- **Wrong answers pass.** A similarity score counts how close the words are. An answer that matches the golden truth everywhere except one amount scores high, and in an audit that one amount can make the answer wrong.
- **Nobody knows how often the LLM judge is wrong.** A model that decides whether two answers agree can accept other wording. It's a model too, so it can miss a wrong amount or reject a right answer. Checking it needs answers that people have already judged, and the team doesn't have them yet ([validating evaluators](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#validate-evaluators)).

### The golden truth itself

- **When the answer and the golden truth differ, nobody can say which one is wrong.** The golden truth holds the expected values. The reasons for each value stay with the person who wrote it, so settling a difference means working the case out again.
- **Some differences are questions the rules never settled.** Where the prompt doesn't say what the right value is, the golden truth holds one person's choice, and it looks the same as the values the rules decide. In our case, the prompt doesn't say how far the payments, SP6, are covered ([[data/cases/ap-fictitious-vendor-fy25/10/golden/README|the case's golden answer]]). The framework asks for such a gap to be recorded ([the basis for judgment](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#start-with-a-basis-for-judgment)).
- **It goes out of date.** A change to the prompt's rules or to the output format can change the right answer. Nothing in the golden truth says which value follows from which rule, so the team writes it again, or keeps comparing with the old one ([keeping the evaluation work reliable](https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/#e6-keep-the-evaluation-work-reliable)).

### Reading many results together

- **A score that moves doesn't say what moved.** After a change to the prompt the score goes up or down. It doesn't say which part of the answer changed, or why ([findings](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#findings)).
- **A fail doesn't say what to change.** The fault can be in the prompt, the golden truth, the case or the evaluator, and each needs a different fix ([routing findings by what must change](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/#route-findings-by-what-must-change)).
- **Failures that come back don't show.** The same failure on ten cases shows as ten separate fails. Nobody sees that it's one kind of failure, or how often it happens, so the team can't fix the most common ones first.

### The set of cases

- **The set stays small.** Each golden truth takes an expert's time, as much for the tenth case as for the first. So the set covers few situations, and a pass says nothing about the situations it leaves out ([coverage](https://valery.tech/ai-engineering/evaluation/framework-v1/coverage-and-case-design/#decide-where-the-set-needs-more-coverage)).
- **Each case runs once.** A model can give different answers to the same input. With one run per case, when the score changes after a change to the prompt, the team can't tell whether the change helped or the score only varied between runs.

## Where comparing whole answers gets stuck

- **It doesn't say where the answer is wrong.** One fail or one score covers a row in the wrong stream, a missed question and a reworded note alike.
- **Right answers fail.** An answer can differ in wording, order or ids and still be right. An LLM judge can sometimes tell, and then it needs checking too.
- **It doesn't say what to change.** When the score moves after a change to the prompt, it doesn't say which part of the answer moved, or why.
- **It doesn't say which one is wrong.** When the answer and the golden truth differ, either can be.
- **Each golden truth takes an expert's time,** as much for the tenth case as for the first, so the set stays small.
- **It goes out of date.** A change to the prompt's rules or to the output format can change the right answer, and nothing says which parts still hold.

### first-attempt-commentary

The two aspects are of different kinds. The first, the answer, says what working means: the answer is right and good, in each part. The second, deployed or not, says where we look, and it changes how we can tell. Before release, we run cases where we know the right answer, from the golden truth or the answer key. In production, there's no right answer to compare with, so we judge by other signs: what the auditor kept, changed or ignored, and errors and complaints.

## References

- Husain (2024). [Using LLM-as-a-Judge For Evaluation: A Complete Guide](https://hamel.dev/blog/posts/llm-judge/index.html). ^husain-2024
- Husain (2025). [A Field Guide to Rapidly Improving AI Products](https://hamel.dev/blog/posts/field-guide/index.html). ^husain-2025a
- Husain and Shankar (2025). [Q: How many people should annotate my LLM outputs?](https://hamel.dev/blog/posts/evals-faq/how-many-people-should-annotate-my-llm-outputs.html). ^husain-2025b
- Husain and Shankar (2025). [Q: Should I outsource annotation & labeling to a third party?](https://hamel.dev/blog/posts/evals-faq/should-i-outsource-annotation-and-labeling-to-a-third-party.html). ^husain-2025c
- Husain and Shankar (2025). [Eval Skills](https://github.com/ai-evals-course/evals-skills). GitHub repository. ^husain-2025a
- Husain and Shankar (2025). [Q: Can I help with evals if I'm not a domain expert?](https://hamel.dev/blog/posts/evals-faq/can-i-help-with-evals-if-im-not-a-domain-expert.html). ^husain-2025b
