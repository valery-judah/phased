"""The journal-entry population of one account as types: the postings it is added up from, and the
scope, views and lines that a case's bundle.json holds (artifacts/registry/schemas/je-population/):
version 3 for a case built from events, version 5 for the simulated case, whose cells can hold a
list of months.

Shared by case_from_events.py and case_from_scenario.py. Each makes its Postings its own way, and
both get their views and lines from `population`. The words are in
docs/domain/domain-concepts.md.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass, fields
from typing import Literal

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
GROSS = "Amounts are gross activity: the sum of absolute debit and credit postings to the account."
Kind = Literal["amount", "count", "identifier", "period", "text"]  # what a column holds
Value = str | int | tuple[str, ...] | None  # one cell; a tuple is a list of texts, such as months


# What a case is built from


@dataclass(frozen=True)
class Period:
    """An accounting period of the case: its name in the views, and the calendar year it covers."""

    name: str  # such as FY25
    year: int


@dataclass(frozen=True)
class Scope:
    """Whose ledger, which account, and the two periods compared."""

    entity: str
    account: str
    currency: str
    current: Period
    prior: Period

    @property
    def periods(self) -> tuple[Period, Period]:
        return self.current, self.prior

    def period(self, date: dt.date) -> Period:
        for period in self.periods:
            if period.year == date.year:
                return period
        raise ValueError(f"{date} is in neither {self.current.name} nor {self.prior.name}")


@dataclass(frozen=True)
class Documents:
    """The Acquisition and payment cycle documents behind a posting (Arens Table 18-1), each by its
    number, where the transaction has them."""

    voucher: str | None = None
    vendor: str | None = None
    po: str | None = None
    receiving_report: str | None = None
    receiving_date: dt.date | None = None
    invoice: str | None = None
    debit_memo: str | None = None
    payment: str | None = None


@dataclass(frozen=True)
class Posting:
    """The account's line of one journal entry. An entry here has two lines: one account debited and
    one credited."""

    je: str
    date: dt.date
    source: str  # the journal, subledger interface or batch that posted the entry
    posting_user: str  # the user account the entry was posted under: a person or a system account
    debit: str
    credit: str
    amount: int
    documents: Documents = Documents()
    origin: str = ""  # the event, or the simulation's label for what posted it; answer key only, never in a bundle

    @property
    def accounts(self) -> str:
        """The posting pattern: the accounts the entry debits and credits."""
        return f"Dr {self.debit} / Cr {self.credit}"

    @property
    def month(self) -> str:
        return MONTHS[self.date.month - 1]

    def other_side(self, account: str) -> str:
        return self.credit if self.debit == account else self.debit


# What a bundle holds


@dataclass(frozen=True)
class Column:
    name: str
    kind: Kind
    description: str | None = None
    view: str | None = None  # in the lines: the view that groups by this column
    refers_to: str | None = None  # in the lines: the record outside the case that the column names
    unit: str | None = None
    measure: str | None = None
    period: str | None = None

    def as_json(self) -> dict:
        return {f.name: getattr(self, f.name) for f in fields(self) if getattr(self, f.name) is not None}


@dataclass(frozen=True)
class View:
    """An aggregate: one row per value of its dimension, with the measures added up for
    each period."""

    description: str
    grain: str
    dimension: str
    columns: tuple[Column, ...]
    rows: tuple[tuple[Value, ...], ...]

    def as_json(self) -> dict:
        return {
            "description": self.description,
            "grain": self.grain,
            "dimension": self.dimension,
            "columns": [c.as_json() for c in self.columns],
            "rows": [list(row) for row in self.rows],
        }


@dataclass(frozen=True)
class Lines:
    """Some of the lines the views are added up from: the ones its selection describes."""

    description: str
    grain: str
    selection: str
    key: str
    notes: tuple[str, ...]
    columns: tuple[Column, ...]
    rows: tuple[tuple[Value, ...], ...]

    def as_json(self) -> dict:
        return {
            "description": self.description,
            "grain": self.grain,
            "selection": self.selection,
            "key": self.key,
            "notes": list(self.notes),
            "columns": [c.as_json() for c in self.columns],
            "rows": [list(row) for row in self.rows],
        }


@dataclass(frozen=True)
class Population:
    scope: Scope
    views: dict[str, View]
    lines: Lines | None = None

    def as_json(self) -> dict:
        out = {
            "scope": {
                "entity": self.scope.entity,
                "account": self.scope.account,
                "current_period": self.scope.current.name,
                "prior_period": self.scope.prior.name,
                "currency": self.scope.currency,
                "notes": [GROSS],
            },
            "views": {name: view.as_json() for name, view in self.views.items()},
        }
        if self.lines:
            out["lines"] = self.lines.as_json()
        return out


# From postings to a population


def view(
    postings: Sequence[Posting],
    scope: Scope,
    dimension: str,
    kind: Kind,
    description: str,
    grain: str,
    value: Callable[[Posting], Hashable],
    counts: bool,
) -> View:
    """Add the postings up by `value`: for each value, the amount and (if `counts`) the number of
    entries in each period, or null where there was no activity. Rows are in the order in which the
    postings first show each value."""
    amount: dict[tuple[Hashable, str], int] = {}
    entries: dict[tuple[Hashable, str], int] = {}
    for posting in postings:
        key = (value(posting), scope.period(posting.date).name)
        amount[key] = amount.get(key, 0) + posting.amount
        entries[key] = entries.get(key, 0) + 1
    names = [p.name for p in scope.periods]
    columns = [Column(dimension, kind)]
    columns += [Column(f"amount_{n.lower()}", "amount", unit=scope.currency, measure="amount", period=n) for n in names]
    if counts:
        columns += [Column(f"entries_{n.lower()}", "count", measure="entries", period=n) for n in names]
    rows = []
    for v in dict.fromkeys(value(p) for p in postings):
        row: list = [v, *(amount.get((v, n)) or None for n in names)]
        if counts:
            row += [entries.get((v, n)) for n in names]
        rows.append(tuple(row))
    return View(description, grain, dimension, tuple(columns), tuple(rows))


def views(postings: Sequence[Posting], scope: Scope) -> dict[str, View]:
    """The five views of the account: by source, by posting user, by the account on the other side,
    by month, and by posting pattern."""
    account = scope.account
    trend = view(
        postings,
        scope,
        "month",
        "period",
        "Gross activity by calendar month.",
        "one calendar month",
        lambda p: p.month,
        False,
    )
    by_month = {row[0]: row for row in trend.rows}
    patterns = view(
        postings,
        scope,
        "accounts",
        "text",
        "Posting patterns: groups of entries that debit and credit the same GL accounts. "
        "A posting pattern does not record source, posting user or date.",
        "one posting pattern",
        lambda p: p.accounts,
        True,
    )
    return {
        "sources": view(
            postings,
            scope,
            "source",
            "identifier",
            "Gross activity by journal source.",
            "one journal source: the journal, subledger interface or batch that posted the entries",
            lambda p: p.source,
            True,
        ),
        "posting_users": view(
            postings,
            scope,
            "posting_user",
            "identifier",
            "Gross activity by posting user.",
            "one posting user: the user account the entries were posted under, a person or a system account",
            lambda p: p.posting_user,
            True,
        ),
        "osje": view(
            postings,
            scope,
            "other_side_account",
            "identifier",
            f"Other side of journal entry: gross activity by the account on the other side of postings to {account}.",
            "one account on the other side of the postings",
            lambda p: p.other_side(account),
            False,
        ),
        "trend": View(
            trend.description,
            trend.grain,
            trend.dimension,
            trend.columns,
            tuple(by_month[m] for m in MONTHS if m in by_month),
        ),
        "posting_patterns": View(
            patterns.description,
            patterns.grain,
            "posting_pattern",
            (Column("posting_pattern", "identifier"), *patterns.columns),
            tuple((f"P{i}", *row) for i, row in enumerate(patterns.rows, start=1)),  # a pattern's id is its place
        ),
    }


def source_patterns(postings: Sequence[Posting], scope: Scope, patterns: View) -> View:
    """Gross activity by journal source and posting pattern, with the months each source pattern
    posts in. Each of the five views adds the postings up by one attribute. This view shows which
    source and posting pattern go together, without splitting a stream across the users who post
    through that source. Until version 9 of the simulated case it was called `combinations`."""
    by_two = view(postings, scope, "source_pattern", "identifier", "", "", lambda p: (p.source, p.accounts), True)
    months: dict[tuple, set[str]] = {}
    for posting in postings:
        key = ((posting.source, posting.accounts), scope.period(posting.date).name)
        months.setdefault(key, set()).add(posting.month)

    def posted_in(key: tuple, period: str) -> str | tuple[str, ...] | None:
        found = months.get((key, period), set())
        return "all" if len(found) == 12 else tuple(m for m in MONTHS if m in found) or None

    pattern_id = {row[1]: row[0] for row in patterns.rows}
    names = [p.name for p in scope.periods]
    rows = [
        (
            f"SP{number}",
            key[0],
            pattern_id[key[1]],
            *(posted_in(key, n) for n in names),
            current,
            prior,
            (current or 0) - (prior or 0),
            *entries,
        )
        for number, (key, current, prior, *entries) in enumerate(by_two.rows, start=1)
    ]
    amounts, entry_counts = by_two.columns[1:3], by_two.columns[3:]
    columns = (
        Column("source_pattern", "identifier"),
        Column("source", "identifier"),
        Column("posting_pattern", "identifier"),
        *(
            Column(f"months_{n.lower()}", "text", f"the months of {n} it posts in: all, or the list of months")
            for n in names
        ),
        *amounts,
        Column("amount_change", "amount", f"{amounts[0].name} less {amounts[1].name}", unit=scope.currency),
        *entry_counts,
    )
    return View(
        "Gross activity by journal source and posting pattern, with the months each source pattern posts in.",
        "one journal source and one posting pattern that have entries together",
        "source_pattern",
        columns,
        tuple(rows),
    )


def source_users(postings: Sequence[Posting], scope: Scope) -> View:
    """Gross activity by journal source and posting user. Shows which user accounts posted through
    each journal source, without summing a user across unrelated sources."""
    by_two = view(postings, scope, "source_user", "identifier", "", "", lambda p: (p.source, p.posting_user), True)
    rows = [(f"U{number}", key[0], key[1], *rest) for number, (key, *rest) in enumerate(by_two.rows, start=1)]
    columns = (
        Column("source_user", "identifier"),
        Column("source", "identifier"),
        Column("posting_user", "identifier"),
        *by_two.columns[1:],
    )
    return View(
        "Gross activity by journal source and posting user.",
        "one journal source and one posting user that have entries together",
        "source_user",
        columns,
        tuple(rows),
    )


def lines(selected: Sequence[Posting], selection: str, scope: Scope, patterns: View) -> Lines:
    """One row per selected posting, in the order given, with its Table 18-1 document references."""
    account = scope.account
    pattern_id = {row[1]: row[0] for row in patterns.rows}
    rows = []
    for number, posting in enumerate(selected, start=1):
        docs = posting.documents
        rows.append(
            (
                f"L{number:03d}",
                posting.je,
                posting.date.isoformat(),
                posting.source,
                posting.posting_user,
                pattern_id[posting.accounts],
                posting.other_side(account),
                posting.amount,
                docs.voucher,
                docs.vendor,
                docs.po,
                docs.receiving_report,
                docs.receiving_date.isoformat() if docs.receiving_date else None,
                docs.invoice,
                docs.debit_memo,
                docs.payment,
            )
        )
    return Lines(
        description=(
            f"Selected journal-entry lines posted to {account}, with the Acquisition and payment cycle documents "
            "(Arens Table 18-1) where the transaction has them."
        ),
        grain=f"one journal-entry line posted to {account}",
        selection=selection,
        key="line",
        notes=(
            (
                f"Amounts are gross: the absolute amount posted to {account}; the posting pattern shows whether "
                f"{account} was debited or credited."
            ),
        ),
        columns=(
            Column("line", "identifier"),
            Column("je", "identifier", "the journal entry the line belongs to"),
            Column("posting_date", "period", "date the entry was posted in the ledger"),
            Column("source", "identifier", view="sources"),
            Column("posting_user", "identifier", view="posting_users"),
            Column("posting_pattern", "identifier", view="posting_patterns"),
            Column("other_side_account", "identifier", view="osje"),
            Column("amount", "amount", unit=scope.currency, measure="amount", period=scope.current.name),
            Column("voucher", "identifier", refers_to="a voucher in the acquisitions transaction file"),
            Column("vendor", "identifier", refers_to="a vendor in the accounts payable master file"),
            Column("po", "identifier", refers_to="a purchase order"),
            Column("receiving_report", "identifier", refers_to="a receiving report"),
            Column("receiving_date", "period", "date goods or services were received on the receiving report"),
            Column("invoice", "identifier", refers_to="a vendor's invoice"),
            Column("debit_memo", "identifier", refers_to="a vendor's debit memo for a purchase return or allowance"),
            Column("payment", "identifier", refers_to="a check or electronic payment in the cash disbursements file"),
        ),
        rows=tuple(rows),
    )


def population(
    postings: Sequence[Posting],
    scope: Scope,
    selected: Sequence[Posting] | None = None,
    selection: str = "",
    with_source_views: bool = False,
) -> Population:
    """The population of the account: its views over all the postings, and the lines of the selected
    ones. For a case that asks for `with_source_views`, it adds `source_patterns` (source by posting
    pattern) and `source_users` (source by posting user)."""
    found = views(postings, scope)
    if with_source_views:
        found["source_patterns"] = source_patterns(postings, scope, found["posting_patterns"])
        found["source_users"] = source_users(postings, scope)
    chosen = lines(selected, selection, scope, found["posting_patterns"]) if selected is not None else None
    return Population(scope, found, chosen)


def dumps(value, indent: int = 0) -> str:
    """JSON with each list or object of plain values on one line, and each list or object that holds
    a list or object spread over several lines. A tuple, such as a cell's list of months, counts as
    a plain value, so a row that holds one stays on one line."""
    inside = value.values() if isinstance(value, dict) else value if isinstance(value, list) else None
    if inside is None or not any(isinstance(v, (list, dict)) for v in inside):
        return json.dumps(value, ensure_ascii=False)
    pad, inner = " " * indent, " " * (indent + 2)
    if isinstance(value, dict):
        items = [f"{inner}{json.dumps(k)}: {dumps(v, indent + 2)}" for k, v in value.items()]
        return "{\n" + ",\n".join(items) + f"\n{pad}}}"
    return "[\n" + ",\n".join(f"{inner}{dumps(v, indent + 2)}" for v in value) + f"\n{pad}]"
