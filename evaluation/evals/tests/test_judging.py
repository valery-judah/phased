"""Judging: today's checks give one result per check, each rule of rules.py fails the answer it is
written for, an LLM judge judges from the trace alone (J8), a judging reads an experiment's records
or records listed one by one, and it is refused, kept and complete as judging.py says (J4, J5,
J6)."""

import copy
import json

import pytest
import yaml
from artifacts import (
    CaseRef,
    Digest,
    EvaluatorRef,
    EvaluatorSetRef,
    ExperimentRef,
    Invalid,
    Name,
    SchemaRef,
    SystemRef,
    Version,
)

from evaluators import UNDERSTANDING_CHECKS, Trace, VerdictResult, common, unreadable
from judging import (
    EVALUATORS,
    Execution,
    JudgingManifest,
    environment,
    incomplete,
    judge,
    plan,
    read_result,
    write_record,
)
from models import EvaluatorFile, model_evaluator
from rules import numbers, question_form, read_case, requests, wording
from runner import files
from runner.files import Environment, Records
from streams import REPO, Result

FOLDER = REPO / "data/cases/ap-fictitious-vendor-fy25/10"
GOLDEN = json.loads((FOLDER / "golden/golden.json").read_text())["answer"]
CASE = read_case(json.loads((FOLDER / "bundle.json").read_text()))
MANIFEST = JudgingManifest(
    kind="judging",
    id=Name("test-judging"),
    version=Version("1"),
    environment=Name("local"),
    records=ExperimentRef.parse("ap-understanding-sonnet-repeat@1"),
    evaluators=EvaluatorSetRef.parse("understanding-checks@1"),
)


def verdicts(rule, answer) -> dict[str, str]:
    return {check: judged.result for check, judged in rule(answer, CASE).items()}


def spoiled() -> dict:
    return copy.deepcopy(GOLDEN)


def test_an_unreadable_answer_fails_its_format_and_is_judged_on_nothing_else() -> None:
    judged = unreadable(UNDERSTANDING_CHECKS, [Result("format", False, "the answer is not valid JSON")])
    assert judged is not None
    assert judged["format"].result == "FAIL"
    assert {judged[c].result for c in UNDERSTANDING_CHECKS if c != "format"} == {"NOT JUDGEABLE"}


def test_a_common_result_fails_if_any_part_fails() -> None:
    assert common(["PASS", "NOT JUDGEABLE", "FAIL"]) == "FAIL"
    assert common(["PASS", "NOT JUDGEABLE"]) == "NOT JUDGEABLE"
    assert common(["PASS", "NOT APPLICABLE"]) == "PASS"
    assert common(["NOT APPLICABLE", "NOT APPLICABLE"]) == "NOT APPLICABLE"


def test_a_cell_written_with_commas_is_not_as_written() -> None:
    answer = spoiled()
    answer["changes"][0]["note"] = answer["changes"][0]["note"].replace("100000", "100,000")
    assert verdicts(numbers, GOLDEN) == {"cited values": "PASS", "as written": "PASS"}
    assert verdicts(numbers, answer) == {"cited values": "PASS", "as written": "FAIL"}


def test_a_cell_of_a_row_the_question_doesnt_name_is_not_a_cited_value() -> None:
    answer = spoiled()
    answer["questions"][0]["question"] = answer["questions"][0]["question"].replace("15732822", "496880")
    assert verdicts(numbers, answer)["cited values"] == "FAIL"


def test_two_question_marks_or_a_row_without_its_cells_fail_the_question_form() -> None:
    answer = spoiled()
    answer["questions"][0]["question"] = "What is behind the change in ACQ-MATCH entries to Inventory (SP1)? Or AE1?"
    assert verdicts(question_form, answer) == {
        "one question mark": "FAIL",
        "at most three per item": "PASS",
        "names its rows": "FAIL",
    }


def test_a_size_word_fails_the_wording() -> None:
    answer = spoiled()
    answer["changes"][0]["note"] += " The change is significant."
    assert verdicts(wording, answer) == {
        "size words": "FAIL",
        "conclusions": "PASS",
        "stream notes without amounts": "PASS",
    }


def test_a_change_covered_by_a_known_event_needs_a_corroborate_with() -> None:
    answer = spoiled()
    answer["changes"][1]["corroborate_with"] = None  # SP4, covered_by K1
    assert verdicts(requests, GOLDEN)["corroborate_with of a change"] == "PASS"
    assert verdicts(requests, answer)["corroborate_with of a change"] == "FAIL"


# A judging, on three records made from the golden answer in a runs folder of the test's own


SENT = "<context>\n" + json.dumps(json.loads((FOLDER / "bundle.json").read_text())["context"]) + "\n</context>\n"
"""What the phase was sent, in part."""


def run_id(number: int) -> str:
    return f"20251125T000000Z-00000{number}"


def make_records(runs, answer: dict, environment: str = "local") -> None:
    """Three records of the experiment, each a whole run.yaml, as the runner writes one."""
    for number in (1, 2, 3):
        folder = runs / "ap-understanding-sonnet-repeat@1/baseline" / str(number)
        (folder / "ap-fictitious-vendor-fy25@10").mkdir(parents=True)
        (folder / "ap-fictitious-vendor-fy25@10/understanding.json").write_text(json.dumps(answer))
        (folder / "ap-fictitious-vendor-fy25@10/understanding.sent.md").write_text(SENT)
        run = {
            "run": run_id(number),
            "manifest": "ap-understanding-sonnet-claude-code@11",
            "repeat": {"experiment": "ap-understanding-sonnet-repeat@1", "arm": "baseline", "number": number},
            "sut": {
                "system": "je-understanding@3.3",
                "model": "sonnet-5.5-claude-code@2",
                "engine": "phased@0.18.0",
                "environment": environment,
            },
            "testset": "ap-understanding@3.2",
            "cases": ["ap-fictitious-vendor-fy25@10"],
            "runner": "runner@0.6.0",
            "python": "python@3.12.11",
            "execution": {"status": "completed", "started": "2025-11-25T00:00:00Z"},
        }
        (folder / "run.yaml").write_text(yaml.safe_dump(run))


LOCAL = environment(Name("local"))


def runs_in(runs, sets=None, judges=None) -> Environment:
    """The local environment, with the records in `runs`, and the evaluator sets in `sets` and the
    LLM judges in `judges` if given."""
    env = environment(Name("local"))
    env.records = Records(runs)
    if sets is not None:
        env.registries["evaluator_sets"] = sets
    if judges is not None:
        env.registries["evaluators"] = judges
    return env


def test_a_judging_keeps_one_result_file_for_each_run_and_runs_once(tmp_path) -> None:
    make_records(tmp_path, GOLDEN)
    judging = plan(MANIFEST, runs_in(tmp_path))
    assert judging.folder == tmp_path / "ap-understanding-sonnet-repeat@1/judgings/test-judging@1"
    judge(judging)
    assert yaml.safe_load((judging.folder / "judging.yaml").read_text())["execution"]["status"] == "completed"
    kept = sorted(str(p.relative_to(judging.folder)) for p in judging.folder.rglob("*") if p.is_file())
    assert kept == ["baseline/1.json", "baseline/2.json", "baseline/3.json", "judging.yaml"]
    first = read_result(judging.folder / "baseline/1.json")
    assert (first.run, first.result) == (run_id(1), "PASS")
    case = first.cases[CaseRef.parse("ap-fictitious-vendor-fy25@10")]
    assert [str(j) for j in case.judges] == ["understanding@1", "golden@1"]
    understood = case.judges[EvaluatorRef.parse("understanding@1")]
    golden = case.judges[EvaluatorRef.parse("golden@1")]
    assert isinstance(understood, VerdictResult) and isinstance(golden, VerdictResult)
    checks, compared = understood.checks, golden.checks
    assert checks is not None and compared is not None
    assert (len(checks), len(compared)) == (9, 14)
    assert {c.result for c in [*checks.values(), *compared.values()]} == {"PASS"}
    assert all(c.detail.endswith("(the golden answer is not reviewed yet)") for c in compared.values())
    assert incomplete(judging) == []
    with pytest.raises(Invalid, match="judged once"):
        plan(MANIFEST, runs_in(tmp_path))


def test_a_judging_keeps_the_digest_of_each_reference_it_read(tmp_path) -> None:
    """A golden answer edited in place under the same case version shows in judging.yaml (E2)."""
    make_records(tmp_path, GOLDEN)
    kept = yaml.safe_load(judge_and_read(plan(MANIFEST, runs_in(tmp_path))))["digests"]
    case = "ap-fictitious-vendor-fy25@10"
    assert sorted(kept["references"][case]) == ["answer_key.json", "bundle.json", "golden/golden.json"]
    assert kept["references"][case]["golden/golden.json"] == str(Digest.of_file(FOLDER / "golden/golden.json"))
    assert list(kept["systems"]) == ["je-understanding@3.3"]
    assert {ref.split("@")[0] for ref in kept["code"]} == {"evaluation", "phased", "runner", "artifacts"}


def judge_and_read(judging) -> str:
    judge(judging)
    return (judging.folder / "judging.yaml").read_text()


def test_records_listed_one_by_one_are_judged_under_the_judgings_own_ref(tmp_path) -> None:
    make_records(tmp_path, GOLDEN)
    by_hand = tmp_path / "planted-faults"
    (tmp_path / "ap-understanding-sonnet-repeat@1/baseline/1").rename(by_hand)
    run = yaml.safe_load((by_hand / "run.yaml").read_text())
    (by_hand / "run.yaml").write_text(yaml.safe_dump({**run, "repeat": None}))
    question = "Does each evaluator pass the golden answer?"
    listed = ["planted-faults", "ap-understanding-sonnet-repeat@1/baseline/2"]
    judging = plan(MANIFEST.model_copy(update={"records": listed, "question": question}), runs_in(tmp_path))
    assert judging.folder == tmp_path / "judgings/test-judging@1"
    judge(judging)
    kept = sorted(str(p.relative_to(judging.folder)) for p in judging.folder.rglob("*") if p.is_file())
    assert kept == ["ap-understanding-sonnet-repeat@1/baseline/2.json", "judging.yaml", "planted-faults.json"]
    assert set(json.loads((judging.folder / "planted-faults.json").read_text())) == {"run", "result", "cases"}
    record = yaml.safe_load((judging.folder / "judging.yaml").read_text())
    assert (record["records"], record["question"]) == (listed, question)
    assert [(r["record"], r.get("repeat")) for r in record["runs"]] == [
        ("planted-faults", None),
        (listed[1], {"experiment": "ap-understanding-sonnet-repeat@1", "arm": "baseline", "number": 2}),
    ]
    assert incomplete(judging) == []
    for wrong in (["planted-faults", "planted-faults"], ["judgings/test-judging@1"], ["../outside"]):
        with pytest.raises(ValueError):
            JudgingManifest.model_validate({**MANIFEST.model_dump(mode="json"), "records": wrong})


def test_a_set_for_another_system_or_a_record_of_another_environment_is_refused(tmp_path) -> None:
    make_records(tmp_path / "local", GOLDEN)
    with pytest.raises(Invalid, match="streams@1 judges je-streams"):
        plan(
            MANIFEST.model_copy(update={"evaluators": EvaluatorSetRef.parse("streams-checks@1")}),
            runs_in(tmp_path / "local"),
        )
    make_records(tmp_path / "pod", GOLDEN, environment="pod")
    with pytest.raises(Invalid, match="a run in pod"):
        plan(MANIFEST, runs_in(tmp_path / "pod"))
    assert not list(tmp_path.glob("*/*/judgings"))


# LLM judges, with the scripted model scripted@18 or a model of its own

ONE_MATTER = files.read_file(
    EvaluatorFile, EvaluatorRef.parse("one-matter@2"), LOCAL.path(EvaluatorRef.parse("one-matter@2"))
)
ONE_MATTER_PROMPT = LOCAL.prompt(ONE_MATTER.prompt)
MEANING = ["no-suggested-answer@2", "premise-held@2", "one-matter@2"]


def a_set(folder, entries: list[dict]) -> None:
    (folder / "test-set").mkdir(parents=True)
    the_set = {"kind": "evaluator-set", "id": "test-set", "version": "1", "evaluators": entries}
    (folder / "test-set/1.yaml").write_text(yaml.safe_dump(the_set))


def test_an_llm_judge_is_asked_as_many_times_as_its_entry_says(tmp_path) -> None:
    make_records(tmp_path / "runs", GOLDEN)
    entries = [{"evaluator": e, "model": "scripted@18", "repeat": 2} for e in MEANING]
    a_set(tmp_path / "sets", entries)
    test_set = MANIFEST.model_copy(update={"evaluators": EvaluatorSetRef.parse("test-set@1")})
    judged = plan(test_set, runs_in(tmp_path / "runs", tmp_path / "sets"))
    judge(judged)
    first = read_result(judged.folder / "baseline/1.json")
    case = first.cases[CaseRef.parse("ap-fictitious-vendor-fy25@10")]
    found = {str(j): r.result for j, r in case.judges.items() if isinstance(r, VerdictResult)}
    assert found == dict(zip(MEANING, ["PASS", "PASS", "FAIL"], strict=True))
    one_matter = case.judges[EvaluatorRef.parse("one-matter@2")]
    assert isinstance(one_matter, VerdictResult)
    assert one_matter.note is not None and one_matter.note.startswith("Question 5")
    assert one_matter.repeats is not None and [a.result for a in one_matter.repeats] == ["FAIL", "FAIL"]
    assert case.judges[EvaluatorRef.parse("premise-held@2")].note is None
    assert (case.result, first.result) == ("FAIL", "FAIL")
    assert incomplete(judged) == []
    kept = yaml.safe_load((judged.folder / "judging.yaml").read_text())
    assert kept["evaluators"] == entries


def trace_of(records) -> Trace:
    return Trace(
        records / "ap-understanding-sonnet-repeat@1/baseline/1",
        SystemRef.parse("je-understanding@3.3"),
        SchemaRef.parse("understanding-update@4"),
        CaseRef.parse("ap-fictitious-vendor-fy25@10"),
        FOLDER,
    )


def test_an_llm_judge_is_sent_the_trace_alone_and_its_unreadable_answer_judges_nothing(tmp_path) -> None:
    make_records(tmp_path, GOLDEN)
    sent: list[str] = []

    def model(phase, prompt, message):
        sent.append(message)
        return "PASS"

    judged = model_evaluator(ONE_MATTER, ONE_MATTER_PROMPT, lambda case: model, 1).judge(trace_of(tmp_path))
    assert isinstance(judged, VerdictResult) and judged.result == "NOT JUDGEABLE"
    assert judged.note is not None and "the evaluator's answer can't be read" in judged.note
    assert "<input>" in sent[0] and GOLDEN["questions"][0]["question"] in sent[0]
    for named in ("baseline", "ap-understanding-sonnet-repeat", "je-understanding", run_id(1)):
        assert named not in sent[0]


def test_a_judging_wakes_no_model_while_planned_and_sends_an_llm_judge_its_prompts_text(tmp_path, monkeypatch) -> None:
    make_records(tmp_path / "runs", GOLDEN)
    a_set(tmp_path / "sets", [{"evaluator": "one-matter@2", "model": "scripted@18", "repeat": 1}])
    sent: list[str] = []

    def ask(phase, prompt, message):
        sent.append(prompt)
        return '{"result": "PASS"}'

    def ready(config, needs):
        sent.append("woken")
        return lambda case: ask

    monkeypatch.setattr("models.ready", ready)
    test_set = MANIFEST.model_copy(update={"evaluators": EvaluatorSetRef.parse("test-set@1")})
    judged = plan(test_set, runs_in(tmp_path / "runs", tmp_path / "sets"))
    assert sent == []  # no model is woken while the judging is planned (J5)
    judge(judged)
    text = (REPO / "artifacts/registry/prompts/one-matter/1.0.md").read_text(encoding="utf-8")
    assert sent == ["woken", text, text, text]  # woken once, then asked about each of the 3 records


def test_an_llm_judges_repeats_must_agree_and_a_fail_says_why(tmp_path) -> None:
    make_records(tmp_path, GOLDEN)
    answers = iter(['{"result": "PASS"}', '{"result": "FAIL", "note": "Question 5 asks two things."}'])
    judged = model_evaluator(ONE_MATTER, ONE_MATTER_PROMPT, lambda case: lambda *_: next(answers), 2).judge(
        trace_of(tmp_path)
    )
    assert isinstance(judged, VerdictResult)
    assert (judged.result, judged.note) == ("NOT JUDGEABLE", "the repeats disagree: 1 PASS, 1 FAIL")
    fails = model_evaluator(ONE_MATTER, ONE_MATTER_PROMPT, lambda case: lambda *_: '{"result": "FAIL"}', 1)
    silent = fails.judge(trace_of(tmp_path))
    assert isinstance(silent, VerdictResult) and silent.result == "NOT JUDGEABLE"
    assert silent.note is not None and "a FAIL has no note" in silent.note


def test_only_an_llm_judge_names_a_model(tmp_path) -> None:
    make_records(tmp_path / "runs", GOLDEN)
    a_set(tmp_path / "sets", [{"evaluator": "numbers@1", "model": "scripted@18"}, {"evaluator": "one-matter@2"}])
    with pytest.raises(Invalid) as refused:
        test_set = MANIFEST.model_copy(update={"evaluators": EvaluatorSetRef.parse("test-set@1")})
        plan(test_set, runs_in(tmp_path / "runs", tmp_path / "sets"))
    assert "numbers@1 is code" in str(refused.value)
    assert "one-matter@2 is an LLM judge" in str(refused.value)


def test_an_llm_judges_prompt_is_a_ref_to_a_prompt_in_the_registry(tmp_path) -> None:
    make_records(tmp_path / "runs", GOLDEN)
    judges = tmp_path / "evaluators"
    (judges / "one-matter").mkdir(parents=True)
    written = yaml.safe_load((LOCAL.registries["evaluators"] / "one-matter/2.yaml").read_text())
    # An evaluator as written before evals 0.7.0, with its prompt in its own file.
    (judges / "one-matter/1.yaml").write_text(yaml.safe_dump({**written, "version": "1", "prompt": ONE_MATTER_PROMPT}))
    (judges / "lost").mkdir()
    (judges / "lost/1.yaml").write_text(yaml.safe_dump({**written, "id": "lost", "version": "1", "prompt": "lost@1.0"}))
    a_set(
        tmp_path / "sets", [{"evaluator": e, "model": "scripted@18", "repeat": 1} for e in ("one-matter@1", "lost@1")]
    )
    env = runs_in(tmp_path / "runs", tmp_path / "sets", judges)
    with pytest.raises(Invalid) as refused:
        plan(MANIFEST.model_copy(update={"evaluators": EvaluatorSetRef.parse("test-set@1")}), env)
    assert "one-matter/1.yaml holds its prompt; since evals 0.7.0" in str(refused.value)
    assert "You check the questions" not in str(refused.value)
    assert "lost@1 names the prompt lost@1.0, and there is no" in str(refused.value)


# An unfinished judging, and a set with no evaluator


def test_an_interrupted_judging_is_kept_beside_and_judged_again_and_a_running_one_is_refused(tmp_path) -> None:
    make_records(tmp_path, GOLDEN)
    first = plan(MANIFEST, runs_in(tmp_path))
    first.folder.mkdir(parents=True)
    write_record(first, Execution(status="interrupted", started="2025-11-25T22:02:59Z", ended="2025-11-25T22:03:10Z"))
    (first.folder / "baseline").mkdir()
    (first.folder / "baseline/1.json").write_text("")
    again = plan(MANIFEST, runs_in(tmp_path))
    set_aside = first.folder.with_name("test-judging@1.interrupted-2025-11-25T220259Z")
    assert again.set_aside == set_aside
    judge(again)
    assert (set_aside / "baseline/1.json").exists()
    assert yaml.safe_load((again.folder / "judging.yaml").read_text())["execution"]["status"] == "completed"
    write_record(again, Execution(status="running", started="2025-11-25T23:00:00Z"))
    with pytest.raises(Invalid, match="says running"):
        plan(MANIFEST, runs_in(tmp_path))


def test_a_set_with_no_evaluator_is_refused(tmp_path) -> None:
    make_records(tmp_path / "runs", GOLDEN)
    a_set(tmp_path / "sets", [])
    with pytest.raises(Invalid) as refused:
        test_set = MANIFEST.model_copy(update={"evaluators": EvaluatorSetRef.parse("test-set@1")})
        plan(test_set, runs_in(tmp_path / "runs", tmp_path / "sets"))
    assert "evaluators: List should have at least 1 item" in str(refused.value)


def test_an_evaluator_that_reads_a_right_answer_is_reference_based() -> None:
    based = {str(ref): e.answers for ref, e in EVALUATORS.items() if e.reference_based}
    assert based == {
        "streams@1": ("events.yaml",),
        "understanding@1": ("answer_key.json",),
        "golden@1": ("golden/golden.json",),
    }
