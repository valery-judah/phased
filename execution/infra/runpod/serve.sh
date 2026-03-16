#!/usr/bin/env bash
# Runs on the Pod: `runner pod up` sends it over SSH as `bash -s -- <vllm version> <vllm serve arguments>`, with
# STOP_AFTER_MINUTES set for the backstop. Installs the pinned vLLM if it is missing, starts `vllm serve` unless it
# already runs with the same arguments, and waits until the model is listed on /v1/models. vLLM listens on the Pod's
# loopback only; the runner reaches it through the SSH tunnel.
set -euo pipefail

version=$1
shift
model=$1
args="$*"
venv=/opt/vllm-$version
export HF_HOME=/root/.cache/huggingface UV_LINK_MODE=copy

printf 'GPU: %s\n' "$(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"

# Backstop: the Pod stops itself STOP_AFTER_MINUTES after this `up`, with the Pod's own RunPod key (in PID 1's
# environment). Each `up` replaces the timer. RunPod's --stop-after, set when the Pod is created, does not cover a Pod
# started again; this does.
backstop() {
  local minutes=$1 pod_id key
  if [[ -s /root/backstop.pid ]]; then kill "$(cat /root/backstop.pid)" 2>/dev/null || true; fi
  pod_id=$(tr '\0' '\n' </proc/1/environ | sed -n 's/^RUNPOD_POD_ID=//p')
  key=$(tr '\0' '\n' </proc/1/environ | sed -n 's/^RUNPOD_API_KEY=//p')
  if [[ -z $pod_id || -z $key ]] || ! command -v runpodctl >/dev/null; then
    printf 'WARNING: no backstop on this Pod (runpodctl or its RunPod variables missing): stop it yourself\n'
    return
  fi
  RUNPOD_API_KEY=$key nohup bash -c \
    "sleep $((minutes * 60)); runpodctl pod stop $pod_id || runpodctl stop pod $pod_id" \
    >/root/backstop.log 2>&1 </dev/null &
  echo $! >/root/backstop.pid
  printf 'backstop: this Pod stops itself at %s UTC unless stopped before\n' \
    "$(date -u -d "+$minutes minutes" '+%H:%M')"
}
if ((${STOP_AFTER_MINUTES:-0} > 0)); then backstop "$STOP_AFTER_MINUTES"; fi

if [[ ! -x $venv/bin/vllm ]]; then
  printf 'installing vLLM %s ...\n' "$version"
  uv venv -q --python 3.12 "$venv"
  uv pip install -q --python "$venv/bin/python" "vllm==$version"
fi

running() { [[ -s /root/vllm.pid ]] && kill -0 "$(cat /root/vllm.pid)" 2>/dev/null; }

if running && [[ $(cat /root/vllm.args) == "$args" ]]; then
  printf 'vLLM already runs with these arguments\n'
else
  if running; then
    printf 'restarting vLLM with new arguments\n'
    kill "$(cat /root/vllm.pid)"
    sleep 10
  fi
  export PATH="$venv/bin:$PATH" # FlashInfer builds its sampler at startup with the venv's ninja
  export VLLM_ENABLE_V1_MULTIPROCESSING=0
  if nvidia-smi --query-gpu=compute_cap --format=csv,noheader | grep -q '^12\.'; then
    export VLLM_USE_FLASHINFER_SAMPLER=0 # lang-assistant: FlashInfer's sampler failed on Blackwell
  fi
  nohup "$venv/bin/vllm" serve "$@" >/root/vllm.log 2>&1 </dev/null &
  echo $! >/root/vllm.pid
  printf '%s' "$args" >/root/vllm.args
  printf 'started: vllm serve %s\n' "$args"
fi

serves() {
  local models
  models=$(curl -fsS http://127.0.0.1:8000/v1/models 2>/dev/null) || return 1
  [[ $models == *"\"$model\""* ]]
}

started=$SECONDS
until serves; do
  if ! running; then
    printf 'vLLM exited. The end of its log:\n'
    tail -n 60 /root/vllm.log
    exit 1
  fi
  if (((SECONDS - started) % 30 < 5)); then
    printf '  %3ds  %s\n' $((SECONDS - started)) "$(tail -n 1 /root/vllm.log | cut -c1-150)"
  fi
  sleep 5
done
printf 'vLLM serves %s after %ds; GPU memory: %s\n' "$model" $((SECONDS - started)) \
  "$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader)"
