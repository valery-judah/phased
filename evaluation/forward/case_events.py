"""A case's events.yaml as types: what is known to have happened in the case, and so its answer key.

Both readers of the file use these types: evaluation/forward/case_from_events.py builds the case's
bundle.json from it, and evaluation/evals/streams.py checks a run's answers against it. Read a file
with artifacts' `read(Events, ...)`. A key the types don't name, a value outside one of the lists
below, or a broken rule of `Events` is an error, and the error names every problem.
"""

from __future__ import annotations

import datetime as dt
from typing import Literal

from artifacts import Shape
from pydantic import AliasChoices, Field, model_validator

AuditFocus = Literal[
    "process_and_controls", "period_change", "cutoff", "classification", "completeness", "accrual_reversal"
]
"""What an auditor would ask about an event."""
Cycle = Literal[
    "Sales and collection",
    "Acquisition and payment",
    "Payroll and personnel",
    "Inventory and warehousing",
    "Capital acquisition and repayment",
    "Cash and financial instruments",
]
"""The transaction cycles of Arens."""
TransactionClass = Literal["acquisitions", "cash_disbursements", "purchase_returns", "general_journal"]
BusinessFunction = Literal[
    "processing_purchase_orders",
    "receiving_goods_and_services",
    "recognizing_the_liability",
    "processing_cash_disbursements",
    "period_end_adjustment",
]
BalanceObjective = Literal[
    "detail_tie_in", "existence", "completeness", "accuracy", "classification", "cutoff", "obligations"
]
"""The balance-related audit objectives (Arens Table 18-5)."""


class Event(Shape):
    """One stream of activity in a case's events.yaml, posted once on each of its dates."""

    id: str
    transaction_class: TransactionClass
    business_function: BusinessFunction
    what: str
    source: str
    posting_user: str = Field(validation_alias=AliasChoices("posting_user", "preparer"))
    """The user account the entries are posted under: a person or a system account. Version 1 of
    the three event cases names it `preparer`, and evaluation/evals/streams.py still reads those
    files."""
    debit: str
    credit: str
    amount: int | dict[str, int]
    """One amount, or one per period."""
    dates: tuple[tuple[dt.date, ...], ...]
    """The posting dates, one list per period."""
    audit_focus: tuple[AuditFocus, ...] = ()

    def amount_in(self, period: str) -> int:
        return self.amount[period] if isinstance(self.amount, dict) else self.amount

    @property
    def posted_on(self) -> tuple[dt.date, ...]:
        """Every posting date, in the order of the file."""
        return tuple(date for of_period in self.dates for date in of_period)


class DetailItem(Shape):
    """One selected current-period entry in test_of_details, with its Table 18-1 documents and its
    audit answer key."""

    event: str
    posting_date: dt.date
    voucher: str | None
    vendor: str | None
    po: str | None
    receiving_report: str | None
    receiving_date: dt.date | None
    invoice: str | None
    debit_memo: str | None
    payment: str | None
    objective: BalanceObjective
    finding: str
    procedure: str


class TestOfDetails(Shape):
    """The selected current-period lines and their Table 18-1 document trail, for the Accounts
    payable test of details."""

    selection: str
    items: tuple[DetailItem, ...]


class Events(Shape):
    """A case's events.yaml: what is known to have happened, and so the answer key."""

    entity: str
    cycle: Cycle
    account: str
    currency: str
    current_period: str
    prior_period: str
    years: dict[str, int]
    """Period -> its calendar year."""
    events: tuple[Event, ...]
    test_of_details: TestOfDetails | None = None

    @model_validator(mode="after")
    def _events_fit_the_case(self) -> Events:
        """Every event posts to the case's account, on dates in the case's two years."""
        problems = []
        for event in self.events:
            if self.account not in (event.debit, event.credit):
                problems.append(f"{event.id}: {self.account} is on neither side")
            outside = [date for date in event.posted_on if date.year not in self.years.values()]
            if outside:
                problems.append(f"{event.id}: {outside[0]} is not in the years {self.years}")
        if problems:
            raise ValueError("; ".join(problems))
        return self
