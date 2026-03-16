"""Deterministic evaluators of je-understanding@3.3's answers that measure and apply no rule
(docs/evaluation/evaluators/scales.md). Each reads the answer alone, and sets no pass mark: its
numbers and categories describe an answer, for a person to read beside the verdicts.

- question-load@1, numbers for the trace: `questions`, the answer's questions; `words`, the words
  of all its questions, as str.split counts them; `longest question`, the words of its longest.
  understanding@3.2 asks for the fewest questions that cover what needs one, and names no count
  for an answer and no length.
- question-opening@1, a category for each question: the word its ask opens with (`opening`).
  question-form@2 applies understanding@3.2's rule "Ask the open question first" with the same
  code.

An answer that can't be read gives NOT JUDGEABLE in place of every value, and a category evaluator's
result is then NOT JUDGEABLE with no items.
"""

from __future__ import annotations

import re
from typing import Any

from artifacts import EvaluatorRef, Invalid

from evaluators import (
    UNREADABLE,
    CategoryItem,
    Evaluator,
    Gives,
    NoValue,
    Trace,
    counted,
    sorted_into,
)
from understanding import OUTPUT, PHASE, SYSTEM, about, read_answer

OUTPUTS = (OUTPUT,)
QUESTION_WORDS = {
    "what": "what",
    "why": "why",
    "how": "how",
    "who": "who",
    "whom": "who",
    "whose": "who",
    "when": "when",
    "where": "where",
    "which": "which",
}
"""A word a clause may open with -> the category it gives."""
AUXILIARIES = frozenset(
    ("is", "are", "was", "were", "do", "does", "did", "has", "have", "had")
    + ("can", "could", "will", "would", "should", "may", "might", "must")
)
"""A clause that opens with one of these is a question the client can answer yes or no."""
PREPOSITIONS = frozenset(("on", "in", "for", "by", "from", "to", "at", "under", "with", "of"))
"""A clause may open with one of these before its question word: "On what date"."""
CATEGORIES = ("what", "why", "how", "who", "when", "where", "which", "yes/no", "other")
CLAUSES = re.compile(r"[,:;]")
"""Where a question is split into clauses: at each comma, colon and semicolon, once the commas
inside a number, such as 200,000, are taken out (IN_A_NUMBER)."""
IN_A_NUMBER = re.compile(r"(?<=\d),(?=\d)")


def opening(question: str) -> tuple[str, str]:
    """The category of `question` and the clause it was read from. The clauses are read in order.
    One that opens with a question word, or with a preposition and a question word, gives that word;
    one that opens with an auxiliary verb gives yes/no; one that opens with any other word, such as
    "Given CTL2", is read past. When no clause gives a category, the question is `other`. It reads
    words, not meaning: "When the vouchers were matched, why ...?" is sorted `when`."""
    for clause in (c.strip() for c in CLAUSES.split(IN_A_NUMBER.sub("", question))):
        words = re.findall(r"[a-z']+", clause.lower())
        if not words:
            continue
        if words[0] in QUESTION_WORDS:
            return QUESTION_WORDS[words[0]], clause
        if words[0] in PREPOSITIONS and len(words) > 1 and words[1] in QUESTION_WORDS:
            return QUESTION_WORDS[words[1]], clause
        if words[0] in AUXILIARIES:
            return "yes/no", clause
    return "other", question


def answer_of(trace: Trace) -> dict[str, Any] | None:
    """The answer of the trace, or None when it can't be read."""
    try:
        return read_answer(trace.answer(PHASE).read_text(), trace.output)
    except (Invalid, FileNotFoundError):
        return None


# question-load@1

LOAD = Gives(scale="number", units={"questions": "questions", "words": "words", "longest question": "words"})


def load(trace: Trace) -> tuple[dict[str, int | float | NoValue], str | None]:
    answer = answer_of(trace)
    if answer is None:
        return {name: "NOT JUDGEABLE" for name in LOAD.units or {}}, UNREADABLE
    words = [len(q["question"].split()) for q in answer["questions"]]
    if not words:
        return {"questions": 0, "words": 0, "longest question": "NOT APPLICABLE"}, "no questions"
    note = "words in each question: " + ", ".join(map(str, words))
    return {"questions": len(words), "words": sum(words), "longest question": max(words)}, note


QUESTION_LOAD = Evaluator(
    ref=EvaluatorRef.parse("question-load@1"),
    system=SYSTEM,
    phase=PHASE,
    outputs=OUTPUTS,
    references=(),
    judge=counted(LOAD, load),
    gives=LOAD,
)


# question-opening@1

OPENING = Gives(scale="category", categories=CATEGORIES)


def openings(trace: Trace) -> dict[str, CategoryItem] | None:
    answer = answer_of(trace)
    if answer is None:
        return None
    found = {}
    for n, q in enumerate(answer["questions"], 1):
        category, clause = opening(q["question"])
        found[f"question {n}"] = CategoryItem(about=about(q["about"], answer), category=category, detail=clause[:60])
    return found


QUESTION_OPENING = Evaluator(
    ref=EvaluatorRef.parse("question-opening@1"),
    system=SYSTEM,
    phase=PHASE,
    outputs=OUTPUTS,
    references=(),
    judge=sorted_into(OPENING, openings),
    gives=OPENING,
)

EVALUATORS = (QUESTION_LOAD, QUESTION_OPENING)
