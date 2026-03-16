"""Deterministic evaluators of rules of the prompt understanding@3.2 (je-understanding@3.3) that
understanding.py and golden.py don't read. They were found by reading the three answers of
ap-understanding-sonnet-repeat@1 beside the prompt. Each reads one answer and the case's
bundle.json, and nothing else: no answer key, no golden answer, no model.

- numbers@1, `cited values`: every number in an item's text is a cell of a row the item names, a
  number that a context item it names states, or the threshold where the text names it. The
  `numbers` of understanding@1 only asks that a number be somewhere in the input. `as written`:
  every number is copied character for character from its cell or from the context, so a cell
  100000 is never written 100,000.
- question-form@1, `one question mark`: a question is one sentence that ends with its only question
  mark. `at most three per item`: no row or item is in the `about` of more than three questions.
  `names its rows`: a question names each source_patterns row of its `about` by its source, and
  each source_users row by its source and posting user, with at least one of the row's cells.
- question-form@2: the same checks, each with a verdict for each question, row or change, and
  `open question first`: the first question on each change isn't one the client can answer yes or
  no.
- wording@1, `size words`: no amount or change is called large, small, significant, unusual or
  material. `conclusions`: no misstatement, error, fraud, deficiency, segregation of duties or audit
  risk. `stream notes without amounts`: a stream's note names no amount cell and no amount_change.
- requests@1, `corroborate_with of a change`: a change has one exactly when its `covered_by` names a
  known event. `no document numbers`: no corroborate_with names a document by its number.

A word list reads words, not meaning: a forbidden word fails even where it is used fairly, and a
forbidden meaning in other words passes. Reading the meaning is the job of an LLM judge (models.py).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from artifacts import EvaluatorRef, Invalid

from evaluators import UNREADABLE, Evaluator, Item, Judged, Trace, by_item, checked
from measures import opening
from streams import NUMBER_IN_TEXT, Population, as_number
from understanding import OUTPUT, PHASE, SYSTEM, about, read_answer

OUTPUTS = (OUTPUT,)
REFERENCES = ("bundle.json",)
ID = re.compile(r"\b(?:SP|PS|CTL|USR|AE|K|U|S)\d+\b")
"""An id an answer or a context item writes: a row (SP1, U1), a stream (S1) or a context item."""
ROWS = {"source_patterns": "source_pattern", "source_users": "source_user"}
"""A view whose rows an answer names by id -> the column that holds the id."""


@dataclass(frozen=True)
class Text:
    """One text of an answer, with the ids its part names, in its fields and in the text."""

    where: str
    text: str
    named: frozenset[str]


@dataclass(frozen=True)
class Case:
    """What the rules read of a case's bundle."""

    rows: dict[str, dict[str, Any]]
    """Each row of source_patterns and source_users, by its id."""
    cells: dict[str, set[Decimal]]
    """Each row id -> its amounts and counts."""
    amounts: set[Decimal]
    """Every amount cell of the views."""
    stated: dict[str, set[Decimal]]
    """Each context item's id -> the numbers its text states."""
    threshold: Decimal
    written: set[str]
    """Every number as the views and the context write it."""


def read_case(bundle: dict[str, Any]) -> Case:
    population = Population(bundle["population"])
    rows: dict[str, dict[str, Any]] = {}
    cells: dict[str, set[Decimal]] = {}
    amounts: set[Decimal] = set()
    written: set[str] = set()
    for view, table in population.data["views"].items():
        kinds = {c["name"]: c["kind"] for c in table["columns"]}
        for row in population.rows(view):
            counted = {name: row[name] for name, kind in kinds.items() if kind in ("amount", "count")}
            written |= {str(value) for value in counted.values() if value is not None}
            amounts |= {Decimal(row[n]) for n, k in kinds.items() if k == "amount" and row[n] is not None}
            if view in ROWS:
                rows[row[ROWS[view]]] = row
                cells[row[ROWS[view]]] = {Decimal(value) for value in counted.values() if value is not None}
    context = bundle["context"]
    stated: dict[str, set[Decimal]] = {}
    for section in context.values():
        for item in section if isinstance(section, list) else ():
            if "id" in item:
                stated[item["id"]] = {as_number(found) for found in NUMBER_IN_TEXT.findall(item["text"])}
                written |= set(NUMBER_IN_TEXT.findall(item["text"]))
    threshold = next(p["value"] for p in context["parameters"] if p["name"] == "investigation_threshold")
    written.add(str(threshold))
    return Case(rows, cells, amounts, stated, Decimal(threshold), written)


def items(answer: dict[str, Any]) -> list[Text]:
    """Every text of the answer, each with the ids its item names. A stream named stands for its
    rows."""
    rows_of = {s["id"]: {*s["source_patterns"], *s["unexpected_source_users"]} for s in answer["streams"]}
    found: list[tuple[str, str, set[str]]] = []
    for s in answer["streams"]:
        found.append((f"{s['id']} note", s["note"], {s["id"], s["prior_stream"]}))
    for c in answer["changes"]:
        fields = {c["source_pattern"], c["stream"], *c["covered_by"]}
        found.append((f"change {c['source_pattern']}", c["note"], fields))
        if c["corroborate_with"]:
            found.append((f"change {c['source_pattern']} corroborate_with", c["corroborate_with"], fields))
    for n, q in enumerate(answer["questions"], 1):
        found.append((f"question {n}", q["question"], set(q["about"])))
        found.append((f"question {n} corroborate_with", q["corroborate_with"], set(q["about"])))
    for n, line in enumerate(answer["not_assessed"], 1):
        found.append((f"not_assessed {n}", line, set()))
    result = []
    for where, text, named in found:
        named = (named | set(ID.findall(text))) - {None}
        named |= {row for stream in named & set(rows_of) for row in rows_of[stream]}
        result.append(Text(where, text, frozenset(named)))
    return result


def judged(problems: list[str], fine: str) -> Judged:
    return Judged("FAIL", "; ".join(problems)) if problems else Judged("PASS", fine)


def _reading(checks: tuple[str, ...], rule: Callable[[dict[str, Any], Case], dict[str, Judged]]):
    """Checks that read the answer and the case's bundle, then apply `rule`. An answer that can't be
    read is NOT JUDGEABLE on every check: understanding@1 judges its format."""

    def judge(trace: Trace) -> dict[str, Judged]:
        try:
            answer = read_answer(trace.answer(PHASE).read_text(), trace.output)
        except (Invalid, FileNotFoundError):
            return {c: Judged("NOT JUDGEABLE", UNREADABLE) for c in checks}
        return rule(answer, read_case(json.loads((trace.folder / "bundle.json").read_text())))

    return judge


def evaluator(ref: str, checks: tuple[str, ...], rule: Callable[[dict[str, Any], Case], dict[str, Judged]]):
    return Evaluator(
        ref=EvaluatorRef.parse(ref),
        system=SYSTEM,
        phase=PHASE,
        outputs=OUTPUTS,
        references=REFERENCES,
        judge=checked(checks, _reading(checks, rule)),
    )


# numbers@1


def numbers(answer: dict[str, Any], case: Case) -> dict[str, Judged]:
    not_cited, not_as_written = [], []
    for item in items(answer):
        allowed = {n for ref in item.named for n in case.cells.get(ref, set()) | case.stated.get(ref, set())}
        if "threshold" in item.text:
            allowed.add(case.threshold)
        for token in NUMBER_IN_TEXT.findall(item.text):
            value = as_number(token)
            if value not in allowed:
                names = ", ".join(sorted(item.named)) or "nothing"
                not_cited.append(f"{item.where}: {token} is in none of the rows and items it names ({names})")
            if token not in case.written and any(as_number(w) == value for w in case.written):
                forms = sorted(w for w in case.written if as_number(w) == value)
                not_as_written.append(f"{item.where}: {token}, which the input writes {' or '.join(forms)}")
    return {
        "cited values": judged(not_cited, "every number is a cell or a stated number of what its item names"),
        "as written": judged(not_as_written, "every number is written as in its cell or the context"),
    }


NUMBERS = evaluator("numbers@1", ("cited values", "as written"), numbers)


# question-form@1


def question_form(answer: dict[str, Any], case: Case) -> dict[str, Judged]:
    questions = answer["questions"]
    marks = [
        f"question {n}: {q['question'].count('?')} question marks"
        if q["question"].count("?") != 1
        else f"question {n}: doesn't end with its question mark"
        for n, q in enumerate(questions, 1)
        if q["question"].count("?") != 1 or not q["question"].rstrip().endswith("?")
    ]
    counts: dict[str, int] = {}
    for q in questions:
        for ref in q["about"]:
            counts[ref] = counts.get(ref, 0) + 1
    over = [f"{ref} is in {count} questions" for ref, count in counts.items() if count > 3]
    unnamed = []
    for n, q in enumerate(questions, 1):
        cited = {as_number(token) for token in NUMBER_IN_TEXT.findall(q["question"])}
        for ref in (r for r in q["about"] if r in case.rows):
            row = case.rows[ref]
            words = [row["source"]] + ([row["posting_user"]] if "posting_user" in row else [])
            missing = [word for word in words if word not in q["question"]]
            if not case.cells[ref] & cited:
                missing.append("any of its cells")
            if missing:
                unnamed.append(f"question {n}: {ref} without {', '.join(missing)}")
    return {
        "one question mark": judged(marks, f"each of the {len(questions)} questions ends with its only question mark"),
        "at most three per item": judged(over, "no row or item is in more than three questions"),
        "names its rows": judged(unnamed, "each row of an about is named by its source, user and a cell"),
    }


QUESTION_FORM = evaluator(
    "question-form@1", ("one question mark", "at most three per item", "names its rows"), question_form
)


# question-form@2: the checks of question-form@1, each with its items, and `open question first`

FORM_CHECKS = ("one question mark", "at most three per item", "names its rows", "open question first")


def question_form_by_item(answer: dict[str, Any], case: Case) -> dict[str, Judged]:
    """The rules of question-form@1, judged question by question, and understanding@3.2's "Ask the
    open question first": the first question on each change, the first whose `about` names the
    change's row, isn't sorted yes/no (measures.opening). A change no question is on is NOT
    APPLICABLE: the questions on the voucher rows a row of payments follows are enough."""
    places = {f"question {n}": q for n, q in enumerate(answer["questions"], 1)}
    ids = {place: about(q["about"], answer) for place, q in places.items()}
    marks, rows, counts = {}, {}, {}
    for place, q in places.items():
        text = q["question"]
        if text.count("?") != 1:
            marks[place] = Item(about=ids[place], result="FAIL", detail=f"{text.count('?')} question marks")
        elif not text.rstrip().endswith("?"):
            marks[place] = Item(about=ids[place], result="FAIL", detail="doesn't end with its question mark")
        else:
            marks[place] = Item(about=ids[place], result="PASS")
        cited = {as_number(token) for token in NUMBER_IN_TEXT.findall(text)}
        named = [ref for ref in q["about"] if ref in case.rows]
        unnamed = []
        for ref in named:
            row = case.rows[ref]
            words = [row["source"]] + ([row["posting_user"]] if "posting_user" in row else [])
            missing = [word for word in words if word not in text]
            if not case.cells[ref] & cited:
                missing.append("any of its cells")
            if missing:
                unnamed.append(f"{ref} without {', '.join(missing)}")
        if not named:
            rows[place] = Item(about=ids[place], result="NOT APPLICABLE", detail="its about names no row")
        else:
            detail = "; ".join(unnamed) or None
            rows[place] = Item(about=ids[place], result="FAIL" if unnamed else "PASS", detail=detail)
        for ref in q["about"]:
            counts[ref] = counts.get(ref, 0) + 1
    over = {
        ref: Item(about=(ref,), result="FAIL" if n > 3 else "PASS", detail=f"in {n} questions")
        for ref, n in counts.items()
    }
    first = {}
    for c in answer["changes"]:
        row = c["source_pattern"]
        place = next((p for p, q in places.items() if row in q["about"]), None)
        if place is None:
            first[f"change {row}"] = Item(about=(row,), result="NOT APPLICABLE", detail="no question is on it")
            continue
        category, clause = opening(places[place]["question"])
        result = "FAIL" if category == "yes/no" else "PASS"
        first[f"change {row}"] = Item(about=(row,), result=result, detail=f"{place} opens {category}: {clause[:40]!r}")
    return {
        "one question mark": by_item(marks, f"each of the {len(places)} questions ends with its only question mark"),
        "at most three per item": by_item(over, "no row or item is in more than three questions"),
        "names its rows": by_item(rows, "each row of an about is named by its source, user and a cell"),
        "open question first": by_item(first, "the first question on each change is an open question"),
    }


QUESTION_FORM_2 = evaluator("question-form@2", FORM_CHECKS, question_form_by_item)


# wording@1

SIZE_WORDS = re.compile(r"\b(?:large|small|significant|unusual|material)(?:ly|er|est)?\b", re.IGNORECASE)
CONCLUSIONS = re.compile(
    r"\b(?:misstate\w*|errors?|fraud\w*|deficienc(?:y|ies)|segregation of duties|audit risk)\b", re.IGNORECASE
)


def wording(answer: dict[str, Any], case: Case) -> dict[str, Judged]:
    texts = items(answer)

    def hits(pattern: re.Pattern[str]) -> list[str]:
        return [f"{item.where}: {', '.join(pattern.findall(item.text))}" for item in texts if pattern.search(item.text)]

    in_notes = []
    for s in answer["streams"]:
        amounts = [t for t in NUMBER_IN_TEXT.findall(s["note"]) if as_number(t) in case.amounts]
        if amounts or "amount_change" in s["note"]:
            in_notes.append(f"{s['id']} note: {', '.join(amounts) or 'amount_change'}")
    return {
        "size words": judged(hits(SIZE_WORDS), "no amount or change is given a size"),
        "conclusions": judged(hits(CONCLUSIONS), "no word of an audit conclusion"),
        "stream notes without amounts": judged(in_notes, "no stream note names an amount or amount_change"),
    }


WORDING = evaluator("wording@1", ("size words", "conclusions", "stream notes without amounts"), wording)


# requests@1

KNOWN_EVENT = re.compile(r"K\d+")
DOCUMENT_NUMBER = re.compile(r"\b[A-Z]{2,}[-/]?\d{3,}\b|#\s?\d+|\bNo\.\s?\d+")


def requests(answer: dict[str, Any], case: Case) -> dict[str, Judged]:
    wrong = []
    for c in answer["changes"]:
        known = [ref for ref in c["covered_by"] if KNOWN_EVENT.fullmatch(ref)]
        if known and not c["corroborate_with"]:
            wrong.append(f"{c['source_pattern']}: covered_by names {', '.join(known)}, and it has no corroborate_with")
        elif not known and c["corroborate_with"]:
            wrong.append(f"{c['source_pattern']}: a corroborate_with, and covered_by names no known event")
    requests_ = [item for item in items(answer) if item.where.endswith("corroborate_with")]
    numbered = [
        f"{i.where}: {', '.join(DOCUMENT_NUMBER.findall(i.text))}" for i in requests_ if DOCUMENT_NUMBER.search(i.text)
    ]
    return {
        "corroborate_with of a change": judged(
            wrong, "a corroborate_with exactly where covered_by names a known event"
        ),
        "no document numbers": judged(numbered, f"none of the {len(requests_)} requests names a document number"),
    }


REQUESTS = evaluator("requests@1", ("corroborate_with of a change", "no document numbers"), requests)

EVALUATORS = (NUMBERS, QUESTION_FORM, QUESTION_FORM_2, WORDING, REQUESTS)
