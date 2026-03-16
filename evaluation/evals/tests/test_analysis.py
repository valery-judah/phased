"""Analysis: the repeats of a case are collapsed before the cases are summed (N6), a repeat with no
result is counted and never left out (N3), the tables read only completed judgings, and an analysis
manifest is checked, concluded from its conditions and kept once."""

import json

import pytest
import yaml
from artifacts import CaseRef, EvaluatorRef, Invalid, Name, read

from analysis import (
    AnalysisManifest,
    AnalysisResult,
    CaseSummary,
    Comparison,
    Measurement,
    Observation,
    analyse,
    case_summaries,
    changed,
    comparisons,
    conclude,
    held,
    judgings,
    keep,
    measurements,
    observations,
    plan,
    ranges,
    tables,
)
from evaluators import UNREADABLE, Verdict
from runner.domain import Experiment

BASELINE = Name("baseline")
CANDIDATE = Name("candidate")
JUDGE = EvaluatorRef.parse("numbers@1")
EXPERIMENT = read(
    Experiment,
    {
        "kind": "experiment",
        "id": "test-repeat",
        "version": "1",
        "question": "Do the answers vary?",
        "arms": {"baseline": "test-manifest@1"},
        "repeat": 2,
    },
    "test",
)


def seen(values: str, case: str = "a-case@1", check: str | None = None, arm: Name = BASELINE) -> list[Observation]:
    """One observation for each letter, in the repeats 1, 2, 3: P, F, J (NOT JUDGEABLE), A (NOT
    APPLICABLE), and `-` for a repeat with no result."""
    verdict: dict[str, Verdict] = {"P": "PASS", "F": "FAIL", "J": "NOT JUDGEABLE", "A": "NOT APPLICABLE"}
    return [
        Observation(f"run-{arm}-{n}", arm, n, CaseRef.parse(case), JUDGE, check, verdict[v])
        for n, v in enumerate(values, 1)
        if v != "-"
    ]


def summary(values: str) -> CaseSummary:
    (found,) = case_summaries(seen(values), [BASELINE], len(values))
    return found


@pytest.mark.parametrize(
    ("values", "agreement", "shown"),
    [
        ("PPP", "all pass", "3 of 3  all pass"),
        ("FFF", "all fail", "0 of 3  all fail"),
        ("PFP", "mixed", "2 of 3  mixed"),
        ("PFJ", "mixed", "1 of 2  mixed: 1 NOT JUDGEABLE"),
        ("PPJ", "incomplete", "2 of 2  incomplete: 1 NOT JUDGEABLE"),
        ("PP-", "incomplete", "2 of 2  incomplete: 1 missing"),
        ("AAA", "not applicable", "not applicable"),
    ],
)
def test_a_case_summary_says_whether_its_repeats_agree(values: str, agreement: str, shown: str) -> None:
    assert summary(values).agreement == agreement
    assert summary(values).shown() == shown


def test_a_measurement_counts_cases_and_never_repeats() -> None:
    found = [*seen("PPP", "one@1"), *seen("PFP", "two@1"), *seen("FFF", "three@1"), *seen("AAA", "four@1")]
    (measured,) = measurements(case_summaries(found, [BASELINE], 3))
    assert measured.shown() == "1 of 3 all pass, 1 all fail, 1 mixed, 1 not applicable"
    assert measured.pass_rate == pytest.approx((1 + 2 / 3 + 0) / 3)


def test_an_arm_with_no_result_is_incomplete_and_not_left_out() -> None:
    summaries = case_summaries(seen("PPP"), [BASELINE, Name("candidate")], 3)
    assert [(str(s.arm), s.agreement, s.missing) for s in summaries] == [
        ("baseline", "all pass", 0),
        ("candidate", "incomplete", 3),
    ]


def keep_judging(folder, status: str, results: dict[int, str], arm: str = "baseline", steady: bool = False) -> None:
    """A judging of the test experiment in `folder`: its judging.yaml, and for each repeat of `arm`
    in `results` a result file with the evaluator's result and one check's. With `steady`, a second
    check that always passes. Called once more for a second arm, it adds that arm's runs."""
    runs = [
        {"run": f"run-{arm}-{n}", "record": f"{arm}/{n}", "system": "a-system@1"}
        | {"repeat": {"experiment": "test-repeat@1", "arm": arm, "number": n}}
        for n in (1, 2)
    ]
    if (folder / "judging.yaml").exists():
        runs = yaml.safe_load((folder / "judging.yaml").read_text())["runs"] + runs
    record = {
        "judging": f"{folder.name}",
        "environment": "local",
        "records": "test-repeat@1",
        "evaluator_set": "a-set@1",
        "evaluators": [{"evaluator": "numbers@1"}],
        "runs": runs,
        "evals": "evals@0.9.0",
        "python": "python@3.12.11",
        "execution": {"status": status, "started": "2025-11-25T00:00:00Z"},
    }
    (folder / arm).mkdir(parents=True)
    (folder / "judging.yaml").write_text(yaml.safe_dump(record))
    for n, result in results.items():
        checks = {"as written": {"result": result, "detail": "a detail"}}
        checks |= {"cited values": {"result": "PASS", "detail": "a detail"}} if steady else {}
        case = {"result": result, "judges": {"numbers@1": {"result": result, "checks": checks}}}
        run = {"run": f"run-{arm}-{n}", "result": result, "cases": {"a-case@1": case}}
        (folder / f"{arm}/{n}.json").write_text(json.dumps(run))


def test_the_tables_read_completed_judgings_and_count_a_missing_result(tmp_path) -> None:
    judgings = tmp_path / "test-repeat@1/judgings"
    with pytest.raises(Invalid, match="no completed judging"):
        tables(EXPERIMENT, tmp_path)
    keep_judging(judgings / "test-repeat-rules@1", "completed", {1: "FAIL", 2: "PASS"})
    keep_judging(judgings / "test-repeat-rules@2", "aborted", {1: "PASS"})
    text = tables(EXPERIMENT, tmp_path)
    assert "not read: test-repeat-rules@2 is aborted" in text
    assert "  numbers@1     1 of 2  mixed\n    as written  1 of 2  mixed" in text
    assert "mixed  numbers@1 as written, baseline, a-case@1: FAIL in repeat 1, run run-baseline-1" in text

    (judgings / "test-repeat-rules@1/baseline/1.json").unlink()
    assert "1 of 1  incomplete: 1 missing" in tables(EXPERIMENT, tmp_path)


def measured(*cases: str) -> Measurement:
    found = [o for n, values in enumerate(cases) for o in seen(values, f"case-{n}@1")]
    (measurement,) = measurements(case_summaries(found, [BASELINE], 3))
    return measurement


@pytest.mark.parametrize(
    ("expect", "cases", "outcome"),
    [
        ("stable", ("PPP", "FFF"), "met"),
        ("stable", ("PPP", "PFP"), "opposite"),
        ("stable", ("PPP", "PP-"), "undetermined"),
        ("stable", ("AAA",), "undetermined"),
        ("all pass", ("PPP", "PPP", "AAA"), "met"),
        ("all pass", ("PPP", "FFF"), "opposite"),
        ("all pass", ("PPP", "PFP"), "neither"),
        ("all pass", ("FFF", "PPJ"), "undetermined"),
    ],
)
def test_a_condition_is_met_opposite_neither_or_undetermined(expect, cases, outcome) -> None:
    assert held(expect, measured(*cases)) == outcome


def test_the_conclusion_is_the_first_line_of_its_rule_that_applies() -> None:
    assert conclude([]) is None
    assert conclude(["met", "opposite", "undetermined"]) == "undetermined"
    assert conclude(["met", "neither", "opposite"]) == "contradicted"
    assert conclude(["met", "met"]) == "supported"
    assert conclude(["met", "neither"]) == "inconclusive"


def manifest(reads: str, **more) -> AnalysisManifest:
    """A manifest as its file would hold it, read from YAML, where a key `on` would be true."""
    text = f"""
        kind: analysis
        id: test-repeat-stable
        version: "1"
        experiment: test-repeat@1
        judgings: [test-repeat-rules@1]
        conditions:
          - reads: {reads}
            expect: stable
    """
    return read(AnalysisManifest, yaml.safe_load(text) | more, "test")


def test_an_analysis_is_concluded_from_its_conditions_and_kept_once(tmp_path) -> None:
    keep_judging(tmp_path / "test-repeat@1/judgings/test-repeat-rules@1", "completed", {1: "FAIL", 2: "PASS"})
    analysis = analyse(plan(manifest("numbers@1/as written"), EXPERIMENT, tmp_path))
    assert [(r.result, r.shown()) for r in analysis.conditions] == [("opposite", "0 of 1 all pass, 1 mixed")]
    assert analysis.conclusion == "contradicted"

    keep(analysis, "2025-11-25T00:00:00Z")
    folder = tmp_path / "test-repeat@1/analyses/test-repeat-stable@1"
    kept = read(AnalysisResult, json.loads((folder / "result.json").read_text()), "result.json")
    assert kept.conclusion == "contradicted"
    assert [(c.judge, c.agreement, [r.run for r in c.repeats]) for c in kept.cases] == [
        ("numbers@1", "mixed", ["run-baseline-1", "run-baseline-2"]),
        ("numbers@1/as written", "mixed", ["run-baseline-1", "run-baseline-2"]),
    ]
    assert yaml.safe_load((folder / "analysis.yaml").read_text())["execution"]["status"] == "completed"
    with pytest.raises(Invalid, match="analysed once"):
        plan(manifest("numbers@1"), EXPERIMENT, tmp_path)


def test_an_analysis_is_refused_before_anything_is_kept(tmp_path) -> None:
    keep_judging(tmp_path / "test-repeat@1/judgings/test-repeat-rules@1", "completed", {1: "PASS", 2: "PASS"})
    with pytest.raises(Invalid, match="wording@1 is in none of the judgings"):
        plan(manifest("wording@1"), EXPERIMENT, tmp_path)
    with pytest.raises(Invalid, match="names the arm candidate"):
        plan(
            manifest("numbers@1", conditions=[{"reads": "numbers@1", "expect": "stable", "arm": "candidate"}]),
            EXPERIMENT,
            tmp_path,
        )
    with pytest.raises(Invalid, match="test-repeat-rules@2 is not a completed judging"):
        plan(manifest("numbers@1", judgings=["test-repeat-rules@2"]), EXPERIMENT, tmp_path)
    with pytest.raises(Invalid, match="no result of numbers@1/no such check"):
        analyse(plan(manifest("numbers@1/no such check"), EXPERIMENT, tmp_path))
    assert not (tmp_path / "test-repeat@1/analyses").exists()


@pytest.mark.parametrize(
    ("baseline", "candidate", "change"),
    [
        ("FFF", "PPP", "improved"),
        ("PPP", "FFF", "worsened"),
        ("PPP", "PPP", "the same"),
        ("FFF", "FFF", "the same"),
        ("PFP", "PPP", "within the spread"),
        ("FFF", "PFP", "within the spread"),
        ("PP-", "PPP", "undetermined"),
        ("PPP", "PPJ", "undetermined"),
        ("AAA", "PPP", "undetermined"),
        ("AAA", "AAA", "not applicable"),
    ],
)
def test_a_case_changed_when_each_arm_agrees_and_the_arms_differ(baseline, candidate, change) -> None:
    (before,) = case_summaries(seen(baseline), [BASELINE], 3)
    (after,) = case_summaries(seen(candidate, arm=CANDIDATE), [CANDIDATE], 3)
    assert ranges(before, after) == change


def compared(*cases: tuple[str, str]) -> Comparison:
    """The candidate beside the baseline, for cases given as the two arms' repeats."""
    found = [
        o
        for n, (baseline, candidate) in enumerate(cases)
        for o in (*seen(baseline, f"case-{n}@1"), *seen(candidate, f"case-{n}@1", arm=CANDIDATE))
    ]
    (comparison,) = comparisons(case_summaries(found, [BASELINE, CANDIDATE], 3), BASELINE, "ranges@1")
    return comparison


@pytest.mark.parametrize(
    ("expect", "cases", "outcome"),
    [
        ("improved", [("FFF", "PPP"), ("PPP", "PPP")], "met"),
        ("improved", [("PPP", "FFF"), ("PPP", "PPP")], "opposite"),
        ("improved", [("FFF", "PPP"), ("PPP", "FFF")], "neither"),
        ("improved", [("PFP", "PPP")], "neither"),
        ("improved", [("FFF", "PPP"), ("PP-", "PPP")], "undetermined"),
        ("not worsened", [("PPP", "PPP"), ("FFF", "PPP")], "met"),
        ("not worsened", [("PFP", "PPP"), ("FFF", "PPP")], "neither"),
        ("not worsened", [("PPP", "PFP")], "neither"),
        ("not worsened", [("PPP", "FFF")], "opposite"),
        ("unchanged", [("PPP", "PPP"), ("FFF", "FFF")], "met"),
        ("unchanged", [("PPP", "PPP"), ("PFP", "PPP")], "neither"),
        ("unchanged", [("FFF", "PPP")], "opposite"),
    ],
)
def test_a_condition_on_a_comparison_counts_the_cases_that_changed(expect, cases, outcome) -> None:
    assert changed(expect, compared(*cases)) == outcome


def test_a_comparison_shows_every_kind_of_case() -> None:
    found = compared(("FFF", "PPP"), ("PPP", "PPP"), ("PFP", "PPP"), ("AAA", "AAA"))
    assert found.shown() == "3 cases: 1 improved, 1 the same, 1 within the spread, 1 not applicable"


TWO_ARMS = EXPERIMENT.model_copy(update={"arms": {BASELINE: "test-manifest@1", CANDIDATE: "test-manifest@2"}})
COMPARING = {
    "baseline": "baseline",
    "rule": "ranges@1",
    "conditions": [
        {"reads": "numbers@1/as written", "expect": "improved"},
        {"reads": "others", "expect": "not worsened"},
    ],
}


def test_two_arms_are_compared_case_by_case_and_others_reads_the_checks_left(tmp_path) -> None:
    folder = tmp_path / "test-repeat@1/judgings/test-repeat-rules@1"
    keep_judging(folder, "completed", {1: "FAIL", 2: "FAIL"}, steady=True)
    keep_judging(folder, "completed", {1: "PASS", 2: "PASS"}, arm="candidate", steady=True)
    analysis = analyse(plan(manifest("numbers@1", **COMPARING), TWO_ARMS, tmp_path))
    assert [(str(r.arm), r.result, r.shown()) for r in analysis.conditions] == [
        ("candidate", "met", "1 case: 1 improved"),
        ("candidate", "met", "2 evaluators and checks, each met"),
    ]
    assert [str(x.target) for x in analysis.conditions[1].read] == ["numbers@1", "numbers@1/cited values"]
    assert analysis.conclusion == "supported"

    keep(analysis, "2025-11-25T00:00:00Z")
    kept = tmp_path / "test-repeat@1/analyses/test-repeat-stable@1"
    result = read(AnalysisResult, json.loads((kept / "result.json").read_text()), "result.json")
    assert {c.judge: c.cases for c in result.comparisons} == {
        "numbers@1": {CaseRef.parse("a-case@1"): "improved"},
        "numbers@1/as written": {CaseRef.parse("a-case@1"): "improved"},
        "numbers@1/cited values": {CaseRef.parse("a-case@1"): "the same"},
    }
    record = yaml.safe_load((kept / "analysis.yaml").read_text())
    assert (record["baseline"], record["rule"]) == ("baseline", "ranges@1")


def test_a_condition_that_compares_needs_a_baseline_and_another_arm(tmp_path) -> None:
    folder = tmp_path / "test-repeat@1/judgings/test-repeat-rules@1"
    keep_judging(folder, "completed", {1: "PASS", 2: "PASS"})
    keep_judging(folder, "completed", {1: "PASS", 2: "PASS"}, arm="candidate")
    improved = [{"reads": "numbers@1", "expect": "improved"}]
    with pytest.raises(Invalid, match="names no baseline"):
        plan(manifest("numbers@1", conditions=improved), TWO_ARMS, tmp_path)
    with pytest.raises(Invalid, match="`baseline` and `rule` come together"):
        plan(manifest("numbers@1", baseline="baseline"), TWO_ARMS, tmp_path)
    with pytest.raises(Invalid, match="compares the baseline, baseline, with itself"):
        itself = [improved[0] | {"arm": "baseline"}]
        plan(manifest("numbers@1", baseline="baseline", rule="ranges@1", conditions=itself), TWO_ARMS, tmp_path)
    with pytest.raises(Invalid, match="names no arm"):
        plan(manifest("numbers@1"), TWO_ARMS, tmp_path)


def test_an_answer_that_cant_be_read_is_a_fail_and_any_other_not_judgeable_is_missing(tmp_path) -> None:
    folder = tmp_path / "test-repeat@1/judgings/test-repeat-rules@1"
    keep_judging(folder, "completed", {1: "PASS", 2: "PASS"})
    cannot = {"result": "NOT JUDGEABLE", "detail": UNREADABLE}
    disagreed = {"result": "NOT JUDGEABLE", "note": "the repeats disagree: 2 PASS, 1 FAIL"}
    judges = {"numbers@1": {"result": "NOT JUDGEABLE", "checks": {"as written": cannot}}, "one-matter@2": disagreed}
    run = {
        "run": "run-baseline-2",
        "result": "NOT JUDGEABLE",
        "cases": {"a-case@1": {"result": "FAIL", "judges": judges}},
    }
    (folder / "baseline/2.json").write_text(json.dumps(run))
    ((judging,), _) = judgings(EXPERIMENT.ref, tmp_path)
    second = {(str(o.judge), o.check): (o.value, o.unreadable) for o in observations(judging) if o.repeat == 2}
    assert second == {
        ("numbers@1", None): ("FAIL", True),
        ("numbers@1", "as written"): ("FAIL", True),
        ("one-matter@2", None): ("NOT JUDGEABLE", False),
    }
