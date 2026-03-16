"""The comparison with the golden answer passes the golden answer and fails a spoiled one at the
step where it is spoiled."""

import copy
import json

from golden import compare
from streams import REPO

GOLDEN = json.loads((REPO / "data/cases/ap-fictitious-vendor-fy25/10/golden/golden.json").read_text())


def failed(answer: dict) -> list[str]:
    return [r.check for r in compare(answer, GOLDEN) if not r.passed]


def spoiled() -> dict:
    return copy.deepcopy(GOLDEN["answer"])


def test_the_golden_answer_passes() -> None:
    assert failed(GOLDEN["answer"]) == []


def test_a_row_split_off_fails_the_grouping() -> None:
    answer = spoiled()
    answer["streams"][1]["source_patterns"].remove("SP4")
    answer["streams"].insert(2, {**answer["streams"][1], "id": "S5", "prior_stream": None, "source_patterns": ["SP4"]})
    assert failed(answer) == ["stage 1: rows", "stage 1: grouping"]


def test_a_rate_called_no_cover_fails_the_coverage() -> None:
    answer = spoiled()
    answer["changes"][0].update(coverage="not_covered", covered_by=[])
    assert failed(answer) == ["stage 2: coverage", "stage 2: covered_by"]


def test_one_question_for_two_golden_questions_fails() -> None:
    answer = spoiled()
    answer["questions"] = [q for q in answer["questions"] if q["about"] != ["PS3", "USR1"]]
    answer["questions"][2]["about"] = ["U1", "U3", "PS3", "USR1"]
    assert failed(answer) == ["stage 3: needed"]


def test_a_question_on_the_payments_is_extra() -> None:
    answer = spoiled()
    answer["questions"].append({**answer["questions"][0], "about": ["SP6"]})
    assert failed(answer) == ["stage 3: nothing extra"]


def test_no_line_on_completeness_fails_stage_4() -> None:
    answer = spoiled()
    answer["not_assessed"] = [line for line in answer["not_assessed"] if "trial balance" not in line]
    assert failed(answer) == ["stage 4: not_assessed"]
