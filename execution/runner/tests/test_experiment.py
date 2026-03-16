"""An experiment runs every arm `repeat` times, the arms taking turns, each run with its own record
in runs/<experiment>@<version>/<arm>/<number>/. Its arms are checked before any is planned. Records
go to a temporary folder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from artifacts import ExperimentRef, Invalid, ModelRef, Name, RunManifestRef, read
from phased import PhaseId
from test_repeat import env_writing_to

from runner.cli import ExperimentCommand, parse
from runner.domain import Experiment, ModelConfig
from runner.experiment import check_arms, run_experiment
from runner.files import RecordTaken, local
from runner.model import ModelFor, Needs, ready

# Two scripted run manifests that differ in their system only: je-understanding@2.0 and 2.1.
BASELINE = RunManifestRef.parse("ap-understanding-scripted@4")
CANDIDATE = RunManifestRef.parse("ap-understanding-scripted@5")


def experiment(arms: dict[str, str], repeat: int = 2) -> Experiment:
    data: dict[str, Any] = {
        "kind": "experiment",
        "id": "understanding-2.1-vs-2.0",
        "version": "1",
        "question": "Does je-understanding@2.1 differ from 2.0?",
        "arms": arms,
        "repeat": repeat,
    }
    return read(Experiment, data, "a test experiment")


def test_every_arm_runs_repeat_times_taking_turns(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    made_ready: list[ModelRef] = []

    def counted(config: ModelConfig, needs: Needs, max_tokens: dict[PhaseId, int] | None = None) -> ModelFor:
        made_ready.append(config.ref)
        return ready(config, needs, max_tokens)

    monkeypatch.setattr("runner.experiment.ready", counted)
    exp = experiment({"baseline": str(BASELINE), "candidate": str(CANDIDATE)})
    arms = {arm: local().run_manifest(ref) for arm, ref in exp.arms.items()}
    env = env_writing_to(tmp_path)
    records = env.records.experiment(exp.ref)
    runs = run_experiment(env, exp, arms, records)

    assert len(made_ready) == 2  # each arm's model once
    assert records.folder == tmp_path / "runs" / "understanding-2.1-vs-2.0@1"
    said = [records.get(run_id) for run_id in runs]
    repeats = [r.repeat for r in said if r.repeat]
    turns = [("baseline", 1), ("candidate", 1), ("baseline", 2), ("candidate", 2)]
    assert [(str(r.arm), r.number) for r in repeats] == turns
    assert {r.experiment for r in repeats} == {exp.ref}
    assert [r.manifest for r in said] == [BASELINE, CANDIDATE, BASELINE, CANDIDATE]
    assert {r.execution.status for r in said} == {"completed"}
    # Each record is at <arm>/<number>/, and it is found by its run's id from runs/ too.
    kept = sorted(str(p.parent.relative_to(records.folder)) for p in records.folder.rglob("run.yaml"))
    assert kept == ["baseline/1", "baseline/2", "candidate/1", "candidate/2"]
    assert env.records.get(runs[0]) == said[0]
    with pytest.raises(RecordTaken, match="give the experiment a new version"):
        env.records.experiment(exp.ref)


def test_an_experiment_may_have_one_arm_of_any_name_but_judgings_and_analyses() -> None:
    exp = experiment({"planted": str(CANDIDATE)})
    check_arms(exp, {Name("planted"): local().run_manifest(CANDIDATE)})
    with pytest.raises(Invalid, match="at least 1 item"):
        experiment({})
    with pytest.raises(Invalid, match="an arm is named judgings"):
        check_arms(exp, {Name("judgings"): local().run_manifest(CANDIDATE)})
    with pytest.raises(Invalid, match="an arm is named analyses"):
        check_arms(exp, {Name("analyses"): local().run_manifest(CANDIDATE)})


def test_the_arms_differ_in_one_slot() -> None:
    first = local().run_manifest(BASELINE)
    second = local().run_manifest(CANDIDATE)  # its system
    other_model = first.model_copy(update={"model": ModelRef.parse("scripted@11")})
    elsewhere = second.model_copy(update={"environment": Name("elsewhere")})
    exp = experiment({"first": str(BASELINE)})
    cases = [
        ({"second": second, "same": first}, "arms first and same run the same system, model and testset"),
        ({"second": second.model_copy(update={"model": ModelRef.parse("scripted@11")})}, "differ in system, model;"),
        ({"second": second, "other": other_model}, "differ in system, model;"),
        ({"second": elsewhere}, "different environments: local in first; elsewhere in second"),
    ]
    for others, problem in cases:
        with pytest.raises(Invalid, match=problem):
            check_arms(exp, {Name("first"): first, **{Name(k): v for k, v in others.items()}})
    check_arms(exp, {Name("first"): first, Name("second"): second})
    check_arms(exp, {Name("first"): first, Name("other"): other_model})


def test_the_command_line_reads_an_experiment() -> None:
    assert parse(["experiment", "understanding-2.1-vs-2.0@1"]) == ExperimentCommand(
        ExperimentRef.parse("understanding-2.1-vs-2.0@1")
    )
