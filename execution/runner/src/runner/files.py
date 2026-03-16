"""Where things are on disk: one environment (`Environment`) and the records of its runs
(`Records`). This is the only code in the runner that reads the files of a run (its run manifest,
the registries, the cases, the secrets) or writes its record.

An environment's file, environments/<name>.yaml, says where everything is. The runner reads this
machine's, environments/local.yaml (`local`), and a run manifest must name it:

    manifest:  <run_manifests>/<name>/<version>.yaml, an experiment's <experiments>/...
    registry:  <registry>/<name>/<version>.<ext>
               e.g. prompts/streams/3.2.md, models/qwen3.5-4b-ollama/1.yaml
    scripted:  <models>/<name>/<version>/<case>@<version>/<phase>.<ext>
               answers written in advance (.md or .json)
    secrets:   one NAME=value file, read only for the variable a model config names
    case:      <cases>/<name>/<version>/bundle.json
    records:   <runs>/<record>/run.yaml   the run's id; the ref of every artifact; its status
               <runs>/<record>/<case>@<version>/   the case's trace, two files for each phase:
                   <phase>.sent.md          what the phase sent to the model
                   <phase>.md | .json       what the model answered
                                            (.json when the system names an output_format)
               kept by Records; a RecordFolder writes each one as the run goes;
               <record> is the name given with --into, or else the run's id
               <runs>/<experiment>@<version>/<arm>/<number>/   the record of one repeat
                                                               of an experiment, as above

A ref's type says which of these folders its file is in (`Environment.path`): a SystemRef's in
the environment's systems, a CaseRef's in its cases, a RunManifestRef's in its run manifests.

Each file is read as its kind (execution/runner/src/runner/domain.py, or the engine's System) and
checked: artifacts.Invalid if a key is unknown or missing, or if the file says it is another ref
than the one it was read by.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from datetime import datetime
from functools import cache
from importlib import metadata
from pathlib import Path
from typing import Any, Literal, Protocol, TypeVar, overload

import artifacts
import phased
import yaml
from artifacts import (
    AnalysisRef,
    CaseRef,
    Digest,
    ExperimentRef,
    FileRef,
    Invalid,
    JudgingRef,
    ModelRef,
    Name,
    PackageRef,
    PersonResultsRef,
    PromptRef,
    Ref,
    RunManifestRef,
    SchemaRef,
    SystemRef,
    TestSetRef,
    read,
)
from phased import Expected, Inputs, PhaseId, System

from runner.domain import (
    Capture,
    Case,
    Digests,
    Ended,
    EnvironmentFile,
    Experiment,
    ModelConfig,
    RecordName,
    Repeat,
    RunId,
    RunManifest,
    RunRecord,
    ScriptedConfig,
    TestSet,
)
from runner.run import ENGINE, RUNNER, Plan


class RecordTaken(Exception):
    """A record with this name is in runs/ already; a record is never overwritten."""


class NoRecord(Exception):
    """No record in runs/ is of the run asked for."""


class CaptureIncomplete(Exception):
    """A completed run's record lacks what its capture contract asks for."""


class MissingKey(Exception):
    """A key a model config or Pod mode needs is neither in the environment nor the secrets file."""


class Named(Protocol):
    """A file read by its ref, which says which ref it is."""

    @property
    def ref(self) -> Ref: ...


V = TypeVar("V", bound=Named)
AnswerExtension = Literal[".md", ".json"]
"""How a phase's answer file is named on disk: `.json` when the system declares an
`output_format`, `.md` otherwise."""
SCRIPTED_EXTENSIONS: tuple[AnswerExtension, ...] = (".md", ".json")


def answer_extension(system: System) -> AnswerExtension:
    """The file extension for a phase's answer under `system`:
    `.json` with `output_format`, `.md` without."""
    return ".json" if system.output_format is not None else ".md"


REPO = Path(__file__).resolve().parents[4]
ARTIFACTS = PackageRef.of("artifacts", metadata.version("artifacts"))


def _package(folder: Path, *code: Path) -> Digest:
    """A package's source, as one digest: its code and its pyproject.toml, under its folder."""
    return Digest.of_files(folder, [*code, folder / "pyproject.toml"])


ENGINE_FOLDER = Path(phased.__file__).resolve().parent
ARTIFACTS_FOLDER = Path(artifacts.__file__).resolve().parent
RUNNER_FOLDER = REPO / "execution/runner"
CODE: dict[PackageRef, Digest] = {
    ENGINE: _package(ENGINE_FOLDER, ENGINE_FOLDER / "phased.py"),
    RUNNER: _package(RUNNER_FOLDER, *(RUNNER_FOLDER / "src/runner").rglob("*.py"), RUNNER_FOLDER / "uv.lock"),
    ARTIFACTS: _package(ARTIFACTS_FOLDER, ARTIFACTS_FOLDER / "artifacts.py"),
}
"""The source of the code that runs a run, each package's as one digest, taken as the runner
starts: the engine, the runner with the libraries execution/runner/uv.lock locks, and the artifacts
library. A package's own uv.lock is left out where it locks only what its tests run on."""
ENVIRONMENTS = REPO / "environments"
"""environments/<name>.yaml, each an EnvironmentFile. Its paths are relative to the repository
root."""
LOCAL_FILE = ENVIRONMENTS / "local.yaml"
"""This machine's environment."""


@overload
def read_file(kind: type[V], ref: FileRef, path: Path) -> V: ...
@overload
def read_file(kind: Any, ref: FileRef, path: Path) -> Any: ...
def read_file(kind: Any, ref: FileRef, path: Path) -> Any:
    """The file of `ref` at `path`, read as `kind`, which must say it is `ref`. Invalid if there's
    no such file, if it isn't a `kind`, or if it says it is another ref. `kind` is a Shape or, as
    for a model config, a choice of Shapes."""
    where = f"{ref.KIND} {ref} ({_shown(path)})"
    if not path.is_file():
        raise Invalid(f"{where}: no such file")
    return _named(read(kind, _yaml(path), where), ref, where)


def read_record(folder: Path) -> RunRecord:
    """The record in `folder`: its run.yaml read as a RunRecord, the way the runner wrote it.
    Invalid if there's no run.yaml, or if it isn't one, as a record from before `sut` isn't."""
    path = folder / "run.yaml"
    if not path.is_file():
        raise Invalid(f"no {_shown(path)}")
    return read(RunRecord, _yaml(path), f"record {_shown(folder)}")


class Environment:
    """One environment, as its file says (environments/<name>.yaml): where its registries,
    manifests, cases, runs, secrets and machines are, and everything read from them.
    A system and a case's inputs are checked by the engine's types (`phased.System`,
    `phased.Inputs`); everything else by the runner's own kinds. Its runs' records are kept apart,
    by `records`: the one thing here a database could replace without touching what is read."""

    def __init__(self, file: Path = LOCAL_FILE) -> None:
        f = read(EnvironmentFile, _yaml(file), f"environment {_shown(file)}")
        self.name = f.name
        self.registries = {name: REPO / path for name, path in f.registries}
        m = f.manifests
        self.manifests = {
            RunManifestRef.FOLDER: REPO / m.run_manifests,
            ExperimentRef.FOLDER: REPO / m.experiments,
            JudgingRef.FOLDER: REPO / m.judgings,
            AnalysisRef.FOLDER: REPO / m.analyses,
            PersonResultsRef.FOLDER: REPO / m.person_results,
        }
        """The manifests' folders, by the name their refs give (`RunManifestRef.FOLDER`)."""
        self.cases = REPO / f.cases
        self.records = Records(REPO / f.runs)
        self.file_schemas = REPO / f.file_schemas
        self.secrets = REPO / f.secrets
        self.machines = {name: REPO / path for name, path in f.machines}
        """Pod mode's files, by their names in the file: pod, serve."""
        self.state = REPO / f.state.expanduser()
        self.gateway_port = f.gateway_port

    def folder(self, name: str) -> Path:
        """The folder a ref type names (`FileRef.FOLDER`): a registry, the cases, or a kind of
        manifest's folder."""
        if name == "cases":
            return self.cases
        if name in self.manifests:
            return self.manifests[name]
        return self.registries[name]

    def path(self, ref: FileRef) -> Path:
        """Where `ref`'s file is, from its type: je-streams@3.4 as a SystemRef is
        <systems>/je-streams/3.4.yaml. A case's ref names its version folder,
        <cases>/<name>/<version>."""
        return ref.within(self.folder(ref.FOLDER))

    @classmethod
    def of(cls, name: Name) -> Environment:
        """The environment `name`, as environments/<name>.yaml says."""
        env = cls(ENVIRONMENTS / f"{name}.yaml")
        if env.name != name:
            raise Invalid(f"environment environments/{name}.yaml says it is {env.name}")
        return env

    def run_manifest(self, ref: RunManifestRef) -> RunManifest:
        return read_file(RunManifest, ref, self.path(ref))

    def experiment(self, ref: ExperimentRef) -> Experiment:
        return read_file(Experiment, ref, self.path(ref))

    def model(self, ref: ModelRef) -> ModelConfig:
        """The model config: which model answers, where it is, its settings."""
        config: ModelConfig = read_file(ModelConfig, ref, self.path(ref))
        return config

    def key(self, name: str) -> str:
        """The value of the variable `name`: from the environment, or else the secrets file."""
        value = os.environ.get(name) or self.secret(name)
        if not value:
            raise MissingKey(f"{name} is not set: set it, or add it to {_shown(self.secrets)}")
        return value

    def secret(self, name: str) -> str | None:
        """The value of `name` in the secrets file (NAME=value lines), if the file sets it."""
        if not self.secrets.exists():
            return None
        for line in self.secrets.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name:
                return value.strip()
        return None

    def system(self, ref: SystemRef) -> System:
        """The system's manifest, checked by the engine: artifacts.Invalid if it isn't one, or if
        the installed engine doesn't run it. The engine must be the one the system names, or a
        newer version of it."""
        path = self.path(ref)
        where = f"system {ref} ({_shown(path)})"
        system = read_file(System, ref, path)
        if not ENGINE.at_least(system.engine):
            raise Invalid(f"{where} needs the engine {system.engine} or a newer version of it; this one is {ENGINE}")
        return system

    def testset(self, ref: TestSetRef) -> TestSet:
        return read_file(TestSet, ref, self.path(ref))

    def prompt(self, ref: PromptRef) -> str:
        return self.path(ref).read_text(encoding="utf-8")

    def schema(self, ref: SchemaRef) -> dict[str, Any]:
        return _yaml(self.path(ref))

    def case(self, ref: CaseRef, system: System) -> Case:
        """The case, its inputs checked by the engine as they are read against what `system`
        expects: the inputs it names, and the registry schema each must match."""
        path = self.path(ref) / "bundle.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        where = f"case {ref} ({_shown(path)})"
        return Case(ref, read(Inputs, data, where, context=Expected(system, self.schema)))

    def cases_of(self, testset: TestSet, system: System) -> list[Case]:
        """Every case of the test set, read against `system`. Invalid lists every case that doesn't
        fit, so one look shows them all."""
        cases: list[Case] = []
        problems: list[str] = []
        for ref in testset.cases:
            try:
                cases.append(self.case(ref, system))
            except Invalid as e:
                problems.append(str(e))
        if problems:
            raise Invalid("\n".join(problems))
        return cases

    def prompts_of(self, system: System) -> dict[PromptRef, str]:
        """The text of every prompt `system` names, by ref. Invalid lists every one that is
        missing, so one look shows them all."""
        prompts: dict[PromptRef, str] = {}
        missing: list[str] = []
        for phase in system.phases:
            path = self.path(phase.prompt)
            if path.exists():
                prompts[phase.prompt] = self.prompt(phase.prompt)
            else:
                missing.append(f"prompt {phase.prompt} of phase {phase.id}: no {_shown(path)}")
        if missing:
            raise Invalid("\n".join(missing))
        return prompts

    def plan(self, manifest: RunManifest) -> Plan:
        """What a run of `manifest` will do, from this environment. Its system, model config and
        test set are read and checked, every prompt the system names is read, and every case of the
        test set is read against the system. Invalid on the first file that is wrong, or listing
        every prompt that is missing or every case that doesn't fit.
        It only reads: no model is woken and nothing is written."""
        system = self.system(manifest.system)
        model = self.model(manifest.model)
        prompts = self.prompts_of(system)
        testset = self.testset(manifest.testset)
        cases = self.cases_of(testset, system)
        return Plan(manifest, system, model, tuple(cases), prompts, self.digests(system, model, testset))

    def digests(self, system: System, model: ModelConfig, testset: TestSet) -> Digests:
        """The digest of every file a run of `system` on `testset`, answered by `model`, reads by
        ref, beside its ref, and of the code that runs it (`CODE`): what the record keeps to show
        that a ref named the same content in two runs (E2 in
        docs/evaluation/experiment-guarantees.md)."""
        named = [*system.inputs.values(), system.output_format]
        answers: dict[CaseRef, Digest] = {}
        if isinstance(model, ScriptedConfig):
            for case in testset.cases:
                folder = self.answers_folder(model.ref, case)
                if folder.is_dir():
                    answers[case] = Digest.of_files(folder, _answer_files(folder))
        return Digests(
            system=digest(self.path(system.ref)),
            prompts={phase.prompt: digest(self.path(phase.prompt)) for phase in system.phases},
            schemas={ref: digest(self.path(ref)) for ref in named if ref is not None},
            model=digest(self.path(model.ref)),
            answers=answers,
            cases={case: digest(self.path(case) / "bundle.json") for case in testset.cases},
            code=CODE,
        )

    def capture(self, run: RunId) -> Capture:
        """The capture status of run `run`'s record, against the system the record names
        (Records.capture). NoRecord or artifacts.Invalid as for `records.get`."""
        record = self.records.get(run)
        system = self.system(record.sut.system)
        phases = [phase.id for phase in system.phases]
        return self.records.capture(run, phases, answer_extension(system))

    def answers_folder(self, model: ModelRef, case: CaseRef) -> Path:
        """Where a scripted model keeps its answers for one case:
        <models>/<name>/<version>/<case>/."""
        return self.folder(model.FOLDER) / str(model.name) / str(model.version) / str(case)

    def scripted_answers(self, model: ModelRef, case: CaseRef) -> dict[PhaseId, str]:
        """A scripted model's answers for one case: phase id -> answer, from one `.md` or `.json`
        file per phase, named after it. Invalid if a file's name isn't a phase id, or if two files
        name the same phase."""
        folder = self.answers_folder(model, case)
        if not folder.is_dir():
            return {}
        answers: dict[PhaseId, str] = {}
        for path in _answer_files(folder):
            try:
                phase = PhaseId(path.stem)
            except ValueError as e:
                raise Invalid(f"scripted answer {_shown(path)}: {e}") from None
            if phase in answers:
                raise Invalid(f"scripted answer {_shown(path)}: duplicate answer for phase {phase}")
            answers[phase] = path.read_text(encoding="utf-8")
        return answers


@cache
def local() -> Environment:
    """This machine's environment, environments/local.yaml, read once: the one the command line
    runs in, and the one Pod mode and the gateway take their files from."""
    return Environment()


def digest(path: Path) -> Digest:
    """The digest of a file a ref names. A YAML file's is of its content as yaml.safe_load reads
    it, so an edit of its `#` comments, which no model, prompt or record sees, leaves it the same.
    Any other file's is of its bytes."""
    if path.suffix == ".yaml":
        return Digest.of_content(yaml.safe_load(path.read_text(encoding="utf-8")))
    return Digest.of_file(path)


def _answer_files(folder: Path) -> list[Path]:
    """The files of a scripted model's answers for one case: one `.md` or `.json` file per phase."""
    return [path for path in sorted(folder.iterdir()) if path.is_file() and path.suffix in SCRIPTED_EXTENSIONS]


class Records:
    """Where runs' records are kept: one folder each in runs/ (the environment's `runs`). A record's
    key is its run's id; only here, on disk, does it also need a folder name. A database would be
    another store of records, keyed by the run's id alone."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def free(self, name: RecordName) -> None:
        """RecordTaken if a record named `name` is in runs/ already. The command line asks before it
        plans the run or wakes a model, so a taken name costs nothing."""
        self._unused(self.folder / str(name))

    def new(self, run: RunId, name: RecordName | None = None, answer_ext: AnswerExtension = ".md") -> RecordFolder:
        """The record of run `run`, kept in runs/<name>/ (the name given with --into), or else in
        runs/<run id>/. RecordTaken if a record is there already. Nothing is written until the run
        begins."""
        return RecordFolder(self._unused(self.folder / str(name or run)), run, answer_ext)

    def experiment(self, ref: ExperimentRef) -> Records:
        """Where the records of experiment `ref` are kept: runs/<experiment>@<version>/, one record
        per repeat (`repeat`). RecordTaken if that folder is there already: one version of an
        experiment is run once. The command line asks before it plans any arm or wakes a model."""
        folder = self.folder / str(ref)
        if folder.exists():
            raise RecordTaken(
                f"experiment {ref} has records already ({_shown(folder)}); give the experiment a new version"
            )
        return Records(folder)

    def repeat(self, run: RunId, repeat: Repeat, answer_ext: AnswerExtension = ".md") -> RecordFolder:
        """The record of run `run`, which is `repeat` of an experiment, kept in an experiment's
        records (`experiment`) at <arm>/<number>/: so the path says which repeat it is, and a repeat
        that didn't run is a folder that isn't there. RecordTaken if a record is there already."""
        folder = self._unused(self.folder / str(repeat.arm) / str(repeat.number))
        return RecordFolder(folder, run, answer_ext)

    def _unused(self, folder: Path) -> Path:
        if folder.exists():
            raise RecordTaken(f"record {folder.name} is there already ({_shown(folder)}); pick another --into")
        return folder

    def get(self, run: RunId) -> RunRecord:
        """The record of run `run`, read back as it was written, and checked. artifacts.Invalid if
        it doesn't fit, as a record from before `sut` (which listed the system, the model config,
        the engine and the environment on their own) doesn't. On disk a record's folder may have
        another name (--into, or an experiment's <arm>/<number>), so every run.yaml below runs/ is
        looked at for its `run`. Records from before a run had an id have none, and are passed over.
        NoRecord if no record is of `run`."""
        return self._read(run)[1]

    def capture(self, run: RunId, phases: Sequence[PhaseId], answer_ext: AnswerExtension = ".md") -> Capture:
        """The capture status of run `run`'s record (docs/evaluation/run-model.md, "The capture
        contract"). It reads the record's run.yaml as a RunRecord, as `get` does, and looks for both
        files of each of `phases` in every case the record names. `phases` are the phases of the
        system the record names. NoRecord or artifacts.Invalid as for `get`."""
        folder, record = self._read(run)
        missing: list[str] = []
        for case in record.cases:
            for phase in phases:
                for file, what in ((f"{phase}.sent.md", "message sent"), (f"{phase}{answer_ext}", "answer")):
                    if not (_trace(folder, case) / file).is_file():
                        missing.append(f"{case}, phase {phase}: no {what}")
        return Capture(tuple(missing))

    def _read(self, run: RunId) -> tuple[Path, RunRecord]:
        """The folder of run `run`'s record, and its run.yaml read as a RunRecord."""
        for path in sorted(self.folder.rglob("run.yaml")):
            data = _yaml(path)
            if data.get("run") == str(run):
                return path.parent, read(RunRecord, data, f"record of run {run} ({_shown(path)})")
        raise NoRecord(f"no record of run {run} in {_shown(self.folder)}")


class RecordFolder:
    """A run's record, its execution result, kept in runs/<record>/ as the run goes (the runner's
    Recorder, execution/runner/src/runner/run.py). It writes run.yaml as soon as the run begins,
    each case's trace phase by phase as each phase is answered, with run.yaml again for the phase's
    time, and run.yaml once more as the run ends, with how it ended (`execution`). A run that stops
    halfway keeps what it reached, and its run.yaml says what stopped it; a run killed outright
    still says `running`. It keeps the record of one run, the run it was made for: begun as another,
    it raises ValueError."""

    def __init__(self, folder: Path, run: RunId, answer_ext: AnswerExtension = ".md") -> None:
        self.folder = folder
        self.run = run
        self.answer_ext = answer_ext
        self.record: RunRecord | None = None

    def begin(self, record: RunRecord) -> None:
        if record.run != self.run:
            raise ValueError(f"the record of run {self.run} begun as run {record.run}")
        self.folder.mkdir(parents=True)  # never an existing record's folder
        self._write(record)

    def answered(self, case: CaseRef, phase: PhaseId, sent: str, answer: str, seconds: float) -> None:
        """A phase's two files: the message sent, and the answer. A JSON answer is written indented,
        so a person can read it; an answer that isn't JSON is written as it came. Then run.yaml
        again, with how long the phase waited for its answer."""
        if self.record is None:
            raise ValueError(f"run {self.run} has a phase answered before it began")
        case_folder = _trace(self.folder, case)
        case_folder.mkdir(exist_ok=True)
        (case_folder / f"{phase}.sent.md").write_text(sent, encoding="utf-8")
        text = indented(answer) if self.answer_ext == ".json" else answer
        (case_folder / f"{phase}{self.answer_ext}").write_text(text, encoding="utf-8")
        self._write(self.record.answered(case, phase, seconds))

    def end(self, status: Ended, at: datetime) -> None:
        if self.record is None:
            raise ValueError(f"run {self.run} ends before it began")
        self._write(self.record.ended(status, at))

    def _write(self, record: RunRecord) -> None:
        """run.yaml: the record as its Shape writes it, the way Records.get reads it back. A field
        that is none, such as `repeat` for a run started by hand, is left out."""
        self.record = record
        text = yaml.safe_dump(record.model_dump(mode="json", exclude_none=True), sort_keys=False)
        (self.folder / "run.yaml").write_text(text, encoding="utf-8")


def _named(item: V, ref: Ref, where: str) -> V:
    """`item`, if it says it is `ref`: a copied file whose version was not changed is a mistake."""
    if item.ref != ref:
        raise Invalid(f"{where} says it is {item.ref}")
    return item


def indented(answer: str) -> str:
    """`answer` as JSON indented by two spaces, or as it came if it isn't JSON: the evals then
    report it as not JSON. Values are kept; only the spacing changes (and a float's digits, as
    Python writes it: 1234.50 becomes 1234.5)."""
    try:
        data = json.loads(answer)
    except json.JSONDecodeError:
        return answer
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _trace(record: Path, case: CaseRef) -> Path:
    """Where a case's trace is kept in a record's folder: <record>/<case>@<version>/.
    The folder is named by the case's ref, as its scripted answers are, so two versions of
    one case never share a folder."""
    return record / str(case)


def _shown(path: Path) -> Path:
    return path.relative_to(REPO) if path.is_relative_to(REPO) else path


def _yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))
