"""runner gateway <model>: a Claude model behind an OpenAI-compatible chat endpoint on this machine.

It serves one claude-code model config (artifacts/registry/models), so a run reaches Claude the way
it reaches any other served model: through an openai-chat model config whose `url` is the gateway's
and whose `model` is the served config's ref (artifacts/registry/models/haiku-5.5-gateway/1.yaml).
Each request is one isolated `claude -p` call (model.claude_code_call), made by the gateway's
process, not by the runner that sent the request. Requests are answered at the same time, each in
its own thread.

What it takes from the request: `model`, which must be the served config's ref; the system messages,
joined, as the prompt; one user message as the message; `max_tokens`, if given. It takes no earlier
turns. `temperature` and any other field are ignored: Claude Code has no such settings.

What it answers: the text with finish_reason `stop`, or no text with finish_reason `length` when
Claude Code stopped at `max_tokens` (Claude Code returns no partial answer); the token counts; and,
in `system_fingerprint`, the served config and the Claude Code version. A request it cannot read
gets HTTP 400. A failed or timed-out call gets HTTP 500 with the reason, never 502 to 504: the
runner takes those for a serverless endpoint waking up and sends the request again.

It listens on 127.0.0.1 only: it answers with the machine's Claude Code login, meant for its owner.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast

from artifacts import ModelRef

from runner.domain import ClaudeCodeConfig, ModelConfig
from runner.model import ModelFailed, claude_code_call

HOST = "127.0.0.1"


class GatewayFailed(Exception):
    """The gateway could not start: not a claude-code config, no `claude`, or the port is taken."""


class BadRequest(Exception):
    """A request the gateway cannot answer: HTTP 400 with this message."""


@dataclass(frozen=True)
class Request:
    """What the gateway takes from an OpenAI chat request."""

    prompt: str
    message: str
    max_tokens: int | None


def read_request(body: Any, served: ModelRef) -> Request:
    """The request, or BadRequest saying what is wrong with it."""
    if not isinstance(body, dict):
        raise BadRequest("the body is not a JSON object")
    fields = cast(dict[str, Any], body)
    if fields.get("model") != str(served):
        raise BadRequest(f"model {fields.get('model')!r}: this gateway serves {served}")
    messages: Any = fields.get("messages")
    if not isinstance(messages, list):
        raise BadRequest("messages: not a list")
    turns: list[tuple[str, str]] = []
    for m in cast(list[Any], messages):
        if not isinstance(m, dict):
            raise BadRequest("messages: each one must be an object with a role and a content")
        role, content = cast(dict[str, Any], m).get("role"), cast(dict[str, Any], m).get("content")
        if not isinstance(role, str) or not isinstance(content, str):
            raise BadRequest("messages: each one must have a string role and a string content")
        turns.append((role, content))
    system = [content for role, content in turns if role == "system"]
    rest = [(role, content) for role, content in turns if role != "system"]
    if len(rest) != 1 or rest[0][0] != "user":
        raise BadRequest("messages: system messages and exactly one user message; no earlier turns")
    max_tokens: Any = fields.get("max_tokens")
    if max_tokens is not None and (not isinstance(max_tokens, int) or max_tokens < 1):
        raise BadRequest(f"max_tokens {max_tokens!r}: not a whole number above 0")
    return Request("\n\n".join(system), rest[0][1], max_tokens)


def served(config: ModelConfig) -> ClaudeCodeConfig:
    """The config, if the gateway can serve it."""
    if not isinstance(config, ClaudeCodeConfig):
        raise GatewayFailed(f"{config.ref} is api {config.api}: the gateway serves claude-code only")
    return config


def claude_version(command: str) -> str:
    """What `claude --version` prints, e.g. "2.1.328 (Claude Code)"."""
    try:
        done = subprocess.run([command, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise GatewayFailed(f"cannot run {command} --version: {e}") from e
    if done.returncode:
        raise GatewayFailed(f"{command} --version exited {done.returncode}: {done.stderr[:500]}")
    return done.stdout.strip().splitlines()[0]


def server(config: ClaudeCodeConfig, port: int, host: str = HOST) -> ThreadingHTTPServer:
    """The gateway for `config`, listening but not yet serving. Port 0 takes any free port."""
    fingerprint = f"{config.ref}; claude {claude_version(config.command)}"

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path != "/v1/models":
                return self.send(404, error(f"no {self.path}: try /v1/models"))
            self.send(200, {"object": "list", "data": [{"id": str(config.ref), "object": "model"}]})

        def do_POST(self) -> None:
            if self.path != "/v1/chat/completions":
                return self.send(404, error(f"no {self.path}: try /v1/chat/completions"))
            started = time.monotonic()
            try:
                length = int(self.headers.get("Content-Length") or 0)
                request = read_request(json.loads(self.rfile.read(length)), config.ref)
            except (ValueError, BadRequest) as e:
                say(f"400: {e}")
                return self.send(400, error(str(e)))
            try:
                reply = claude_code_call(config, request.prompt, request.message, request.max_tokens, "request")
            except ModelFailed as e:
                say(f"500 after {time.monotonic() - started:.0f}s: {e}")
                return self.send(500, error(str(e)))
            finish = "length" if reply.cut_off else "stop"
            say(
                f"200 in {time.monotonic() - started:.0f}s: {reply.input_tokens:,} tokens in, "
                f"{reply.output_tokens:,} out, {finish}"
            )
            self.send(
                200,
                {
                    "id": f"chatcmpl-{uuid.uuid4().hex}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": str(config.ref),
                    "system_fingerprint": fingerprint,
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": reply.text},
                            "finish_reason": finish,
                        }
                    ],
                    "usage": {
                        "prompt_tokens": reply.input_tokens,
                        "completion_tokens": reply.output_tokens,
                        "total_tokens": reply.input_tokens + reply.output_tokens,
                    },
                },
            )

        def send(self, status: int, body: dict[str, Any]) -> None:
            data = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: Any) -> None:
            pass  # `say` reports each request in one line

    try:
        return ThreadingHTTPServer((host, port), Handler)
    except OSError as e:
        raise GatewayFailed(f"cannot listen on {host}:{port}: {e}") from e


def serve(config: ModelConfig, port: int) -> None:
    """Serve `config` until Ctrl-C."""
    claude = served(config)
    gateway = server(claude, port)
    host, bound = gateway.server_address[:2]
    say(f"gateway: {claude.ref} ({claude.model}) at http://{host!s}:{bound}/v1; Ctrl-C stops it")
    try:
        gateway.serve_forever()
    except KeyboardInterrupt:
        say("gateway: stopped")
    finally:
        gateway.server_close()


def error(message: str) -> dict[str, Any]:
    return {"error": {"message": message, "type": "gateway"}}


def say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)
