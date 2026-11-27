# The experiment model

Why we run, what changes from one run to the next, and where that is written down. This page is one level above [[docs/evaluation/run-model|the run model]]: that page is one run, this one is several runs and the question they answer. The design was agreed on 2025-11-05 and built on 2025-11-25: `runner experiment <ref>` runs every arm of an experiment file several times, each run with its own record ([[docs/adr/0001-running-one-plan-several-times|ADR 0001]], "Changed on 2025-11-25").

Running an experiment, judging its records and analysing their results are built. The analysis is in [[docs/evaluation/analysis|analysis: how it works]], with its design record in [[docs/evaluation/analysis-model|the analysis model]]. The stages of an experiment, its file, and how its repeats are run, kept and judged are in "The experiment file, its runs and its results", below. What the records must also keep for any of it to work is in [[docs/evaluation/run-model#The capture contract: what a record holds|the run model]], "Not in the contract yet".

## The question

It started from this: "we have a run manifest. It's like a pattern. And we can instantiate the plan... But it depends on why we are doing it... We can run it several times, or we can change something. And so how ... we should be able to see or analyze these changes."

That is three questions: what can change between runs, why we would change it, and how we see what the change did. The answer on this page: the purpose decides what changes, and it is written one level above the run manifest, in an experiment, while a run manifest stays one fixed point.

## A run manifest has no parameters

A run manifest names four things by ref: the environment, the system, the model config and the test set. A version never changes (E2 in [[docs/evaluation/experiment-guarantees|the experiment guarantees]]), so a ref always names the same file, and every plan made from one manifest is the same plan. Nothing in a manifest can take one value this time and another the next.

So a manifest can be "instantiated" in one way only: by running it again. Each run of it gets its own run id and its own record, and differs from the others only by:

- chance: a live model may answer the same message differently;
- whatever its record does not name: the server's version, the GPU, the runner's code (see "The same plan is only as same as its record").

Anything else you want to change needs another manifest, or another version of one.

## Why we run

An experiment is run for one of four reasons: to look at what the system does, to learn how far the measure can be trusted, to make a claim about a change, or to test how far a claim holds. The seven purposes of this section fall into those four groups. Grouped this way on 2025-11-25; until then the section sorted the purposes only by what changes in the files, which is the table of "What each purpose changes", below.

The grouping has three bases. One is our own evaluation framework ("The basis in our evaluation framework", below). One is the textbooks on empirical research methods, which give the groups their standard names and the experiment its standard parts ("The basis in empirical research methods", below). The third is two ideas from published work:

- **Looking and confirming are different work, and both are needed.** Looking finds what to ask. A claim found by looking has to be tested on runs that were not looked at ([[#^tukey-1980|Tukey 1980]]).
- **A claim from an experiment can be wrong in four ways,** and each has its own protections ([[#^shadish-2002|Shadish et al. 2002]]): the difference is chance (statistical conclusion validity); something else changed along with the change (internal validity); the measure doesn't measure what it is taken for (construct validity); or the claim doesn't hold beyond where it was tested (external validity).

### The four groups

| Group | Purposes | What it is for | The way a claim goes wrong that it guards against |
|---|---|---|---|
| Look | Observe | Find what the system does on these cases, where it goes wrong, and what is worth asking. It makes no claim. | None: it comes before a claim. What a person sees here is a guess until new runs test it. The rules an evaluator applies are found the same way, by reading answers ([[#^shankar-2024\|Shankar et al. 2024]]). |
| Trust the measure | Repeat, Try an evaluator | Learn how much the answers change with nothing changed, and whether an evaluator gives the results it should. | Chance taken for a change: a model set to give the same answer every time still varies from run to run ([[#^atil-2024\|Atil et al. 2024]]). An evaluator that measures something else, or that favors answers its own model wrote ([[#^panickssery-2024\|Panickssery et al. 2024]]). |
| Make a claim | Compare, Sweep | Say whether a change helped, or which of several values is best. | Something else that changed with it: the server, the code, the day. That is why arms differ in one slot and take turns. |
| Test how far the claim holds | Widen, Check | Run the claim on other cases, or the same system in another place. | A claim that holds only on the cases, the model and the place it was tested on. |

The groups have an order. Observe finds a failure, and an evaluator is built for it and tried. Repeat shows the spread on that evaluator. Then Compare can make a claim, and Widen and Check test it. A step can be skipped, at a known cost: a Compare with no Repeat can't tell a change from chance, and a Compare on an evaluator nobody tried is a claim about an unknown measure.

### What else could explain a result

Only Compare and Sweep make a claim about the system. "The candidate did better" always has other explanations, and most of the other purposes exist to rule one out:

| "The candidate did better" could also be explained by | What rules it out |
|---|---|
| Chance in the system's answers | Repeat. Then each case of one arm is set beside the same case of the other, which takes the difference between cases out of the comparison ([[#^miller-2024\|Miller 2024]]). |
| Chance or error in the evaluator | Try an evaluator: faults planted in an answer, or a person's results on the same traces. |
| Something else that changed with it | One slot for each experiment, arms taking turns, and Check. The baseline is run in the same experiment, never taken from another day's records: a model can change behind its name ([[#^chen-2023\|Chen et al. 2023]]). |
| These cases only | Widen, with cases held out. |
| Picking the best of several | Running the winner again in a new experiment ([[#^lee-2018\|Lee and Shen 2018]]). |
| Choosing what to count after reading the results | Conditions written before the runs ([[#^simmons-2011\|Simmons et al. 2011]]; N9 in [[docs/evaluation/analysis-model\|the analysis model]]). |

### What each purpose changes

What each purpose means in files: which slot of the run manifest changes, and what is compared.

| Purpose | What changes | What stays fixed | The question | What is compared |
|---|---|---|---|---|
| Repeat | nothing but chance | everything | How much do the answers change on their own? | the runs with each other, case by case |
| Compare | one thing: the system (such as a prompt), the model, or one setting | everything else | Did the change help? | the baseline against the change, beyond the spread the repeats show |
| Sweep | one thing, over several values (four models; temperature 0, 0.3 and 0.7) | everything else | Which value is best? | each value against the baseline, and against each other |
| Widen | the cases: a bigger test set, or cases held out | the system and the model | Does it still work on cases it was not tuned on? | the cases as a group; no case is on both sides |
| Check | where it runs: the environment, or the same model served elsewhere (a Pod or the serverless endpoint) | the system, the model's weights and settings, the cases | Nothing should change. Does it? | the two sides, which should differ only by chance |
| Observe | nothing | everything | What does the system do on these cases, and where does it go wrong? | nothing: a person reads the traces and the evaluators' results |
| Try an evaluator | nothing in the SUT: its answers are fixed, often by a scripted model, sometimes with faults planted in them | the records | none about the SUT: the experiment only makes records for an evaluator, and the judging that tries the evaluator asks whether it gives the results it should | nothing between arms: the evaluator's results are compared with the planted faults, or with a person's results |

Repeat comes before every comparison: without it a difference cannot be told from chance (see "Repeats come first"). Compare and Sweep are run the same way, with one value or several; what can go wrong in each differs ("What each purpose can't tell", below). Widen and Check compare differently: in Widen no case is on both sides, and Check expects no difference. Observe and Try an evaluator compare no arms, so they have no baseline. Observe is how a person learns what the system does before asking whether a change helps. Try an evaluator only makes records for an evaluator: the question is about the evaluator's results on them, so it is answered after the judging, and the analysis gives it nothing. `evaluation/evals/alignment.py` reads a kept judging and a file of a person's results on the same traces, `evaluation/person-results/<name>/<version>.yaml`, which holds planted faults the same way. It prints each evaluator's TPR, the share of the person's PASSes the evaluator passes too, and its TNR, the share of the person's FAILs it fails too, and keeps nothing. A record made by a scripted model needs no experiment at all ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Two modes of judging"). What the analysis gives each purpose, the tables alone or conditions and a conclusion, is in [[docs/evaluation/analysis|analysis: how it works]], "What each purpose gets".

When an experiment compares arms, the discipline is the usual one: change one variable between the runs compared (a prompt version, the model or the input format), always compare against a pinned baseline, and keep held-out cases to check generalization. The table is that discipline, with each purpose named.

### What each purpose can't tell

- **Sweep: the best of several looks better than it is.** It was picked for being best on these runs, so part of its lead is chance. This was shown for features chosen by online experiments ([[#^lee-2018|Lee and Shen 2018]]). The winner of a Sweep is a claim only once it is run again.
- **Widen asks two questions.** More cases ask how sure we are. Cases held out ask whether we tuned to the cases we kept reading. A lower result on new cases can also mean the new cases are harder: when the test set of ImageNet was built again, every model did worse on it, and the authors found harder images a likelier cause than tuning to the old test set ([[#^recht-2019|Recht et al. 2019]]). Telling the two apart needs a second system run on both sets.
- **The cases can be used up.** Each result read from a test set and acted on makes the next system depend on those cases, so the test set says less about new cases each time ([[#^dwork-2015|Dwork et al. 2015]]). How much of this happens here is unknown; Recht et al. found little of it on ImageNet. Held-out cases keep their worth only while they are run rarely.
- **Check claims that nothing changed, and that is the harder claim.** Finding no difference is not evidence that there is none ([[#^altman-1995|Altman and Bland 1995]]). A claim of sameness states, before the runs, the smallest difference that would count, and shows the experiment could have seen one that size ([[#^lakens-2017|Lakens 2017]]). One case with 3 repeats can't. Experiments too small to see the difference they look for are common in language processing ([[#^card-2020|Card et al. 2020]]).
- **One slot is not one change.** A new prompt version can hold several edits. The experiment then shows that the version helped, and can't say which edit did.
- **A claim is as wide as what it ran on:** this model, these cases, these evaluators. Which prompt format works best carries over only weakly from one model to another ([[#^sclar-2023|Sclar et al. 2023]]). With one slot for each experiment, a change is never seen on two models at once. Experiments that change one thing at a time can't show whether one change depends on another; an experiment with every combination can ([[#^czitrom-1999|Czitrom 1999]]). See "Open".
- **Two purposes have no name.** "Did anything that worked break?" reads every evaluator and expects no change, so it has the problem of Check. It is run as a Compare whose one condition is `not worsened` on every evaluator and check, and `ap-understanding-haiku-compare@1` was the first. "Does the baseline still give what it gave last week?" is a Repeat over time, for a model that can change behind its name ([[#^chen-2023|Chen et al. 2023]]).

### The basis in our evaluation framework

The evaluation framework is a set of notes published on [valery.tech](https://valery.tech/ai-engineering/evaluation/framework-v1/). It was written before this project, from general reasoning, with no product to try it on. It was read on 2025-11-25 in two directions: what it gives this section, and what this project's experiments show about it.

What the framework gives each group:

| Group | What the framework has for it | Where |
|---|---|---|
| Look | Failure understanding: from traces to failure incidents, codes, categories and a failure model. "Exploratory review can begin before a stable claim or criterion exists." Its set is the exploratory set. | [Failure understanding][f-failure]; [Conceptual model][f-concept], "What evaluation connects" |
| Trust the measure | Evaluator validation: false passes and false failures, stability across repeated runs, sensitivity to irrelevant wording, and separate examples for tuning and for the final validation. Goal E6, keep the evaluation work reliable: detect evaluator errors, instability and changes over time. Its set is the evaluator validation set. | [Judgment and findings][f-judgment], "Validate evaluators"; [Conceptual model][f-concept], "E6" |
| Make a claim | A comparison: name the question and the baseline, keep the cases, the criteria and the methods comparable, record every version, use repeated runs when behavior varies, report improvements, regressions and tradeoffs, and force no tradeoff into one number. Its set is the comparison set. | [Judgment and findings][f-judgment], "Comparisons"; [Evaluation subsystem][f-subsystem], "Harness and wider workspace" |
| Test how far the claim holds | A finding has a scope: "The cases or sample determine what the finding can mean." A fixed set covers only selected situations, and "repeated tuning can overfit the product to known cases". Its sets are the regression set, the challenge set and the release set. | [Conceptual model][f-concept], "E4"; [Coverage and case design][f-coverage], "Limits" |

Five more things the framework gives, which the outside sources above don't:

- **A purpose starts from an uncertainty, and an uncertainty from a decision.** The framework's chain is goal, decision or knowledge need, uncertainty, question, evidence need, evaluation design, and "a goal does not directly determine an evaluator" ([Conceptual model][f-concept], "Decision and knowledge needs"). Each purpose is one kind of uncertainty. An experiment file holds the question; it doesn't hold the decision the answer is for.
- **How strict to be depends on what a wrong answer costs.** "The required reliability depends on the consequence of an incorrect judgment. An evaluator used for exploration may tolerate more error than one used to block a release or live action" ([Judgment and findings][f-judgment], "Validate evaluators"). The outside sources say which protections exist; this says how much of each. Here a wrong conclusion costs one more prompt version, so 3 repeats on one case can be defended. For a release they couldn't.
- **The order of the groups.** The framework's steps go from collecting traces, to a failure model, to choosing the failures worth checking again, to a criterion and an evaluator that is tried, to measuring, to changing the product and running the same criteria again ([Failure understanding][f-failure], steps 1 to 14). That is Look, Trust the measure, Make a claim. It is also what happened here: three Sonnet answers were read beside the prompt, the evaluators of `rules.py` and the three LLM judges were written from that reading, the LLM judges were tried on planted faults, and the planned comparison of a prompt with neutral asks came from what they found.
- **Which thing a result changes.** A finding goes to one of three places: the product, the evaluation's knowledge (cases, criteria, evaluators), or the evaluation's infrastructure ([Conceptual model][f-concept], "Three feedback routes"). Compare, Sweep and Widen change the product. Observe changes the product and the evaluation's knowledge. Try an evaluator changes the evaluation's knowledge. Check, and a Repeat with a scripted model, change the infrastructure.
- **A finding does not establish a cause** ([Judgment and findings][f-judgment]). That is the framework's side of "one slot is not one change". It also shows that Compare serves two uses: asking whether a change helped, and testing a guess about a cause. The comparison the backlog plans is the second: it tests the guess that the prompt's own ask produces the leading question.

The framework also has the table of "What else could explain a result" in its own words: behavior may change because the inputs changed, a model or dependency changed, "the same system produced variable behavior", or "the evidence-capture process or an evaluator changed" ([Production learning][f-production], "Detect change without calling every change drift").

What this project's experiments showed about the framework when it was read on 2025-11-25, and what the framework says now. The framework was changed after that reading, and its page "What the first project showed", not published, lists each change and where it was made:

| The framework said | What the project found | The framework now |
|---|---|---|
| "Use repeated runs when behavior varies enough to matter." | Whether behavior varies can't be known before it is repeated, so repeats come first. The framework had no word for the spread, for the case as the unit, or for when a difference counts. The project added the repeat, the arm, the case summary and a rule ([[docs/evaluation/analysis-model\|the analysis model]]). | The repeat, the spread, the mixed case and the case as the unit, and repeats before comparisons ([Evidence model][f-evidence], "Repeat and spread"). A difference counts for a case only when it is larger than the spread in each version ([Judgment and findings][f-judgment], "Comparisons"). |
| A comparison is one of the things interpretation does. | The purpose can't be read back from the records, so it is written before the runs, in an experiment. The framework had a question and a finding, and no experiment, no arm, and nothing written before the runs that says what the results are expected to show. | The experiment, written before the executions: the question, the arms, the baseline when arms are compared, the repeats of each arm, and the finding rule ([Evidence model][f-evidence], "Experiment"). Here the experiment file holds the question, the arms and the repeats, and an analysis manifest holds the baseline and the conditions. |
| A decision rule says how a result affects operation: for information, for review, as a release gate, or as a runtime control. | The conditions of an analysis are another kind of rule: they turn measurements into one of four answers (supported, contradicted, inconclusive, undetermined), and decide no action. The framework had no name for that rule. | The finding rule: a list of conditions written before the results are read, which gives one of the same four answers; a decision rule may then connect the answer to an action ([Judgment and findings][f-judgment], "Finding rule" and "Decision rules"). Here the finding rule is the conditions of an analysis manifest together with the conclusion they give. The framework makes the answer part of the finding; here the conclusion belongs to the analysis, and the finding is the page a person writes from the tables. |
| NOT JUDGEABLE means the criterion applies and the evidence can't support a judgment. Disagreement between evaluators is kept as its own evidence. | The project also gives NOT JUDGEABLE when an LLM judge's own repeats disagree. The evidence is there, and the evaluator can't settle. The word was stretched. | A label whose evaluator's repeats disagree has the status `disagreed`, is counted apart, and is not NOT JUDGEABLE ([Judgment and findings][f-judgment], "Raw results, labels, and disagreement"). The framework's `disagreed` is what this project still records as NOT JUDGEABLE ("Open"). |
| "One set should not silently be used for every purpose." | One case, `ap-fictitious-vendor-fy25`, serves Observe, Repeat and the planned Compare, and the record with planted faults was made from an answer to the same case. The framework names a gap here. | The same. |
| An evaluator validation set has clear passes and failures, boundary cases, known evaluator mistakes, and cases with too little evidence. | The record with planted faults has three clear failures and nothing else. The answers used as passes were not known to be clean: two of the three LLM judges failed them. | The same. |
| One finding may go to more than one place. | It held. The judging that tried the LLM judges on Sonnet's answers found the prompt's own ask leading, which is a finding about the product, and it showed that the golden answer asks the same way, which is a finding about a reference. | The same. |

On 2025-11-26 the framework also took the scales, the items and the rule for an answer that can't be read from [[docs/evaluation/evaluators/scales|the scales]].

[f-concept]: https://valery.tech/ai-engineering/evaluation/framework-v1/conceptualization/

[f-judgment]: https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/

[f-failure]: https://valery.tech/ai-engineering/evaluation/framework-v1/20-error-analysis/

[f-coverage]: https://valery.tech/ai-engineering/evaluation/framework-v1/coverage-and-case-design/

[f-subsystem]: https://valery.tech/ai-engineering/evaluation/framework-v1/evaluation-subsystem/

[f-evidence]: https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/

[f-production]: https://valery.tech/ai-engineering/evaluation/framework-v1/production-learning/

### The basis in empirical research methods

The textbooks and papers on empirical research methods were read on 2025-11-25 for what they say about why an experiment is run. They are older and more settled than the papers on evaluating language models cited above, and they give this section a standard frame and standard words.

What was read: of [[#^wohlin-2024|Wohlin et al. 2024]], the sections on research purposes (2.2), on trying a change at growing scale (2.7), on replications (3.2), on scoping (8.1) and on hypotheses, design and validity (9.2, 9.5, 9.7, 9.9); of [[#^trochim-2016|Trochim et al. 2016]], the passages on types of studies, reliability, cause and effect, experimental designs and the quality of qualitative research; of [[#^baltes-2025|Baltes et al. 2025]], the guidelines on repeats, LLM judges and human validation; of [[#^treude-2025|Treude and Storey 2025]], the section on validity; of [[#^hernandez-2025|Hernandez and Colom 2025]], the definitions. Not read: the two handbooks of qualitative research, the handbook on teaching, Marczyk et al., and all of Felderer and Travassos but one chapter's headings.

**The four groups are four research purposes.** Research is classified by its purpose as exploratory, descriptive, explanatory or evaluation research, and the four "should be regarded as complementary rather than competitive" ([[#^wohlin-2024|Wohlin et al. 2024]], section 2.2):

| Group | Research purpose | Its design | Our purposes |
|---|---|---|---|
| Look | Exploratory: "letting the findings emerge from the observations". | Flexible: the study changes as more is seen. | Observe |
| Trust the measure | Descriptive: document what is there. The quality of the measure, which the textbooks treat under measurement. | Fixed | Repeat, which describes how much the answers vary; Try an evaluator, which is about the measure |
| Make a claim | Evaluation: the value of a technique, called improving in engineering. Explanatory: a cause and its effect. | Fixed: "factors are fixed before the study is launched". | Compare, Sweep |
| Test how far the claim holds | Replication: "repeating the investigation under similar conditions", with something varied. | Fixed | Widen, Check |

Two things follow from the table:

- **Compare has two purposes.** As evaluation it asks whether a change helped. As explanation it asks whether a guess about a cause is right. The framework showed the same split ("A finding does not establish a cause", above).
- **Describing comes before explaining.** The types of studies are cumulative: a causal study assumes that both the cause and the effect can be described first ([[#^trochim-2016|Trochim et al. 2016]], section 1.3b). That is the textbook reason for Repeat before Compare.

**The goal of an experiment has five parts.** The template is "Analyze *Object(s) of study* for the purpose of *Purpose* with respect to their *Quality focus* from the point of view of the *Perspective* in the context of *Context*", and it is there "to ensure that important aspects of an experiment are defined before the planning and execution take place" ([[#^wohlin-2024|Wohlin et al. 2024]], section 8.1). Our purposes, in the template. The perspective is left out: it is the builders' in every row.

| Our purpose | Object of study | Purpose | Quality focus | Context |
|---|---|---|---|---|
| Observe | the system's answers | characterize | where they go wrong | these cases, this model |
| Repeat, with a live model | the system's answers | characterize | how much they vary from run to run | one arm, its cases, its repeats |
| Repeat, with a scripted model | the runner and the record | evaluate | the same messages sent and the same answers kept | no model |
| Try an evaluator | an evaluator | evaluate | whether it gives the results it should | answers with planted faults, or with a person's results |
| Compare | two refs in one slot | evaluate, or explain | the rules the conditions name | the same cases and model, the same repeats for each |
| Sweep | several refs in one slot | evaluate | the same | the same |
| Widen | the system | evaluate | the same rules, on cases it was not tuned on | cases held out |
| Check | the place the model is served | evaluate | no difference | the same system, weights and cases |

The template shows three objects of study: the system, an evaluator, and the runner with the serving. They are the three places a finding can go in our framework: the product, the evaluation's knowledge, and its infrastructure. It also shows that Repeat is two purposes under one name. The question of `ap-understanding-sonnet-repeat@1`, in the template: analyze the answers of `je-understanding@3.3` on Sonnet 5.5, to characterize them, with respect to how much they vary from run to run under the checks against the golden answer, in the context of one case run three times.

**Our words, in the textbooks' words** ([[#^wohlin-2024|Wohlin et al. 2024]], sections 8.1 and 9.5). The table of contexts is read with a run in the place of a subject, since no person applies the treatment here:

| Ours | Theirs |
|---|---|
| slot | factor |
| the ref a slot takes | treatment |
| case | object, and a block |
| repeat | test: "an experiment consists of a series of tests of the treatments" |
| Compare | one factor with two treatments |
| Sweep | one factor with more than two treatments |
| a grid of two slots | two factors with two treatments each, a factorial design |
| one case, several repeats | a multi-test within object study |
| several cases, several repeats | a blocked subject-object study |

The three general principles of design, and where this project stands on each:

- **Blocking: kept.** A block holds an unwanted effect the same, so the treatments are compared inside it, which "increases the precision of the experiment". The case is the block: each case of one arm is set beside the same case of the other, as the analysis does. Trochim calls blocking a design that reduces noise, and a factorial design one that strengthens the signal ([[#^trochim-2016|Trochim et al. 2016]], section 9.3).
- **Balancing: kept.** Each treatment gets the same number of tests: one `repeat` for every arm.
- **Randomization: not kept.** It applies to "in which order the tests are performed". The runner runs the arms in turns in a fixed order, and the cases in the test set's order. Taking turns spreads a slow change over both arms. It doesn't average out an effect tied to position, such as the baseline always running first.

**Which protection comes first depends on the purpose.** The four kinds of validity pull against each other, so "prioritizing among the validity types is hence an optimization problem, given a certain purpose of the experiment", and a threat found has "to be addressed or accepted" ([[#^wohlin-2024|Wohlin et al. 2024]], sections 9.7 and 9.9). "Adequate validity does not necessarily imply most general validity": a result may only have to hold for the organization that asked. Ours only has to hold for this helper on its kinds of cases.

| Group | What comes first | Why |
|---|---|---|
| Look | The quality of qualitative work: believable, described well enough to carry over, and open to checking by another person. One practice is to "actively search for and describe negative instances that contradict prior observations" ([[#^trochim-2016\|Trochim et al. 2016]], section 3.6). | There is no claim yet, so no validity of a claim. |
| Trust the measure | Reliability and construct validity. | Every later claim is made in this measure. |
| Make a claim | Internal validity. | A cause needs three things: it comes first, the effect moves with it, and there are "no plausible alternative explanations". Each threat to internal validity "describes a type of alternative explanation" ([[#^trochim-2016\|Trochim et al. 2016]], section 8.2). That is the table of "What else could explain a result". |
| Test how far the claim holds | External validity. | It is the second priority in applied work, after internal validity. |

What these sources add to the section, or correct in it:

- **How many repeats.** "Due to the inherent non-determinism of LLMs, experiments should be repeated; the result distribution should then be reported using descriptive statistics", and the number of repetitions is justified "through a power analysis" or "by monitoring the convergence of descriptive statistics across incremental runs" ([[#^baltes-2025|Baltes et al. 2025]], guideline 5.5). This page starts from 3 with no such reason. In their terms the rule would be: add repeats until the case summaries stop changing.
- **An evaluator's reliability has four kinds:** between raters, from one time to another, between two forms of the same test, and inside one test ([[#^trochim-2016|Trochim et al. 2016]], section 5.2c). This project measures one: an LLM judge's own repeats on one trace, which is one time to another. Between raters needs a person or a second evaluator on the same traces. Between two forms is the same answer worded another way, which is open in [[docs/evaluation/analysis-model|the analysis model]] as an evaluator's own variation from trace to trace.
- **A reliable measure can be wrong.** A measure can be "consistent but wrong" ([[#^trochim-2016|Trochim et al. 2016]], section 5.3), and for LLM judges "high inter-model reliability does not guarantee alignment with human judgment", so human validation belongs "early in the study design, and not as an afterthought" ([[#^baltes-2025|Baltes et al. 2025]], guideline 5.7). No person has judged a trace here yet.
- **An LLM judge's repeats are reported one by one,** "since aggregation can mask systematic disagreement" ([[#^baltes-2025|Baltes et al. 2025]], guideline 5.5). The result files do this.
- **Not rejecting is not accepting.** "If the hypothesis cannot be rejected, it does *not* imply that the hypothesis can be accepted" ([[#^wohlin-2024|Wohlin et al. 2024]], section 9.2). That is the textbook form of the problem of Check, and the reason inconclusive and contradicted are two answers. The same section names the two mistakes a rule can make, finding a pattern that isn't there and missing one that is, and says hypotheses are stated before the tests are chosen.
- **"The same result" means three things** ([[#^hernandez-2025|Hernandez and Colom 2025]], section 2.1): the same bits from the same input, code and environment; the same conclusions whatever the chance in sampling; and similar results from a similar procedure. A Repeat with a scripted model asks for the first. A Repeat with a live model, and a Check, can only ask for the second. When a replication differs, "we have been unable to capture all aspects in the experiment design that affect the result" ([[#^wohlin-2024|Wohlin et al. 2024]], section 3.2), which is "The same plan is only as same as its record", below.
- **Check and Widen are replications that vary one thing,** the place or the cases, where a Repeat is a close replication ([[#^wohlin-2024|Wohlin et al. 2024]], section 3.2).
- **Start small and grow by cost and risk:** at the desk, then in the laboratory, then in real use ([[#^wohlin-2024|Wohlin et al. 2024]], section 2.7). Here that is a scripted model, then a live model on a few cases, then more cases. Everything on this page is the laboratory: no auditor has used an answer. "Controlled settings may fail to capture the diversity of real-world AI interactions" ([[#^treude-2025|Treude and Storey 2025]]).
- **Which part of a change did it matters less for improving than for explaining.** In applied work the researcher "is relatively less interested in which of the components in a complex treatment really causes the effect" ([[#^wohlin-2024|Wohlin et al. 2024]], section 9.9). So "one slot is not one change" limits Compare when it explains, and can be accepted when it only asks whether a version helped.
- **A grid is a standard design.** "Two factors with two treatments" is one of the standard design types ([[#^wohlin-2024|Wohlin et al. 2024]], section 9.5), and "factorial designs are the only effective way to examine interaction effects" ([[#^trochim-2016|Trochim et al. 2016]], section 9.4). Two more sources against the reason given for refusing one ("Open").
- **Results can stop holding.** "Frequent model updates lead to evaluation drift, where results obtained today may no longer hold tomorrow" ([[#^treude-2025|Treude and Storey 2025]]). That is the missing purpose of running the baseline again later.

## Every change replaces one ref

What you might want to change, and what it means in files:

| You want to change | It means | Field of the run manifest |
|---|---|---|
| a prompt, a phase's output limit, the input format, the phases | a new version of the system, which names its prompts by ref | `system` |
| the model, its endpoint, its temperature, its thinking, how vLLM serves it | a new model config | `model` |
| the cases | a new version of the test set, which names its cases by ref | `testset` |
| where the registries, the cases and the records are | another environment | `environment` |

So, as a run manifest sees it, every change is one field taking another value: a ref for `system`, `model` and `testset`, and an environment's name for `environment`. The three refs are the slots, the fields the arms of an experiment may differ in; every arm of an experiment names the same environment ("The experiment file", below). Two things follow:

- **What changed inside a slot is found by comparing the two artifacts.** Two systems that differ in one prompt name two different refs for it, and walking both systems shows which. That is the "Compare" question of the provenance graph in [[docs/evaluation/experiment-guarantees|the experiment guarantees]].
- **Two things change with no file at all:** the engine and the runner are whatever code is installed. A system names the oldest engine that runs it (`engine: phased@0.13.0`), the runner refuses an older one, and the record names the engine that actually ran. Until 2025-11-25 the runner's version never moved: every record names `runner@0.1.0`, though its code changed all through 5 November, so a change of the runner's code was a change nothing showed. From 2025-11-25 a change to the runner gets a new version, by hand, as the engine's does ("Decided on 2025-11-25", below).

## Repeats come first

A live model may answer the same message differently each time. Temperature 0 does not make it deterministic: a server such as vLLM batches requests, and the GPU's sums can come out in a different order. Claude Code has no temperature setting at all. So one run on each side cannot tell "Haiku is worse" from "Haiku was unlucky": a comparison needs repeats on each side, and a change counts only where it is bigger than the spread between the repeats.

How many repeats depends on how big the spread is, and only repeats can show that. A scripted model has no spread: it gives the same answers every time. The starting count, 3 for each arm, is in "Decided on 2025-11-25", below.

## What the records already tell

Each `run.yaml` names the ref of every artifact the run used (E4). So comparing two records' `run.yaml` shows exactly what differed in what ran, and two repeats differ only in their run id. This needs nothing new: it works on today's records.

Each phase's sent message is kept beside its answer, so a difference can be traced to where it starts. Phases can be chained: a later phase's message can hold an earlier phase's answer, as the system's `receives` says. For one case and one phase, two runs give one of three:

- the same message and the same answer: nothing differed here;
- the same message and a different answer: the model, or chance;
- a different message: something before it differed, either the prompt (the system), the case, or an earlier phase's answer. The first phase whose message differs is where to look.

So a difference is attributed to the phase that introduced it, as [[docs/evaluation/test-data|test data]], "Layers of evaluation", says. The six runs of `ap-understanding-haiku-compare@1` show the second outcome: their one phase was sent the same message, byte for byte, and gave six different answers.

## What the records cannot tell

No record says:

- why the runs were made: the question;
- which run is the baseline;
- which runs belong together;
- how many repeats were meant, so whether one is missing.

That is the purpose. It cannot be read back from the records: two runs that differ in their model could be a planned comparison, or two unrelated runs on different days. It must be written down before the runs, and that is the experiment.

## The same plan is only as same as its record

Two runs of the same refs can still differ in things their records do not name: the version of the server that served the model, its GPU, a serverless endpoint's template settings, the weights behind a model's name, the Claude Code version, the runner's code. On 2025-11-05 the endpoint behind `qwen3.8-27b-runpod@2` had its template switched to CUDA graphs between two runs that both named it. The second run never finished, but had it finished, nothing in either record could have told the two apart.

When two such runs differ, we cannot say whether it was chance or one of these. So everything that can change what comes back must be in the record, and time and tokens with it, to compare cost. What a record does not keep yet is listed in [[docs/evaluation/run-model#The capture contract: what a record holds|the run model]], "Not in the contract yet".

## Where the purpose is written

Three places were considered.

**In the run manifest.** It would hold lists and a count (`model: [a, b]`, `repeat: 3`) and expand into several plans. Not chosen:

- a manifest would no longer mean one plan, and each record would have to say which of its values it got;
- the run manifest would mix two things: what one run runs, and why several runs are made;
- the run, which is now simple (one plan, one run, one record), would have to know about the others.

**On the command line** (`runner run ap-understanding-sonnet-claude-code@11 --model haiku-5.5-claude-code@3`). Not chosen: that run would be one no file describes, and its record would name a manifest that did not say what ran. A count (`--repeat 3`) changes nothing that runs, but the purpose would still be lost when the terminal closes.

**One level up, in an experiment. Chosen.** A run manifest stays one fixed point: one plan, and each start is one run with one record. The experiment is outside it, as the run manifest is outside the system (the outside names the inside, never the other way round). It names run manifests, never the other way round, and a run does not act on which experiment started it: its record only names it.

## The experiment

An experiment is a file, `evaluation/experiments/<id>/<version>.yaml`, versioned like every other. It holds the question, the arms, each a run manifest named by ref, and how many times each arm runs. The file of `ap-understanding-haiku-compare@1` ([1.yaml](../../evaluation/experiments/ap-understanding-haiku-compare/1.yaml)), with its comments shortened:

```yaml
kind: experiment
id: ap-understanding-haiku-compare
version: "1"
question: Does je-understanding@3.3 on Haiku 5.5 keep every check and rule it keeps on Sonnet 5.5?
arms:
  baseline: ap-understanding-sonnet-claude-code@11   # je-understanding@3.3 on Sonnet 5.5
  haiku: ap-understanding-haiku-claude-code@1        # the same, with haiku-5.5-claude-code@3
repeat: 3                                            # runs of each arm
```

The words:

- **Arm:** a name, and the run manifest it runs, by ref. An experiment has one arm or more, and its arms differ in one slot at most.
- **Repeat:** how many runs each arm gets, and each of those runs. Each is an ordinary run with its own id and record ("What a repeat is", below).
- **Baseline:** the arm every other arm is compared with ("always compare against a pinned baseline"). The experiment file doesn't say which arm it is, and the runner gives no arm's name a meaning: an analysis manifest names it, in its field `baseline`. An experiment that compares no arms needs none.

This experiment has two arms, so two plans and six runs. The records are kept together, in `runs/ap-understanding-haiku-compare@1/<arm>/<number>/`, and each record's `run.yaml` names the experiment, the arm and the repeat, beside the refs of what ran. The fields of the file, the checks the runner makes on the arms before it plans anything, and how each purpose of "Why we run" is written as a set of arms are in "The experiment file", below.

The design agreed on 2025-11-05 named one run manifest as the baseline and one slot with the refs to set it to (`baseline` and `vary`), and made the other arms from them. It was built on 2025-11-25 with each arm a run manifest of its own, so that every record's `manifest:` names a file ("What was put aside", below).

An experiment's result is never a guarantee. "je-understanding@3.3 gives worse answers on Haiku 5.5 than on Sonnet 5.5" is a measured property of these runs, on these cases, by the evaluators, checks and rules that were used.

## How the changes are seen

This is the analysis stage ([[docs/evaluation/evaluation-concepts|evaluation concepts]]): after the runs and their judging, never inside them. Analysis reads the experiment for what was meant, its question and its arms, and the result files of the judgings for what the evaluators gave. For each case and evaluator it puts two things side by side:

- **within an arm,** the repeats with each other: the spread;
- **between arms,** the baseline against each other arm: the change, which counts only where it is bigger than the spread.

"Side by side" is done in two ways:

1. A diff of the case traces, read by a person. The three outcomes above (the same message or not, the same answer or not) say where a difference starts. No command does this yet ("Not built, and in what order", step 2).
2. The evaluators of [[docs/evaluation/test-data|test data]], "Layers of evaluation", give each case trace a result under each check or rule: deterministic checks (numbers traced to the input, the answer set against the case's answer key), and an LLM judge for each rule of the prompt. The analysis sums these results up into case summaries, measurements and comparisons ([[docs/evaluation/evaluation-concepts|evaluation concepts]]; "The stages of an experiment", below).

Judging is its own stage, with its own versions: an experiment is a test set's version × the SUT's version and configuration × the evaluators' versions. A result names the case trace it judged and the evaluator that gave it, and is kept beside the record, never in it. When an evaluator changes, a record is judged again without running the model again, which is why the records keep every phase's message and answer.

## How it fits the run model

```text
experiment ──arms──▶ a run manifest each ──▶ a plan each ──▶ `repeat` runs each ──▶ a record each
                                                                                          │ judging
                                                                                          ▼
                               the experiment's question ◀── analysis ◀── a result file for each run
```

| From | To | How many | Held as |
|---|---|---|---|
| experiment | arm | one or more | a name in `arms`, and the run manifest it runs, by ref |
| arm | plan | one | made by `env.plan` from the arm's run manifest |
| plan | run | `repeat` | each with its own run id |
| run | record | one | names the experiment, the arm and the repeat (`repeat` in `run.yaml`) |
| case trace | result | one for each evaluator of a set | kept beside the record, never in it: in the result file of its run, in a judging's folder under the experiment's `judgings/`, as below |
| analysis manifest | baseline | one, or none when no arms are compared | an arm's name, in the field `baseline` |
| results of an experiment | the experiment's result | the tables; for each analysis manifest, its tables and, when it has conditions, one conclusion; then the finding | measurements and comparisons, and with an analysis manifest's conditions the conclusion, kept under the experiment's `analyses/`; the finding, a page in `docs/findings/` |

The run is the same in an experiment: `run(plan, run_id, model_for, recorder, repeat)` runs one plan and keeps one record, and `repeat` only tells the record which repeat it is. The experiment only starts runs and keeps their records together. Since [[docs/adr/0001-running-one-plan-several-times|ADR 0001]], `prepare` plans a run and wakes its model once, and `run_once` runs it as often as needed, so an experiment wakes each arm's model once for all its repeats.

## The experiment file, its runs and its results

Built on 2025-11-25: the experiment file and its checks, `runner experiment` and the record's `repeat`, then the judging and the analysis the same day. This section sets out the stages of an experiment and who carries out each, gives the smallest experiment file, and says how the repeats are run, where their records and results are kept, and how they are compared. The analysis is described in full in [[docs/evaluation/analysis|analysis: how it works]]. The runner's part builds on `prepare` and `run_once` ([[docs/adr/0001-running-one-plan-several-times|ADR 0001]]).

### The stages of an experiment

An experiment has five stages: design, execution, judging, analysis and finding. Each stage reads what the stages before it kept. The question written at design is answered by the analysis's conclusion, in one word, when an analysis manifest says what is expected, and by the finding, in words:

```text
Design        evaluation/experiments/<id>/<version>.yaml: the question, the arms, the repeat ─────────┐
                │                                                                          │
                ▼                                                                          │
Execution     task runner:experiment -- <ref>                                  (execution/runner/)   │
                ──► runs/<experiment>@<version>/<arm>/<number>/                            │
                      run.yaml, and each case's trace                                      │ the question
                │                                                                          │
                ▼                                                                          │
Judging       evaluation/judgings/<id>/<version>.yaml: the experiment's records, an evaluator set     │
              task eval:judge -- <ref>                                         (evaluation/evals/)   │
                ──► runs/<experiment>@<version>/judgings/<judging>@<version>/              │
                      judging.yaml, and <arm>/<number>.json for each run                   │
                │                                                                          │
                ▼                                                                          ▼
Analysis      task eval:tables -- <experiment ref>                             (evaluation/evals/)
                ──► printed: each case's repeats summed up, then each arm's cases; nothing kept
              or, from evaluation/analyses/<id>/<version>.yaml, written before the runs: the judgings,
              the baseline, the conditions
              task eval:analyse -- <ref>                                       (evaluation/evals/)
                ──► runs/<experiment>@<version>/analyses/<analysis>@<version>/
                      analysis.yaml, result.json, charts.html: the tables and, when the
                      manifest has conditions, the conclusion: supported, contradicted,
                      inconclusive or undetermined
                │
                ▼
Finding       docs/findings/<experiment>@<version>.md: the result in words, by a person
```

Evaluators are also run outside an experiment, while they are built ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Two modes of judging").

| Stage      | What it reads                                               | What it produces                                                                                           | Where it is kept                                            | Who carries it out                             | Built                                                                          |
| ---------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------ |
| Design     | the question a person needs answered                        | the experiment file: the question, the arms, the repeats                                                   | `evaluation/experiments/<id>/<version>.yaml`                           | a person                                       | its kind of file, `Experiment`, and its schema, `artifacts/file-schemas/experiment.schema.json` |
| Execution  | the experiment file, and the run manifest of each arm       | one record for each arm and repeat: the result of one invocation of the SUT                                | `runs/<experiment>@<version>/<arm>/<number>/`               | the runner: `runner experiment <ref>`          | yes, 2025-11-25                                                                |
| Judging    | the records: each case trace, by each evaluator of a set        | results: one file for each run                                                                             | `runs/<experiment>@<version>/judgings/<judging>@<version>/` | a judging, from its judging manifest: `evaluation/` | yes, 2025-11-25: `evaluation/evals/judging.py`                                            |
| Analysis   | the result files of the judgings; from an analysis manifest, the judgings it names, the baseline, and the conditions written before the runs (or marked `exploratory` when written after) | with `--tables <experiment>`: the case summaries and measurements for each arm. From an analysis manifest: observations, case summaries, measurements, each arm compared with the baseline case by case, each condition's result, and the conclusion, one word: supported, contradicted, inconclusive or undetermined. A manifest with no conditions ends in its tables, with no conclusion | `--tables`: printed, nothing kept. From a manifest: `runs/<experiment>@<version>/analyses/<analysis>@<version>/`, as `analysis.yaml`, `result.json` and `charts.html` | `evaluation/evals/analysis.py` | yes, 2025-11-25 |
| Finding | the tables, the conclusion when there is one, and what is known of the evaluators | the experiment's result in words: what the results support, what they don't, and how far the evaluators can be trusted | `docs/findings/<experiment>@<version>.md` | a person | one written, by hand |

> [!IMPORTANT]
> **The records are not the experiment's result.** Each record is the result of one invocation of the SUT: one run, of one arm, in one repeat. Its synonyms are the execution result and the invocation result ([[docs/evaluation/evaluation-concepts|evaluation concepts]], "Record"). The records are what judging reads: an evaluator applies its checks or its rule to each case trace in them and gives a result. The experiment's result is the answer to its question, reached from those results by analysis: its finding, in words, with the conclusion as its one word when the experiment expected something.

Each stage reads only what the stages before it kept, so a later stage can be done again without the earlier ones: a record judged again by a new evaluator, or results analysed again by a new rule, with no model woken.

The words are those of [[docs/evaluation/evaluation-concepts|evaluation concepts]]. In judging, an evaluator reads a case trace and gives a result. The stage the outside sources call evaluation is carried out here in two: analysis, which sums the results up and, when an analysis manifest has conditions, answers the question from that sum with a conclusion; and the finding, which a person writes. Inconclusive means the difference between the arms isn't bigger than the spread. Undetermined means what the analysis needs is missing: a repeat, a result, or a result that says NOT JUDGEABLE. An answer that can't be read is the exception: it counts as a FAIL.

Not every experiment has a conclusion. An experiment that expects nothing, such as an Observe or a Repeat with a live model, has no analysis manifest, or one with no conditions, which keeps its tables and charts and gives no conclusion. It still ends in a finding. Which purpose gets which is in [[docs/evaluation/analysis|analysis: how it works]], "What each purpose gets".

### The experiment file

The smallest file, `evaluation/experiments/<id>/<version>.yaml`, beside `artifacts/run-manifests/`. In this example, the candidate's run manifest and `je-understanding@3.4` are made up; they don't exist yet:

```yaml
kind: experiment
id: understanding-3.4-vs-3.3
version: "1"
question: Does je-understanding@3.4 match the golden answer on more stages than 3.3?
arms:
  baseline: ap-understanding-sonnet-claude-code@11    # a run manifest
  candidate: ap-understanding-sonnet-claude-code@12   # the same, with system je-understanding@3.4
repeat: 3                                             # runs of each arm
```

| Field | What it holds |
|---|---|
| `id`, `version` | The experiment's ref. Every record of it names it, and its records are kept under it. |
| `question` | What the experiment is for, in words. |
| `arms` | Arm name -> the run manifest it runs, by ref. At least one. The name says what the arm is, such as `baseline`, `candidate` or `planted`; the runner gives no name a meaning. |
| `repeat` | How many runs each arm gets. |

Each arm is a run manifest that already exists. So every record's `manifest:` names a file anyone can read, and the arm's name in `run.yaml` is its key in `arms`. The cost is one run manifest of four lines for each arm, which is cheap while a person writes the experiments.

What the runner checks before it plans anything, so these are guarantees: the first when it reads the file (`Experiment`), the others in `check_arms` ([experiment.py](../../execution/runner/src/runner/experiment.py)):

- it has at least one arm;
- every arm names the same environment, which is no slot;
- the arms differ in one slot at most (`system`, `model` or `testset`): in the other two, every arm names the same ref;
- no two arms name the same refs;
- no arm is named `judgings` or `analyses`, the folders kept beside the arms' folders ("Where the records and the results are kept", below).

Each purpose of "Why we run" is then a set of arms. Repeat, Observe and Try an evaluator are one arm. Compare is two arms that differ in one slot, the baseline and the candidate, and Sweep is several. Widen is arms that differ in `testset`. Check by another server for the same model is arms that differ in `model`. Check by another environment doesn't fit yet, since every arm must name the same environment.

Until the evening of 2025-11-25, one arm had to be named `baseline`, and every other arm was checked against it. That rule went because some experiments compare no arms: `ap-understanding-planted-faults@1`, removed later that night, tried the evaluator `question-meaning@1` on a scripted answer with faults planted in it, and its one arm was named `planted`. The runner gives no arm's name a meaning. Which arm the others are compared with is said by the field `baseline` of an analysis manifest.

Left out of the smallest file: the evaluators, and the rule that decides the conclusion. The evaluators are named, as an evaluator set, in a judging manifest of its own, which names the experiment's records and an evaluator set, so a new set needs no new experiment and no new run of the SUT ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]). The rule is written at design time, before the runs, but used only by the analysis, so it is in a file of its own too: an analysis manifest, `evaluation/analyses/<id>/<version>.yaml`, which names the experiment, the judgings it reads, the baseline, and the conditions ([[docs/evaluation/analysis|analysis: how it works]], "The files and the commands").

### What a repeat is

- **Repeat** is the word for the count and for each run: `repeat: 3` in the experiment, and "the second repeat" of an arm. One repeat is one whole run of the arm's plan: every case of the test set, in order, with its own run id and its own record.
- Running one case once is still a **case execution**, and its files are still a **case trace**. A case run three times has three case traces, one in each repeat's record.
- The count is the same for every case of an arm, so a summary over the cases sums the same number of traces for each. To run some cases more often, make a test set of only those cases and run it as an experiment of its own, with a larger `repeat`.
- Other tools use other words. Inspect AI runs each sample for several epochs, and τ-bench runs each task in several trials and reports pass^k, the share of tasks that pass in all k trials ([[#^yao-2024|Yao et al. 2024]]). We keep "repeat", the word the runner and ADR 0001 already use.

### Who carries out the execution: the runner

The runner executes runs and keeps their records, and judges nothing ([[execution/runner/AGENTS|the runner's rules]]). Running every arm of an experiment several times is execution and nothing more, so it is the runner's: `runner experiment <ref>`, from `execution/runner/`, beside `runner run <ref>`. The runner already has what it needs: `prepare`, `run_once`, the records and their checks. `evaluation/` keeps reading records and never starts a run.

ADR 0001 expected a program that checks a hypothesis, which it called an evaluator, to call `prepare` and `run_once`. Here the caller is `runner experiment`, so the two moved out of `cli.py` into a module of their own, `execution/runner/src/runner/experiment.py`, as the ADR planned for when their caller exists.

`runner experiment <ref>` goes in the same order as a run, the cheapest mistakes first:

1. **Read and check the experiment:** the experiment file and each arm's run manifest, and the checks of "The experiment file". RecordTaken if `runs/<experiment>@<version>/` exists already.
2. **Plan every arm** (`env.plan`), before any model is woken, so a mistake in the second arm fails before the first arm's model wakes. `prepare` plans and wakes in one call, so for several arms the two are split.
3. **Wake each arm's model** (`model.ready`), once for all its repeats.
4. **Run the repeats, the arms taking turns,** each run into `runs/<experiment>@<version>/<arm>/<number>/`, each record checked against the capture contract as soon as its run completes.
5. **Stop at the first run that fails,** keeping every record made so far, and say which repeats were not run.

```python
plans = {arm: env.plan(manifest) for arm, manifest in arms.items()}       # every file read and checked
prepared = {arm: make_ready(env, plan) for arm, plan in plans.items()}    # each model woken once
for n in range(1, experiment.repeat + 1):
    for arm in arms:
        run_once(prepared[arm], records, repeat=Repeat(experiment=experiment.ref, arm=arm, number=n))
```

That is `run_experiment`, in `execution/runner/src/runner/experiment.py`. The command reads the files, checks the arms (`check_arms`) and refuses an experiment whose folder is there already, then calls it (`conduct`, in `execution/runner/src/runner/cli.py`). The smallest experiment, the baseline alone with scripted answers, is [1.yaml](../../evaluation/experiments/ap-streams-scripted-repeat/1.yaml): `task runner:experiment -- ap-streams-scripted-repeat@1`, from `execution/runner/`.

The arms take turns: the baseline's first repeat, then the candidate's first, then the second of each. If the serving changes during the experiment, such as a slower server in the afternoon, the change falls on both arms alike. Running all of one arm's repeats first would put it on one arm only.

Nothing else is kept about the execution. Whether every repeat is there is read from the folders: each arm should have a folder for each number from 1 to `repeat`, and each record's `execution.status` should be `completed`. A repeat that didn't run is a number with no folder.

### What the record says

`run_once` writes which repeat it is into `run.yaml`, and the run acts on none of it:

```yaml
repeat:
  experiment: understanding-3.4-vs-3.3@1
  arm: candidate                  # its key in the experiment's arms
  number: 2                       # from 1 to the experiment's repeat
```

A run started by hand (`runner run`) has no `repeat`: its `run.yaml` leaves it out. The rest of `run.yaml`, and who reads each part, is in [[docs/evaluation/run-model|the run model]], "The capture contract". The capture contract stays as it is: each repeat's record is checked on its own, as soon as its run completes.

### Where the records and the results are kept

```text
runs/<experiment>@<version>/
  <arm>/
    <number>/                      one record per repeat, from 1 to repeat
      run.yaml                     with repeat: experiment, arm and number
      <case>@<version>/<phase>.sent.md, and <phase>.md or <phase>.json
  judgings/
    <judging>@<version>/           one judging, of one judging manifest
      judging.yaml                 what was judged, by what, and how the judging ended
      <arm>/<number>.json          the set's result on that record
  analyses/
    <analysis>@<version>/          one analysis, of one analysis manifest
      analysis.yaml                what was read, by what, and how the analysis ended
      result.json                  the conclusion, if any, and everything it was reached from
      charts.html                  its charts, from result.json
```

- A record never changes after its run. The results are kept in `judgings/`, one folder per judging, beside the records, so a record can be judged again by a new evaluator without running the model again ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]). An analysis kept from an analysis manifest is in `analyses/`, beside them; `analysis.py --tables` keeps nothing. `runs/charts.html` is an index of every kept analysis's charts.
- All the repeats of one case are at `runs/<experiment>@<version>/*/*/<case>@<version>/`, and those of one arm at `<arm>/*/<case>@<version>/`, so they can be read side by side with no index. A judging's result files follow the same `<arm>/<number>` layout.
- `--into` stays for runs started by hand, outside an experiment. A judging can list such records one by one, and it is then kept in `runs/judgings/<judging>@<version>/` ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "Two modes of judging").

A judging is one evaluator set on the records, so each record gets one result file, from the whole set. It holds the run's result and, for each case, each evaluator's result and theirs in common. What is the same for every result of a judging is in its `judging.yaml`: each record's folder, and its arm and repeat, each LLM judge's model config and repeat, and the version of the `evals` code. So the analysis finds a result's arm and repeat there, or in the result file's path.

| Field | What it holds |
|---|---|
| `run` | The run id of the record judged. |
| `result` | The run's result: its cases' in common. |
| `cases` | Case ref -> the case's `result`, its evaluators' in common, and its `judges`. |
| `judges` | Evaluator ref -> its result, on the evaluator's scale (`scale`: verdict, category or number). A verdict evaluator's has a `result`; a deterministic one's has `checks`, each check's `result` and `detail`, and an LLM judge's has a `note` when it fails, and `repeats`, each repeat's `result` and `note`, when it is asked more than once. A category evaluator's has `items`, each item's category; a number evaluator's has `values`, each value in its unit. An evaluator that judges the answer part by part has `items`, one for each part, such as a question. |

Every verdict is PASS, FAIL, NOT JUDGEABLE or NOT APPLICABLE; a category or a number that can't be given is NOT JUDGEABLE or NOT APPLICABLE. A verdict of several parts follows one rule: FAIL if any part fails; else NOT JUDGEABLE if any part is; else PASS, unless every part is NOT APPLICABLE.

### How the repeats are compared

Built on 2025-11-25, in [analysis.py](../../evaluation/evals/analysis.py). The short account is [[docs/evaluation/analysis|analysis: how it works]]; this section only joins this page's words to that page's. Analysis reads the result files of the judgings it names, and sums the results up in a fixed order:

- **By arm, case and evaluator: a case summary.** How many repeats pass, such as "3 of 3" for the baseline and "1 of 3" for the candidate, and whether they agree: all pass, all fail or mixed. For a deterministic evaluator, also by check.
- **Within an arm: a measurement.** How many cases are all pass, all fail or mixed. The mixed cases are the spread. pass^k is the share of cases that are all pass, and it is printed only from 20 cases.
- **Between arms: a comparison,** by a rule the analysis manifest names before the runs. The one rule built, `ranges@1`, is the rule of the sandbox of [evaluation-concepts.html](evaluation-concepts.html): a case changed when the repeats of each arm all agree and the two arms disagree. A case that is mixed in either arm is "within the spread".
- **Against what the experiment expects: conditions and a conclusion,** from an analysis manifest that has conditions.

An LLM judge's own repeats on one trace are not compared here: they are in its result, and a result they disagree on is NOT JUDGEABLE.

### What was built

Four steps, all built on 2025-11-25.

1. **The experiment's kind of file:** an `Experiment` Shape in `execution/runner/src/runner/domain.py`, with an arm's name as a type, read from `evaluation/experiments/<id>/<version>.yaml`. Then `artifacts/file-schemas/` is generated again (`task runner:schemas`).
2. **The record:** `RunRecord` gets `repeat` (the experiment, the arm and the number), none for a run started by hand, and `run_once` takes it. Later the same day the record was grouped (`repeat`, `sut`, `execution`) and given its times ([[docs/evaluation/run-model|the run model]]).
3. **The command:** `runner experiment <ref>`, with `prepare` and `run_once` moved to `execution/runner/src/runner/experiment.py`, planning every arm before waking any model. The records of one experiment are a `Records` of their own, on `runs/<experiment>@<version>/`.
4. **The results:** the checks in `evaluation/` make one result for each check, with `passed`, `check` and `detail`. Each checks file is now a deterministic evaluator with a version, whose checks give its result, written with the other evaluators' in one result file for each run, in a judging made from a judging manifest ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]]). First built the same day as one result for each criterion, then as these result files (`evals@0.5.0`).

### What was put aside

- **Arms made from a baseline and `vary`,** the design of 2025-11-05 ("The experiment", above). One slot would be changed by construction, but each arm's run manifest would exist only in memory, and its record's `manifest:` would name a ref no file holds.
- **A script in `evaluation/` that starts the runs:** `evaluation/` would then execute as well as judge, and the line between the two stages would run through one script.
- **The repeats inside one record**, as `<case>@<version>/<repeat>/<phase>.md`: every check in `evaluation/` and the capture contract would have to know about repeats, and a run manifest would no longer mean one run ([[docs/adr/0001-running-one-plan-several-times|ADR 0001]], "Alternatives considered").
- **A count for each case:** a summary over the cases would then weigh some cases more. A test set of the cases to run more often, in an experiment of its own, does the same and keeps one count.
- **The results inside each record's folder**, as `<run id>/labels/`: the record would change after its run.

## Related practice

| Where | Their words | Ours |
|---|---|---|
| Design of experiments | factor, level, replicate, control | the slot, its refs, repeat, baseline |
| A/B tests and clinical trials | arm, control | arm, baseline |
| MLflow | an experiment holds runs | the same split |
| Weights & Biases | a sweep over parameters | Sweep, one slot at a time |
| Inspect AI, lm-evaluation-harness | a task run for each model, scored by scorers | an arm for each model config, its case traces judged by evaluators |
| Inspect AI | epochs | repeats |
| τ-bench ([[#^yao-2024\|Yao et al. 2024]]) | trials, pass^k | repeats, pass^k |

## Not built, and in what order

The execution of an experiment, its judging and its analysis are built (step 3). The rest is not. The order, each step only when the user asks for it:

1. The records keep what they are missing ([[docs/evaluation/run-model#The capture contract: what a record holds|the run model]], "Not in the contract yet"). Without it, no comparison can tell chance from a change. In this order:
    1. **For each phase:** the model id the server reports, the tokens and the stop reason. This needs `ask_model` to return more than the answer's text. How long each phase waited for its answer is kept since 2025-11-25 (`execution.phases` in `run.yaml`).
    2. **The serving stack:** the versions of vLLM, the GPU, Ollama or the Claude Code CLI.

    The Git commit is left to a production system ([[docs/backlog-production|the production backlog]]): here a version is unique by hand ("Decided on 2025-11-25", below). A digest beside each ref is kept since 2025-11-26 (`runner@0.8.0`), so a version edited in place shows.
2. `runner compare <record> <record>`: what differed in `run.yaml`, then for each case and phase whether the message and the answer are the same (not now).
3. The experiment: its kind of file, its runs and its folder. Built on 2025-11-25 (`runner experiment`), and its judging (`evaluation/evals/judging.py`) and its analysis (`evaluation/evals/analysis.py`) the same day. See "The experiment file, its runs and its results".

## Decided on 2025-11-25

- **How many repeats:** 3 for each arm to start with. If the 3 repeats give the same result on every case and evaluator, the spread is small and 3 is enough. A case whose repeats disagree, such as 2 of 3 passing, needs 5 to 10: put those cases in a test set of their own and run it as an experiment of its own, with a larger `repeat`. Baseline 3 of 3 against candidate 0 of 3 is a clear change; 2 of 3 against 1 of 3 may be chance, and says nothing yet. A scripted model needs 1, since it gives the same answers every time. Each repeat is a whole run of the test set, so 3 repeats of 2 arms are 6 runs.
- **No seed:** a repeat sends no seed. The same seed every time could make the repeats come out the same and hide the spread they are run to measure. Claude Code takes no seed, so this applies to vLLM and Ollama only.
- **Arms are files:** each arm is a run manifest that exists as a file, named by ref in the experiment's `arms` ("The experiment file", above). Each record's `manifest:` then names a file anyone can read.
- **One slot for each experiment:** a slot is a ref of a run manifest that the arms of an experiment may differ in: `system`, `model` or `testset` (`Slot` in `execution/runner/src/runner/domain.py`). The environment is no slot: every arm names the same one (`check_arms` in `execution/runner/src/runner/experiment.py`). Two arms that differ in two slots, such as `je-understanding@3.4` with Haiku against `je-understanding@3.3` with Sonnet, is refused: if it does better or worse, nothing can say whether the system or the model made the difference. A grid, every combination of two changes (2 systems × 2 models, so 4 arms), is refused for the same reason. To test both changes, run two experiments.
- **The records' layout:** `runs/<experiment>@<version>/<arm>/<number>/`, which replaced `<run id>/` later the same day. The path says which repeat a record is, so a person reads the traces of one arm side by side, and a repeat that didn't run is a number with no folder. The run id stays the record's key: it is in `run.yaml` and in every result file, and a record is found by it wherever its folder is (`Records.get`). A record is never overwritten (E5 in [[docs/evaluation/experiment-guarantees|experiment guarantees]]): one version of an experiment runs once. A run manifest's ref can't name a record, since one manifest runs many times. `--into` stays for runs started by hand, outside an experiment.
- **A record holds the run's provenance:** everything the run used and where each part came from, so that its circumstances can be traced from the record alone ([[docs/evaluation/experiment-guarantees|experiment guarantees]], "What a run depends on"). Today `run.yaml` holds the ref of every artifact, and since 2025-11-26 the digest beside each (E4). Some circumstances aren't in the record yet, such as the model id the server reports; they are in "Not built, and in what order", step 1.
- **A version is unique by hand:** whoever changes an artifact a run uses (the system, a prompt, a schema, the model config, the test set, a case) gives it a new version, and never edits a version in place. The same holds for the code: a change to the engine or the runner gets a new version of its package (`version` in `execution/engine/pyproject.toml` or `execution/runner/pyproject.toml`), which the record names as `engine` and `runner`. So in this prototype a ref names one content, and a record's refs are enough to say what ran, with nothing committed to Git first. Since 2025-11-26 every record keeps a content digest beside each ref, so a version edited in place shows; refusing it with code, and a Git commit in every record, are left to a production system ([[docs/backlog-production|the production backlog]]).
- **Which arm the analysis compares with:** the arm named by the field `baseline` of the analysis manifest. The runner gives no arm's name a meaning, and an experiment that compares no arms needs no baseline.
- **The evaluation stage is two stages,** analysis and finding. The analysis sums the results up and, from an analysis manifest's conditions, gives the conclusion, one of four answers: supported, contradicted, inconclusive and undetermined. An experiment that expects nothing has no conclusion. Its result, like every experiment's, is a finding in words, written by a person ([[docs/evaluation/analysis|analysis: how it works]]).

## Open

- **Waking the model once for an experiment:** done for each arm by `make_ready` ([[docs/adr/0001-running-one-plan-several-times|ADR 0001]]). A Pod stopped, or a serverless endpoint gone cold, between repeats is met again by a later run.
- **The names:** experiment, arm and baseline. Repeat is proposed above, for the count and for each run. Closed on 2025-11-26: [[docs/evaluation/evaluation-concepts|the evaluation concepts]] define all four, and the code uses them (`Experiment`, `arms`, `Repeat`, and `baseline` in an analysis manifest).
- **Running the missing repeats** of an experiment that stopped halfway, into the folder it already has.
- **Check across environments:** every arm must name the same environment, and the environment is no slot, so an experiment can't yet compare two environments.
- **A grid of two changes:** refused on 2025-11-25 "for the same reason" as two arms that differ in two slots. The reason doesn't carry over. Two arms that differ in two slots can't say which slot made the difference. A grid of every combination, 2 systems × 2 models, can, and it also shows whether the change of system helps on both models ([[#^czitrom-1999|Czitrom 1999]]). What a grid costs is runs: 4 arms where 2 experiments of 2 arms share nothing. To decide again when a claim has to hold on two models.
- **The question written in the goal template:** object of study, purpose, quality focus, perspective and context, in place of one sentence ("The basis in empirical research methods"). It would say what an experiment is about, the system, an evaluator or the runner, before it runs. Closed in part: every experiment file writes its question in the five parts, as comments above `question`, which stays one sentence; no code reads the parts.
- **Repeat is two purposes under one name:** with a scripted model it tests the runner, and with a live model it describes the system's answers.
- **The order of the runs isn't randomized:** the arms take turns in a fixed order, and the cases run in the test set's order.
- **How many repeats:** 3 is a starting count with no reason behind it. The reason the sources ask for is that the summaries stop changing as repeats are added.
- **A person's results on some traces,** which every source on LLM judges asks for, and which nothing here has yet.
- **A Check needs a smallest difference that counts,** stated before the runs, and enough cases and repeats to see one that size ("What each purpose can't tell").
- **The two purposes with no name:** "did anything that worked break?" and the baseline run again later. The first is run as a Compare that expects `not worsened` on everything. The second has no experiment yet.
- **The decision an experiment is for:** the evaluation framework starts every question from a decision, and the experiment file holds only the question ("The basis in our evaluation framework").
- **A test set for each purpose:** one case serves Observe, Repeat and the planned Compare, and the answer with planted faults is from the same case. The framework asks for a set for each purpose.
- **What goes back to the framework,** closed on 2025-11-25: it had no word for the spread, for an experiment and its arms, or for the rule that turns measurements into a finding, and this project stretched NOT JUDGEABLE. Written into the framework's notes on 2025-11-25, as the page `grounding-first-project.md` beside the others, and the framework was changed the same day: its evidence model has the repeat, the spread and the experiment, and its page on judgment and findings has a finding rule, which is what this project calls the conditions of an analysis and the conclusion they give. The second table of "The basis in our evaluation framework" sets what the project found beside what the framework says now.
- **NOT JUDGEABLE for an LLM judge whose repeats disagree:** the framework now keeps that apart, as a result with the status `disagreed` (a label, in the framework's word), counted apart from NOT JUDGEABLE. This project still records NOT JUDGEABLE. To decide: a fifth result here, or the difference left as it is.

## References

- Altman, D. G. and Bland, J. M. (1995). [Statistics notes: Absence of evidence is not evidence of absence](https://doi.org/10.1136/bmj.311.7003.485). BMJ 311:485. ^altman-1995
- Atil, B. et al. (2024). [Non-Determinism of "Deterministic" LLM Settings](https://arxiv.org/abs/2408.04667). arXiv:2408.04667. ^atil-2024
- Baltes, S. et al. (2025). Guidelines for Empirical Studies in Software Engineering involving Large Language Models. Submitted 2025, revised 2025. ^baltes-2025
- Card, D., Henderson, P., Khandelwal, U., Jia, R., Mahowald, K. and Jurafsky, D. (2020). [With Little Power Comes Great Responsibility](https://aclanthology.org/2020.emnlp-main.745). EMNLP 2020. ^card-2020
- Chen, L., Zaharia, M. and Zou, J. (2023). [How Is ChatGPT's Behavior Changing over Time?](https://arxiv.org/abs/2307.09009). arXiv:2307.09009. ^chen-2023
- Czitrom, V. (1999). [One-Factor-at-a-Time Versus Designed Experiments](https://doi.org/10.2307/2685731). The American Statistician 53(2):126-131. ^czitrom-1999
- Dwork, C., Feldman, V., Hardt, M., Pitassi, T., Reingold, O. and Roth, A. (2015). [The reusable holdout: Preserving validity in adaptive data analysis](https://cis.upenn.edu/~aaroth/reusable.html). Science 349(6248). ^dwork-2015
- Hernandez, J. A. and Colom, M. (2025). [Reproducible research policies and software/data management in scientific computing journals: a survey, discussion, and perspectives](https://doi.org/10.3389/fcomp.2024.1491823). Frontiers in Computer Science. ^hernandez-2025
- Lakens, D. (2017). [Equivalence Tests: A Practical Primer for t Tests, Correlations, and Meta-Analyses](https://pmc.ncbi.nlm.nih.gov/articles/PMC5502906). Social Psychological and Personality Science 8(4):355-362. ^lakens-2017
- Lee, M. R. and Shen, M. (2018). [Winner's Curse: Bias Estimation for Total Effects of Features in Online Controlled Experiments](https://researchr.org/publication/LeeS18-14). KDD 2018, pages 491-499. ^lee-2018
- Miller, E. (2024). [Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations](https://arxiv.org/abs/2411.00640). arXiv:2411.00640. ^miller-2024
- Panickssery, A., Bowman, S. R. and Feng, S. (2024). [LLM Evaluators Recognize and Favor Their Own Generations](https://arxiv.org/abs/2404.13076). arXiv:2404.13076. ^panickssery-2024
- Recht, B., Roelofs, R., Schmidt, L. and Shankar, V. (2019). [Do ImageNet Classifiers Generalize to ImageNet?](https://proceedings.mlr.press/v97/recht19a.html). ICML 2019. ^recht-2019
- Sclar, M., Choi, Y., Tsvetkov, Y. and Suhr, A. (2023). [Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design](https://arxiv.org/abs/2310.11324). arXiv:2310.11324. ^sclar-2023
- Shadish, W. R., Cook, T. D. and Campbell, D. T. (2002). Experimental and Quasi-Experimental Designs for Generalized Causal Inference. Houghton Mifflin. ^shadish-2002
- Shankar, S., Zamfirescu-Pereira, J. D., Hartmann, B., Parameswaran, A. G. and Arawjo, I. (2024). [Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences](https://arxiv.org/abs/2404.12272). arXiv:2404.12272. ^shankar-2024
- Simmons, J. P., Nelson, L. D. and Simonsohn, U. (2011). [False-Positive Psychology: Undisclosed Flexibility in Data Collection and Analysis Allows Presenting Anything as Significant](https://doi.org/10.1177/0956797611417632). Psychological Science 22(11). ^simmons-2011
- Treude, C. and Storey, M.-A. (2025). Generative AI and Empirical Software Engineering: A Paradigm Shift. ^treude-2025
- Trochim, W. M., Donnelly, J. P. and Arora, K. (2016). Research Methods: The Essential Knowledge Base. Cengage Learning. ^trochim-2016
- Tukey, J. W. (1980). We Need Both Exploratory and Confirmatory. The American Statistician 34(1):23-25. ^tukey-1980
- Wohlin, C., Runeson, P., Höst, M., Ohlsson, M. C., Regnell, B. and Wesslén, A. (2024). Experimentation in Software Engineering, second edition. Springer. ^wohlin-2024
- Yao, S., Shinn, N., Razavi, P. and Narasimhan, K. (2024). [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045). arXiv:2406.12045. ^yao-2024
