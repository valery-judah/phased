"""How a file the project keeps is named and read: the toolkit the engine and the runner share.

- `Text`: a value a file writes as text, checked against a pattern when made.
- `Name`, `Version`: the two parts of a ref, each a `Text`. Versions are ordered as numbers.
- `Digest`: the sha256 of a content, a `Text`, kept beside a ref to show what the ref named.
- `Ref`: an artifact's name and version, written name@version (docs/var/artifacts.md).
  `at_least` says whether it is a given version or a newer one.
- The ref types: a `Ref` for each kind of artifact, such as `SystemRef` or `PromptRef`. Each says
  what it names, and a `FileRef` also where its file is, so code finds a ref's file from its type.
  A ref of one kind is never equal to a ref of another. A file still writes je-streams@3.4: the
  field it is in says the kind.
- `Shape`: what a file holds, with a fixed shape: each key named, no other allowed.
- `read(kind, data, where)`: data read from a file, as a kind; `Invalid` listing every problem.

A Shape's field can be a `Name`, a `Version` or a ref of any kind. The file writes it as text
(`streams@3.2`), which is read into the type and checked. The JSON Schemas in
artifacts/file-schemas/ carry the same rule as a pattern, and say what each kind of ref names.

It belongs to neither side. The engine's kinds (a system, a case's inputs) and the runner's kinds
(a run manifest, an experiment, a deployment, a model config, a test set, a run record) are both
read with it, so the runner's own kinds don't depend on the engine.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar, Self, TypeVar, overload

from pydantic import (
    BaseModel,
    ConfigDict,
    GetCoreSchemaHandler,
    GetJsonSchemaHandler,
    TypeAdapter,
    ValidationError,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, core_schema

NAME = r"[a-z0-9][a-z0-9.-]*"
NAME_RULE = "lowercase letters, digits, '.' and '-', starting with a letter or digit"

VERSION = r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*))*"
VERSION_RULE = "whole numbers separated by dots, such as 1, 1.2 or 0.11.0"


def _as_text(cls: type[Any], make: Callable[[str], Any]) -> CoreSchema:
    """How Pydantic reads and writes a type that a file writes as text. It reads the type from its
    text, checked by `make`, or as itself, and writes it as its text."""
    return core_schema.no_info_before_validator_function(
        lambda value: str(value) if isinstance(value, cls) else value,
        core_schema.no_info_after_validator_function(make, core_schema.str_schema()),
        serialization=core_schema.to_string_ser_schema(when_used="always"),
    )


@dataclass(frozen=True, repr=False)
class Text:
    """A value a file writes as text, with a rule. It checks itself against its `PATTERN` when made
    and prints as its text. Pydantic reads it from text (or as itself), writes it back as text, and
    puts the pattern in its JSON Schema. `Name` and `Version` are Texts, and so is the engine's
    `PhaseId`; each one gives its own `PATTERN`, `RULE` and what it is (`WHAT`)."""

    PATTERN: ClassVar[str] = ".*"
    RULE: ClassVar[str] = "any text"
    WHAT: ClassVar[str] = "text"

    text: str

    def __post_init__(self) -> None:
        if not re.fullmatch(self.PATTERN, self.text):
            raise ValueError(f"{self.text!r} is not {self.WHAT} ({self.RULE})")

    def __str__(self) -> str:
        return self.text

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.text!r})"

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> CoreSchema:
        return _as_text(cls, cls)

    @classmethod
    def __get_pydantic_json_schema__(cls, schema: CoreSchema, handler: GetJsonSchemaHandler) -> JsonSchemaValue:
        return {"type": "string", "pattern": f"^{cls.PATTERN}$", "description": cls.RULE}


class Name(Text):
    """A name: lowercase letters, digits, `.` and `-`, starting with a letter or digit, e.g.
    qwen3.8-27b-runpod. A name is a folder in a registry, so it can never lead out of one."""

    PATTERN = NAME
    RULE = NAME_RULE
    WHAT = "a name"


class Version(Text):
    """A version: whole numbers separated by dots, without leading zeros, e.g. 1, 1.2 or 0.13.0.
    The same rule holds for what we write (streams@3.3) and what a package reports (phased@0.13.0).

    Two versions are equal when their text is, since 1.2 and 1.2.0 are two files. They are ordered
    as numbers, part by part, and a missing part counts as 0. So 0.13.0 is newer than 0.9.1, and
    1.2.0 is neither older nor newer than 1.2."""

    PATTERN = VERSION
    RULE = VERSION_RULE
    WHAT = "a version"

    @property
    def numbers(self) -> tuple[int, ...]:
        return tuple(int(part) for part in self.text.split("."))

    def _against(self, other: Version) -> tuple[tuple[int, ...], tuple[int, ...]]:
        """Both versions' numbers, the shorter padded with zeros."""
        width = max(len(self.numbers), len(other.numbers))
        pad = (0,) * width
        return (self.numbers + pad)[:width], (other.numbers + pad)[:width]

    def __lt__(self, other: Version) -> bool:
        mine, theirs = self._against(other)
        return mine < theirs

    def __le__(self, other: Version) -> bool:
        mine, theirs = self._against(other)
        return mine <= theirs

    def __gt__(self, other: Version) -> bool:
        mine, theirs = self._against(other)
        return mine > theirs

    def __ge__(self, other: Version) -> bool:
        mine, theirs = self._against(other)
        return mine >= theirs


class Digest(Text):
    """A content, as its sha256, written sha256:<64 hexadecimal digits>. The same bytes always
    give the same digest, and a change of one byte gives another. So a digest kept beside a ref
    shows whether the ref still names the content it named when the digest was taken (E2 in
    docs/evaluation/experiment-guarantees.md)."""

    PATTERN = r"sha256:[0-9a-f]{64}"
    RULE = "sha256: and 64 hexadecimal digits"
    WHAT = "a digest"

    @classmethod
    def of_bytes(cls, data: bytes) -> Self:
        return cls(f"sha256:{hashlib.sha256(data).hexdigest()}")

    @classmethod
    def of_file(cls, path: Path) -> Self:
        """The digest of a file's bytes."""
        return cls.of_bytes(path.read_bytes())

    @classmethod
    def of_content(cls, data: Any) -> Self:
        """The digest of data read from a file, such as a YAML file as yaml.safe_load reads it: of
        its JSON, with sorted keys. So what the reading drops, such as a YAML file's `#` comments
        and its layout, doesn't change it."""
        text = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
        return cls.of_bytes(text.encode())

    @classmethod
    def of_files(cls, folder: Path, paths: Iterable[Path]) -> Self:
        """The digest of several files under `folder` taken together, such as a package's source:
        of one line for each file, its path under `folder` and its own digest, sorted. So a file
        that is edited, added, removed or renamed changes it, and where `folder` is on the disk
        doesn't."""
        lines = sorted(f"{path.relative_to(folder).as_posix()} {cls.of_file(path)}\n" for path in paths)
        return cls.of_bytes("".join(lines).encode())


@dataclass(frozen=True, repr=False)
class Ref:
    """An artifact's name and version, written name@version, e.g. understanding@1.0.

    A version never changes (docs/evaluation/experiment-guarantees.md, E2), so a ref always names
    the same content. Both parts are checked whenever a ref is made: read from a file, parsed or
    built in code.

    A plain Ref has no kind. Each ref type below is a Ref of one kind, and two refs are equal only
    when their kinds are too: a SystemRef is never equal to a PromptRef, even with the same text.
    Every field that holds a ref has the type of its kind; a plain Ref is for code that takes a ref
    of any kind, such as a check that a file says it is its ref.
    """

    KIND: ClassVar[str] = "artifact"
    """What it names, in words, for messages and for the JSON Schema."""
    EXAMPLE: ClassVar[str] = "streams@3.2"

    name: Name
    version: Version

    @classmethod
    def of(cls, name: str, version: str) -> Self:
        """The ref name@version; ValueError saying the rule a part breaks."""
        try:
            return cls(Name(name), Version(version))
        except ValueError as e:
            raise ValueError(f"{f'{name}@{version}'!r} is not name@version: {e}") from None

    @classmethod
    def parse(cls, text: str) -> Self:
        name, sep, version = text.partition("@")
        if not sep:
            raise ValueError(f"{text!r} is not name@version")
        return cls.of(name, version)

    def __str__(self) -> str:
        return f"{self.name}@{self.version}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}.parse({str(self)!r})"

    def at_least(self, oldest: Ref) -> bool:
        """Whether this is `oldest` or a newer version of the same name, in Version's order."""
        return self.name == oldest.name and self.version >= oldest.version

    @classmethod
    def about(cls) -> str:
        """What a ref of this kind names, for its JSON Schema."""
        return f"name@version, e.g. {cls.EXAMPLE}"

    @classmethod
    def json_schema(cls) -> dict[str, Any]:
        """How a ref of this kind looks in a JSON Schema: the text a file writes."""
        return {
            "type": "string",
            "pattern": f"^{NAME}@{VERSION}$",
            "description": f"{cls.about()}. A name is {NAME_RULE}; a version is {VERSION_RULE}.",
        }

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> CoreSchema:
        return _as_text(cls, cls.parse)

    @classmethod
    def __get_pydantic_json_schema__(cls, schema: CoreSchema, handler: GetJsonSchemaHandler) -> JsonSchemaValue:
        return cls.json_schema()


REF_SCHEMA: dict[str, Any] = Ref.json_schema()
"""How a ref looks in a JSON Schema: the text a file writes, not the Ref it is read into."""


# The ref types: one for each kind of artifact (docs/var/artifacts.md, "What exists today").


class FileRef(Ref):
    """A ref to an artifact kept in a file of its own, or in a folder for a case: its type says
    where. The file is <folder>/<name>/<version><ENDING>, in the folder an environment gives the
    name `FOLDER` (runner.files.Environment.path)."""

    FOLDER: ClassVar[str] = ""
    """The folder's name in an environment: a registry of its deployment (`systems`), its cases
    (`cases`), or the repository's folder of a kind of manifest (`run-manifests`)."""
    ENDING: ClassVar[str] = ".yaml"
    WHERE: ClassVar[str] = ""
    """Where the file is in this repository, for people:
    artifacts/registry/systems/<name>/<version>.yaml."""

    def within(self, folder: Path) -> Path:
        """This ref's file in `folder`: <folder>/<name>/<version><ENDING>."""
        return folder / str(self.name) / f"{self.version}{self.ENDING}"

    @classmethod
    def about(cls) -> str:
        article = "An" if cls.KIND[0] in "aeiou" else "A"
        return f"{article} {cls.KIND}, name@version, e.g. {cls.EXAMPLE}: {cls.WHERE}"


class SystemRef(FileRef):
    """A system, read as the engine's System."""

    KIND = "system"
    EXAMPLE = "je-understanding@3.3"
    FOLDER = "systems"
    WHERE = "artifacts/registry/systems/<name>/<version>.yaml"


class PromptRef(FileRef):
    """A prompt: of a system's phase, or of an LLM judge. Its text is sent as it is."""

    KIND = "prompt"
    EXAMPLE = "understanding@3.2"
    FOLDER = "prompts"
    ENDING = ".md"
    WHERE = "artifacts/registry/prompts/<name>/<version>.md"


class SchemaRef(FileRef):
    """A JSON Schema of a case's input or of a system's answers."""

    KIND = "schema"
    EXAMPLE = "je-population@5"
    FOLDER = "schemas"
    WHERE = "artifacts/registry/schemas/<name>/<version>.yaml"


class ModelRef(FileRef):
    """A model config: which model answers, where it is, and its settings."""

    KIND = "model config"
    EXAMPLE = "sonnet-5.5-claude-code@2"
    FOLDER = "models"
    WHERE = "artifacts/registry/models/<name>/<version>.yaml"


class TestSetRef(FileRef):
    """A test set: the cases a run runs on."""

    __test__ = False  # not a test class, though pytest would take the name for one
    KIND = "test set"
    EXAMPLE = "ap-understanding@3.2"
    FOLDER = "testsets"
    WHERE = "artifacts/registry/testsets/<name>/<version>.yaml"


class CaseRef(FileRef):
    """A case. Its ref names the case's version folder, which holds bundle.json, the inputs, and
    the references evaluators read, such as a golden answer."""

    KIND = "case"
    EXAMPLE = "ap-fictitious-vendor-fy25@10"
    FOLDER = "cases"
    ENDING = ""
    WHERE = "data/cases/<name>/<version>/"


class EvaluatorRef(FileRef):
    """An evaluator: an LLM judge, whose file is in the registry, or a deterministic evaluator,
    whose ref is in its code (evaluation/evals/evaluators.py, evaluation/evals/rules.py,
    evaluation/evals/measures.py) and which has no file."""

    KIND = "evaluator"
    EXAMPLE = "one-matter@2"
    FOLDER = "evaluators"
    WHERE = "artifacts/registry/evaluators/<name>/<version>.yaml for an LLM judge, or the code of evaluation/evals/"


class EvaluatorSetRef(FileRef):
    """An evaluator set: the evaluators that judge records together."""

    KIND = "evaluator set"
    EXAMPLE = "understanding-meaning@3"
    FOLDER = "evaluator_sets"
    WHERE = "artifacts/registry/evaluator-sets/<name>/<version>.yaml"


class RunManifestRef(FileRef):
    """A run manifest: what one run runs."""

    KIND = "run manifest"
    EXAMPLE = "ap-understanding-scripted@11"
    FOLDER = "run-manifests"
    WHERE = "artifacts/run-manifests/<name>/<version>.yaml"


class ExperimentRef(FileRef):
    """An experiment: its arms, each a run manifest, and how many times each runs."""

    KIND = "experiment"
    EXAMPLE = "ap-understanding-sonnet-repeat@1"
    FOLDER = "experiments"
    WHERE = "evaluation/experiments/<name>/<version>.yaml"


class JudgingRef(FileRef):
    """A judging manifest: what one judging judges, and by which evaluator set."""

    KIND = "judging manifest"
    EXAMPLE = "ap-understanding-sonnet-repeat-checks@1"
    FOLDER = "judgings"
    WHERE = "evaluation/judgings/<name>/<version>.yaml"


class AnalysisRef(FileRef):
    """An analysis manifest: which judgings of an experiment one analysis reads, and what the
    experiment's question expects of their results."""

    KIND = "analysis manifest"
    EXAMPLE = "ap-understanding-sonnet-repeat-golden@1"
    FOLDER = "analyses"
    WHERE = "evaluation/analyses/<name>/<version>.yaml"


class PersonResultsRef(FileRef):
    """A file of a person's results: the result a person gives each trace on an evaluator's rule,
    in the examples, the tuning set or the validation set, for checking the evaluator against them
    (docs/evaluation/evaluators/evaluators.md, "What we need from evaluators now")."""

    KIND = "file of a person's results"
    EXAMPLE = "understanding-planted@1"
    FOLDER = "person-results"
    WHERE = "evaluation/person-results/<name>/<version>.yaml"


class PackageRef(Ref):
    """A package, by the version it reports, or Python. It names no file: its code is whatever is
    installed, and a change to it is a new version, given by hand."""

    KIND = "package"
    EXAMPLE = "phased@0.17.0"

    @classmethod
    def about(cls) -> str:
        return "A package or Python, name@version, e.g. phased@0.17.0, runner@0.5.0 or python@3.12.11"


class Shape(BaseModel):
    """What a file holds, with a fixed shape: each field is named, and any other key is a mistake.

    Each Shape is the original of its kind: the JSON Schemas in artifacts/file-schemas/ are
    generated from it, with its docstrings as their descriptions.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, use_attribute_docstrings=True)


T = TypeVar("T")


class Invalid(ValueError):
    """A file does not have the shape its kind says. The message lists every problem."""


@overload
def read(kind: type[T], data: Any, where: str, context: Any = None) -> T: ...
@overload
def read(kind: Any, data: Any, where: str, context: Any = None) -> Any: ...
def read(kind: Any, data: Any, where: str, context: Any = None) -> Any:
    """`data`, as read from `where`, as a `kind`; Invalid, listing every problem, if it is not one.

    `kind` is a Shape, a choice of Shapes told apart by one field (a model config's `api`), or any
    type Pydantic reads. `context` is what the check needs besides the data, such as the engine's
    `Expected` for a case's inputs.
    """
    try:
        return TypeAdapter(kind).validate_python(data, context=context)
    except ValidationError as e:
        problems: list[str] = []
        for error in e.errors():
            at = ".".join(str(p) for p in error["loc"] if p != "[key]")  # a bad key: at the key
            for line in error["msg"].removeprefix("Value error, ").splitlines():
                problems.append(f"  {at}: {line}" if at else f"  {line}")
        raise Invalid(f"{where} is not valid:\n" + "\n".join(problems)) from None
