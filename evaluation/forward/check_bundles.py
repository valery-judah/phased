"""Check the properties of every case bundle under data/cases.

For each bundle it prints what the bundle holds and any property that fails:

- each input matches the schema its `schema` field names, or version 1 when it names none: the
  population je-population, and the context audit-context;
- the views reconcile: for each period, every view adds up to the same amount
  and the same number of entries;
- the rules that je-population states in words and JSON Schema can't check: a view's dimension and
  the lines' key each name a column, whose values are unique and not blank; a row has one value per
  column; an amount or a count is a number or null; a column's period is one of the scope's two; and
  a column of the lines that names a view holds only values of that view;
- for a simulated case: every line has a label in the answer key, and every vendor in the lines is
  in vendors.json.

Run from the repository root. It ends with a count of failures, and exits 1 if any property fails:

    uv run --no-project --with pyyaml --with jsonschema --with-editable ./execution/artifacts \
        python -I evaluation/forward/check_bundles.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from artifacts import SchemaRef
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).parent))  # python -I leaves the script's folder off the path
from environment import CASES, SCHEMAS


def schema_ref(name: str, value: dict) -> SchemaRef:
    """The schema the input `name` names in its `schema` field, or version 1 of `name`."""
    declared = value.get("schema")
    if isinstance(declared, str) and "@" in declared:
        return SchemaRef.parse(declared)
    return SchemaRef.of(name, "1")


def schema_problems(name: str, value: dict) -> list[str]:
    ref = schema_ref(name, value)
    schema = yaml.safe_load(ref.within(SCHEMAS).read_text())
    return [f"{ref}: {error.message[:100]}" for error in Draft202012Validator(schema).iter_errors(value)]


def table_problems(name: str, table: dict, key: str, periods: set[str]) -> list[str]:
    """The rules for one view or for the lines; `key` is the column that names each row."""
    columns = [column["name"] for column in table["columns"]]
    if key not in columns:
        return [f"{name}: {key} is no column"]
    problems = []
    names = [row[columns.index(key)] for row in table["rows"]]
    if len(set(names)) != len(names) or any(value in (None, "") for value in names):
        problems.append(f"{name}: {key} is blank or repeated")
    if any(len(row) != len(columns) for row in table["rows"]):
        problems.append(f"{name}: a row does not have one value per column")
    for at, column in enumerate(table["columns"]):
        values = [row[at] for row in table["rows"] if len(row) == len(columns)]
        if column["kind"] in ("amount", "count") and any(isinstance(v, (str, bool)) for v in values):
            problems.append(f"{name}.{column['name']}: holds a value that is no number")
        if "period" in column and column["period"] not in periods:
            problems.append(f"{name}.{column['name']}: {column['period']} is not a period of the scope")
    return problems


def population_problems(population: dict) -> tuple[list[str], str]:
    """The problems of a je-population population, of any version, and one line that says what it
    holds."""
    scope, views = population["scope"], population["views"]
    periods = {scope["current_period"], scope["prior_period"]}
    problems: list[str] = []
    totals: dict[tuple[str, str], dict[str, float]] = {}  # (measure, period) -> view -> total
    for name, view in views.items():
        problems += table_problems(name, view, view["dimension"], periods)
        for at, column in enumerate(view["columns"]):
            if "measure" in column:
                total = sum(row[at] or 0 for row in view["rows"])
                totals.setdefault((column["measure"], column["period"]), {})[name] = total
    for (measure, period), by_view in sorted(totals.items()):
        if len(set(by_view.values())) != 1:
            problems.append(f"{measure} of {period} does not reconcile: {by_view}")
    holds = "views " + ", ".join(f"{name} {len(view['rows'])}" for name, view in views.items())
    holds += "; " + ", ".join(f"{m} {p} {next(iter(t.values())):,}" for (m, p), t in sorted(totals.items()))
    lines = population.get("lines")
    if lines:
        problems += table_problems("lines", lines, lines["key"], periods)
        for at, column in enumerate(lines["columns"]):
            view = views.get(column.get("view", ""))
            if "view" in column and view is None:
                problems.append(f"lines.{column['name']}: {column['view']} is no view")
            elif view:
                dimension = [c["name"] for c in view["columns"]].index(view["dimension"])
                unknown = {row[at] for row in lines["rows"]} - {row[dimension] for row in view["rows"]}
                if unknown:
                    problems.append(f"lines.{column['name']}: {sorted(unknown)[:3]} not in view {column['view']}")
        holds += f"; lines {len(lines['rows'])}"
    return problems, holds


def case_problems(folder: Path) -> tuple[list[str], list[str]]:
    """The problems of one case, and what it holds, line by line."""
    bundle = json.loads((folder / "bundle.json").read_text())
    population = bundle["population"]
    problems = schema_problems("je-population", population)
    holds = [f"inputs {', '.join(sorted(bundle))}; population is {schema_ref('je-population', population)}"]
    if "context" in bundle:
        problems += schema_problems("audit-context", bundle["context"])
    found, what = population_problems(population)
    problems += found
    holds.append(what)
    beside = sorted(p.name for p in folder.iterdir() if p.name != "bundle.json")
    holds.append(f"beside the bundle: {', '.join(beside) or 'nothing'}")
    if (folder / "answer_key.json").exists() and "lines" in population:
        lines = population["lines"]
        labelled = {
            line
            for of_label in json.loads((folder / "answer_key.json").read_text())["lines"].values()
            for line in of_label
        }
        if labelled != {row[0] for row in lines["rows"]}:
            problems.append("answer_key.json: its labels do not cover the lines exactly")
        vendor = [c["name"] for c in lines["columns"]].index("vendor")
        known = {row[0] for row in json.loads((folder / "vendors.json").read_text())["vendors"]["rows"]}
        if {row[vendor] for row in lines["rows"]} - {None} - known:
            problems.append("vendors.json: a vendor of the lines is missing")
    return problems, holds


if __name__ == "__main__":
    failed = 0
    for folder in sorted(CASES.glob("*/*")):
        if (folder / "bundle.json").exists():
            problems, holds = case_problems(folder)
            print(f"{folder.parent.name}@{folder.name}")
            for line in holds + [f"FAIL {problem}" for problem in problems]:
                print("  ", line)
            failed += len(problems)
    print(f"{failed} properties fail" if failed else "every property holds")
    sys.exit(1 if failed else 0)
