# Modeling experiment executions

Exported from a shared ChatGPT conversation (gpt-6-2-thinking, 2025-11-25). ([[#^openai-2025-experiment-modeling|OpenAI 2025]])

Embedded visuals have been converted to Markdown diagrams and tables.

Related: [Evidence model for AI evaluation](https://valery.tech/ai-engineering/evaluation/framework-v1/evidence-model/); [Evaluation harness and workspace](https://valery.tech/ai-engineering/evaluation/framework-v1/evaluation-subsystem/#harness-and-wider-workspace); [Judgment and findings](https://valery.tech/ai-engineering/evaluation/framework-v1/30-judgment-and-findings/).

## User

How would you start modeling the experiment, for example, we have a dataset with several inputs, one input for example, a test set with several inputs. And we need to run a system under test several times against each of them and collect results. And later we will run, we will evaluate the results, these for example five times. We have run five times. We need to evaluate five times and collect statistics, for example. How would you model this? What with single run is a part of what? Of experiment? Of run? Not run. Run it's like an individual thing

## ChatGPT

I would start by separating **experiment definition, system execution, evaluation, and statistical analysis**. Each has its own lifecycle and produces different data.

The important distinction is that a single system invocation and a single evaluation invocation are independent units of execution.

#### 1. Domain model

```text
Experiment — defines the experiment
 └── Experiment Execution [1:N] — one execution of the plan
      └── Test Case Execution [1:N] — for a specific input
           └── System Run [1:N] — one SUT invocation
                └── Evaluation Run [1:N] — one result evaluation
```

| Entity | Responsibility |
|---|---|
| `Experiment` | Defines the dataset, SUT, evaluators and repetition policy. |
| `ExperimentExecution` | Represents a particular execution of the experiment. |
| `TestCase` | Represents an individual dataset input and optional expected output. |
| `TestCaseExecution` | Groups all system runs for a particular test case within an experiment execution. |
| `SystemRun` | Represents a single invocation of the system under test, producing an output. |
| `EvaluationRun` | Represents a single invocation of an evaluator against a system output, producing scores. |
| `Statistics` | Derived measurements from collected results. |

#### 2. Example

Suppose we have three test cases, five system runs per test case, and five evaluation runs per system output.

| Test cases | System runs per case | Total system runs | Evaluations per system run | Total evaluation runs |
| --- | --- | --- | --- | --- |
| 3 | 5 | 15 | 5 | 75 |

Each input has five system runs, and each system run has five individual evaluation runs.

The experiment configuration could look like this:

```yaml
experiment:
  dataset: test-dataset-v1
  system: system-v2
  repetitions: 5

  evaluation:
    evaluator: evaluator-v1
    repetitions: 5
```

#### 3. Statistical aggregation

I would calculate statistics at three levels.

| Level | What it measures |
|---|---|
| System run | Evaluator consistency across repeated evaluations of the same output. |
| Test case execution | System consistency across repeated invocations for the same input. |
| Experiment execution | Overall system performance across the dataset. |

This separation allows you to distinguish variability introduced by the system from variability introduced by the evaluator.

#### 4. Naming and relationships

I would reserve the term `Run` for an atomic invocation.

```text
Experiment
 └── ExperimentExecution
      └── TestCaseExecution
           └── SystemRun
                └── EvaluationRun
```

One design decision I would make is to allow evaluation runs to be created independently, potentially much later than the system runs. This allows you to change evaluators, repeat evaluations, and compare evaluation methods without invoking the system again.

If `TestCaseExecution` has no independent state, configuration, or lifecycle, it can also be omitted as a persisted entity. It can simply be a logical grouping of system runs by experiment execution and test case.

The core entities would then be `Experiment`, `ExperimentExecution`, `SystemRun`, and `EvaluationRun`.

## User

I think we need to like working backwards. For example, from experiment. An experiment is involves, they also involving the running of evaluator. An evaluator should run for each result we get, for each SUT run. So we, and also this data test set could contain different data inputs. I don't remember how to name it. And we could have set a different N number of runs where each of them

## ChatGPT

I would work backwards from what constitutes a complete **Experiment**. An experiment includes both running the system under test (SUT) and evaluating its outputs.

Let's first establish the terminology.

| Term | Meaning |
|---|---|
| `Dataset` / `TestSet` | A collection of test cases. |
| `TestCase` | An individual input, optionally with an expected output and metadata. |
| `Trial` | One repetition of the experiment for a particular test case, including execution and evaluation. |
| `SUTRun` | A single invocation of the system under test. |
| `EvaluationRun` | A single invocation of an evaluator against a SUT result. |
| `Experiment` | The complete experiment, including all trials and their evaluations. |

I think **Trial** is the entity we were missing in the previous model.

```text
Experiment
 ├── Test Case A
 │    ├── Trial 1
 │    │    ├── SUT Run
 │    │    └── Evaluation [1:N]
 │    └── … Trial N
 │         ├── SUT Run
 │         └── Evaluation [1:N]
 └── Test Case B
      ├── Trial 1
      │    ├── SUT Run
      │    └── Evaluation [1:N]
      └── … Trial N
           ├── SUT Run
           └── Evaluation [1:N]
```

##### Experiment configuration

We could have two independent repetition parameters:

```yaml
experiment:
  dataset: test-set-v1

  sut:
    repetitions: 5

  evaluators:
    - name: correctness
      repetitions: 3

    - name: relevance
      repetitions: 2
```

Each test case produces five trials. Each trial contains one SUT run and five evaluation runs across two evaluators.

##### Cardinality

```text
Dataset
 └── TestCase [1..N]

Experiment
 └── Trial [1..N]
      ├── TestCase (reference)
      ├── SUTRun [1]
      └── EvaluationRun [1..N]
```

The dataset and its test cases exist independently of the experiment and can be reused across experiments.

A `Trial` represents the complete experimental procedure applied once to a particular test case. A `Run` represents an atomic invocation of a component.

I would also avoid introducing `ExperimentExecution` at this stage unless we explicitly need to distinguish a reusable experiment definition from its individual executions.

The next modeling decision is whether the number of trials should be configured globally for the experiment or independently for each test case. The model above supports both.

## User

Maybe even that experiment contains not only of running system and running evaluator, but also comparing that we can, we can in the experiment we can compare to different types, different versions of the SUT, for example, with some change. And we need not only run evaluators, we need to compare the results of these evaluators as well as maybe binary judges, statistical judges and other things for the whole output or maybe for a trace of it

## ChatGPT

Then I would model an **Experiment as a complete investigation of a hypothesis**, with multiple system configurations, repeated executions, evaluations, comparisons, and conclusions.

Running the SUT and running evaluators are individual operations within that experiment.

#### 1. Core domain concepts

| Concept | Responsibility |
|---|---|
| `Experiment` | Defines what we investigate and how. |
| `Dataset` | Contains a collection of test cases. |
| `TestCase` | Represents an individual input, expected output and optional context. |
| `Variant` | A particular configuration or version of the SUT. |
| `Trial` | A single repetition for a particular test case and variant. |
| `SUTRun` | An individual invocation of the SUT. |
| `EvaluationRun` | An individual invocation of an evaluator. |
| `Comparison` | Compares results between variants or groups of trials. |
| `Judgment` | Represents a decision based on collected evidence. |

The important new concept is **Variant**. An experiment may have a baseline variant and several experimental variants.

#### 2. Experiment structure

```mermaid
flowchart TD
    E["Experiment: hypothesis and methodology"] --> A["Variant A: baseline SUT"]
    E --> B["Variant B: modified SUT"]
    A --> TA["Trials: per test case × N"]
    B --> TB["Trials: per test case × N"]
    TA --> SA["SUT runs: outputs and traces"]
    TB --> SB["SUT runs: outputs and traces"]
    SA --> EA["Evaluations: scores and observations"]
    SB --> EB["Evaluations: scores and observations"]
    EA --> C["Comparisons and judgments: statistical tests and decisions"]
    EB --> C
```

#### 3. Evaluation targets

I wouldn't restrict evaluators to the final output of a SUT run. An evaluator should have an explicit evaluation target.

| Target | Example evaluation |
|---|---|
| Output | Correctness, relevance, completeness |
| Trace | Execution efficiency, reasoning consistency |
| Span | Individual tool call correctness |
| SUT run | Latency, token consumption, cost |
| Multiple SUT runs | Reproducibility, consistency |
| Multiple variants | Pairwise preference, relative performance |
| Evaluation results | Statistical significance, evaluator agreement |

This suggests a more general abstraction: an evaluator consumes one or more subjects and produces an evaluation result.

#### 4. Evaluators, comparators and judges

I would distinguish these concepts by their responsibilities, although they could share a common execution interface.

| Role | Responsibility | Example |
| --- | --- | --- |
| Evaluator | Measures a property of a subject. | Output → Correctness score: 0.85 |
| Comparator | Measures differences between subjects. | Variant A, Variant B → Difference: +0.12 |
| Statistical test | Assesses the evidence for a hypothesis. | Score distributions → p-value: 0.013 |
| Judge | Makes a decision based on evidence. | Comparisons and statistics → Accept Variant B |

#### 5. Potential experiment definition

```yaml
experiment:
  hypothesis: "The new prompt improves correctness"

  dataset: test-set-v1

  variants:
    - id: baseline
      sut: system-v1
      repetitions: 5

    - id: candidate
      sut: system-v2
      repetitions: 10

  evaluators:
    - name: correctness
      target: output
      repetitions: 5

    - name: tool_usage
      target: trace
      repetitions: 3

  comparisons:
    - metric: correctness
      baseline: baseline
      candidate: candidate

  statistical_tests:
    - metric: correctness
      method: paired_bootstrap

  judges:
    - name: improvement
      type: binary
      criteria:
        minimum_improvement: 0.05
        significance_level: 0.05
```

#### 6. Experiment as a dependency graph

I'm increasingly inclined to model the experiment as a directed acyclic graph (DAG) of operations, rather than a strict hierarchy of entities.

```mermaid
flowchart TD
    T[Test cases] --> A[SUT A runs]
    T --> B[SUT B runs]
    A --> EA[Evaluation runs]
    B --> EB[Evaluation runs]
    EA --> C[Comparisons]
    EB --> C
    A -.-> C
    B -.-> C
    C --> S[Statistical analysis]
    S --> J[Judgment]
```

Dashed lines represent comparisons that operate directly on SUT results without requiring individual evaluations.

This allows an evaluator to consume another evaluator's results, a comparator to consume raw outputs, a judge to consume statistical results, and each operation to have its own repetition policy.

The fundamental abstractions could therefore be:

- `Experiment` — defines the investigation.
- `Variant` — defines an experimental condition.
- `TestCase` — defines an input.
- `Operation` — defines a unit of experimental work.
- `Run` — represents one invocation of an operation.
- `Result` — represents the evidence produced by a run.

I would keep `Trial` as a way of grouping repeated observations for a particular experimental condition and test case.

**The experiment is the boundary of the investigation. The run is the atomic unit of execution. Results form the dependencies between runs.** This model can accommodate additional evaluation and analysis methods without requiring changes to the core experiment model.

## User

At least not the whole experiment should be like this graph, calculations graph. But I think that it could be a part of it at least when we are calculate different statistics, results, compare, maybe introduce thresholds. And how we get the, like the, what is the result of an experiment and the check of hypothesis? So it's kind of, what is it? It's single number or not? What is yes or not?

## ChatGPT

I think we should distinguish **the experimental procedure, the analysis, and the conclusion**. The calculation graph belongs primarily to the analysis part of the experiment.

The result of an experiment is generally a structured set of evidence, accompanied by one or more conclusions about the hypotheses being investigated.

#### 1. Experiment lifecycle

```text
Experimental Design — hypotheses, dataset, variants, methodology
        ↓
Execution — SUT runs, outputs, traces
        ↓
Evaluation — scores, measurements, observations
        ↓
Analysis — statistics, comparisons, thresholds
        ↓
Conclusion — hypothesis decisions and supporting evidence
```

Each part has different responsibilities and different execution semantics. For example, we could change the analysis methodology without repeating SUT runs or evaluations.

#### 2. Hypothesis and decision criteria

Suppose we have a hypothesis:

> The modified SUT improves correctness by at least five percentage points without materially increasing latency.

This hypothesis has multiple decision criteria.

Illustrative experiment results:

| Measurement | Value |
| --- | --- |
| Baseline mean correctness | 76% |
| Candidate mean correctness | 84% |
| Correctness improvement | +8 percentage points |
| Latency increase | +3% |

| Criterion | Result |
| --- | --- |
| Correctness improvement ≥ 5 percentage points | Passed |
| 95% confidence interval lower bound ≥ 5 percentage points | Passed |
| Latency increase ≤ 10% | Passed |

**Hypothesis decision: Supported.**

The hypothesis decision is derived from multiple measurements, statistical calculations and criteria.

#### 3. Analysis as a calculation graph

This is where I would introduce a DAG. Each node consumes existing evidence or previously calculated values and produces a new result.

```mermaid
flowchart TD
    BS[Baseline scores] --> BT[Baseline statistics]
    CS[Candidate scores] --> CT[Candidate statistics]
    BT --> E[Effect size]
    CT --> E
    BT --> CI[Confidence interval]
    E --> T[Threshold check]
    CI --> S[Statistical check]
    T --> D["Decision rule (AND)"]
    S --> D
    D --> H[Hypothesis decision]
```

The graph can contain aggregations, statistical tests, comparisons, arithmetic operations, threshold checks, and logical operators. Individual nodes can produce numbers, distributions, booleans, or structured results.

#### 4. What is the result of an experiment?

I would distinguish four types of results.

| Concept | Example | Value type |
|---|---|---|
| `Observation` | Correctness of an individual output | Number, boolean, structured data |
| `Statistic` | Mean, variance, confidence interval | Number or structured data |
| `CriterionResult` | Improvement exceeds threshold | Boolean or indeterminate |
| `HypothesisResult` | Hypothesis supported by evidence | Decision with supporting evidence |

The `HypothesisResult` could have four possible outcomes:

- `SUPPORTED` — sufficient evidence supports the hypothesis.
- `CONTRADICTED` — sufficient evidence contradicts the hypothesis.
- `INCONCLUSIVE` — insufficient evidence to make a decision.
- `UNDETERMINED` — required measurements or calculations are missing or invalid.

I would avoid restricting it to a boolean because failing to establish a hypothesis does not necessarily establish its opposite.

#### 5. Domain model

I would now structure the experiment around these concepts:

```text
Experiment
 ├── Design
 │    ├── Hypotheses
 │    ├── Dataset
 │    ├── Variants
 │    └── Repetition policies
 │
 ├── Execution
 │    └── Trials
 │         ├── SUT Run
 │         └── Evaluation Runs
 │
 ├── Analysis
 │    ├── Calculation Graph
 │    └── Calculation Results
 │
 └── ExperimentResult
      ├── Findings
      └── HypothesisResults
```

An experiment could investigate multiple hypotheses, each with its own decision criteria, while sharing the same execution data and analysis graph.

**I would make `ExperimentResult` a structured object and `HypothesisResult` a decision object.** An optional overall verdict, such as whether a candidate version should be released, could be calculated from the individual hypothesis results according to a separately defined decision policy.

That also allows us to conduct exploratory experiments that produce findings without requiring any predefined hypothesis or binary decision.

---

If you want, I can:

- Define how to summarize experiment results
- Describe the structure of analysis and conclusion phases
- Explain the role of hypothesis criteria and outcomes

## References

- OpenAI (2025). A ChatGPT conversation with gpt-6-2-thinking, 2025-11-25, shared and exported to this page. ^openai-2025-experiment-modeling
