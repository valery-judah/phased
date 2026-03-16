"""Evaluators on other scales than one verdict for the trace
(docs/evaluation/evaluators/scales.md): an evaluator declares what it gives, an old result reads
as a verdict, the evaluators of numbers and categories measure with no pass mark, question-form@2
says which question fails, and an LLM judge asked about each question needs its repeats to agree on
each question."""

import copy
import json

import pytest
import yaml
from artifacts import CaseRef, EvaluatorRef, Invalid, JudgingRef, Name, SchemaRef, SystemRef, Version, read
from pydantic import TypeAdapter, ValidationError

from analysis import (
    AnalysisManifest,
    CaseSummary,
    Condition,
    analyse,
    case_summaries,
    judgings,
    keep,
    observations,
    plan,
    ranges,
)
from charts import PAGE, page, read_kept, write_index
from evaluators import (
    UNREADABLE,
    Asked,
    CategoryResult,
    EvaluatorResult,
    Gives,
    Item,
    NumberResult,
    Trace,
    Verdict,
    VerdictResult,
    misfits,
)
from judging import EVALUATORS, environment
from measures import QUESTION_LOAD, QUESTION_OPENING, opening
from models import EvaluatorFile, agreed_by_question, model_evaluator
from runner import files
from runner.domain import Experiment
from streams import REPO

FOLDER = REPO / "data/cases/ap-fictitious-vendor-fy25/10"
GOLDEN = json.loads((FOLDER / "golden/golden.json").read_text())["answer"]
SENT = "<context>\n" + json.dumps(json.loads((FOLDER / "bundle.json").read_text())["context"]) + "\n</context>\n"


def trace(tmp_path, answer: dict | str) -> Trace:
    """A trace of one record in `tmp_path`, with `answer` as what the phase answered."""
    case = tmp_path / "ap-fictitious-vendor-fy25@10"
    case.mkdir(parents=True, exist_ok=True)
    (case / "understanding.json").write_text(answer if isinstance(answer, str) else json.dumps(answer))
    (case / "understanding.sent.md").write_text(SENT)
    system = SystemRef.parse("je-understanding@3.3")
    ref = CaseRef.parse("ap-fictitious-vendor-fy25@10")
    return Trace(tmp_path, system, SchemaRef.parse("understanding-update@4"), ref, FOLDER)


# The types


def test_a_result_written_before_the_scales_reads_as_a_verdict() -> None:
    kept = {"result": "FAIL", "checks": {"as written": {"result": "FAIL", "detail": "a detail"}}}
    found = TypeAdapter(EvaluatorResult).validate_python(kept)
    assert isinstance(found, VerdictResult) and found.scale == "verdict"
    numbers = TypeAdapter(EvaluatorResult).validate_python({"scale": "number", "values": {"words": 191}})
    assert isinstance(numbers, NumberResult)


def test_a_judge_declares_its_scale_and_a_result_off_it_is_found() -> None:
    with pytest.raises(ValidationError, match="none of them is a verdict"):
        Gives(scale="category", categories=("what", "PASS"))
    with pytest.raises(ValidationError, match="names each of its values with its unit"):
        Gives(scale="number")
    load = Gives(scale="number", units={"questions": "questions", "words": "words"})
    found = misfits(load, NumberResult(values={"questions": 5}))
    assert found == ["the values ['questions'], and the evaluator names ['questions', 'words']"]
    assert misfits(Gives(), NumberResult(values={"questions": 5})) == [
        "a number result, and the evaluator gives verdicts"
    ]


# The evaluators that measure


@pytest.mark.parametrize(
    ("question", "category"),
    [
        ("What is behind the change in SP1?", "what"),
        ("Is the change explained by higher prices?", "yes/no"),
        ("Given CTL2, how has the access been controlled?", "how"),
        ("Since K2 made K.NOVAK backup, while CTL2 says nobody does, how is it reviewed?", "how"),
        ("Beyond the about 200,000 GBP in K1, what is behind the rest?", "what"),
        ("USR1 describes SYS_MATCH: why did it not record them?", "why"),
        ("On what date did the vouchers start?", "what"),
        ("The vouchers are listed.", "other"),
    ],
)
def test_a_question_is_sorted_by_the_word_its_ask_opens_with(question: str, category: str) -> None:
    assert opening(question)[0] == category


def test_the_judges_that_measure_count_and_sort_with_no_pass_mark(tmp_path) -> None:
    answer = copy.deepcopy(GOLDEN)
    answer["questions"][0]["question"] = "Is the change in SP1 explained by higher prices than AE1 expects?"
    t = trace(tmp_path, answer)
    load = QUESTION_LOAD.judge(t)
    assert isinstance(load, NumberResult)
    words = [len(q["question"].split()) for q in answer["questions"]]
    assert load.values == {"questions": 5, "words": sum(words), "longest question": max(words)}
    sorted_ = QUESTION_OPENING.judge(t)
    assert isinstance(sorted_, CategoryResult)
    assert [i.category for i in sorted_.items.values()] == ["yes/no", "what", "how", "why", "how"]
    assert sorted_.items["question 1"].about == ("AE1", "SP1")
    unreadable = trace(tmp_path / "other", "not JSON")
    load, sorted_ = QUESTION_LOAD.judge(unreadable), QUESTION_OPENING.judge(unreadable)
    assert isinstance(load, NumberResult) and isinstance(sorted_, CategoryResult)
    assert load.values["words"] == "NOT JUDGEABLE"
    assert sorted_.result == "NOT JUDGEABLE"


def test_question_form_2_says_which_question_fails_and_finds_a_closed_first_question(tmp_path) -> None:
    answer = copy.deepcopy(GOLDEN)
    answer["questions"][0]["question"] = "Is the change in SP1 explained by higher prices than AE1 expects?"
    t = trace(tmp_path, answer)
    by_item = EVALUATORS[EvaluatorRef.parse("question-form@2")].judge(t)
    whole = EVALUATORS[EvaluatorRef.parse("question-form@1")].judge(t)
    assert isinstance(by_item, VerdictResult) and isinstance(whole, VerdictResult)
    assert by_item.checks is not None and whole.checks is not None
    for check, found in whole.checks.items():
        assert by_item.checks[check].result == found.result
    first = by_item.checks["open question first"]
    assert first.result == "FAIL"
    assert first.items is not None and {p: i.result for p, i in first.items.items()} == {
        "change SP1": "FAIL",
        "change SP4": "PASS",
        "change SP6": "NOT APPLICABLE",
    }
    rows = by_item.checks["names its rows"].items
    assert rows is not None and rows["question 1"].about == ("AE1", "SP1")


# An LLM judge asked about each question

QUESTIONS = {f"question {n}": (f"SP{n}",) for n in (1, 2, 3)}


def file_asking_each_question() -> EvaluatorFile:
    ref = EvaluatorRef.parse("no-suggested-answer@3")
    return files.read_file(EvaluatorFile, ref, environment(Name("local")).path(ref))


def answers(*written: str):
    found = iter(written)
    return lambda case: lambda *_: next(found)


def test_an_llm_judge_asked_about_each_question_needs_its_repeats_to_agree_on_each(tmp_path) -> None:
    judge = file_asking_each_question()
    pass_ = {"result": "PASS"}

    def fail(n: int) -> list[dict]:
        return [pass_ if m != n else {"result": "FAIL", "note": f"question {m} leads"} for m in range(1, 6)]

    three = [json.dumps({"questions": fail(n)}) for n in (1, 2, 3)]
    found = model_evaluator(judge, "a prompt", answers(*three), 3).judge(trace(tmp_path, GOLDEN))
    assert isinstance(found, VerdictResult)
    assert found.result == "NOT JUDGEABLE"  # three FAILs on three different questions don't agree
    assert found.items is not None
    assert [found.items[f"question {n}"].result for n in range(1, 6)] == ["NOT JUDGEABLE"] * 3 + ["PASS"] * 2
    assert found.items["question 1"].detail == "the repeats disagree: 2 PASS, 1 FAIL"
    same = [json.dumps({"questions": fail(4)})] * 3
    agreed = model_evaluator(judge, "a prompt", answers(*same), 3).judge(trace(tmp_path, GOLDEN))
    assert isinstance(agreed, VerdictResult)
    assert agreed.result == "FAIL" and agreed.items is not None
    assert (agreed.items["question 4"].result, agreed.items["question 4"].detail) == ("FAIL", "question 4 leads")
    assert agreed.items["question 4"].about == ("PS3", "USR1")


def test_a_judge_asked_about_each_question_is_refused_a_short_answer_and_skips_no_questions(tmp_path) -> None:
    judge = file_asking_each_question()
    short = json.dumps({"questions": [{"result": "PASS"}]})
    found = model_evaluator(judge, "a prompt", answers(short), 1).judge(trace(tmp_path, GOLDEN))
    assert isinstance(found, VerdictResult)
    assert found.result == "NOT JUDGEABLE"
    assert found.items is not None and "1 results for 5 questions" in (found.items["question 1"].detail or "")
    none = {**copy.deepcopy(GOLDEN), "questions": []}
    asked: list[str] = []
    skipped = model_evaluator(judge, "a prompt", lambda case: lambda *a: asked.append("asked") or "", 3)
    nothing = skipped.judge(trace(tmp_path / "none", none))
    assert isinstance(nothing, VerdictResult) and nothing.result == "NOT APPLICABLE"
    assert asked == []


def test_items_agree_by_question_with_the_first_fails_note() -> None:
    def asked(*results: Verdict) -> Asked:
        items = {
            p: Item(about=QUESTIONS[p], result=r, detail="why" if r == "FAIL" else None)
            for p, r in zip(QUESTIONS, results, strict=True)
        }
        return Asked(result="FAIL" if "FAIL" in results else "PASS", items=items)

    found = agreed_by_question([asked("PASS", "FAIL", "PASS"), asked("PASS", "FAIL", "PASS")], QUESTIONS)
    assert found.result == "FAIL"
    assert found.items is not None and found.items["question 2"].detail == "why"


# Analysis of numbers, categories and items

ARMS = [Name("baseline"), Name("candidate")]
EXPERIMENT = read(
    Experiment,
    {
        "kind": "experiment",
        "id": "test-scales",
        "version": "1",
        "question": "Do the answers differ?",
        "arms": {"baseline": "test-manifest@1", "candidate": "test-manifest@2"},
        "repeat": 3,
    },
    "test",
)
OPENINGS = ("what", "why", "how", "who", "when", "where", "which", "yes/no", "other")


def kept_judging(runs, results: dict[tuple[str, int], dict]) -> None:
    """A completed judging of the test experiment in `runs`, by a number evaluator, a category
    evaluator and a verdict evaluator with items, with a result file for each (arm, repeat) in
    `results`: its evaluators' results on the one case."""
    folder = runs / "test-scales@1/judgings/test-scales-measures@1"
    record = {
        "judging": "test-scales-measures@1",
        "environment": "local",
        "records": "test-scales@1",
        "evaluator_set": "a-set@1",
        "evaluators": [{"evaluator": "question-load@1"}, {"evaluator": "question-opening@1"}],
        "runs": [
            {"run": f"run-{arm}-{n}", "record": f"{arm}/{n}", "system": "a-system@1"}
            | {"repeat": {"experiment": "test-scales@1", "arm": arm, "number": n}}
            for arm, n in results
        ],
        "gives": {
            "question-load@1": {"scale": "number", "units": {"words": "words"}},
            "question-opening@1": {"scale": "category", "categories": list(OPENINGS)},
        },
        "evals": "evals@0.13.0",
        "python": "python@3.12.11",
        "execution": {"status": "completed", "started": "2025-11-26T00:00:00Z"},
    }
    for (arm, n), judges in results.items():
        (folder / arm).mkdir(parents=True, exist_ok=True)
        run = {
            "run": f"run-{arm}-{n}",
            "result": "PASS",
            "cases": {"a-case@1": {"result": "PASS", "judges": judges}},
        }
        (folder / f"{arm}/{n}.json").write_text(json.dumps(run))
    (folder / "judging.yaml").write_text(yaml.safe_dump(record))


def judged(words: int | str, openings: list[tuple[str, list[str]]] | None) -> dict:
    """The results of the number evaluator and the category evaluator on one trace. `openings`: each
    question's category and about, or None for an answer that can't be read."""
    sorted_ = (
        {"scale": "category", "result": "NOT JUDGEABLE", "note": UNREADABLE}
        if openings is None
        else {
            "scale": "category",
            "items": {f"question {n}": {"about": a, "category": c} for n, (c, a) in enumerate(openings, 1)},
        }
    )
    return {"question-load@1": {"scale": "number", "values": {"words": words}}, "question-opening@1": sorted_}


def summaries_of(tmp_path) -> dict[tuple[str, str, str | None, str | None], CaseSummary]:
    ((judging,), _) = judgings(EXPERIMENT.ref, tmp_path)
    found = case_summaries(observations(judging), ARMS, 3)
    return {(str(s.arm), str(s.judge), s.check, s.item): s for s in found}


QUESTIONS_OF = [("what", ["SP1"]), ("how", ["U1"])]


def test_numbers_and_categories_are_read_from_a_judging_and_summed_up_by_their_scale(tmp_path) -> None:
    baseline = {("baseline", n): judged(w, QUESTIONS_OF) for n, w in enumerate((191, 163, 162), 1)}
    candidate = {("candidate", 1): judged(153, QUESTIONS_OF), ("candidate", 2): judged(149, [("what", ["SP1"])])}
    kept_judging(tmp_path, baseline | candidate | {("candidate", 3): judged("NOT JUDGEABLE", None)})
    found = summaries_of(tmp_path)
    words = found["baseline", "question-load@1", "words", None]
    assert words.shown() == "162, 163, 191  med 163"
    assert found["candidate", "question-load@1", "words", None].shown() == "149, 153  incomplete: 1 NOT JUDGEABLE"
    what = found["baseline", "question-opening@1", "what", None]
    assert (what.scale, what.shown()) == ("number", "1, 1, 1  med 1")
    item = found["baseline", "question-opening@1", None, "SP1"]
    assert (item.scale, item.shown(), item.places) == ("category", "what, what, what  the same", ("question 1",))
    absent = found["candidate", "question-opening@1", None, "U1"]
    assert absent.shown() == "how  incomplete: 1 absent, 1 missing"  # repeat 2 has no U1, repeat 3 can't be read


@pytest.mark.parametrize(
    ("baseline", "candidate", "change"),
    [
        ((191, 163, 162), (153, 149, 145), "lower"),
        ((5, 5, 5), (5, 5, 5), "the same"),
        ((5, 5, 6), (6, 6, 7), "within the spread"),  # ranges that touch overlap
        ((40, 41, 42), (50, 51, 52), "higher"),
        ((145, 149, 153), (161, 181, "NOT JUDGEABLE"), "undetermined"),  # the third could be 150
        ((145, 149, 153), (140, 181, "NOT JUDGEABLE"), "within the spread"),  # whatever the third is
    ],
)
def test_a_number_is_higher_or_lower_only_when_its_ranges_are_apart(tmp_path, baseline, candidate, change) -> None:
    results = {("baseline", n): judged(w, QUESTIONS_OF) for n, w in enumerate(baseline, 1)}
    results |= {("candidate", n): judged(w, QUESTIONS_OF) for n, w in enumerate(candidate, 1)}
    kept_judging(tmp_path, results)
    found = summaries_of(tmp_path)
    key = ("question-load@1", "words", None)
    assert ranges(found[("baseline", *key)], found[("candidate", *key)]) == change


def test_a_category_changes_only_when_each_arm_agrees_on_another(tmp_path) -> None:
    results = {("baseline", n): judged(1, QUESTIONS_OF) for n in (1, 2, 3)}
    results |= {("candidate", n): judged(1, [("yes/no", ["SP1"]), ("how", ["U1"])]) for n in (1, 2, 3)}
    kept_judging(tmp_path, results)
    found = summaries_of(tmp_path)
    key = ("question-opening@1", None, "SP1")
    assert ranges(found[("baseline", *key)], found[("candidate", *key)]) == "changed"
    counts = ("question-opening@1", "yes/no", None)
    assert ranges(found[("baseline", *counts)], found[("candidate", *counts)]) == "higher"


def test_a_condition_on_a_number_or_a_category_is_refused(tmp_path) -> None:
    kept_judging(tmp_path, {(arm, n): judged(1, QUESTIONS_OF) for arm in ("baseline", "candidate") for n in (1, 2, 3)})
    manifest = AnalysisManifest(
        kind="analysis",
        id=Name("test-scales-words"),
        version=Version("1"),
        experiment=EXPERIMENT.ref,
        judgings=[JudgingRef.parse("test-scales-measures@1")],
        baseline=Name("baseline"),
        rule="ranges@1",
        conditions=(Condition(reads="question-load@1/words", expect="unchanged", arm=Name("candidate")),),
    )
    with pytest.raises(Invalid, match="gives numbers, and a condition reads verdicts only"):
        plan(manifest, EXPERIMENT, tmp_path)


def test_the_charts_show_each_value_and_a_hollow_mark_for_none(tmp_path) -> None:
    results = {("baseline", n): judged(w, QUESTIONS_OF) for n, w in enumerate((162, 163, 191), 1)}
    results |= {("candidate", 1): judged(153, QUESTIONS_OF), ("candidate", 2): judged(149, [("yes/no", ["SP1"])])}
    kept_judging(tmp_path, results | {("candidate", 3): judged("NOT JUDGEABLE", None)})
    manifest = AnalysisManifest(
        kind="analysis",
        id=Name("test-scales-charts"),
        version=Version("1"),
        experiment=EXPERIMENT.ref,
        judgings=[JudgingRef.parse("test-scales-measures@1")],
        baseline=Name("baseline"),
        rule="ranges@1",
    )
    analysis = analyse(plan(manifest, EXPERIMENT, tmp_path))
    keep(analysis, "2025-11-26T00:00:00Z")
    text = page(read_kept(analysis.plan.folder, EXPERIMENT, analysis.plan.judgings))
    assert text.count('class="dot"') == 5  # the words of 3 baseline repeats and 2 candidate ones
    assert text.count('class="hollow"') == 1  # the candidate's third answer, which can't be read
    assert "undetermined</text>" in text  # 149 and 153 are below 162 to 191; the third could be 170
    assert '<td class="cat"' in text and "yes/no" in text
    (analysis.plan.folder / PAGE).write_text(text)
    index = write_index(tmp_path).read_text()
    assert 'href="test-scales@1/analyses/test-scales-charts@1/charts.html"' in index
