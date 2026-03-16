"""What a version names is kept (E3 in docs/evaluation/experiment-guarantees.md): every file of the
registry and every manifest is read as its kind, and every ref in it is looked for where its type
says its file is. Only what yaml.safe_load reads counts, so a removed version named as history in a
`#` comment doesn't. Each ref type also finds the files of its own kind, so the types agree with
the folders."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from artifacts import (
    AnalysisRef,
    CaseRef,
    EvaluatorRef,
    EvaluatorSetRef,
    ExperimentRef,
    FileRef,
    Invalid,
    JudgingRef,
    ModelRef,
    PackageRef,
    PersonResultsRef,
    PromptRef,
    Ref,
    RunManifestRef,
    SchemaRef,
    SystemRef,
    TestSetRef,
)
from phased import System
from pydantic import BaseModel

from alignment import PersonResults
from analysis import AnalysisManifest
from judging import EVALUATORS, EvaluatorSet, JudgingManifest
from models import EvaluatorFile
from runner import files
from runner.domain import Experiment, ModelConfig, RunManifest, TestSet
from streams import REPO

LOCAL = files.local()

KINDS: list[tuple[Any, type[FileRef]]] = [
    (System, SystemRef),
    (TestSet, TestSetRef),
    (ModelConfig, ModelRef),
    (EvaluatorFile, EvaluatorRef),
    (EvaluatorSet, EvaluatorSetRef),
    (RunManifest, RunManifestRef),
    (Experiment, ExperimentRef),
    (JudgingManifest, JudgingRef),
    (AnalysisManifest, AnalysisRef),
    (PersonResults, PersonResultsRef),
]
"""Each kind of file that names refs, and the type of the refs that name its files, which says
where they are in the environment. Prompts, schemas and cases name none."""


def refs_in(value: Any, at: str = "") -> Iterator[tuple[str, Ref]]:
    """Every ref in a file read as its kind, with the field it is in."""
    if isinstance(value, Ref):
        yield at, value
    elif isinstance(value, BaseModel):
        for name in type(value).model_fields:
            yield from refs_in(getattr(value, name), f"{at}.{name}" if at else name)
    elif isinstance(value, dict):
        for key, item in value.items():  # pyright: ignore[reportUnknownVariableType]
            yield from refs_in(key, at)
            yield from refs_in(item, f"{at}.{key}")
    elif isinstance(value, list | tuple):
        for n, item in enumerate(value):  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
            yield from refs_in(item, f"{at}[{n}]")


def names_nothing(ref: Ref) -> bool:
    """Whether no file is where `ref`'s type says its file is. A package names no file, and an
    evaluator may be code."""
    if isinstance(ref, PackageRef):
        return False
    if isinstance(ref, EvaluatorRef):
        return ref not in EVALUATORS and not LOCAL.path(ref).is_file()
    if isinstance(ref, CaseRef):
        return not (LOCAL.path(ref) / "bundle.json").is_file()
    assert isinstance(ref, FileRef), ref
    return not LOCAL.path(ref).is_file()


def test_every_ref_in_a_kept_file_names_a_file() -> None:
    problems: list[str] = []
    read = 0
    for kind, ref_type in KINDS:
        for path in sorted(LOCAL.folder(ref_type.FOLDER).glob("*/*.yaml")):
            ref = ref_type.of(path.parent.name, path.stem)
            try:
                found = files.read_file(kind, ref, path)  # Invalid if it isn't one, or is another ref
            except Invalid as e:
                problems.append(str(e))
                continue
            read += 1
            problems += [
                f"{path.relative_to(REPO)}: {at} names {named}, and no file holds it"
                for at, named in refs_in(found)
                if names_nothing(named)
            ]
            environment = getattr(found, "environment", None)
            if environment is not None and not (files.ENVIRONMENTS / f"{environment}.yaml").is_file():
                where = path.relative_to(REPO)
                problems.append(f"{where}: environment {environment}, and no environments/{environment}.yaml")
    assert read > 100
    assert problems == []


OWN: list[tuple[type[FileRef], str]] = [
    (SystemRef, "artifacts/registry/systems/*/*.yaml"),
    (PromptRef, "artifacts/registry/prompts/*/*.md"),
    (SchemaRef, "artifacts/registry/schemas/*/*.yaml"),
    (ModelRef, "artifacts/registry/models/*/*.yaml"),
    (TestSetRef, "artifacts/registry/testsets/*/*.yaml"),
    (EvaluatorRef, "artifacts/registry/evaluators/*/*.yaml"),
    (EvaluatorSetRef, "artifacts/registry/evaluator-sets/*/*.yaml"),
    (RunManifestRef, "artifacts/run-manifests/*/*.yaml"),
    (ExperimentRef, "evaluation/experiments/*/*.yaml"),
    (JudgingRef, "evaluation/judgings/*/*.yaml"),
    (AnalysisRef, "evaluation/analyses/*/*.yaml"),
    (PersonResultsRef, "evaluation/person-results/*/*.yaml"),
]


def test_each_ref_type_finds_the_files_of_its_kind() -> None:
    for ref_type, pattern in OWN:
        found = sorted(REPO.glob(pattern))
        assert found, pattern
        for path in found:
            ref = ref_type.of(path.parent.name, path.name.removesuffix(ref_type.ENDING))
            assert LOCAL.path(ref) == path
    cases = sorted(REPO.glob("data/cases/*/*/bundle.json"))
    assert cases
    for bundle in cases:
        assert LOCAL.path(CaseRef.of(bundle.parent.parent.name, bundle.parent.name)) == bundle.parent


def test_a_ref_of_another_kind_names_another_file() -> None:
    """The same text as a prompt and as a code evaluator: `streams@1` names the evaluator, and no
    prompt."""
    assert not names_nothing(EvaluatorRef.parse("streams@1"))
    assert names_nothing(PromptRef.parse("streams@1"))
    assert LOCAL.path(PromptRef.parse("streams@3.2")) == Path(REPO / "artifacts/registry/prompts/streams/3.2.md")
