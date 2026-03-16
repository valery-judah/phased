"""runner run <manifest> [--into <record>]
runner experiment <experiment>
runner pod plan|up <model> | status | logs [-n <lines>] | stop | down
runner gateway <model> [--port <port>]
runner schemas

<manifest> is a run manifest's ref, e.g. ap-streams-scripted@3
(artifacts/run-manifests/ap-streams-scripted/3.yaml), which names the environment, the system, the
model and the test set. <experiment> is an experiment's ref, e.g. ap-streams-scripted-repeat@1
(evaluation/experiments/ap-streams-scripted-repeat/1.yaml), which names a run manifest for each arm
and how many times each arm runs. `runner pod` rents a RunPod Pod that serves a model config's model
(execution/runner/src/runner/pod.py). `runner gateway` serves a claude-code model config's model as
an OpenAI-compatible chat endpoint on this machine (execution/runner/src/runner/gateway.py).
`runner schemas` writes artifacts/file-schemas/, a JSON Schema for each kind of file, generated from
its type (execution/runner/src/runner/kinds.py).

The command line is read once, by `parse`, into one typed command: argparse's values are untyped,
and nothing past `parse` sees them. The commands return what they made or raise one of FAILURES;
only `main` turns that into what the shell sees, an ExitCode.

`runner run` runs a manifest once (`start`), and `runner experiment` runs every arm of an
experiment, each `repeat` times (`conduct`). Both read the files and check them here, and leave the
running to execution/runner/src/runner/experiment.py: `prepare` plans a run and wakes its model,
once, and `run_once` runs it, each time with a new run id and record.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum
from typing import Literal, TypeVar

from artifacts import ExperimentRef, Invalid, ModelRef, Ref, RunManifestRef

from runner import __version__, gateway, kinds, pod
from runner.domain import RecordName, RunId
from runner.experiment import check_arms, prepare, run_experiment, run_once, say
from runner.files import REPO, CaptureIncomplete, MissingKey, RecordTaken, local
from runner.model import ModelFailed


class ExitCode(IntEnum):
    """What the shell sees when the runner ends (`echo $?`), so scripts can tell how it went."""

    OK = 0
    FAILED = 1
    """A file, a case, the model, a key, a record, RunPod or the gateway: the message says which."""
    USAGE = 2
    """The command line was wrong; argparse ends the runner with it on its own."""


FAILURES = (
    *(Invalid, ModelFailed, MissingKey, RecordTaken, CaptureIncomplete),
    *(pod.PodFailed, gateway.GatewayFailed),
)
"""What a command can fail with. Each says what went wrong; `main` prints it and ends FAILED."""


@dataclass(frozen=True)
class RunCommand:
    """runner run <manifest> [--into <record>]"""

    manifest: RunManifestRef
    into: RecordName | None
    """The name of the run's record, its folder in runs/. None names it after the run's id."""


@dataclass(frozen=True)
class ExperimentCommand:
    """runner experiment <experiment>"""

    experiment: ExperimentRef


@dataclass(frozen=True)
class PodServe:
    """runner pod plan|up <model>"""

    action: Literal["plan", "up"]
    model: ModelRef


@dataclass(frozen=True)
class PodLogs:
    """runner pod logs [-n <lines>]"""

    lines: int


@dataclass(frozen=True)
class PodControl:
    """runner pod status|stop|down"""

    action: Literal["status", "stop", "down"]


@dataclass(frozen=True)
class GatewayCommand:
    """runner gateway <model> [--port <port>]"""

    model: ModelRef
    port: int | None
    """None for the environment's `gateway_port`."""


@dataclass(frozen=True)
class SchemasCommand:
    """runner schemas"""


@dataclass(frozen=True)
class VersionCommand:
    """runner --version"""


@dataclass(frozen=True)
class HelpCommand:
    """runner, with no command"""


Command = (
    RunCommand
    | ExperimentCommand
    | PodServe
    | PodLogs
    | PodControl
    | GatewayCommand
    | SchemasCommand
    | VersionCommand
    | HelpCommand
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="runner", description="Run a run manifest: a system on every case of a test set."
    )
    parser.add_argument("--version", action="store_true", help="Print version and exit.")
    sub = parser.add_subparsers(dest="command")
    p_run = sub.add_parser("run", help="Run a run manifest.")
    p_run.add_argument(
        "manifest",
        type=_ref(RunManifestRef),
        help="name@version, e.g. ap-streams-scripted@3 (artifacts/run-manifests/<name>/<version>.yaml)",
    )
    p_run.add_argument(
        "--into",
        dest="into",
        type=_record_name,
        help="the record's folder in runs/: letters, digits, '.', '_', '-'; default: the run's id",
    )
    p_experiment = sub.add_parser("experiment", help="Run every arm of an experiment, each `repeat` times.")
    p_experiment.add_argument(
        "experiment",
        type=_ref(ExperimentRef),
        help="name@version, e.g. ap-streams-scripted-repeat@1 (evaluation/experiments/<name>/<version>.yaml)",
    )
    p_pod = sub.add_parser("pod", help="Rent a RunPod Pod that serves a model config's model.")
    pod_sub = p_pod.add_subparsers(dest="pod_command", required=True)
    for name, text in (
        ("plan", "Show what `up` would rent and run, with today's prices. Changes nothing."),
        ("up", "Create the Pod, start vLLM with the model config's settings, open the tunnel."),
    ):
        p = pod_sub.add_parser(name, help=text)
        p.add_argument("model", type=_ref(ModelRef), help="model config ref, e.g. qwen3.8-27b-pod@1")
    pod_sub.add_parser("status", help="Show the Pod, its price, what vLLM runs, the tunnel.")
    p_logs = pod_sub.add_parser("logs", help="Show the end of vLLM's log on the Pod.")
    p_logs.add_argument("-n", dest="lines", type=int, default=40, help="lines (default 40)")
    pod_sub.add_parser("stop", help="Close the tunnel and stop the Pod (no GPU billing).")
    pod_sub.add_parser("down", help="Close the tunnel and delete the Pod.")
    p_gateway = sub.add_parser(
        "gateway", help="Serve a claude-code model config as an OpenAI-compatible chat endpoint."
    )
    p_gateway.add_argument("model", type=_ref(ModelRef), help="model config ref, e.g. haiku-5.5-claude-code@1")
    p_gateway.add_argument("--port", type=int, help="on 127.0.0.1 (default: gateway_port in environments/local.yaml)")
    sub.add_parser("schemas", help="Write artifacts/file-schemas/: each kind of file's JSON Schema, from its type.")
    return parser


R = TypeVar("R", bound=Ref)


def _ref(kind: type[R]) -> Callable[[str], R]:
    """An argument read as a ref of `kind`; argparse's message if it isn't name@version."""

    def parsed(text: str) -> R:
        try:
            return kind.parse(text)
        except ValueError as e:
            raise argparse.ArgumentTypeError(str(e)) from None

    return parsed


def _record_name(text: str) -> RecordName:
    try:
        return RecordName(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def parse(argv: list[str] | None = None) -> Command:
    """The command line as one typed command. A wrong argument (not name@version, not a record name)
    ends the runner here, with ExitCode.USAGE and argparse's message."""
    args = build_parser().parse_args(argv)
    if args.version:
        return VersionCommand()
    if args.command == "run":
        return RunCommand(args.manifest, args.into)
    if args.command == "experiment":
        return ExperimentCommand(args.experiment)
    if args.command == "pod":
        if args.pod_command in ("plan", "up"):
            return PodServe(args.pod_command, args.model)
        if args.pod_command == "logs":
            return PodLogs(args.lines)
        return PodControl(args.pod_command)
    if args.command == "gateway":
        return GatewayCommand(args.model, args.port)
    if args.command == "schemas":
        return SchemasCommand()
    return HelpCommand()


def main(argv: list[str] | None = None) -> ExitCode:
    command = parse(argv)
    try:
        match command:
            case RunCommand(manifest, into):
                print(f"run: {start(manifest, into)}")
            case ExperimentCommand(experiment):
                for run_id in conduct(experiment):
                    print(f"run: {run_id}")
            case PodServe() | PodLogs() | PodControl():
                pod_command(command)
            case GatewayCommand(model, port):
                env = local()
                gateway.serve(env.model(model), env.gateway_port if port is None else port)
            case SchemasCommand():
                for written in kinds.write(local().file_schemas):
                    print(written.relative_to(REPO))
            case VersionCommand():
                print(__version__)
            case HelpCommand():
                build_parser().print_help()
    except FAILURES as e:
        print(e, file=sys.stderr)
        return ExitCode.FAILED
    return ExitCode.OK


def pod_command(command: PodServe | PodLogs | PodControl) -> None:
    """runner pod <command>, with the RunPod key from the environment or the secrets file."""
    env = local()
    runpod, m = pod.RunPod(env.key("RUNPOD_API_KEY")), pod.machine()
    match command:
        case PodServe():
            config = env.model(command.model)  # checked before anything is rented
            (pod.plan if command.action == "plan" else pod.up)(runpod, m, config)
        case PodLogs():
            pod.logs(runpod, m, command.lines)
        case PodControl():
            {"status": pod.status, "stop": pod.stop, "down": pod.down}[command.action](runpod, m)


def start(ref: RunManifestRef, into: RecordName | None) -> RunId:
    """runner run: run the run manifest `ref` once, keeping its record in runs/<into>/, or in
    runs/<run id>/ if `into` is None. Return the run's id, the key of its record, or raise one of
    FAILURES. A taken record name fails first, before the run is planned or its model woken."""
    env = local()
    manifest = env.run_manifest(ref)
    if into is not None:
        env.records.free(into)
    return run_once(prepare(env, manifest), env.records, into)


def conduct(ref: ExperimentRef) -> tuple[RunId, ...]:
    """runner experiment: run every arm of the experiment `ref`, each `repeat` times, keeping each
    run's record in runs/<experiment>@<version>/<arm>/<number>/. Return the runs' ids in the order
    they ran, or raise one of FAILURES. First the experiment and every arm's run manifest are read
    and checked (`check_arms`), and the experiment's records must not be there yet (RecordTaken);
    only then is any arm planned (`run_experiment`)."""
    env = local()
    experiment = env.experiment(ref)
    arms = {arm: env.run_manifest(manifest) for arm, manifest in experiment.arms.items()}
    check_arms(experiment, arms)
    records = env.records.experiment(experiment.ref)
    names = ", ".join(str(arm) for arm in arms)
    say(f"experiment {experiment.ref}: arms {names}, {experiment.repeat} repeats each")
    say(f"  into {records.folder}")
    return run_experiment(env, experiment, arms, records)


if __name__ == "__main__":
    raise SystemExit(main())
