"""A judging's results beside a person's: the two shares, kept apart, and each disagreement."""

import pytest
from artifacts import read

from alignment import PersonResults, pairs, report
from judging import JudgingRecord, RunResult

RECORD = read(
    JudgingRecord,
    {
        "judging": "a-judging@1",
        "environment": "local",
        "records": ["planted"],
        "evaluator_set": "a-set@1",
        "evaluators": [{"evaluator": "one-matter@2", "model": "scripted@17", "repeat": 3}],
        "runs": [{"run": "run-1", "record": "planted", "system": "je-understanding@3.3"}],
        "evals": "evals@0.14.0",
        "python": "python@3.12.11",
        "execution": {"status": "completed", "started": "2025-11-26T00:00:00Z"},
    },
    "a test",
)


def run(verdict: str) -> RunResult:
    found = {"scale": "verdict", "result": verdict} | ({"note": "a note"} if verdict == "FAIL" else {})
    case = {"result": verdict, "judges": {"one-matter@2": found}}
    return read(RunResult, {"run": "run-1", "result": verdict, "cases": {"a-case@1": case}}, "a test")


def person(*results: dict) -> PersonResults:
    data = {"kind": "person-results", "id": "a-person", "version": "1", "by": "a person", "when": "2025-11-26"}
    return read(PersonResults, data | {"results": list(results)}, "a test")


def result(record: str, set_: str, verdict: str, item: str | None = None) -> dict:
    found = {"record": record, "case": "a-case@1", "evaluator": "one-matter", "set": set_, "result": verdict}
    return found | ({"item": item} if item else {}) | ({"note": "why"} if verdict == "FAIL" else {})


def test_a_false_pass_lowers_the_tnr_and_is_listed() -> None:
    given = person(result("planted", "validation", "FAIL"), result("elsewhere", "validation", "PASS"))
    paired, left = pairs(RECORD, {"planted": run("PASS")}, given)
    text = report(RECORD.judging, given, paired, left)
    assert "  TNR  0 of 1, 0%" in text
    assert "  TPR  none" in text
    assert "false PASS  planted a-case@1: the person FAIL, the evaluator PASS" in text
    assert "1 of the person's results are on records or evaluators" in text


def test_agreeing_results_give_full_shares() -> None:
    given = person(result("planted", "tuning", "FAIL"))
    text = report(RECORD.judging, given, *pairs(RECORD, {"planted": run("FAIL")}, given))
    assert "one-matter@2, tuning set: 1 of the person's results" in text
    assert "  TNR  1 of 1, 100%" in text
    assert "false" not in text


def test_an_item_the_result_lacks_has_no_verdict() -> None:
    given = person(result("planted", "tuning", "FAIL", item="question 5"))
    text = report(RECORD.judging, given, *pairs(RECORD, {"planted": run("FAIL")}, given))
    assert "no verdict on 1, counted apart" in text
    assert "its result has no question 5" in text


@pytest.mark.parametrize(
    ("results", "says"),
    [
        ([result("planted", "tuning", "FAIL") | {"note": None}], "a FAIL has no note"),
        ([result("planted", "tuning", "PASS"), result("planted", "tuning", "PASS")], "two results"),
        ([result("planted", "tuning", "PASS"), result("planted", "validation", "PASS", "question 1")], "two sets"),
    ],
)
def test_a_file_of_a_persons_results_is_refused(results: list[dict], says: str) -> None:
    with pytest.raises(ValueError, match=says):
        person(*results)
