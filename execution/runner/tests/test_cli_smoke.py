"""The command line is read once into a typed command. A wrong argument ends with USAGE, and a
failing command ends with FAILED and its message."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from artifacts import ModelRef, RunManifestRef

from runner.cli import (
    ExitCode,
    HelpCommand,
    PodControl,
    PodLogs,
    PodServe,
    RunCommand,
    main,
    parse,
)
from runner.domain import RecordName
from runner.files import LOCAL_FILE, Environment


def test_cli_smoke(capsys: pytest.CaptureFixture[str]) -> None:
    code = main([])
    assert code == ExitCode.OK
    out = capsys.readouterr().out
    assert "runner" in out


def test_cli_version(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["--version"])
    assert code == ExitCode.OK
    out = capsys.readouterr().out.strip()
    assert out


def test_the_command_line_is_read_into_typed_commands() -> None:
    assert parse(["run", "ap-streams-27b-runpod@2", "--into", "try-1"]) == RunCommand(
        RunManifestRef.parse("ap-streams-27b-runpod@2"), RecordName("try-1")
    )
    assert parse(["run", "ap-streams-27b-runpod@2"]) == RunCommand(
        RunManifestRef.parse("ap-streams-27b-runpod@2"), None
    )
    assert parse(["pod", "up", "qwen3.8-27b-pod@1"]) == PodServe("up", ModelRef.parse("qwen3.8-27b-pod@1"))
    assert parse(["pod", "logs", "-n", "5"]) == PodLogs(5)
    assert parse(["pod", "down"]) == PodControl("down")
    assert parse([]) == HelpCommand()


@pytest.mark.parametrize(
    ("argv", "says"),
    [
        (["run", "ap-streams-27b-runpod"], "is not name@version"),
        (["run", "ap-streams-27b-runpod@2", "--into", "../elsewhere"], "is not a record name"),
        (["run", "ap-streams-27b-runpod@2", "--into", "a/b"], "is not a record name"),
        (["pod", "up", "qwen"], "is not name@version"),
    ],
)
def test_a_wrong_argument_ends_with_usage(argv: list[str], says: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as e:
        parse(argv)
    assert e.value.code == ExitCode.USAGE
    assert says in capsys.readouterr().err


def test_a_failing_command_ends_with_failed_and_says_why(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken/1.yaml").write_text(
        "kind: run\nid: broken\nversion: '1'\nenvironment: local\n"
        "system: je-streams@2.0\nmodel: scripted\ntestset: ap-streams@1.0\n",
        encoding="utf-8",
    )
    data = yaml.safe_load(LOCAL_FILE.read_text(encoding="utf-8"))
    data["manifests"]["run_manifests"] = str(tmp_path)
    (tmp_path / "local.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    monkeypatch.setattr("runner.cli.local", lambda: Environment(tmp_path / "local.yaml"))
    assert main(["run", "broken@1"]) == ExitCode.FAILED
    assert "'scripted' is not name@version" in capsys.readouterr().err
