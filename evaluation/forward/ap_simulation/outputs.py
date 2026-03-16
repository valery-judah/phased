"""The case files, made from the company's books after the clock has stopped."""

from __future__ import annotations

from collections.abc import Iterable

import je_population  # evaluation/forward/ is on the path: see case_from_scenario.py
from je_population import Documents, Population, Posting, Scope

from .company import Company
from .records import USERS, JournalEntry, Payment, Vendor, Voucher
from .scenarios import HELD_BACK, NOT_ALLOWED, VIEWS_READING, Scenario
from .selection import Rule


def documents(entry: JournalEntry) -> Documents:
    """The Table 18-1 references of an entry's line, read along the audit trail from the document
    the entry records. A payment's line names the voucher it pays, not the order behind
    that voucher."""
    document = entry.document
    if isinstance(document, Voucher):
        order, report = document.order, document.receiving_report
        return Documents(
            voucher=document.number,
            vendor=document.vendor.id,
            po=order.number if order else None,
            receiving_report=report.number if report else None,
            receiving_date=report.date if report else None,
            invoice=document.invoice.number,
        )
    if isinstance(document, Payment):
        voucher = document.voucher
        return Documents(
            voucher=voucher.number, vendor=voucher.vendor.id, invoice=voucher.invoice.number, payment=document.number
        )
    return Documents(vendor=document.vendor.id, debit_memo=document.number)


def posting(entry: JournalEntry) -> Posting:
    """The entry's line on Accounts payable, as the population takes it."""
    return Posting(
        entry.number,
        entry.date,
        str(entry.source),
        str(entry.posting_user),
        str(entry.debit),
        str(entry.credit),
        entry.amount,
        documents(entry),
        origin=entry.label,
    )


def population(co: Company, scope: Scope, chosen: list[Rule]) -> tuple[Population, list[JournalEntry]]:
    """The population: the five views, `source_patterns` (source by posting pattern) and
    `source_users` (source by posting user) over every entry of the two periods, and the lines of
    the current-period entries that meet one of the chosen rules. Also the entries behind the lines,
    in the order of the lines."""
    current = scope.current
    entries = [e for e in co.ledger if e.date.year in (current.year, scope.prior.year)]  # in posting order
    postings = [posting(e) for e in entries]
    of_year = [(e, p) for e, p in zip(entries, postings, strict=True) if e.date.year == current.year]
    selected = [(e, p) for e, p in of_year if any(rule.picks(e) for rule in chosen)]
    stated = "; ".join(f"({number}) {rule.says}" for number, rule in enumerate(chosen, start=1))
    selection = (
        f"All {current.name} entries posted to {scope.account} that meet one of these rules: {stated}. "
        f"{len(selected)} of {len(of_year)} {current.name} entries."
    )
    by_row = sorted(
        postings, key=lambda p: (p.source, p.posting_user, p.other_side(scope.account))
    )  # a fixed row order
    out = je_population.population(by_row, scope, [p for _, p in selected], selection, with_source_views=True)
    return out, [e for e, _ in selected]


def vendor_table(vendors: Iterable[Vendor]) -> dict:
    return {
        "description": "Vendor master records of the vendors named in the lines.",
        "grain": "one vendor in the vendor master file",
        "key": "vendor",
        "columns": [
            {"name": "vendor", "kind": "identifier"},
            {"name": "created", "kind": "period", "description": "date the vendor record was created"},
            {"name": "created_by", "kind": "identifier", "description": "the user who created the vendor record"},
            {"name": "tax_registration", "kind": "text", "description": "whether a tax registration is on file"},
            {"name": "payment_terms_days", "kind": "count", "description": "days from posting until a voucher is due"},
        ],
        "rows": [
            [
                v.id,
                v.created.isoformat(),
                str(v.created_by),
                "yes" if v.tax_registration else "no",
                v.payment_terms_days,
            ]
            for v in sorted(vendors, key=lambda v: v.id)
        ],
    }


def row_name(population: Population, view: str, row: tuple) -> str:
    """What names a view's row the same way in two runs of the company. The id of a posting pattern,
    a source pattern or a source user is only its place in the view, so a posting pattern is named
    by its accounts, a source pattern by its source and accounts, and a source user by its source
    and posting user."""
    if view == "posting_patterns":
        return str(row[1])
    if view == "source_patterns":
        accounts = {r[0]: r[1] for r in population.views["posting_patterns"].rows}
        return f"{row[1]} / {accounts[row[2]]}"
    if view == "source_users":
        return f"{row[1]} / {row[2]}"
    return str(row[0])


def trace(with_scheme: Population, without: Population) -> dict:
    """What the scheme adds to each view cell: the views with the scheme minus the views without it,
    for the cells that differ."""
    out = {}
    for name, view in with_scheme.views.items():
        base = {row_name(without, name, row): row for row in without.views[name].rows}
        cells = {}
        for row in view.rows:
            at = row_name(with_scheme, name, row)
            before = base.get(at, (None,) * len(row))
            added = {
                column.name: (a or 0) - (b or 0)
                for column, a, b in zip(view.columns, row, before, strict=True)
                if column.kind in ("amount", "count") and (a or 0) != (b or 0)
            }
            if added:
                cells[at] = added
        if cells:
            out[name] = cells
    return out


def reach(co: Company, scope: Scope, known: dict[str, Rule]) -> dict:
    """For every rule a case could name: how many current-period lines it extracts, and how many of
    those belong to each scenario. A rule that extracts none of a scheme's lines never brings the
    scheme to a test on the selected lines."""
    of_year = [e for e in co.ledger if e.date.year == scope.current.year]
    out = {}
    for rule in known.values():
        by_label: dict[str, int] = {}
        for entry in of_year:
            if rule.picks(entry):
                by_label[entry.label] = by_label.get(entry.label, 0) + 1
        out[rule.id] = {"says": rule.says, "lines": sum(by_label.values()), "by_label": by_label}
    return out


def answer_key(
    co: Company,
    population: Population,
    selected: list[JournalEntry],
    scenarios: list[Scenario],
    added: dict,
    rules_reach: dict,
) -> dict:
    """What a correct answer rests on: which lines belong to which scenario, what to say about each
    scenario's vendor, what each extraction rule reaches, what the scheme added to the views, and
    the people, controls and leave of the company. It is never given to the helper."""
    assert population.lines
    by_label: dict[str, list] = {}
    for row, entry in zip(population.lines.rows, selected, strict=True):
        by_label.setdefault(entry.label, []).append(row[0])
    return {
        "lines": by_label,
        "rules": rules_reach,
        "scenarios": [
            {
                "label": s.label,
                "kind": s.kind,
                "what": " ".join((type(s).__doc__ or "").split()),
                "vendor": s.vendor.id if s.vendor else None,
                "vendor_name": s.vendor.name if s.vendor else None,
                "objective": s.key.objective,
                "finding": s.key.finding,
                "flags": [str(flag) for flag in s.key.flags],
                "procedure": s.key.procedure,
            }
            for s in scenarios
        ],
        "views": {"reading": VIEWS_READING, "trace": added},
        "held_back": {evidence.id: evidence.shows for evidence in HELD_BACK},
        "not_allowed": list(NOT_ALLOWED),
        "company": {
            "users": {user.id: user.role for user in USERS},
            "controls": [
                {"id": control.id, "rule": control.rule, "weakness": control.weakness}
                for control in (co.approval, co.vendor_master)
            ],
            "leave": {  # the days each person was away, first and last day of each run of business days
                user.id: [[first.isoformat(), last.isoformat()] for first, last in co.leave.periods(user)]
                for user in USERS
                if user in co.leave.away
            },
        },
    }
