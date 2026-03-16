"""The simulated company: its books, its two controls, who is away on which day, and the clock that
runs its activities.

An activity is something that goes on in the business: purchasing, the clerks who enter invoices,
the payment run, a scheme. On every business day the clock lets each activity act once. What an
activity does goes through the company's books below, so routine work and a scheme leave the same
kind of records.
"""

from __future__ import annotations

import datetime as dt
import random
from dataclasses import dataclass, field

from .records import (
    BACKGROUND,
    BUDGET_HOLDER,
    R_HALE,
    SYS_PAY,
    Account,
    DebitMemo,
    JournalEntry,
    Payment,
    Purchase,
    PurchaseOrder,
    ReceivingReport,
    Source,
    User,
    Vendor,
    VendorInvoice,
    Voucher,
)

DAY = dt.timedelta(days=1)


def business_days_after(date: dt.date, days: int) -> dt.date:
    while days:
        date += DAY
        days -= date.weekday() < 5
    return date


@dataclass(frozen=True)
class VoucherApproval:
    """Control over vouchers that have no order. A voucher matched to an order and a receiving
    report needs no approval: the match is its control."""

    limit: int
    id: str = "non-po-approval"
    weakness: str = "R.HALE approves a weekly list of vouchers and does not see the invoices."

    @property
    def rule(self) -> str:
        return (
            f"A voucher without an order needs R.HALE's approval, and at {self.limit:,} or more the budget "
            "holder's as well."
        )

    def approvers(self, amount: int, matched: bool) -> tuple[User, ...]:
        if matched:
            return ()
        return (R_HALE,) if amount < self.limit else (R_HALE, BUDGET_HOLDER)


@dataclass(frozen=True)
class VendorMasterAccess:
    """Control over who creates vendors: the users listed, each from the date given."""

    since: dict[User, dt.date]
    id: str = "vendor-master-separation"
    rule: str = "Only vendor master maintenance creates or changes vendors; nobody who enters vouchers does."
    weakness: str = "After a staff cut an accounts payable clerk is the backup, and can create vendors too."

    def allows(self, user: User, date: dt.date) -> bool:
        return user in self.since and self.since[user] <= date


@dataclass(frozen=True)
class Leave:
    """The days people are away from work: annual leave and sick days. Someone away posts and
    creates nothing that day. An automated user is never away."""

    away: dict[User, frozenset[dt.date]]

    @classmethod
    def draw(
        cls,
        rng: random.Random,
        people: tuple[User, ...],
        years: tuple[int, ...],
        blocks: tuple[int, ...],
        sick_days: int,
        fixed: dict[User, tuple[dt.date, dt.date]],
    ) -> Leave:
        """Each person's leave in each year: `blocks` of annual leave, each that many business
        days, and `sick_days` single days. `fixed` is leave a scenario states, from its first to its
        last day. Nobody is away on a day someone else is: the two clerks cover each other, and
        K.NOVAK covers S.REID."""
        away = {user: set(business_days(first, last)) for user, (first, last) in fixed.items()}
        for person in people:
            days = away.setdefault(person, set())
            for year in years:
                year_days = business_days(dt.date(year, 1, 1), dt.date(year, 12, 31))
                for length in (*blocks, *(1,) * sick_days):
                    while True:
                        start = rng.randrange(len(year_days) - length + 1)
                        block = year_days[start : start + length]
                        if not any(day in taken for taken in away.values() for day in block):
                            break
                    days.update(block)
        return cls({user: frozenset(days) for user, days in away.items()})

    def at_work(self, user: User, date: dt.date) -> bool:
        return date not in self.away.get(user, frozenset())

    def periods(self, user: User) -> list[tuple[dt.date, dt.date]]:
        """The days away as runs of business days: the first and the last day of each."""
        runs: list[tuple[dt.date, dt.date]] = []
        for day in sorted(self.away.get(user, ())):
            if runs and business_days_after(runs[-1][1], 1) == day:
                runs[-1] = (runs[-1][0], day)
            else:
                runs.append((day, day))
        return runs


def business_days(first: dt.date, last: dt.date) -> list[dt.date]:
    days = (first + n * DAY for n in range((last - first).days + 1))
    return [day for day in days if day.weekday() < 5]


@dataclass
class Company:
    seed: int
    today: dt.date
    approval: VoucherApproval
    vendor_master: VendorMasterAccess
    leave: Leave
    vendors: list[Vendor] = field(default_factory=list)
    purchases: list[Purchase] = field(default_factory=list)
    vouchers: list[Voucher] = field(default_factory=list)
    ledger: list[JournalEntry] = field(default_factory=list)
    diary: list[str] = field(default_factory=list)  # what the schemes and twins did, day by day, in words
    first_vendor_number: int = 801
    _last_number: dict[tuple[str, int], int] = field(default_factory=dict)
    _rngs: dict[str, random.Random] = field(default_factory=dict)

    def rng(self, activity: str) -> random.Random:
        """The activity's own run of random numbers, so that adding or removing one activity doesn't
        change what the others draw. That is what makes the case with a scheme and the case without
        it differ only by the scheme."""
        if activity not in self._rngs:
            self._rngs[activity] = random.Random(f"{self.seed}/{activity}")
        return self._rngs[activity]

    def number(self, document: str) -> str:
        """The next number of a document the company numbers itself, counted within the year."""
        key = (document, self.today.year)
        self._last_number[key] = self._last_number.get(key, 0) + 1
        return f"{document}-{self.today.year % 100}{self._last_number[key]:04d}"

    def at_work(self, user: User) -> bool:
        return self.leave.at_work(user, self.today)

    def note(self, label: str, text: str) -> None:
        if label != BACKGROUND:
            self.diary.append(f"{self.today}  {label:<26}{text}")

    def create_vendor(
        self,
        by: User,
        supplies: str,
        *,
        name: str | None = None,
        tax_registration: bool = True,
        payment_terms_days: int = 30,
        created: dt.date | None = None,
        label: str = BACKGROUND,
    ) -> Vendor:
        """Add a vendor to the master file. `created` is for the vendors the company had before the
        clock started."""
        created = created or self.today
        if not self.vendor_master.allows(by, created):
            raise PermissionError(f"{by} cannot create a vendor on {created}")
        if not self.leave.at_work(by, created):
            raise ValueError(f"{by} is away on {created} and cannot create a vendor")
        number = self.first_vendor_number + len(self.vendors)
        vendor = Vendor(f"V-{number}", created, by, supplies, tax_registration, payment_terms_days, name, label)
        self.vendors.append(vendor)
        self.note(label, f"{by} creates vendor {vendor.id} {name}")
        return vendor

    def order_goods(
        self,
        vendor: Vendor,
        amount: int,
        *,
        goods_arrive: dt.date,
        invoice: str,
        invoice_arrives: dt.date,
        label: str = BACKGROUND,
    ) -> Purchase:
        """Raise a purchase order. Receiving and the three-way match act on the purchase on the
        days given."""
        order = PurchaseOrder(self.number("PO"), vendor, amount, self.today)
        purchase = Purchase(order, goods_arrive, VendorInvoice(invoice, vendor, amount), invoice_arrives, label)
        self.purchases.append(purchase)
        self.note(label, f"purchasing orders goods from {vendor.id} with {order.number}, {amount:,}")
        return purchase

    def receive_goods(self, purchase: Purchase) -> None:
        purchase.receiving_report = ReceivingReport(self.number("RR"), purchase.order, self.today)
        self.note(
            purchase.label,
            f"goods of {purchase.order.number} arrive, receiving report {purchase.receiving_report.number}",
        )

    def enter_voucher(
        self,
        invoice: VendorInvoice,
        *,
        source: Source,
        posting_user: User,
        debit: Account,
        label: str = BACKGROUND,
        purchase: Purchase | None = None,
    ) -> Voucher:
        """Record a vendor's invoice as a liability and post it. An invoice for goods comes with
        its purchase."""
        vendor, amount = invoice.vendor, invoice.amount
        voucher = Voucher(
            self.number("VCH"),
            invoice,
            self.today,
            due=self.today + vendor.payment_terms_days * DAY,
            approved_by=self.approval.approvers(amount, matched=purchase is not None),
            label=label,
            order=purchase.order if purchase else None,
            receiving_report=purchase.receiving_report if purchase else None,
        )
        if purchase:
            purchase.voucher = voucher
        self.vouchers.append(voucher)
        self.post(source, posting_user, debit, Account.PAYABLE, amount, voucher, label)
        approval = f", approved by {' and '.join(map(str, voucher.approved_by))}" if voucher.approved_by else ""
        self.note(
            label,
            f"{posting_user} enters {voucher.number}: invoice {invoice.number} of {vendor.id}, {amount:,}{approval}",
        )
        return voucher

    def enter_debit_memo(self, vendor: Vendor, amount: int, *, posting_user: User, label: str = BACKGROUND) -> None:
        """Record goods returned to a vendor: less is owed to it."""
        memo = DebitMemo(self.number("DM"), vendor, amount, self.today)
        self.post(Source.DM_JOURNAL, posting_user, Account.PAYABLE, Account.RETURNS, amount, memo, label)

    def pay(self, voucher: Voucher) -> None:
        voucher.payment = Payment(self.number("EFT"), voucher, self.today)
        self.post(Source.CD_RUN, SYS_PAY, Account.PAYABLE, Account.CASH, voucher.amount, voucher.payment, voucher.label)
        self.note(voucher.label, f"{SYS_PAY} pays {voucher.number} with {voucher.payment.number}")

    def post(
        self,
        source: Source,
        posting_user: User,
        debit: Account,
        credit: Account,
        amount: int,
        document: Voucher | DebitMemo | Payment,
        label: str,
    ) -> None:
        if not self.at_work(posting_user):
            raise ValueError(f"{posting_user} is away on {self.today} and cannot post")
        self.ledger.append(
            JournalEntry(self.number("JE"), self.today, source, posting_user, debit, credit, amount, document, label)
        )


class Activity:
    """Something that goes on in the business."""

    label = BACKGROUND
    understood: str | None = None  # how the auditor understood it last year, if they knew of it
    posts_through: Source | None = None  # the journal source of an understood activity
    posted_by: tuple[User, ...] = ()  # the posting users expected for that source
    expected_accounts: tuple[Account, ...] = ()  # the other-side accounts expected for the activity

    def start(self, co: Company) -> None:
        """Called once, before the first day."""

    def day(self, co: Company) -> None:
        """Called on every business day, after the activities listed before this one."""


def run(co: Company, activities: list[Activity], until: dt.date) -> None:
    """Let every activity act on each business day from the company's `today` to `until`."""
    for activity in activities:
        activity.start(co)
    while co.today <= until:
        if co.today.weekday() < 5:
            for activity in activities:
                activity.day(co)
        co.today += DAY
