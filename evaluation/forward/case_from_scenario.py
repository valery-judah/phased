"""Build the fictitious vendor case by simulating a company's Acquisition and payment cycle day by
day (docs/workstreams/ws001_fictitious_vendor_scenario.md).

A prototype. The company's records are in ap_simulation/records.py; its books, controls and clock in
company.py; the routine business in routine.py; and the scheme with its two legitimate twins in
scenarios.py. This script holds the main parameters (Config) and the list of activities. It runs the
company twice from the same seed, once with the scheme and once without, and writes to the
case's folder:

- bundle.json: the population (je-population@5) with the scheme: the five views, `source_patterns`
  (source by posting pattern), `source_users` (source by posting user), and the lines of the
  current-year entries that meet one of the rules Config names. Also the context (audit-context@3):
  what the auditor knew before looking at the population;
- vendors.json: the vendor master records of the vendors named in the lines. It's kept out of the
  bundle because no system reads it yet;
- answer_key.json: the lines of each label (the scheme, a twin or background), what to say about
  the vendor of the scheme and of each twin, what the scheme adds to each view cell, and what a
  right reading of the source patterns against the context says.

It prints what the scheme and the twins did, day by day. Run from the repository root:

    uv run --no-project --with pyyaml python -I evaluation/forward/case_from_scenario.py
"""

from __future__ import annotations

import datetime as dt
import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # python -I leaves the script's folder off the path
from ap_simulation import outputs, planning
from ap_simulation.company import Activity, Company, Leave, VendorMasterAccess, VoucherApproval, run
from ap_simulation.records import K_NOVAK, S_REID, SYS_MATCH, Account, Source
from ap_simulation.routine import (
    CLERKS,
    MERCHANDISE,
    SERVICES,
    InvoiceMatching,
    PaymentRun,
    PurchaseReturns,
    Purchasing,
    Receiving,
    ServiceVouchers,
    VendorMaintenance,
)
from ap_simulation.scenarios import FictitiousVendor, LiftContract, Scenario, TimberSupplier
from ap_simulation.selection import rules
from environment import CASES
from je_population import Period, Scope, dumps

PRIOR, CURRENT = Period("FY24", 2024), Period("FY25", 2025)  # the dates in scenarios.py are written for these years
START = dt.date(PRIOR.year - 1, 10, 1)  # three months early, so that the first January has receipts and payments


@dataclass(frozen=True)
class Config:
    """The main parameters of the case. Change a value and run the script again."""

    # The folder under data/cases. Versions 1 to 9 stay as they were written, and this script no
    # longer rebuilds them. Version 1's known event gave the lift contract's cost for a year and not
    # for FY25. Version 2's vendors.json put the vendors in the accounts payable master file;
    # they're in the vendor master file. Version 3 differs from 2 only in that. In version 3 the
    # other clerk entered 1 service invoice in 10 at random; in version 4 people take leave, and the
    # other clerk enters a vendor's invoices on the days its own clerk is away. Version 5 is 4 with
    # the view preparers named posting_users and its column posting_user. Version 6 groups
    # `combinations` by source and posting pattern, adds `source_users` (source by posting user),
    # and drops the clerk's name from the lift contract's known event. Version 7 is 6 with the
    # automated match stopped for six weeks (matching_stopped): the clerks post those invoices by
    # hand through ACQ-MATCH, so source_users has posting users there that the expectation doesn't
    # name. Version 8 keeps the same population and structures the context as audit-context@3,
    # with explicit stream rollforward dimensions in the planning answer key. Version 9 is 8 with
    # the months of a combination that doesn't post in every month written as a list
    # (je-population@5). Version 10 is 9 with the view `combinations` named `source_patterns`, its
    # rows SP1, SP2 and so on, and its column `source_pattern`.
    case: str = "ap-fictitious-vendor-fy25/10"
    entity: str = "Calder Distribution Ltd"
    currency: str = "GBP"
    seed: int = 20251124
    # The routine business: about how many a year, in the prior and in the current year.
    merchandise_orders: tuple[int, int] = (560, 600)
    service_vouchers: tuple[int, int] = (240, 250)
    purchase_returns: tuple[int, int] = (18, 20)
    within_vendor: float = 0.25  # how far one vendor's amounts are apart (sigma); higher makes the years differ more
    # The vendor master file.
    merchandise_vendors: int = 45
    service_vendors: int = 30
    new_vendors: int = 5  # about how many routine vendors are added in the current year
    # An upgrade of the purchasing system stops the automated three-way match for these days, first
    # and last; the clerks post the invoices by hand in the same transaction. None: it never stops.
    matching_stopped: tuple[dt.date, dt.date] | None = (dt.date(2025, 9, 8), dt.date(2025, 10, 17))
    # The two controls.
    approval_limit: int = 25_000  # a voucher without an order needs the budget holder's approval from this amount
    backup_access_from: dt.date = dt.date(2025, 2, 17)  # after a staff cut, K.NOVAK can create vendors too
    # Each clerk's leave a year: blocks of annual leave, in business days, and single sick days.
    annual_leave: tuple[int, ...] = (10, 5, 5)
    sick_days: int = 4
    # What the auditor brings: a change of this amount or more needs an explanation. The amount is a
    # guess: a real threshold comes from performance materiality, and the case sets no materiality.
    investigation_threshold: int = 100_000
    # The lines hold every current-period entry that meets one of these rules. The rules are in
    # ap_simulation/selection.py.
    lines: tuple[str, ...] = ("new-vendors", "without-order")


def activities(config: Config, with_scheme: bool) -> list[Activity]:
    """What goes on in the company, in the order it happens within a day."""

    def by_year(pair: tuple[int, int]) -> dict[int, int]:
        return {PRIOR.year: pair[0], CURRENT.year: pair[1]}

    return [
        VendorMaintenance(
            existing={MERCHANDISE: config.merchandise_vendors, SERVICES: config.service_vendors},
            new_a_year={CURRENT.year: config.new_vendors},
        ),
        Purchasing(by_year(config.merchandise_orders), within_vendor=config.within_vendor),
        ServiceVouchers(by_year(config.service_vouchers), within_vendor=config.within_vendor),
        PurchaseReturns(by_year(config.purchase_returns)),
        LiftContract(),
        TimberSupplier(),
        *([FictitiousVendor()] if with_scheme else []),
        Receiving(),
        InvoiceMatching(stopped=config.matching_stopped),
        PaymentRun(),
    ]


def simulate(config: Config, with_scheme: bool) -> tuple[Company, list[Activity]]:
    """Run the company to the end of the current year. Returns its books and the activities
    that acted."""
    access = VendorMasterAccess({S_REID: dt.date.min, K_NOVAK: config.backup_access_from})
    leave = Leave.draw(
        random.Random(f"{config.seed}/leave"),
        tuple(CLERKS),
        (PRIOR.year, CURRENT.year),
        config.annual_leave,
        config.sick_days,
        fixed={S_REID: TimberSupplier.reid_away},
    )
    co = Company(config.seed, START, VoucherApproval(config.approval_limit), access, leave)
    acting = activities(config, with_scheme)
    run(co, acting, until=dt.date(CURRENT.year, 12, 31))
    return co, acting


def matched_by_hand(co: Company, stopped: tuple[dt.date, dt.date] | None) -> dict | None:
    """The days the automated match didn't run, and what each clerk posted by hand through
    ACQ-MATCH in them."""
    if stopped is None:
        return None
    by_user: dict[str, dict[str, int]] = {}
    for entry in co.ledger:
        if entry.source == Source.ACQ_MATCH and entry.posting_user != SYS_MATCH:
            mine = by_user.setdefault(str(entry.posting_user), {"entries": 0, "amount": 0})
            mine["entries"] += 1
            mine["amount"] += entry.amount
    return {"from": stopped[0].isoformat(), "to": stopped[1].isoformat(), "posted_by": by_user}


def build(config: Config) -> tuple[dict[str, dict], Company]:
    """The three case files by name, and the books of the company with the scheme."""
    scope = Scope(config.entity, str(Account.PAYABLE), config.currency, CURRENT, PRIOR)
    co, acting = simulate(config, with_scheme=True)
    without, _ = simulate(config, with_scheme=False)
    scenarios = [a for a in acting if isinstance(a, Scenario)]
    planned = (config.merchandise_orders, config.service_vouchers)
    more = [round((current / prior - 1) * 100) for prior, current in planned]
    budget = (
        f"Management's budget for {CURRENT.name} has about {more[0]}% more merchandise orders and about {more[1]}% "
        f"more service invoices than {PRIOR.name}, at prices like those of {PRIOR.name}."
    )
    known = rules(scope, config.approval_limit)
    chosen = [known[name] for name in config.lines]
    population, selected = outputs.population(co, scope, chosen)
    added = outputs.trace(population, outputs.population(without, scope, chosen)[0])
    files = {
        "bundle.json": {
            "population": {"schema": "je-population@5", **population.as_json()},
            "context": planning.context(co, scope, acting, budget, config.investigation_threshold),
        },
        "vendors.json": {"vendors": outputs.vendor_table({entry.vendor for entry in selected})},
        "answer_key.json": outputs.answer_key(
            co, population, selected, scenarios, added, outputs.reach(co, scope, known)
        ),
    }
    files["answer_key.json"]["planning"] = planning.answer_key(
        co, scope, population, acting, config.investigation_threshold
    )
    files["answer_key.json"]["company"]["matched_by_hand"] = matched_by_hand(co, config.matching_stopped)
    return files, co


if __name__ == "__main__":
    config = Config()
    files, co = build(config)
    print("\n".join(co.diary))
    folder = CASES / config.case
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (folder / name).write_text(dumps(content) + "\n")
        print("wrote", folder / name)
    print("lines:", json.dumps({label: len(found) for label, found in files["answer_key.json"]["lines"].items()}))
