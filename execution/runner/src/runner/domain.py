"""The words of a run. Nothing here reads or writes files.

What a file holds is a Shape (`artifacts.Shape`): each key is named, and no other is allowed.
files.py reads each one with `artifacts.read`, which fails on a mistake before any model is woken.
A run's record is a Shape too: the runner writes it, and reads it back the same way. A case is a
plain dataclass: it isn't a file of its own, and its inputs are read by the engine.

The words of a system (`System`, `Phase`, `Inputs`) are the engine's; the runner uses them.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from artifacts import (
    CaseRef,
    Digest,
    ExperimentRef,
    ModelRef,
    Name,
    PackageRef,
    PromptRef,
    Ref,
    RunManifestRef,
    SchemaRef,
    Shape,
    SystemRef,
    TestSetRef,
    Version,
)
from phased import Inputs, PhaseId
from pydantic import BeforeValidator, Field, PlainSerializer, PositiveFloat, PositiveInt, WithJsonSchema

FOLDER_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
JUDGINGS = "judgings"
"""The folder that holds judgings, in runs/ and in an experiment's records
(evaluation/evals/judging.py), so no record and no arm is named so."""
ANALYSES = "analyses"
"""The folder that holds analyses in an experiment's records (evaluation/evals/analysis.py), so no
arm is named so."""
RUN_ID = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{6}")


@dataclass(frozen=True)
class RunId:
    """One run's identity, made by the runner for each run and never chosen: the UTC time and a
    short random part, e.g. 20251105T153200Z-7f3a9c, so ids sort by time and two runs never share
    one. It's the key of the run's record, and is written into it. Only that shape is a run id: a
    name such as `try1` is a record's name (`RecordName`), never a run's."""

    text: str

    def __post_init__(self) -> None:
        if not RUN_ID.fullmatch(self.text):
            raise ValueError(
                f"{self.text!r} is not a run id: the UTC time and six hex digits, e.g. 20251105T153200Z-7f3a9c"
            )

    @classmethod
    def new(cls) -> RunId:
        return cls(f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{secrets.token_hex(3)}")

    def __str__(self) -> str:
        return self.text


def _run_id(value: Any) -> Any:
    return RunId(value) if isinstance(value, str) else value


RunIdText = Annotated[
    RunId,
    BeforeValidator(_run_id),
    PlainSerializer(str),
    WithJsonSchema(
        {
            "type": "string",
            "pattern": f"^{RUN_ID.pattern}$",
            "description": "A run's id: the UTC time and six hex digits, e.g. 20251105T153200Z-7f3a9c.",
        }
    ),
]
"""A run's id as a file writes it, read as a RunId."""


@dataclass(frozen=True)
class RecordName:
    """A name you give a run's record (`runner run … --into <name>`), beside its key, the run's id.
    On disk it's the record's folder in runs/, so it's one folder name, and a record is never
    written outside runs/. It holds letters, digits, `.`, `_` and `-`, and starts with a letter or
    digit, and it isn't `judgings` (JUDGINGS). A record you don't name is in a folder named after
    its run's id."""

    text: str

    def __post_init__(self) -> None:
        if not FOLDER_NAME.fullmatch(self.text):
            raise ValueError(
                f"{self.text!r} is not a record name: up to 100 letters, digits, '.', '_' and"
                " '-', starting with a letter or digit"
            )
        if self.text == JUDGINGS:
            raise ValueError(f"{JUDGINGS!r} is not a record name: runs/{JUDGINGS}/ holds judgings")

    def __str__(self) -> str:
        return self.text


class Versioned(Shape):
    """A file named by a ref: its `id` and `version` are the ref's name and version, by the same
    rules (`artifacts.Name`, `artifacts.Version`). Each kind's `ref` is a ref of its own kind."""

    id: Name
    version: Version


class RunManifest(Versioned):
    """What to run (artifacts/run-manifests/<name>/<version>.yaml): the environment, the system, the
    model config and the test set, by ref.

    It is the outermost layer: it picks the environment, which says where everything else is.
    """

    kind: Literal["run"]
    environment: Name
    """environments/<environment>.yaml"""
    system: SystemRef
    model: ModelRef
    """A model config (artifacts/registry/models), e.g. qwen3.8-27b-runpod@1 or scripted@2."""
    testset: TestSetRef

    @property
    def ref(self) -> RunManifestRef:
        return RunManifestRef(self.id, self.version)

    @property
    def slots(self) -> dict[Slot, Ref]:
        """What the arms of an experiment may differ in, one ref each."""
        return {"system": self.system, "model": self.model, "testset": self.testset}


Slot = Literal["system", "model", "testset"]
"""A ref of a run manifest that the arms of an experiment may differ in. The environment isn't one:
every arm runs in the same environment."""


class Experiment(Versioned):
    """Several runs and the question they answer (evaluation/experiments/<name>/<version>.yaml):
    each arm is a run manifest, by ref, and each arm is run `repeat` times. An experiment may have
    one arm, to see how its runs vary, or to give the records an evaluator is tried on. What needs
    the arms' run manifests (one environment, one slot that differs) is checked once they are read
    (runner.experiment.check_arms)."""

    kind: Literal["experiment"]
    question: str
    """What the experiment is for, in words."""
    arms: Annotated[dict[Name, RunManifestRef], Field(min_length=1)]
    """Arm name -> the run manifest it runs. The name says what the arm is, such as `baseline`,
    `candidate` or `planted`; the runner gives no name a meaning. The arms take turns in this order:
    the first repeat of each, then the second of each."""
    repeat: PositiveInt
    """How many runs each arm gets."""

    @property
    def ref(self) -> ExperimentRef:
        return ExperimentRef(self.id, self.version)


class Repeat(Shape):
    """One run of an experiment's arm: the experiment, the arm, and which of the arm's repeats it
    is. The run's record says so (`RunRecord.repeat`) and is kept in
    runs/<experiment>@<version>/<arm>/<number>/ (files.Records.repeat). The run acts on none of
    it."""

    experiment: ExperimentRef
    arm: Name
    """The arm's name in the experiment's `arms`."""
    number: PositiveInt
    """Which of the arm's repeats it is, from 1 to the experiment's `repeat`."""


class Registries(Shape):
    """Where each registry is: <registry>/<name>/<version>.<ext>."""

    systems: Path
    prompts: Path
    """The prompts of a system's phases, and of the LLM judges: <name>/<version>.md."""
    schemas: Path
    testsets: Path
    models: Path
    evaluators: Path
    """The LLM judges' files, read by judging (evaluation/evals/judging.py). The runner reads
    none."""
    evaluator_sets: Path
    """The evaluator sets, read by judging too."""


class Manifests(Shape):
    """Where each kind of manifest is: <folder>/<name>/<version>.yaml."""

    run_manifests: Path
    """What `runner run` runs."""
    experiments: Path
    """What `runner experiment` runs."""
    judgings: Path
    """What judging judges (evaluation/evals/judging.py)."""
    analyses: Path
    """What an analysis reads (evaluation/evals/analysis.py)."""
    person_results: Path
    """The results a person gives traces (evaluation/evals/alignment.py)."""


class Machines(Shape):
    """The files of the machine rented to serve the larger model, in Pod mode."""

    pod: Path
    """The Pod `runner pod up` rents on RunPod: a PodMachine."""
    serve: Path
    """The script that starts vLLM on the Pod."""


class EnvironmentFile(Shape):
    """Where everything the code reads and writes is, in one environment
    (environments/<name>.yaml). Its paths are relative to the repository root, except `state`,
    which may start with ~."""

    kind: Literal["environment"]
    name: Name
    registries: Registries
    manifests: Manifests
    cases: Path
    """<name>/<version>/bundle.json"""
    runs: Path
    """Where runs' records are written: <record>/run.yaml and each case's trace."""
    file_schemas: Path
    """The JSON Schema of each kind of file, which `runner schemas` writes."""
    secrets: Path
    """Git-ignored NAME=value lines, such as the keys model configs name in `key_from_env`."""
    machines: Machines
    state: Path
    """This machine's own files of Pod mode: the tunnel's socket and the Pods' host keys."""
    gateway_port: int
    """The port `runner gateway` listens on, on 127.0.0.1, unless it is given another."""


class Serve(Shape):
    """Pod mode: how `runner pod up` starts vLLM on the Pod."""

    vllm: str
    """vLLM's version."""
    max_model_len: int
    gpu_memory_utilization: float
    enforce_eager: bool = False
    reasoning_parser: str | None = None


class PodMachine(Shape):
    """Pod mode: the machine `runner pod up` rents on RunPod (execution/infra/runpod/pod.yaml, the
    environment's `machines.pod`). Read before RunPod is called, so a mistake costs nothing."""

    kind: Literal["pod"]
    name: str
    """The Pod's name on RunPod; there is one Pod at a time, found by this name."""
    cloud: Literal["SECURE", "COMMUNITY"]
    """SECURE: RunPod's data centers; COMMUNITY: cheaper, third-party hosts."""
    gpus: Annotated[tuple[str, ...], Field(min_length=1)]
    """RunPod's GPU ids, tried in this order until one is in stock."""
    image: str
    """The container image; it must have sshd, uv and Python 3.12."""
    min_cuda: str
    """The oldest CUDA version the host's driver may have, such as "13.0"."""
    container_disk_gb: PositiveInt
    """vLLM, the model's weights and caches; wiped when the Pod stops."""
    stop_after_hours: PositiveFloat
    """A Pod not stopped by hand stops itself this long after each `up`."""
    ssh_key: Path
    """The private key; its public half is in the RunPod account's SSH keys. May start with ~."""


class ModelConfigBase(Versioned):
    kind: Literal["model"]

    @property
    def ref(self) -> ModelRef:
        return ModelRef(self.id, self.version)


class ChatConfig(ModelConfigBase):
    """A model behind an OpenAI-compatible chat endpoint (Ollama, vLLM, RunPod, LiteLLM): each
    phase is one POST to {url}/chat/completions."""

    api: Literal["openai-chat"]
    url: str
    model: str
    """The model's name at the endpoint."""
    key_from_env: str | None = None
    """The variable that holds the key; the key itself is never in the file."""
    temperature: float = 0
    extra: dict[str, Any] = Field(default_factory=dict[str, Any])
    """Merged into every request, e.g. the switch that turns thinking off."""
    timeout_seconds: float = 600
    """For each request."""
    serve: Serve | None = None


class ClaudeCodeConfig(ModelConfigBase):
    """A Claude model through one isolated, headless Claude Code call (`claude -p`) per phase."""

    api: Literal["claude-code"]
    model: str
    command: str = "claude"
    effort: Literal["low", "medium", "high", "xhigh", "max"] | None = None
    thinking: Literal["disabled"] | None = None
    """`disabled` sets MAX_THINKING_TOKENS=0, which turns thinking off on a model that allows it
    (Haiku 4.5; not Haiku 5.5, which always thinks). None leaves Claude Code's default."""
    timeout_seconds: float = 600


class ScriptedConfig(ModelConfigBase):
    """No model: each phase answers with a file written in advance,
    artifacts/registry/models/<name>/<version>/<case>@<version>/<phase>.md (or .json)."""

    api: Literal["scripted"]


ModelConfig = Annotated[ChatConfig | ClaudeCodeConfig | ScriptedConfig, Field(discriminator="api")]
"""A model config (artifacts/registry/models/<name>/<version>.yaml): one shape for each `api`."""


class TestSet(Versioned):
    """A named, versioned list of cases (artifacts/registry/testsets/<name>/<version>.yaml)."""

    __test__ = False  # not a test class, though pytest would take the name for one
    kind: Literal["testset"]
    designed_by: Name | None = None
    """Who designed the test set and the cases it lists, such as claude or copilot. None where
    it isn't recorded."""
    cases: tuple[CaseRef, ...]

    @property
    def ref(self) -> TestSetRef:
        return TestSetRef(self.id, self.version)


@dataclass(frozen=True)
class Case:
    """One test situation, a specification: its inputs, read against the system that will run
    them. It isn't an execution: each run executes it anew (`runner.run.execute_case`)."""

    ref: CaseRef
    inputs: Inputs
    """bundle.json: the inputs the system names, such as population and context, as the engine read
    them against the system."""


ExecutionStatus = Literal["running", "completed", "interrupted", "timed-out", "aborted"]
"""What happened to a run mechanically, never whether its answers were right
(docs/evaluation/evaluation-concepts.md). It's `running` from when the run begins. As the run
ends, it becomes `completed` (every case ran), `interrupted` (Ctrl-C), `timed-out` (the model gave
no answer within its config's timeout) or `aborted` (anything else stopped it). A run killed
outright can't say so: it stays `running`."""

Ended = Literal["completed", "interrupted", "timed-out", "aborted"]
"""How a run ended: any execution status but `running`."""


class SUT(Shape):
    """The system under test, as one run invoked it (docs/evaluation/evaluation-concepts.md,
    "Execution"): its version, the system's ref, and its configuration, which the runner hands in:
    the model config, the engine and the environment."""

    system: SystemRef
    model: ModelRef
    """Which model config answers."""
    engine: PackageRef
    environment: Name


class PhaseTime(Shape):
    """How long one phase of one case waited for its answer, in seconds: from when its message went
    to the model until the answer came back. The engine's own work, such as checking the answer,
    isn't in it."""

    case: CaseRef
    phase: PhaseId
    seconds: float


class Execution(Shape):
    """What happened as a run went, mechanically: its execution status and its times. None of it
    says whether an answer was right."""

    status: ExecutionStatus
    """`running` until the run ends, then how it ended: `completed` once every case ran."""
    started: datetime
    """When the run began, in UTC, to the second."""
    ended: datetime | None = None
    """When it ended; none while it runs, and for a run killed outright, which stays `running`."""
    phases: tuple[PhaseTime, ...] = ()
    """Every phase answered so far, in the order they were answered."""


class Digests(Shape):
    """What each ref of a run named when the run was planned: the digest of its file, beside its
    ref (docs/evaluation/run-model.md, "The capture contract"). Every file a ref of the record
    names, directly or through the system and the test set, whose content the record doesn't hold
    already, and the code that ran the run. The record holds all of a run manifest and a test set:
    their refs, and the cases. A YAML file's digest is of its content (files.digest), so an edit of
    its comments leaves it the same. Every repeat of an arm of an experiment has the same digests,
    since the arm is planned once. Two records with the same refs and the same digests read the
    same content; a ref whose digest differs from one record to another was edited in place (E2 in
    docs/evaluation/experiment-guarantees.md)."""

    system: Digest
    """The system's file."""
    prompts: dict[PromptRef, Digest]
    """Every prompt the system names."""
    schemas: dict[SchemaRef, Digest]
    """Every schema the system names: of its inputs, and of its answers."""
    model: Digest
    """The model config's file."""
    answers: dict[CaseRef, Digest] = Field(default_factory=dict[CaseRef, Digest])
    """A scripted model's answers for each case that has them: its folder's answer files
    together. A scripted model reads them again as the run reaches each case. None for a live
    model."""
    cases: dict[CaseRef, Digest]
    """Each case's bundle.json: the inputs the system is handed."""
    code: dict[PackageRef, Digest]
    """The source of each package that ran the run: the engine, the runner with its
    execution/runner/uv.lock, and the artifacts library, which the record names nowhere else."""


class RunRecord(Shape):
    """What a run's record says (run.yaml): the run's id, which repeat of an experiment it is, if
    any, the SUT it invoked, what it ran on and what ran it, the digest beside each of their refs,
    all known before the first case starts, and then what happened as it went (`execution`). It
    says what ran, never whether it was right. The runner writes it as the run begins, again as
    each phase is answered, and as the run ends, and reads it back as this same Shape
    (files.Records), so a record that was written can be read. A database would keep these fields.
    Each case's trace isn't here: it goes to the run's Recorder (execution/runner/src/runner/run.py)
    phase by phase, as each phase is answered. What the run was to do, with its files read, is its
    plan (runner.run.Plan)."""

    run: RunIdText
    """The run's id, the record's key."""
    manifest: RunManifestRef
    """The run manifest it runs."""
    repeat: Repeat | None = None
    """Which repeat of an experiment this run is; none for a run started by hand (`runner run`)."""
    sut: SUT
    """What the run invoked."""
    testset: TestSetRef
    """What it ran on."""
    cases: tuple[CaseRef, ...]
    """Every case of the test set, in the order they run."""
    runner: PackageRef
    """The runner, with its locked libraries (execution/runner/uv.lock is one of its files)."""
    python: PackageRef
    digests: Digests | None = None
    """What each ref named when the run was planned. None in a record from before runner@0.8.0."""
    execution: Execution
    """What happened as the run went."""

    def answered(self, case: CaseRef, phase: PhaseId, seconds: float) -> RunRecord:
        """This record, with one more phase answered, after `seconds`."""
        phases = (*self.execution.phases, PhaseTime(case=case, phase=phase, seconds=seconds))
        return self.model_copy(update={"execution": self.execution.model_copy(update={"phases": phases})})

    def ended(self, status: Ended, at: datetime) -> RunRecord:
        """This record, with how the run ended, and when."""
        execution = self.execution.model_copy(update={"status": status, "ended": at})
        return self.model_copy(update={"execution": execution})


@dataclass(frozen=True)
class Capture:
    """A record's capture status: what its capture contract asks for that the record doesn't hold
    (docs/evaluation/run-model.md, "The capture contract"). It's complete when nothing is missing.
    That says only that the contract was met, never that the record holds all that happened, or
    enough for every check. It's a separate question from the execution status: a run that
    stopped halfway isn't complete."""

    missing: tuple[str, ...]
    """Each case and phase whose message or answer the record lacks, e.g.
    `ap-minimal-fy25@1, phase streams: no answer`."""

    @property
    def complete(self) -> bool:
        return not self.missing
