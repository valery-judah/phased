"""The routine activities of the Acquisition and payment cycle: the business a scheme is hidden in.

How often each happens and for how much is a first guess, not calibrated to any ledger.
"""

from __future__ import annotations

import datetime as dt
import math
import random
from dataclasses import dataclass, field
from typing import TypeVar

from .company import DAY, Activity, Company, business_days_after
from .records import K_NOVAK, S_REID, SYS_MATCH, SYS_PAY, T_BAKER, Account, Source, User, Vendor, VendorInvoice

MERCHANDISE = "merchandise"
SERVICES = "services"
CLERKS = {K_NOVAK: 0.55, T_BAKER: 0.45}  # the share of service vendors each clerk looks after
SERVICE_EXPENSES = {  # the share of service vendors whose invoices go to each expense account
    Account.REPAIRS: 0.35,
    Account.UTILITIES: 0.25,
    Account.PROFESSIONAL_FEES: 0.20,
    Account.FREIGHT: 0.20,
}
BUSINESS_DAYS_A_YEAR = 261
T = TypeVar("T")


def how_many(rng: random.Random, a_year: float) -> int:
    """How many times today something happens that happens about `a_year` times a year
    (a Poisson draw)."""
    limit, count, product = math.exp(-a_year / BUSINESS_DAYS_A_YEAR), 0, rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


def of_year(a_year: dict[int, int], today: dt.date) -> int:
    """The number for today's year. Before the first year listed, the company was as busy as in
    that year."""
    return a_year.get(today.year, a_year[min(a_year)])


def lognormal(rng: random.Random, median: int, sigma: float) -> int:
    return max(1, round(rng.lognormvariate(math.log(median), sigma)))


def one_of(rng: random.Random, shares: dict[T, float]) -> T:
    return rng.choices(list(shares), weights=list(shares.values()))[0]


class InvoiceNumbers:
    """A vendor numbers its own invoices and has other customers, so the company sees rising numbers
    with gaps."""

    def __init__(self) -> None:
        self.last: dict[str, int] = {}

    def next(self, vendor: Vendor, rng: random.Random) -> str:
        if vendor.id not in self.last:
            self.last[vendor.id] = rng.randint(10000, 80000)
        self.last[vendor.id] += rng.randint(20, 400)
        return f"INV-{self.last[vendor.id]}"


@dataclass
class VendorMaintenance(Activity):
    """S.REID keeps the vendor master file: the vendors the company already has, and a few new ones
    a year. A new vendor requested while S.REID is away waits for their return."""

    existing: dict[str, int]  # what they supply -> how many vendors the company has when the clock starts
    new_a_year: dict[int, int]  # year -> about how many vendors are added
    no_tax_registration: float = 0.1  # the share of service vendors that are small traders with no tax registration
    waiting: int = field(default=0, init=False)  # new vendors requested and not yet created

    def start(self, co: Company) -> None:
        rng = co.rng("vendor maintenance")
        old = [
            (co.today - rng.randrange(365, 9 * 365) * DAY, supplies)
            for supplies, count in self.existing.items()
            for _ in range(count)
        ]
        for created, supplies in sorted(old):
            self.create(co, rng, supplies, created)

    def day(self, co: Company) -> None:
        rng = co.rng("vendor maintenance")
        self.waiting += how_many(rng, self.new_a_year.get(co.today.year, 0))
        if co.at_work(S_REID):
            for _ in range(self.waiting):
                self.create(co, rng, one_of(rng, {supplies: float(count) for supplies, count in self.existing.items()}))
            self.waiting = 0

    def create(self, co: Company, rng: random.Random, supplies: str, created: dt.date | None = None) -> None:
        registered = supplies != SERVICES or rng.random() >= self.no_tax_registration
        co.create_vendor(S_REID, supplies, tax_registration=registered, created=created)


@dataclass
class Supplier:
    """What the company's buying from one vendor looks like."""

    vendor: Vendor
    usual: int  # the usual amount of one order or invoice
    often: int  # how often the company buys from it, against the other vendors of the activity
    wait: float = 0.0  # business days until the next order or invoice
    late: float | None = None  # how many business days the last one came after its regular day; None before the first
    account: Account | None = None  # for a service: the expense account its invoices go to
    clerk: User | None = None  # for a service: the clerk who enters its invoices


@dataclass
class RegularBuying(Activity):
    """Buying from the same vendors again and again. Each vendor has its usual amount and its own
    rhythm, so one year looks much like the next. How far the vendors' usual amounts are apart
    (`between_vendors`) and how far one vendor's amounts are apart (`within_vendor`) are the sigmas
    of lognormal draws."""

    a_year: dict[int, int]  # year -> about how many orders or invoices, over all the vendors
    median: int = 0  # the usual amount of the vendor in the middle
    between_vendors: float = 0.0
    within_vendor: float = 0.25
    suppliers: list[Supplier] = field(default_factory=list, init=False)
    invoices: InvoiceNumbers = field(default_factory=InvoiceNumbers, init=False)
    name = ""  # names the activity's run of random numbers
    supplies = ""  # the vendors the activity buys from

    def day(self, co: Company) -> None:
        rng = co.rng(self.name)
        known = {s.vendor.id for s in self.suppliers}
        for vendor in co.vendors:
            if vendor.supplies == self.supplies and vendor.id not in known:
                self.suppliers.append(self.meet(vendor, rng))
        a_year_each = of_year(self.a_year, co.today) / sum(s.often for s in self.suppliers)
        for supplier in self.suppliers:
            gap = BUSINESS_DAYS_A_YEAR / (a_year_each * supplier.often)  # business days from one to the next
            if supplier.late is None:
                supplier.wait, supplier.late = rng.uniform(0, gap), 0.0
            supplier.wait -= 1
            while supplier.wait <= 0:
                late = rng.uniform(0, 0.3) * gap  # a little after its regular day, which itself does not drift
                supplier.wait += gap + late - supplier.late
                supplier.late = late
                self.buy(co, rng, supplier, max(1, round(supplier.usual * rng.lognormvariate(0, self.within_vendor))))

    def meet(self, vendor: Vendor, rng: random.Random) -> Supplier:
        """Start buying from a vendor: a few are bought from often, most now and then."""
        return Supplier(vendor, lognormal(rng, self.median, self.between_vendors), rng.choice((1, 1, 3, 3, 3, 6)))

    def buy(self, co: Company, rng: random.Random, supplier: Supplier, amount: int) -> None:
        raise NotImplementedError


@dataclass
class Purchasing(RegularBuying):
    """Merchandise is bought on purchase orders. The goods arrive 3 to 10 business days after the
    order, and the vendor's invoice up to 5 business days after the goods."""

    median: int = 18_000
    between_vendors: float = 0.6
    name = "purchasing"
    supplies = MERCHANDISE

    def buy(self, co: Company, rng: random.Random, supplier: Supplier, amount: int) -> None:
        goods_arrive = business_days_after(co.today, rng.randint(3, 10))
        co.order_goods(
            supplier.vendor,
            amount,
            goods_arrive=goods_arrive,
            invoice=self.invoices.next(supplier.vendor, rng),
            invoice_arrives=business_days_after(goods_arrive, rng.randint(0, 5)),
        )


class Receiving(Activity):
    """The warehouse counts the goods that arrive and writes a receiving report."""

    def day(self, co: Company) -> None:
        for purchase in co.purchases:
            if purchase.goods_arrive == co.today:
                co.receive_goods(purchase)


@dataclass
class InvoiceMatching(Activity):
    """SYS_MATCH records a vendor's invoice as a voucher when the invoice agrees with its order and
    receiving report. While the match is stopped, a clerk checks each invoice against its order and
    receiving report and posts it by hand in the same transaction, on the day it arrives: the entry
    keeps the source ACQ-MATCH and carries the clerk's user id, T.BAKER's, or K.NOVAK's on a day
    T.BAKER is away. Nobody tells the auditor."""

    stopped: tuple[dt.date, dt.date] | None = None  # first and last day the match is stopped
    posts_through = Source.ACQ_MATCH
    posted_by = (SYS_MATCH,)
    expected_accounts = (Account.INVENTORY,)
    understood = (
        "Merchandise is bought on purchase orders. When a vendor's invoice agrees with its order and receiving "
        "report, SYS_MATCH records it through ACQ-MATCH to Inventory."
    )

    def day(self, co: Company) -> None:
        user = SYS_MATCH
        if self.stopped and self.stopped[0] <= co.today <= self.stopped[1]:
            user = T_BAKER if co.at_work(T_BAKER) else K_NOVAK
        for purchase in co.purchases:
            if purchase.invoice_arrives == co.today:
                if not purchase.receiving_report:
                    raise ValueError(f"{purchase.order.number}: the invoice arrived before the goods were received")
                co.enter_voucher(
                    purchase.invoice,
                    source=Source.ACQ_MATCH,
                    posting_user=user,
                    debit=Account.INVENTORY,
                    label=purchase.label,
                    purchase=purchase,
                )


@dataclass
class ServiceVouchers(RegularBuying):
    """An invoice for a service has no receiving report (Arens Table 18-2, note), and in this
    company no order either. A vendor's invoices go to one expense account and to one of the two
    clerks, who enters each invoice on the day it arrives. On a day that clerk is away, the other
    clerk enters it."""

    median: int = 6_000
    between_vendors: float = 0.8
    name = "service vouchers"
    supplies = SERVICES
    posts_through = Source.AP_NONPO
    posted_by = (K_NOVAK, T_BAKER)
    expected_accounts = tuple(SERVICE_EXPENSES)
    understood = (
        "Invoices for services have no purchase order and no receiving report. K.NOVAK and T.BAKER enter them "
        "through AP-NONPO to Repairs and maintenance, Utilities, Professional fees or Freight and distribution "
        "expense. Each vendor's invoices go to one of the two clerks, and the other covers absences."
    )

    def meet(self, vendor: Vendor, rng: random.Random) -> Supplier:
        supplier = super().meet(vendor, rng)
        supplier.account, supplier.clerk = one_of(rng, SERVICE_EXPENSES), one_of(rng, CLERKS)
        return supplier

    def buy(self, co: Company, rng: random.Random, supplier: Supplier, amount: int) -> None:
        assert supplier.account and supplier.clerk
        invoice = VendorInvoice(self.invoices.next(supplier.vendor, rng), supplier.vendor, amount)
        cover = next(clerk for clerk in CLERKS if clerk != supplier.clerk)
        posting_user = supplier.clerk if co.at_work(supplier.clerk) else cover
        co.enter_voucher(invoice, source=Source.AP_NONPO, posting_user=posting_user, debit=supplier.account)


@dataclass
class PurchaseReturns(Activity):
    """Some merchandise goes back to its vendor, and T.BAKER records the debit memo, after their
    return if they are away."""

    returns_a_year: dict[int, int]
    median: int = 4_000
    sigma: float = 0.7
    waiting: list[tuple[Vendor, int]] = field(default_factory=list, init=False)  # returns not yet recorded
    posts_through = Source.DM_JOURNAL
    posted_by = (T_BAKER,)
    expected_accounts = (Account.RETURNS,)
    understood = (
        "T.BAKER records a vendor's debit memo for goods returned through DM-JOURNAL to Purchase returns and "
        "allowances."
    )

    def day(self, co: Company) -> None:
        rng = co.rng("purchase returns")
        vendors = [v for v in co.vendors if v.supplies == MERCHANDISE]
        for _ in range(how_many(rng, of_year(self.returns_a_year, co.today))):
            self.waiting.append((rng.choice(vendors), lognormal(rng, self.median, self.sigma)))
        if co.at_work(T_BAKER):
            for vendor, amount in self.waiting:
                co.enter_debit_memo(vendor, amount, posting_user=T_BAKER)
            self.waiting.clear()


class PaymentRun(Activity):
    """Each Friday, SYS_PAY pays every voucher that is due by that Friday under its vendor's
    payment terms."""

    posts_through = Source.CD_RUN
    posted_by = (SYS_PAY,)
    expected_accounts = (Account.CASH,)
    understood = (
        "SYS_PAY pays the vouchers that are due every Friday through CD-RUN from Cash in bank, one entry per voucher."
    )

    def day(self, co: Company) -> None:
        if co.today.weekday() == 4:
            for voucher in co.vouchers:
                if voucher.payment is None and voucher.due <= co.today:
                    co.pay(voucher)
