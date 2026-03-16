"""The check of the transaction streams system, je-streams
(docs/workstreams/ws001_transaction_streams.md).

It reads a run's record and, for each case, compares the answer of the phase `streams` with the
case's population and, if the case has one, with its events.yaml. The events.yaml is the answer
key, which the model never sees. Code judges everything; no model does. Run from evaluation/evals/:

    task eval:streams -- ../../runs/<record>

It reads the answers of every version of je-streams, which come in five formats. In je-streams@1.0
the answer is a Markdown table, and the statuses are recurring, started and stopped. In
je-streams@2.0 and 2.1 it is JSON that matches transaction-streams@1; the statuses are unchanged,
changed, started and stopped, and a source can have several streams. In je-streams@3.0 it is JSON
that matches transaction-streams@2, which adds the debit or credit direction, inference_notes, more
reasons for a question, and ISA 315 audit_focus tags. From je-streams@3.1 on (prompts streams@3.1
and 3.2) it is JSON that matches transaction-streams@3: a question asks one thing and has one topic,
at most one assertion, the role to ask, and what would corroborate the answer. For these answers the
check also ties the streams out to the views. From je-streams@3.4 on (prompt streams@3.3) it is JSON
that matches transaction-streams@4, where a stream's `preparer` is named `posting_user`; its cases
(je-population@3) name the view `posting_users`, and the tie-out reads whichever the case has.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal, get_args

import yaml
from artifacts import CaseRef, Invalid, Name, SchemaRef, SystemRef, Version, read
from jsonschema import Draft202012Validator

from runner import files

REPO = Path(__file__).resolve().parents[2]
# The types of a case's events.yaml live in evaluation/forward/, with the script that builds cases
# from them.
sys.path.insert(0, str(REPO / "evaluation/forward"))
from case_events import AuditFocus, Event, Events  # noqa: E402

SYSTEM = Name("je-streams")
PHASE = "streams"
SCHEMAS = {
    2: SchemaRef.parse("transaction-streams@1"),
    3: SchemaRef.parse("transaction-streams@2"),
    4: SchemaRef.parse("transaction-streams@3"),
    5: SchemaRef.parse("transaction-streams@4"),
}
"""Answer version -> the output schema of its answers. Version 2 is je-streams@2.x,
3 is je-streams@3.0, 4 is je-streams@3.1 to 3.3, and 5 is je-streams@3.4 and later."""
AnswerVersion = Literal[1, 2, 3, 4, 5]
MAX_QUESTIONS = 4
"""The most questions streams@3.1 and 3.2 allow on one stream."""

Month = Literal["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS: tuple[Month, ...] = get_args(Month)
StatusV1 = Literal["recurring", "started", "stopped"]
STATUSES_V1: tuple[StatusV1, ...] = get_args(StatusV1)
StatusV2 = Literal["unchanged", "changed", "started", "stopped"]
STATUSES_V2: tuple[StatusV2, ...] = get_args(StatusV2)
Status = StatusV1 | StatusV2
TotalsView = Literal["sources", "posting_patterns"]
Direction = Literal["debit", "credit"]
FOCUS_IN_3_1: dict[AuditFocus, str] = {
    "process_and_controls": "process_and_controls",
    "period_change": "reason_for_change",
    "accrual_reversal": "related_stream",
    "cutoff": "cutoff",
    "classification": "classification",
    "completeness": "completeness",
}
"""An event's `audit_focus` in events.yaml -> the `topic` or `assertion` that a question of
streams@3.1 or 3.2 names for it."""

NUMBER = r"\d{1,3}(?:,\d{3})+|\d+"
"""A number as a cell holds it: digits, with or without thousands separators."""
NUMBER_IN_TEXT = re.compile(rf"(?<![\w.,-])(?:{NUMBER})(?![\w-])")
"""A number in prose. Digits inside a word (S3, FY25, P1, JE-250452) are identifiers or
periods, not numbers."""


def as_number(text: str) -> Decimal:
    return Decimal(text.replace(",", ""))


# The case: its population, and its events where it has them


@dataclass(frozen=True)
class Population:
    """A case's population (je-population@1), as its bundle.json holds it. The run checked it
    against the schema."""

    data: dict[str, Any]

    @property
    def current(self) -> str:
        return self.data["scope"]["current_period"]

    @property
    def prior(self) -> str:
        return self.data["scope"]["prior_period"]

    def rows(self, view: str) -> list[dict[str, Any]]:
        """Each row of a view, as column name -> value."""
        table = self.data["views"][view]
        names = [column["name"] for column in table["columns"]]
        return [dict(zip(names, row, strict=True)) for row in table["rows"]]

    def row(self, view: str, key: str) -> dict[str, Any] | None:
        """The row of `view` whose value in the view's dimension is `key`; None if there is none."""
        dimension = self.data["views"][view]["dimension"]
        return next((row for row in self.rows(view) if row[dimension] == key), None)

    def numbers(self) -> set[Decimal]:
        """Every amount and count the views hold."""
        found: set[Decimal] = set()
        for view, table in self.data["views"].items():
            counted = [c["name"] for c in table["columns"] if c["kind"] in ("amount", "count")]
            for row in self.rows(view):
                found.update(Decimal(row[name]) for name in counted if row[name] is not None)
        return found


@dataclass(frozen=True)
class Expected:
    """The stream an event should be found as: its rows in the views, its direction, months,
    status, and audit focus."""

    event: str
    source: str
    posting_user: str
    other_side_account: str
    posting_pattern: str | None
    """None when no row of `posting_patterns` has the event's accounts."""
    direction: Direction
    totals_view: TotalsView
    months: dict[str, frozenset[Month]]
    """Period -> the months it posted in."""
    status_v1: StatusV1
    status_v2: StatusV2
    audit_focus: tuple[AuditFocus, ...] = ()


def expected(events: Events, event: Event, population: Population) -> Expected:
    """What the answer should say of `event`. It's worked out the same way `view` in
    evaluation/forward/je_population.py adds up a case's postings."""
    period_of = {year: period for period, year in events.years.items()}
    months: dict[str, set[Month]] = {events.current_period: set(), events.prior_period: set()}
    counts: dict[str, int] = {events.current_period: 0, events.prior_period: 0}
    for date in event.posted_on:
        p = period_of[date.year]
        months[p].add(MONTHS[date.month - 1])
        counts[p] += 1
    direction: Direction = "debit" if event.debit == events.account else "credit"
    other_side = event.credit if direction == "debit" else event.debit
    pattern = f"Dr {event.debit} / Cr {event.credit}"
    posting_pattern = next(
        (r["posting_pattern"] for r in population.rows("posting_patterns") if r["accounts"] == pattern), None
    )
    same_source = sum(1 for e in events.events if e.source == event.source)
    totals_view: TotalsView = "posting_patterns" if same_source > 1 else "sources"
    c_p, p_p = events.current_period, events.prior_period
    now, before = months[c_p], months[p_p]
    status_v1: StatusV1 = "recurring" if now and before else "started" if now else "stopped"
    if now and before:
        same_total = counts[c_p] * event.amount_in(c_p) == counts[p_p] * event.amount_in(p_p)
        same_count = counts[c_p] == counts[p_p]
        status_v2: StatusV2 = "unchanged" if same_total and same_count else "changed"
    else:
        status_v2 = "started" if now else "stopped"
    return Expected(
        event.id,
        event.source,
        event.posting_user,
        other_side,
        posting_pattern,
        direction,
        totals_view,
        {period: frozenset(found) for period, found in months.items()},
        status_v1,
        status_v2,
        event.audit_focus,
    )


# The answer


@dataclass(frozen=True)
class Stream:
    """One stream of the answer: from a Markdown answer (version 1) or a JSON one (version 2 on)."""

    id: str
    source: str
    posting_user: str
    """`preparer` in the answers of versions 1 to 4."""
    other_side_account: str
    posting_pattern: str
    totals_view: TotalsView
    months: dict[str, frozenset[Month]]
    """Period -> the months the answer says the stream posts in."""
    amounts: dict[str, Decimal | None]
    """Period -> the amount, None when empty."""
    entries: dict[str, Decimal | None]
    """Period -> the count of entries, None when empty."""
    status: Status
    linked_by: str
    """`linked_by` in versions 1 and 2, or concise `inference_notes` from version 3 on."""
    direction: Direction | None = None


@dataclass(frozen=True)
class Question:
    """One question for the client. `related_streams` and `audit_focus` come with streams@3.0.
    streams@3.1 replaces `audit_focus` with one `topic` and at most one `assertion`, and it adds
    `corroborate_with`."""

    stream: str
    text: str
    related_streams: tuple[str, ...] = ()
    audit_focus: tuple[AuditFocus, ...] = ()
    topic: str | None = None
    assertion: str | None = None
    corroborate_with: str = ""


@dataclass(frozen=True)
class Answer:
    """The answer of the phase `streams`, read from streams@1.0, 2.0/2.1, 3.0, 3.1 and 3.2, or 3.3,
    which are versions 1 to 5."""

    streams: tuple[Stream, ...]
    questions: tuple[Question, ...]
    version: AnswerVersion = 1


def columns(current: str, prior: str) -> list[str]:
    """The columns of the table of streams, for a case's two periods."""
    c, p = current.lower(), prior.lower()
    return [
        "stream", "source", "preparer", "other_side_account", "posting_pattern", f"months_{c}", f"months_{p}",
        f"amount_{c}", f"amount_{p}", f"entries_{c}", f"entries_{p}", "status", "linked_by",
    ]  # fmt: skip


def read_answer(text: str, current: str, prior: str) -> Answer:
    """The answer `text`, read as an Answer. Invalid, listing every problem, if the text isn't
    in the prompt's format."""
    problems: list[str] = []
    sections = _sections(text)
    for heading in ("Streams", "Questions for the client"):
        if heading not in sections:
            problems.append(f"no section '## {heading}'")
    if problems:
        raise Invalid("the answer is not in the format of streams@1.0:\n  " + "\n  ".join(problems))

    table = [_cells(line) for line in sections["Streams"] if line.startswith("|")]
    table = [cells for cells in table if not all(re.fullmatch(r":?-+:?", cell) for cell in cells)]
    want = columns(current, prior)
    if not table or table[0] != want:
        problems.append(f"the table's columns are {table[0] if table else 'missing'}, not {want}")
        raise Invalid("the answer is not in the format of streams@1.0:\n  " + "\n  ".join(problems))
    streams = []
    for cells in table[1:]:
        if len(cells) != len(want):
            problems.append(f"row {cells[0]}: {len(cells)} cells, not {len(want)}")
            continue
        stream = _stream(dict(zip(want, cells, strict=True)), current, prior, problems)
        if stream is not None:
            streams.append(stream)

    questions = []
    for line in (line for line in sections["Questions for the client"] if line.strip()):
        found = re.fullmatch(r"- (S\d+): (.+)", line.strip())
        if found is None:
            problems.append(f"a question that doesn't start with '- S<n>: ': {line.strip()!r}")
        else:
            questions.append(Question(found[1], found[2]))
    if problems:
        raise Invalid("the answer is not in the format of streams@1.0:\n  " + "\n  ".join(problems))
    return Answer(tuple(streams), tuple(questions))


def _sections(text: str) -> dict[str, list[str]]:
    """Heading of each '## ' section -> its lines."""
    sections: dict[str, list[str]] = {}
    lines: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            lines = sections.setdefault(line[3:].strip(), [])
        elif lines is not None:
            lines.append(line)
    return sections


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _stream(row: dict[str, str], current: str, prior: str, problems: list[str]) -> Stream | None:
    """One row of the table, read as a Stream. None if a cell can't be read; its problems are
    then added to `problems`."""
    found: list[str] = []
    months: dict[str, frozenset[Month]] = {}
    amounts: dict[str, Decimal | None] = {}
    entries: dict[str, Decimal | None] = {}
    for period in (current, prior):
        p = period.lower()
        months[period] = _months(row[f"months_{p}"], found)
        amounts[period] = _number(row[f"amount_{p}"], found)
        entries[period] = _number(row[f"entries_{p}"], found)
    status = row["status"]
    if status not in STATUSES_V1:
        found.append(f"status {status!r} is none of {', '.join(STATUSES_V1)}")
    if not re.fullmatch(r"S\d+", row["stream"]):
        found.append(f"stream {row['stream']!r} is not S<n>")
    problems.extend(f"row {row['stream']}: {problem}" for problem in found)
    if found:
        return None
    return Stream(
        row["stream"],
        row["source"],
        row["preparer"],
        row["other_side_account"],
        row["posting_pattern"],
        "sources",
        months,
        amounts,
        entries,
        status,  # type: ignore[arg-type]  # checked against STATUSES_V1 above
        row["linked_by"],
    )


def read_json_answer(
    text: str,
    current: str,
    prior: str,
    schema: dict[str, Any] | None = None,
    version: Literal[2, 3, 4, 5] = 2,
) -> Answer:
    """The JSON answer `text`, validated against the schema of its version (SCHEMAS), then
    read as an Answer."""
    try:
        data = json.loads(text, parse_float=Decimal, parse_int=Decimal)
    except json.JSONDecodeError as e:
        raise Invalid(f"the answer is not valid JSON: {e}") from None
    output = SCHEMAS[version]
    loaded_schema = schema or yaml.safe_load(files.local().path(output).read_text())
    # jsonschema checks numbers against int and float, so validate the JSON parsed without Decimal.
    validator = Draft202012Validator(loaded_schema)
    raw = json.loads(text)
    errors = sorted(validator.iter_errors(raw), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [f"{'/'.join(str(p) for p in e.absolute_path) or '(top)'}: {e.message}" for e in errors]
        raise Invalid(f"the answer does not match {output}:\n  " + "\n  ".join(lines))
    seen: set[str] = set()
    duplicates: list[str] = []
    streams: list[Stream] = []
    for item in data["streams"]:
        sid = item["id"]
        if sid in seen:
            duplicates.append(f"duplicate stream id {sid!r}")
        seen.add(sid)
        months = {
            period: frozenset(MONTHS) if val == "all" else frozenset(val)
            for period, val in ((current, item["months"]["current"]), (prior, item["months"]["prior"]))
        }
        amounts = {current: item["amount"]["current"], prior: item["amount"]["prior"]}
        entries = {current: item["entries"]["current"], prior: item["entries"]["prior"]}
        notes = item["inference_notes"] if version >= 3 else item["linked_by"]
        direction: Direction | None = item["direction"] if version >= 3 else None
        streams.append(
            Stream(
                sid,
                item["source"],
                item["posting_user"] if version >= 5 else item["preparer"],
                item["other_side_account"],
                item["posting_pattern"],
                item["totals_view"],
                months,
                amounts,
                entries,
                item["status"],
                notes,
                direction,
            )
        )
    if duplicates:
        raise Invalid(f"the answer does not match {output}:\n  " + "\n  ".join(duplicates))
    questions = tuple(
        Question(
            q["stream"],
            q["question"],
            tuple(q.get("related_streams", ())),
            tuple(q.get("audit_focus", ())),
            q.get("topic"),
            q.get("assertion"),
            q.get("corroborate_with", ""),
        )
        for q in data["questions"]
    )
    return Answer(tuple(streams), questions, version=version)


def _months(cell: str, problems: list[str]) -> frozenset[Month]:
    if cell == "all":
        return frozenset(MONTHS)
    if cell == "none":
        return frozenset()
    named = [month.strip() for month in cell.split(",")]
    unknown = [month for month in named if month not in MONTHS]
    if unknown:
        problems.append(f"months {cell!r}: {', '.join(unknown)} not a month of trend")
    return frozenset(month for month in MONTHS if month in named)


def _number(cell: str, problems: list[str]) -> Decimal | None:
    if cell == "none":
        return None
    if not re.fullmatch(NUMBER, cell):
        problems.append(f"{cell!r} is not a number as a cell holds it, nor 'none'")
        return None
    return as_number(cell)


# The checks


@dataclass(frozen=True)
class Result:
    """One check on one case: whether it passed, and what it found."""

    check: str
    passed: bool
    detail: str


def check(answer: Answer, population: Population, events: Events | None) -> list[Result]:
    """Every check on one case's answer (docs/workstreams/ws001_transaction_streams.md, section 5,
    and docs/workstreams/ws001_prompt_refactor.md, section 6.3). Without events, only the checks
    that need no answer key."""
    results: list[Result] = []
    if events is not None:
        results += _against_events(answer, population, events)
    results += _numbers_in_table(answer, population)
    if answer.version >= 4:
        results += _tie_out(answer, population)
    results += _numbers_in_text(answer, population)
    results += _questions(answer)
    return results


def _against_events(answer: Answer, population: Population, events: Events) -> list[Result]:
    results: list[Result] = []
    source_counts: dict[str, int] = {}
    for e in events.events:
        source_counts[e.source] = source_counts.get(e.source, 0) + 1

    matched_ids: set[str] = set()
    for event in events.events:
        want = expected(events, event, population)
        multi = source_counts[want.source] > 1
        found = [
            s
            for s in answer.streams
            if s.source == want.source and (not multi or s.posting_pattern == want.posting_pattern)
        ]
        label = f"{want.event} ({want.source}/{want.posting_pattern})" if multi else f"{want.event} ({want.source})"
        ids = ", ".join(stream.id for stream in found) or "no stream"
        results.append(Result("event found once", len(found) == 1, f"{label}: {ids}"))
        if len(found) != 1:
            continue
        stream = found[0]
        matched_ids.add(stream.id)
        pairs: list[tuple[str, Any, Any]] = [
            ("posting_user", stream.posting_user, want.posting_user),
            ("other_side_account", stream.other_side_account, want.other_side_account),
            ("posting_pattern", stream.posting_pattern, want.posting_pattern),
        ]
        if answer.version >= 2:
            pairs.append(("totals_view", stream.totals_view, want.totals_view))
        if answer.version >= 3:
            pairs.append(("direction", stream.direction, want.direction))
        wrong = [f"{name} {got!r}, not {right!r}" for name, got, right in pairs if got != right]
        results.append(Result("rows", not wrong, f"{stream.id}: " + ("; ".join(wrong) or "all match")))
        wrong = [
            f"{period} {_shown(stream.months[period])}, not {_shown(want.months[period])}"
            for period in want.months
            if stream.months[period] != want.months[period]
        ]
        results.append(Result("months", not wrong, f"{stream.id}: " + ("; ".join(wrong) or "all match")))
        want_status: Status = want.status_v2 if answer.version >= 2 else want.status_v1
        results.append(
            Result("status", stream.status == want_status, f"{stream.id}: {stream.status}, expected {want_status}")
        )
        if answer.version >= 4 and want.audit_focus:
            mine = [q for q in answer.questions if q.stream == stream.id or stream.id in q.related_streams]
            named = {q.topic for q in mine} | {q.assertion for q in mine}
            wanted = [FOCUS_IN_3_1[focus] for focus in want.audit_focus]
            missing = [name for name in wanted if name not in named]
            detail = f"missing {', '.join(missing)}" if missing else f"covers {', '.join(wanted)}"
            results.append(Result("topic and assertion", not missing, f"{stream.id}: {detail}"))
        if answer.version == 3 and want.audit_focus:
            got_focus = {
                focus
                for q in answer.questions
                if q.stream == stream.id or stream.id in q.related_streams
                for focus in q.audit_focus
            }
            missing = [f for f in want.audit_focus if f not in got_focus]
            results.append(
                Result(
                    "audit focus",
                    not missing,
                    f"{stream.id}: "
                    + (f"missing {', '.join(missing)}" if missing else f"covers {', '.join(want.audit_focus)}"),
                )
            )
    for stream in answer.streams:
        if stream.id not in matched_ids:
            results.append(
                Result(
                    "no other stream",
                    False,
                    f"{stream.id}: ({stream.source}, {stream.posting_pattern}) matches no event",
                )
            )
    return results


def _numbers_in_table(answer: Answer, population: Population) -> list[Result]:
    """The cited value check: each amount and count of a stream equals its cell in its
    totals_view, `sources` or `posting_patterns`."""
    results: list[Result] = []
    for stream in answer.streams:
        view_name = stream.totals_view
        key = stream.source if view_name == "sources" else stream.posting_pattern
        row = population.row(view_name, key)
        if row is None:
            results.append(Result("numbers in the table", False, f"{stream.id}: no row {key} in {view_name}"))
            continue
        wrong: list[str] = []
        for period in (population.current, population.prior):
            p = period.lower()
            for column, got in ((f"amount_{p}", stream.amounts[period]), (f"entries_{p}", stream.entries[period])):
                cell = row.get(column)
                right = None if cell is None else Decimal(cell)
                if got != right:
                    wrong.append(f"{column} {_number_shown(got)}, the cell holds {_number_shown(right)}")
        results.append(Result("numbers in the table", not wrong, f"{stream.id}: " + ("; ".join(wrong) or "all match")))
    return results


def _numbers_in_text(answer: Answer, population: Population) -> list[Result]:
    """The input check: each number in `linked_by` or `inference_notes`, and in the questions and
    what would corroborate their answers, is a cell of the views. The check doesn't compare the
    kind: a count that equals an amount cell passes."""
    cells = population.numbers()
    texts = [(stream.id, stream.linked_by) for stream in answer.streams]
    texts += [(q.stream, f"{q.text} {q.corroborate_with}") for q in answer.questions]
    unknown = [
        f"{where}: {number}"
        for where, text in texts
        for number in NUMBER_IN_TEXT.findall(text)
        if as_number(number) not in cells
    ]
    return [Result("numbers in the text", not unknown, "; ".join(unknown) or "every number is a cell")]


def _tie_out(answer: Answer, population: Population) -> list[Result]:
    """The streams agree with the views. For each row of `sources`, `posting_users` (`preparers` in
    the cases of je-population@1), `osje` and `posting_patterns`, and in each period, the amounts
    and entries of the streams that name the row add up to the row's cells. The check needs no
    answer key. It's the tie-out the model may not write, since the model adds nothing up."""
    results: list[Result] = []
    users = "posting_users" if "posting_users" in population.data["views"] else "preparers"
    linked = (
        ("sources", "source"),
        (users, "posting_user"),
        ("osje", "other_side_account"),
        ("posting_patterns", "posting_pattern"),
    )
    for view, attribute in linked:
        dimension = population.data["views"][view]["dimension"]
        compared, wrong = 0, []
        for row in population.rows(view):
            mine = [s for s in answer.streams if getattr(s, attribute) == row[dimension]]
            for period in (population.current, population.prior):
                p = period.lower()
                sums = (
                    (f"amount_{p}", sum((s.amounts[period] or Decimal(0) for s in mine), Decimal(0))),
                    (f"entries_{p}", sum((s.entries[period] or Decimal(0) for s in mine), Decimal(0))),
                )
                for column, total in sums:
                    if column not in row:
                        continue
                    compared += 1
                    cell = Decimal(row[column] or 0)
                    if total != cell:
                        wrong.append(
                            f"{row[dimension]} {column}: the streams add up to {total:,}, the cell is {cell:,}"
                        )
        detail = "; ".join(wrong) or f"{compared} cells compared, {compared} agreed"
        results.append(Result("tie-out", not wrong, f"{view}: {detail}"))
    return results


def _opposite_direction_pairs(streams: tuple[Stream, ...]) -> set[str]:
    """Stream IDs that share an other-side account with another stream that posts in the
    opposite direction."""
    by_account: dict[str, set[Direction]] = {}
    for s in streams:
        if s.direction is not None:
            by_account.setdefault(s.other_side_account, set()).add(s.direction)
    paired_accounts = {acct for acct, dirs in by_account.items() if len(dirs) > 1}
    return {s.id for s in streams if s.other_side_account in paired_accounts}


def _questions(answer: Answer) -> list[Result]:
    """Each triggered stream has a question, and every referenced stream ID exists in `streams`."""
    asked = {q.stream for q in answer.questions}
    ids = {stream.id for stream in answer.streams}
    must_ask_statuses = ("changed", "started", "stopped") if answer.version >= 2 else ("started", "stopped")
    opposite_pairs = _opposite_direction_pairs(answer.streams) if answer.version >= 3 else set()
    if answer.version >= 4:
        # A question about how two streams relate is asked once, and counts for both.
        asked |= {rel for q in answer.questions for rel in q.related_streams}

    results: list[Result] = []
    for stream in answer.streams:
        reasons: list[str] = []
        if stream.status in must_ask_statuses:
            reasons.append(stream.status)
        if answer.version >= 4 and stream.totals_view == "posting_patterns":
            # streams@3.1 no longer reads a source as manual from its name,
            # because no column of the views says whether a source is manual.
            reasons.append("source with several streams")
        if answer.version >= 3:
            manual = "MANUAL" in stream.source.upper()
            if answer.version == 3 and (stream.totals_view == "posting_patterns" or manual):
                reasons.append("manual/multi-stream")
            if stream.id in opposite_pairs:
                reasons.append("opposite-direction pair")
        if reasons:
            label = ", ".join(reasons) if answer.version >= 3 and len(reasons) > 1 else reasons[0]
            results.append(
                Result(
                    "questions",
                    stream.id in asked,
                    f"{stream.id} ({label}): {'asked' if stream.id in asked else 'none'}",
                )
            )

    for stream in sorted(asked - ids):
        results.append(Result("questions", False, f"a question for {stream}, which is no stream of the table"))
    if answer.version >= 3:
        for q in answer.questions:
            for rel in q.related_streams:
                if rel not in ids:
                    results.append(
                        Result(
                            "questions", False, f"related stream {rel} on {q.stream}, which is no stream of the table"
                        )
                    )
                elif rel == q.stream:
                    results.append(Result("questions", False, f"{q.stream}: lists itself in related_streams"))
    if answer.version >= 4:
        results += _one_thing_each(answer)
    return results


def _one_thing_each(answer: Answer) -> list[Result]:
    """streams@3.1: a question asks one thing (one question mark), a stream has at most
    MAX_QUESTIONS, and a question about a related stream names it. These are rules on form; no
    check reads what a question asks."""
    several = [f"{q.stream}: {q.text.count('?')} question marks" for q in answer.questions if q.text.count("?") != 1]
    results = [Result("one question each", not several, "; ".join(several) or "each has one question mark")]
    counts: dict[str, int] = {}
    for q in answer.questions:
        counts[q.stream] = counts.get(q.stream, 0) + 1
    over = [f"{stream}: {count} questions" for stream, count in counts.items() if count > MAX_QUESTIONS]
    results.append(Result("questions per stream", not over, "; ".join(over) or f"none has more than {MAX_QUESTIONS}"))
    alone = [q.stream for q in answer.questions if q.topic == "related_stream" and not q.related_streams]
    detail = "; ".join(f"{stream}: names no related stream" for stream in alone) or "each names its related stream"
    results.append(Result("related stream named", not alone, detail))
    return results


def _shown(months: frozenset[Month]) -> str:
    return ", ".join(month for month in MONTHS if month in months) or "none"


def _number_shown(number: Decimal | None) -> str:
    return "none" if number is None else f"{number:,}"


# The record


def answer_version(system: SystemRef) -> AnswerVersion:
    """The version of the answers of `system`, a version of je-streams (SCHEMAS)."""
    return (
        5
        if system.at_least(SystemRef(SYSTEM, Version("3.4")))
        else 4
        if system.at_least(SystemRef(SYSTEM, Version("3.1")))
        else 3
        if system.at_least(SystemRef(SYSTEM, Version("3.0")))
        else 2
        if system.at_least(SystemRef(SYSTEM, Version("2.0")))
        else 1
    )


def check_case(record: Path, system: SystemRef, case: CaseRef, folder: Path) -> list[Result]:
    """One case of the run whose record is in `record`, a run of `system`, checked. `folder` is the
    case's version folder. An answer that isn't in the prompt's format has one failed result,
    `format`."""
    version = answer_version(system)
    schema = yaml.safe_load(files.local().path(SCHEMAS[version]).read_text()) if version != 1 else None
    population = Population(json.loads((folder / "bundle.json").read_text())["population"])
    events_file = folder / "events.yaml"
    events = read(Events, yaml.safe_load(events_file.read_text()), str(events_file)) if events_file.exists() else None
    answer_file = record / str(case) / f"{PHASE}{'.md' if version == 1 else '.json'}"
    if not answer_file.exists():
        return [Result("format", False, f"no answer: {answer_file} is missing")]
    try:
        text = answer_file.read_text()
        answer = (
            read_json_answer(text, population.current, population.prior, schema, version=version)
            if version != 1
            else read_answer(text, population.current, population.prior)
        )
    except Invalid as e:
        return [Result("format", False, str(e))]
    results = [Result("format", True, f"{len(answer.streams)} streams, {len(answer.questions)} questions")]
    if events is None:
        results.append(Result("answer key", True, "none: no events.yaml, so rows, months and status aren't checked"))
    return results + check(answer, population, events)


def check_record(record: Path) -> dict[CaseRef, list[Result]]:
    """Each case of the run whose record is in `record`, checked, with the cases of
    environments/local.yaml. Invalid if the record isn't of je-streams."""
    run = yaml.safe_load((record / "run.yaml").read_text())
    system = SystemRef.parse(run["sut"]["system"])
    if system.name != SYSTEM:
        raise Invalid(f"{record} is a run of {system}, not of {SYSTEM}")
    return {
        case: check_case(record, system, case, files.local().path(case))
        for case in (CaseRef.parse(text) for text in run["cases"])
    }


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: task eval:streams -- <record folder, such as ../../runs/my-run>", file=sys.stderr)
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
