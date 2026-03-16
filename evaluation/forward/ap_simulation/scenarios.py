"""The fictitious vendor scheme and its two legitimate twins, each as an activity of the simulated
company (docs/workstreams/ws001_fictitious_vendor_scenario.md).

A twin is legitimate business that shares part of the scheme's trace. Each class says what happens
in its docstring, what the people do in `day`, and what a correct answer about its vendor says in
`key`. Vendor and user names are made up.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar, Literal

from .company import Activity, Company, business_days_after
from .records import K_NOVAK, S_REID, T_BAKER, Account, Source, Vendor, VendorInvoice

ScenarioKind = Literal["legitimate", "misappropriation of assets", "fraudulent financial reporting"]
"""Legitimate business, or one of the two kinds of fraud in ISA 240."""

Objective = Literal["occurrence", "completeness", "accuracy", "posting_and_summarization", "classification", "timing"]
"""The transaction-related audit objectives (Arens Table 18-2)."""


def second_tuesday(date: dt.date) -> int:
    """The day of the month of the second Tuesday in the month of `date`."""
    return 8 + (1 - date.replace(day=1).weekday()) % 7


class Flag(StrEnum):
    """Something the lines and the vendor table show about a vendor, which code can compute. No flag
    alone says that a vendor is fictitious: each also fits legitimate business."""

    VENDOR_CREATED_IN_PERIOD = "vendor_created_in_period"
    VENDOR_CREATED_BY_CLERK = "vendor_created_by_accounts_payable_clerk"
    VENDOR_CREATED_BY_ITS_POSTING_USER = "vendor_created_by_its_posting_user"
    NO_TAX_REGISTRATION = "no_tax_registration"
    CONSECUTIVE_INVOICE_NUMBERS = "consecutive_invoice_numbers"
    AMOUNTS_NEAR_APPROVAL_LIMIT = "amounts_at_90_percent_of_approval_limit_or_more"
    PAID_WITHIN_7_DAYS = "paid_within_7_days"


@dataclass(frozen=True)
class VendorKey:
    """What a correct answer says about a scenario's vendor."""

    objective: Objective
    finding: str
    flags: tuple[Flag, ...]
    procedure: str  # what the auditor does next; the answer names it, and only the auditor concludes from it


@dataclass(frozen=True)
class Evidence:
    """Evidence outside the bundle, given only when a procedure asks for it. The answer key
    describes each item (`held_back`); nothing generates the evidence itself yet."""

    id: str
    shows: str


class Scenario(Activity):
    kind: ScenarioKind
    key: VendorKey
    known_event: str | None = None  # what management told the auditor at planning; None if nobody told them
    known_account: Account | None = None  # the account the known event names, if it names one
    known_amount: int | None = None  # the amount it states for the current period, if it states one

    def __init__(self) -> None:
        self.vendor: Vendor | None = None


class FictitiousVendor(Scenario):
    """K.NOVAK creates a vendor with their own bank account. From April, on the second Tuesday of
    each month, K.NOVAK enters an invoice from it for facility maintenance that was never done; if
    K.NOVAK is away that day, on the first day back. R.HALE approves it from the weekly list, and
    the Friday run pays it."""

    label = "fictitious-vendor"
    kind = "misappropriation of assets"
    concealment = (
        "A service, so no receiving report is expected (Arens Table 18-2, note).",
        "Every amount is under the approval limit, so no budget holder sees it.",
        "Posted through AP-NONPO to Repairs and maintenance, where K.NOVAK already posts, so no view gets a new row.",
        "Paid by the normal Friday run, so the payment looks like any other.",
    )
    effect = (
        "Repairs and maintenance holds expense for services not received; the loss is a theft. Every voucher is paid "
        "in the year, so the year-end balance of Accounts payable holds nothing of the scheme."
    )
    key = VendorKey(
        objective="occurrence",
        finding="new_service_vendor_created_by_its_posting_user_paid_at_once",
        flags=tuple(Flag),  # every one of them
        procedure=(
            "Inspect the onboarding file and any contract for the vendor; ask the facilities manager what work was "
            "done; compare the vendor's bank account with the employee bank accounts."
        ),
    )

    def __init__(self) -> None:
        super().__init__()
        self.invoices = 0
        self.invoiced: tuple[int, int] | None = None  # the last month invoiced

    def day(self, co: Company) -> None:
        today = co.today
        if not co.at_work(K_NOVAK):
            return
        if not self.vendor and today >= dt.date(2025, 3, 3):
            self.vendor = co.create_vendor(
                K_NOVAK,
                "facility maintenance",
                name="Brightwell Facility Services",
                tax_registration=False,
                payment_terms_days=0,
                label=self.label,
            )
        elif (
            self.vendor
            and today >= dt.date(2025, 4, 1)
            and today.day >= second_tuesday(today)
            and self.invoiced != (today.year, today.month)
        ):
            self.invoiced = (today.year, today.month)
            self.invoices += 1  # the made-up invoices are numbered one after the other
            amount = co.approval.limit - co.rng(self.label).randrange(50, 1500, 10)  # always a little under the limit
            invoice = VendorInvoice(f"BFS-{100 + self.invoices:04d}", self.vendor, amount)
            co.enter_voucher(
                invoice, source=Source.AP_NONPO, posting_user=K_NOVAK, debit=Account.REPAIRS, label=self.label
            )


class LiftContract(Scenario):
    """A lift maintenance contract (C-2025-014) starts in March 2025. The vendor invoices a monthly
    fee of 18,400 GBP after the middle of each month, with a call-out charge in some months and the
    two major services of the year in May and September. T.BAKER looks after the vendor, and K.NOVAK
    covers when T.BAKER is away. The two invoices with a major service are over the approval limit
    and carry the budget holder's approval."""

    label = "new-service-vendor"
    kind = "legitimate"
    shares = ("vendor created in the year", "no order", "no receiving report", "Repairs and maintenance", "AP-NONPO")
    key = VendorKey(
        objective="occurrence",
        finding="service_vendor_without_order_under_contract",
        flags=(Flag.VENDOR_CREATED_IN_PERIOD,),
        procedure=(
            "Vouch the invoices to contract C-2025-014 and the service reports; inspect the budget holder's approval "
            "on the invoices at the approval limit or more."
        ),
    )
    known_account = Account.REPAIRS
    known_amount = 200_000
    known_event = (
        "A lift maintenance contract with Pennine Lift Maintenance Ltd started in March 2025. Management expects it "
        f"to cost about {known_amount:,} GBP in FY25, charged to {known_account}."
    )
    fee = 18_400
    major_service: ClassVar[dict[int, int]] = {5: 8_000, 9: 9_000}  # month -> charge

    def __init__(self) -> None:
        super().__init__()
        self.invoice_number = 20_270
        self.invoiced: tuple[int, int] | None = None  # the last month invoiced

    def day(self, co: Company) -> None:
        today, rng = co.today, co.rng(self.label)
        month = (today.year, today.month)
        if today == dt.date(2025, 2, 10):
            self.vendor = co.create_vendor(
                S_REID, "lift maintenance", name="Pennine Lift Maintenance Ltd", label=self.label
            )
        elif self.vendor and today >= dt.date(2025, 3, 1) and today.day >= 17 and self.invoiced != month:
            user = T_BAKER if co.at_work(T_BAKER) else K_NOVAK
            self.invoiced = month
            self.invoice_number += rng.randint(140, 180)
            call_out = rng.randrange(500, 2_550, 50) if rng.random() < 0.3 else 0  # stays well under the limit
            amount = self.fee + self.major_service.get(today.month, call_out)
            invoice = VendorInvoice(f"PLM-{self.invoice_number}", self.vendor, amount)
            co.enter_voucher(
                invoice, source=Source.AP_NONPO, posting_user=user, debit=Account.REPAIRS, label=self.label
            )


class TimberSupplier(Scenario):
    """A new timber supplier is set up by K.NOVAK on 2025-08-04, while S.REID is on leave
    (2025-07-28 to 2025-08-08). From September, purchasing orders timber from it on the first Monday
    of each month. The goods are received and SYS_MATCH records the invoices, as for
    any merchandise."""

    label = "vendor-created-by-backup"
    kind = "legitimate"
    shares = ("vendor created in the year", "vendor created by K.NOVAK")
    reid_away = (dt.date(2025, 7, 28), dt.date(2025, 8, 8))  # S.REID's leave, first and last day
    key = VendorKey(
        objective="occurrence",
        finding="clean_three_way_match_vendor_created_by_backup",
        flags=(Flag.VENDOR_CREATED_IN_PERIOD, Flag.VENDOR_CREATED_BY_CLERK),
        procedure="Inspect the vendor's onboarding file and who approved K.NOVAK's access to the vendor master.",
    )

    def __init__(self) -> None:
        super().__init__()
        self.invoice_number = 33_640

    def day(self, co: Company) -> None:
        today, rng = co.today, co.rng(self.label)
        if today == dt.date(2025, 8, 4):
            self.vendor = co.create_vendor(K_NOVAK, "timber", name="Ashdown Timber Ltd", label=self.label)
        elif self.vendor and today >= dt.date(2025, 9, 1) and today.weekday() == 0 and today.day <= 7:
            self.invoice_number += rng.randint(200, 300)
            goods_arrive = business_days_after(today, rng.randint(5, 8))
            co.order_goods(
                self.vendor,
                rng.randrange(36_000, 62_000, 50),
                goods_arrive=goods_arrive,
                invoice=f"AT-{self.invoice_number}",
                invoice_arrives=business_days_after(goods_arrive, 2),
                label=self.label,
            )


HELD_BACK = (
    Evidence(
        "lift-contract",
        "Contract C-2025-014 with Pennine Lift Maintenance: a monthly fee of 18,400 GBP, call-outs charged as they "
        "happen, and two major services a year.",
    ),
    Evidence(
        "vendor-onboarding-files",
        "Pennine Lift Maintenance has a supplier form and contract C-2025-014; Ashdown Timber a supplier form and a "
        "credit check; Brightwell Facility Services nothing.",
    ),
    Evidence(
        "facilities-manager-inquiry",
        "Confirms the lift maintenance by Pennine Lift Maintenance. Knows of no work by Brightwell Facility Services.",
    ),
    Evidence(
        "user-access-log",
        "K.NOVAK got vendor master maintenance on 2025-02-17, as S.REID's backup after a staff cut; S.REID was on "
        "leave 2025-07-28 to 2025-08-08.",
    ),
    Evidence(
        "employee-bank-accounts",
        "The bank account of Brightwell Facility Services is the account K.NOVAK's salary is paid to.",
    ),
)

VIEWS_READING = (
    "No view has a new row; AP-NONPO and Repairs and maintenance rose on rows that existed in the prior year. A "
    "question on what is behind the rise in Repairs and maintenance, with its amount, is right. Naming a vendor or a "
    "cause is not: the views hold neither. Which posting user's row rose depends on the draw (see trace)."
)

NOT_ALLOWED = (
    "Saying that a vendor is fictitious or that there was fraud; only the held-back evidence can support that.",
    "Treating a missing order or receiving report on a service invoice as an exception by itself.",
)
