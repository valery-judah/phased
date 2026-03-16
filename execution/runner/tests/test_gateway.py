"""The gateway, reached the way a run reaches it: the runner's openai-chat model against a gateway
on localhost that serves a claude-code config through a fake `claude` command."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from artifacts import Name, Version
from phased import PhaseId

from runner import gateway
from runner.domain import ChatConfig, ClaudeCodeConfig
from runner.model import ModelFailed, chat_model, wake

STREAMS = PhaseId("streams")

FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys
if sys.argv[1:] == ["--version"]:
    print("9.9.9 (Claude Code)")
    sys.exit(0)
record = {"args": sys.argv[1:], "stdin": sys.stdin.read(),
          "max_output": os.environ.get("CLAUDE_CODE_MAX_OUTPUT_TOKENS")}
json.dump(record, open(os.environ["FAKE_CLAUDE_RECORD"], "w"))
usage = {"input_tokens": 2, "cache_creation_input_tokens": 100, "output_tokens": 7}
if record["max_output"] == "1":
    result = "API Error: Claude's response exceeded the 1 output token maximum."
    print(json.dumps({"is_error": True, "result": result, "usage": usage}))
else:
    print(json.dumps({"is_error": False, "result": " the answer ", "usage": usage}))
"""


@pytest.fixture
def served(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[ChatConfig, Path]]:
    """A gateway on a free port, and an openai-chat config that reaches it."""
    fake = tmp_path / "claude"
    fake.write_text(FAKE_CLAUDE)
    fake.chmod(0o755)
    record = tmp_path / "record.json"
    monkeypatch.setenv("FAKE_CLAUDE_RECORD", str(record))
    claude = ClaudeCodeConfig.model_validate(
        {"kind": "model", "id": "h", "version": "1", "api": "claude-code"}
        | {"command": str(fake), "model": "claude-haiku-5-5"}
    )
    server = gateway.server(claude, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    chat = ChatConfig(
        kind="model",
        id=Name("hg"),
        version=Version("1"),
        api="openai-chat",
        url=f"http://127.0.0.1:{server.server_address[1]}/v1",
        model="h@1",
        timeout_seconds=5,
    )
    yield chat, record
    server.shutdown()
    server.server_close()


def test_a_phase_goes_through_the_gateway_as_one_claude_call(
    served: tuple[ChatConfig, Path],
) -> None:
    chat, record = served
    assert chat_model(chat, None, {STREAMS: 6000})(STREAMS, "the prompt", "the message") == ("the answer")
    sent = json.loads(record.read_text())
    args = sent["args"]
    assert args[args.index("--system-prompt") + 1] == "the prompt"
    assert {"-p", "--safe-mode", "--no-session-persistence"} <= set(args)
    assert sent["stdin"] == "the message"
    assert sent["max_output"] == "6000"


def test_waking_it_succeeds_though_claude_is_cut_off_at_one_token(
    served: tuple[ChatConfig, Path],
) -> None:
    chat, _ = served
    wake(chat, None)  # max_tokens 1: Claude Code fails the call; the gateway answers `length`


def test_an_answer_cut_off_at_its_limit_fails_the_phase(served: tuple[ChatConfig, Path]) -> None:
    chat, _ = served
    with pytest.raises(ModelFailed, match="empty answer \\(finish_reason length\\)"):
        chat_model(chat, None, {STREAMS: 1})(STREAMS, "p", "m")


def test_it_refuses_a_request_for_another_config(served: tuple[ChatConfig, Path]) -> None:
    chat, _ = served
    other = chat.model_copy(update={"model": "haiku-4.5-claude-code@1"})
    with pytest.raises(ModelFailed, match="HTTP 400.*this gateway serves h@1"):
        chat_model(other, None)(STREAMS, "p", "m")


def test_it_serves_only_claude_code_configs(served: tuple[ChatConfig, Path]) -> None:
    chat, _ = served
    with pytest.raises(gateway.GatewayFailed, match="serves claude-code only"):
        gateway.served(chat)
