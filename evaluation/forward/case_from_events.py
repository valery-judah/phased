"""Build a case's population (je-population@3) from its events.yaml: Acquisition and payment cycle
events and, if the case has one, a test of details. The views and the selected lines then fit each
other by construction, and events.yaml is the case's answer key
(docs/workstreams/ws001_economic_activity.md).

A prototype. Each event names its Arens transaction class and business function, one journal source,
one posting user, one debit and one credit account, an amount (or one amount per period) and the
dates it was posted on. Each date is one journal entry of two lines. The views add up every line
posted to the case's account. The test_of_details items, if any, put selected current-period entries
into `lines` with their Table 18-1 document references; their `objective`, `finding` and `procedure`
stay in events.yaml only. The file's types are in case_events.py, and evaluation/evals/streams.py
reads the file with them too. The views and lines are built in je_population.py. Run from the
repository root:

    uv run --no-project --with pyyaml --with-editable ./execution/artifacts \
        python -I evaluation/forward/case_from_events.py data/cases/<name>/<version>/events.yaml

Run it on the latest version of a case. Version 1 of each case was written before the view
`preparers` was named `posting_users`, and this script now writes `posting_users`, so it would
rewrite version 1's bundle.json.
"""

from __future__ import annotations

import datetime as dt
import sys
from dataclasses import fields, replace
from pathlib import Path

import yaml
from artifacts import read

sys.path.insert(0, str(Path(__file__).parent))  # python -I leaves the script's folder off the path
from case_events import Events
from je_population import Documents, Period, Population, Posting, Scope, dumps, population


def scope(events: Events) -> Scope:
    current, prior = (Period(name, events.years[name]) for name in (events.current_period, events.prior_period))
    return Scope(events.entity, events.account, events.currency, current, prior)


def postings(events: Events) -> list[Posting]:
    """The account's line of each entry: one entry per event and date, in the order of the file.
    Entries are numbered by date within each period."""
    within = scope(events)
    raw = [(order, date, event) for order, event in enumerate(events.events) for date in event.posted_on]
    number: dict[int, str] = {}
    so_far: dict[Period, int] = {}
    for place in sorted(range(len(raw)), key=lambda i: (raw[i][1], raw[i][0])):
        period = within.period(raw[place][1])
        so_far[period] = so_far.get(period, 0) + 1
        number[place] = f"JE-{period.year % 100:02d}{so_far[period]:02d}"
    return [
        Posting(
            number[place],
            date,
            event.source,
            event.posting_user,
            event.debit,
            event.credit,
            event.amount_in(within.period(date).name),
            origin=event.id,
        )
        for place, (_, date, event) in enumerate(raw)
    ]


def selected(events: Events, found: list[Posting]) -> list[Posting]:
    """The current-period postings the test of details selects, by date, each with the documents its
    item gives."""
    within, details = scope(events), events.test_of_details
    assert details
    by_key = {(p.origin, p.date): p for p in found if within.period(p.date) == within.current}
    seen: set[tuple[str, dt.date]] = set()
    picked = []
    for item in details.items:
        key = (item.event, item.posting_date)
        if key in seen:
            raise ValueError(f"test_of_details: duplicate item for {key}")
        if key not in by_key:
            raise ValueError(f"test_of_details: {key} matches no {within.current.name} entry in events")
        seen.add(key)
        documents = Documents(**{f.name: getattr(item, f.name) for f in fields(Documents)})
        picked.append(replace(by_key[key], documents=documents))
    return sorted(picked, key=lambda p: (p.date, p.je))


def build(events: Events) -> Population:
    """The population of the case: the views over every posting and, if the case has a test of
    details, its lines."""
    found = postings(events)
    if events.test_of_details is None:
        return population(found, scope(events))
    return population(found, scope(events), selected(events, found), events.test_of_details.selection)


if __name__ == "__main__":
    source = Path(sys.argv[1])
    out = source.with_name("bundle.json")
    events = read(Events, yaml.safe_load(source.read_text()), str(source))
    out.write_text(dumps({"population": build(events).as_json()}) + "\n")
    print("wrote", out)
