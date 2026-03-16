"""The phased engine: runs a system on one case's inputs (`execute`), its phases in order, one model
call per phase.

The caller passes in the system and the inputs as data, and the functions that read a schema, read
a prompt, call the model and take reports. The engine reads and writes no files: it passes each
answer to `report`, and the caller decides what to keep.

The system and the inputs are checked when they are read (`System`, `Inputs`), before any model is
called.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from artifacts import (
    Name,
    PackageRef,
    PromptRef,
    SchemaRef,
    Shape,
    SystemRef,
    Text,
    Version,
)
from jsonschema import Draft202012Validator
from pydantic import (
    ConfigDict,
    RootModel,
    ValidationInfo,
    WithJsonSchema,
    field_validator,
    model_validator,
)

WORD = r"[a-z][a-z0-9-]*"
WORD_RULE = "lowercase letters, digits and '-', starting with a letter"


class PhaseId(Text):
    """A phase's id, e.g. streams. It names the phase's answer for later phases (`receives`), its
    tag in their messages and its files in a run's record. So it has no `.`, since in `receives` a
    `.` marks a part of an input."""

    PATTERN = WORD
    RULE = WORD_RULE
    WHAT = "a phase id"


class InputName(Text):
    """An input's name, e.g. population: what each case supplies under that name (bundle.json), and
    the tag it is sent in. Phases receive inputs and earlier answers by name in the same way, so an
    input name follows a phase id's rule."""

    PATTERN = WORD
    RULE = WORD_RULE
    WHAT = "an input name"


class Received(Text):
    """A name a phase receives: an input (`population`), a part of one (`context.objective`, a key
    in it) or an earlier phase's answer (`streams`). It is also the tag the item is sent in. Which
    of these it is depends on the system, which checks it when the system is read."""

    PATTERN = rf"{WORD}(\.[A-Za-z0-9_-]+)*"
    RULE = "an input or a phase by name, then any parts of an input after '.', such as context.objective"
    WHAT = "a name a phase receives"

    @property
    def phase(self) -> PhaseId | None:
        """The phase it names, if it is one: a phase's whole answer, never a part of it."""
        return None if self.parts else PhaseId(self.text)

    @property
    def input(self) -> InputName:
        """The input it names, if it is one, or takes a part of."""
        return InputName(self.text.split(".")[0])

    @property
    def parts(self) -> tuple[str, ...]:
        """The keys after the input's name, in order: ("objective",) for context.objective."""
        return tuple(self.text.split(".")[1:])


INPUT_NAME_SCHEMA = {"type": "string", "pattern": f"^{WORD}$", "description": WORD_RULE}


class Phase(Shape):
    """One model call: the prompt it sends, and what it receives."""

    id: PhaseId
    prompt: PromptRef
    receives: tuple[Received, ...]
    """Names, in order: an input (`population`), a part of one (`context.objective`), or an
    earlier phase's answer (`streams`)."""
    max_output_tokens: int | None = None
    """The most the model may write in this phase; the runner hands it to the model."""


class System(Shape):
    """A system's manifest (artifacts/registry/systems/<name>/<version>.yaml): what the pipeline
    does.

    It never names the model, its settings, the environment or where files are.
    """

    kind: Literal["pipeline"]
    id: Name
    """The system's name: its folder in the registry."""
    version: Version
    engine: PackageRef
    """The oldest engine that runs it, e.g. phased@0.13.0: that engine, or a newer version of it,
    runs it. The runner checks this before anything runs."""
    inputs: Annotated[
        dict[InputName, SchemaRef | None],
        WithJsonSchema(
            {
                "anyOf": [
                    {
                        "type": "object",
                        "propertyNames": INPUT_NAME_SCHEMA,
                        "additionalProperties": {"anyOf": [SchemaRef.json_schema(), {"type": "null"}]},
                    },
                    {"type": "array", "items": INPUT_NAME_SCHEMA},
                ]
            }
        ),
    ]
    """What each case supplies, and the schema each must match. A manifest that lists only names
    (`inputs: [population, context]`) names no schemas: None."""
    phases: tuple[Phase, ...]
    output_format: SchemaRef | None = None
    """The format of every answer. The engine doesn't check it: with it, the runner writes each
    answer as .json, and the checks in evaluation/ validate it afterwards."""

    @property
    def ref(self) -> SystemRef:
        return SystemRef(self.id, self.version)

    @field_validator("inputs", mode="before")
    @classmethod
    def _names_only(cls, value: Any) -> Any:
        return dict.fromkeys(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _receives_only_known_names(self) -> System:
        problems: list[str] = []
        earlier: list[PhaseId] = []
        for phase in self.phases:
            if phase.id in earlier or InputName(phase.id.text) in self.inputs:
                problems.append(f"phase {phase.id}: the id is already an input or a phase")
            for received in phase.receives:
                if received.phase in earlier or received.input in self.inputs:
                    continue
                problems.append(
                    f"phase {phase.id} receives '{received}': not an input, a part of one or an earlier phase"
                )
            earlier.append(phase.id)
        if problems:
            raise ValueError("; ".join(problems))
        return self


@dataclass(frozen=True)
class Expected:
    """What a system expects of a case's inputs, and how to read the schemas it names. It is the
    context for `read(Inputs, data, where, context=Expected(system, read_schema))`."""

    system: System
    read_schema: Callable[[SchemaRef], dict[str, Any]]


class Inputs(RootModel[dict[InputName, Any]]):
    """A case's inputs (bundle.json), each by name, checked against what a system expects.

    The system says their shape, through the registry schemas it names; no Python type does. The
    assurance specialist decides them. So they can only be read with the system as context, and
    `execute` takes only Inputs, never a plain dict.
    """

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _fit_the_system(self, info: ValidationInfo) -> Inputs:
        expected = info.context
        if not isinstance(expected, Expected):
            # Pydantic turns a ValueError into a ValidationError; a TypeError would escape it.
            raise ValueError("a case's inputs are read with context=Expected(system, read_schema)")  # noqa: TRY004
        problems = _problems(expected.system, self.root, expected.read_schema)
        if problems:
            raise ValueError("\n".join(problems))
        return self


def _problems(
    system: System, inputs: dict[InputName, Any], read_schema: Callable[[SchemaRef], dict[str, Any]]
) -> list[str]:
    """What is wrong with the case's inputs, as the system expects them; empty if nothing.

    Every input the system names must be there, and nothing else. Each input the system gives a
    schema (`population: je-population@1`) must match that schema.
    """
    problems = [f"{name}: missing" for name in system.inputs if name not in inputs]
    problems += [f"{name}: not expected" for name in inputs if name not in system.inputs]
    for name, schema in system.inputs.items():
        if name in inputs and schema is not None:
            validator = Draft202012Validator(read_schema(schema))
            for error in sorted(validator.iter_errors(inputs[name]), key=lambda e: list(e.absolute_path)):
                where = "/".join(str(p) for p in error.absolute_path) or "(top)"
                problems.append(f"{name}: {where}: {error.message} ({schema})")
    return problems


@dataclass(frozen=True)
class Answered:
    """What the engine reports when a phase is answered."""

    phase: PhaseId
    sent: str
    """The message the engine sent to the model, after the phase's prompt."""
    answer: str
    """What the model answered, as later phases receive it."""


Report = Callable[[Answered], None]
"""Takes each of the engine's reports as soon as it happens. Only `Answered` so far."""


def execute(
    system: System,
    inputs: Inputs,
    read_prompt: Callable[[PromptRef], str],
    ask_model: Callable[[PhaseId, str, str], str],
    report: Report,
) -> dict[PhaseId, str]:
    """One case execution: return each phase's answer, by phase id, and report each answer
    as soon as the phase is answered.

    `inputs` were read against `system` (`Expected`). For each phase, the prompt is the instructions
    and the message is what the phase receives. `ask_model(phase_id, prompt, message)` returns the
    answer, which later phases can receive. An execution that stops halfway has reported every
    phase it reached.
    """
    answers: dict[PhaseId, str] = {}
    for phase in system.phases:
        prompt = read_prompt(phase.prompt)
        message = "\n".join(block(received, value(received, inputs.root, answers)) for received in phase.receives)
        answers[phase.id] = ask_model(phase.id, prompt, message)
        report(Answered(phase.id, message, answers[phase.id]))
    return answers


def value(received: Received, inputs: dict[InputName, Any], answers: dict[PhaseId, str]) -> Any:
    """An earlier phase's answer, a whole input (`context`),
    or a part of one (`context.objective`)."""
    phase = received.phase
    if phase is not None and phase in answers:
        return answers[phase]
    found = inputs[received.input]
    for part in received.parts:
        found = found[part]
    return found


def block(name: Received, content: Any) -> str:
    """One received item, between tags named after it. Text as it is; data as JSON."""
    text = content if isinstance(content, str) else json.dumps(content, indent=2, ensure_ascii=False)
    return f"<{name}>\n{text.strip()}\n</{name}>\n"
