"""A run, an execution run: the process of running a system on every case of a test
set, as a run manifest says. It only executes: its record says what happened, never
whether it was right, and judging it comes after (docs/evaluation/evaluation-concepts.md).
Nothing here reads or writes files.

A run goes like this. The run manifest says what to run, by name. The plan (`Plan`) is the same,
with every name looked up, read and checked. The run (`run`) carries out the plan, one case
execution after another (`execute_case`), phase by phase. Its record is kept as it goes, by a
Recorder, which is told each case's trace as the engine reports each phase.

`run` is handed four things: the plan, with each case already read against the system by the
engine, so a case that doesn't fit never gets this far; the run's id, made for this run alone; who
answers each case (`model.ready` makes it from the model config); and the Recorder. It doesn't know
where any of these came from, or where the run's record is kept: experiment.py puts them together
(files.Environment.plan, files.Records, runs/<record>/).
"""

from __future__ import annotations

import platform
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Protocol

import phased
from artifacts import CaseRef, PackageRef, PromptRef
from phased import Answered, PhaseId, System

from runner.domain import SUT, Case, Digests, Ended, Execution, ModelConfig, Repeat, RunId, RunManifest, RunRecord
from runner.model import AskModel, ModelFor, ModelTimedOut

ENGINE = PackageRef.of("phased", version("phased"))
RUNNER = PackageRef.of("runner", version("runner"))
PYTHON = PackageRef.of("python", platform.python_version())


@dataclass(frozen=True)
class Plan:
    """What a run will do, worked out and checked before it starts: the run manifest, and each file
    it names, read and checked (files.Environment.plan), every prompt included. The system and every
    case were read by the engine (`phased`). Making a plan wakes no model and writes nothing, so a
    mistake in any file costs seconds. A run reads no file of its own, since all it needs is here.
    The one exception is a scripted model: it reads each case's answers from the registry as the run
    reaches that case (model.ready, files.Environment.scripted_answers), so a missing answer is
    found late. One plan can be run more than once.

    Not here, and handed to `run` beside it: the model itself, woken only once the plan is known to
    be right, and the Recorder.
    """

    manifest: RunManifest
    system: System
    model: ModelConfig
    """Which model answers, and with what settings."""
    cases: tuple[Case, ...]
    """Every case of the test set, in the order they run."""
    prompts: Mapping[PromptRef, str]
    """The text of every prompt the system names, by ref, read when the plan was made."""
    digests: Digests
    """What each ref named when the plan was made, and the code that runs it, for the record."""

    @property
    def max_tokens(self) -> dict[PhaseId, int]:
        """Phase id -> the most the model may write for that phase,
        where the system says (`max_output_tokens`)."""
        phases = self.system.phases
        return {p.id: p.max_output_tokens for p in phases if p.max_output_tokens is not None}

    def read_prompt(self, ref: PromptRef) -> str:
        """A prompt the system names, from the plan. The engine asks for each one
        by ref, as its phase starts."""
        return self.prompts[ref]

    def record(self, run_id: RunId, started: datetime, repeat: Repeat | None = None) -> RunRecord:
        """What the record of run `run_id` says as the run begins, at `started`: which repeat of an
        experiment it is (none for a run started by hand), the ref of every artifact, the digest
        beside each, and `running`."""
        manifest = self.manifest
        return RunRecord(
            run=run_id,
            manifest=manifest.ref,
            repeat=repeat,
            sut=SUT(system=manifest.system, model=manifest.model, engine=ENGINE, environment=manifest.environment),
            testset=manifest.testset,
            cases=tuple(case.ref for case in self.cases),
            runner=RUNNER,
            python=PYTHON,
            digests=self.digests,
            execution=Execution(status="running", started=started),
        )


class Recorder(Protocol):
    """Where a run is kept while it runs: what runs, before the first case; each case's trace,
    phase by phase, as soon as each phase is answered; and how the run ended. A run that stops
    halfway keeps what it reached, and says what stopped it."""

    def begin(self, record: RunRecord) -> None:
        """The run starts: the ref of every artifact it uses."""
        ...

    def answered(self, case: CaseRef, phase: PhaseId, sent: str, answer: str, seconds: float) -> None:
        """One phase of one case, for the case's trace: the message sent to the model, after the
        phase's prompt, and what the model answered, after `seconds`."""
        ...

    def end(self, status: Ended, at: datetime) -> None:
        """The run ends, at `at`: the record says how, `completed` once every case ran."""
        ...


@dataclass
class Kept:
    """A run kept in memory: a Recorder for a caller that wants the run back rather than files."""

    record: RunRecord | None = None
    """What the run says it runs, and its execution status; None until it begins."""
    sent: dict[CaseRef, dict[PhaseId, str]] = field(default_factory=lambda: {})
    """Case -> phase id -> the message sent to the model."""
    answers: dict[CaseRef, dict[PhaseId, str]] = field(default_factory=lambda: {})
    """Case -> phase id -> the answer."""

    def begin(self, record: RunRecord) -> None:
        self.record = record

    def answered(self, case: CaseRef, phase: PhaseId, sent: str, answer: str, seconds: float) -> None:
        if self.record is None:
            raise ValueError("a phase is answered before the run began")
        self.record = self.record.answered(case, phase, seconds)
        self.sent.setdefault(case, {})[phase] = sent
        self.answers.setdefault(case, {})[phase] = answer

    def end(self, status: Ended, at: datetime) -> None:
        if self.record is None:
            raise ValueError("a run ends before it began")
        self.record = self.record.ended(status, at)


def run(plan: Plan, run_id: RunId, model_for: ModelFor, recorder: Recorder, repeat: Repeat | None = None) -> None:
    """Carry out `plan` as run `run_id`: execute each case, answered by `model_for(case)`. Report
    the run to `recorder` as it goes, then how it ended. `repeat` says which repeat of an
    experiment the run is, for its record; none for a run started by hand. Whatever stops the run
    halfway is raised again once the record says so."""
    recorder.begin(plan.record(run_id, now(), repeat))
    try:
        for case in plan.cases:
            execute_case(plan, case, model_for(case.ref), recorder)
    except BaseException as stopped:
        recorder.end(how_it_stopped(stopped), now())
        raise
    recorder.end("completed", now())


def now() -> datetime:
    """The time in UTC, to the second, as a record keeps it."""
    return datetime.now(UTC).replace(microsecond=0)


def how_it_stopped(stopped: BaseException) -> Ended:
    """The execution status of a run that `stopped` ended before its last case: Ctrl-C interrupts
    it, the model's timeout times it out, and anything else aborts it."""
    if isinstance(stopped, KeyboardInterrupt):
        return "interrupted"
    if isinstance(stopped, ModelTimedOut):
        return "timed-out"
    return "aborted"


def execute_case(plan: Plan, case: Case, ask_model: AskModel, recorder: Recorder) -> None:
    """One case execution: the engine runs the system on the case's inputs. The engine is handed
    `report`, a link to `recorder`, and tells it each phase as the phase is answered. So the case's
    trace holds what the engine says it did, not what the runner caught on its way to the model.
    The runner times each phase's call to the model, which the engine makes once per phase, and
    tells `recorder` the seconds with the phase."""
    waited: dict[PhaseId, float] = {}

    def timed(phase: PhaseId, prompt: str, message: str) -> str:
        started = time.monotonic()
        answer = ask_model(phase, prompt, message)
        waited[phase] = round(time.monotonic() - started, 1)
        return answer

    def report(step: Answered) -> None:
        recorder.answered(case.ref, step.phase, step.sent, step.answer, waited[step.phase])

    phased.execute(plan.system, case.inputs, plan.read_prompt, timed, report)
