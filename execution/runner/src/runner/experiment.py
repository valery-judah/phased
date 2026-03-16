"""Running a run manifest once or several times, and an experiment: every arm, each `repeat` times.

`runner run` runs a manifest once (cli.start): `prepare` plans the run and wakes the model, and
`run_once` runs it, with a new run id and record. `run_once` can be called again on what `prepare`
made, as many times as needed, and the model is woken once (docs/adr/0001-running-one-plan-several-
times.md).

`runner experiment` runs an experiment (cli.conduct, `run_experiment`). Its arms are checked
(`check_arms`), every arm is planned before any model is woken, each arm's model is woken once,
and the arms take turns: the first repeat of each, then the second of each.
Each repeat is one run of `run_once`, with its own run id and its own record, in
runs/<experiment>@<version>/<arm>/<number>/ (files.Records.repeat). The first run that fails
stops the experiment, and the records made so far are kept
(docs/evaluation/experiment-model.md, "Who carries out the execution").
"""

from __future__ import annotations

import sys
import time
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from artifacts import Invalid, ModelRef, Name, Ref
from phased import PhaseId

from runner.domain import ANALYSES, JUDGINGS, Experiment, RecordName, Repeat, RunId, RunManifest, Slot
from runner.files import CaptureIncomplete, Environment, Records, answer_extension
from runner.model import AskModel, ModelFor, ready
from runner.run import Plan, run


@dataclass(frozen=True)
class Prepared:
    """A run manifest planned in its environment, with its model ready: all a run needs but its id
    and its record. It can be run more than once (`run_once`)."""

    env: Environment
    plan: Plan
    model_for: ModelFor


def prepare(env: Environment, manifest: RunManifest) -> Prepared:
    """Get `manifest` ready to run in `env`, the environment it names, in the order that costs least
    when something is wrong. First the run is planned: every file the manifest names is read and
    checked, and each case is checked against the system. Only then is the model made ready
    (`make_ready`). Invalid if `env` isn't the environment the manifest names."""
    names(env, manifest)
    return make_ready(env, env.plan(manifest))


def names(env: Environment, manifest: RunManifest) -> None:
    """Invalid unless `manifest` names `env`, the environment it is run in."""
    if env.name != manifest.environment:
        raise Invalid(f"run manifest {manifest.ref} names environment {manifest.environment}, not {env.name}")


def make_ready(env: Environment, plan: Plan) -> Prepared:
    """`plan`, with its model made ready (model.ready, which chooses it by the config and wakes a
    live one). An experiment plans every arm first, then makes each one ready."""
    with waking(plan.manifest.model):
        model_for = ready(plan.model, env, plan.max_tokens)
    return Prepared(env, plan, model_for)


def run_once(
    prepared: Prepared, records: Records, into: RecordName | None = None, repeat: Repeat | None = None
) -> RunId:
    """Run `prepared` once, as a new run with its own id, keeping its record in `records`. A run
    started by hand has no `repeat`, and its record is in <records>/<into>/, or in
    <records>/<run id>/ if `into` is None. A repeat of an experiment is in <records>/<arm>/<number>/
    (Records.repeat), and its record says which repeat it is. Return the run's id, or raise what
    stopped the run.

    The plan, the run's id, who answers and the record go to `run`, which executes each case and
    keeps its trace there as it goes. A run that fails halfway keeps what it reached. Once the run
    completes, its record is checked against its capture contract (Records.capture): a completed
    run whose record lacks anything fails (CaptureIncomplete). What the terminal is told along the
    way is below: `waking`, `starting` and `progress`."""
    plan = prepared.plan
    run_id = RunId.new()
    extension = answer_extension(plan.system)
    record = records.repeat(run_id, repeat, extension) if repeat else records.new(run_id, into, extension)
    starting(run_id, plan, record.folder, repeat)
    run(plan, run_id, lambda case: progress(prepared.model_for(case)), record, repeat)
    phases = [phase.id for phase in plan.system.phases]
    capture = records.capture(run_id, phases, extension)
    if not capture.complete:
        lacks = "\n".join(f"  {missing}" for missing in capture.missing)
        raise CaptureIncomplete(f"run {run_id} completed, but its record lacks:\n{lacks}")
    say("  capture: complete")
    return run_id


def check_arms(experiment: Experiment, arms: Mapping[Name, RunManifest]) -> None:
    """Invalid, listing every problem, unless every arm names the same environment, the arms differ
    in one slot at most (system, model or test set), and no two arms run the same refs. So the
    records of two arms differ in one ref, and a difference in their answers comes from that ref or
    from chance. An experiment of one arm passes: its runs differ by chance only. No arm is named
    `judgings` or `analyses`, the folders of the experiment's judgings and analyses beside its arms'
    folders."""
    problems: list[str] = []
    if any(str(arm) == JUDGINGS for arm in arms):
        problems.append(f"an arm is named {JUDGINGS}, the folder of the experiment's judgings")
    if any(str(arm) == ANALYSES for arm in arms):
        problems.append(f"an arm is named {ANALYSES}, the folder of the experiment's analyses")
    environments: dict[Name, list[Name]] = {}
    for arm, manifest in arms.items():
        environments.setdefault(manifest.environment, []).append(arm)
    if len(environments) > 1:
        by_env = "; ".join(f"{env} in {', '.join(map(str, names))}" for env, names in environments.items())
        problems.append(f"the arms name different environments: {by_env}")
    manifests = list(arms.values())
    slots: list[Slot] = list(manifests[0].slots)
    differ = [slot for slot in slots if len({m.slots[slot] for m in manifests}) > 1]
    if len(differ) > 1:
        problems.append(f"the arms differ in {', '.join(differ)}; they may differ in one of system, model and testset")
    seen: dict[tuple[Ref, ...], Name] = {}
    for arm, manifest in arms.items():
        refs = tuple(manifest.slots.values())
        if refs in seen:
            problems.append(f"arms {seen[refs]} and {arm} run the same system, model and testset")
        seen.setdefault(refs, arm)
    if problems:
        raise Invalid(f"experiment {experiment.ref}:\n" + "\n".join(f"  {p}" for p in problems))


def run_experiment(
    env: Environment, experiment: Experiment, arms: Mapping[Name, RunManifest], records: Records
) -> tuple[RunId, ...]:
    """Run every arm of `experiment` `repeat` times in `env`, keeping each run's record in
    `records`, and return the runs' ids in the order they ran. `arms` are the arms' run manifests,
    read and checked (`check_arms`). Every arm is planned before any model is woken, so a mistake in
    the last arm's files fails before the first arm's model wakes. Then each arm's model is woken
    once for all its repeats, and the arms take turns, so a change in the serving during the
    experiment falls on every arm alike. The first run that fails stops the experiment: its record
    and every record before it are kept, and the repeats not run are named."""
    for manifest in arms.values():
        names(env, manifest)
    plans = {arm: env.plan(manifest) for arm, manifest in arms.items()}
    prepared = {arm: make_ready(env, plan) for arm, plan in plans.items()}
    repeats = [
        Repeat(experiment=experiment.ref, arm=arm, number=n) for n in range(1, experiment.repeat + 1) for arm in arms
    ]
    ran: list[RunId] = []
    for i, repeat in enumerate(repeats):
        try:
            ran.append(run_once(prepared[repeat.arm], records, repeat=repeat))
        except BaseException:
            left = ", ".join(f"{r.arm} {r.number}" for r in repeats[i + 1 :]) or "none"
            say(f"experiment {experiment.ref} stopped at arm {repeat.arm}, repeat {repeat.number}; not run: {left}")
            raise
    return tuple(ran)


# What the runner says on stderr while a run gets ready and runs; stdout is kept for the result.


def say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


@contextmanager
def waking(model: ModelRef) -> Generator[None]:
    """Say the model is being made ready, and how long it took.
    A serverless endpoint's cold start takes minutes."""
    started = time.monotonic()
    say(f"model {model} ...")
    yield
    say(f"  ready after {time.monotonic() - started:.0f}s")


def starting(run_id: RunId, plan: Plan, folder: Path, repeat: Repeat | None = None) -> None:
    """Say which run starts, what it runs and where its record is kept."""
    m = plan.manifest
    which = f"arm {repeat.arm}, repeat {repeat.number}, " if repeat else ""
    say(f"run {run_id}: {which}{m.ref}, {m.system} on {m.testset}, model {m.model}")
    say(f"  into {folder}")


def progress(ask_model: AskModel) -> AskModel:
    """The same model, saying each phase as it starts and finishes: seconds and answer size."""

    def ask(phase: PhaseId, prompt: str, message: str) -> str:
        started = time.monotonic()
        say(f"  {phase} ...")
        answer = ask_model(phase, prompt, message)
        say(f"  {phase} done in {time.monotonic() - started:.0f}s, {len(answer):,} chars")
        return answer

    return ask
