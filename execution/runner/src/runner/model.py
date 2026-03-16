"""The models, from their model configs (artifacts/registry/models/<name>/<version>.yaml). `ready`
makes the model a config describes, chosen by its `api`, so no code outside this module chooses one:

    openai-chat:  POST to an OpenAI-compatible chat endpoint (Ollama, vLLM, RunPod, LiteLLM),
                  woken once before the run
    claude-code:  one isolated, headless Claude Code call (`claude -p`) on this machine;
                  the gateway (execution/runner/src/runner/gateway.py) serves the same call over
                  HTTP
    scripted:     no call; each phase answers with a file written in advance, for that case

Reads no files of the repository. What a model needs from outside, a key or a scripted model's
answers, is handed in as a `Needs` (files.Environment is one).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from artifacts import CaseRef, ModelRef
from phased import PhaseId

from runner.domain import ChatConfig, ClaudeCodeConfig, ModelConfig, ScriptedConfig

AskModel = Callable[[PhaseId, str, str], str]
"""ask_model(phase_id, prompt, message) -> answer: what the engine calls once per phase."""
ModelFor = Callable[[CaseRef], AskModel]
"""model_for(case) -> the model that answers that case."""

THINKING = re.compile(r"<think>.*?</think>\s*", re.DOTALL)
WAKING_UP = {502, 503, 504}
"""What a serverless endpoint answers while a worker starts (RunPod: 502 after about 50 seconds)."""


class ModelFailed(Exception):
    """The model gave no usable answer."""


class ModelTimedOut(ModelFailed):
    """The model gave no answer within its config's timeout: a run it stops has timed out."""


class Needs(Protocol):
    """What a model is handed from outside, since this module reads no files."""

    def key(self, name: str) -> str:
        """The value of the variable `name`, which a model config names (`key_from_env`)."""
        ...

    def scripted_answers(self, model: ModelRef, case: CaseRef) -> dict[PhaseId, str]:
        """A scripted model's answers for one case: phase id -> answer."""
        ...


def ready(config: ModelConfig, needs: Needs, max_tokens: dict[PhaseId, int] | None = None) -> ModelFor:
    """The model the config describes, ready for a run: who answers each case, by its `api`. A
    scripted model answers each case with that case's answers. A live model is the same for every
    case; an openai-chat endpoint is woken here, once. `max_tokens`: phase id -> output limit."""
    match config:
        case ScriptedConfig():
            return lambda case: scripted(needs.scripted_answers(config.ref, case))
        case ChatConfig():
            key = needs.key(config.key_from_env) if config.key_from_env else None
            try:
                wake(config, key)
            except ModelFailed as e:
                raise ModelFailed(f"{config.ref} did not wake up: {e}") from e
            live = chat_model(config, key, max_tokens)
        case ClaudeCodeConfig():
            live = claude_code_model(config, max_tokens)
    return lambda case: live


def scripted(answers: dict[PhaseId, str]) -> AskModel:
    """A model that answers each phase with its answer written in advance (phase id -> answer)."""

    def ask(phase: PhaseId, prompt: str, message: str) -> str:
        if phase not in answers:
            raise ModelFailed(f"{phase}: no scripted answer")
        return answers[phase]

    return ask


def wake(config: ChatConfig, key: str | None) -> None:
    """Ask for one token and wait until it comes back, so the run's first phase doesn't meet a
    cold start. While a serverless endpoint starts a worker, it answers 502 to 504, and _post
    tries again until the config's timeout."""
    body = {
        "model": config.model,
        "messages": [{"role": "user", "content": "Reply with: ok"}],
        "max_tokens": 1,
        **config.extra,
    }
    _post(_chat_url(config), body, _headers(key), config.timeout_seconds)


def _chat_url(config: ChatConfig) -> str:
    return config.url.rstrip("/") + "/chat/completions"


def _headers(key: str | None) -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return headers


def chat_model(config: ChatConfig, key: str | None, max_tokens: dict[PhaseId, int] | None = None) -> AskModel:
    """What the engine calls: the prompt goes as the system message, the message as the user's."""
    url = _chat_url(config)
    headers = _headers(key)
    timeout = config.timeout_seconds
    limits = max_tokens or {}

    def ask(phase: PhaseId, prompt: str, message: str) -> str:
        body = {
            "model": config.model,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": message},
            ],
            "temperature": config.temperature,
            **config.extra,
        }
        if phase in limits:  # the system's max_output_tokens for this phase
            body["max_tokens"] = limits[phase]
        reply = _post(url, body, headers, timeout)
        choice = reply["choices"][0]
        answer = THINKING.sub("", choice["message"].get("content") or "").strip()
        if not answer:
            raise ModelFailed(f"{phase}: empty answer (finish_reason {choice.get('finish_reason')})")
        return answer

    return ask


def _post(url: str, body: dict[str, Any], headers: dict[str, str], timeout: float) -> Any:
    """POST as JSON. While the endpoint is waking up, try again until `timeout` has passed. Raises
    ModelTimedOut if no answer comes within `timeout`."""
    data = json.dumps(body).encode("utf-8")
    deadline = time.monotonic() + timeout
    while True:
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code not in WAKING_UP or time.monotonic() > deadline:
                detail = e.read().decode("utf-8", "replace")[:500]
                failed = ModelTimedOut if e.code in WAKING_UP else ModelFailed
                raise failed(f"HTTP {e.code} from {url}: {detail}") from e
            time.sleep(10)
        except TimeoutError as e:  # connected, but no answer in time
            raise ModelTimedOut(f"no answer from {url} within {timeout:g}s") from e
        except urllib.error.URLError as e:  # nothing listens, e.g. a Pod's tunnel is closed
            if isinstance(e.reason, TimeoutError):
                raise ModelTimedOut(f"no answer from {url} within {timeout:g}s") from e
            raise ModelFailed(f"cannot reach {url}: {e.reason}") from e


@dataclass(frozen=True)
class ClaudeReply:
    """What one `claude -p` call answered."""

    text: str
    """The answer, stripped; empty when `cut_off`."""
    cut_off: bool
    """The answer passed the output limit. Claude Code then either returns an error and no text,
    or resumes in a second turn and returns only what it wrote after the cut. Either way, there's
    no whole answer to keep."""
    input_tokens: int
    """The whole prompt, Claude Code's own part and cached tokens included."""
    output_tokens: int


CUT_OFF = "API Error: Claude's response exceeded the"
"""How Claude Code's result starts when the answer passed CLAUDE_CODE_MAX_OUTPUT_TOKENS."""


def claude_code_model(config: ClaudeCodeConfig, max_tokens: dict[PhaseId, int] | None = None) -> AskModel:
    """Each phase is one headless Claude Code call (`claude_code_call`)."""
    limits = max_tokens or {}

    def ask(phase: PhaseId, prompt: str, message: str) -> str:
        reply = claude_code_call(config, prompt, message, limits.get(phase), str(phase))
        if reply.cut_off:
            limit = limits.get(phase, "Claude Code's own limit of")
            raise ModelFailed(
                f"{phase}: claude failed: cut off at {limit} output tokens ({reply.output_tokens:,} written, "
                "thinking included)"
            )
        return reply.text

    return ask


def claude_code_call(
    config: ClaudeCodeConfig, prompt: str, message: str, max_output: int | None, label: str
) -> ClaudeReply:
    """One headless Claude Code call, as isolated as the CLI allows. `prompt` replaces Claude Code's
    system prompt, and `message` goes on stdin. There are no tools; no CLAUDE.md, memory, skills,
    plugins, hooks or MCP servers (--safe-mode); and no saved session. The call runs in an empty
    folder. It uses the machine's Claude Code login; there's no key. `label` names the call in its
    error messages: a phase, or a gateway's request.

    Claude Code still adds a little of its own: the working folder's path and a note with the
    account's email. It has no temperature setting. `thinking: disabled` sets MAX_THINKING_TOKENS=0
    (Claude Code's documented switch), which Haiku 4.5 obeys and Haiku 5.5 ignores.
    """
    timeout = config.timeout_seconds
    command = [
        config.command,
        "-p",
        "--model",
        config.model,
        "--system-prompt",
        prompt,
        "--tools",
        "",
        "--safe-mode",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format",
        "json",
    ]
    if config.effort is not None:
        command += ["--effort", config.effort]
    env = dict(os.environ)
    if max_output is not None:  # the system's max_output_tokens for this phase
        env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(max_output)
    if config.thinking == "disabled":
        env["MAX_THINKING_TOKENS"] = "0"
    with tempfile.TemporaryDirectory(prefix="phased-claude-") as folder:
        try:
            done = subprocess.run(
                command,
                input=message,
                capture_output=True,
                text=True,
                cwd=folder,
                env=env,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as e:
            raise ModelTimedOut(f"{label}: claude gave no answer within {timeout:g}s") from e
    try:
        reply = json.loads(done.stdout)
    except ValueError:
        raise ModelFailed(f"{label}: claude exited {done.returncode}: {done.stderr[:500]}") from None
    answer = (reply.get("result") or "").strip()
    usage: dict[str, Any] = reply.get("usage") or {}
    input_tokens = sum(
        int(usage.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    output_tokens = int(usage.get("output_tokens") or 0)
    if reply.get("is_error") and answer.startswith(CUT_OFF):
        return ClaudeReply("", True, input_tokens, output_tokens)
    if int(reply.get("num_turns") or 1) > 1:
        # One message and no tools make one turn. A second turn means Claude Code resumed by itself
        # after the output limit ("Output token limit hit. Resume directly"). `result` then holds
        # only what came after the cut, and the two parts don't join reliably: the model may repeat
        # or skip a token at the seam. Thinking counts toward the limit, so a long think can leave
        # too little room for the answer.
        return ClaudeReply("", True, input_tokens, output_tokens)
    if done.returncode or reply.get("is_error") or not answer:
        raise ModelFailed(f"{label}: claude failed: {answer[:500] or done.stderr[:500]}")
    return ClaudeReply(answer, False, input_tokens, output_tokens)
