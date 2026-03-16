"""Pod mode, without RunPod: the vLLM arguments come from the model config, and creation tries
pod.yaml's GPUs in order, and a mistake in pod.yaml fails as it is read."""

from __future__ import annotations

from typing import Any

import pytest
import yaml
from artifacts import Invalid, ModelRef, read

from runner import pod
from runner.domain import PodMachine
from runner.files import Environment, local


def test_vllm_runs_with_the_model_configs_serve_settings() -> None:
    model, serve, port = pod.served(Environment().model(ModelRef.parse("qwen3.8-27b-pod@1")))
    args = pod.vllm_args(model, serve)
    assert args[0] == "Qwen/Qwen3.8-27B-FP8"
    assert args[args.index("--host") + 1] == "127.0.0.1"
    assert args[args.index("--max-model-len") + 1] == "32768"
    assert "--enforce-eager" in args
    assert port == 8002


def test_only_a_local_url_with_serve_settings_can_be_served() -> None:
    for remote in ("qwen3.8-27b-runpod@2", "haiku-5.5-claude-code@1", "scripted@2"):
        with pytest.raises(pod.PodFailed):
            pod.served(Environment().model(ModelRef.parse(remote)))


class FakeRunPod:
    def __init__(self, in_stock: str) -> None:
        self.in_stock = in_stock
        self.tried: list[str] = []

    def __call__(self, *args: str) -> Any:
        gpu = args[args.index("--gpu-id") + 1]
        self.tried.append(gpu)
        if gpu != self.in_stock:
            raise pod.PodFailed("no instances available")
        return {"id": "p1", "costPerHr": 0.59}


def test_create_takes_the_first_gpu_in_stock() -> None:
    m = pod.machine()
    runpod = FakeRunPod(in_stock=m.gpus[1])
    created = pod.create(runpod, m)  # type: ignore[arg-type]
    assert created["id"] == "p1"
    assert runpod.tried == list(m.gpus[:2])


def test_create_fails_when_no_gpu_is_in_stock() -> None:
    with pytest.raises(pod.PodFailed, match="no GPU"):
        pod.create(FakeRunPod(in_stock="none"), pod.machine())  # type: ignore[arg-type]


def test_a_misspelled_key_in_pod_yaml_fails_as_the_file_is_read() -> None:
    data = yaml.safe_load(local().machines["pod"].read_text(encoding="utf-8"))
    data["ssh_keys"] = data.pop("ssh_key")
    with pytest.raises(Invalid) as e:
        read(PodMachine, data, "pod.yaml")
    assert "ssh_key" in str(e.value) and "ssh_keys" in str(e.value)
