"""Where the forward scripts find the cases and the registry's schemas: in this machine's
environment, environments/local.yaml, read as plain YAML. The runner reads and checks the same file
as its EnvironmentFile (execution/runner/src/runner/domain.py); these scripts don't import the
runner, so they take only the folders they need from it."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
LOCAL = yaml.safe_load((REPO / "environments/local.yaml").read_text(encoding="utf-8"))
CASES = REPO / LOCAL["cases"]
"""<name>/<version>/: a case's events.yaml, bundle.json and the rest."""
SCHEMAS = REPO / LOCAL["registries"]["schemas"]
"""<name>/<version>.yaml: the schemas a case's inputs match."""
