"""A run on its own: cases made here, kept in memory, run by the engine (`phased`)."""

from __future__ import annotations

import re
from typing import Any

import pytest
from artifacts import (
    CaseRef,
    Digest,
    ModelRef,
    Name,
    PromptRef,
    RunManifestRef,
    SchemaRef,
    SystemRef,
    TestSetRef,
    Version,
    read,
)
from phased import Expected, Inputs, PhaseId, System

from runner.domain import (
    Case,
    ChatConfig,
    Digests,
    ModelConfig,
    RecordName,
    RunId,
    RunManifest,
    ScriptedConfig,
)
from runner.model import AskModel, ModelFailed, ModelTimedOut, scripted
from runner.run import Kept, Plan, run


def run_manifest(version: str, model: str) -> RunManifest:
    data = {"kind": "run", "id": "try", "version": version, "environment": "local"}
    return read(RunManifest, {**data, "system": "sys@1", "model": model, "testset": "set@1"}, "t")


def by_phase(**answers: str) -> dict[PhaseId, str]:
    return {PhaseId(phase): answer for phase, answer in answers.items()}


RUN = run_manifest("1", "scripted@2")
RUN_ID = RunId("20251105T120000Z-0000aa")
ANSWERS = {
    CaseRef.parse("a@1"): by_phase(first="a1", second="a2"),
    CaseRef.parse("b@1"): by_phase(first="b1", second="b2"),
}


def scripted_for(case: CaseRef) -> AskModel:
    return scripted(ANSWERS[case])


def system(inputs: Any) -> System:
    """Two phases: the first receives the case's note, the second the first's answer."""
    data = {
        "kind": "pipeline",
        "id": "sys",
        "version": "1",
        "engine": "phased@0",
        "inputs": inputs,
        "phases": [
            {"id": "first", "prompt": "first@1", "receives": ["note"]},
            {"id": "second", "prompt": "second@1", "receives": ["first"]},
        ],
    }
    return read(System, data, "sys@1")


MANIFEST = system(["note"])  # names no schema


def no_schema(ref: SchemaRef) -> dict[str, Any]:
    raise AssertionError(f"MANIFEST names no schemas, but {ref} was read")


def case(name: str, note: str) -> Case:
    """A case whose inputs are read against MANIFEST, as files.py reads one."""
    return Case(CaseRef.of(name, "1"), read(Inputs, {"note": note}, name, context=Expected(MANIFEST, no_schema)))


SCRIPTED = ScriptedConfig(kind="model", id=Name("scripted"), version=Version("1"), api="scripted")
LIVE = ChatConfig(kind="model", id=Name("m"), version=Version("1"), api="openai-chat", url="http://m", model="m")


NONE = Digest.of_bytes(b"")
DIGESTS = Digests(system=NONE, prompts={}, schemas={}, model=NONE, cases={}, code={})
"""What a plan here says it read: nothing, since its files are made in code."""

PROMPTS = {phase.prompt: str(phase.prompt) for phase in MANIFEST.phases}
"""Each prompt MANIFEST names, by ref; its text is its ref."""


def plan(
    manifest: RunManifest,
    cases: list[Case],
    model: ModelConfig = SCRIPTED,
    prompts: dict[PromptRef, str] = PROMPTS,
) -> Plan:
    """MANIFEST on `cases`, as files.Environment.plan would plan `manifest`."""
    return Plan(manifest, MANIFEST, model, tuple(cases), prompts, DIGESTS)


def test_each_case_gets_its_own_scripted_answers() -> None:
    kept = Kept()
    cases = [case("a", "case a"), case("b", "case b")]
    run(plan(RUN, cases), RUN_ID, scripted_for, kept)

    record = kept.record
    assert record is not None and record.execution.status == "completed"
    assert record.execution.ended is not None and record.execution.ended >= record.execution.started
    timed = [(str(t.case), str(t.phase)) for t in record.execution.phases]  # each phase, as answered
    assert timed == [("a@1", "first"), ("a@1", "second"), ("b@1", "first"), ("b@1", "second")]
    assert record.run == RUN_ID
    assert (record.manifest, record.sut.system, record.testset, record.sut.model) == (
        RunManifestRef.parse("try@1"),
        SystemRef.parse("sys@1"),
        TestSetRef.parse("set@1"),
        ModelRef.parse("scripted@2"),
    )
    names = (record.sut.engine.name, record.runner.name, record.python.name)
    assert names == (Name("phased"), Name("runner"), Name("python"))
    assert record.cases == (CaseRef.parse("a@1"), CaseRef.parse("b@1"))
    assert kept.answers == ANSWERS
    # What each phase sent: the first its input, the second the first's answer.
    assert kept.sent[CaseRef.parse("b@1")] == by_phase(
        first="<note>\ncase b\n</note>\n",
        second="<first>\nb1\n</first>\n",
    )


def test_a_live_model_answers_every_case() -> None:
    manifest = run_manifest("2", "m@1")

    def ask_model(phase: PhaseId, prompt: str, message: str) -> str:
        return f"{phase} answered {prompt!r}"

    kept = Kept()
    run(plan(manifest, [case("a", "case a")], LIVE), RUN_ID, lambda case: ask_model, kept)

    assert kept.record is not None and kept.record.sut.model == ModelRef.parse("m@1")
    # Each phase was asked with its own prompt, which the engine took from the plan by ref.
    assert kept.answers[CaseRef.parse("a@1")] == by_phase(
        first="first answered 'first@1'",
        second="second answered 'second@1'",
    )
    assert kept.sent[CaseRef.parse("a@1")][PhaseId("second")] == "<first>\nfirst answered 'first@1'\n</first>\n"


@pytest.mark.parametrize(
    ("stopped", "status"),
    [
        (KeyboardInterrupt(), "interrupted"),
        (ModelTimedOut("no answer within 600s"), "timed-out"),
        (ModelFailed("empty answer"), "aborted"),
    ],
)
def test_a_run_that_stops_halfway_keeps_what_it_reached_and_why(stopped: BaseException, status: str) -> None:
    def ask_model(phase: PhaseId, prompt: str, message: str) -> str:
        if phase == PhaseId("second"):
            raise stopped
        return "a1"

    kept = Kept()
    with pytest.raises(type(stopped)):  # raised again, once the record says so
        run(plan(RUN, [case("a", "case a")]), RUN_ID, lambda case: ask_model, kept)

    assert kept.record is not None and kept.record.execution.status == status
    assert kept.answers == {CaseRef.parse("a@1"): by_phase(first="a1")}


def test_each_run_gets_an_id_of_its_own() -> None:
    ids = {str(RunId.new()) for _ in range(100)}
    assert len(ids) == 100
    assert all(re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{6}", text) for text in ids)
    with pytest.raises(ValueError, match="is not a run id"):
        RunId("try1")  # a record's name, not a run's id
    RecordName(str(RunId.new()))  # a run id is a folder name: a record not named is kept under it
    with pytest.raises(ValueError, match="holds judgings"):
        RecordName("judgings")
