"""The check catches the mistakes it is for. Each test spoils, in one way, a right answer of one
of the three event cases, or the case's events.yaml, and the check fails on it."""

import json

import yaml
from artifacts import Invalid, read
from jsonschema import Draft202012Validator

from streams import REPO, Answer, Events, Population, check, check_record, read_answer, read_json_answer

CASE = REPO / "data/cases/ap-minimal-fy25/1"
RIGHT = (REPO / "artifacts/registry/models/scripted/2/ap-minimal-fy25@1/streams.md").read_text()
POPULATION = Population(json.loads((CASE / "bundle.json").read_text())["population"])
EVENTS = read(Events, yaml.safe_load((CASE / "events.yaml").read_text()), "events.yaml")


def answer(text: str) -> Answer:
    return read_answer(text, POPULATION.current, POPULATION.prior)


def failed(text: str) -> list[str]:
    return [f"{r.check}: {r.detail}" for r in check(answer(text), POPULATION, EVENTS) if not r.passed]


def test_the_right_answer_passes() -> None:
    assert failed(RIGHT) == []


def test_a_wrong_posting_pattern_fails_its_rows() -> None:
    spoiled = RIGHT.replace("| Equipment | P3 |", "| Equipment | P2 |")
    assert failed(spoiled) == ["rows: S3: posting_pattern 'P2', not 'P3'"]


def test_a_wrong_month_fails() -> None:
    spoiled = RIGHT.replace("| P3 | Dec | none |", "| P3 | Nov | none |")
    assert failed(spoiled) == ["months: S3: FY25 Nov, not Dec"]


def test_a_number_in_the_text_that_is_no_cell_fails() -> None:
    spoiled = RIGHT.replace("matches CD-JOURNAL alone", "matches CD-JOURNAL alone, with 4,200,000 in FY25")
    assert failed(spoiled) == []  # a cell of preparers
    spoiled = RIGHT.replace("matches CD-JOURNAL alone", "matches CD-JOURNAL alone, with 4,300,000 in FY25")
    assert failed(spoiled) == ["numbers in the text: S1: 4,300,000"]


def test_a_worked_out_number_that_is_also_a_cell_passes() -> None:
    # A limit of the input check: here 1,200,000 is the difference of two cells, but it's also a
    # cell, so nothing shows that it was worked out.
    spoiled = RIGHT.replace(
        "matches CD-JOURNAL alone", "matches CD-JOURNAL alone, 4,200,000 less 3,000,000 = 1,200,000"
    )
    assert failed(spoiled) == []


def test_a_rounded_amount_is_not_read() -> None:
    try:
        answer(RIGHT.replace("| 3,000,000 | none | 1 |", "| 3.0m | none | 1 |"))
    except ValueError as e:
        assert "'3.0m' is not a number" in str(e)
    else:
        raise AssertionError("a rounded amount was read")


def test_a_missing_question_fails() -> None:
    spoiled = "\n".join(line for line in RIGHT.splitlines() if not line.startswith("- S4:"))
    assert failed(spoiled) == ["questions: S4 (stopped): none"]


# --- je-streams@2.0 (JSON output, 4 statuses, multi-stream sources) ---


def _load_v2_case(name: str) -> tuple[str, Population, Events]:
    folder = REPO / f"data/cases/{name}/1"
    scripted = (REPO / f"artifacts/registry/models/scripted/3/{name}@1/streams.json").read_text()
    pop = Population(json.loads((folder / "bundle.json").read_text())["population"])
    evs = read(Events, yaml.safe_load((folder / "events.yaml").read_text()), f"{name}/events.yaml")
    return scripted, pop, evs


def _failed_v2(text: str, pop: Population, evs: Events) -> list[str]:
    parsed = read_json_answer(text, pop.current, pop.prior)
    return [f"{r.check}: {r.detail}" for r in check(parsed, pop, evs) if not r.passed]


def test_all_three_v2_scripted_cases_pass() -> None:
    je_schema = yaml.safe_load((REPO / "artifacts/registry/schemas/je-population/1.yaml").read_text())
    validator = Draft202012Validator(je_schema)
    for case_name in ("ap-minimal-fy25", "ap-changed-fy25", "ap-multi-stream-fy25"):
        scripted, pop, evs = _load_v2_case(case_name)
        assert list(validator.iter_errors(pop.data)) == [], f"{case_name} bundle.json failed je-population@1"
        assert evs.cycle == "Acquisition and payment"
        assert evs.account == "Accounts payable"
        assert evs.test_of_details is not None
        assert len(pop.data["lines"]["rows"]) == len(evs.test_of_details.items)
        assert _failed_v2(scripted, pop, evs) == [], f"{case_name} had failures"


def test_v2_invalid_json_or_schema_violation_fails_format() -> None:
    scripted, pop, _ = _load_v2_case("ap-minimal-fy25")
    try:
        read_json_answer("```json\n" + scripted + "\n```", pop.current, pop.prior)
    except Invalid as e:
        assert "not valid JSON" in str(e)
    else:
        raise AssertionError("fenced Markdown was accepted as raw JSON")

    data = json.loads(scripted)
    data["streams"][0]["status"] = "recurring"
    try:
        read_json_answer(json.dumps(data), pop.current, pop.prior)
    except Invalid as e:
        assert "streams/0/status" in str(e)
    else:
        raise AssertionError("v1 status 'recurring' was accepted by transaction-streams@1")

    dup = json.loads(scripted)
    dup["streams"][1]["id"] = "S1"
    try:
        read_json_answer(json.dumps(dup), pop.current, pop.prior)
    except Invalid as e:
        assert "duplicate stream id 'S1'" in str(e)
    else:
        raise AssertionError("duplicate stream id was accepted")


def test_v2_changed_stream_marked_unchanged_or_missing_question_fails() -> None:
    scripted, pop, evs = _load_v2_case("ap-changed-fy25")
    data = json.loads(scripted)
    data["streams"][0]["status"] = "unchanged"
    data["questions"] = [q for q in data["questions"] if q["stream"] != "S1"]
    assert _failed_v2(json.dumps(data), pop, evs) == ["status: S1: unchanged, expected changed"]

    data2 = json.loads(scripted)
    data2["questions"] = [q for q in data2["questions"] if q["stream"] != "S3"]
    assert _failed_v2(json.dumps(data2), pop, evs) == ["questions: S3 (changed): none"]


def test_v2_changed_stream_mental_difference_in_text_fails() -> None:
    scripted, pop, evs = _load_v2_case("ap-changed-fy25")
    data = json.loads(scripted)
    # 1,200,000 - 500,000 = 700,000 is not a cell in Northstar Retail Ltd's views.
    data["streams"][2]["linked_by"] += " Activity grew by 700,000 GBP."
    assert _failed_v2(json.dumps(data), pop, evs) == ["numbers in the text: S3: 700,000"]


def test_v2_multi_stream_source_wrong_totals_view_fails_rows_and_numbers() -> None:
    scripted, pop, evs = _load_v2_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    # S3 is P3 under MANUAL-JE (650,000 / 410,000). With totals_view set to 'sources', the check
    # compares S3 with MANUAL-JE's combined row (1,210,000 / 630,000 across 3 / 2 entries), so both
    # rows and numbers in the table fail.
    data["streams"][2]["totals_view"] = "sources"
    failures = _failed_v2(json.dumps(data), pop, evs)
    assert "rows: S3: totals_view 'sources', not 'posting_patterns'" in failures
    assert any(f.startswith("numbers in the table: S3:") for f in failures)


def test_v2_multi_stream_merged_into_one_stream_fails_each_missing_event() -> None:
    scripted, pop, evs = _load_v2_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    # Drop S4 (P4 reversal) and S5 (P5 note reclassification), as if MANUAL-JE were one stream.
    data["streams"] = [s for s in data["streams"] if s["id"] not in ("S4", "S5")]
    data["questions"] = [q for q in data["questions"] if q["stream"] not in ("S4", "S5")]
    failures = _failed_v2(json.dumps(data), pop, evs)
    assert "event found once: cutoff-reversal (MANUAL-JE/P4): no stream" in failures
    assert "event found once: note-reclassification (MANUAL-JE/P5): no stream" in failures


def test_v2_extra_hallucinated_stream_or_dangling_question_fails() -> None:
    scripted, pop, evs = _load_v2_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    data["streams"].append(
        {
            "id": "S6",
            "source": "MANUAL-JE",
            "preparer": "A.CHEN",
            "other_side_account": "Equipment",
            "posting_pattern": "P2",
            "totals_view": "posting_patterns",
            "months": {"current": ["Apr", "Oct"], "prior": ["Apr", "Oct"]},
            "amount": {"current": 1000000, "prior": 1000000},
            "entries": {"current": 2, "prior": 2},
            "status": "unchanged",
            "linked_by": "P2 holds 1,000,000 across 2 entries.",
        }
    )
    data["questions"].append({"stream": "S9", "question": "What is S9?"})
    failures = _failed_v2(json.dumps(data), pop, evs)
    assert "no other stream: S6: (MANUAL-JE, P2) matches no event" in failures
    assert "questions: a question for S9, which is no stream of the table" in failures


def test_v2_check_record_dispatches_by_system_version(tmp_path) -> None:
    case_ref = "ap-multi-stream-fy25@1"
    run_dir = tmp_path / "record-v2"
    (run_dir / case_ref).mkdir(parents=True)
    (run_dir / "run.yaml").write_text(
        yaml.safe_dump({"sut": {"system": "je-streams@2.0"}, "cases": [case_ref]}),
    )
    scripted, _, _ = _load_v2_case("ap-multi-stream-fy25")
    (run_dir / case_ref / "streams.json").write_text(scripted)
    checked = check_record(run_dir)
    assert all(r.passed for results in checked.values() for r in results)


# --- je-streams@3.0 (transaction-streams@2: direction, inference_notes, ISA 315 audit_focus) ---


def _load_v3_case(name: str) -> tuple[str, Population, Events]:
    folder = REPO / f"data/cases/{name}/1"
    scripted = (REPO / f"artifacts/registry/models/scripted/4/{name}@1/streams.json").read_text()
    pop = Population(json.loads((folder / "bundle.json").read_text())["population"])
    evs = read(Events, yaml.safe_load((folder / "events.yaml").read_text()), f"{name}/events.yaml")
    return scripted, pop, evs


def _failed_v3(text: str, pop: Population, evs: Events) -> list[str]:
    parsed = read_json_answer(text, pop.current, pop.prior, version=3)
    return [f"{r.check}: {r.detail}" for r in check(parsed, pop, evs) if not r.passed]


def test_all_three_v3_scripted_cases_pass() -> None:
    for case_name in ("ap-minimal-fy25", "ap-changed-fy25", "ap-multi-stream-fy25"):
        scripted, pop, evs = _load_v3_case(case_name)
        assert _failed_v3(scripted, pop, evs) == [], f"{case_name} had failures"


def test_v3_wrong_direction_fails_rows() -> None:
    scripted, pop, evs = _load_v3_case("ap-minimal-fy25")
    data = json.loads(scripted)
    data["streams"][2]["direction"] = "debit"
    assert _failed_v3(json.dumps(data), pop, evs) == ["rows: S3: direction 'debit', not 'credit'"]


def test_v3_unchanged_manual_opposite_direction_stream_requires_question_and_focus() -> None:
    scripted, pop, evs = _load_v3_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    # S4 is the unchanged MANUAL-JE reversal in Jan, opposite S3. Without its question, both the
    # questions check and the audit focus check fail.
    data["questions"] = [q for q in data["questions"] if q["stream"] != "S4"]
    failures = _failed_v3(json.dumps(data), pop, evs)
    assert "questions: S4 (manual/multi-stream, opposite-direction pair): none" in failures
    assert "audit focus: S4: missing accrual_reversal" in failures


def test_v3_missing_audit_focus_or_bad_related_stream_fails() -> None:
    scripted, pop, evs = _load_v3_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    data["questions"][2]["audit_focus"] = ["process_and_controls"]
    data["questions"][2]["related_streams"] = ["S5", "S9"]
    failures = _failed_v3(json.dumps(data), pop, evs)
    assert "audit focus: S5: missing classification" in failures
    assert "questions: S5: lists itself in related_streams" in failures
    assert "questions: related stream S9 on S5, which is no stream of the table" in failures


def test_v3_check_record_dispatches_to_transaction_streams_2(tmp_path) -> None:
    case_ref = "ap-multi-stream-fy25@1"
    run_dir = tmp_path / "record-v3"
    (run_dir / case_ref).mkdir(parents=True)
    (run_dir / "run.yaml").write_text(
        yaml.safe_dump({"sut": {"system": "je-streams@3.0"}, "cases": [case_ref]}),
    )
    scripted, _, _ = _load_v3_case("ap-multi-stream-fy25")
    (run_dir / case_ref / "streams.json").write_text(scripted)
    checked = check_record(run_dir)
    assert all(r.passed for results in checked.values() for r in results)


# --- je-streams@3.1 (transaction-streams@3: a question asks one thing, tie-out to the views) ---


def _load_v4_case(name: str) -> tuple[str, Population, Events]:
    folder = REPO / f"data/cases/{name}/1"
    scripted = (REPO / f"artifacts/registry/models/scripted/5/{name}@1/streams.json").read_text()
    pop = Population(json.loads((folder / "bundle.json").read_text())["population"])
    evs = read(Events, yaml.safe_load((folder / "events.yaml").read_text()), f"{name}/events.yaml")
    return scripted, pop, evs


def _failed_v4(text: str, pop: Population, evs: Events) -> list[str]:
    parsed = read_json_answer(text, pop.current, pop.prior, version=4)
    return [f"{r.check}: {r.detail}" for r in check(parsed, pop, evs) if not r.passed]


def test_all_three_v4_scripted_cases_pass() -> None:
    for case_name in ("ap-minimal-fy25", "ap-changed-fy25", "ap-multi-stream-fy25"):
        scripted, pop, evs = _load_v4_case(case_name)
        assert _failed_v4(scripted, pop, evs) == [], f"{case_name} had failures"


def test_v4_two_questions_in_one_and_a_fifth_question_fail() -> None:
    scripted, pop, evs = _load_v4_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    first = data["questions"][0]
    first["question"] += " Who approved it?"
    data["questions"].append(dict(first, question="What supports the amount?"))
    assert _failed_v4(json.dumps(data), pop, evs) == [
        "one question each: S3: 2 question marks",
        "questions per stream: S3: 5 questions",
    ]


def test_v4_a_stream_linked_to_the_wrong_preparer_fails_the_tie_out() -> None:
    scripted, pop, evs = _load_v4_case("ap-minimal-fy25")
    data = json.loads(scripted)
    data["streams"][2]["preparer"] = "J.MILLER"
    failures = _failed_v4(json.dumps(data), pop, evs)
    assert "rows: S3: posting_user 'J.MILLER', not 'SYS_AP'" in failures
    assert any(f.startswith("tie-out: preparers: SYS_AP amount_fy25") for f in failures)


def test_v4_an_unchanged_stream_of_a_shared_source_needs_a_question_and_its_relation() -> None:
    scripted, pop, evs = _load_v4_case("ap-multi-stream-fy25")
    data = json.loads(scripted)
    data["questions"] = [q for q in data["questions"] if q["stream"] != "S4"]
    assert _failed_v4(json.dumps(data), pop, evs) == [
        "topic and assertion: S4: missing related_stream",
        "questions: S4 (source with several streams, opposite-direction pair): none",
    ]


def test_v4_check_record_dispatches_to_transaction_streams_3(tmp_path) -> None:
    case_ref = "ap-multi-stream-fy25@1"
    run_dir = tmp_path / "record-v4"
    (run_dir / case_ref).mkdir(parents=True)
    (run_dir / "run.yaml").write_text(yaml.safe_dump({"sut": {"system": "je-streams@3.1"}, "cases": [case_ref]}))
    scripted, _, _ = _load_v4_case("ap-multi-stream-fy25")
    (run_dir / case_ref / "streams.json").write_text(scripted)
    checked = check_record(run_dir)
    assert all(r.passed for results in checked.values() for r in results)


# --- je-streams@3.4 (transaction-streams@4: the preparer named the posting user) ---


def _load_v5_case(name: str) -> tuple[str, Population, Events]:
    folder = REPO / f"data/cases/{name}/2"
    scripted = (REPO / f"artifacts/registry/models/scripted/8/{name}@2/streams.json").read_text()
    pop = Population(json.loads((folder / "bundle.json").read_text())["population"])
    evs = read(Events, yaml.safe_load((folder / "events.yaml").read_text()), f"{name}/events.yaml")
    return scripted, pop, evs


def _failed_v5(text: str, pop: Population, evs: Events) -> list[str]:
    parsed = read_json_answer(text, pop.current, pop.prior, version=5)
    return [f"{r.check}: {r.detail}" for r in check(parsed, pop, evs) if not r.passed]


def test_all_three_v5_scripted_cases_pass() -> None:
    for case_name in ("ap-minimal-fy25", "ap-changed-fy25", "ap-multi-stream-fy25"):
        scripted, pop, evs = _load_v5_case(case_name)
        assert _failed_v5(scripted, pop, evs) == [], f"{case_name} had failures"


def test_v5_a_stream_linked_to_the_wrong_posting_user_fails_the_tie_out() -> None:
    scripted, pop, evs = _load_v5_case("ap-minimal-fy25")
    data = json.loads(scripted)
    data["streams"][2]["posting_user"] = "J.MILLER"
    failures = _failed_v5(json.dumps(data), pop, evs)
    assert "rows: S3: posting_user 'J.MILLER', not 'SYS_AP'" in failures
    assert any(f.startswith("tie-out: posting_users: SYS_AP amount_fy25") for f in failures)


def test_v5_an_answer_that_names_the_preparer_does_not_match_transaction_streams_4() -> None:
    scripted, pop, _ = _load_v5_case("ap-minimal-fy25")
    data = json.loads(scripted)
    data["streams"][0]["preparer"] = data["streams"][0].pop("posting_user")
    try:
        read_json_answer(json.dumps(data), pop.current, pop.prior, version=5)
    except Invalid as problem:
        assert "does not match transaction-streams@4" in str(problem) and "'posting_user' is a required" in str(problem)
    else:
        raise AssertionError("an answer with preparer was read as transaction-streams@4")


def test_v5_check_record_dispatches_to_transaction_streams_4(tmp_path) -> None:
    case_ref = "ap-multi-stream-fy25@2"
    run_dir = tmp_path / "record-v5"
    (run_dir / case_ref).mkdir(parents=True)
    (run_dir / "run.yaml").write_text(yaml.safe_dump({"sut": {"system": "je-streams@3.4"}, "cases": [case_ref]}))
    scripted, _, _ = _load_v5_case("ap-multi-stream-fy25")
    (run_dir / case_ref / "streams.json").write_text(scripted)
    checked = check_record(run_dir)
    assert all(r.passed for results in checked.values() for r in results)


def test_events_must_post_to_the_case_account_in_its_years() -> None:
    spec = yaml.safe_load((CASE / "events.yaml").read_text())
    spec["events"][0]["credit"] = spec["events"][0]["debit"] = "Prepaid expenses"
    spec["events"][1]["dates"] = [["2031-01-15"]]
    try:
        read(Events, spec, "events.yaml")
    except Invalid as problem:
        assert "is on neither side" in str(problem) and "2031-01-15 is not in the years" in str(problem)
    else:
        raise AssertionError("a broken events.yaml was read")
