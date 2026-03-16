"""The models: `ready` chooses one by its config. openai-chat is tested against a fake chat server
on localhost, and claude-code against a fake `claude` command."""

from __future__ import annotations

import json
import socket
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest
from artifacts import CaseRef, ModelRef, Name, Version
from phased import PhaseId

from runner.domain import ChatConfig, ClaudeCodeConfig, ScriptedConfig
from runner.model import (
    ModelFailed,
    ModelTimedOut,
    chat_model,
    claude_code_model,
    ready,
    wake,
)

STREAMS, UNDERSTANDING = PhaseId("streams"), PhaseId("understanding")
received: list[dict[str, Any]] = []
replies: list[tuple[int, dict[str, Any]]] = []


class FakeChat(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        received.append({"path": self.path, "auth": self.headers.get("Authorization"), **body})
        status, reply = replies.pop(0)
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None:
        pass


@pytest.fixture
def url() -> Iterator[str]:
    received.clear()
    replies.clear()
    server = HTTPServer(("127.0.0.1", 0), FakeChat)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/v1"
    server.shutdown()


def answer(content: str, finish_reason: str = "stop") -> dict[str, Any]:
    return {"choices": [{"message": {"content": content}, "finish_reason": finish_reason}]}


def config(url: str) -> ChatConfig:
    return ChatConfig(
        kind="model",
        id=Name("fake"),
        version=Version("1"),
        api="openai-chat",
        url=url,
        model="qwen-test",
        temperature=0,
        extra={"chat_template_kwargs": {"enable_thinking": False}},
        timeout_seconds=5,
    )


def claude(command: str, effort: str | None = None) -> ClaudeCodeConfig:
    data = {"kind": "model", "id": "h", "version": "1", "api": "claude-code", "command": command}
    return ClaudeCodeConfig.model_validate({**data, "model": "claude-haiku-5-5", "effort": effort})


class Needs:
    """What a model is handed from outside, as files.Environment hands it in."""

    def __init__(self) -> None:
        self.keys: list[str] = []

    def key(self, name: str) -> str:
        self.keys.append(name)
        return "k1"

    def scripted_answers(self, model: ModelRef, case: CaseRef) -> dict[PhaseId, str]:
        return {STREAMS: f"{model} for {case}"}


def test_ready_chooses_the_model_by_its_config(url: str) -> None:
    needs = Needs()
    scripted = ScriptedConfig(kind="model", id=Name("scripted"), version=Version("2"), api="scripted")
    model_for = ready(scripted, needs)
    assert model_for(CaseRef.parse("a@1"))(STREAMS, "", "") == "scripted@2 for a@1"
    assert model_for(CaseRef.parse("b@1"))(STREAMS, "", "") == "scripted@2 for b@1"

    replies.extend([(200, answer("o")), (200, answer("s"))])
    live = config(url).model_copy(update={"key_from_env": "FAKE_KEY"})
    model_for = ready(live, needs, {STREAMS: 100})
    assert needs.keys == ["FAKE_KEY"]
    assert [r["max_tokens"] for r in received] == [1]  # woken once, before any case
    assert model_for(CaseRef.parse("a@1")) is model_for(CaseRef.parse("b@1"))  # the same for every case
    assert model_for(CaseRef.parse("a@1"))(STREAMS, "p", "m") == "s"
    assert (received[1]["auth"], received[1]["max_tokens"]) == ("Bearer k1", 100)


def test_a_model_that_does_not_wake_says_which() -> None:
    closed = config("http://127.0.0.1:9/v1")  # port 9 (discard): nothing listens
    with pytest.raises(ModelFailed, match="fake@1 did not wake up: cannot reach"):
        ready(closed, Needs())


def test_sends_the_prompt_and_message_with_the_settings_and_key(url: str) -> None:
    replies.append((200, answer("<think>hmm</think>\n- S1: supplier invoices")))

    got = chat_model(config(url), "k1")(STREAMS, "the prompt", "the message")

    assert got == "- S1: supplier invoices"
    assert received == [
        {
            "path": "/v1/chat/completions",
            "auth": "Bearer k1",
            "model": "qwen-test",
            "messages": [
                {"role": "system", "content": "the prompt"},
                {"role": "user", "content": "the message"},
            ],
            "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
        }
    ]


def test_sends_the_phases_output_limit(url: str) -> None:
    replies.extend([(200, answer("a")), (200, answer("b"))])
    ask = chat_model(config(url), None, {STREAMS: 6000})
    ask(STREAMS, "", "")
    ask(UNDERSTANDING, "", "")
    assert received[0]["max_tokens"] == 6000
    assert "max_tokens" not in received[1]


def test_wake_asks_for_one_token(url: str) -> None:
    replies.append((200, answer("o")))
    wake(config(url), "k1")
    assert (received[0]["max_tokens"], received[0]["auth"]) == (1, "Bearer k1")


def test_no_key_sends_no_authorization(url: str) -> None:
    replies.append((200, answer("ok")))
    chat_model(config(url), None)(PhaseId("p"), "", "")
    assert received[0]["auth"] is None


def test_an_empty_answer_fails(url: str) -> None:
    replies.append((200, answer("<think>only thinking</think>", "length")))
    with pytest.raises(ModelFailed, match="empty answer.*length"):
        chat_model(config(url), None)(STREAMS, "", "")


def test_nothing_listening_fails_at_once() -> None:
    closed = config("http://127.0.0.1:9/v1")  # port 9 (discard): nothing listens
    with pytest.raises(ModelFailed, match="cannot reach"):
        wake(closed, None)


def test_no_answer_within_the_timeout_times_out() -> None:
    with socket.socket() as listening:  # takes the connection and never answers
        listening.bind(("127.0.0.1", 0))
        listening.listen()
        silent = config(f"http://127.0.0.1:{listening.getsockname()[1]}/v1")
        silent = silent.model_copy(update={"timeout_seconds": 0.2})
        with pytest.raises(ModelTimedOut, match="no answer from .* within 0.2s"):
            chat_model(silent, None)(STREAMS, "", "")


def test_an_error_fails_with_the_endpoints_reply(url: str) -> None:
    replies.append((401, {"error": "bad key"}))
    with pytest.raises(ModelFailed, match="HTTP 401.*bad key"):
        chat_model(config(url), "wrong")(STREAMS, "", "")


FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys
record = {
    "args": sys.argv[1:],
    "stdin": sys.stdin.read(),
    "max_output": os.environ.get("CLAUDE_CODE_MAX_OUTPUT_TOKENS"),
    "cwd_files": os.listdir("."),
    "max_thinking": os.environ.get("MAX_THINKING_TOKENS"),
}
json.dump(record, open(os.environ["FAKE_CLAUDE_RECORD"], "w"))
print(json.dumps({"is_error": False, "result": " - S1: supplier invoices "}))
"""


def test_claude_code_runs_one_isolated_call_per_phase(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "claude"
    fake.write_text(FAKE_CLAUDE)
    fake.chmod(0o755)
    monkeypatch.setenv("FAKE_CLAUDE_RECORD", str(tmp_path / "record.json"))
    monkeypatch.delenv("MAX_THINKING_TOKENS", raising=False)
    model_for = ready(claude(str(fake), "low"), Needs(), {STREAMS: 6000})
    got = model_for(CaseRef.parse("a@1"))(STREAMS, "the prompt", "the message")

    assert got == "- S1: supplier invoices"
    record = json.loads((tmp_path / "record.json").read_text())
    args = record["args"]
    assert args[args.index("--model") + 1] == "claude-haiku-5-5"
    assert args[args.index("--system-prompt") + 1] == "the prompt"
    assert args[args.index("--tools") + 1] == ""
    assert args[args.index("--effort") + 1] == "low"
    assert {"-p", "--safe-mode", "--strict-mcp-config", "--no-session-persistence"} <= set(args)
    assert record["stdin"] == "the message"
    assert record["max_output"] == "6000"
    assert record["cwd_files"] == []
    assert record["max_thinking"] is None


def test_claude_code_turns_thinking_off_when_the_config_says(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "claude"
    fake.write_text(FAKE_CLAUDE)
    fake.chmod(0o755)
    monkeypatch.setenv("FAKE_CLAUDE_RECORD", str(tmp_path / "record.json"))
    monkeypatch.delenv("MAX_THINKING_TOKENS", raising=False)
    off = claude(str(fake)).model_copy(update={"thinking": "disabled"})
    claude_code_model(off)(STREAMS, "p", "m")
    assert json.loads((tmp_path / "record.json").read_text())["max_thinking"] == "0"


def test_claude_code_fails_on_an_error_reply(tmp_path: Path) -> None:
    fake = tmp_path / "claude"
    reply = {"is_error": True, "result": "API Error: output token maximum"}
    fake.write_text(f"#!/bin/sh\necho '{json.dumps(reply)}'\n")
    fake.chmod(0o755)
    with pytest.raises(ModelFailed, match="streams: claude failed: API Error"):
        claude_code_model(claude(str(fake)))(STREAMS, "", "")


def test_claude_code_fails_when_it_resumed_after_the_output_limit(tmp_path: Path) -> None:
    fake = tmp_path / "claude"
    # What Claude Code 2.1 returns when the answer passed the limit and it carried on in a second
    # turn: no error, and only the end of the answer.
    reply = {"is_error": False, "result": '"Jan"]}]}', "num_turns": 2, "usage": {"output_tokens": 18685}}
    fake.write_text(f"#!/bin/sh\necho '{json.dumps(reply)}'\n")
    fake.chmod(0o755)
    with pytest.raises(ModelFailed, match="streams: claude failed: cut off at 16000 output tokens \\(18,685 written"):
        claude_code_model(claude(str(fake)), {STREAMS: 16000})(STREAMS, "", "")


def test_claude_code_times_out(tmp_path: Path) -> None:
    fake = tmp_path / "claude"
    fake.write_text("#!/bin/sh\nsleep 5\n")
    fake.chmod(0o755)
    slow = claude(str(fake)).model_copy(update={"timeout_seconds": 0.2})
    with pytest.raises(ModelTimedOut, match="streams: claude gave no answer within 0.2s"):
        claude_code_model(slow)(STREAMS, "", "")
