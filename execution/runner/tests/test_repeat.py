"""One run manifest prepared once and run several times: the model is made ready once, and each run
has its own id and its own complete record. Records go to a temporary folder."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from artifacts import Invalid, ModelRef, RunManifestRef
from phased import PhaseId

from runner.domain import ModelConfig
from runner.experiment import prepare, run_once
from runner.files import LOCAL_FILE, Environment, local
from runner.model import ModelFor, Needs, ready

SCRIPTED = RunManifestRef.parse("ap-streams-scripted@4")


def env_writing_to(tmp_path: Path, name: str = "local") -> Environment:
    data = yaml.safe_load(LOCAL_FILE.read_text(encoding="utf-8"))
    data["runs"] = str(tmp_path / "runs")
    data["name"] = name
    file = tmp_path / f"{name}.yaml"
    file.write_text(yaml.safe_dump(data), encoding="utf-8")
    return Environment(file)


def test_a_prepared_run_manifest_runs_several_times(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    made_ready: list[ModelRef] = []

    def counted(config: ModelConfig, needs: Needs, max_tokens: dict[PhaseId, int] | None = None) -> ModelFor:
        made_ready.append(config.ref)
        return ready(config, needs, max_tokens)

    monkeypatch.setattr("runner.experiment.ready", counted)
    env = env_writing_to(tmp_path)
    prepared = prepare(env, local().run_manifest(SCRIPTED))
    runs = [run_once(prepared, env.records) for _ in range(3)]

    assert made_ready == [ModelRef.parse("scripted@8")]
    assert len(set(runs)) == 3
    for run_id in runs:
        assert env.records.get(run_id).execution.status == "completed"
        assert env.capture(run_id).complete


def test_a_run_manifest_is_prepared_only_in_the_environment_it_names(tmp_path: Path) -> None:
    with pytest.raises(Invalid, match="names environment local, not elsewhere"):
        prepare(env_writing_to(tmp_path, "elsewhere"), local().run_manifest(SCRIPTED))
