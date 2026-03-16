"""The check of je-understanding passes the reference answer and catches a spoiled one."""

import json

from artifacts import SchemaRef

from streams import REPO, Population
from understanding import check, read_answer

UPDATE_1, UPDATE_2, UPDATE_3 = (SchemaRef.of("understanding-update", n) for n in ("1", "2", "3"))

CASE = REPO / "data/cases/ap-fictitious-vendor-fy25/10"
BUNDLE = json.loads((CASE / "bundle.json").read_text())
KEY = json.loads((CASE / "answer_key.json").read_text())["planning"]
RIGHT = (REPO / "artifacts/registry/models/scripted/15/ap-fictitious-vendor-fy25@10/understanding.json").read_text()

V8 = REPO / "data/cases/ap-fictitious-vendor-fy25/8"
V8_BUNDLE = json.loads((V8 / "bundle.json").read_text())
V8_KEY = json.loads((V8 / "answer_key.json").read_text())["planning"]

V6 = REPO / "data/cases/ap-fictitious-vendor-fy25/6"
V6_BUNDLE = json.loads((V6 / "bundle.json").read_text())
V6_KEY = json.loads((V6 / "answer_key.json").read_text())["planning"]
V6_RIGHT = (REPO / "artifacts/registry/models/scripted/10/ap-fictitious-vendor-fy25@6/understanding.json").read_text()


def failed(answer: dict, key: dict | None = None) -> list[str]:
    results = check(answer, Population(BUNDLE["population"]), BUNDLE["context"], KEY if key is None else key)
    return [result.check for result in results if not result.passed]


def test_the_reference_answer_passes() -> None:
    assert failed(read_answer(RIGHT)) == []


def test_answers_with_combinations_still_pass() -> None:
    for scripted in (12, 13):
        answers = REPO / f"artifacts/registry/models/scripted/{scripted}"
        text = (answers / "ap-fictitious-vendor-fy25@8/understanding.json").read_text()
        results = check(
            read_answer(text, UPDATE_3),
            Population(V8_BUNDLE["population"]),
            V8_BUNDLE["context"],
            V8_KEY,
            UPDATE_3,
        )
        assert [r.check for r in results if not r.passed] == []


def test_v1_and_v2_reference_answers_still_pass() -> None:
    v5 = REPO / "data/cases/ap-fictitious-vendor-fy25/5"
    bundle5 = json.loads((v5 / "bundle.json").read_text())
    key5 = json.loads((v5 / "answer_key.json").read_text())["planning"]
    v1_right = (
        REPO / "artifacts/registry/models/scripted/9/ap-fictitious-vendor-fy25@5/understanding.json"
    ).read_text()
    res5 = check(
        read_answer(v1_right, UPDATE_1),
        Population(bundle5["population"]),
        bundle5["context"],
        key5,
        UPDATE_1,
    )
    assert [r.check for r in res5 if not r.passed] == []

    res6 = check(
        read_answer(V6_RIGHT, UPDATE_2),
        Population(V6_BUNDLE["population"]),
        V6_BUNDLE["context"],
        V6_KEY,
        UPDATE_2,
    )
    assert [r.check for r in res6 if not r.passed] == []


def test_partly_covered_change_called_covered_or_not_covered_fails() -> None:
    covered = read_answer(RIGHT)
    change = next(c for c in covered["changes"] if c["source_pattern"] == "SP4")
    change["coverage"] = "covered"
    covered["questions"] = [q for q in covered["questions"] if "SP4" not in q["about"]]
    assert failed(covered) == ["key: coverage", "key: questions"]

    not_covered = read_answer(RIGHT)
    change = next(c for c in not_covered["changes"] if c["source_pattern"] == "SP4")
    change.update(coverage="not_covered", covered_by=[], corroborate_with=None)
    assert failed(not_covered) == ["key: coverage"]


def test_unexpected_source_user_question_and_unknown_u_ref() -> None:
    key_with_user = {**KEY, "needs_question": [*KEY["needs_question"], "U5"]}
    assert failed(read_answer(RIGHT), key_with_user) == ["key: questions"]

    answered = read_answer(RIGHT)
    answered["questions"].append(
        {
            "about": ["U5", "PS1"],
            "topic": "process_and_controls",
            "assertion": None,
            "ask": "process_owner",
            "question": "How were T.BAKER's 142 entries of 1,123,373 in AP-NONPO started and approved?",
            "corroborate_with": "The approval records for AP-NONPO entries.",
        }
    )
    assert failed(answered, key_with_user) == []

    bad_ref = read_answer(RIGHT)
    bad_ref["questions"][0]["about"] = ["U99"]
    assert "rows" in failed(bad_ref)


def test_v3_stream_rollforward_and_control_cross_refs() -> None:
    spoiled_fit = read_answer(RIGHT)
    spoiled_fit["streams"][0]["users_fit"] = "as_expected"
    assert failed(spoiled_fit) == ["streams", "key: streams"]

    missing_bypass = read_answer(RIGHT)
    missing_bypass["questions"] = [q for q in missing_bypass["questions"] if "USR1" not in q["about"]]
    assert failed(missing_bypass) == ["key: questions"]

    missing_sod_cross_ref = read_answer(RIGHT)
    for q in missing_sod_cross_ref["questions"]:
        if "K2" in q["about"]:
            q["about"] = ["K2"]
    assert failed(missing_sod_cross_ref) == ["key: questions"]


def test_v7_clerks_on_the_automated_source_need_a_question() -> None:
    v7 = REPO / "data/cases/ap-fictitious-vendor-fy25/7"
    bundle = json.loads((v7 / "bundle.json").read_text())
    key = json.loads((v7 / "answer_key.json").read_text())["planning"]
    right = (REPO / "artifacts/registry/models/scripted/11/ap-fictitious-vendor-fy25@7/understanding.json").read_text()

    def failed_v7(answer: dict) -> list[str]:
        results = check(answer, Population(bundle["population"]), bundle["context"], key, UPDATE_2)
        return [r.check for r in results if not r.passed]

    assert key["unexpected_source_users"] == ["U1", "U3"]
    assert failed_v7(read_answer(right, UPDATE_2)) == []
    unasked = read_answer(right, UPDATE_2)
    unasked["questions"] = [q for q in unasked["questions"] if "U3" not in q["about"]]
    assert failed_v7(unasked) == ["key: questions"]


def test_a_missing_change_and_a_computed_number_fail() -> None:
    answer = read_answer(RIGHT)
    answer["changes"] = [c for c in answer["changes"] if c["source_pattern"] != "SP4"]
    answer["streams"][0]["note"] += " The amount rose by 10.5%."
    assert failed(answer) == ["changes", "numbers"]


def test_an_answer_with_no_streams_fails_the_key_and_stops_nothing() -> None:
    no_streams = read_answer(RIGHT)
    no_streams["streams"] = []
    assert "key: streams" in failed(no_streams)
