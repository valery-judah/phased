"""A judging's results beside a person's results (docs/evaluation/evaluators/evaluators.md, "How an
evaluator can be wrong"): for each evaluator, its TPR and its TNR, and every trace where the two
disagree.
Run from evaluation/evals/:

    task eval:align -- ap-understanding-planted-faults-meaning@3 understanding-planted@1

A file of a person's results, evaluation/person-results/<name>/<version>.yaml, holds the result a
person gives a trace on one evaluator's rule: PASS, or FAIL with a note, for the trace or for one
item of it ("question 5"). Each trace is in one of three sets that share no trace: the examples, the
only traces the evaluator's prompt may show; the tuning set, to change the prompt by; and the
validation set, read once the prompt is final. Each set is counted apart, since only the validation
set measures the evaluator.

TPR is the share of the person's PASSes the evaluator passes too, a PASS counted as the positive;
TNR is the share of the person's FAILs it fails too. A low TNR means false PASSes. A trace the
evaluator gives no verdict on (NOT JUDGEABLE, NOT APPLICABLE, or nothing in the judging) is counted
apart, in neither share. The judging is read where it was kept, and nothing is written.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date
from typing import Annotated, Literal

import yaml
from artifacts import (
    CaseRef,
    EvaluatorRef,
    ExperimentRef,
    Invalid,
    JudgingRef,
    Name,
    PersonResultsRef,
    Shape,
    Version,
    read,
)
from pydantic import Field, model_validator

from evaluators import EvaluatorResult, VerdictResult
from judging import FOLDER, JudgingManifest, JudgingRecord, RecordPath, RunResult, environment, read_result
from runner import files

Set = Literal["examples", "tuning", "validation"]
SETS: tuple[Set, ...] = ("examples", "tuning", "validation")


class PersonResult(Shape):
    """The result a person gives one trace, or one item of it, on one evaluator's rule."""

    record: RecordPath
    """The record's folder in runs/, as a judging manifest lists it, such as
    ap-understanding-planted-faults or ap-understanding-sonnet-repeat@1/baseline/1."""
    case: CaseRef
    evaluator: Name
    """The evaluator's name, with no version: a result on its rule holds for each version."""
    item: str | None = None
    """The item's place, such as "question 5", for an evaluator that judges the answer part by
    part; None for the trace."""
    set: Set
    result: Literal["PASS", "FAIL"]
    note: str | None = None
    """Why, for a FAIL: what in the answer breaks the rule."""

    @model_validator(mode="after")
    def _a_fail_says_why(self) -> PersonResult:
        if self.result == "FAIL" and not self.note:
            raise ValueError("a FAIL has no note")
        return self


class PersonResults(Shape):
    """A file of a person's results (evaluation/person-results/<name>/<version>.yaml)."""

    kind: Literal["person-results"]
    id: Name
    version: Version
    by: str
    """Who gave the results."""
    when: date
    results: Annotated[list[PersonResult], Field(min_length=1)]

    @model_validator(mode="after")
    def _each_trace_once_and_in_one_set(self) -> PersonResults:
        seen: set[tuple[str, str, str, str | None]] = set()
        sets: dict[tuple[str, str, str], Set] = {}
        for r in self.results:
            unit = (str(r.evaluator), r.record, str(r.case), r.item)
            if unit in seen:
                raise ValueError(f"gives {r.evaluator} two results on {r.record} {r.case} {r.item or ''}".rstrip())
            seen.add(unit)
            trace = unit[:3]
            if sets.setdefault(trace, r.set) != r.set:
                raise ValueError(f"puts {r.record} {r.case} in two sets for {r.evaluator}")
        return self

    @property
    def ref(self) -> PersonResultsRef:
        return PersonResultsRef(self.id, self.version)


# The comparison

VERDICTS = ("PASS", "FAIL")


@dataclass(frozen=True)
class Pair:
    """A person's result beside one version of its evaluator's, on the same trace or item."""

    person: PersonResult
    evaluator: EvaluatorRef
    found: str
    """PASS or FAIL, NOT JUDGEABLE or NOT APPLICABLE, or `none` when the judging has nothing."""
    note: str | None = None

    @property
    def what(self) -> str:
        """false PASS, false FAIL, agrees, or no verdict."""
        if self.found not in VERDICTS:
            return "no verdict"
        if self.found == self.person.result:
            return "agrees"
        return f"false {self.found}"

    @property
    def where(self) -> str:
        return f"{self.person.record} {self.person.case}" + (f" {self.person.item}" if self.person.item else "")


def found(result: EvaluatorResult, item: str | None) -> tuple[str, str | None]:
    """The evaluator's verdict on the trace, or on one item of it, and its note or detail."""
    if not isinstance(result, VerdictResult):
        return "none", f"it gives {result.scale}s, and no verdict"
    if item is None:
        return result.result, result.note
    items = dict(result.items or {})
    for check in (result.checks or {}).values():
        items |= check.items or {}
    if item not in items:
        return "none", f"its result has no {item}"
    return items[item].result, items[item].detail


def pairs(record: JudgingRecord, results: dict[str, RunResult], person: PersonResults) -> tuple[list[Pair], int]:
    """Each of the person's results beside each version of its evaluator in the judging, and how
    many of them are on records the judging didn't judge or on evaluators its set doesn't have.
    `results` are the judging's result files, by the record's folder from runs/."""
    refs = [entry.evaluator for entry in record.evaluators]
    paired: list[Pair] = []
    left = 0
    for p in person.results:
        mine = [ref for ref in refs if ref.name == p.evaluator]
        run = results.get(p.record)
        if not mine or run is None:
            left += 1
            continue
        case = run.cases.get(p.case)
        for ref in mine:
            result = case.judges.get(ref) if case is not None else None
            if result is None:
                paired.append(Pair(p, ref, "none", "the judging has no result on it"))
            else:
                paired.append(Pair(p, ref, *found(result, p.item)))
    return paired, left


def share(agree: int, of: int, who: str) -> str:
    """How many of `of` agree, or why there is no share: no result of `who` with a verdict."""
    return f"{agree} of {of}, {agree / of:.0%}" if of else f"none: no {who} has a verdict of the evaluator's"


def report(judging: JudgingRef, person: PersonResults, paired: list[Pair], left: int) -> str:
    """For each evaluator and each set, its TPR and TNR, then every trace where it disagrees with
    the person or gives no verdict."""
    lines = [f"{judging} beside {person.ref}", f"  the person's results: {person.by}, {person.when}"]
    for ref in dict.fromkeys(p.evaluator for p in paired):
        for s in SETS:
            mine = [p for p in paired if p.evaluator == ref and p.person.set == s]
            if not mine:
                continue
            judged = [p for p in mine if p.found in VERDICTS]
            passes = [p for p in judged if p.person.result == "PASS"]
            fails = [p for p in judged if p.person.result == "FAIL"]
            tpr = share(sum(p.found == "PASS" for p in passes), len(passes), "PASS of the person's")
            tnr = share(sum(p.found == "FAIL" for p in fails), len(fails), "FAIL of the person's")
            lines += ["", f"{ref}, {s} set: {len(mine)} of the person's results", f"  TPR  {tpr}", f"  TNR  {tnr}"]
            if len(judged) < len(mine):
                lines.append(f"  no verdict on {len(mine) - len(judged)}, counted apart")
            for p in mine:
                if p.what != "agrees":
                    lines.append(f"  {p.what}  {p.where}: the person {p.person.result}, the evaluator {p.found}")
                    lines += [f"    the person: {p.person.note}"] if p.person.note else []
                    lines += [f"    the evaluator: {p.note}"] if p.note else []
    if not paired:
        lines += ["", "None of the person's results is on a record and an evaluator of this judging."]
    if left:
        lines += ["", f"{left} of the person's results are on records or evaluators this judging doesn't have."]
    return "\n".join(lines)


# The files


def kept(ref: JudgingRef) -> tuple[JudgingRecord, dict[str, RunResult]]:
    """A completed judging, as it was kept: its judging.yaml, and each run's result file by the
    record's folder from runs/. Invalid if it isn't there or didn't complete."""
    manifest = files.read_file(JudgingManifest, ref, files.local().path(ref))
    runs = environment(manifest.environment).records.folder
    prefix = f"{manifest.records}/" if isinstance(manifest.records, ExperimentRef) else ""
    folder = runs / prefix / FOLDER / str(ref)
    file = folder / "judging.yaml"
    if not file.is_file():
        raise Invalid(f"judging {ref} isn't kept: no {file}")
    record = read(JudgingRecord, yaml.safe_load(file.read_text()), str(file))
    if record.execution.status != "completed":
        raise Invalid(f"judging {ref} is {record.execution.status}")
    results = {}
    for run in record.runs:
        result = folder / f"{run.record}.json"
        if result.is_file():
            results[prefix + run.record] = read_result(result)
    return record, results


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: task eval:align -- <judging manifest> <file of a person's results>")
        return 2
    try:
        judging, given = JudgingRef.parse(argv[0]), PersonResultsRef.parse(argv[1])
        person = files.read_file(PersonResults, given, files.local().path(given))
        record, results = kept(judging)
    except (Invalid, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    print(report(judging, person, *pairs(record, results, person)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
