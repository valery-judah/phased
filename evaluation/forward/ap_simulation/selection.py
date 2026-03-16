"""Rules that extract a subpopulation of the current period's entries. A rule over the year, such as
vouchers without an order, selects lines for substantive tests of transactions (Phase II). A rule
around the period end, such as entries of the last month, selects lines for cutoff, one of the tests
of details of balances (Phase III) (docs/domain/domain-concepts.md, "Phase and stage").

A case's `lines` hold every current-period entry that meets one of the rules the case names.
Narrowing them to the selected items that an auditor and the helper read isn't built yet
(docs/workstreams/ws001_audit_procedures.md, section 3.2).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from je_population import Scope  # evaluation/forward/ is on the path: see case_from_scenario.py

from .records import JournalEntry, Payment, Voucher


@dataclass(frozen=True)
class Rule:
    id: str
    says: str  # the rule in words, as the bundle's `selection` states it
    picks: Callable[[JournalEntry], bool]


def voucher_of(entry: JournalEntry) -> Voucher | None:
    """The voucher an entry records or pays; None for a debit memo."""
    document = entry.document
    if isinstance(document, Voucher):
        return document
    return document.voucher if isinstance(document, Payment) else None


def rules(scope: Scope, approval_limit: int) -> dict[str, Rule]:
    """The rules a case can name, by id."""
    period = scope.current

    def without_order(entry: JournalEntry) -> bool:
        voucher = voucher_of(entry)
        return voucher is not None and voucher.order is None

    def at_limit_or_over(entry: JournalEntry) -> bool:
        voucher = voucher_of(entry)
        return voucher is not None and voucher.amount >= approval_limit

    def unpaid_at_period_end(entry: JournalEntry) -> bool:
        voucher = entry.document
        return isinstance(voucher, Voucher) and (voucher.payment is None or voucher.payment.date.year > period.year)

    found = [
        Rule(
            "new-vendors",
            f"entries for vendors created in {period.name}: their vouchers, the payments of those vouchers and "
            "their debit memos",
            lambda entry: entry.vendor.created.year == period.year,
        ),
        Rule(
            "without-order",
            "vouchers recorded without a purchase order, and the payments of those vouchers",
            without_order,
        ),
        Rule(
            "at-limit-or-over",
            f"vouchers of {approval_limit:,} {scope.currency} or more, and the payments of those vouchers",
            at_limit_or_over,
        ),
        Rule("last-month", f"entries posted in the last month of {period.name}", lambda entry: entry.date.month == 12),
        Rule("unpaid-at-period-end", f"vouchers not paid by the end of {period.name}", unpaid_at_period_end),
    ]
    return {rule.id: rule for rule in found}
