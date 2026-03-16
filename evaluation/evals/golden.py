"""Compare each case of a run of je-understanding with the case's golden answer, stage by stage:
golden/golden.json in the case's folder, written by evaluation/forward/golden_understanding.py.

understanding.py checks that an answer follows the prompt's rules and agrees with the answer key.
This compares the answer with what the golden answer has at each step of the prompt, so a
difference shows at the step where it starts. Code compares everything; no model does. Run from
evaluation/evals/:

    task eval:golden -- ../../runs/<record>

The comparisons:

- stage 1: rows: each row of `source_patterns` is under the golden prior stream;
- stage 1: grouping: the rows are grouped as in the golden streams, whatever their ids;
- stage 1: fields: each golden stream's `activity`, `accounts_fit` and `users_fit`;
- stage 1: unexpected users: each golden stream's `unexpected_source_users`;
- stage 2: threshold: the rows listed in `changes`;
- stage 2: coverage, covered_by: those of each changed row;
- stage 2: corroborate_with: there exactly when `covered_by` has a known event in the golden answer;
- stage 3: needed: each golden question has a question of its own that names its `required` refs;
- stage 3: topic, assertion, ask: those of each golden question's question;
- stage 3: nothing extra: every other question is on the refs of a golden question;
- stage 4: not_assessed: each topic the golden answer lists has a line with one of its words. A
  loose check: a word can be in a line about something else.

It doesn't read the wording of notes and questions: read them beside the golden answer's.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml
from artifacts import CaseRef, Invalid, SchemaRef, SystemRef

from runner import files
from streams import Result
from understanding import PHASE, SYSTEM, output_schema, read_answer


def result(name: str, problems: list[str], fine: str) -> Result:
    return Result(name, not problems, "; ".join(problems) or fine)


# Stage 1


def stage1(answer: dict[str, Any], golden: dict[str, Any]) -> list[Result]:
    """The streams of the answer against the golden streams. A golden stream is set against the
    answer's stream that holds its first row."""
    rows, streams = golden["rows"], golden["streams"]
    holding = {sp: s for s in answer["streams"] for sp in s["source_patterns"]}
    results = []

    problems = [
        f"{r['source_pattern']} is under {holding[r['source_pattern']]['prior_stream']}, golden {r['prior_stream']}"
        for r in rows
        if r["source_pattern"] in holding and holding[r["source_pattern"]]["prior_stream"] != r["prior_stream"]
    ]
    problems += [f"{r['source_pattern']} is in no stream" for r in rows if r["source_pattern"] not in holding]
    results.append(result("stage 1: rows", problems, f"{len(rows)} rows under the golden prior streams"))

    wanted = [s["source_patterns"] for s in streams]
    found = [s["source_patterns"] for s in answer["streams"]]
    problems = [f"no stream is {'+'.join(g)}" for g in wanted if g not in found]
    problems += [f"stream {'+'.join(f)} is not golden" for f in found if f not in wanted]
    if not problems and found != wanted:
        problems.append("the streams are in another order")
    results.append(result("stage 1: grouping", problems, f"{len(wanted)} streams grouped as golden"))

    fields, unexpected = [], []
    for g in streams:
        a = holding.get(g["source_patterns"][0])
        if a is None:
            continue
        name = f"{g['id']} ({g['source_patterns'][0]})"
        fields += [
            f"{name} {field} is {a[field]}, golden {g[field]}"
            for field in ("activity", "accounts_fit", "users_fit")
            if a[field] != g[field]
        ]
        if sorted(a["unexpected_source_users"]) != sorted(g["unexpected_source_users"]):
            unexpected.append(f"{name} has {a['unexpected_source_users']}, golden {g['unexpected_source_users']}")
    results.append(result("stage 1: fields", fields, "activity, accounts_fit and users_fit as golden"))
    results.append(result("stage 1: unexpected users", unexpected, "unexpected_source_users as golden"))
    return results


# Stage 2


def stage2(answer: dict[str, Any], golden: dict[str, Any]) -> list[Result]:
    """The changes of the answer against the golden threshold test and coverage."""
    wanted = [t["source_pattern"] for t in golden["threshold_test"] if t["at_or_over_threshold"]]
    listed = [c["source_pattern"] for c in answer["changes"]]
    problems = [f"{sp} is not listed" for sp in wanted if sp not in listed]
    problems += [f"{sp} is listed, golden is not" for sp in listed if sp not in wanted]
    results = [result("stage 2: threshold", problems, f"{', '.join(wanted)} listed")]

    by_row = {c["source_pattern"]: c for c in answer["changes"]}
    coverage, covered_by, corroborate = [], [], []
    for g in golden["coverage"]:
        sp, a = g["source_pattern"], by_row.get(g["source_pattern"])
        if a is None:
            continue
        if a["coverage"] != g["coverage"]:
            coverage.append(f"{sp} is {a['coverage']}, golden {g['coverage']}")
        if sorted(a["covered_by"]) != sorted(g["covered_by"]):
            covered_by.append(f"{sp} has {a['covered_by']}, golden {g['covered_by']}")
        if (a["corroborate_with"] is not None) != g["corroborate_with_needed"]:
            corroborate.append(f"{sp} {'has none' if g['corroborate_with_needed'] else 'has one, golden has none'}")
    results.append(result("stage 2: coverage", coverage, "coverage as golden"))
    results.append(result("stage 2: covered_by", covered_by, "covered_by as golden"))
    results.append(result("stage 2: corroborate_with", corroborate, "corroborate_with where golden has one"))
    return results


# Stage 3


def assign(needed: list[dict[str, Any]], questions: list[dict[str, Any]]) -> tuple[dict[int, int], list[list[int]]]:
    """Each golden question, by index, given a question of the answer of its own that names its
    `required` refs, as many as can be (a matching by augmenting paths); and each golden question's
    candidates. A candidate with the golden topic is tried first."""
    candidates = [
        sorted(
            (j for j, q in enumerate(questions) if set(t["required"]) <= set(q["about"])),
            key=lambda j, t=t: questions[j]["topic"] != t["topic"],
        )
        for t in needed
    ]
    owner: dict[int, int] = {}  # a question of the answer -> the golden question it answers

    def place(i: int, seen: set[int]) -> bool:
        for j in candidates[i]:
            if j not in seen:
                seen.add(j)
                if j not in owner or place(owner[j], seen):
                    owner[j] = i
                    return True
        return False

    for i in range(len(needed)):
        place(i, set())
    return {i: j for j, i in owner.items()}, candidates


def stage3(answer: dict[str, Any], golden: dict[str, Any]) -> list[Result]:
    """The questions of the answer against the golden questions."""
    needed, questions = golden["needed"], answer["questions"]
    assigned, candidates = assign(needed, questions)
    problems = [
        f"{'+'.join(t['required'])} ({t['reason']}): "
        + ("its questions are taken by other golden questions" if candidates[i] else "no question")
        for i, t in enumerate(needed)
        if i not in assigned
    ]
    results = [result("stage 3: needed", problems, f"each of the {len(needed)} golden questions has its own")]
    for field in ("topic", "assertion", "ask"):
        problems = [
            f"{'+'.join(needed[i]['required'])} has {questions[j][field]}, golden {needed[i][field]}"
            for i, j in sorted(assigned.items())
            if questions[j][field] != needed[i][field]
        ]
        results.append(result(f"stage 3: {field}", problems, f"{field} as golden"))
    on_golden = {j for found in candidates for j in found}
    extra = [q for j, q in enumerate(questions) if j not in on_golden]
    problems = [f"a question on {'+'.join(q['about'])}" for q in extra]
    problems += [
        f"golden has none on {n['ref']}: {n['why']}"
        for n in golden["not_needed"]
        if any(n["ref"] in q["about"] for q in extra)
    ]
    results.append(result("stage 3: nothing extra", problems, f"{len(questions)} questions, all on golden refs"))
    return results


# Stage 4


def stage4(answer: dict[str, Any], golden: dict[str, Any]) -> list[Result]:
    """Each topic `not_assessed` must cover, looked for by its words."""
    lines = [line.lower() for line in answer["not_assessed"]]
    problems = [
        f"nothing on {topic['topic']} ({' / '.join(topic['words'])})"
        for topic in golden["must_cover"]
        if not any(word in line for word in topic["words"] for line in lines)
    ]
    return [result("stage 4: not_assessed", problems, f"each of the {len(golden['must_cover'])} topics named")]


def compare(answer: dict[str, Any], golden: dict[str, Any]) -> list[Result]:
    """Every comparison of one case's answer with its golden answer (golden.json)."""
    return [
        *stage1(answer, golden["stage1_streams"]),
        *stage2(answer, golden["stage2_changes"]),
        *stage3(answer, golden["stage3_questions"]),
        *stage4(answer, golden["stage4_not_assessed"]),
    ]


# The run


def compare_case(record: Path, output: SchemaRef, case: CaseRef, folder: Path) -> list[Result]:
    """One case of the run whose record is in `record`, compared with its golden answer. `folder` is
    the case's version folder. A case with no golden answer, or one for another output schema than
    `output`, has one result, `golden`; an answer not in the format has one failed result,
    `format`."""
    golden_file = folder / "golden/golden.json"
    if not golden_file.exists():
        return [Result("golden", True, "none: the case has no golden answer")]
    golden = json.loads(golden_file.read_text())
    if SchemaRef.parse(golden["output"]) != output:
        return [Result("golden", False, f"the golden answer is {golden['output']}, the run's {output}")]
    try:
        answer = read_answer((record / str(case) / f"{PHASE}.json").read_text(), output)
    except (Invalid, FileNotFoundError) as e:
        return [Result("format", False, str(e))]
    reviewed = f"reviewed by {golden['reviewed_by']}" if golden["reviewed_by"] else "not reviewed yet"
    return [Result("golden", True, f"{golden['system']}, {reviewed}"), *compare(answer, golden)]


def compare_record(record: Path) -> dict[CaseRef, list[Result]]:
    """Each case of the run whose record is in `record`, compared with its golden answer, with the
    cases of environments/local.yaml."""
    run = yaml.safe_load((record / "run.yaml").read_text())
    system = SystemRef.parse(run["sut"]["system"])
    if system.name != SYSTEM:
        raise Invalid(f"{record} is a run of {system}, not of {SYSTEM}")
    return {
        case: compare_case(record, output_schema(system), case, files.local().path(case))
        for case in (CaseRef.parse(text) for text in run["cases"])
    }


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: task eval:golden -- <record folder, such as ../../runs/my-run>", file=sys.stderr)
        return 2
    failed = 0
    for case, results in compare_record(Path(argv[0])).items():
        print(case)
        for r in results:
            print(f"  {'pass' if r.passed else 'FAIL'}  {r.check}: {r.detail}")
        failed += sum(not r.passed for r in results)
        print(f"  {sum(r.passed for r in results)} of {len(results)} comparisons pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
