"""What the auditor knows at planning, and the answer key for reading the population against it
(docs/workstreams/ws001_phase_one_proposal.md).

The context is collected from what the activities and the controls say about themselves. An activity
nobody told the auditor about, such as a scheme, says nothing, so the context doesn't mention it.
The answer key is counted from the ledger, where every entry keeps the label of the activity that
posted it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from je_population import Population, Scope  # evaluation/forward/ is on the path: see case_from_scenario.py

from .company import Activity, Company
from .outputs import row_name
from .records import USERS, Source
from .scenarios import Scenario


@dataclass(frozen=True)
class KnownEvent:
    """Something management told the auditor at planning. It's a statement by management,
    not evidence."""

    about: Literal["business", "control"]
    text: str
    label: str | None = None  # the scenario it speaks of, for the answer key
    account: str | None = None  # the account the text names, if it names one
    amount: int | None = None  # the amount the text states for the current period, if any
    control_id: str | None = None  # the CTL* id affected when about == "control"
    user: str | None = None  # the user whose access changed when about == "control"


def known_events(co: Company, scope: Scope, activities: list[Activity]) -> list[KnownEvent]:
    business = [
        KnownEvent(
            "business",
            a.known_event,
            a.label,
            a.known_account and str(a.known_account),
            a.known_amount,
        )
        for a in activities
        if isinstance(a, Scenario) and a.known_event
    ]
    control = [
        KnownEvent(
            "control",
            f"After a staff cut, {user} became the backup for vendor master maintenance on "
            f"{since.isoformat()} and can create vendors from that date.",
            control_id="CTL2",
            user=str(user),
        )
        for user, since in co.vendor_master.since.items()
        if since.year == scope.current.year
    ]
    return business + control


def context(co: Company, scope: Scope, activities: list[Activity], budget: str, threshold: int) -> dict:
    """What the auditor brings to the case (audit-context@3): typed sections of the prior-year
    working papers (`prior_streams`, `controls`, `users_and_roles`, `analytical_expectations`),
    current-period `known_events`, and `parameters`."""
    posted = [a for a in activities if a.understood]
    prior_streams = [{"id": f"PS{n}", "text": a.understood} for n, a in enumerate(posted, start=1) if a.understood]
    controls = [
        {"id": "CTL1", "text": co.approval.rule},
        {"id": "CTL2", "text": co.vendor_master.rule},
    ]
    users_and_roles = [{"id": f"USR{n}", "text": f"{u.id}: {u.role}."} for n, u in enumerate(USERS, start=1)]
    analytical_expectations = [{"id": "AE1", "text": budget}]
    told = [{"id": f"K{n}", "text": event.text} for n, event in enumerate(known_events(co, scope, activities), start=1)]
    return {
        "schema": "audit-context@3",
        "objective": (
            f"Update the understanding of the flows of transactions that post to {scope.account} "
            f"for {scope.current.name}: which streams post to it, how each aligns with the "
            f"prior-year understanding, and what to ask the client."
        ),
        "prior_streams": prior_streams,
        "controls": controls,
        "users_and_roles": users_and_roles,
        "analytical_expectations": analytical_expectations,
        "known_events": told,
        "parameters": [
            {
                "name": "investigation_threshold",
                "value": threshold,
                "unit": scope.currency,
                "purpose": (
                    "A change in a row of source_patterns between the periods of this amount or more "
                    "needs an explanation, unless an analytical expectation or a known event "
                    "covers it."
                ),
                "approved_by": "engagement manager",
            }
        ],
    }


def answer_key(co: Company, scope: Scope, population: Population, activities: list[Activity], threshold: int) -> dict:
    """What a right reading of `source_patterns` and `source_users` against `audit-context@3` says:

    - `prior_stream_of`: for each `source_patterns` row, the `PS*` id of its source's activity;
    - `streams`: each expected stream in table order, with its `prior_stream`, `source_patterns`,
      `activity`, `accounts_fit`, `users_fit`, and `unexpected_source_users`;
    - `changes`: for each `source_patterns` row at or over the threshold, what each label added to
      the change and its coverage against known events;
    - `needs_question`: uncovered/partly-covered changes (except `follows`), unexpected `U*`
      rows, automated `USR*` roles bypassed on those sources, and control `K*` events with the
      affected `CTL*` item and current-period `U*` rows of that user.
    """
    view = population.views["source_patterns"]
    at = [column.name for column in view.columns].index
    posted = [a for a in activities if a.understood]
    prior_by_source = {str(a.posts_through): f"PS{n}" for n, a in enumerate(posted, start=1)}
    activity_by_source = {str(a.posts_through): a for a in posted}
    expected_users = {str(a.posts_through): {str(u) for u in a.posted_by} for a in posted}
    expected_accounts = {str(a.posts_through): {str(acc) for acc in a.expected_accounts} for a in posted}
    user_ids = {u.id: f"USR{n}" for n, u in enumerate(USERS, start=1)}
    events = known_events(co, scope, activities)

    added: dict[str, dict[str, int]] = {}  # row_name -> label -> current less prior amount
    for entry in co.ledger:
        if entry.date.year in (scope.current.year, scope.prior.year):
            name = f"{entry.source} / Dr {entry.debit} / Cr {entry.credit}"
            sign = 1 if entry.date.year == scope.current.year else -1
            by_label = added.setdefault(name, {})
            by_label[entry.label] = by_label.get(entry.label, 0) + sign * entry.amount

    current_col = f"amount_{scope.current.name.lower()}"
    users_view = population.views["source_users"]
    u_at = [column.name for column in users_view.columns].index
    unexpected_by_source: dict[str, list[str]] = {}
    current_u_by_user: dict[str, list[str]] = {}
    for u_row in users_view.rows:
        if u_row[u_at(current_col)] is None:
            continue
        u_source = str(u_row[u_at("source")])
        u_user = str(u_row[u_at("posting_user")])
        current_u_by_user.setdefault(u_user, []).append(u_row[0])
        if u_user not in expected_users.get(u_source, set()):
            unexpected_by_source.setdefault(u_source, []).append(u_row[0])

    grouped: dict[tuple[str | None, str], list[list[object]]] = {}
    for row in view.rows:
        src = str(row[at("source")])
        key_pair = (prior_by_source.get(src), src)
        grouped.setdefault(key_pair, []).append(row)

    streams = []
    for (ps_id, src), s_rows in grouped.items():
        sp_ids = [str(r[0]) for r in s_rows]
        active_rows = [r for r in s_rows if r[at(current_col)] is not None]
        if ps_id is None:
            streams.append(
                {
                    "prior_stream": None,
                    "source_patterns": sp_ids,
                    "activity": "new",
                    "accounts_fit": "not_applicable",
                    "users_fit": "not_applicable",
                    "unexpected_source_users": [],
                }
            )
        elif not active_rows:
            streams.append(
                {
                    "prior_stream": ps_id,
                    "source_patterns": sp_ids,
                    "activity": "gone",
                    "accounts_fit": "not_applicable",
                    "users_fit": "not_applicable",
                    "unexpected_source_users": [],
                }
            )
        else:
            row_accounts = set()
            for r in active_rows:
                r_name = row_name(population, "source_patterns", r)
                row_accounts |= {side[3:] for side in r_name.split(" / ")[1:]} - {scope.account}
            acc_ok = row_accounts <= expected_accounts.get(src, set())
            unexp_u = unexpected_by_source.get(src, [])
            streams.append(
                {
                    "prior_stream": ps_id,
                    "source_patterns": sp_ids,
                    "activity": "active",
                    "accounts_fit": "as_expected" if acc_ok else "unexpected_accounts",
                    "users_fit": "unexpected_users" if unexp_u else "as_expected",
                    "unexpected_source_users": unexp_u,
                }
            )

    changes = {}
    for row in view.rows:
        change = row[at("amount_change")]
        if abs(change) < threshold:
            continue
        name = row_name(population, "source_patterns", row)
        by_label = added[name]
        accounts = {side[3:] for side in name.split(" / ")[1:]} - {scope.account}
        told = [(f"K{n}", e) for n, e in enumerate(events, start=1) if e.account in accounts]
        stated = [e.amount for _, e in told]
        if row[at("source")] == Source.CD_RUN:
            coverage = "follows"
        elif not told:
            coverage = "not_covered"
        elif None in stated or abs(change - sum(stated)) >= threshold:
            coverage = "partly_covered"
        else:
            coverage = "covered"
        entry_key: dict[str, object] = {
            "amount_change": change,
            "by_label": by_label,
            "coverage": coverage,
        }
        if told and coverage != "follows":
            entry_key["known_events"] = [k for k, _ in told]
        changes[row[0]] = entry_key

    unexpected_users = [u_id for u_ids in unexpected_by_source.values() for u_id in u_ids]
    bypassed_automated = [
        user_ids[u.id]
        for src in unexpected_by_source
        for u in (activity_by_source[src].posted_by if src in activity_by_source else ())
        if "automated" in u.role
    ]

    needs_question = [name for name, change in changes.items() if change["coverage"] not in ("covered", "follows")]
    needs_question += unexpected_users
    needs_question += bypassed_automated
    for n, event in enumerate(events, start=1):
        if event.about == "control":
            needs_question.append(f"K{n}")
            if event.control_id:
                needs_question.append(event.control_id)
            if event.user:
                needs_question.extend(current_u_by_user.get(event.user, []))

    return {
        "prior_stream_of": {row[0]: prior_by_source.get(str(row[at("source")])) for row in view.rows},
        "streams": streams,
        "changes": changes,
        "unexpected_source_users": unexpected_users,
        "needs_question": list(dict.fromkeys(needs_question)),
    }
