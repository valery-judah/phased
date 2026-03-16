"""The evaluators (docs/evaluation/evaluators/evaluator-requirements.md): what judges one case trace
of a record and gives one result for it. In code an evaluator is an `Evaluator`.

A deterministic evaluator is code. One that gives verdicts runs several named checks, and its result
is theirs in common, with each check's result and detail (`checked`); one that gives numbers or
categories measures the answer and applies no check (measures.py). Its ref, what it judges, its
checks and its references are here, in its code; no file holds them. A change to its checks or to
the code it runs is a new version, given by hand. judging.py finds it by its ref in its EVALUATORS.
An LLM judge is a model asked one rule, from the prompt its file names (models.py).

An evaluator gives its results on one scale, which its version fixes (`Gives`,
docs/evaluation/evaluators/scales.md): verdicts, PASS or FAIL; categories, one of a closed set; or
numbers, each with its unit. It gives them once for the trace, or once for each item: a part of the
answer, such as a question, kept under its place with the input's ids it is about. A verdict
evaluator's result is its checks' or its items' result in common (`common`); a category or a number
evaluator has no result in common, since nobody has said which category or count is a pass.

This module holds the types and today's checks as deterministic evaluators: streams@1 (streams.py),
understanding@1 (understanding.py) and golden@1 (golden.py). rules.py holds the evaluators of rules
of the prompt understanding@3.2 that no check read before, and measures.py the evaluators that
measure and apply no rule."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal, get_args

from artifacts import CaseRef, EvaluatorRef, Name, SchemaRef, Shape, SystemRef
from pydantic import Discriminator, Field, Tag, model_validator

import golden
import streams
import understanding
from streams import Result

Verdict = Literal["PASS", "FAIL", "NOT JUDGEABLE", "NOT APPLICABLE"]
"""A result. PASS and FAIL are about the SUT. NOT JUDGEABLE: the trace can't support a result, such
as an answer that can't be read, or the evaluator can't give one, such as an LLM judge whose repeats
disagree. NOT APPLICABLE: the check doesn't apply to the case, such as a comparison with a golden
answer the case doesn't have."""
VERDICTS: tuple[Verdict, ...] = get_args(Verdict)
NoValue = Literal["NOT JUDGEABLE", "NOT APPLICABLE"]
"""What an evaluator gives in place of a number or a category: on no scale (J9), and never 0."""
NO_VALUES: tuple[NoValue, ...] = get_args(NoValue)
Scale = Literal["verdict", "category", "number"]
"""What an evaluator's values are: PASS or FAIL; one of a closed set of categories, with no order;
or a number in its unit."""
UNREADABLE = "the answer can't be read, so it isn't judged"
INPUT = "bundle.json"
"""The case's input, as a file of its version folder: a reference that holds no right answer."""


def common(results: Iterable[Verdict]) -> Verdict:
    """The result of several parts, the same rule at every level: an evaluator's checks or repeats,
    a case's evaluators, a run's cases. FAIL if any part fails; else NOT JUDGEABLE if any part is;
    else PASS, unless every part is NOT APPLICABLE."""
    found = set(results)
    if "FAIL" in found:
        return "FAIL"
    if "NOT JUDGEABLE" in found:
        return "NOT JUDGEABLE"
    return "NOT APPLICABLE" if found <= {"NOT APPLICABLE"} else "PASS"


@dataclass(frozen=True)
class Trace:
    """One case trace of a record, with what an evaluator needs to read it."""

    record: Path
    """The record's folder, which holds its run.yaml and a folder for each case."""
    system: SystemRef
    output: SchemaRef
    """The output schema of the record's system, such as understanding-update@4."""
    case: CaseRef
    folder: Path
    """The case's version folder, where its references are: bundle.json, answer_key.json,
    golden/golden.json."""

    def answer(self, phase: str, suffix: str = ".json") -> Path:
        return self.record / str(self.case) / f"{phase}{suffix}"


class Gives(Shape):
    """What an evaluator gives, fixed by its version (J1): in a deterministic evaluator's code, and
    copied into judging.yaml, so analysis knows each evaluator's scale before it reads a value (N5).
    An LLM judge gives verdicts."""

    scale: Scale = "verdict"
    categories: tuple[str, ...] | None = None
    """A category evaluator's closed set, with no order and no verdict word among them."""
    units: dict[str, str] | None = None
    """A number evaluator's values: each name -> its unit, such as {"words": "words"}."""

    @model_validator(mode="after")
    def _fits_its_scale(self) -> Gives:
        if self.scale == "category" and (not self.categories or set(self.categories) & set(VERDICTS)):
            raise ValueError("a category evaluator names its categories, and none of them is a verdict")
        if self.scale == "number" and not self.units:
            raise ValueError("a number evaluator names each of its values with its unit")
        if (self.scale != "category" and self.categories) or (self.scale != "number" and self.units):
            raise ValueError(f"a {self.scale} evaluator names no categories and no units")
        return self


class Item(Shape):
    """A verdict on one part of the answer, kept under its place ("question 5", "change SP1")."""

    about: tuple[str, ...]
    """The input's ids the part is about, sorted. Analysis pairs the items of two repeats, or of
    two arms, by them, never by their place (J10)."""
    result: Verdict
    detail: str | None = None


class CategoryItem(Shape):
    """One part of the answer, sorted into one of a category evaluator's categories."""

    about: tuple[str, ...]
    category: str
    """One of the evaluator's categories, or NOT JUDGEABLE when it can't be sorted."""
    detail: str | None = None


@dataclass(frozen=True)
class Judged:
    """The result of one check, and what the check found: what the code of a deterministic evaluator
    gives for each of its checks, with its items when it judges the answer part by part."""

    result: Verdict
    detail: str
    items: dict[str, Item] | None = None


def by_item(items: dict[str, Item], fine: str) -> Judged:
    """A check's result from its items: their result in common, with the detail of each item that
    isn't a PASS, or `fine` when there is none."""
    result = common(i.result for i in items.values())
    shown = [f"{place}: {i.detail}" for place, i in items.items() if i.result in ("FAIL", "NOT JUDGEABLE")]
    if result == "NOT APPLICABLE":
        return Judged(result, "nothing in this answer to judge", items)
    return Judged(result, "; ".join(shown) if shown else fine, items)


class Check(Shape):
    """One check of a deterministic evaluator, in a result file."""

    result: Verdict
    """Its items' result in common, when it has items."""
    detail: str
    items: dict[str, Item] | None = None


class Asked(Shape):
    """One answer of an LLM judge: PASS, or FAIL with a note saying why, for the trace or, for an
    evaluator asked about each question, for each question. NOT JUDGEABLE, with a note, when its
    answer can't be read."""

    result: Verdict
    note: str | None = None
    items: dict[str, Item] | None = None


class VerdictResult(Shape):
    """One verdict evaluator's result on one case trace. A deterministic evaluator's has its checks;
    an LLM evaluator's has a note when it fails, and its repeats when it is asked more than once. An
    evaluator that judges the answer part by part has its items, in its checks or in itself."""

    scale: Literal["verdict"] = "verdict"
    result: Verdict
    checks: dict[str, Check] | None = None
    items: dict[str, Item] | None = None
    note: str | None = None
    repeats: list[Asked] | None = None


class CategoryResult(Shape):
    """A category evaluator's result on one case trace: each item's category."""

    scale: Literal["category"] = "category"
    result: NoValue | None = None
    """Set only when nothing could be sorted, such as an answer that can't be read; it then has no
    items."""
    items: dict[str, CategoryItem] = Field(default_factory=dict)
    note: str | None = None


class NumberResult(Shape):
    """A number evaluator's result on one case trace: each of its values, in its unit."""

    scale: Literal["number"] = "number"
    values: dict[str, int | float | NoValue]
    """Every value the evaluator's version names, and no other."""
    note: str | None = None


def _scale(found: Any) -> str:
    return found.get("scale", "verdict") if isinstance(found, dict) else found.scale


EvaluatorResult = Annotated[
    Annotated[VerdictResult, Tag("verdict")]
    | Annotated[CategoryResult, Tag("category")]
    | Annotated[NumberResult, Tag("number")],
    Discriminator(_scale),
]
"""An evaluator's result, told apart by `scale`. A result written before the scales has none, and
reads as a verdict."""


def misfits(gives: Gives, result: VerdictResult | CategoryResult | NumberResult) -> list[str]:
    """Why `result` isn't on the scale its evaluator gives (J6): another scale, a number the version
    doesn't name or one missing, or a category outside its set."""
    if result.scale != gives.scale:
        return [f"a {result.scale} result, and the evaluator gives {gives.scale}s"]
    if isinstance(result, NumberResult) and set(result.values) != set(gives.units or {}):
        return [f"the values {sorted(result.values)}, and the evaluator names {sorted(gives.units or {})}"]
    if isinstance(result, CategoryResult):
        outside = {i.category for i in result.items.values()} - {*(gives.categories or ()), "NOT JUDGEABLE"}
        if outside:
            return [f"the categories {sorted(outside)}, which the evaluator doesn't name"]
    return []


def _refuses_nothing(trace: Trace) -> list[str]:
    return []


@dataclass(frozen=True)
class Evaluator:
    """An evaluator. It judges one case trace at a time, of records of one system, and gives one
    result, on the scale its version fixes (`gives`)."""

    ref: EvaluatorRef
    system: Name
    """The system it judges, by name."""
    phase: str
    outputs: tuple[SchemaRef, ...]
    """The output schemas it reads. A record of a system with another output schema is refused."""
    references: tuple[str, ...]
    """The files of a case's version folder it reads beside the trace: the input, `bundle.json`,
    or a right answer the case's maker wrote, such as `answer_key.json` or a golden answer."""
    judge: Callable[[Trace], VerdictResult | CategoryResult | NumberResult]
    refuse: Callable[[Trace], list[str]] = _refuses_nothing
    """What it finds wrong with a trace's references before any judging, such as a golden answer
    for another output schema."""
    gives: Gives = field(default_factory=Gives)
    """Its scale: verdicts, unless its code says categories or numbers."""

    @property
    def answers(self) -> tuple[str, ...]:
        """The right answers it compares the answer with: its references other than the input."""
        return tuple(r for r in self.references if r != INPUT)

    @property
    def reference_based(self) -> bool:
        """Whether it compares the answer with a right answer the case's maker wrote. A
        reference-free evaluator reads the answer against the input, or by itself, so it can read
        any case (docs/evaluation/evaluators/evaluators.md, "The kinds of evaluators")."""
        return bool(self.answers)

    def problems(self, trace: Trace) -> list[str]:
        """Why this evaluator can't judge `trace`, found before any judging (J5)."""
        if trace.system.name != self.system:
            return [f"{self.ref} judges {self.system}, and {trace.record} is a run of {trace.system}"]
        if trace.output not in self.outputs:
            reads = ", ".join(map(str, self.outputs))
            return [f"{self.ref} reads {reads}, and {trace.system} answers in {trace.output}"]
        return self.refuse(trace)


def checked(checks: tuple[str, ...], run: Callable[[Trace], dict[str, Judged]]) -> Callable[[Trace], VerdictResult]:
    """A deterministic evaluator: `run` gives each check's result, and the evaluator's result is
    theirs in common, with each check in the order of `checks`, and its items when it has them.
    ValueError if `run` gives a result for a check it doesn't list, or none for one it does, or a
    check's result that isn't its items' in common."""

    def judge(trace: Trace) -> VerdictResult:
        judged = run(trace)
        if set(judged) != set(checks):
            extra, missing = sorted(set(judged) - set(checks)), sorted(set(checks) - set(judged))
            raise ValueError(f"{trace.record} {trace.case}: extra {extra}, missing {missing}")
        for c, j in judged.items():
            if j.items is not None and j.result != common(i.result for i in j.items.values()):
                raise ValueError(f"{trace.record} {trace.case}: {c} is {j.result}, and its items in common aren't")
        found = {c: Check(result=judged[c].result, detail=judged[c].detail, items=judged[c].items) for c in checks}
        return VerdictResult(result=common(c.result for c in found.values()), checks=found)

    return judge


def counted(
    gives: Gives, run: Callable[[Trace], tuple[dict[str, int | float | NoValue], str | None]]
) -> Callable[[Trace], NumberResult]:
    """A number evaluator: `run` gives each value and a note, and the evaluator's result holds them
    in the order of its units. ValueError if `run` gives a value the version doesn't name, or none
    for one it does."""

    def judge(trace: Trace) -> NumberResult:
        values, note = run(trace)
        named = gives.units or {}
        if set(values) != set(named):
            raise ValueError(f"{trace.record} {trace.case}: the values {sorted(values)}, not {sorted(named)}")
        return NumberResult(values={name: values[name] for name in named}, note=note)

    return judge


def sorted_into(
    gives: Gives, run: Callable[[Trace], dict[str, CategoryItem] | None]
) -> Callable[[Trace], CategoryResult]:
    """A category evaluator: `run` gives each item's category, or None when the answer can't be
    read, which makes the result NOT JUDGEABLE, with no items. ValueError for a category outside the
    evaluator's set."""

    def judge(trace: Trace) -> CategoryResult:
        items = run(trace)
        if items is None:
            return CategoryResult(result="NOT JUDGEABLE", note=UNREADABLE)
        outside = {i.category for i in items.values()} - {*(gives.categories or ()), "NOT JUDGEABLE"}
        if outside:
            raise ValueError(f"{trace.record} {trace.case}: the categories {sorted(outside)} aren't the evaluator's")
        return CategoryResult(items=items)

    return judge


def from_results(
    checks: tuple[str, ...], results: list[Result], absent: dict[str, Judged] | None = None
) -> dict[str, Judged]:
    """The results of a checks file (streams.py, understanding.py, golden.py) as one result per
    check. A check with a failed result fails, with the details of its failed results; one whose
    results all pass passes. A check with no result gets its result in `absent`, or else NOT
    APPLICABLE: the case gives it nothing to judge. ValueError for a result of no check listed."""
    by_check: dict[str, list[Result]] = {}
    for result in results:
        if result.check not in checks:
            raise ValueError(f"{result.check!r} is none of the checks {checks}")
        by_check.setdefault(result.check, []).append(result)
    absent = absent or {}
    judged: dict[str, Judged] = {}
    for check in checks:
        found = by_check.get(check, [])
        failed = [r.detail for r in found if not r.passed]
        if failed:
            judged[check] = Judged("FAIL", "; ".join(failed))
        elif found:
            judged[check] = Judged("PASS", "; ".join(r.detail for r in found))
        else:
            judged[check] = absent.get(check, Judged("NOT APPLICABLE", "nothing in this case to judge"))
    return judged


def unreadable(checks: tuple[str, ...], results: list[Result]) -> dict[str, Judged] | None:
    """When the checks found the answer can't be read: `format` fails, if it is one of `checks`, and
    every other check is NOT JUDGEABLE. None when the answer was read."""
    if not (len(results) == 1 and results[0].check == "format" and not results[0].passed):
        return None
    return {
        c: Judged("FAIL", results[0].detail) if c == "format" else Judged("NOT JUDGEABLE", UNREADABLE) for c in checks
    }


# streams@1: streams.py on answers in transaction-streams@4 (je-streams@3.4 and later)

STREAMS_KEY = ("event found once", "rows", "months", "status", "topic and assertion", "no other stream")
"""The checks that read the case's events.yaml, its answer key."""
STREAMS_CHECKS = (
    "format",
    *STREAMS_KEY,
    "numbers in the table",
    "tie-out",
    "numbers in the text",
    "questions",
    "one question each",
    "questions per stream",
    "related stream named",
)


def _streams(trace: Trace) -> dict[str, Judged]:
    results = streams.check_case(trace.record, trace.system, trace.case, trace.folder)
    if (cannot := unreadable(STREAMS_CHECKS, results)) is not None:
        return cannot
    no_key = any(r.check == "answer key" for r in results)
    absent = (
        {c: Judged("NOT APPLICABLE", "the case has no events.yaml") for c in STREAMS_KEY}
        if no_key
        else {
            "no other stream": Judged("PASS", "every stream matches an event"),
            "topic and assertion": Judged("NOT APPLICABLE", "no event of the case has an audit focus"),
        }
    )
    absent["questions"] = Judged("NOT APPLICABLE", "no stream needs a question, and none was asked")
    return from_results(STREAMS_CHECKS, [r for r in results if r.check != "answer key"], absent)


STREAMS = Evaluator(
    ref=EvaluatorRef.parse("streams@1"),
    system=streams.SYSTEM,
    phase=streams.PHASE,
    outputs=(SchemaRef.parse("transaction-streams@4"),),
    references=("bundle.json", "events.yaml"),
    judge=checked(STREAMS_CHECKS, _streams),
)


# understanding@1: understanding.py on answers in understanding-update@3 and @4

UNDERSTANDING_KEY = ("key: streams", "key: coverage", "key: questions")
UNDERSTANDING_CHECKS = ("format", "rows", "streams", "changes", "questions", "numbers", *UNDERSTANDING_KEY)


def _understanding(trace: Trace) -> dict[str, Judged]:
    results = understanding.check_case(trace.record, trace.output, trace.case, trace.folder)
    if (cannot := unreadable(UNDERSTANDING_CHECKS, results)) is not None:
        return cannot
    absent = {c: Judged("NOT APPLICABLE", "the case has no planning answer key") for c in UNDERSTANDING_KEY}
    return from_results(UNDERSTANDING_CHECKS, [r for r in results if r.check != "answer key"], absent)


UNDERSTANDING = Evaluator(
    ref=EvaluatorRef.parse("understanding@1"),
    system=understanding.SYSTEM,
    phase=understanding.PHASE,
    outputs=(SchemaRef.parse("understanding-update@3"), understanding.OUTPUT),
    references=("bundle.json", "answer_key.json"),
    judge=checked(UNDERSTANDING_CHECKS, _understanding),
)


# golden@1: golden.py, the comparison with the case's golden answer, stage by stage

GOLDEN_CHECKS = (
    "stage 1: rows",
    "stage 1: grouping",
    "stage 1: fields",
    "stage 1: unexpected users",
    "stage 2: threshold",
    "stage 2: coverage",
    "stage 2: covered_by",
    "stage 2: corroborate_with",
    "stage 3: needed",
    "stage 3: topic",
    "stage 3: assertion",
    "stage 3: ask",
    "stage 3: nothing extra",
    "stage 4: not_assessed",
)
GOLDEN_FILE = "golden/golden.json"


def _golden(trace: Trace) -> dict[str, Judged]:
    results = golden.compare_case(trace.record, trace.output, trace.case, trace.folder)
    if results[0].check == "format":
        return {c: Judged("NOT JUDGEABLE", UNREADABLE) for c in GOLDEN_CHECKS}
    if len(results) == 1:  # the case has no golden answer; one for another schema is refused before
        return {c: Judged("NOT APPLICABLE", "the case has no golden answer") for c in GOLDEN_CHECKS}
    judged = from_results(GOLDEN_CHECKS, results[1:])
    if not json.loads((trace.folder / GOLDEN_FILE).read_text())["reviewed_by"]:
        note = "(the golden answer is not reviewed yet)"
        judged = {c: Judged(j.result, f"{j.detail} {note}") for c, j in judged.items()}
    return judged


def _golden_refuses(trace: Trace) -> list[str]:
    file = trace.folder / GOLDEN_FILE
    if not file.exists():
        return []
    output = SchemaRef.parse(json.loads(file.read_text())["output"])
    if output == trace.output:
        return []
    return [f"{file} is an answer in {output}, and {trace.record} is in {trace.output}"]


GOLDEN = Evaluator(
    ref=EvaluatorRef.parse("golden@1"),
    system=understanding.SYSTEM,
    phase=understanding.PHASE,
    outputs=(understanding.OUTPUT,),
    references=("bundle.json", GOLDEN_FILE),
    judge=checked(GOLDEN_CHECKS, _golden),
    refuse=_golden_refuses,
)
