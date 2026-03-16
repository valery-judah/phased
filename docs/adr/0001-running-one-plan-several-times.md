# ADR 0001: The runner prepares a run once and runs it several times

- **Status:** accepted
- **Date:** 2025-11-24
- **Code:** [experiment.py](../../execution/runner/src/runner/experiment.py) (`prepare`, `make_ready`, `run_once`), [cli.py](../../execution/runner/src/runner/cli.py) (`start`, `conduct`), [files.py](../../execution/runner/src/runner/files.py) (`Records.free`, `Records.experiment`), [test_repeat.py](../../execution/runner/tests/test_repeat.py), [test_experiment.py](../../execution/runner/tests/test_experiment.py)
- **Changed:** 2025-11-25, when `runner experiment` was built ("Changed on 2025-11-25", below)

## Context

`runner run <manifest>` takes one parameter, the ref of a run manifest (`artifacts/run-manifests/<name>/<version>.yaml`). The manifest names the environment, and by ref the system, the model config and the test set. Before this decision one function, `start`, did all of a run in one call: it read the manifest, planned the run, reserved the record's folder, woke the model, ran every case and checked the record against its capture contract.

Two coming needs didn't fit that:

- **A program starts the runs.** Nobody will type the command. An evaluator that checks a hypothesis will start the runs an experiment asks for, then judge their records ([[docs/evaluation/experiment-model|the experiment model]], agreed on 2025-11-05 and not built). It may run on a server later.
- **The same run, several times.** Some questions need one system, in one configuration, run on one test set several times, to see how much a live model's answers vary from run to run. A comparison between two systems means something only where the difference is bigger than that spread. With `start`, each repeat would plan the run again and wake the model again.

## Repeats: what they are for and what they cost

The number of repeats is one of the factors an experiment sets, beside the system, the model config and the test set.

What repeats are for:

- **Reliability between calls.** A live model can answer the same message differently from one call to the next, even at temperature 0, and Claude Code has no temperature setting. Running one plan several times shows how often each answer stays the same. In measurement this is called test-retest reliability. τ-bench measures it as pass^k, the share of tasks an agent gets right in all k of k trials, and finds that it falls fast as k grows ([[#^yao-2024|Yao et al. 2024]]).
- **Telling a change from chance.** A difference between two systems means something only where it is bigger than the spread between the repeats of each.
- **Statistics over repeats, later.** With several runs of each case, a check in `evaluation/` can report a mean and its standard error, clustered by case, and resampling answers makes the standard error smaller ([[#^miller-2024|Miller 2024]]). An evaluator that is itself a model needs the same: its verdicts vary too, so it is run several times on the same trace, and how often it agrees with itself is its intra-rater reliability. How often two evaluators, or an evaluator and an auditor, agree is their inter-rater reliability.

What repeats cost:

- **Each repeat is a full run.** Every case and every phase is sent to the model again, so five repeats cost five runs: five times the calls, the time, and the Claude subscription quota, RunPod minutes or Colab compute units.
- **Waking the model once saves only the cold start.** It saves none of the calls.
- **A scripted model has no spread.** Repeating it costs time and shows nothing.
- **How many repeats** trades cost against how small a spread can be seen. A power analysis says whether a planned number of cases and repeats can show a difference of the size the question is about ([[#^miller-2024|Miller 2024]]).

## Alternatives considered

What the runner is handed:

| Option                                                                                          | Why it wasn't chosen                                                                                                                                                                                                                       |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A run manifest's ref only, as before                                                            | An evaluator would have to write a manifest file for every arm of every experiment. The command line keeps this form.                                                                                                                      |
| The refs of the system, the model config and the test set on the command line, with no manifest | It was proposed while it seemed a person would type the command. The experiment model rejects changing a run on the command line, since no file would say what ran. With a program as the caller, the cost of typing three refs goes away. |
| A run manifest plus overrides, such as `--model <ref>`                                          | The manifest's ref would no longer say what ran. The experiment model rejects this for the same reason.                                                                                                                                    |
| A path to a draft manifest                                                                      | A record can't name a draft, and a draft can change after the run.                                                                                                                                                                         |
| A `Plan` made by the caller                                                                     | Planning, with its file reads and checks, would move out of the runner.                                                                                                                                                                    |
| A system or a prompt as content, with no version                                                | The record could name what ran only by storing the content or its hash. It may be needed later, by an evaluator that makes its own variants.                                                                                               |

Where repeats are counted:

| Option | Why it wasn't chosen |
|---|---|
| In the run: `repeat: 5` in the manifest, and one record with five traces for each case | A manifest would no longer mean one run, and every check in `evaluation/` would have to know about repeats. The experiment model rejects it. |
| A count on the command line, such as `--repeat 3` | The reason for the repeats is lost when the terminal closes. The caller that knows the reason is the evaluator. |

## Trade-offs

What the chosen design gives, and what each part costs:

| What it gives | What it costs |
|---|---|
| A run stays one plan, one run and one record, so the runner and its tests stay small. | Grouping runs, counting repeats and working out statistics over them all move to the caller, which doesn't exist yet. Until it does, five repeats are five folders in `runs/` that nothing ties together. |
| Each repeat makes its own run id and its own record folder in `run_once`, so repeats never share a record. | A record name (`into`) can be used once. A caller that passes the same name to two calls of `run_once` gets `RecordTaken` on the second, after the model was woken: `Records.free` is checked only by `start`, before planning. |
| The model is woken once for all the repeats. | A `Prepared` holds a model that was awake when it was made. If a serverless endpoint goes cold between repeats, a later run meets the cold start again. If a Pod is stopped, the later runs fail. |
| All repeats share one plan, read once, so no file can change between them. | The plan is only as fixed as the files it read. A version that was edited in place before the plan was made isn't caught, since the record holds refs and no content hashes. |
| Each repeat is an ordinary record, judged by the checks in `evaluation/` as they are. | Five repeats keep five records on disk, and every statistic has to be worked out by reading them all. |
| `prepare` takes a `RunManifest` value, so an evaluator can make an arm in memory. | The record of such an arm names a manifest ref (`run.yaml`, `manifest:`) that no file holds. Until records also name the experiment and the arm, that ref can't be looked up. |
| Repeats run one after another, so they are easy to follow and to stop. | Five repeats take five times as long as one run. A live endpoint could answer several at once, but that needs a caller that runs plans in parallel. |
| `prepare` and `run_once` live in `runner.cli`, so no module was added. | An evaluator imports from the module that is also the command line, and `run_once` prints its progress to the terminal. |

## Decision

1. A run stays one plan, one run and one record: `run(plan, run_id, model_for, recorder)` doesn't change. How many times a plan runs, and which runs belong together, is decided by the caller.
2. `start` is split into two steps that a caller can use on their own:
    - `prepare(env, manifest) -> Prepared` plans the run (reads and checks every file, and reads every case against the system), then makes the model ready (`model.ready`, which wakes a live endpoint). `Prepared` holds the environment, the plan and who answers each case.
    - `run_once(prepared, into=None) -> RunId` runs it once, with a new run id and a new record, then checks the record against its capture contract.
3. A caller that repeats a run calls `prepare` once and `run_once` as many times as it needs, so the model is woken once for all the repeats.
4. `prepare` takes a `RunManifest` value. The command line reads that value from its file by ref. An evaluator can make an arm of an experiment in memory, as the baseline with one slot changed, without writing a manifest file.
5. `prepare` refuses an environment other than the one the manifest names (`artifacts.Invalid`), so a record can't name one environment after running in another.
6. `start` is what `runner run` calls. It reads the manifest, checks that a record name given with `--into` is free (`Records.free`), then prepares the run and runs it once. A taken name now fails before the run is planned. Before, it failed after planning and before waking the model.

```python
prepared = prepare(env, manifest)               # plan, then wake the model, once
runs = [run_once(prepared) for _ in range(5)]   # five runs, five ids, five records
```

## Consequences

- `runner run` behaves as before, except that a taken `--into` name fails earlier.
- An evaluator can run one arm five times and wake its model once. For a model on a serverless endpoint, that saves a cold start for each repeat.
- Each repeat is an ordinary run, so `evaluation/` judges its record like any other.
- An evaluator imports `prepare` and `run_once` from `runner.cli`, which is also the command line. They can move to a module of their own once the evaluator exists.
- If a server starts runs later, a request can name the system, the model config and the test set by ref, as a manifest does. Refs are small, and the server's deployment file says where its registry is, as `environment` does today.
- `test_repeat.py` checks that one prepared manifest runs three times with the model made ready once, that each of the three records is complete, and that a manifest is refused in an environment it doesn't name.

## Changed on 2025-11-25

The caller this decision waited for exists: `runner experiment <ref>`, in the runner itself ([[docs/evaluation/experiment-model|the experiment model]], "Who carries out the execution"). The program this page calls an evaluator was not built: the evaluators in `evaluation/` judge records, and `evaluation/` starts no run. What changed with it:

- `prepare` and `run_once` moved from `runner.cli` to `runner.experiment`, with what they print to the terminal. `runner.cli` reads the command line and the files, and calls them.
- `prepare` is two steps. `make_ready(env, plan)` wakes the model of a plan that was made already, so an experiment plans every arm before it wakes any model. `prepare` checks the environment, plans, and calls `make_ready`.
- `run_once(prepared, records, into=None, repeat=None)` is told where the record goes: `env.records` for a run started by hand, or the experiment's records, `runs/<experiment>@<version>/` (`Records.experiment`). `repeat` names the experiment, the arm and which repeat it is, and the record holds it (`repeat` in `run.yaml`, with `experiment`, `arm` and `number`), in `runs/<experiment>@<version>/<arm>/<number>/` (`Records.repeat`).
- The capture check after a run reads the phases from the plan's system, in the records the run was kept in.
- An experiment's arms are run manifest files, so the record of every arm names a manifest a file holds. Decision 4, an arm made in memory, is still possible but no caller does it.

`test_experiment.py` checks that two arms run twice each, taking turns, each arm's model woken once, each record in the experiment's folder and naming its arm and repeat; that an experiment may have one arm, of any name but `judgings` and `analyses`; that the arms differ in one slot at most; and that a second run of one experiment version fails. Until the evening of 2025-11-25 it also checked that an experiment had an arm named `baseline`, which every other arm was checked against; that rule went then ([[docs/evaluation/experiment-model|the experiment model]], "The experiment file").

## Open

- **A record doesn't hold what can differ between repeats besides chance:** the model id the server reports, tokens, and the server's or the Claude Code CLI's version ([[docs/evaluation/run-model|the run model]], "Not in the contract yet"). Until it does, a change in serving between two repeats looks like spread. Since 2025-11-25 it holds the run's start and end, and how many seconds each phase waited for its answer (`execution`).
- **Refs aren't checked against content.** Since `runner@0.8.0`, `run.yaml` keeps the digest of each file beside its ref (`digests`), so two runs that read different files under the same ref show it when their records are compared ([[docs/evaluation/run-model|the run model]], "The capture contract"). Nothing compares them by itself, nothing refuses a run that would read a changed file, and nothing checks that a server's registry and this machine's hold the same files: these are left to a production system ([[docs/backlog-production|the production backlog]]).
- **Run ids of runs started in the same second** sort by their random part, so their ids don't keep the order of those repeats.
- **How big a difference has to be to count** should be written in the experiment before its runs, so the evaluator applies a rule fixed in advance. The experiment model says a change counts only where it is bigger than the spread, but not by how much. In part closed on 2025-11-25: an analysis manifest, written before the runs, names the rule that counts a change, `ranges@1`, under which a case changed when every repeat of each arm agrees and the two arms differ ([[docs/evaluation/analysis|analysis: how it works]]). No rule yet says how big a change of a rate has to be.
- **Repeats measure spread only on a live model.** A scripted model gives the same answers every time.
- **The words for statistics over repeats.** This page uses spread, test-retest reliability, pass^k, standard error, and intra-rater and inter-rater reliability for evaluators. Once they are used in code, they go into the evaluation's words ([[docs/evaluation/evaluation-concepts|the evaluation concepts]]).

## References

- Miller, E. (2024). [Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations](https://arxiv.org/abs/2411.00640). arXiv:2411.00640. ^miller-2024
- Yao, S., Shinn, N., Razavi, P. and Narasimhan, K. (2024). [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045). arXiv:2406.12045. ^yao-2024
