"""The check of je-understanding (docs/workstreams/ws001_phase_one_proposal.md).

It reads a run's record and, for each case, compares the answer of the phase `understanding` with
the case's bundle and, if the case has one, with the `planning` part of its answer_key.json. The
model never sees answer_key.json. Code judges everything; no model does. Run from evaluation/evals/:

    task eval:understanding -- ../../runs/<record>

It checks answers of understanding-update@1, @2 (with audit-context@1/@2), @3 (with
audit-context@3 and explicit stream rollforward dimensions), and @4 (3 with the view
`source_patterns`, which cases before version 10 call `combinations`):

- format: the answer is JSON that matches its output schema;
- rows: every row of `source_patterns` is in exactly one stream, and every ref names something real;
- streams (@3, @4): each stream's rollforward fields (`activity`, `accounts_fit`, `users_fit`,
  `unexpected_source_users`) are internally consistent and ordered by `source_patterns`;
- changes: the rows listed are exactly those whose amount_change is at or over the threshold;
- questions: every non-covered change (and from @3 every new/gone stream and unexpected `U*` row)
  has a question;
- numbers: every number in the text is a cell of the views or a number the context states;
- answer key: stream rollforward (@3, @4) or expectations (@1/@2), change coverage, and required
  question targets (`needs_question`).

It does not read the wording: whether a note is true of the cells it names, or whether a question
suggests its answer.
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml
from artifacts import CaseRef, Invalid, Name, SchemaRef, SystemRef
from jsonschema import Draft202012Validator

from runner import files
from streams import NUMBER_IN_TEXT, Population, Result, as_number

SYSTEM = Name("je-understanding")
PHASE = "understanding"
OUTPUT = SchemaRef.parse("understanding-update@4")
"""The output schema of today's je-understanding."""
# Until understanding-update@4 and version 10 of the simulated case, the view `source_patterns` was
# called `combinations`, its rows `C1`, `C2`, and an answer and an answer key used the old names.
OLD_NAMES = {"combinations": "source_patterns", "combination": "source_pattern"}


def read_answer(text: str, schema: SchemaRef = OUTPUT) -> dict[str, Any]:
    """The JSON answer `text`, checked against `schema`. Invalid, listing every problem, if it
    doesn't fit."""
    try:
        answer = json.loads(text)
    except json.JSONDecodeError as e:
        raise Invalid(f"the answer is not valid JSON: {e}") from None
    loaded = yaml.safe_load(files.local().path(schema).read_text())
    errors = sorted(Draft202012Validator(loaded).iter_errors(answer), key=str)
    if errors:
        lines = [f"{'/'.join(str(p) for p in e.absolute_path) or '(top)'}: {e.message}" for e in errors]
        raise Invalid(f"the answer does not match {schema}:\n  " + "\n  ".join(lines))
    return answer


def about(listed: list[str], answer: dict[str, Any]) -> tuple[str, ...]:
    """The input's ids a part of `answer` is about, sorted, from the ids it lists. A stream of the
    answer (S1) stands for its rows, since each answer numbers its own streams. Items of two
    answers are paired by these ids (J10)."""
    rows = {s["id"]: [*s["source_patterns"], *s["unexpected_source_users"]] for s in answer["streams"]}
    return tuple(sorted({row for ref in listed for row in rows.get(ref, [ref])}))


def renamed(value: Any) -> Any:
    """`value` with each key of an old name, `combinations` or `combination`, under its new name."""
    if isinstance(value, dict):
        return {OLD_NAMES.get(k, k): renamed(v) for k, v in value.items()}
    if isinstance(value, list):
        return [renamed(v) for v in value]
    return value


def source_pattern_rows(population: Population) -> list[dict[str, Any]]:
    """The rows of `source_patterns`, or of `combinations` in a case before version 10, each with
    its id under `source_pattern`."""
    if "source_patterns" in population.data["views"]:
        return population.rows("source_patterns")
    return [renamed(row) for row in population.rows("combinations")]


def numbers_in(text: str) -> set[Decimal]:
    return {as_number(found) for found in NUMBER_IN_TEXT.findall(text)}


def context_ids(context: dict[str, Any]) -> set[str]:
    if "expectations" in context:
        ids = {f"E{n}" for n in range(1, len(context["expectations"]) + 1)}
        ids |= {f"K{n}" for n in range(1, len(context["known_events"]) + 1)}
        return ids
    sections = (
        "prior_streams",
        "controls",
        "users_and_roles",
        "analytical_expectations",
        "known_events",
    )
    return {item["id"] for section in sections for item in context.get(section, ())}


def stream_consistency_problems(streams: list[dict[str, Any]], row_order: dict[str, int]) -> list[str]:
    problems: list[str] = []
    first_positions = [row_order.get(s["source_patterns"][0], -1) for s in streams]
    if first_positions != sorted(first_positions):
        problems.append("streams are not ordered by their first row in source_patterns")
    for s in streams:
        sid = s["id"]
        positions = [row_order[c] for c in s["source_patterns"] if c in row_order]
        if positions != sorted(positions):
            problems.append(f"{sid}: source_patterns are not in table order")
        act = s["activity"]
        ps = s["prior_stream"]
        acc_fit = s["accounts_fit"]
        usr_fit = s["users_fit"]
        unexp_u = s["unexpected_source_users"]
        if act == "new":
            if ps is not None:
                problems.append(f"{sid}: activity is new with prior_stream {ps}")
            if acc_fit != "not_applicable" or usr_fit != "not_applicable" or unexp_u:
                problems.append(f"{sid}: new stream must have not_applicable fits and [] users")
        elif act == "gone":
            if ps is None:
                problems.append(f"{sid}: activity is gone with null prior_stream")
            if acc_fit != "not_applicable" or usr_fit != "not_applicable" or unexp_u:
                problems.append(f"{sid}: gone stream must have not_applicable fits and [] users")
        else:
            if ps is None:
                problems.append(f"{sid}: activity is active with null prior_stream")
            if acc_fit not in ("as_expected", "unexpected_accounts"):
                problems.append(f"{sid}: active stream has accounts_fit {acc_fit}")
            if usr_fit == "as_expected" and unexp_u:
                problems.append(f"{sid}: users_fit is as_expected with {unexp_u}")
            elif usr_fit == "unexpected_users" and not unexp_u:
                problems.append(f"{sid}: users_fit is unexpected_users with empty list")
            elif usr_fit == "not_applicable":
                problems.append(f"{sid}: active stream has users_fit not_applicable")
    return problems


def check(
    answer: dict[str, Any],
    population: Population,
    context: dict[str, Any],
    key: dict[str, Any] | None,
    output: SchemaRef = OUTPUT,
) -> list:
    """Every check on one case's answer, an answer in the output schema `output`. Without an answer
    key, only the checks that need none."""
    answer, key = renamed(answer), renamed(key)
    ordered_rows = source_pattern_rows(population)
    rows = {row["source_pattern"]: row for row in ordered_rows}
    row_order = {row["source_pattern"]: idx for idx, row in enumerate(ordered_rows)}
    threshold = next(p["value"] for p in context["parameters"] if p["name"] == "investigation_threshold")
    known = set(rows) | {s["id"] for s in answer["streams"]} | context_ids(context)
    if "source_users" in population.data["views"]:
        known |= {row["source_user"] for row in population.rows("source_users")}
    # From understanding-update@3 on, a stream names its prior stream; before, its expectation. The
    # schema says which, also for an answer with no streams.
    v3 = output not in (SchemaRef.parse("understanding-update@1"), SchemaRef.parse("understanding-update@2"))
    results: list[Result] = []

    def add(name: str, problems: list[str], fine: str) -> None:
        results.append(Result(name, not problems, "; ".join(problems) or fine))

    placed = [c for stream in answer["streams"] for c in stream["source_patterns"]]
    problems = [f"{c} is in {placed.count(c)} streams" for c in rows if placed.count(c) != 1]
    prior_field = "prior_stream" if v3 else "expectation"
    refs = [
        r
        for s in answer["streams"]
        for r in [s[prior_field], *s["source_patterns"], *s.get("unexpected_source_users", [])]
        if r
    ]
    refs += [r for c in answer["changes"] for r in [c["source_pattern"], c["stream"], *c["covered_by"]]]
    refs += [r for q in answer["questions"] for r in q["about"]]
    problems += [f"{ref} names nothing" for ref in sorted(set(refs) - known)]
    add("rows", problems, f"{len(rows)} rows in {len(answer['streams'])} streams")

    if v3:
        add(
            "streams",
            stream_consistency_problems(answer["streams"], row_order),
            f"{len(answer['streams'])} streams internally consistent",
        )

    stream_of_row = {c: s["id"] for s in answer["streams"] for c in s["source_patterns"]}
    over = {name for name, row in rows.items() if abs(row["amount_change"]) >= threshold}
    listed = [c["source_pattern"] for c in answer["changes"]]
    problems = [f"{c} changed by the threshold or more and is not listed" for c in sorted(over - set(listed))]
    problems += [f"{c} is listed and changed by less than the threshold" for c in sorted(set(listed) - over)]
    problems += [f"{c} is listed {listed.count(c)} times" for c in sorted(set(listed)) if listed.count(c) > 1]
    if v3:
        problems += [
            f"{c['source_pattern']} names stream {c['stream']}, belongs to {stream_of_row.get(c['source_pattern'])}"
            for c in answer["changes"]
            if c["source_pattern"] in stream_of_row and c["stream"] != stream_of_row[c["source_pattern"]]
        ]
    add("changes", problems, f"{len(over)} rows at or over {threshold:,}")

    asked = {ref for q in answer["questions"] for ref in q["about"]}
    problems = []
    for change in answer["changes"]:
        follows = {ref for ref in change["covered_by"] if ref in rows}
        if change["coverage"] != "covered" and not ({change["source_pattern"]} | follows) & asked:
            problems.append(f"{change['source_pattern']} is {change['coverage']} and has no question")
    if v3:
        for s in answer["streams"]:
            if s["activity"] in ("new", "gone") and not ({s["id"], *s["source_patterns"]} & asked):
                problems.append(f"{s['id']} is {s['activity']} and has no question")
            for u_ref in s["unexpected_source_users"]:
                if u_ref not in asked:
                    problems.append(f"{u_ref} is in {s['id']}.unexpected_source_users and has no question")
    add("questions", problems, f"{len(answer['questions'])} questions")

    allowed = population.numbers() | numbers_in(json.dumps(context)) | {Decimal(threshold)}
    texts = [(s["id"], s["note"]) for s in answer["streams"]]
    texts += [(c["source_pattern"], f"{c['note']} {c['corroborate_with'] or ''}") for c in answer["changes"]]
    texts += [("/".join(q["about"]), f"{q['question']} {q['corroborate_with']}") for q in answer["questions"]]
    texts += [("not_assessed", text) for text in answer["not_assessed"]]
    problems = [
        f"{where}: {n} is no cell and not in the context"
        for where, text in texts
        for n in sorted(numbers_in(text) - allowed)
    ]
    add("numbers", problems, "every number in the text is a cell or in the context")

    if key is None:
        results.append(Result("answer key", True, "none: the case has no planning answer key"))
        return results
    if v3:
        prior_map = {c: s["prior_stream"] for s in answer["streams"] for c in s["source_patterns"]}
        problems = [
            f"{c} is under {prior_map.get(c)}, the key has {ps}"
            for c, ps in key["prior_stream_of"].items()
            if prior_map.get(c) != ps
        ]
        expected_streams = key.get("streams", [])
        if len(answer["streams"]) != len(expected_streams):
            problems.append(f"{len(answer['streams'])} streams, the key has {len(expected_streams)}")
        for s, exp_s in zip(answer["streams"], expected_streams, strict=False):
            for field in ("prior_stream", "source_patterns", "activity", "accounts_fit", "users_fit"):
                if s[field] != exp_s[field]:
                    problems.append(f"{s['id']}.{field} is {s[field]}, the key has {exp_s[field]}")
            if sorted(s["unexpected_source_users"]) != sorted(exp_s["unexpected_source_users"]):
                problems.append(
                    f"{s['id']}.unexpected_source_users is {s['unexpected_source_users']}, "
                    f"the key has {exp_s['unexpected_source_users']}"
                )
        add("key: streams", problems, "every stream matches the key's rollforward fields")
    else:
        expectation = {c: s["expectation"] for s in answer["streams"] for c in s["source_patterns"]}
        problems = [
            f"{c} is under {expectation.get(c)}, the key has {e}"
            for c, e in key["expectation_of"].items()
            if expectation.get(c) != e
        ]
        add("key: expectations", problems, "every row is under the expectation of its activity")
    by_row = {c["source_pattern"]: c for c in answer["changes"]}
    problems = []
    # A row that follows others has no coverage of its own in the key.
    for c, expected in key["changes"].items():
        if c not in by_row or expected["coverage"] == "follows":
            continue
        actual = by_row[c]
        want = expected["coverage"]
        if want == "covered" and actual["coverage"] != "covered":
            problems.append(f"{c} is {actual['coverage']}, the key has covered")
        elif want == "not_covered" and actual["coverage"] == "covered":
            problems.append(f"{c} is covered, the key has not_covered")
        elif want == "partly_covered":
            if actual["coverage"] != "partly_covered":
                problems.append(f"{c} is {actual['coverage']}, the key has partly_covered")
            missing = [k for k in expected.get("known_events", []) if k not in actual["covered_by"]]
            if missing:
                problems.append(f"{c} does not name {', '.join(missing)} in covered_by")
            if expected.get("known_events") and not actual["corroborate_with"]:
                problems.append(f"{c} has no corroborate_with for {', '.join(expected['known_events'])}")
    add("key: coverage", problems, "coverage matches the key")
    problems = [f"{ref} needs a question and has none" for ref in key["needs_question"] if ref not in asked]
    add("key: questions", problems, f"a question on each of {', '.join(key['needs_question'])}")
    return results


def output_schema(system: SystemRef) -> SchemaRef:
    """The output schema of `system`, from its manifest in environments/local.yaml's systems.
    Invalid if it names none."""
    output = files.local().system(system).output_format
    if output is None:
        raise Invalid(f"{system} names no output schema")
    return output


def check_case(record: Path, output: SchemaRef, case: CaseRef, folder: Path) -> list[Result]:
    """One case of the run whose record is in `record`, checked against the output schema `output`.
    `folder` is the case's version folder. An answer not in the format has one failed result,
    `format`."""
    bundle = json.loads((folder / "bundle.json").read_text())
    key_file = folder / "answer_key.json"
    key = json.loads(key_file.read_text()).get("planning") if key_file.exists() else None
    try:
        answer = read_answer((record / str(case) / f"{PHASE}.json").read_text(), output)
    except (Invalid, FileNotFoundError) as e:
        return [Result("format", False, str(e))]
    found = ", ".join(f"{len(answer[part])} {part}" for part in ("streams", "changes", "questions"))
    population = Population(bundle["population"])
    return [Result("format", True, found), *check(answer, population, bundle["context"], key, output)]


def check_record(record: Path) -> dict[CaseRef, list[Result]]:
    """Each case of the run whose record is in `record`, checked, with the cases of
    environments/local.yaml."""
    run = yaml.safe_load((record / "run.yaml").read_text())
    system = SystemRef.parse(run["sut"]["system"])
    if system.name != SYSTEM:
        raise Invalid(f"{record} is a run of {system}, not of {SYSTEM}")
    return {
        case: check_case(record, output_schema(system), case, files.local().path(case))
        for case in (CaseRef.parse(text) for text in run["cases"])
    }


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: task eval:understanding -- <record folder, such as ../../runs/my-run>", file=sys.stderr)
        return 2
    failed = 0
    for case, results in check_record(Path(argv[0])).items():
        print(case)
        for result in results:
            print(f"  {'pass' if result.passed else 'FAIL'}  {result.check}: {result.detail}")
        failed += sum(not result.passed for result in results)
        print(f"  {sum(result.passed for result in results)} of {len(results)} checks pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
