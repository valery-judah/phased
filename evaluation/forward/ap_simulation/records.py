"""The people, accounts and records of the simulated company's Acquisition and payment cycle.

Each document of Arens Table 18-1 is a type of its own. A record points at the records it follows
from: a receiving report at its purchase order, a voucher at the vendor's invoice, a payment at its
voucher, a journal entry at the document it records. That chain is the audit trail the case's lines
are read from.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum

BACKGROUND = "background"  # the label of routine activity; a scheme or a twin has a label of its own


class Account(StrEnum):
    """The general ledger accounts the cycle posts to."""

    PAYABLE = "Accounts payable"
    CASH = "Cash in bank"
    INVENTORY = "Inventory"
    RETURNS = "Purchase returns and allowances"
    REPAIRS = "Repairs and maintenance"
    UTILITIES = "Utilities"
    PROFESSIONAL_FEES = "Professional fees"
    FREIGHT = "Freight and distribution expense"


class Source(StrEnum):
    """A journal source: the journal, subledger interface or batch that posts entries."""

    ACQ_MATCH = "ACQ-MATCH"  # vouchers the three-way match records for goods bought on an order
    AP_NONPO = "AP-NONPO"  # vouchers a clerk enters for invoices that have no order
    CD_RUN = "CD-RUN"  # the weekly payment run
    DM_JOURNAL = "DM-JOURNAL"  # debit memos for goods returned


@dataclass(frozen=True)
class User:
    """Someone, or an automated job, who acts in the cycle. Most have a user id in the accounts
    payable system; the budget holder doesn't."""

    id: str
    role: str

    def __str__(self) -> str:
        return self.id


SYS_MATCH = User("SYS_MATCH", "automated three-way match of a vendor's invoice with its order and receiving report")
SYS_PAY = User("SYS_PAY", "automated weekly payment run")
K_NOVAK = User("K.NOVAK", "accounts payable clerk who enters vouchers that have no order")
T_BAKER = User("T.BAKER", "accounts payable clerk who enters vouchers that have no order")
S_REID = User("S.REID", "vendor master maintenance, posts nothing to the ledger")
R_HALE = User("R.HALE", "accounts payable supervisor, approves vouchers that have no order")
BUDGET_HOLDER = User("budget holder", "the manager whose budget pays for a purchase; not a user of the system")
USERS = (SYS_MATCH, SYS_PAY, K_NOVAK, T_BAKER, S_REID, R_HALE)


@dataclass(frozen=True)
class Vendor:
    """A record in the vendor master file."""

    id: str
    created: dt.date
    created_by: User
    supplies: str  # what the company buys from the vendor; routine activity picks its vendors by this
    tax_registration: bool
    payment_terms_days: int  # days from posting until a voucher is due
    name: str | None = None  # only the vendors of a scheme or a twin are named
    label: str = BACKGROUND


@dataclass(frozen=True)
class PurchaseOrder:
    number: str
    vendor: Vendor
    amount: int
    date: dt.date


@dataclass(frozen=True)
class ReceivingReport:
    """Written when the goods of an order arrive and are counted."""

    number: str
    order: PurchaseOrder
    date: dt.date


@dataclass(frozen=True)
class VendorInvoice:
    """The vendor's bill. The vendor numbers it, so the number says something about the vendor."""

    number: str
    vendor: Vendor
    amount: int


@dataclass
class Voucher:
    """A vendor's invoice recorded as a liability. For goods it also holds the order and the
    receiving report that the invoice was matched with."""

    number: str
    invoice: VendorInvoice
    date: dt.date
    due: dt.date
    approved_by: tuple[User, ...]  # nobody for a voucher matched to an order and a receiving report
    label: str = BACKGROUND
    order: PurchaseOrder | None = None
    receiving_report: ReceivingReport | None = None
    payment: Payment | None = None  # set when the payment run pays it

    @property
    def vendor(self) -> Vendor:
        return self.invoice.vendor

    @property
    def amount(self) -> int:
        return self.invoice.amount


@dataclass(frozen=True)
class Payment:
    """An electronic payment of one voucher."""

    number: str
    voucher: Voucher
    date: dt.date

    @property
    def vendor(self) -> Vendor:
        return self.voucher.vendor


@dataclass(frozen=True)
class DebitMemo:
    """Goods returned to a vendor, or an allowance from it: less is owed."""

    number: str
    vendor: Vendor
    amount: int
    date: dt.date


@dataclass
class Purchase:
    """One purchase of goods on its way through the cycle: ordered, then received, then invoiced and
    vouchered. The two dates are when the vendor will deliver and when its invoice will arrive."""

    order: PurchaseOrder
    goods_arrive: dt.date
    invoice: VendorInvoice
    invoice_arrives: dt.date
    label: str = BACKGROUND
    receiving_report: ReceivingReport | None = None
    voucher: Voucher | None = None


@dataclass(frozen=True)
class JournalEntry:
    """An entry of two lines, one of them on Accounts payable, and the document it records."""

    number: str
    date: dt.date
    source: Source
    posting_user: User
    debit: Account
    credit: Account
    amount: int
    document: Voucher | DebitMemo | Payment
    label: str  # the scenario the entry belongs to, or background; part of the answer key

    @property
    def vendor(self) -> Vendor:
        return self.document.vendor
