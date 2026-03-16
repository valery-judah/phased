"""Pod mode: a RunPod Pod serves a model config's model with vLLM, and the runner reaches it
through an SSH tunnel on this machine, so the model config's url is a local port.

    runner pod plan <model>   what `up` would rent and run, with today's prices; changes nothing
    runner pod up <model>     create the Pod (or start the stopped one, or reuse the running one),
                              start vLLM with the model config's `serve` settings, open the tunnel
    runner pod status         the Pod, its price, what vLLM runs, whether the tunnel is open
    runner pod logs           the end of vLLM's log on the Pod
    runner pod stop           close the tunnel and stop the Pod: no GPU billing, the disk is wiped
    runner pod down           close the tunnel and delete the Pod

The machine (the GPUs to try, the image, the disk, and when a forgotten Pod stops itself) is set in
execution/infra/runpod/pod.yaml. runpodctl makes the RunPod calls with the account key; ssh does the
rest.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlparse

import yaml
from artifacts import read

from runner.domain import ChatConfig, ModelConfig, PodMachine, Serve
from runner.files import REPO, local

VLLM_PORT = 8000
"""vLLM's port on the Pod's loopback; nothing on the Pod is open to the internet but SSH."""


class PodFailed(Exception):
    """RunPod or the Pod did not do what was asked."""


def machine() -> PodMachine:
    """The machine to rent: the environment's `machines.pod`, read as a PodMachine. A mistake in the
    file fails here (artifacts.Invalid), before RunPod is called."""
    path = local().machines["pod"]
    return read(PodMachine, yaml.safe_load(path.read_text(encoding="utf-8")), f"Pod machine {path.relative_to(REPO)}")


def tunnel() -> Path:
    """The tunnel's ssh control socket, in the environment's `state`: `ssh -S` checks and closes
    the tunnel through it."""
    return local().state / "pod-tunnel.sock"


def served(model: ModelConfig) -> tuple[ChatConfig, Serve, int]:
    """The model config, its `serve` settings and its url's local port (where the tunnel ends), if
    a Pod can serve it: an openai-chat model config with `serve`, a local url."""
    if isinstance(model, ChatConfig) and model.serve is not None:
        url = urlparse(model.url)
        if url.hostname in ("127.0.0.1", "localhost") and url.port:
            return model, model.serve, url.port
    raise PodFailed(f"{model.ref}: vLLM serves an openai-chat model config with `serve` and a local url")


def vllm_args(model: ChatConfig, serve: Serve) -> list[str]:
    """`vllm serve` arguments: the model config's model and its `serve` settings."""
    args = [
        model.model,
        "--host",
        "127.0.0.1",
        "--port",
        str(VLLM_PORT),
        "--max-model-len",
        str(serve.max_model_len),
        "--gpu-memory-utilization",
        str(serve.gpu_memory_utilization),
    ]
    if serve.enforce_eager:
        args.append("--enforce-eager")
    if serve.reasoning_parser is not None:
        args += ["--reasoning-parser", serve.reasoning_parser]
    return args


class RunPod:
    """runpodctl, with the account key in its environment only."""

    def __init__(self, key: str) -> None:
        self.env = {**os.environ, "RUNPOD_API_KEY": key}

    def __call__(self, *args: str) -> Any:
        done = subprocess.run(["runpodctl", *args, "-o", "json"], capture_output=True, text=True, env=self.env)
        reply: Any
        try:
            reply = json.loads(done.stdout)
        except ValueError:
            reply = done.stdout  # some commands, such as delete, may answer in words
        if done.returncode or (isinstance(reply, dict) and "error" in reply):
            said = (done.stdout + done.stderr).strip()[:500]
            raise PodFailed(f"runpodctl {' '.join(args[:2])}: {said}")
        return cast(Any, reply)


def find(runpod: RunPod, name: str) -> dict[str, Any] | None:
    reply: Any = runpod("pod", "list", "--all", "--name", name)
    pods = cast(list[dict[str, Any]], reply if isinstance(reply, list) else reply["pods"])
    return next((pod for pod in pods if pod.get("name") == name), None)


def plan(runpod: RunPod, m: PodMachine, model: ModelConfig) -> None:
    """Print what `up` would rent and run, with today's prices and stock. Changes nothing."""
    chat, serve, _ = served(model)
    gpus = {gpu["gpuId"]: gpu for gpu in runpod("gpu", "list", "--include-unavailable")}
    price = "securePricePerHr" if m.cloud == "SECURE" else "communityPricePerHr"
    print(f"Pod {m.name}: {m.cloud} cloud, {m.image}, {m.container_disk_gb} GB disk")
    print("GPUs, tried in this order:")
    for gpu_id in m.gpus:
        gpu = gpus.get(gpu_id, {})
        print(f"  {gpu_id}: ${gpu.get(price)}/h, stock {gpu.get('stockStatus') or 'none'}")
    print(f"vLLM {serve.vllm}: vllm serve {shlex.join(vllm_args(chat, serve))}")
    print(f"tunnel: {chat.url} -> the Pod's 127.0.0.1:{VLLM_PORT}")
    print(f"the Pod stops itself {m.stop_after_hours:g} hours after each `up`, if not stopped before")


def up(runpod: RunPod, m: PodMachine, model: ModelConfig) -> None:
    """Have a Pod serve `model` and open the tunnel to it."""
    started = time.monotonic()
    chat, serve, port = served(model)
    pod = find(runpod, m.name)
    if pod is None:
        pod = create(runpod, m)
    elif pod.get("desiredStatus") != "RUNNING":
        say(f"starting stopped Pod {pod['id']} ...")
        runpod("pod", "start", pod["id"])  # fails if its machine has no GPU free: `down`, then `up`
        (local().state / f"{pod['id']}.known_hosts").unlink(missing_ok=True)  # a new container, new keys
    else:
        say(f"Pod {pod['id']} is running; reusing it")
    ssh = ssh_command(m, pod["id"], *wait_for_ssh(runpod, pod["id"]))
    wait_for_sshd(ssh)
    say(f"SSH is up after {time.monotonic() - started:.0f}s; starting vLLM ...")
    minutes = round(m.stop_after_hours * 60)  # serve.sh's backstop, renewed by each `up`
    remote = f"STOP_AFTER_MINUTES={minutes} " + shlex.join(["bash", "-s", "--", serve.vllm, *vllm_args(chat, serve)])
    with local().machines["serve"].open("rb") as script:
        if subprocess.run([*ssh, remote], stdin=script, stdout=sys.stderr).returncode:
            raise PodFailed("vLLM did not start; `runner pod logs` shows its log")
    open_tunnel(ssh, port)
    say(
        f"{chat.ref} ready at {chat.url} after "
        f"{time.monotonic() - started:.0f}s; ${pod.get('costPerHr')}/h until `runner pod down`"
    )


def create(runpod: RunPod, m: PodMachine) -> dict[str, Any]:
    """Create the Pod on the first GPU of pod.yaml's list that RunPod can give."""
    stop_at = datetime.now(UTC) + timedelta(hours=m.stop_after_hours)
    stamp = stop_at.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    failures: list[str] = []
    for gpu in m.gpus:
        say(f"creating Pod {m.name} on {gpu} ...")
        try:
            reply: Any = runpod(
                "pod", "create",
                "--name", m.name,
                "--gpu-id", gpu,
                "--gpu-count", "1",
                "--cloud-type", m.cloud,
                "--image", m.image,
                "--min-cuda-version", m.min_cuda,
                "--container-disk-in-gb", str(m.container_disk_gb),
                "--volume-in-gb", "0",
                "--ports", "22/tcp",
                "--ssh",
                "--stop-after", stamp,  # RunPod's own backstop; a restart does not renew it
            )  # fmt: skip
            if not isinstance(reply, dict) or "id" not in reply:
                raise PodFailed(f"no Pod id in RunPod's answer: {reply}")
            pod = cast(dict[str, Any], reply)
        except PodFailed as e:
            failures.append(f"  {gpu}: {e}")
            say(f"  not available: {e}")
            continue
        say(f"created Pod {pod['id']}: ${pod.get('costPerHr')}/h; RunPod stops it at {stamp}")
        return pod
    raise PodFailed("no GPU in execution/infra/runpod/pod.yaml could be had:\n" + "\n".join(failures))


def wait_for_ssh(runpod: RunPod, pod_id: str, timeout: float = 900) -> tuple[str, int]:
    """The Pod's public SSH address, once RunPod has mapped it."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        ssh: dict[str, Any]
        try:
            ssh = runpod("pod", "get", pod_id).get("ssh") or {}
        except PodFailed:
            ssh = {}
        if ssh.get("ip") and ssh.get("port"):
            return str(ssh["ip"]), int(ssh["port"])
        time.sleep(5)
    raise PodFailed(f"Pod {pod_id} got no SSH address in {timeout:.0f}s")


def ssh_command(m: PodMachine, pod_id: str, ip: str, port: int) -> list[str]:
    """ssh to the Pod. Each Pod gets its own known-hosts file: a new Pod may reuse an address."""
    local().state.mkdir(parents=True, exist_ok=True)
    return [
        "ssh",
        "-i", str(m.ssh_key.expanduser()),
        "-p", str(port),
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=15",
        "-o", "ServerAliveInterval=30",
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", f"UserKnownHostsFile={local().state / f'{pod_id}.known_hosts'}",
        f"root@{ip}",
    ]  # fmt: skip


def wait_for_sshd(ssh: list[str], timeout: float = 600) -> None:
    deadline = time.monotonic() + timeout
    while subprocess.run([*ssh, "true"], capture_output=True).returncode:
        if time.monotonic() > deadline:
            raise PodFailed(f"the Pod did not accept SSH in {timeout:.0f}s")
        time.sleep(5)


def open_tunnel(ssh: list[str], port: int) -> None:
    """Forward 127.0.0.1:<port> here to vLLM on the Pod, in the background."""
    close_tunnel()
    forward = ["-f", "-N", "-M", "-S", str(tunnel()), "-o", "ExitOnForwardFailure=yes"]
    forward += ["-L", f"127.0.0.1:{port}:127.0.0.1:{VLLM_PORT}"]
    if subprocess.run([*ssh[:-1], *forward, ssh[-1]]).returncode:
        raise PodFailed(f"could not open the tunnel on 127.0.0.1:{port}")


def tunnel_open() -> bool:
    check = ["ssh", "-S", str(tunnel()), "-O", "check", "pod"]
    return tunnel().exists() and not subprocess.run(check, capture_output=True).returncode


def close_tunnel() -> None:
    if tunnel().exists():
        subprocess.run(["ssh", "-S", str(tunnel()), "-O", "exit", "pod"], capture_output=True)


def status(runpod: RunPod, m: PodMachine) -> None:
    pod = find(runpod, m.name)
    if pod is None:
        print(f"no Pod {m.name}; tunnel {'open' if tunnel_open() else 'closed'}")
        return
    shown = ("id", "desiredStatus", "costPerHr", "imageName", "lastStartedAt", "createdAt")
    print(json.dumps({key: pod[key] for key in shown if key in pod}, indent=2))
    if pod.get("desiredStatus") == "RUNNING":
        ssh = ssh_command(m, pod["id"], *wait_for_ssh(runpod, pod["id"], timeout=30))
        remote = "cat /root/vllm.args 2>/dev/null || echo not started; echo; " + (
            "curl -fsS -o /dev/null -w 'vLLM answers: %{http_code}\\n' "
            f"http://127.0.0.1:{VLLM_PORT}/health || echo 'vLLM does not answer yet'"
        )
        print("vllm serve", subprocess.run([*ssh, remote], capture_output=True, text=True).stdout)
    print(f"tunnel {'open' if tunnel_open() else 'closed'}")


def logs(runpod: RunPod, m: PodMachine, lines: int) -> None:
    pod = find(runpod, m.name)
    if pod is None:
        raise PodFailed(f"no Pod {m.name}")
    ssh = ssh_command(m, pod["id"], *wait_for_ssh(runpod, pod["id"], timeout=30))
    subprocess.run([*ssh, f"tail -n {int(lines)} /root/vllm.log"])


def stop(runpod: RunPod, m: PodMachine) -> None:
    """Close the tunnel and stop the Pod. GPU billing stops. With no volume disk (pod.yaml), nothing
    is billed while the Pod is stopped, and nothing is kept: the container disk is wiped."""
    close_tunnel()
    pod = find(runpod, m.name)
    if pod is None:
        say(f"no Pod {m.name} to stop")
        return
    runpod("pod", "stop", pod["id"])
    say(f"stopped Pod {pod['id']}; `runner pod up` starts it again, `runner pod down` deletes it")


def down(runpod: RunPod, m: PodMachine) -> None:
    """Close the tunnel and delete the Pod."""
    close_tunnel()
    pod = find(runpod, m.name)
    if pod is None:
        say(f"no Pod {m.name} to delete")
        return
    runpod("pod", "delete", pod["id"])
    say(f"deleted Pod {pod['id']}")


def say(line: str) -> None:
    print(line, file=sys.stderr, flush=True)
