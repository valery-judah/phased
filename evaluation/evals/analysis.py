"""Analysis (docs/evaluation/analysis.md; its design record is analysis-model.md): what the
results of an experiment's judgings say, summed up in a fixed order, and the experiment's question
answered from that. Run from evaluation/evals/:

    task eval:tables -- ap-understanding-sonnet-repeat@1
    task eval:analyse -- ap-understanding-sonnet-repeat-golden@1

The first reads every completed judging of the experiment's records, in
runs/<experiment>@<version>/judgings/, and prints for each one the case summaries and the
measurements. It writes nothing. The second carries out an analysis manifest,
evaluation/analyses/<name>/<version>.yaml: it reads the judgings the manifest names, says whether
each of its conditions is met, concludes, and keeps that beside the judgings:

    runs/<experiment>@<version>/analyses/<analysis>@<version>/
      analysis.yaml   what was read, by what, and how the analysis ended
      result.json     the conclusion, and everything it was reached from
      charts.html     its charts, from result.json (charts.py), which can be written again

It calls no model, starts no run, and writes only to that folder and to the index of every kept
analysis's charts, runs/charts.html (N1). Everything is read and checked, and everything computed,
before anything is kept. An analysis manifest version is analysed once, as a judging manifest
version is judged once.

The levels, each made from the one before it and from nothing else:

    observations     arm × repeat × case × evaluator   one evaluator's result on one trace, or
                                                       one check's
    case summaries   arm × case × evaluator            the case's repeats, and whether they agree
    measurements     arm × evaluator                   a summary over the arm's cases
    comparisons      arm × evaluator                   an arm beside the baseline, case by case
    conditions       met, opposite, neither or undetermined: what one of those is expected to be
    conclusion       supported, contradicted, inconclusive or undetermined

Each value is on its evaluator's scale, which the judging's judging.yaml says (`gives`): a verdict,
PASS or FAIL; a category; or a number. NOT JUDGEABLE and NOT APPLICABLE are on no scale. An
evaluator that judges the answer part by part gives a value for each item, kept under the input's
ids it is about, and the items of two repeats or two arms are paired by those ids
(docs/evaluation/evaluators/scales.md). A category evaluator's items also give, for each trace,
how many of them are in each category, as numbers. Each level has a rule for each scale; items are
summed up for each case, and never over cases.

A condition reads one arm (`stable`, `all pass`), or an arm's comparison with the baseline, case by
case, by the manifest's rule (`improved`, `not worsened`, `unchanged`). It reads an evaluator that
gives verdicts, or one of its checks; a condition on a number or a category is refused (N5), until a
person says what difference counts. A result that is NOT JUDGEABLE because the SUT's answer can't be
read is counted as a FAIL. Making an analysis again to check it isn't built."""

from __future__ import annotations

import platform
import statistics
import sys
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Annotated, Literal, TypeVar

import yaml
from artifacts import (
    AnalysisRef,
    CaseRef,
    EvaluatorRef,
    ExperimentRef,
    Invalid,
    JudgingRef,
    Name,
    PackageRef,
    Shape,
    Version,
    read,
)
from pydantic import Field, field_validator

from evaluators import (
    NO_VALUES,
    UNREADABLE,
    CategoryItem,
    CategoryResult,
    Gives,
    Item,
    NumberResult,
    Scale,
    Verdict,
    VerdictResult,
)
from judging import FOLDER, Execution, JudgingRecord, environment, evals_version, now, read_result
from runner import files
from runner.domain import ANALYSES, Experiment

# The observations


Value = Verdict | str | int | float
"""A value on a scale (a verdict, a category or a number), or NOT JUDGEABLE or NOT APPLICABLE."""


@dataclass(frozen=True)
class Observation:
    """One value about one case trace: one evaluator's result on it, one check's, one number's, or
    one item's."""

    run: str
    """The run id of the record, which leads back to its result file and its traces (N8)."""
    arm: Name
    repeat: int
    case: CaseRef
    judge: EvaluatorRef
    check: str | None
    """The check's name, for a deterministic evaluator's check; a number's name; or a category's,
    for how many of a category evaluator's items are in it. None for the evaluator's own result."""
    value: Value
    unreadable: bool = False
    """True when the result file says NOT JUDGEABLE because the answer can't be read, and `value`
    is the FAIL it is counted as."""
    scale: Scale = "verdict"
    item: str | None = None
    """An item's key: the input's ids it is about, as `AE1, SP1`, then `#2` for a second item of
    one answer with the same ids. None for a value of the trace."""
    place: str | None = None
    """An item's place in its answer, such as `question 5`, for a person to read."""


@dataclass(frozen=True)
class Judging:
    """One completed judging of an experiment's records, as analysis reads it."""

    record: JudgingRecord
    folder: Path

    @property
    def ref(self) -> JudgingRef:
        return self.record.judging


def judgings(experiment: ExperimentRef, runs: Path) -> tuple[list[Judging], list[str]]:
    """Every completed judging of the experiment's records, in runs/<experiment>/judgings/, and a
    line for each folder there that isn't one."""
    found, left_out = [], []
    for folder in sorted((runs / str(experiment) / FOLDER).glob("*/")):
        file = folder / "judging.yaml"
        if not file.exists():
            left_out.append(f"{folder.name} has no judging.yaml")
            continue
        record = read(JudgingRecord, yaml.safe_load(file.read_text()), str(file))
        if record.execution.status != "completed":
            left_out.append(f"{folder.name} is {record.execution.status}")
        elif record.records != experiment:
            left_out.append(f"{folder.name} judged {record.records}")
        else:
            found.append(Judging(record, folder))
    return found, left_out


def observations(judging: Judging) -> list[Observation]:
    """Every result of a judging as observations: for each run, case and evaluator, the evaluator's
    result and each of its checks', each of its numbers, or for a category evaluator how many items
    are in each category, and each item's value. This is the one place that knows how a result file
    is laid out. A run whose result file is gone gives none, and its case summaries count it as
    missing (N3).

    A verdict that is NOT JUDGEABLE because the SUT's answer can't be read is counted as a FAIL: the
    fault is the SUT's, and the answer kept no rule it couldn't be read for. An evaluator says so
    with the detail or the note UNREADABLE. Any other NOT JUDGEABLE stays a missing value, and so
    does a number or a category of an answer that can't be read: neither scale has a FAIL."""
    found = []
    for judged in judging.record.runs:
        file = judging.folder / f"{judged.record}.json"
        if judged.repeat is None or not file.exists():
            continue
        arm, number = judged.repeat.arm, judged.repeat.number
        for case, case_result in read_result(file).cases.items():
            for judge, given in case_result.judges.items():
                where = (judged.run, arm, number, case, judge)
                found += observed(where, given, judging.record.gives.get(judge, Gives()))
    return found


AnyItem = TypeVar("AnyItem", Item, CategoryItem)


def keyed(items: dict[str, AnyItem]) -> list[tuple[str, str, AnyItem]]:
    """Each item with its key, the ids it is about, and a number for a second item of one answer
    with the same ids, and its place."""
    seen: Counter[str] = Counter()
    found: list[tuple[str, str, AnyItem]] = []
    for place, item in items.items():
        ids = ", ".join(item.about) or "nothing"
        seen[ids] += 1
        found.append((ids if seen[ids] == 1 else f"{ids} #{seen[ids]}", place, item))
    return found


def observed(
    where: tuple[str, Name, int, CaseRef, EvaluatorRef],
    given: VerdictResult | CategoryResult | NumberResult,
    gives: Gives,
) -> list[Observation]:
    """The observations of one evaluator's result on one trace."""
    if isinstance(given, NumberResult):
        return [Observation(*where, name, value, scale="number") for name, value in given.values.items()]
    if isinstance(given, CategoryResult):
        counts = [
            Observation(*where, category, given.result or sum(i.category == category for i in given.items.values()))
            for category in gives.categories or ()
        ]
        items = [
            Observation(*where, None, i.category, scale="category", item=k, place=p) for k, p, i in keyed(given.items)
        ]
        return [replace(o, scale="number") for o in counts] + items
    checks = given.checks or {}
    cannot = {name for name, c in checks.items() if (c.result, c.detail) == ("NOT JUDGEABLE", UNREADABLE)}
    own = given.result == "NOT JUDGEABLE" and (bool(cannot) or given.note == UNREADABLE)
    found = [Observation(*where, None, "FAIL" if own else given.result, own)]
    for name, c in checks.items():
        found.append(Observation(*where, name, "FAIL" if name in cannot else c.result, name in cannot))
        found += [Observation(*where, name, i.result, item=k, place=p) for k, p, i in keyed(c.items or {})]
    found += [Observation(*where, None, i.result, item=k, place=p) for k, p, i in keyed(given.items or {})]
    return found


# The case summaries

Agreement = Literal["all pass", "all fail", "mixed", "the same", "incomplete", "not applicable"]
"""Whether a case's repeats agree, for one arm and one evaluator, check, number or item. Mixed: at
least one PASS and one FAIL, or two categories or two numbers, whatever the other repeats are. The
same: every repeat gives one category or one number. Incomplete: a repeat is missing, NOT
JUDGEABLE or NOT APPLICABLE, and the others agree. Not applicable: every repeat is NOT
APPLICABLE, so the case is left out of the evaluator's measurement."""
NOT_ALL_PASS: tuple[Agreement, ...] = ("all fail", "mixed", "incomplete")
"""What a person should look at, for a verdict."""


def written(value: object) -> str:
    """A number as it is written, with no trailing .0, or any other value as it is."""
    return f"{value:g}" if isinstance(value, float) else str(value)


def spread(values: list[int | float], repeats: int) -> str:
    """Such as `145, 149, 153  med 149`: the values from the lowest, then their median when every
    repeat has one."""
    text = ", ".join(written(v) for v in sorted(values))
    return f"{text}  med {written(statistics.median(values))}" if len(values) == repeats else f"{text}  incomplete"


@dataclass(frozen=True)
class CaseSummary:
    """The repeats of one case, collapsed: what one evaluator, check, number or item gave it in each
    repeat of one arm."""

    arm: Name
    case: CaseRef
    judge: EvaluatorRef
    check: str | None
    repeats: int
    """How many repeats the arm should have, as the experiment says."""
    observations: tuple[Observation, ...]
    """What it was made from: one for each repeat that has a result."""
    scale: Scale = "verdict"
    item: str | None = None
    """The item's key, for an item: the input's ids it is about."""
    absent: int = 0
    """For an item, the repeats whose answer was read and has no item with these ids."""

    def count(self, value: Value) -> int:
        return sum(o.value == value for o in self.observations)

    def values(self) -> list[Value]:
        """The values on the scale, in the order of the repeats: no NOT JUDGEABLE or NOT
        APPLICABLE."""
        return [o.value for o in sorted(self.observations, key=lambda o: o.repeat) if o.value not in NO_VALUES]

    @property
    def places(self) -> tuple[str, ...]:
        """An item's places in its answers, each once."""
        return tuple(dict.fromkeys(o.place for o in self.observations if o.place is not None))

    @property
    def missing(self) -> int:
        return self.repeats - len(self.observations) - self.absent

    @property
    def agreement(self) -> Agreement:
        if self.scale == "verdict":
            passes, fails = self.count("PASS"), self.count("FAIL")
            if passes and fails:
                return "mixed"
            if passes == self.repeats:
                return "all pass"
            if fails == self.repeats:
                return "all fail"
        else:
            values = self.values()
            if len(set(values)) > 1:
                return "mixed"
            if len(values) == self.repeats:
                return "the same"
        return "not applicable" if self.count("NOT APPLICABLE") == self.repeats else "incomplete"

    def shown(self) -> str:
        """Such as `2 of 3  mixed`: how many repeats pass, out of those that pass or fail; a
        category for each repeat; or a number's values and their median. Then what else there is
        (N4)."""
        if self.agreement == "not applicable":
            return "not applicable"
        if self.scale == "verdict":
            text = f"{self.count('PASS')} of {self.count('PASS') + self.count('FAIL')}  {self.agreement}"
        elif self.scale == "category":
            text = ", ".join(map(str, self.values())) + f"  {self.agreement}"
        else:
            text = spread([v for v in self.values() if isinstance(v, int | float)], self.repeats)
        others = {v: self.count(v) for v in NO_VALUES} | {"absent": self.absent, "missing": self.missing}
        named = ", ".join(f"{n} {what}" for what, n in others.items() if n)
        return f"{text}: {named}" if named else text


Key = tuple[CaseRef, EvaluatorRef, str | None, str | None]
"""What a case summary is of, beside its arm: the case, the evaluator, the check or number, and the
item."""


def case_summaries(found: Iterable[Observation], arms: Iterable[Name], repeats: int) -> list[CaseSummary]:
    """The repeats collapsed: one summary for each case, evaluator, check, number and item that has
    an observation, in each arm. An arm with no observation of one still gets its summary, with
    every repeat missing (N3). An item that some repeats of an arm have is absent from the others
    whose answers gave items of the same check, and missing from those that gave none."""
    found = list(found)
    by: dict[tuple[Name, CaseRef, EvaluatorRef, str | None, str | None], list[Observation]] = {}
    for o in found:
        by.setdefault((o.arm, o.case, o.judge, o.check, o.item), []).append(o)
    scales: dict[tuple[CaseRef, EvaluatorRef, str | None, str | None], Scale] = {
        key[1:]: obs[0].scale for key, obs in by.items()
    }
    read: dict[tuple[Name, CaseRef, EvaluatorRef, str | None], set[int]] = {}
    for o in found:
        if o.item is not None:
            read.setdefault((o.arm, o.case, o.judge, o.check), set()).add(o.repeat)
    summaries = []
    for key in dict.fromkeys(key[1:] for key in by):
        case, judge, check, item = key
        for arm in arms:
            observations = tuple(by.get((arm, *key), ()))
            absent = 0
            if item is not None:
                have = {o.repeat for o in observations}
                absent = len(read.get((arm, case, judge, check), set()) - have)
            summaries.append(CaseSummary(arm, case, judge, check, repeats, observations, scales[key], item, absent))
    return summaries


# The measurements

ENOUGH_FOR_A_RATE = 20
"""With fewer cases than this, a measurement shows counts and no percentage."""


@dataclass(frozen=True)
class Measurement:
    """The cases of one arm, collapsed, for one evaluator or one check. It is made from case
    summaries and never from observations: the case is the unit (N6)."""

    arm: Name
    judge: EvaluatorRef
    check: str | None
    cases: tuple[CaseSummary, ...]

    def count(self, agreement: Agreement) -> int:
        return sum(c.agreement == agreement for c in self.cases)

    @property
    def applicable(self) -> int:
        return len(self.cases) - self.count("not applicable")

    @property
    def pass_rate(self) -> float | None:
        """The mean, over the cases that are all pass, all fail or mixed, of the share of the
        case's repeats that pass, among those that pass or fail. None when there is no such case."""
        counted = [c for c in self.cases if c.agreement in ("all pass", "all fail", "mixed")]
        shares = [c.count("PASS") / (c.count("PASS") + c.count("FAIL")) for c in counted]
        return sum(shares) / len(shares) if shares else None

    def shown(self) -> str:
        """Such as `2 of 3 all pass, 1 mixed`: pass^k as a count of cases, then every other kind of
        case, and the cases left out (N4)."""
        if not self.applicable:
            return "not applicable"
        text = f"{self.count('all pass')} of {self.applicable} all pass"
        for other in (*NOT_ALL_PASS, "not applicable"):
            if self.count(other):
                text += f", {self.count(other)} {other}"
        rate = self.pass_rate
        return text if rate is None or self.applicable < ENOUGH_FOR_A_RATE else f"{text}, pass rate {rate:.0%}"


def measurements(summaries: Iterable[CaseSummary]) -> list[Measurement]:
    """The cases collapsed: one measurement for each arm, evaluator and check that gives verdicts.
    An item belongs to one case, so items aren't collapsed over cases; numbers over cases are in the
    tables (`medians`)."""
    by: dict[tuple[Name, EvaluatorRef, str | None], list[CaseSummary]] = {}
    for s in summaries:
        if s.scale == "verdict" and s.item is None:
            by.setdefault((s.arm, s.judge, s.check), []).append(s)
    return [Measurement(*key, tuple(found)) for key, found in by.items()]


# The comparisons

Change = Literal[
    "improved",
    "worsened",
    "changed",
    "higher",
    "lower",
    "the same",
    "within the spread",
    "undetermined",
    "not applicable",
]
"""What became of one case between the baseline and another arm, for one evaluator, check, number or
item. Improved and worsened are for verdicts, changed for categories, higher and lower for
numbers."""
Rule = Literal["ranges@1"]
"""How a change is counted: a function with a name and a version, in RULES."""


def ranges(baseline: CaseSummary, other: CaseSummary) -> Change:
    """ranges@1: a case changed when the ranges of the two arms' repeats don't overlap. On PASS and
    FAIL that is: the repeats of each arm all agree, and the two arms disagree. On categories: each
    arm's repeats agree on one category, and the two categories differ. On numbers: every value of
    one arm is below every value of the other, higher or lower, since a number has no better end;
    ranges that touch are within the spread, and ranges apart are undetermined when a repeat has no
    value, which could fall between them. A mixed arm makes the case within the spread, and an
    incomplete one undetermined. A case that is not applicable in both arms is left out; in one
    arm only, it is undetermined."""
    found = (baseline.agreement, other.agreement)
    if found == ("not applicable", "not applicable"):
        return "not applicable"
    if "incomplete" in found or "not applicable" in found:
        return "undetermined"
    if baseline.scale == "number":
        ours = [v for v in baseline.values() if isinstance(v, int | float)]
        theirs = [v for v in other.values() if isinstance(v, int | float)]
        if len({*ours, *theirs}) == 1:
            return "the same"
        if max(theirs) >= min(ours) and min(theirs) <= max(ours):
            return "within the spread"
        if len(ours) < baseline.repeats or len(theirs) < other.repeats:
            return "undetermined"
        return "lower" if max(theirs) < min(ours) else "higher"
    if "mixed" in found:
        return "within the spread"
    if baseline.scale == "category":
        return "the same" if set(baseline.values()) == set(other.values()) else "changed"
    if baseline.agreement == other.agreement:
        return "the same"
    return "improved" if other.agreement == "all pass" else "worsened"


RULES: dict[Rule, Callable[[CaseSummary, CaseSummary], Change]] = {"ranges@1": ranges}


@dataclass(frozen=True)
class Comparison:
    """One arm set beside the baseline, case by case, for one evaluator or one check. It is made
    from the two arms' case summaries, on the same cases (N7)."""

    baseline: Name
    arm: Name
    judge: EvaluatorRef
    check: str | None
    rule: Rule
    cases: tuple[tuple[CaseSummary, CaseSummary, Change], ...]
    """For each case: the baseline's summary, the arm's, and what became of the case."""
    scale: Scale = "verdict"
    item: str | None = None
    """The item's key, for a comparison of one item."""

    def count(self, change: Change) -> int:
        return sum(found == change for _, _, found in self.cases)

    @property
    def applicable(self) -> int:
        return len(self.cases) - self.count("not applicable")

    def shown(self) -> str:
        """Such as `3 cases: 1 improved, 2 the same`: every kind of case there is (N4)."""
        if not self.applicable:
            return "not applicable"
        kinds: tuple[Change, ...] = (
            "improved",
            "worsened",
            "changed",
            "higher",
            "lower",
            "the same",
            "within the spread",
            "undetermined",
        )
        counts = ", ".join(f"{self.count(k)} {k}" for k in (*kinds, "not applicable") if self.count(k))
        return f"{plural(self.applicable, 'case')}: {counts}"


def comparisons(summaries: Iterable[CaseSummary], baseline: Name, rule: Rule) -> list[Comparison]:
    """Each arm beside the baseline: one comparison for each other arm, evaluator, check, number and
    item, with each case of the arm set beside the same case of the baseline. Items are paired by
    the ids they are about (J10)."""
    by: dict[tuple[Name, EvaluatorRef, str | None, str | None], dict[CaseRef, CaseSummary]] = {}
    for s in summaries:
        by.setdefault((s.arm, s.judge, s.check, s.item), {})[s.case] = s
    found = []
    for (arm, judge, check, item), cases in by.items():
        if arm == baseline:
            continue
        beside = by[(baseline, judge, check, item)]
        pairs: tuple[tuple[CaseSummary, CaseSummary, Change], ...] = tuple(
            (beside[case], s, RULES[rule](beside[case], s)) for case, s in cases.items()
        )
        scale = next(iter(cases.values())).scale
        found.append(Comparison(baseline, arm, judge, check, rule, pairs, scale, item))
    return found


# The analysis manifest

OneArm = Literal["stable", "all pass"]
"""What a condition expects of one arm's measurement. `stable`: no case is mixed. `all pass`: every
case is all pass."""
Compares = Literal["improved", "not worsened", "unchanged"]
"""What a condition expects of an arm's comparison with the baseline."""
Expect = Compares | OneArm
COMPARES: tuple[Expect, ...] = ("improved", "not worsened", "unchanged")
OTHERS = "others"
"""What a condition reads when it reads every evaluator and every check, in the judgings, that no
other condition names."""


@dataclass(frozen=True)
class Target:
    """What a condition reads: an evaluator's own result, or one check of a deterministic evaluator,
    written with its evaluator, as `numbers@1/as written`."""

    judge: EvaluatorRef
    check: str | None = None

    @classmethod
    def parse(cls, text: str) -> Target:
        judge, _, check = text.partition("/")
        return cls(EvaluatorRef.parse(judge), check or None)

    def __str__(self) -> str:
        return f"{self.judge}/{self.check}" if self.check else str(self.judge)


class Condition(Shape):
    """One thing the experiment's question expects of the results."""

    reads: str
    """An evaluator, by ref, or one of its checks: `golden@1`, `numbers@1/as written`. Or `others`.
    The field isn't named `on`, which YAML reads as the boolean true."""
    expect: Expect
    arm: Name | None = None
    """The arm it reads, or the arm it compares with the baseline. Left out when only one arm can
    be meant: the experiment's one arm, or its one arm beside the baseline."""

    @field_validator("reads")
    @classmethod
    def _names_a_judge(cls, reads: str) -> str:
        if reads != OTHERS:
            Target.parse(reads)
        return reads

    @property
    def target(self) -> Target | None:
        """What it reads, or None when it reads the others."""
        return None if self.reads == OTHERS else Target.parse(self.reads)


class AnalysisManifest(Shape):
    """What one analysis reads and what it expects (evaluation/analyses/<name>/<version>.yaml), as a
    judging manifest says what one judging judges."""

    kind: Literal["analysis"]
    id: Name
    version: Version
    experiment: ExperimentRef
    """The experiment whose results it reads."""
    judgings: Annotated[list[JudgingRef], Field(min_length=1)]
    """The judgings it reads: each a completed judging of that experiment's records."""
    baseline: Name | None = None
    """The arm every other arm is compared with. Left out when nothing is compared."""
    rule: Rule | None = None
    """How a change is counted. It comes with `baseline`."""
    conditions: tuple[Condition, ...] = ()
    """Left out when the analysis ends in its tables, with no conclusion."""
    exploratory: bool = False
    """True when the manifest was written after the results were read (N9)."""

    @property
    def ref(self) -> AnalysisRef:
        return AnalysisRef(self.id, self.version)


@dataclass(frozen=True)
class Plan:
    """An analysis read and checked: what it reads, and where it keeps its output."""

    manifest: AnalysisManifest
    experiment: Experiment
    judgings: tuple[Judging, ...]
    folder: Path

    def judges(self) -> list[EvaluatorRef]:
        """Every evaluator of the judgings' evaluator sets, once for each judging that has it."""
        return [e.evaluator for j in self.judgings for e in j.record.evaluators]

    def arm(self, condition: Condition) -> Name | None:
        """The arm a condition reads, or compares with the baseline: the one it names, or the only
        one it can mean. None when it names none and several could be meant."""
        if condition.arm is not None:
            return condition.arm
        compares = condition.expect in COMPARES
        could = [arm for arm in self.experiment.arms if not compares or arm != self.manifest.baseline]
        return could[0] if len(could) == 1 else None


def plan(manifest: AnalysisManifest, experiment: Experiment, runs: Path) -> Plan:
    """The analysis of `manifest`, checked before anything is computed. Invalid, listing every
    problem, unless each judging is a completed judging of the experiment's records in `runs`, no
    evaluator is in two of them, the baseline is an arm and comes with a rule, each condition reads
    an arm of the experiment and an evaluator that one of the judgings has, a condition that
    compares has a baseline to compare with, and this version wasn't analysed before."""
    base = runs / str(manifest.experiment)
    folder = base / ANALYSES / str(manifest.ref)
    problems = [f"{folder} is there: an analysis manifest version is analysed once"] if folder.exists() else []
    if len(set(manifest.judgings)) != len(manifest.judgings):
        problems.append("it lists a judging twice")
    completed = {j.ref: j for j in judgings(manifest.experiment, runs)[0]}
    problems += [
        f"{ref} is not a completed judging of {manifest.experiment} in {base / FOLDER}"
        for ref in manifest.judgings
        if ref not in completed
    ]
    found = Plan(manifest, experiment, tuple(completed[ref] for ref in manifest.judgings if ref in completed), folder)
    judges = found.judges()
    scales = {
        e.evaluator: j.record.gives.get(e.evaluator, Gives()).scale for j in found.judgings for e in j.record.evaluators
    }
    problems += [f"{judge} is in two of the judgings" for judge in dict.fromkeys(judges) if judges.count(judge) > 1]
    arms = ", ".join(map(str, experiment.arms))
    baseline = manifest.baseline
    if baseline is not None and baseline not in experiment.arms:
        problems.append(f"the baseline is {baseline}, and {experiment.ref} has {arms}")
    if (baseline is None) != (manifest.rule is None):
        problems.append("`baseline` and `rule` come together: an arm to compare with, and how a change is counted")
    for c in manifest.conditions:
        arm = found.arm(c)
        if c.expect in COMPARES and baseline is None:
            problems.append(f"the condition on {c.reads} expects `{c.expect}`, and the manifest names no baseline")
        elif arm is None:
            problems.append(f"the condition on {c.reads} names no arm, and {experiment.ref} has several: {arms}")
        elif arm not in experiment.arms:
            problems.append(f"the condition on {c.reads} names the arm {arm}, and {experiment.ref} has {arms}")
        elif c.expect in COMPARES and arm == baseline:
            problems.append(f"the condition on {c.reads} compares the baseline, {arm}, with itself")
        if c.target is not None and c.target.judge not in judges:
            problems.append(f"the condition on {c.reads}: {c.target.judge} is in none of the judgings")
        elif c.target is not None and scales[c.target.judge] != "verdict":
            problems.append(
                f"the condition on {c.reads}: {c.target.judge} gives {scales[c.target.judge]}s, and a condition reads"
                " verdicts only, until a person says what difference counts on another scale (N5)"
            )
    if problems:
        raise Invalid(f"analysis {manifest.ref} can't start:\n  " + "\n  ".join(problems))
    return found


# Conditions and the conclusion

Outcome = Literal["met", "opposite", "neither", "undetermined"]
Conclusion = Literal["supported", "contradicted", "inconclusive", "undetermined"]


@dataclass(frozen=True)
class Read:
    """What a condition found on one evaluator or check: its result there, and the measurement or
    the comparison it read (N8)."""

    target: Target
    result: Outcome
    of: Measurement | Comparison


@dataclass(frozen=True)
class ConditionResult:
    """Whether one condition holds, on the arm it reads, and what it read: one evaluator or check,
    or for `others` each of them."""

    condition: Condition
    arm: Name
    result: Outcome
    read: tuple[Read, ...]

    def shown(self) -> str:
        """What it read: the one measurement or comparison, or how many of the others aren't met."""
        if self.condition.reads != OTHERS:
            return self.read[0].of.shown()
        not_met = sum(r.result != "met" for r in self.read)
        what = "1 evaluator or check" if len(self.read) == 1 else f"{len(self.read)} evaluators and checks"
        return f"{what}, {not_met} not met" if not_met else f"{what}, each met"


def together(outcomes: Iterable[Outcome]) -> Outcome:
    """One result from several, as a condition on `others` has: undetermined if any is, else
    opposite if any is, else met if each is, else neither."""
    found = set(outcomes)
    for outcome in ("undetermined", "opposite"):
        if outcome in found:
            return outcome
    return "met" if found == {"met"} else "neither"


def changed(expect: Expect, compared: Comparison) -> Outcome:
    """Whether an arm's comparison with the baseline is what a condition expects. Undetermined when
    a case is, or when no case is applicable. `improved` is met when a case improved and none
    worsened, and opposite the other way round. `not worsened` is opposite when a case worsened,
    and `unchanged` when a case improved or worsened. Each of the two is met only when no case is
    within the spread either: a case there may have worsened by less than the rule can count, so
    it gives neither."""
    if compared.count("undetermined") or not compared.applicable:
        return "undetermined"
    improved, worsened = compared.count("improved"), compared.count("worsened")
    if expect == "improved":
        return "met" if improved and not worsened else "opposite" if worsened and not improved else "neither"
    if worsened or (expect == "unchanged" and improved):
        return "opposite"
    return "neither" if compared.count("within the spread") else "met"


def held(expect: Expect, measured: Measurement) -> Outcome:
    """Whether `measured` is what a condition expects. Undetermined when a case is incomplete, since
    a missing repeat could be the one that differs, or when no case is applicable. `stable` is met
    when no case is mixed and opposite when one is. `all pass` is met when every case is all pass,
    opposite when a case is all fail, and neither when the rest are mixed."""
    if measured.count("incomplete") or not measured.applicable:
        return "undetermined"
    if expect == "stable":
        return "opposite" if measured.count("mixed") else "met"
    if measured.count("all fail"):
        return "opposite"
    return "met" if measured.count("all pass") == measured.applicable else "neither"


def conclude(outcomes: Iterable[Outcome]) -> Conclusion | None:
    """The answer to the experiment's question, from its conditions' results, the first line that
    applies: undetermined if any is undetermined, contradicted if any is opposite, supported if
    every one is met, inconclusive otherwise. None when there is no condition."""
    found = list(outcomes)
    if not found:
        return None
    if "undetermined" in found:
        return "undetermined"
    if "opposite" in found:
        return "contradicted"
    return "supported" if all(o == "met" for o in found) else "inconclusive"


@dataclass(frozen=True)
class Analysis:
    """An analysis carried out: each judging's case summaries, each condition's result, and the
    conclusion."""

    plan: Plan
    summaries: dict[JudgingRef, list[CaseSummary]]
    comparisons: dict[JudgingRef, list[Comparison]]
    """Each judging's comparisons with the baseline. Empty when the manifest names none."""
    conditions: tuple[ConditionResult, ...]
    conclusion: Conclusion | None


def others(summaries: Iterable[CaseSummary], named: set[Target]) -> list[Target]:
    """What a condition on `others` reads: every evaluator's own result and every check, except what
    another condition names. A check shows which rule changed. An evaluator's own result shows an
    arm that fails somewhere in every repeat, on a different check each time, which no check shows.
    Only verdicts: a number or a category isn't read by a condition (N5), and an item is shown in
    the tables, its check standing for it."""
    read = (Target(s.judge, s.check) for s in summaries if s.scale == "verdict" and s.item is None)
    return [t for t in dict.fromkeys(read) if t not in named]


def analyse(plan: Plan) -> Analysis:
    """Every level, in order, in memory. Invalid if a condition reads an evaluator or check that has
    no result, or if `others` names nothing."""
    arms = list(plan.experiment.arms)
    baseline, rule = plan.manifest.baseline, plan.manifest.rule
    summaries = {j.ref: case_summaries(observations(j), arms, plan.experiment.repeat) for j in plan.judgings}
    every = [s for found in summaries.values() for s in found]
    compared = {j: comparisons(found, baseline, rule) if baseline and rule else [] for j, found in summaries.items()}
    # An evaluator is in one judging only (plan), so an arm, an evaluator and a check name one of
    # each.
    measurement = {(m.arm, Target(m.judge, m.check)): m for m in measurements(every)}
    comparison = {
        (c.arm, Target(c.judge, c.check)): c
        for found in compared.values()
        for c in found
        if c.scale == "verdict" and c.item is None
    }
    named = {c.target for c in plan.manifest.conditions if c.target is not None}
    results, problems = [], []
    for c in plan.manifest.conditions:
        arm = plan.arm(c)
        assert arm is not None  # checked by plan
        reads = []
        for target in [c.target] if c.target is not None else others(every, named):
            if c.expect in COMPARES and (arm, target) in comparison:
                reads.append(Read(target, changed(c.expect, comparison[arm, target]), comparison[arm, target]))
            elif c.expect not in COMPARES and (arm, target) in measurement:
                reads.append(Read(target, held(c.expect, measurement[arm, target]), measurement[arm, target]))
            else:
                problems.append(f"the condition on {c.reads}: the judgings have no result of {target}")
        if not reads and c.target is None:
            problems.append("the condition on others: every evaluator and check is named by another condition")
        results.append(ConditionResult(c, arm, together(r.result for r in reads), tuple(reads)))
    if problems:
        raise Invalid(f"analysis {plan.manifest.ref} can't be made:\n  " + "\n  ".join(problems))
    return Analysis(plan, summaries, compared, tuple(results), conclude(r.result for r in results))


# What an analysis keeps


class KeptRead(Shape):
    """What a condition found on one evaluator or check."""

    judge: str
    """The evaluator, or the check with its evaluator, as a condition names it."""
    result: Outcome
    counts: str
    """The measurement or the comparison it read, as the tables show it."""


class KeptCondition(Shape):
    reads: str
    expect: Expect
    arm: Name
    result: Outcome
    read: list[KeptRead]
    """One, or for `others` one for each evaluator and check it reads."""


class KeptRepeat(Shape):
    repeat: int
    run: str
    value: Value
    unreadable: bool = False
    """True when the value is a FAIL counted for an answer that can't be read."""
    place: str | None = None
    """An item's place in this repeat's answer."""


class KeptCase(Shape):
    """One case summary, with the run id of each repeat that has a result (N8)."""

    judging: JudgingRef
    arm: Name
    case: CaseRef
    judge: str
    """The evaluator, or the check or number with its evaluator, as a condition names it."""
    scale: Scale = "verdict"
    item: str | None = None
    """An item's key: the input's ids it is about."""
    agreement: Agreement
    repeats: list[KeptRepeat]
    missing: int
    absent: int = 0


class KeptMeasurement(Shape):
    judging: JudgingRef
    arm: Name
    judge: str
    cases: dict[Agreement, int]
    """How many of the arm's cases are all pass, all fail, mixed, incomplete and not applicable."""


class KeptComparison(Shape):
    """One arm beside the baseline, for one evaluator or check: what became of each case."""

    judging: JudgingRef
    baseline: Name
    arm: Name
    judge: str
    item: str | None = None
    cases: dict[CaseRef, Change]
    """Each case: improved, worsened, the same, within the spread, undetermined or not
    applicable."""


class AnalysisResult(Shape):
    """result.json: the conclusion, and everything it was reached from."""

    conclusion: Conclusion | None
    """None when the manifest has no conditions."""
    conditions: list[KeptCondition]
    comparisons: list[KeptComparison]
    measurements: list[KeptMeasurement]
    cases: list[KeptCase]
    missing: list[str]
    """Every case summary with a repeat that has no result or is NOT JUDGEABLE."""


class AnalysisRecord(Shape):
    """analysis.yaml: what an analysis read, by what, and how it ended."""

    analysis: AnalysisRef
    experiment: ExperimentRef
    judgings: list[JudgingRef]
    baseline: Name | None = None
    rule: Rule | None = None
    exploratory: bool
    evals: PackageRef
    python: PackageRef
    execution: Execution


def result_of(analysis: Analysis) -> AnalysisResult:
    cases, measured, missing = [], [], []
    for judging, summaries in analysis.summaries.items():
        for s in summaries:
            judge = str(Target(s.judge, s.check))
            repeats = [
                KeptRepeat(repeat=o.repeat, run=o.run, value=o.value, unreadable=o.unreadable, place=o.place)
                for o in s.observations
            ]
            where = {"judging": judging, "arm": s.arm, "case": s.case, "judge": judge, "scale": s.scale, "item": s.item}
            kept = KeptCase(**where, agreement=s.agreement, repeats=repeats, missing=s.missing, absent=s.absent)
            cases.append(kept)
            if s.item is None and (s.missing or s.count("NOT JUDGEABLE")):
                missing.append(f"{judging}, {s.arm}, {s.case}, {judge}: {s.shown()}")
        for m in measurements(summaries):
            counts: dict[Agreement, int] = {a: m.count(a) for a in ("all pass", *NOT_ALL_PASS, "not applicable")}
            judge = str(Target(m.judge, m.check))
            measured.append(KeptMeasurement(judging=judging, arm=m.arm, judge=judge, cases=counts))
    conditions = [
        KeptCondition(
            reads=r.condition.reads,
            expect=r.condition.expect,
            arm=r.arm,
            result=r.result,
            read=[KeptRead(judge=str(x.target), result=x.result, counts=x.of.shown()) for x in r.read],
        )
        for r in analysis.conditions
    ]
    compared = [
        KeptComparison(
            judging=judging,
            baseline=c.baseline,
            arm=c.arm,
            judge=str(Target(c.judge, c.check)),
            item=c.item,
            cases={theirs.case: change for _, theirs, change in c.cases},
        )
        for judging, found in analysis.comparisons.items()
        for c in found
    ]
    return AnalysisResult(
        conclusion=analysis.conclusion,
        conditions=conditions,
        comparisons=compared,
        measurements=measured,
        cases=cases,
        missing=missing,
    )


def keep(analysis: Analysis, started: str) -> None:
    """Write the analysis's folder: result.json, then analysis.yaml. Nothing is written before
    everything is computed, so a folder that is there holds a whole analysis."""
    plan = analysis.plan
    record = AnalysisRecord(
        analysis=plan.manifest.ref,
        experiment=plan.manifest.experiment,
        judgings=plan.manifest.judgings,
        baseline=plan.manifest.baseline,
        rule=plan.manifest.rule,
        exploratory=plan.manifest.exploratory,
        evals=evals_version(),
        python=PackageRef.of("python", platform.python_version()),
        execution=Execution(status="completed", started=started, ended=now()),
    )
    result = result_of(analysis)
    plan.folder.mkdir(parents=True)
    (plan.folder / "result.json").write_text(result.model_dump_json(indent=2) + "\n")
    text = yaml.safe_dump(record.model_dump(mode="json", exclude_none=True), sort_keys=False, allow_unicode=True)
    (plan.folder / "analysis.yaml").write_text(text)


# The tables, for the terminal

Row = tuple[EvaluatorRef, str | None, str | None]
"""A row of a table: an evaluator, one of its checks or numbers, or an item under either."""


LEGEND = (
    "  a case's cell: the repeats that pass, each repeat's category, or the values and their median\n"
    "  a cell over the cases: the cases whose repeats all pass, or the median of the cases' medians"
)


def plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def grid(head: str, columns: list[str], rows: list[tuple[str, dict[str, str]]]) -> list[str]:
    """One table: a row for each evaluator, with its checks, numbers and items under it, and a
    column for each arm, then one for each arm's comparison with the baseline."""
    width = max(len(text) for text in (head, *(label for label, _ in rows))) + 2
    wide = {c: max(len(text) for text in (c, *(by.get(c, "") for _, by in rows))) + 2 for c in columns}
    lines = [f"{head:{width}}" + "".join(f"{c:{wide[c]}}" for c in columns)]
    for label, by in rows:
        lines.append(f"{label:{width}}" + "".join(f"{by.get(c, ''):{wide[c]}}" for c in columns))
    return [line.rstrip() for line in lines]


def to_look_at(summaries: list[CaseSummary]) -> list[str]:
    """A line for each verdict's case summary that isn't all pass, with the repeats and runs that
    make it so. For an evaluator with checks, its checks' lines stand for its own; an item is in the
    tables, under its check."""
    summaries = [s for s in summaries if s.scale == "verdict" and s.item is None]
    with_checks = {s.judge for s in summaries if s.check is not None}
    lines = []
    for s in summaries:
        if s.agreement not in NOT_ALL_PASS or (s.check is None and s.judge in with_checks):
            continue
        what = f"{s.judge} {s.check}" if s.check else str(s.judge)
        cannot = ", the answer can't be read,"
        why = [
            f"{o.value}{cannot if o.unreadable else ''} in repeat {o.repeat}, run {o.run}"
            for o in s.observations
            if o.value != "PASS"
        ]
        why += [f"{plural(s.missing, 'repeat')} missing"] if s.missing else []
        lines.append(f"  {s.agreement}  {what}, {s.arm}, {s.case}: {'; '.join(why)}")
    return lines


def label(row: Row, found: list[CaseSummary], gives: dict[EvaluatorRef, Gives]) -> str:
    """A row's name: an evaluator; one of its checks or numbers, with the number's unit; or an item,
    by the ids it is about and its places."""
    judge, check, item = row
    if item is not None:
        places = dict.fromkeys(p for s in found for p in s.places)
        return f"{'      ' if check is not None else '    '}{item} ({', '.join(places)})"
    if check is None:
        return f"  {judge}"
    unit = (gives.get(judge, Gives()).units or {}).get(check)
    return f"    {check} ({unit})" if unit and unit != check else f"    {check}"


def in_a_table(found: list[CaseSummary], gives: dict[EvaluatorRef, Gives]) -> bool:
    """Whether a row of one case is shown: a verdict evaluator's own; a check that isn't all pass in
    some arm; an item that fails or is NOT JUDGEABLE in some repeat; every number of a number
    evaluator; a count of a category evaluator's items that isn't 0 everywhere; and an item whose
    category isn't the same everywhere."""
    s = found[0]
    if s.scale == "verdict":
        if s.item is None:
            return s.check is None or any(x.agreement in NOT_ALL_PASS for x in found)
        return any(x.count("FAIL") or x.count("NOT JUDGEABLE") for x in found)
    if s.scale == "number":
        counts = gives.get(s.judge, Gives()).scale == "category"
        return not counts or any(v != 0 for x in found for v in x.values())
    return len({v for x in found for v in x.values()}) > 1 or any(x.count("NOT JUDGEABLE") for x in found)


def with_headings(rows: dict[Row, dict[str, str]]) -> dict[Row, dict[str, str]]:
    """The rows, with a row for each evaluator that has none of its own, such as a number evaluator,
    before its first row."""
    found: dict[Row, dict[str, str]] = {}
    for row, cells in rows.items():
        found.setdefault((row[0], None, None), {})
        found[row] = cells if row[1:] != (None, None) else {**found[row], **cells}
    return found


def medians(found: list[CaseSummary]) -> str:
    """A number over the cases: the median of the medians of the cases whose repeats all have a
    value, and how many cases don't."""
    complete = []
    for s in found:
        values = [v for v in s.values() if isinstance(v, int | float)]
        if len(values) == s.repeats:
            complete.append(statistics.median(values))
    text = f"{written(statistics.median(complete))} median of {plural(len(complete), 'case')}" if complete else "none"
    return f"{text}, {len(found) - len(complete)} incomplete" if len(found) > len(complete) else text


def judging_tables(
    judging: Judging, arms: list[Name], summaries: list[CaseSummary], compared: Iterable[Comparison] = ()
) -> list[str]:
    """One judging's tables: each case's summaries, the measurements over the cases, and what to
    look at. With comparisons, each arm beside the baseline has a column of its own, after the
    arms: what became of the case, then the counts over the cases. A row is shown as `in_a_table`
    says."""
    compared = list(compared)
    gives = judging.record.gives
    against = {c.arm: f"{c.arm} against {c.baseline}" for c in compared}
    columns = [*map(str, arms), *against.values()]
    lines = ["", f"{judging.ref}, judged by {judging.record.evaluator_set}"]
    cases = list(dict.fromkeys(s.case for s in summaries))
    for case in cases:
        by: dict[Row, list[CaseSummary]] = {}
        for s in summaries:
            if s.case == case:
                by.setdefault((s.judge, s.check, s.item), []).append(s)
        cells = {row: {str(s.arm): s.shown() for s in found} for row, found in by.items() if in_a_table(found, gives)}
        for c in compared:
            if (c.judge, c.check, c.item) in cells:
                cells[c.judge, c.check, c.item][against[c.arm]] = next(ch for _, s, ch in c.cases if s.case == case)
        cells = with_headings(cells)
        lines += ["", *grid(str(case), columns, [(label(row, by.get(row, []), gives), c) for row, c in cells.items()])]
    over: dict[Row, dict[str, str]] = {}
    measured = measurements(summaries)
    flagged = {(m.judge, m.check) for m in measured if any(m.count(a) for a in NOT_ALL_PASS)}
    for m in measured:
        if m.check is None or (m.judge, m.check) in flagged:
            over.setdefault((m.judge, m.check, None), {})[str(m.arm)] = m.shown()
    numbers: dict[tuple[EvaluatorRef, str | None], list[CaseSummary]] = {}
    for s in summaries:
        if s.scale == "number" and s.item is None:
            numbers.setdefault((s.judge, s.check), []).append(s)
    for (judge, check), found in numbers.items():
        if in_a_table(found, gives):
            for arm in arms:
                over.setdefault((judge, check, None), {})[str(arm)] = medians([s for s in found if s.arm == arm])
    for c in compared:
        if (c.judge, c.check, c.item) in over:
            over[c.judge, c.check, c.item][against[c.arm]] = c.shown()
    over = with_headings(over)
    lines += [
        "",
        *grid(f"over {plural(len(cases), 'case')}", columns, [(label(r, [], gives), c) for r, c in over.items()]),
    ]
    others = to_look_at(summaries)
    if others:
        return [*lines, "", "Not all pass:", *others]
    if any(s.scale == "verdict" for s in summaries):
        return [*lines, "", "Every case summary is all pass."]
    return [*lines, "", "No evaluator of the set gives a verdict: its numbers and categories have no pass."]


def seconds(experiment: Experiment, runs: Path) -> list[str]:
    """How many seconds each phase of each case waited for its answer, in each repeat of each arm,
    from the records' run.yaml, with no evaluator: the values and their median. A record from before
    runner@0.5.0 keeps none."""
    by: dict[tuple[str, str], dict[str, list[int | float]]] = {}
    for arm in experiment.arms:
        for number in range(1, experiment.repeat + 1):
            try:
                record = files.read_record(runs / str(experiment.ref) / str(arm) / str(number))
            except Invalid:
                continue
            for phase in record.execution.phases:
                by.setdefault((str(phase.case), str(phase.phase)), {}).setdefault(str(arm), []).append(phase.seconds)
    if not by:
        return ["", "seconds: no record of the experiment keeps how long its phases took"]
    rows = [
        (f"  {case} {phase}", {arm: spread(values, experiment.repeat) for arm, values in found.items()})
        for (case, phase), found in by.items()
    ]
    return ["", *grid("seconds each phase waited for its answer", list(map(str, experiment.arms)), rows)]


def tables(experiment: Experiment, runs: Path) -> str:
    """The tables of every completed judging of the experiment's records in `runs`. Invalid if
    there is none."""
    found, left_out = judgings(experiment.ref, runs)
    if not found:
        why = "".join(f"\n  {line}" for line in left_out)
        raise Invalid(f"no completed judging of {experiment.ref} in {runs / str(experiment.ref) / FOLDER}{why}")
    arms = list(experiment.arms)
    named = f"{plural(len(arms), 'arm')} ({', '.join(map(str, arms))})"
    lines = [
        f"{experiment.ref}: {named}, {plural(experiment.repeat, 'repeat')} each, {plural(len(found), 'judging')}",
        f"  question: {experiment.question}",
        LEGEND,
        *(f"  not read: {line}" for line in left_out),
    ]
    for judging in found:
        lines += judging_tables(judging, arms, case_summaries(observations(judging), arms, experiment.repeat))
    return "\n".join([*lines, *seconds(experiment, runs)])


def not_met(read: Iterable[Read]) -> list[str]:
    """What a condition on `others` found that isn't met: a line for each evaluator or check that is
    opposite, a line for each that is neither, or one line for all of them when they are many, and
    one line for all that are undetermined, with the repeats that have no value, which are often
    the same few for every one of them."""
    read = list(read)
    lines = [f"      opposite  {x.target}: {x.of.shown()}" for x in read if x.result == "opposite"]
    neither = [x for x in read if x.result == "neither"]
    if len(neither) > 5:
        lines.append(
            f"      neither  {len(neither)} of them, each with a case within the spread or mixed: see the tables"
        )
    else:
        lines += [f"      neither  {x.target}: {x.of.shown()}" for x in neither]
    undetermined = [x for x in read if x.result == "undetermined"]
    why: dict[str, None] = {}
    for x in undetermined:
        pairs = (
            x.of.cases
            if isinstance(x.of, Measurement)
            else [s for ours, theirs, _ in x.of.cases for s in (ours, theirs)]
        )
        for s in pairs:
            valued = {o.repeat: o for o in s.observations}
            for n in range(1, s.repeats + 1):
                if n not in valued:
                    why[f"no result of {s.arm} repeat {n}"] = None
                elif valued[n].value not in ("PASS", "FAIL") and s.agreement != "not applicable":
                    why[f"{valued[n].value} in {s.arm} repeat {n}, run {valued[n].run}"] = None
    if undetermined:
        lines.append(f"      undetermined  {len(undetermined)} of them: {'; '.join(why)}")
    return lines


def report(analysis: Analysis) -> str:
    """The conclusion, each condition's result with the measurement it read, the tables of the
    judgings read, and where the analysis is kept."""
    plan = analysis.plan
    arms = list(plan.experiment.arms)
    conclusion = analysis.conclusion or "no conclusion: the manifest has no conditions"
    lines = [
        f"{plan.manifest.ref}: {conclusion}" + (", exploratory" if plan.manifest.exploratory else ""),
        f"  question: {plan.experiment.question}",
    ]
    if plan.manifest.baseline is not None:
        lines.append(f"  compared with the arm {plan.manifest.baseline}, by {plan.manifest.rule}")
        every = f"all {plan.experiment.repeat} repeats"
        lines.append(f"  a case counts as changed only when {every} of one arm pass and {every} of the other fail")
    rows = [(r.condition.reads, str(r.arm), r.condition.expect, r.result, r.shown()) for r in analysis.conditions]
    widths = [max(len(row[n]) for row in rows) for n in range(4)] if rows else []
    for row, r in zip(rows, analysis.conditions, strict=True):
        lines.append("  " + "  ".join([*(f"{cell:{w}}" for cell, w in zip(row, widths, strict=False)), row[4]]))
        if r.condition.reads == OTHERS:
            lines += not_met(r.read)
    lines += ["", LEGEND]
    for judging in plan.judgings:
        ref = judging.ref
        lines += judging_tables(judging, arms, analysis.summaries[ref], analysis.comparisons[ref])
    return "\n".join([*lines, "", f"kept in {plan.folder}"])


# The command


USAGE = """usage, from evaluation/evals/:
  task eval:analyse -- <analysis manifest, such as ap-understanding-sonnet-repeat-golden@1>
  task eval:tables -- <experiment, such as ap-understanding-sonnet-repeat@1>"""


def runs_of(experiment: Experiment) -> Path:
    """Where the experiment's records are. Every arm names the same environment
    (runner.experiment.check_arms), so the first one's says."""
    manifest = files.local().run_manifest(next(iter(experiment.arms.values())))
    return environment(manifest.environment).records.folder


def main(argv: list[str]) -> int:
    tables_only = len(argv) == 2 and argv[0] == "--tables"
    if not tables_only and (len(argv) != 1 or argv[0].startswith("-")):
        print(USAGE)
        return 2
    try:
        if tables_only:
            experiment = files.local().experiment(ExperimentRef.parse(argv[1]))
            print(tables(experiment, runs_of(experiment)))
            return 0
        ref = AnalysisRef.parse(argv[0])
        manifest = files.read_file(AnalysisManifest, ref, files.local().path(ref))
        experiment = files.local().experiment(manifest.experiment)
        started = now()
        analysis = analyse(plan(manifest, experiment, runs_of(experiment)))
        keep(analysis, started)
        print(report(analysis))
        from charts import write_page  # charts.py reads this module, so it is imported once kept

        print(f"charts: {write_page(ref)}")
    except (Invalid, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
