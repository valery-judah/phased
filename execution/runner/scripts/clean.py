"""Remove caches, build output and virtual environments from the whole repository.

Data and records are never touched: the folders in SKIPPED_DIRS are not entered.
`.env` files are kept; only `.venv*` folders are removed.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

# Folders whose contents are data, records or other people's files.
SKIPPED_DIRS = {".git", "runs", "data", "var", "node_modules"}

# Removed wherever they are.
CACHE_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".pyright"}
CACHE_FILES = {".coverage", "pyright_output.json"}

# Removed only beside a pyproject.toml, where they are a Python project's output.
PROJECT_OUTPUT_DIRS = {"build", "dist", "htmlcov"}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def is_removed_dir(name: str, parent_is_project: bool) -> bool:
    return (
        name in CACHE_DIRS
        or name.startswith(".venv")
        or name.endswith(".egg-info")
        or (parent_is_project and name in PROJECT_OUTPUT_DIRS)
    )


def is_removed_file(name: str) -> bool:
    return name in CACHE_FILES or name.startswith(".coverage.")


def find_targets(root: Path) -> list[Path]:
    targets: list[Path] = []
    for current, dirs, files in os.walk(root):
        here = Path(current)
        is_project = "pyproject.toml" in files
        kept_dirs: list[str] = []
        for name in dirs:
            if name in SKIPPED_DIRS and (here == root or name in {".git", "node_modules"}):
                continue
            if is_removed_dir(name, is_project):
                targets.append(here / name)
            else:
                kept_dirs.append(name)
        dirs[:] = kept_dirs
        targets.extend(here / name for name in files if is_removed_file(name))
    return sorted(targets)


def main() -> int:
    root = repo_root()
    targets = find_targets(root)

    if not targets:
        print("Nothing to remove.")
        return 0

    for path in targets:
        print(f"removing {path.relative_to(root)}")
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()

    print(f"Removed {len(targets)} path(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
