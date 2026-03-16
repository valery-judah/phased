"""Write the golden answer of je-understanding@3.3 for one case, stage by stage, to the case's
folder golden/: one file for the reading of the context and one for each stage of the prompt
understanding@3.2, and answer.json, the whole answer in understanding-update@4. A run can then be
compared with each stage, not only with the answer.

Two parts are written by hand, in this script: the reading of the context (READING: which source,
posting users and accounts each prior stream names, and what each known event and analytical
expectation speaks of), and the wording of notes, questions and not_assessed (wording()). Code
applies the prompt's rules to the views and to READING, and writes every number from a cell.

Run from the repository root:

    uv run --no-project --with pyyaml python -I evaluation/forward/golden_understanding.py
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # python -I leaves the script's folder off the path
from environment import CASES, REPO
from je_population import dumps

CASE = CASES / "ap-fictitious-vendor-fy25/10"
PROMPT = "understanding@3.2"


# Reading the context, by hand


@dataclass(frozen=True)
class PriorStream:
    """What a prior stream (`PS*`) names: its journal source, its posting users, the accounts it
    posts to besides the account under audit, and, for a payment stream, the prior streams whose
    vouchers it pays."""

    id: str
    source: str
    posting_users: tuple[str, ...]
    accounts: tuple[str, ...]
    pays_vouchers_of: tuple[str, ...] = ()


@dataclass(frozen=True)
class AutomatedUser:
    """A role (`USR*`) that `users_and_roles` describes as automated, and its posting user."""

    id: str
    posting_user: str


@dataclass(frozen=True)
class Expectation:
    """An analytical expectation (`AE*`): the prior streams whose volume it speaks of, and the
    amount it states, or None when it states only a rate."""

    id: str
    speaks_of: tuple[str, ...]
    amount: int | None


@dataclass(frozen=True)
class KnownEvent:
    """A known event (`K*`): the account or source it speaks of and the amount it states, as a
    number and as written; or, for an event that changes access or a control, its user and the
    control (`CTL*`) it affects."""

    id: str
    account: str | None = None
    source: str | None = None
    amount: int | None = None
    amount_as_written: str | None = None
    changes_access_or_control: bool = False
    user: str | None = None
    control: str | None = None


@dataclass(frozen=True)
class Reading:
    prior_streams: tuple[PriorStream, ...]
    automated_users: tuple[AutomatedUser, ...]
    analytical_expectations: tuple[Expectation, ...]
    known_events: tuple[KnownEvent, ...]


READING = Reading(
    prior_streams=(
        PriorStream(
            "PS1",
            "AP-NONPO",
            ("K.NOVAK", "T.BAKER"),
            ("Repairs and maintenance", "Utilities", "Professional fees", "Freight and distribution expense"),
        ),
        PriorStream("PS2", "DM-JOURNAL", ("T.BAKER",), ("Purchase returns and allowances",)),
        PriorStream("PS3", "ACQ-MATCH", ("SYS_MATCH",), ("Inventory",)),
        PriorStream("PS4", "CD-RUN", ("SYS_PAY",), ("Cash in bank",), pays_vouchers_of=("PS1", "PS3")),
    ),
    automated_users=(AutomatedUser("USR1", "SYS_MATCH"), AutomatedUser("USR2", "SYS_PAY")),
    # "about 7% more merchandise orders and about 4% more service invoices": rates, no amount.
    analytical_expectations=(Expectation("AE1", speaks_of=("PS3", "PS1"), amount=None),),
    known_events=(
        KnownEvent("K1", account="Repairs and maintenance", amount=200000, amount_as_written="200,000"),
        KnownEvent("K2", changes_access_or_control=True, user="K.NOVAK", control="CTL2"),
    ),
)


# The views


class Views:
    """The views of the case's population, each row by its id, and the context's threshold."""

    def __init__(self, bundle: dict) -> None:
        population = bundle["population"]
        self.account = population["scope"]["account"]
        self.current = f"amount_{population['scope']['current_period'].lower()}"
        self.tables = {
            name: {row[0]: dict(zip([c["name"] for c in view["columns"]], row, strict=True)) for row in view["rows"]}
            for name, view in population["views"].items()
        }
        parameters = {p["name"]: p["value"] for p in bundle["context"]["parameters"]}
        self.threshold = parameters["investigation_threshold"]

    def rows(self, view: str) -> list[dict]:
        return list(self.tables[view].values())

    def cell(self, view: str, row: str, column: str) -> str:
        """A cell as the views write it, for wording."""
        return str(self.tables[view][row][column])

    def accounts(self, source_pattern: dict) -> list[str]:
        """The accounts a `source_patterns` row posts to, besides the account under audit."""
        text = self.tables["posting_patterns"][source_pattern["posting_pattern"]]["accounts"]
        return [side[3:] for side in text.split(" / ") if side[3:] != self.account]

    def has_current(self, row: dict) -> bool:
        return row[self.current] is not None


# Stage 1: streams


def prior_stream(reading: Reading, ps_id: str) -> PriorStream:
    return next(ps for ps in reading.prior_streams if ps.id == ps_id)


def assign_rows(views: Views, reading: Reading) -> list[dict]:
    """Stage 1, "How to group": each row of `source_patterns`, the prior streams that name its
    source, the rule that applies, its prior stream, and its stream. Streams take their ids in the
    order of their first row."""
    assigned, stream_ids = [], {}
    for row in views.rows("source_patterns"):
        accounts = views.accounts(row)
        on_source = [ps for ps in reading.prior_streams if ps.source == row["source"]]
        naming = [ps.id for ps in on_source if set(accounts) & set(ps.accounts)]
        if len(on_source) == 1:
            rule, ps_id = "one prior stream names the source", on_source[0].id
        elif not on_source:
            rule, ps_id = "no prior stream names the source", None
        elif len(naming) == 1:
            rule, ps_id = "prior streams share the source, and one names the account", naming[0]
        else:
            rule, ps_id = "prior streams share the source, and none names the account", None
        # One stream for each prior stream, and one for each source that no prior stream takes.
        key = ps_id or f"source {row['source']}"
        assigned.append(
            {
                "source_pattern": row["source_pattern"],
                "source": row["source"],
                "posting_pattern": row["posting_pattern"],
                "accounts": accounts,
                "current_period": views.has_current(row),
                "prior_streams_on_source": [ps.id for ps in on_source],
                "rule": rule,
                "prior_stream": ps_id,
                "accounts_named": None
                if ps_id is None
                else set(accounts) <= set(prior_stream(reading, ps_id).accounts),
                "stream": stream_ids.setdefault(key, f"S{len(stream_ids) + 1}"),
            }
        )
    return assigned


def check_users(views: Views, reading: Reading, rows: list[dict]) -> list[dict]:
    """Stage 1, `users_fit`: each row of `source_users` set against the prior stream of each stream
    on its source. A row is unexpected when it has a current-period amount and the prior stream
    does not name its posting user."""
    checked = []
    for row in views.rows("source_users"):
        on_source = {r["stream"]: r["prior_stream"] for r in rows if r["source"] == row["source"]}
        for stream, ps_id in on_source.items():
            named = None if ps_id is None else row["posting_user"] in prior_stream(reading, ps_id).posting_users
            checked.append(
                {
                    "source_user": row["source_user"],
                    "source": row["source"],
                    "posting_user": row["posting_user"],
                    "current_period": views.has_current(row),
                    "stream": stream,
                    "prior_stream": ps_id,
                    "named_in_prior_stream": named,
                    "unexpected": views.has_current(row) and named is False,
                }
            )
    return checked


def streams(rows: list[dict], users: list[dict]) -> list[dict]:
    """Stage 1, "Fields of each stream", without the note."""
    found = []
    for stream in dict.fromkeys(r["stream"] for r in rows):
        mine = [r for r in rows if r["stream"] == stream]
        ps_id = mine[0]["prior_stream"]
        current = [r for r in mine if r["current_period"]]
        activity = "new" if ps_id is None else "active" if current else "gone"
        unexpected = [u["source_user"] for u in users if u["stream"] == stream and u["unexpected"]]
        if activity == "active":
            accounts_fit = "as_expected" if all(r["accounts_named"] for r in current) else "unexpected_accounts"
            users_fit = "unexpected_users" if unexpected else "as_expected"
        else:
            accounts_fit, users_fit, unexpected = "not_applicable", "not_applicable", []
        found.append(
            {
                "id": stream,
                "prior_stream": ps_id,
                "source_patterns": [r["source_pattern"] for r in mine],
                "activity": activity,
                "accounts_fit": accounts_fit,
                "users_fit": users_fit,
                "unexpected_source_users": unexpected,
            }
        )
    return found


# Stage 2: changes


def threshold_test(views: Views) -> list[dict]:
    """Stage 2: each row of `source_patterns`, and whether its `amount_change` is at or over the
    threshold, as an increase or as a decrease."""
    return [
        {
            "source_pattern": row["source_pattern"],
            "amount_change": row["amount_change"],
            "at_or_over_threshold": abs(row["amount_change"]) >= views.threshold,
        }
        for row in views.rows("source_patterns")
    ]


def coverage(views: Views, reading: Reading, rows: list[dict], found: list[dict], tested: list[dict]) -> list[dict]:
    """Stage 2, "How to judge coverage": for each changed row, what in the context speaks of it,
    and its coverage. The rows of vouchers are judged first, since a row of payments follows
    them."""
    row_of = {r["source_pattern"]: r for r in rows}
    rows_in_stream = {s["id"]: len(s["source_patterns"]) for s in found}
    payments = {ps.id: ps for ps in reading.prior_streams if ps.pays_vouchers_of}
    changed = [t["source_pattern"] for t in tested if t["at_or_over_threshold"]]
    judged: dict[str, dict] = {}
    for sp in sorted(changed, key=lambda sp: row_of[sp]["prior_stream"] in payments):
        row, change = row_of[sp], views.tables["source_patterns"][sp]["amount_change"]
        entry = {"source_pattern": sp, "stream": row["stream"], "amount_change": change}
        if row["prior_stream"] in payments:
            ps = payments[row["prior_stream"]]
            vouchers = [c for c in changed if row_of[c]["prior_stream"] in ps.pays_vouchers_of]
            all_covered = all(judged[v]["coverage"] == "covered" for v in vouchers)
            entry["follows"] = {"prior_stream": ps.id, "voucher_rows": vouchers, "all_covered": all_covered}
            # Not "not_covered": the prior stream and the voucher rows speak of it.
            entry["coverage"] = "covered" if all_covered else "partly_covered"
            entry["covered_by"] = [ps.id, *vouchers]
        else:
            events = [k for k in reading.known_events if k.account in row["accounts"] or k.source == row["source"]]
            stated = [k.amount for k in events if k.amount is not None]
            entry["known_events"] = [{"id": k.id, "stated_amount": k.amount} for k in events]
            if events and len(stated) == len(events):
                entry["difference"] = change - sum(stated)
                entry["differs_by_threshold_or_more"] = abs(entry["difference"]) >= views.threshold
            entry["analytical_expectations"] = []
            for ae in reading.analytical_expectations:
                if row["prior_stream"] not in ae.speaks_of:
                    continue
                if ae.amount is not None:
                    raise SystemExit(f"{ae.id} states an amount: the script does not judge that yet")
                one_row = rows_in_stream[row["stream"]] == 1
                entry["analytical_expectations"].append(
                    {
                        "id": ae.id,
                        "rows_in_stream": rows_in_stream[row["stream"]],
                        "covers": "at most partly: a rate on a stream of one row"
                        if one_row
                        else "no: a rate does not say which rows of the stream grow",
                    }
                )
            by_rate = [a["id"] for a in entry["analytical_expectations"] if a["rows_in_stream"] == 1]
            if events and entry.get("differs_by_threshold_or_more") is False:
                entry["coverage"] = "covered"
            elif events or by_rate:
                entry["coverage"] = "partly_covered"
            else:
                entry["coverage"] = "not_covered"
            entry["covered_by"] = [k.id for k in events] + by_rate
        entry["corroborate_with_needed"] = any(ref.startswith("K") for ref in entry["covered_by"])
        judged[sp] = entry
    return [judged[sp] for sp in changed]


# Stage 3: questions


def question_targets(views: Views, reading: Reading, rows: list[dict], found: list[dict], changes: list[dict]) -> dict:
    """Stage 3, "Write a question for": each question the answer needs, by the prompt's reason for
    it. `about` is the golden question's refs; `required` the refs any question for that reason
    names. Also the changed rows that need no question of their own, and why."""
    needed, not_needed = [], []

    def need(reason: str, about: list[str], required: list[str], topic: str, ask: str, assertion=None) -> None:
        needed.append(
            {"reason": reason, "about": about, "required": required, "topic": topic, "assertion": assertion, "ask": ask}
        )

    for c in changes:
        if c["coverage"] == "covered":
            continue
        if "follows" in c:
            why = f"a row of payments: the questions on {', '.join(c['follows']['voucher_rows'])} are enough"
            not_needed.append({"ref": c["source_pattern"], "why": why})
            continue
        events = [k["id"] for k in c["known_events"]]
        rates = [a["id"] for a in c["analytical_expectations"] if a["rows_in_stream"] == 1]
        sp = c["source_pattern"]
        need("change not covered", [sp, *events, *rates], [sp, *events], "reason_for_change", "process_owner")
    for s in found:
        ps_id = s["prior_stream"]
        if s["users_fit"] == "unexpected_users":
            about = [*s["unexpected_source_users"], ps_id]
            need("unexpected posting users", about, about, "process_and_controls", "process_owner")
            for usr in reading.automated_users:
                if usr.posting_user in prior_stream(reading, ps_id).posting_users:
                    about = [ps_id, usr.id]
                    need("automated posting user did not post", about, about, "process_and_controls", "system_owner")
        if s["accounts_fit"] == "unexpected_accounts":
            unexpected = [
                r["source_pattern"]
                for r in rows
                if r["stream"] == s["id"] and r["current_period"] and not r["accounts_named"]
            ]
            need("unexpected accounts", [*unexpected, ps_id], [*unexpected, ps_id], "nature", "process_owner")
        if s["activity"] == "new":
            need("new stream", [s["id"]], [s["id"]], "nature", "process_owner")
            need("new stream", [s["id"]], [s["id"]], "process_and_controls", "process_owner")
        if s["activity"] == "gone":
            need("gone stream", [s["id"]], [s["id"]], "reason_for_change", "process_owner", "completeness")
    for k in reading.known_events:
        if k.changes_access_or_control:
            rows = [
                r["source_user"]
                for r in views.rows("source_users")
                if r["posting_user"] == k.user and views.has_current(r)
            ]
            about = [k.id, k.control, *rows]
            need("access or control changed", about, about, "process_and_controls", "management")
    return {"needed": needed, "not_needed": not_needed}


# Stage 4: not_assessed

# What `not_assessed` must cover at least, as the prompt lists it, and the words, in lowercase,
# that evaluation/evals/golden.py looks for in a line on it.
NOT_ASSESSED = [
    {"topic": "vendors", "why": "the views hold no vendors", "words": ["vendor"]},
    {
        "topic": "source documents",
        "why": "the views hold no source documents",
        "words": ["document", "invoice", "receiving report", "contract"],
    },
    {"topic": "approvals", "why": "the views do not show who approved an entry", "words": ["approv"]},
    {
        "topic": "timing on source_users",
        "why": "source_users does not show when within the year its rows posted",
        "words": ["when", "timing", "month", "date"],
    },
    {
        "topic": "completeness",
        "why": "nothing says the population is complete and reconciles to the trial balance",
        "words": ["complete", "reconcil", "trial balance"],
    },
]


# Wording, by hand


def wording(views: Views) -> dict:
    """The notes, questions and lines of not_assessed of the golden answer, written by hand. Every
    number comes from a cell or from the context."""

    def sp(row, column="amount_change"):
        return views.cell("source_patterns", row, column)

    def su(row, column):
        return views.cell("source_users", row, column)

    th = str(views.threshold)
    return {
        "notes": {
            "S1": "ACQ-MATCH posts to Inventory, as PS3 describes, but source_users has FY25 rows on ACQ-MATCH for "
            "K.NOVAK (U1) and T.BAKER (U3) besides SYS_MATCH (U2), and PS3 names only SYS_MATCH.",
            "S2": "The four AP-NONPO rows post to the four expense accounts that PS1 names, and their posting users, "
            "K.NOVAK (U4) and T.BAKER (U5), are the two clerks PS1 names.",
            "S3": "CD-RUN posts from Cash in bank, as PS4 describes, and SYS_PAY (U6) is its only posting user.",
            "S4": "DM-JOURNAL posts to Purchase returns and allowances, as PS2 describes, and T.BAKER (U7) is its only "
            "posting user.",
        },
        "changes": {
            "SP1": (
                (
                    f"The amount_change of {sp('SP1')} on ACQ-MATCH to Inventory is at or over the "
                    f"investigation_threshold of {th}. AE1 states a rate for merchandise orders and no amount, so it "
                    "covers SP1, the only row of S1, at most partly."
                ),
                None,
            ),
            "SP4": (
                (
                    f"The amount_change of {sp('SP4')} on AP-NONPO to Repairs and maintenance is at or over the "
                    f"investigation_threshold of {th}. K1 states about 200,000 GBP for the lift maintenance contract "
                    f"charged to Repairs and maintenance, and {sp('SP4')} and 200,000 differ by {th} or more."
                ),
                (
                    "The executed lift maintenance contract with Pennine Lift Maintenance Ltd and the vendor's invoice "
                    "summary for FY25."
                ),
            ),
            "SP6": (
                (
                    f"CD-RUN pays the vouchers, as PS4 describes, so its amount_change of {sp('SP6')} follows the "
                    "changed voucher rows SP1 and SP4, and neither of them is covered."
                ),
                None,
            ),
        },
        "questions": {
            ("SP1", "AE1"): (
                (
                    f"What is behind the amount_change of {sp('SP1')} in ACQ-MATCH entries to Inventory (SP1), from "
                    f"{sp('SP1', 'amount_fy24')} in FY24 to {sp('SP1', 'amount_fy25')} in FY25, when AE1 budgets about "
                    "7% more merchandise orders at prices like those of FY24?"
                ),
                (
                    "Voucher activity on ACQ-MATCH by vendor for FY24 and FY25, with vendor creation dates, and the "
                    "supplier price agreements."
                ),
            ),
            ("SP4", "K1"): (
                (
                    f"What is behind the amount_change of {sp('SP4')} in AP-NONPO entries to Repairs and maintenance "
                    "(SP4), beyond the about 200,000 GBP that K1 states for the lift maintenance contract?"
                ),
                (
                    "Voucher activity on AP-NONPO to Repairs and maintenance by vendor for FY24 and FY25, with vendor "
                    "creation dates."
                ),
            ),
            ("U1", "U3", "PS3"): (
                (
                    f"How were the ACQ-MATCH entries that K.NOVAK (U1: {su('U1', 'entries_fy25')} entries, "
                    f"{su('U1', 'amount_fy25')}) and T.BAKER (U3: {su('U3', 'entries_fy25')} entries, "
                    f"{su('U3', 'amount_fy25')}) posted in FY25 initiated, matched to their orders and receiving "
                    "reports, and approved, when PS3 describes SYS_MATCH as recording ACQ-MATCH?"
                ),
                (
                    "Approval and walkthrough records for those entries, with the underlying purchase orders, "
                    "receiving reports and invoices."
                ),
            ),
            ("PS3", "USR1"): (
                (
                    "Why, and during what part of FY25, did SYS_MATCH, which USR1 describes as the automated three-way "
                    "match, not record the ACQ-MATCH entries that K.NOVAK and T.BAKER posted?"
                ),
                "The IT change and incident log for the SYS_MATCH three-way match interface for FY25.",
            ),
            ("K2", "CTL2", "U1", "U4"): (
                (
                    "Since K.NOVAK became the backup for vendor master maintenance on 2025-02-17 (K2), how are the "
                    "vendors K.NOVAK creates or changes reviewed by someone independent, when CTL2 says nobody who "
                    "enters vouchers creates or changes vendors and K.NOVAK posted through AP-NONPO (U4) and ACQ-MATCH "
                    "(U1) in FY25?"
                ),
                (
                    "The vendor master creation and change log from 2025-02-17, with user IDs, the approval of "
                    "K.NOVAK's access to the vendor master, and the record of independent review."
                ),
            ),
        },
        "not_assessed": {
            "vendors": "The views hold no vendors, so which vendors are behind the changes in SP1, SP4 and SP6 is "
            "not assessed.",
            "source documents": "The views hold no orders, receiving reports, invoices or contracts, so whether the "
            "entries are backed by real transactions is not assessed.",
            "approvals": "The views do not show who approved an entry, so how CTL1 operated in FY25 is not assessed.",
            "timing on source_users": "source_users does not show when within FY25 its rows posted, so when K.NOVAK "
            "and T.BAKER posted through ACQ-MATCH, and whether K.NOVAK's entries came after 2025-02-17, is not "
            "assessed.",
            "completeness": "Whether the population is complete and reconciles to the general ledger trial balance "
            "is not assessed.",
        },
    }


# The answer and the files


def same_keys(what: str, made: list, written: dict) -> None:
    """Stop when the wording names other items than the steps made."""
    if list(written) != made:
        raise SystemExit(f"wording of {what}: the steps make {made}, the wording has {list(written)}")


def answer(found: list[dict], changes: list[dict], targets: dict, words: dict) -> dict:
    """The whole golden answer, in understanding-update@4."""
    same_keys("notes", [s["id"] for s in found], words["notes"])
    same_keys("changes", [c["source_pattern"] for c in changes], words["changes"])
    same_keys("questions", [tuple(t["about"]) for t in targets["needed"]], words["questions"])
    same_keys("not_assessed", [n["topic"] for n in NOT_ASSESSED], words["not_assessed"])
    return {
        "streams": [{**s, "note": words["notes"][s["id"]]} for s in found],
        "changes": [
            {
                "source_pattern": c["source_pattern"],
                "stream": c["stream"],
                "coverage": c["coverage"],
                "covered_by": c["covered_by"],
                "note": words["changes"][c["source_pattern"]][0],
                "corroborate_with": words["changes"][c["source_pattern"]][1],
            }
            for c in changes
        ],
        "questions": [
            {
                "about": t["about"],
                "topic": t["topic"],
                "assertion": t["assertion"],
                "ask": t["ask"],
                "question": words["questions"][tuple(t["about"])][0],
                "corroborate_with": words["questions"][tuple(t["about"])][1],
            }
            for t in targets["needed"]
        ],
        "not_assessed": [words["not_assessed"][n["topic"]] for n in NOT_ASSESSED],
    }


def main() -> None:
    bundle = json.loads((CASE / "bundle.json").read_text())
    views = Views(bundle)
    rows = assign_rows(views, READING)
    users = check_users(views, READING, rows)
    found = streams(rows, users)
    tested = threshold_test(views)
    changes = coverage(views, READING, rows, found, tested)
    targets = question_targets(views, READING, rows, found, changes)

    steps = {
        # Through JSON and back, so the tuples are lists: dumps keeps a tuple on one line.
        "context-read": {
            "prompt": f"{PROMPT}, What you receive",
            "made_by": "hand",
            **json.loads(json.dumps(asdict(READING))),
        },
        "stage1-streams": {
            "prompt": f"{PROMPT}, Stage 1: streams",
            "made_by": "code",
            "rows": rows,
            "source_users": users,
            "streams": found,
        },
        "stage2-changes": {
            "prompt": f"{PROMPT}, Stage 2: changes",
            "made_by": "code",
            "investigation_threshold": views.threshold,
            "threshold_test": tested,
            "coverage": changes,
        },
        "stage3-questions": {"prompt": f"{PROMPT}, Stage 3: questions", "made_by": "code", **targets},
        "stage4-not-assessed": {
            "prompt": f"{PROMPT}, Stage 4: not_assessed",
            "made_by": "hand",
            "must_cover": NOT_ASSESSED,
        },
        "answer": answer(found, changes, targets, wording(views)),
    }
    folder = CASE / "golden"
    folder.mkdir(exist_ok=True)
    for name, content in steps.items():
        (folder / f"{name}.json").write_text(dumps(content) + "\n")
    whole = {
        "case": f"{CASE.parent.name}@{CASE.name}",
        "system": "je-understanding@3.3",
        "prompt": PROMPT,
        "output": "understanding-update@4",
        "made_by": "evaluation/forward/golden_understanding.py",
        "reviewed_by": None,
        **{name.replace("-", "_"): content for name, content in steps.items()},
    }
    (folder / "golden.json").write_text(dumps(whole) + "\n")
    print(f"wrote {len(steps) + 1} files to {folder.relative_to(REPO)}")
    for s in found:
        print(f"  {s['id']} {s['prior_stream']} {s['source_patterns']} {s['activity']} {s['users_fit']}")
    for c in changes:
        print(f"  {c['source_pattern']} {c['coverage']} {c['covered_by']}")
    for t in targets["needed"]:
        print(f"  question: {t['reason']} {t['about']}")


if __name__ == "__main__":
    main()
