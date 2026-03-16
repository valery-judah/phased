"""A JSON Schema for each kind of file the runner reads or writes, in the environment's
`file_schemas`: artifacts/file-schemas/<kind>.schema.json.

The types are the original (the engine's `System`, and the Shapes in
execution/runner/src/runner/domain.py). `runner schemas` makes the schemas from them, so editors can
check a file as it is written. A schema says less than its type checks. Two rules are checked by
code only: a phase receives only known names, and a file says the ref it is read by.

These are not the schemas in artifacts/registry/schemas/, which are data a system names for a case's
inputs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from phased import System
from pydantic import TypeAdapter

from runner.domain import EnvironmentFile, Experiment, ModelConfig, PodMachine, RunManifest, RunRecord, TestSet
from runner.files import ENVIRONMENTS, REPO, Environment

KINDS: dict[str, tuple[Any, str]] = {
    "system": (System, "phased.System"),
    "run-manifest": (RunManifest, "runner.domain.RunManifest"),
    "experiment": (Experiment, "runner.domain.Experiment"),
    "environment": (EnvironmentFile, "runner.domain.EnvironmentFile"),
    "model-config": (ModelConfig, "runner.domain.ModelConfig"),
    "testset": (TestSet, "runner.domain.TestSet"),
    "run-record": (RunRecord, "runner.domain.RunRecord"),
    "pod": (PodMachine, "runner.domain.PodMachine"),
}
"""Each kind's name, and the type that is its original, with that type's name."""


def files(env: Environment) -> dict[str, str]:
    """Which files each kind's schema is for, in `env`, as patterns from the repository root (as in
    .vscode/settings.json). Not a run's record (runs/<record>/run.yaml): the runner writes it,
    nobody edits it, and most of runs/ is outside Git, so what is there differs from one machine to
    another."""
    folders = {
        "system": env.registries["systems"],
        "run-manifest": env.manifests["run-manifests"],
        "experiment": env.manifests["experiments"],
        "model-config": env.registries["models"],
        "testset": env.registries["testsets"],
    }
    found = {kind: f"{folder.relative_to(REPO)}/*/*.yaml" for kind, folder in folders.items()}
    return {
        **found,
        "environment": f"{ENVIRONMENTS.relative_to(REPO)}/*.yaml",
        "pod": str(env.machines["pod"].relative_to(REPO)),
    }


def schema(kind: str) -> dict[str, Any]:
    """The JSON Schema of `kind`, generated from its type."""
    original, name = KINDS[kind]
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$comment": f"Generated from the type {name} by `runner schemas`; do not edit.",
        "title": name.rpartition(".")[2],
        **TypeAdapter(original).json_schema(),
    }


def path(kind: str, folder: Path) -> Path:
    return folder / f"{kind}.schema.json"


def text(kind: str) -> str:
    return json.dumps(schema(kind), indent=2, ensure_ascii=False) + "\n"


def write(folder: Path) -> list[Path]:
    """Write every kind's schema; return the files."""
    folder.mkdir(exist_ok=True)
    written: list[Path] = []
    for kind in KINDS:
        path(kind, folder).write_text(text(kind), encoding="utf-8")
        written.append(path(kind, folder))
    return written
