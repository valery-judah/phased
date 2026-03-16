"""The schemas in artifacts/file-schemas/ are up to date with their types, and every file in the
repository fits its kind's schema."""

from __future__ import annotations

import json
from typing import Any, cast

import yaml
from jsonschema import Draft202012Validator

from runner import kinds
from runner.files import REPO, local


def test_the_schemas_are_generated_from_the_current_types() -> None:
    for kind in kinds.KINDS:
        written = kinds.path(kind, local().file_schemas).read_text(encoding="utf-8")
        assert written == kinds.text(kind), f"{kind}: run `uv run runner schemas` from execution/runner/"


def test_every_file_fits_its_kinds_schema() -> None:
    checked = 0
    for kind, pattern in kinds.files(local()).items():
        schema = json.loads(kinds.path(kind, local().file_schemas).read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validator = cast(Any, Draft202012Validator(schema))  # its stubs are partly untyped
        for path in sorted(REPO.glob(pattern)):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            errors = [e.message for e in validator.iter_errors(data)]
            assert not errors, (path, errors)
            checked += 1
    assert checked >= 20
