"""LLM judges: an evaluator that is a model, asked one rule by its prompt
(docs/evaluation/evaluators/evaluator-requirements.md). Its file,
artifacts/registry/evaluators/<name>/<version>.yaml, names what it judges and its prompt by ref, as
a system's phase names its prompt, and no model. The prompt is in the environment's prompts
registry, artifacts/registry/prompts/<name>/<version>.md, read as the runner reads a phase's prompt
(judging.py). An entry of an evaluator set pairs the evaluator with a model config and says how many
times it is asked about each trace. The model is called as a run calls the SUT's (runner.model),
with the evaluator's prompt as the system prompt. It answers PASS, or FAIL with a note saying why.

The model gets the case trace only: what the phase was sent (<phase>.sent.md) and what it answered
(<phase>.json). Neither names the arm, the experiment, the run or the system's version, so the
model can't favor an arm (J8).

An evaluator whose file says `asks: question` is asked about each question of the answer at once:
its model answers one result for each question, in their order, each PASS, or FAIL with a note. A
question's result is the one every repeat gives it, else NOT JUDGEABLE, and the evaluator's result
is its questions' in common. Each question is an item, kept with the input's ids it is about, so
analysis can follow one question through the repeats (docs/evaluation/evaluators/scales.md)."""

from __future__ import annotations

import functools
import json
import re
from collections import Counter
from collections.abc import Callable
from typing import Literal

from artifacts import CaseRef, EvaluatorRef, Invalid, Name, PromptRef, SchemaRef, Shape, Version, read
from phased import PhaseId
from pydantic import model_validator

from evaluators import UNREADABLE, Asked, Evaluator, Item, Trace, VerdictResult, common
from runner.domain import ModelConfig
from runner.model import AskModel, Needs, ready
from understanding import about, read_answer

FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.DOTALL)


class EvaluatorFile(Shape):
    """An LLM judge (artifacts/registry/evaluators/<name>/<version>.yaml): one rule, in the prompt
    it names. Another prompt is a new version of the prompt, and a new version of the evaluator that
    names it, both given by hand."""

    kind: Literal["evaluator"]
    id: Name
    version: Version
    system: Name
    """The system it judges, by name."""
    phase: str
    outputs: list[SchemaRef]
    """The output schemas it reads."""
    prompt: PromptRef
    """The prompt the model gets as its system prompt, in the prompts registry: the rule, and the
    shape of the answer."""
    asks: Literal["trace", "question"] = "trace"
    """What the model answers for: the trace, or each question of the answer, one by one."""

    @property
    def ref(self) -> EvaluatorRef:
        return EvaluatorRef(self.id, self.version)


class Given(Shape):
    """The model's answer, as it writes it: PASS, or FAIL with a note saying why."""

    result: Literal["PASS", "FAIL"]
    note: str | None = None

    @model_validator(mode="after")
    def _a_fail_says_why(self) -> Given:
        if self.result == "FAIL" and not self.note:
            raise ValueError("a FAIL has no note")
        return self


def later(config: ModelConfig, needs: Needs) -> Callable[[CaseRef], AskModel]:
    """The model the config describes, made ready when it judges its first trace, so a judging
    wakes no model until its plan is checked. Then the model for each case: a scripted model
    answers each case with that case's answers."""
    made = functools.cache(lambda: ready(config, needs))
    return lambda case: made()(case)


def message(trace: Trace, phase: str) -> str:
    """What the model gets: the phase's input and its answer, each between tags."""
    sent = trace.answer(phase, ".sent.md").read_text().strip()
    answer = trace.answer(phase).read_text().strip()
    return f"<input>\n{sent}\n</input>\n\n<answer>\n{answer}\n</answer>\n"


class ByQuestion(Shape):
    """The model's answer, as it writes it, when it is asked about each question: one result for
    each question, in their order."""

    questions: list[Given]


def parsed(text: str) -> object:
    """The JSON object the model wrote, with a code fence around it taken off. ValueError if it
    isn't JSON."""
    text = text.strip()
    if fenced := FENCE.match(text):
        text = fenced.group(1)
    try:
        return json.loads(text)
    except ValueError as e:
        raise ValueError(f"not JSON ({e})") from None


def given(text: str) -> Given:
    """The model's answer read. ValueError or Invalid if it isn't one JSON object of that shape."""
    return read(Given, parsed(text), "the answer")


def agreed(asked: list[Asked]) -> VerdictResult:
    """The evaluator's result from its answers on one trace: the result all of them give, with the
    first one's note, or NOT JUDGEABLE if they disagree. The answers are kept when there are
    several."""
    counts = Counter(a.result for a in asked)
    if len(counts) == 1:
        result, note = asked[0].result, asked[0].note
    else:
        result = "NOT JUDGEABLE"
        note = "the repeats disagree: " + ", ".join(f"{n} {r}" for r, n in counts.most_common())
    return VerdictResult(result=result, note=note, repeats=asked if len(asked) > 1 else None)


def agreed_by_question(asked: list[Asked], questions: dict[str, tuple[str, ...]]) -> VerdictResult:
    """The evaluator's result from its answers on one trace, question by question: each question's
    result is the one every repeat gives it, with the first FAIL's note, else NOT JUDGEABLE, with
    how the repeats split. A repeat that can't be read is NOT JUDGEABLE on every question. The
    evaluator's result is its questions' result in common. Every repeat must agree on each question,
    as `agreed` asks of the trace: three FAILs on three different questions don't agree."""
    items = {}
    for place, ids in questions.items():
        found = [(a.items or {}).get(place) or Item(about=ids, result=a.result, detail=a.note) for a in asked]
        counts = Counter(i.result for i in found)
        if len(counts) == 1:
            fail = next((i for i in found if i.result == "FAIL"), found[0])
            items[place] = Item(about=ids, result=found[0].result, detail=fail.detail)
        else:
            split = ", ".join(f"{n} {r}" for r, n in counts.most_common())
            items[place] = Item(about=ids, result="NOT JUDGEABLE", detail=f"the repeats disagree: {split}")
    result = common(i.result for i in items.values())
    return VerdictResult(result=result, items=items, repeats=asked if len(asked) > 1 else None)


def model_evaluator(
    file: EvaluatorFile, prompt: str, model_for: Callable[[CaseRef], AskModel], repeat: int
) -> Evaluator:
    """The LLM judge `file` describes, with `prompt`, the text of the prompt it names, which
    `model_for(case)` answers, asked `repeat` times on each trace.

    An answer of the SUT that isn't there or isn't JSON is NOT JUDGEABLE, and the model isn't asked.
    An evaluator asked about each question also needs the answer read as its output schema, and an
    answer with no questions is NOT APPLICABLE, with no model call. A model's answer that can't be
    read is NOT JUDGEABLE too, with what is wrong with it and how it began: the result is about the
    evaluator, not the SUT."""

    def ask(trace: Trace) -> Asked:
        text = model_for(trace.case)(PhaseId(str(file.id)), prompt, message(trace, file.phase))
        try:
            answer = given(text)
        except (ValueError, Invalid) as e:
            return Asked(
                result="NOT JUDGEABLE", note=f"the evaluator's answer can't be read: {e}; it began {text[:200]!r}"
            )
        return Asked(result=answer.result, note=answer.note)

    def ask_by_question(trace: Trace, questions: dict[str, tuple[str, ...]]) -> Asked:
        text = model_for(trace.case)(PhaseId(str(file.id)), prompt, message(trace, file.phase))
        began = f"; it began {text[:200]!r}"
        try:
            answer = read(ByQuestion, parsed(text), "the answer")
        except (ValueError, Invalid) as e:
            return Asked(result="NOT JUDGEABLE", note=f"the evaluator's answer can't be read: {e}{began}")
        if len(answer.questions) != len(questions):
            wrong = f"{len(answer.questions)} results for {len(questions)} questions"
            return Asked(result="NOT JUDGEABLE", note=f"the evaluator's answer has {wrong}{began}")
        items = {
            place: Item(about=ids, result=g.result, detail=g.note)
            for (place, ids), g in zip(questions.items(), answer.questions, strict=True)
        }
        return Asked(result=common(i.result for i in items.values()), items=items)

    def judge(trace: Trace) -> VerdictResult:
        try:
            text = trace.answer(file.phase).read_text()
            json.loads(text)
        except (OSError, ValueError):
            return VerdictResult(result="NOT JUDGEABLE", note=UNREADABLE)
        if file.asks == "trace":
            return agreed([ask(trace) for _ in range(repeat)])
        try:
            answer = read_answer(text, trace.output)
        except Invalid:
            return VerdictResult(result="NOT JUDGEABLE", note=UNREADABLE)
        if not answer["questions"]:
            return VerdictResult(result="NOT APPLICABLE", note="the answer has no questions")
        questions = {f"question {n}": about(q["about"], answer) for n, q in enumerate(answer["questions"], 1)}
        return agreed_by_question([ask_by_question(trace, questions) for _ in range(repeat)], questions)

    def refuse(trace: Trace) -> list[str]:
        sent = trace.answer(file.phase, ".sent.md")
        return [] if sent.exists() else [f"no {sent}: {file.ref} reads what the phase was sent"]

    return Evaluator(
        ref=file.ref,
        system=file.system,
        phase=file.phase,
        outputs=tuple(file.outputs),
        references=(),
        judge=judge,
        refuse=refuse,
    )
