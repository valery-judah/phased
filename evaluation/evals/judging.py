"""Judging (docs/evaluation/evaluators/evaluator-requirements.md): a judging manifest,
evaluation/judgings/<name>/<version>.yaml, carried out once on records, by every evaluator of an
evaluator set, artifacts/registry/evaluator-sets/<name>/<version>.yaml. Run from evaluation/evals/:

    task eval:judge -- ap-understanding-sonnet-repeat-checks@1

A judging manifest names its records in one of two ways ("Two modes of judging"). An experiment
names every record of every arm and repeat it ran, and the judging is kept beside them. A list
names records one by one, by their folders in runs/, such as a run started by hand or one repeat
of an experiment, and the judging is kept under its own ref in runs/judgings/:

    runs/<experiment>@<version>/judgings/<judging>@<version>/
      judging.yaml          what was judged, by what, and how the judging ended
      <arm>/<number>.json   the set's result on one run: each case, each evaluator, and in common
    runs/judgings/<judging>@<version>/
      judging.yaml
      <record>.json         the same, for the record in runs/<record>/

It reads and checks every file first, then every record against every evaluator (J5), and judges
only if nothing is wrong. It changes no record (J3). A result file names its run and no arm or
repeat; judging.yaml says which repeat of an experiment each run is, if it is one.

An evaluator is deterministic, code that runs several checks or measures the answer (evaluators.py,
rules.py, measures.py), or an LLM judge, whose file names its prompt by ref (models.py). The set's
entry for an LLM judge names its model config and how many times it is asked about each trace
(`repeat`); a deterministic evaluator judges once. The environment's file,
environments/<name>.yaml, says where the LLM judges' files, their prompts and the evaluator sets
are, as it says where a run's system and prompts are. Each ref is of its kind
(`artifacts.EvaluatorRef`, `EvaluatorSetRef`), and each file is found from its ref's type
(`Environment.path`). A record's run.yaml is read as the runner's RunRecord, and an experiment as
its Experiment.

A judging is never overwritten (J4). A completed judging, or one that is running, is refused. An
interrupted or aborted one is moved beside its folder, to <judging>@<version>.<status>-<started>,
and kept, and the judging starts again. After judging, the result files are read back: each run has
one, with a result for each of its cases and each evaluator of the set (J6).
"""

from __future__ import annotations

import json
import platform
import sys
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

import yaml
from artifacts import (
    CaseRef,
    Digest,
    EvaluatorRef,
    EvaluatorSetRef,
    ExperimentRef,
    Invalid,
    JudgingRef,
    ModelRef,
    Name,
    PackageRef,
    PromptRef,
    SchemaRef,
    Shape,
    SystemRef,
    Version,
    read,
)
from phased import System
from pydantic import Field, field_validator

import measures
import rules
from evaluators import (
    GOLDEN,
    STREAMS,
    UNDERSTANDING,
    UNREADABLE,
    CategoryResult,
    Evaluator,
    EvaluatorResult,
    Gives,
    NumberResult,
    Trace,
    Verdict,
    VerdictResult,
    common,
    misfits,
)
from models import EvaluatorFile, later, model_evaluator
from runner import files
from runner.domain import Repeat
from runner.files import Environment
from runner.model import ModelFailed
from streams import REPO

EVALUATORS: dict[EvaluatorRef, Evaluator] = {
    e.ref: e for e in (STREAMS, UNDERSTANDING, GOLDEN, *rules.EVALUATORS, *measures.EVALUATORS)
}
"""Every deterministic evaluator, by its ref."""
FOLDER = "judgings"
"""The folder that holds judgings: in an experiment's records, beside its arms' folders, and in
runs/, for the judgings of records listed one by one."""
RecordPath = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._@-]*(/[A-Za-z0-9][A-Za-z0-9._@-]*)*$")]
"""A record's folder in runs/: `planted-faults`, a run started by hand, or
`ap-understanding-sonnet-repeat@1/baseline/1`, one repeat of an experiment."""


# The files


class SetEntry(Shape):
    """One evaluator of a set. An LLM judge's entry also names its model config and how many times
    it is asked about each trace; a deterministic evaluator's names neither."""

    evaluator: EvaluatorRef
    model: ModelRef | None = None
    repeat: int | None = None


class EvaluatorSet(Shape):
    """Evaluators that judge records together
    (artifacts/registry/evaluator-sets/<name>/<version>.yaml), as a test set lists the cases a run
    runs on."""

    kind: Literal["evaluator-set"]
    id: Name
    version: Version
    evaluators: Annotated[list[SetEntry], Field(min_length=1)]

    @property
    def ref(self) -> EvaluatorSetRef:
        return EvaluatorSetRef(self.id, self.version)


class JudgingManifest(Shape):
    """What one judging judges (evaluation/judgings/<name>/<version>.yaml), as a run manifest says
    what one run runs."""

    kind: Literal["judging"]
    id: Name
    version: Version
    environment: Name
    """environments/<environment>.yaml: where the cases and the records are. The records must
    name it."""
    records: Annotated[list[RecordPath], Field(min_length=1)] | ExperimentRef
    """An experiment, by ref: every record of every arm and repeat it ran. Or records listed one by
    one, by their folders in runs/. The list comes first, since a ref would read a list as one
    string."""
    evaluators: EvaluatorSetRef
    """An evaluator set."""
    question: str | None = None
    """What the judging asks, when it is its own question, such as one about an evaluator being
    built. A judging of an experiment's records needs none: its question is the experiment's."""

    @field_validator("records")
    @classmethod
    def _listed_once(cls, records: list[str] | ExperimentRef) -> list[str] | ExperimentRef:
        if isinstance(records, list):
            if len(set(records)) != len(records):
                raise ValueError("lists a record twice")
            if any(r.split("/")[0] == FOLDER for r in records):
                raise ValueError(f"runs/{FOLDER}/ holds judgings, not records")
        return records

    @property
    def ref(self) -> JudgingRef:
        return JudgingRef(self.id, self.version)


class CaseResult(Shape):
    """The set's result on one case of a run: each evaluator's, and the verdict evaluators' in
    common. A category or a number evaluator has no result in common, so it is left out of the
    case's."""

    result: Verdict
    judges: dict[EvaluatorRef, EvaluatorResult]
    """Each evaluator's result, in the order of the set."""


class RunResult(Shape):
    """The set's result on one run (<arm>/<number>.json or <record>.json in the judging's folder):
    each case's, and theirs in common. It names the run, and judging.yaml says where its record is
    and which repeat of an experiment it is, if it is one."""

    run: str
    result: Verdict
    cases: dict[CaseRef, CaseResult]
    """Each case's result, in the order of the run's cases."""


class JudgedRun(Shape):
    """One record a judging judged."""

    run: str
    record: str
    """The record's folder: in the experiment's records, or in runs/."""
    system: SystemRef
    repeat: Repeat | None = None
    """None for a run started by hand."""


class Execution(Shape):
    status: Literal["running", "completed", "interrupted", "aborted"]
    started: str
    ended: str | None = None


class JudgingDigests(Shape):
    """What each file a judging read by ref held when the judging was planned: its digest, beside
    its ref (J2), as the runner takes it (runner.files.digest). Every file whose content
    judging.yaml doesn't hold already: it holds all of a judging manifest and of an evaluator set.
    With them, two judgings that name the same refs and the same digests read the same content, and
    a reference edited in place, such as a golden answer, shows (E2 in
    docs/evaluation/experiment-guarantees.md). A record's own files are the run's."""

    judges: dict[EvaluatorRef, Digest] = Field(default_factory=dict[EvaluatorRef, Digest])
    """Each LLM judge's file. A deterministic evaluator is code: its digest is in `code`."""
    prompts: dict[PromptRef, Digest] = Field(default_factory=dict[PromptRef, Digest])
    """The prompt each LLM judge names."""
    models: dict[ModelRef, Digest] = Field(default_factory=dict[ModelRef, Digest])
    """The model config each LLM judge's entry names."""
    systems: dict[SystemRef, Digest]
    """The system of each record, read as the judging is planned, for its output schema."""
    references: dict[CaseRef, dict[str, Digest]]
    """For each case of the records, each reference an evaluator of the set reads that the case's
    folder has, by its name in the folder: bundle.json, events.yaml, answer_key.json,
    golden/golden.json."""
    code: dict[PackageRef, Digest]
    """The source of each package that judged: evals, with evaluation/forward/case_events.py, which
    evaluation/evals/streams.py imports, and evaluation/evals/uv.lock; and the runner, the engine
    and the artifacts library, which judging imports (runner.files.CODE)."""


class JudgingRecord(Shape):
    """judging.yaml: what a judging judged, by what, and how it ended. Its result files are beside
    it."""

    judging: JudgingRef
    environment: Name
    records: list[str] | ExperimentRef
    """A list first, since a ref would write a list as one string."""
    question: str | None = None
    evaluator_set: EvaluatorSetRef
    evaluators: list[SetEntry]
    """The set's entries: each evaluator, and an LLM judge's model config and repeat."""
    runs: list[JudgedRun]
    gives: dict[EvaluatorRef, Gives] = Field(default_factory=dict[EvaluatorRef, Gives])
    """What each evaluator gives, so analysis knows each evaluator's scale (J2). A judging
    written before evals@0.13.0 has none, and each of its evaluators gives verdicts."""
    digests: JudgingDigests | None = None
    """What each file the judging read by ref held. None in a judging from before evals@0.15.0."""
    evals: PackageRef
    python: PackageRef
    execution: Execution


# The environment and the records


def environment(name: Name) -> Environment:
    """The environment `name`, read from environments/<name>.yaml as the runner reads it: where the
    systems, the cases, the records, the LLM judges, the evaluator sets, the model configs and the
    prompts are."""
    file = files.ENVIRONMENTS / f"{name}.yaml"
    if not file.exists():
        raise Invalid(f"no {file}")
    return Environment.of(name)


@dataclass(frozen=True)
class Record:
    """One record, as judging reads its run.yaml."""

    folder: Path
    name: str
    """Its folder, from the experiment's records (`baseline/1`), or from runs/ for a record listed
    one by one (`planted-faults`). Its result file is <name>.json in the judging's folder."""
    run: str
    repeat: Repeat | None
    system: SystemRef
    output: SchemaRef
    """The output schema of the system, from its file in the environment's registry."""
    cases: tuple[CaseRef, ...]

    def traces(self, env: Environment) -> Iterator[Trace]:
        for case in self.cases:
            yield Trace(self.folder, self.system, self.output, case, env.path(case))


def read_record(base: Path, name: str, env: Environment, problems: list[str], want: Repeat | None = None):
    """The record in <base>/<name>/, its run.yaml read as the runner's RunRecord, or None, with what
    is wrong added to `problems`. `want` is the repeat of an experiment it must be, when the
    judging names the experiment."""
    file = base / name / "run.yaml"
    if not file.exists():
        problems.append(f"no {file}")
        return None
    if "sut" not in (yaml.safe_load(file.read_text()) or {}):
        problems.append(f"{file}: a run.yaml of the layout before 2025-11-25, which judging doesn't read")
        return None
    try:
        run = files.read_record(base / name)
    except Invalid as e:
        problems.append(str(e))
        return None
    found = []
    if want is not None and run.repeat != want:
        shown = run.repeat.model_dump(mode="json") if run.repeat else None
        found.append(f"repeat is {shown}, not {want.model_dump(mode='json')}")
    if run.sut.environment != env.name:
        found.append(f"a run in {run.sut.environment}, and the judging is in {env.name}")
    if run.execution.status != "completed":
        found.append(f"the run is {run.execution.status}, not completed")
    system = None
    try:
        system = files.read_file(System, run.sut.system, env.path(run.sut.system))
    except Invalid as e:
        found.append(str(e))
    if system is not None and system.output_format is None:
        found.append(f"{run.sut.system} names no output schema, so no evaluator reads its answers")
    problems.extend(f"{file}: {problem}" for problem in found)
    if found or system is None or system.output_format is None:
        return None
    return Record(base / name, name, str(run.run), run.repeat, run.sut.system, system.output_format, run.cases)


def experiment_records(experiment: ExperimentRef, problems: list[str]) -> list[tuple[str, Repeat]]:
    """Every record an experiment ran, as <arm>/<number> in its records, with the repeat each must
    be. The experiment is read as the runner reads it (files.Environment.experiment)."""
    found = files.local().experiment(experiment)
    if Name(FOLDER) in found.arms:
        problems.append(f"experiment {experiment}: an arm is named {FOLDER}, the folder of the experiment's judgings")
    return [
        (f"{arm}/{number}", Repeat(experiment=experiment, arm=arm, number=number))
        for arm in found.arms
        for number in range(1, found.repeat + 1)
    ]


# The plan


@dataclass(frozen=True)
class PlannedEvaluator:
    """One evaluator of the set, and its entry. An LLM judge also has the ref of its prompt."""

    evaluator: Evaluator
    entry: SetEntry
    prompt: PromptRef | None = None


def find_evaluator(
    entry: SetEntry, where: EvaluatorSetRef, env: Environment, problems: list[str]
) -> PlannedEvaluator | None:
    """The evaluator of `entry`: code, or an LLM judge's file with its prompt and the entry's model
    config. None, with what is wrong added to `problems`. No model is woken here."""
    ref = entry.evaluator
    file = env.path(ref)
    if ref in EVALUATORS:
        if file.exists():
            problems.append(f"{where}: {ref} is both code and {file}")
        if entry.model is not None or entry.repeat is not None:
            problems.append(f"{where}: {ref} is code, so its entry names no model and no repeat: it judges once")
        return PlannedEvaluator(EVALUATORS[ref], entry)
    if not file.exists():
        problems.append(f"{where}: no evaluator is {ref}: none in code, and no {file}")
        return None
    if entry.model is None or entry.repeat is None or entry.repeat < 1:
        problems.append(f"{where}: {ref} is an LLM judge, so its entry names a model and a repeat of 1 or more")
        return None
    written = yaml.safe_load(file.read_text()).get("prompt")
    if isinstance(written, str) and "\n" in written:
        problems.append(f"{where}: {file} holds its prompt; since evals 0.7.0 an LLM judge names its prompt by ref")
        return None
    try:
        found = files.read_file(EvaluatorFile, ref, file)
        config = env.model(entry.model)
    except (Invalid, OSError) as e:
        problems.append(f"{where}: {e}")
        return None
    prompt_file = env.path(found.prompt)
    if not prompt_file.exists():
        problems.append(f"{where}: {ref} names the prompt {found.prompt}, and there is no {prompt_file}")
        return None
    text = env.prompt(found.prompt)
    return PlannedEvaluator(model_evaluator(found, text, later(config, env), entry.repeat), entry, found.prompt)


@dataclass(frozen=True)
class Plan:
    """A judging read and checked: everything it judges, by what, and where it keeps its record."""

    manifest: JudgingManifest
    env: Environment
    evaluator_set: EvaluatorSet
    judges: tuple[PlannedEvaluator, ...]
    records: tuple[Record, ...]
    folder: Path
    digests: JudgingDigests
    """What each file the judging reads by ref held when it was planned."""
    set_aside: Path | None = None
    """Where an interrupted or aborted judging in `folder` is moved before this one starts."""

    @property
    def ref(self) -> JudgingRef:
        return self.manifest.ref


def plan(manifest: JudgingManifest, env: Environment | None = None) -> Plan:
    """The judging of `manifest`, with every file read and every record checked against every
    evaluator (J5). Invalid, listing every problem, if anything is wrong. `env` is the manifest's
    environment, unless a test gives another."""
    env = env or environment(manifest.environment)
    evaluator_set = files.read_file(EvaluatorSet, manifest.evaluators, env.path(manifest.evaluators))
    problems: list[str] = []
    entries = evaluator_set.evaluators
    judges = [j for entry in entries if (j := find_evaluator(entry, manifest.evaluators, env, problems)) is not None]
    if len({entry.evaluator for entry in entries}) != len(entries):
        problems.append(f"{manifest.evaluators} lists an evaluator twice")

    listed: list[tuple[str, Repeat | None]]
    if isinstance(manifest.records, ExperimentRef):
        base = env.records.folder / str(manifest.records)
        listed = [*experiment_records(manifest.records, problems)]
    else:
        base = env.records.folder
        listed = [(name, None) for name in manifest.records]
    records = [r for name, want in listed if (r := read_record(base, name, env, problems, want)) is not None]

    for j in judges:
        for record in records:
            for trace in record.traces(env):
                problems += j.evaluator.problems(trace)
    judging_folder = base / FOLDER / str(manifest.ref)
    set_aside = earlier_judging(judging_folder, problems)
    if problems:
        text = "\n  ".join(dict.fromkeys(problems))
        raise Invalid(f"judging {manifest.ref} can't start:\n  {text}")
    found = digests(env, tuple(judges), tuple(records))
    return Plan(manifest, env, evaluator_set, tuple(judges), tuple(records), judging_folder, found, set_aside)


def digests(env: Environment, judges: tuple[PlannedEvaluator, ...], records: tuple[Record, ...]) -> JudgingDigests:
    """The digest of every file a judging by `judges` of `records` reads by ref, beside its ref,
    and of the code that judges (JudgingDigests)."""
    llm_judges = [j for j in judges if j.prompt is not None]
    references: dict[CaseRef, dict[str, Digest]] = {}
    for record in records:
        for case in record.cases:
            folder = env.path(case)
            names = sorted({name for j in judges for name in j.evaluator.references})
            references[case] = {name: files.digest(folder / name) for name in names if (folder / name).is_file()}
    return JudgingDigests(
        judges={j.evaluator.ref: files.digest(env.path(j.evaluator.ref)) for j in llm_judges},
        prompts={j.prompt: files.digest(env.path(j.prompt)) for j in llm_judges if j.prompt is not None},
        models={j.entry.model: files.digest(env.path(j.entry.model)) for j in llm_judges if j.entry.model},
        systems={r.system: files.digest(env.path(r.system)) for r in records},
        references=references,
        code={evals_version(): evals_source(), **files.CODE},
    )


def earlier_judging(folder: Path, problems: list[str]) -> Path | None:
    """Where the judging in `folder` is moved before a new one starts, if it was interrupted or
    aborted; None if the folder isn't there. A completed judging, or one that is running or has no
    judging.yaml, is kept where it is, and what is wrong added to `problems` (J4)."""
    if not folder.exists():
        return None
    file = folder / "judging.yaml"
    if not file.exists():
        problems.append(f"{folder} is there, with no judging.yaml: move it away to judge again")
        return None
    execution = read(Execution, yaml.safe_load(file.read_text())["execution"], f"{file}: execution")
    if execution.status == "completed":
        problems.append(f"{folder} is there: a judging manifest version is judged once")
    elif execution.status == "running":
        problems.append(f"{file} says running: if no judging is running, move {folder} away to judge again")
    else:
        return folder.with_name(f"{folder.name}.{execution.status}-{execution.started.replace(':', '')}")
    return None


# Judging


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def evals_source() -> Digest:
    """The source of evals, as one digest: its modules, its pyproject.toml and uv.lock, and
    evaluation/forward/case_events.py, which evaluation/evals/streams.py imports. Its tests are left
    out."""
    evals = REPO / "evaluation/evals"
    events = REPO / "evaluation/forward/case_events.py"
    code = [*evals.glob("*.py"), evals / "pyproject.toml", evals / "uv.lock", events]
    return Digest.of_files(REPO, code)


def evals_version() -> PackageRef:
    project = tomllib.loads((REPO / "evaluation/evals/pyproject.toml").read_text())["project"]
    return PackageRef.of(project["name"], project["version"])


def write_record(plan: Plan, execution: Execution) -> None:
    record = JudgingRecord(
        judging=plan.ref,
        environment=plan.env.name,
        records=plan.manifest.records,
        question=plan.manifest.question,
        evaluator_set=plan.manifest.evaluators,
        evaluators=[j.entry for j in plan.judges],
        runs=[JudgedRun(run=r.run, record=r.name, system=r.system, repeat=r.repeat) for r in plan.records],
        gives={j.evaluator.ref: j.evaluator.gives for j in plan.judges},
        digests=plan.digests,
        evals=evals_version(),
        python=PackageRef.of("python", platform.python_version()),
        execution=execution,
    )
    text = yaml.safe_dump(record.model_dump(mode="json", exclude_none=True), sort_keys=False, allow_unicode=True)
    (plan.folder / "judging.yaml").write_text(text)


def result_file(plan: Plan, record: Record) -> Path:
    """The set's result on `record`, <name>.json in the judging's folder: <arm>/<number>.json for a
    record of the experiment the judging names, or <record>.json for one listed by its folder."""
    return plan.folder / f"{record.name}.json"


def judge(plan: Plan) -> None:
    """Every evaluator of the plan on every case trace of its records, each run's result file
    written once its cases are judged. judging.yaml says `running` until the end, then how the
    judging ended. A model that gives no answer stops the judging (runner.model.ModelFailed), and
    the files of the runs judged so far are kept. An interrupted or aborted judging in the folder is
    moved to `plan.set_aside` first."""
    if plan.set_aside is not None:
        plan.folder.rename(plan.set_aside)
    plan.folder.mkdir(parents=True)
    started = now()
    write_record(plan, Execution(status="running", started=started))
    try:
        for record in plan.records:
            cases = {}
            for trace in record.traces(plan.env):
                judges = {j.evaluator.ref: j.evaluator.judge(trace) for j in plan.judges}
                verdicts: list[Verdict] = [r.result for r in judges.values() if isinstance(r, VerdictResult)]
                cases[trace.case] = CaseResult(result=common(verdicts), judges=judges)
            result = RunResult(run=record.run, result=common(c.result for c in cases.values()), cases=cases)
            file = result_file(plan, record)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(result.model_dump_json(indent=2, exclude_none=True) + "\n")
        missing = incomplete(plan)
        if missing:
            raise Invalid("the judging is incomplete (J6):\n  " + "\n  ".join(missing))
    except KeyboardInterrupt:
        write_record(plan, Execution(status="interrupted", started=started, ended=now()))
        raise
    except BaseException:
        write_record(plan, Execution(status="aborted", started=started, ended=now()))
        raise
    write_record(plan, Execution(status="completed", started=started, ended=now()))


def read_result(file: Path) -> RunResult:
    return read(RunResult, json.loads(file.read_text()), str(file))


def listed(refs: Iterable[object]) -> str:
    """Refs, or anything else, as a list for a message: [a@1, b@2]."""
    return f"[{', '.join(map(str, refs))}]"


def incomplete(plan: Plan) -> list[str]:
    """What the result files lack: each run has one, with a result for each of its cases, and for
    each case one for each evaluator of the set, and no other, each on its evaluator's scale (J6).
    """
    problems = []
    judges = [j.evaluator.ref for j in plan.judges]
    gives = {j.evaluator.ref: j.evaluator.gives for j in plan.judges}
    for record in plan.records:
        file = result_file(plan, record)
        if not file.exists():
            problems.append(f"no {file}")
            continue
        found = read_result(file)
        if found.run != record.run:
            problems.append(f"{file} is the result of run {found.run}, not {record.run}")
        if list(found.cases) != list(record.cases):
            problems.append(f"{file} has the cases {listed(found.cases)}, not {listed(record.cases)}")
        problems += [
            f"{file}: {case} has the evaluators {listed(result.judges)}, not {listed(judges)}"
            for case, result in found.cases.items()
            if list(result.judges) != judges
        ]
        problems += [
            f"{file}: {case}, {judge}: {problem}"
            for case, result in found.cases.items()
            for judge, given in result.judges.items()
            if judge in gives
            for problem in misfits(gives[judge], given)
        ]
    return problems


# What the judging found, for the terminal


def not_a_pass(judge: EvaluatorRef, where: str, result: VerdictResult) -> list[str]:
    """The lines that say why a verdict evaluator's result isn't a pass: each of its checks with
    that result, or each of its items that isn't a pass, or its note, and each repeat's when they
    disagree."""
    if result.checks is not None:
        return [
            f"  {c.result}  {judge} {name}, {where}: {c.detail}"
            for name, c in result.checks.items()
            if c.result == result.result
        ]
    if result.items is not None:
        return [
            f"  {i.result}  {judge} {place} ({', '.join(i.about)}), {where}: {i.detail}"
            for place, i in result.items.items()
            if i.result in ("FAIL", "NOT JUDGEABLE")
        ]
    lines = [f"  {result.result}  {judge}, {where}: {result.note}"]
    if result.repeats is not None and len({a.result for a in result.repeats}) > 1:
        lines += [
            f"      repeat {n}: {a.result}" + (f": {a.note}" if a.note else "") for n, a in enumerate(result.repeats, 1)
        ]
    return lines


def shown(value: object) -> str:
    """A number as it is written, without a trailing .0, or a verdict as it is."""
    return f"{value:g}" if isinstance(value, float) else str(value)


def rows_of(judge: EvaluatorRef, gives: Gives, results: list[EvaluatorResult | None]) -> list[tuple[str, list[str]]]:
    """An evaluator's rows of the grid, with a cell for each run: its verdict; or a row for each of
    its numbers; or a row for each of its categories that some run sorts an item into, in the order
    of its set, with how many items each run sorts into it."""
    found = [r for r in results if r is not None]
    if all(isinstance(r, VerdictResult) for r in found):
        return [(str(judge), [r.result if isinstance(r, VerdictResult) else "" for r in results])]
    if all(isinstance(r, NumberResult) for r in found):
        names = list(dict.fromkeys(n for r in found if isinstance(r, NumberResult) for n in r.values))
        return [
            (f"{judge} {name}", [shown(r.values.get(name, "")) if isinstance(r, NumberResult) else "" for r in results])
            for name in names
        ]
    rows = []
    sorted_into = [r for r in found if isinstance(r, CategoryResult) and r.result is None]
    used = {i.category for r in sorted_into for i in r.items.values()}
    for category in [c for c in gives.categories or () if c in used]:
        cells = []
        for r in results:
            if not isinstance(r, CategoryResult):
                cells.append("")
            elif r.result is not None:
                cells.append(r.result)
            else:
                cells.append(str(sum(i.category == category for i in r.items.values())))
        rows.append((f"{judge} {category}", cells))
    return rows or [(str(judge), [r.result or "" if isinstance(r, CategoryResult) else "" for r in results])]


def summary(plan: Plan) -> str:
    """For each case, a grid of each evaluator's result on each run, then every verdict that isn't a
    pass, with why. A number evaluator has a row for each of its numbers, and a category evaluator a
    row for each category, with how many items each run sorts into it."""
    results = [read_result(result_file(plan, record)) for record in plan.records]
    runs = [record.name for record in plan.records]
    judges = [j.evaluator.ref for j in plan.judges]
    gives = {j.evaluator.ref: j.evaluator.gives for j in plan.judges}
    count = len(judges)
    lines = [f"{plan.ref}: {len(results)} runs, {count} evaluator{'s' if count != 1 else ''}"]
    if plan.manifest.question is not None:
        lines.append(f"  question: {plan.manifest.question}")
    lines += [
        f"  {j.evaluator.ref} is an LLM judge: the prompt {j.prompt}, {j.entry.model}, asked {j.entry.repeat} times"
        " on each trace"
        for j in plan.judges
        if j.entry.model is not None
    ]
    lines += [
        f"  {j.evaluator.ref} is reference-based: it compares the answer with {', '.join(j.evaluator.answers)}"
        for j in plan.judges
        if j.evaluator.reference_based
    ]
    cases = list(dict.fromkeys(case for r in results for case in r.cases))
    grids = {
        case: [
            row
            for judge in judges
            for row in rows_of(
                judge, gives[judge], [r.cases[case].judges[judge] if case in r.cases else None for r in results]
            )
        ]
        for case in cases
    }
    width = max(*(len(label) + 4 for rows in grids.values() for label, _ in rows), *(len(str(c)) + 2 for c in cases))
    column = max(len("NOT APPLICABLE"), *(len(run) for run in runs)) + 2
    others = []
    for case in cases:
        lines += ["", f"{case!s:{width}}" + "".join(f"{run:{column}}" for run in runs)]
        for label, row in grids[case]:
            lines.append(f"  {label:{width - 2}}" + "".join(f"{cell:{column}}" for cell in row))
    for run, r in zip(runs, results, strict=True):
        for case, found in r.cases.items():
            for judge, result in found.judges.items():
                if isinstance(result, VerdictResult) and result.result != "PASS":
                    others += not_a_pass(judge, f"{run} {case}", result)
                elif isinstance(result, CategoryResult | NumberResult) and result.note == UNREADABLE:
                    others.append(f"  NOT JUDGEABLE  {judge}, {run} {case}: {result.note}")
    if others:
        tail = ["", "Not a pass:", *others]
    elif any(g.scale == "verdict" for g in gives.values()):
        tail = ["", "Every result is a pass."]
    else:
        tail = ["", "No evaluator of the set gives a verdict: its numbers and categories have no pass."]
    return "\n".join([*lines, *tail, "", f"kept in {plan.folder}"])


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: task eval:judge -- <judging manifest, such as ap-understanding-sonnet-repeat-checks@1>")
        return 2
    try:
        ref = JudgingRef.parse(argv[0])
        judging = plan(files.read_file(JudgingManifest, ref, files.local().path(ref)))
    except (Invalid, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    if judging.set_aside is not None:
        print(f"the unfinished judging in {judging.folder} is moved to {judging.set_aside}")
    try:
        judge(judging)
    except (ModelFailed, Invalid, ValueError) as e:
        print(f"{e}\nthe judging is aborted; its results so far are in {judging.folder}", file=sys.stderr)
        return 1
    print(summary(judging))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
