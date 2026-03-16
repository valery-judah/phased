# Runbook: Pod mode

Pod mode runs Qwen 3.8 27B on a GPU rented from RunPod as a Pod (a machine of your own, billed per minute while it runs), for a working session of one or more runs. The runner creates the Pod, starts vLLM on it and reaches it through an SSH tunnel; runs then go to `http://127.0.0.1:8002/v1` as to any local model. The general runbook is [[docs/runbooks/runbook|the runbook]]; this page is only Pod mode.

## When to use it

| | Pod mode (`qwen3.8-27b-pod@2`) | Serverless (`qwen3.8-27b-runpod@3`) |
|---|---|---|
| Start | about 5 minutes, once per session (`task runner:pod -- up`) | about 5 minutes per run, unless the last run ended less than 10 minutes ago |
| GPU and price | first in stock of `execution/infra/runpod/pod.yaml`; on 2025-11-05 an A40 at $0.59/h | a 48 GB slice of an RTX PRO 6000; the account spend rate showed $1.75/h while the worker was up |
| Billing | every minute the Pod runs, idle or not, until `stop` or `down` | while a worker runs, including its start and the 10 minutes it stays up after the last request |
| Speed (same run) | about 14 tokens/s on the A40 | about 22 tokens/s |
| One run, measured | 11 min 56 s, $0.12, plus $0.05 for `up` | 13 min 45 s, about $0.40, plus up to $0.29 while the worker stays up |
| Logs, `nvidia-smi` | over SSH, `task runner:pod -- logs` | RunPod's log API only |

Use a Pod for a session of several runs, or whenever you want to see what vLLM does. Every run after the first costs only its own minutes, about $0.12 each at the A40's speed. Serverless has no Pod to remember to stop, which is its only advantage for a single run.

## Once

- `runpodctl` 2.8 or later on this machine (`~/.local/bin/runpodctl`; `runpodctl version`).
- `RUNPOD_API_KEY` in `execution/runner/.env` (git-ignored). The runner hands it to `runpodctl` and to nothing else.
- The SSH key `~/.ssh/id_ed25519_runpod_knowledge_assistant`, whose public half is in the RunPod account's SSH keys (`runpodctl ssh list-keys` lists it as `knowledge-assistant-runpod`). RunPod puts every key of the account on every Pod it creates.
- `uv`. Every command below is run from `execution/runner/`.

## A session

See the machine, today's prices and stock, and the exact vLLM command, without changing anything:

```bash
task runner:pod -- plan qwen3.8-27b-pod@2
```

Start the Pod. Billing starts here:

```bash
task runner:pod -- up qwen3.8-27b-pod@2
```

`up` prints each step: the GPU it got and its price, SSH, when the Pod will stop itself (see "The backstop"), the vLLM install, vLLM's start (a log line every 30 seconds) and, at the end, `ready at http://127.0.0.1:8002/v1 after Ns; $0.59/h until ...`. If the first GPU of `pod.yaml` is not in stock it tries the next.

Run as many run manifests that name `qwen3.8-27b-pod@2` as you like. None does today: write one first, in `artifacts/run-manifests/<name>/<version>.yaml` (the environment, the system, the model config and the test set), then:

```bash
task runner:run -- <name>@<version>
```

End the session: stop the Pod (keeps the Pod, nothing on it) or delete it:

```bash
task runner:pod -- stop
```

```bash
task runner:pod -- down
```

## Commands

Each is `task runner:pod -- <command>`, from `execution/runner/`.

| Command | What it does | Billing |
|---|---|---|
| `pod plan <model>` | Prints the machine, the price and stock of each GPU it would try, the `vllm serve` command and the tunnel. | none |
| `pod up <model>` | Creates the Pod, or starts the stopped one, or reuses the running one; sets the backstop again; installs vLLM if missing; starts it with the model config's `serve` settings unless it already runs with them; waits for the model; opens the tunnel. | starts |
| `pod status` | The Pod, its state and price, what vLLM runs and whether it answers, whether the tunnel is open. | none |
| `pod logs -n 100` | The end of vLLM's log on the Pod. | none |
| `pod stop` | Closes the tunnel and stops the Pod. | stops |
| `pod down` | Closes the tunnel and deletes the Pod. | stops |

## Stop or delete

Both stop GPU billing. The Pod has no volume disk, only an 80 GB container disk, so:

- **A stopped Pod costs nothing** (the account spend rate went to $0/h on 2025-11-05) **and keeps nothing**: RunPod wipes the container disk, so vLLM and the model are gone, and the next `up` takes as long as a fresh Pod. A stopped Pod stays on its machine; if that machine has no GPU free, starting it fails, and `down` then `up` gets another.
- **A deleted Pod** costs nothing and keeps nothing either; the next `up` creates a new one, on any machine.

### The backstop

A forgotten Pod stops itself `stop_after_hours` (3) after the last `up`; it is stopped, not deleted, so it costs nothing afterwards. Two timers do it:

- **RunPod's own**, `--stop-after`, set when `up` creates the Pod. RunPod runs it even if the Pod hangs, but it cannot be changed or renewed once the Pod exists, so it covers only a Pod's first session.
- **The Pod's own**, set by `serve.sh` on every `up`: a background `sleep` and then `runpodctl pod stop` with the Pod's own RunPod key, which RunPod puts in every Pod. Each `up` replaces it, so a Pod started again is covered too. `up` prints `backstop: this Pod stops itself at HH:MM UTC`, or a `WARNING: no backstop` line if the Pod has no `runpodctl` or key; then stop it yourself. This timer has not been tried on a Pod yet: watch for that line on the next `up`.

The one Pod created before this change, `vpv1s3q19xn6g1` (the first measurement's), has RunPod's delete instead (`--terminate-after`): RunPod deletes it at 18:11 UTC on 2025-11-05, stopped or not.

### Keeping vLLM and the model

To make a stopped Pod keep vLLM and the model, the Pod would need a volume disk, billed while stopped:

| Volume | Billed while stopped | Saves at the next start |
|---|---|---|
| 50 GB | about $0.014/h: $0.33 a day, $10 a month | about 2 minutes (install and download), about $0.02 at $0.59/h |
| 100 GB (lang-assistant's) | about $0.028/h: $0.67 a day, $20 a month | the same |

The saving is smaller than the cost, so `pod.yaml` has no volume.

## Measured on 2025-11-05

Pod `vpv1s3q19xn6g1`: an NVIDIA A40 (46 GB, driver 595.91), Secure Cloud, $0.59/h. vLLM 0.29.0, eager, context 32,768, using 39.6 of the 46 GB.

| Step | Time |
|---|---|
| Pod created to SSH answering | 32 s |
| vLLM installed (uv) | about 30 s |
| vLLM started, first time: download (31 GB, without a Hugging Face token), load, kernel builds | about 4 min |
| vLLM started again, model on disk | 161 s |
| Fresh `up`, all steps | about 5 min (estimated: the first attempt failed at its last step, see Troubleshooting) |

One run on the Pod against one serverless run of the same system and case. Tokens are counted with the model's own tokenizer (vLLM's `/tokenize`); for the Pod run they agree with vLLM's counters.

| | Pod | Serverless |
|---|---|---|
| Wake | 1 s | 308 s |
| Run | 11 min 56 s | 13 min 45 s |
| Tokens in / out | 25,643 / 9,833 | 26,976 / 11,253 |
| Tokens/s while writing | about 14 | about 22 |

- Every Pod answer ended by itself (`finish_reason: stop`), none at the 6,000-token limit.
- Reading the input is fast: 25,643 tokens in 21.6 s in all (about 1,200 tokens/s). Writing the answers takes the time: 691.7 s for 9,838 tokens, 14.2 tokens/s.
- During generation the A40 was 74-82% busy at 250-260 W, with one CPU core at 100%. The A40's memory bandwidth (696 GB/s), not the CPU, mostly sets the pace. On the serverless slice the GPU meter showed 0%.
- The answers differ from the serverless run's at temperature 0: other GPU kernels give other rounding.
- Cost: the Pod ran 21 minutes in all ($0.21): 8.5 minutes of setup (one failed start, the fix, a second start), the run (12 minutes, $0.12) and the statistics. Without the failed start, a session with this one run would cost about $0.17.
- Serverless: while its worker was up, the account spend rate showed $1.75/h, not the $1.29/h RunPod lists for a Pod on that GPU. RunPod seems to bill serverless at its own, higher rate.

## The machine and the settings

- `execution/infra/runpod/pod.yaml`: the machine. GPUs to try in order (A40, RTX A6000, L40S, the PRO 6000 MIG slice), Secure Cloud, the image `runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404` (has sshd, uv, Python 3.12), hosts with CUDA 13 or later only (vLLM 0.29's PyTorch needs it), an 80 GB container disk, no volume, `stop_after_hours: 3`, the SSH key. The run record does not say which GPU served a run yet ([[docs/evaluation/run-model|the run model]], "Not in the contract yet").
- `artifacts/registry/models/qwen3.8-27b-pod/2.yaml`: the model config. `url` is the tunnel's local end. `serve` says how vLLM runs: version, `max_model_len`, `gpu_memory_utilization`, `enforce_eager`, `reasoning_parser`. It is part of the config, so the run record pins it; to change a setting, write a new version (`qwen3.8-27b-pod@3`) and a run manifest that names it. `up` with a config whose settings differ from what runs restarts vLLM.
- `execution/infra/runpod/serve.sh`: runs on the Pod over SSH. It installs the pinned vLLM into `/opt/vllm-<version>`, starts `vllm serve` in the background with its log at `/root/vllm.log`, and waits until the model is listed.
- `execution/runner/src/runner/pod.py`: the commands.

## Security

vLLM listens on the Pod's loopback only (`--host 127.0.0.1`); the Pod opens only SSH (TCP 22) to the internet, and the tunnel listens on this machine's loopback only. So no one but this machine can reach the model, and the model config needs no key. Each Pod gets its own known-hosts file in `~/.local/state/phased/`, since a new Pod may reuse an address. Test data goes to a rented machine: use only data that may leave this machine.

## Troubleshooting

| What you see | What to do |
|---|---|
| `no GPU in execution/infra/runpod/pod.yaml could be had` | `pod plan` shows today's stock. Wait, add a GPU with 48 GB or more to `gpus`, or set `cloud: COMMUNITY` (cheaper, third-party hosts). |
| `vLLM exited. The end of its log:` | `pod logs -n 400` shows the cause. Fix it and run `up` again: it reuses the Pod and what is already installed. |
| `FileNotFoundError: ... 'ninja'` in the log | FlashInfer builds its sampler at startup with the venv's `ninja`; `serve.sh` puts the venv on `PATH`. This was the first attempt's failure. |
| A run fails with `cannot reach http://127.0.0.1:8002/...` | The tunnel is closed (after `stop`, `down`, a restart of this machine, or a network change). `pod up <model>` opens it again. |
| `starting stopped Pod` fails | Its machine has no GPU free. `pod down`, then `pod up`. |
| `WARNING: no backstop on this Pod` | The Pod cannot stop itself: stop it yourself with `pod stop` when the session ends. RunPod's own `--stop-after` still covers a newly created Pod. |
| You are not sure whether a Pod still bills | `pod status`, or the RunPod console. `runpodctl user` shows the account's spend rate per hour. |
