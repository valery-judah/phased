"""The charts of a kept analysis (docs/evaluation/evaluators/scales.md, "The charts"): one HTML
page, charts.html, written beside the analysis's result.json. Run from evaluation/evals/:

    task eval:charts -- ap-understanding-haiku-compare-questions@1

analysis.py writes the page when it keeps an analysis; this command writes it again, such as for
an analysis kept before the charts were built, or after this file changes. The page is made from
result.json, the experiment, and what each evaluator gives, as its judging's judging.yaml says. It
reads no result file of a judging: each case summary is made again from the repeats result.json
keeps, so the page shows what the tables show.

- Verdicts: for each case, a grid with a row for each evaluator, and for each check and item that
  isn't all pass in some arm, and a column for each repeat, grouped by arm, then the case summary,
  then what became of the case beside the baseline.
- Categories: for each case, a bar for each repeat, split by category and grouped by arm; under
  it, a row for each item, with its category in each repeat.
- Numbers: for each case and number, a dot for each repeat on a line for each arm, a tick at the
  median when every repeat has a value, the unit on the axis, and NOT JUDGEABLE as a hollow mark
  after the axis's end. Every value is shown, and no mean.

Each page links to an index of every page, charts.html in runs/, which is written again with each
page: the kept analyses by experiment, each with its conclusion and the judgings it read.

It calls no model, and writes only charts.html, in the analysis's folder and in runs/.
"""

from __future__ import annotations

import html
import json
import math
import statistics
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import yaml
from artifacts import AnalysisRef, EvaluatorRef, ExperimentRef, Invalid, JudgingRef, Name, read
from pydantic import ValidationError

from analysis import (
    AnalysisManifest,
    AnalysisRecord,
    AnalysisResult,
    CaseSummary,
    Change,
    Judging,
    Observation,
    Target,
    in_a_table,
    judgings,
    plural,
    runs_of,
    written,
)
from evaluators import NO_VALUES, Gives
from runner import files
from runner.domain import ANALYSES, Experiment

PAGE = "charts.html"


def shown(folder: Path) -> str:
    """`folder` from the repository root, so a published page names no one's home folder; as it
    is when it's outside the repository, such as in a test."""
    return str(folder.relative_to(files.REPO)) if folder.is_relative_to(files.REPO) else str(folder)


# What the page is made from


@dataclass(frozen=True)
class Kept:
    """A kept analysis, read: its record, its result, its experiment, and its judgings."""

    folder: Path
    record: AnalysisRecord
    result: AnalysisResult
    experiment: Experiment
    judgings: tuple[Judging, ...]

    @property
    def arms(self) -> list[Name]:
        return list(self.experiment.arms)

    @property
    def baseline(self) -> Name | None:
        return self.record.baseline

    def gives(self, judging: JudgingRef) -> dict[EvaluatorRef, Gives]:
        return next(j.record.gives for j in self.judgings if j.ref == judging)


def kept(ref: AnalysisRef) -> Kept:
    """The kept analysis `ref`, from its folder. Invalid if it isn't there, or a judging it read
    isn't there any more."""
    manifest = files.read_file(AnalysisManifest, ref, files.local().path(ref))
    experiment = files.local().experiment(manifest.experiment)
    runs = runs_of(experiment)
    folder = runs / str(manifest.experiment) / ANALYSES / str(ref)
    if not (folder / "result.json").exists():
        raise Invalid(f"{folder} holds no result.json: analyse {ref} first")
    return read_kept(folder, experiment, judgings(manifest.experiment, runs)[0])


def read_kept(folder: Path, experiment: Experiment, completed: Iterable[Judging]) -> Kept:
    """The analysis kept in `folder`, of `experiment`, with the judgings it read among `completed`.
    Invalid if result.json is in a layout of before evals@0.11.0, or a judging is gone."""
    record = read(AnalysisRecord, yaml.safe_load((folder / "analysis.yaml").read_text()), str(folder))
    try:
        result = AnalysisResult.model_validate_json((folder / "result.json").read_text())
    except ValidationError as e:
        raise Invalid(f"{folder}/result.json, kept by {record.evals}, isn't in the layout this code reads") from e
    found = {j.ref: j for j in completed}
    gone = [str(j) for j in record.judgings if j not in found]
    if gone:
        raise Invalid(f"{record.analysis} read {', '.join(gone)}, which aren't completed judgings any more")
    return Kept(folder, record, result, experiment, tuple(found[j] for j in record.judgings))


def summaries(analysis: Kept) -> dict[JudgingRef, list[CaseSummary]]:
    """Each judging's case summaries, made again from the repeats result.json keeps, in their
    order."""
    found: dict[JudgingRef, list[CaseSummary]] = {j: [] for j in analysis.record.judgings}
    repeats = analysis.experiment.repeat
    for k in analysis.result.cases:
        target = Target.parse(k.judge)
        observations = tuple(
            Observation(
                r.run,
                k.arm,
                r.repeat,
                k.case,
                target.judge,
                target.check,
                r.value,
                r.unreadable,
                k.scale,
                k.item,
                r.place,
            )
            for r in k.repeats
        )
        s = CaseSummary(k.arm, k.case, target.judge, target.check, repeats, observations, k.scale, k.item, k.absent)
        if (s.agreement, s.missing) != (k.agreement, k.missing):
            raise Invalid(
                f"{analysis.folder}: {k.judge} on {k.case} is {k.agreement}, and its repeats make it {s.agreement}"
            )
        found[k.judging].append(s)
    return found


Row = tuple[EvaluatorRef, str | None, str | None]
"""An evaluator, one of its checks or numbers, or an item under either."""


def changes(analysis: Kept, judging: JudgingRef) -> dict[tuple[Row, str], dict[Name, Change]]:
    """What became of each case in each arm beside the baseline, by row and case."""
    found: dict[tuple[Row, str], dict[Name, Change]] = {}
    for c in analysis.result.comparisons:
        if c.judging == judging:
            target = Target.parse(c.judge)
            for case, change in c.cases.items():
                found.setdefault(((target.judge, target.check, c.item), str(case)), {})[c.arm] = change
    return found


# The page's parts

STYLE = """
:root {
  color-scheme: light;
  --page: #f9f9f7; --surface: #fcfcfb; --ink: #0b0b0b; --ink-2: #52514e; --muted: #898781;
  --grid: #e1e0d9; --axis: #c3c2b7; --border: rgba(11, 11, 11, 0.10);
  --s1: #2a78d6; --s2: #eb6834; --s3: #1baf7a; --s4: #eda100;
  --s5: #e87ba4; --s6: #008300; --s7: #6250d6; --s8: #e34948; --on-s4: #0b0b0b;
  --pass-bg: rgba(12, 163, 12, 0.14); --pass-ink: #006300;
  --fail-bg: #d03b3b; --fail-ink: #ffffff; --none-bg: #f0efec; --none-ink: #52514e;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --page: #0d0d0d; --surface: #1a1a19; --ink: #f0efec; --ink-2: #c3c2b7; --muted: #898781;
    --grid: #2c2c2a; --axis: #383835; --border: rgba(255, 255, 255, 0.10);
    --s1: #3987e5; --s2: #d95926; --s3: #199e70; --s4: #c98500;
    --s5: #d55181; --s6: #0ca30c; --s7: #9085e9; --s8: #e66767; --on-s4: #ffffff;
    --pass-bg: rgba(12, 163, 12, 0.22); --pass-ink: #0ca30c;
    --fail-bg: #d03b3b; --fail-ink: #ffffff; --none-bg: #383835; --none-ink: #c3c2b7;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --page: #0d0d0d; --surface: #1a1a19; --ink: #f0efec; --ink-2: #c3c2b7; --muted: #898781;
  --grid: #2c2c2a; --axis: #383835; --border: rgba(255, 255, 255, 0.10);
  --s1: #3987e5; --s2: #d95926; --s3: #199e70; --s4: #c98500;
  --s5: #d55181; --s6: #0ca30c; --s7: #9085e9; --s8: #e66767; --on-s4: #ffffff;
  --pass-bg: rgba(12, 163, 12, 0.22); --pass-ink: #0ca30c;
  --fail-bg: #d03b3b; --fail-ink: #ffffff; --none-bg: #383835; --none-ink: #c3c2b7;
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 24px 16px 48px; background: var(--page); color: var(--ink);
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif;
}
main { max-width: 980px; margin: 0 auto; }
h1 { font-size: 22px; margin: 0 0 4px; }
h2 { font-size: 17px; margin: 32px 0 4px; }
h3 { font-size: 15px; margin: 20px 0 8px; }
h4 { font-size: 13px; margin: 16px 0 6px; color: var(--ink-2); }
p, dl { margin: 4px 0; }
.muted { color: var(--muted); }
.second { color: var(--ink-2); }
dl.about { display: grid; grid-template-columns: max-content 1fr; gap: 2px 16px; }
dl.about dt { color: var(--ink-2); }
dl.about dd { margin: 0; }
section.case {
  background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
  padding: 12px 16px 16px; margin: 12px 0;
}
.scroll { overflow-x: auto; }
table { border-collapse: separate; border-spacing: 2px; font-size: 12px; }
th, td { text-align: left; font-weight: normal; padding: 2px 6px; white-space: nowrap; }
thead th { color: var(--ink-2); font-size: 11px; }
th.row { color: var(--ink); }
th.check { padding-left: 18px; }
th.item { padding-left: 30px; color: var(--ink-2); }
td.v {
  width: 46px; text-align: center; border-radius: 4px; font-size: 11px; font-weight: 600;
  font-variant-numeric: tabular-nums;
}
td.PASS { background: var(--pass-bg); color: var(--pass-ink); }
td.FAIL { background: var(--fail-bg); color: var(--fail-ink); }
td.none { background: var(--none-bg); color: var(--none-ink); }
td.gone { color: var(--muted); font-weight: normal; }
td.summary { color: var(--ink-2); padding-left: 8px; }
td.change { color: var(--ink-2); padding-left: 12px; }
td.cat { font-size: 12px; }
.key { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px;
  vertical-align: -1px; }
.legend { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12px; color: var(--ink-2);
  margin: 4px 0 6px; }
svg { display: block; width: 100%; height: auto; min-width: 540px; }
svg text { font-size: 12px; fill: var(--ink-2); font-variant-numeric: tabular-nums; }
svg text.ink { fill: var(--ink); }
svg text.faint { fill: var(--muted); font-size: 11px; }
svg text.inside { font-size: 11px; font-weight: 600; fill: #ffffff; }
svg text.inside.s4 { fill: var(--on-s4); }
svg .gridline { stroke: var(--grid); stroke-width: 1; }
svg .axis { stroke: var(--axis); stroke-width: 1; }
svg .range { stroke: var(--axis); stroke-width: 2; stroke-linecap: round; }
svg .median { stroke: var(--ink); stroke-width: 2; }
svg .dot { fill: var(--s1); stroke: var(--surface); stroke-width: 2; }
svg .hollow { fill: var(--surface); stroke: var(--muted); stroke-width: 2; }
svg .hit { fill: transparent; }
svg .s1 { fill: var(--s1); } svg .s2 { fill: var(--s2); } svg .s3 { fill: var(--s3); }
svg .s4 { fill: var(--s4); } svg .s5 { fill: var(--s5); } svg .s6 { fill: var(--s6); }
svg .s7 { fill: var(--s7); } svg .s8 { fill: var(--s8); } svg .s0 { fill: var(--muted); }
[data-tip]:hover, [data-tip]:focus { outline: 2px solid var(--ink); outline-offset: 1px; }
svg [data-tip]:hover, svg [data-tip]:focus { outline: none; opacity: 0.8; }
table.conditions td { vertical-align: top; white-space: normal; }
table.index td { vertical-align: top; font-size: 13px; }
a { color: var(--s1); }
table.conditions ul { margin: 2px 0; padding-left: 18px; }
details { margin: 6px 0 0; font-size: 12px; }
summary { cursor: pointer; color: var(--ink-2); }
#tip {
  position: fixed; z-index: 1; max-width: 340px; padding: 6px 8px; border-radius: 6px;
  background: var(--surface); color: var(--ink); border: 1px solid var(--border);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12); font-size: 12px; white-space: pre-line;
  pointer-events: none;
}
"""

SCRIPT = """
const tip = document.getElementById("tip");
function show(event) {
  const mark = event.target.closest("[data-tip]");
  if (!mark) return;
  tip.textContent = mark.dataset.tip;
  tip.hidden = false;
  const box = mark.getBoundingClientRect();
  const below = box.bottom + 6 + tip.offsetHeight < innerHeight;
  tip.style.left = Math.max(8, Math.min(box.left, innerWidth - tip.offsetWidth - 8)) + "px";
  tip.style.top = (below ? box.bottom + 6 : box.top - tip.offsetHeight - 6) + "px";
}
function hide(event) {
  if (event.target.closest("[data-tip]")) tip.hidden = true;
}
document.addEventListener("pointerover", show);
document.addEventListener("focusin", show);
document.addEventListener("pointerout", hide);
document.addEventListener("focusout", hide);
"""


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def tip(*lines: str) -> str:
    """The attributes that give a mark its tooltip, on hover and on keyboard focus."""
    return f' data-tip="{esc(chr(10).join(lines))}" tabindex="0"'


SHORT = {"NOT JUDGEABLE": "NJ", "NOT APPLICABLE": "NA"}
"""How NOT JUDGEABLE and NOT APPLICABLE are written in a cell."""


def by_repeat(s: CaseSummary) -> dict[int, Observation]:
    return {o.repeat: o for o in s.observations}


def read_repeats(found: Iterable[CaseSummary]) -> dict[tuple[Name, str, EvaluatorRef, str | None], set[int]]:
    """For each arm, case, evaluator and check, the repeats whose answers gave items: in those, an
    item that has no value is absent, and in the others it is missing."""
    read: dict[tuple[Name, str, EvaluatorRef, str | None], set[int]] = {}
    for s in found:
        if s.item is not None:
            read.setdefault((s.arm, str(s.case), s.judge, s.check), set()).update(by_repeat(s))
    return read


def heading(s: CaseSummary, places: Iterable[str]) -> str:
    """A row's head: an evaluator, a check or number, or an item by the ids it is about and its
    places."""
    if s.item is not None:
        where = ", ".join(dict.fromkeys(places))
        return f'<th class="item">{esc(s.item)} <span class="muted">{esc(where)}</span></th>'
    if s.check is not None:
        return f'<th class="check">{esc(s.check)}</th>'
    return f'<th class="row">{esc(s.judge)}</th>'


def verdict_cell(arm: Name, n: int, o: Observation | None, absent: bool) -> str:
    """One repeat's cell: PASS or FAIL in its color, NJ or NA in gray, or absent or missing."""
    if o is None:
        text = "absent" if absent else "missing"
        why = "its answer has no item with these ids" if absent else "no result"
        return f'<td class="v gone"{tip(f"{arm}, repeat {n}", why)}>{"absent" if absent else "–"}</td>'
    value = str(o.value)
    lines = [f"{arm}, repeat {n}, run {o.run}", value + (", the answer can't be read" if o.unreadable else "")]
    lines += [o.place] if o.place else []
    kind = value if value in ("PASS", "FAIL") else "none"
    text = SHORT.get(value, value) + ("*" if o.unreadable else "")
    return f'<td class="v {kind}"{tip(*lines)}>{esc(text)}</td>'


def verdict_grid(analysis: Kept, judging: JudgingRef, case: str, found: list[CaseSummary]) -> str:
    """The grid of the verdict evaluators of one case: a row for each evaluator, and for each check
    and item that `in_a_table` shows."""
    gives = analysis.gives(judging)
    arms, repeats = analysis.arms, analysis.experiment.repeat
    against = [a for a in arms if analysis.baseline is not None and a != analysis.baseline]
    changed = changes(analysis, judging)
    read = read_repeats(found)
    by: dict[Row, list[CaseSummary]] = {}
    for s in found:
        if s.scale == "verdict":
            by.setdefault((s.judge, s.check, s.item), []).append(s)
    head = ["<tr><th></th>", *(f'<th colspan="{repeats + 1}">{esc(a)}</th>' for a in arms)]
    head += [f"<th>{esc(a)} against {esc(analysis.baseline)}</th>" for a in against]
    numbers = "".join(f"<th>{n}</th>" for n in range(1, repeats + 1)) + "<th>case summary</th>"
    sub = ["<tr><th></th>", numbers * len(arms), "<th></th>" * len(against), "</tr>"]
    rows, unreadable, hidden = [], False, {"check": 0, "item": 0}
    for row, summaries in by.items():
        if not in_a_table(summaries, gives):
            hidden["item" if row[2] is not None else "check"] += 1
            continue
        arm_of = {s.arm: s for s in summaries}
        cells = [heading(summaries[0], (p for s in summaries for p in s.places))]
        for arm in arms:
            s = arm_of[arm]
            seen = by_repeat(s)
            gave = read.get((arm, case, s.judge, s.check), set())
            for n in range(1, repeats + 1):
                cells.append(verdict_cell(arm, n, seen.get(n), s.item is not None and n in gave))
                unreadable |= n in seen and seen[n].unreadable
            cells.append(f'<td class="summary">{esc(s.shown())}</td>')
        for arm in against:
            cells.append(f'<td class="change">{esc(changed.get((row, case), {}).get(arm, ""))}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    notes = []
    if unreadable:
        notes.append("* the answer can't be read, and counts as a FAIL.")
    if any(hidden.values()):
        left = [plural(hidden["check"], "check")] if hidden["check"] else []
        left += [plural(hidden["item"], "item")] if hidden["item"] else []
        notes.append(
            f"Not shown, as in the tables: {' and '.join(left)} with no repeat that fails or is NOT JUDGEABLE."
        )
    table = f'<div class="scroll"><table>{"".join(head)}</tr>{"".join(sub)}{"".join(rows)}</table></div>'
    return table + "".join(f'<p class="muted">{esc(n)}</p>' for n in notes)


# Categories

LABEL, BARS, ROW = 150, 380, 22
"""Where a bar starts, how long the longest one is, and how tall a row is, in pixels."""


def colors(gives: Gives, found: Iterable[CaseSummary], judge: EvaluatorRef) -> dict[str, int]:
    """Each category that one of the evaluator's results has, in the order of the evaluator's
    categories, with its color: the palette's slots in their order, 1 to 8, so that the colors next
    to each other in a bar are the pairs the palette is checked for; 0, gray, past the eighth. Every
    chart of the page gives a category the same color."""
    have = set()
    for s in found:
        if s.judge == judge and s.scale == "category":
            have.update(str(v) for v in s.values())
        elif s.judge == judge and s.scale == "number" and any(v != 0 for v in s.values()):
            have.add(str(s.check))
    present = [c for c in gives.categories or () if c in have]
    return {c: n + 1 if n < 8 else 0 for n, c in enumerate(present)}


def segment(x: float, y: float, width: float, height: float, last: bool) -> str:
    """A part of a bar: square where it meets the part before it, rounded at the bar's end."""
    if not last:
        return f"M{x:.1f},{y}h{width:.1f}v{height}h{-width:.1f}z"
    r = min(4, width / 2)
    return (
        f"M{x:.1f},{y}h{width - r:.1f}a{r},{r} 0 0 1 {r},{r}v{height - 2 * r}"
        f"a{r},{r} 0 0 1 {-r},{r}h{-(width - r):.1f}z"
    )


def counts_of(
    found: list[CaseSummary], judge: EvaluatorRef, arm: Name, n: int, categories: Iterable[str]
) -> tuple[dict[str, int | float], str | None, str | None]:
    """One repeat's counts of the evaluator's items in each category, its run id, and what it has in
    place of counts: NOT JUDGEABLE, NOT APPLICABLE or no result."""
    counts: dict[str, int | float] = {}
    run = None
    by = {s.check: s for s in found if s.judge == judge and s.arm == arm and s.scale == "number" and s.item is None}
    for category in categories:
        o = by_repeat(by[category]).get(n) if category in by else None
        if o is None:
            return {}, run, "no result"
        run = o.run
        if o.value in NO_VALUES:
            return {}, run, str(o.value)
        if isinstance(o.value, int | float):
            counts[category] = o.value
    return counts, run, None


def category_bars(analysis: Kept, judging: JudgingRef, found: list[CaseSummary], judge: EvaluatorRef) -> str:
    """The legend, then a bar for each repeat, split by category and grouped by arm."""
    gives = analysis.gives(judging).get(judge, Gives())
    color = colors(gives, found, judge)
    legend = "".join(
        f'<span><span class="key" style="background: var(--s{n})"></span>{esc(c)}</span>'
        if n
        else f'<span><span class="key" style="background: var(--muted)"></span>{esc(c)}</span>'
        for c, n in color.items()
    )
    repeats = analysis.experiment.repeat
    bars = [
        (arm, n, *counts_of(found, judge, arm, n, gives.categories or ()))
        for arm in analysis.arms
        for n in range(1, repeats + 1)
    ]
    longest = max((sum(c.values()) for _, _, c, _, _ in bars), default=0) or 1
    unit = BARS / longest
    marks, y = [], 4
    for arm, n, counts, run, none in bars:
        if n == 1:
            if y > 4:
                y += 8
            marks.append(f'<text class="ink" x="0" y="{y + 15}">{esc(arm)}</text>')
        marks.append(f'<text class="faint" x="{LABEL - 10}" y="{y + 15}" text-anchor="end">repeat {n}</text>')
        if none is not None:
            why = ", the answer can't be read" if none == "NOT JUDGEABLE" else ""
            lines = [f"{arm}, repeat {n}" + (f", run {run}" if run else ""), none + why]
            marks.append(f'<text class="faint" x="{LABEL}" y="{y + 15}"{tip(*lines)}>{esc(none)}</text>')
            y += ROW
            continue
        shown = [(c, v) for c, v in counts.items() if v]
        total, x = sum(counts.values()), float(LABEL)
        for i, (category, value) in enumerate(shown):
            last = i == len(shown) - 1
            width = value * unit - (0 if last else 2)
            slot = color.get(category, 0)
            lines = [f"{arm}, repeat {n}, run {run}", f"{category}: {written(value)} of {written(total)}"]
            marks.append(f'<path class="s{slot}" d="{segment(x, y + 3, width, 16, last)}"{tip(*lines)}/>')
            if width >= 16:
                marks.append(
                    f'<text class="inside s{slot}" x="{x + width / 2:.1f}" y="{y + 15}" text-anchor="middle">'
                    f"{written(value)}</text>"
                )
            x += value * unit
        marks.append(f'<text x="{x + 6:.1f}" y="{y + 15}">{written(total)}</text>')
        y += ROW
    svg = f'<svg viewBox="0 0 {LABEL + BARS + 40} {y + 4}" style="max-width: {LABEL + BARS + 40}px">'
    return f'<div class="legend">{legend}</div><div class="scroll">{svg}{"".join(marks)}</svg></div>'


def category_cell(arm: Name, n: int, o: Observation | None, absent: bool, color: dict[str, int]) -> str:
    """One repeat's category of an item, with its color, or absent, missing, NJ or NA."""
    if o is None:
        why = "its answer has no item with these ids" if absent else "no result"
        return f'<td class="cat gone"{tip(f"{arm}, repeat {n}", why)}>{"absent" if absent else "–"}</td>'
    value = str(o.value)
    lines = [f"{arm}, repeat {n}, run {o.run}", value, *([o.place] if o.place else [])]
    if o.value in NO_VALUES:
        return f'<td class="v none"{tip(*lines)}>{SHORT[value]}</td>'
    slot = color.get(value, 0)
    key = f'<span class="key" style="background: var(--{"s" + str(slot) if slot else "muted"})"></span>'
    return f'<td class="cat"{tip(*lines)}>{key}{esc(value)}</td>'


def after_values(s: CaseSummary) -> str:
    """A category case summary without its values, which its row's cells show: `the same`, or
    `mixed: 1 absent`."""
    return s.shown().split("  ", 1)[-1]


def category_chart(
    analysis: Kept, judging: JudgingRef, case: str, found: list[CaseSummary], judge: EvaluatorRef
) -> str:
    """The bars of one category evaluator on one case, then a row for each item, with its category
    in each repeat, then the counts as a table."""
    gives = analysis.gives(judging).get(judge, Gives())
    color = colors(gives, found, judge)
    arms, repeats = analysis.arms, analysis.experiment.repeat
    against = [a for a in arms if analysis.baseline is not None and a != analysis.baseline]
    changed = changes(analysis, judging)
    read = read_repeats(found)
    head = "<tr><th></th>" + "".join(f'<th colspan="{repeats + 1}">{esc(a)}</th>' for a in arms)
    head += "".join(f"<th>{esc(a)} against {esc(analysis.baseline)}</th>" for a in against) + "</tr>"
    numbers = "".join(f"<th>{n}</th>" for n in range(1, repeats + 1)) + "<th></th>"
    head += "<tr><th></th>" + numbers * len(arms) + "<th></th>" * len(against) + "</tr>"
    items: dict[str, list[CaseSummary]] = {}
    for s in found:
        if s.judge == judge and s.scale == "category" and s.item is not None:
            items.setdefault(s.item, []).append(s)
    rows = []
    for item, summaries in items.items():
        arm_of = {s.arm: s for s in summaries}
        cells = [heading(summaries[0], (p for s in summaries for p in s.places))]
        for arm in arms:
            s = arm_of[arm]
            seen, gave = by_repeat(s), read.get((arm, case, judge, None), set())
            cells += [category_cell(arm, n, seen.get(n), n in gave, color) for n in range(1, repeats + 1)]
            cells.append(f'<td class="summary">{esc(after_values(s))}</td>')
        cells += [
            f'<td class="change">{esc(changed.get(((judge, None, item), case), {}).get(a, ""))}</td>' for a in against
        ]
        rows.append("<tr>" + "".join(cells) + "</tr>")
    counted = []
    for category in color:
        by = {s.arm: s for s in found if s.judge == judge and s.check == category and s.scale == "number"}
        cells = [f'<th class="row">{esc(category)}</th>']
        cells += [f'<td class="summary">{esc(by[a].shown()) if a in by else ""}</td>' for a in arms]
        cells += [
            f'<td class="change">{esc(changed.get(((judge, category, None), case), {}).get(a, ""))}</td>'
            for a in against
        ]
        counted.append("<tr>" + "".join(cells) + "</tr>")
    count_head = "<tr><th></th>" + "".join(f"<th>{esc(a)}</th>" for a in arms)
    count_head += "".join(f"<th>{esc(a)} against {esc(analysis.baseline)}</th>" for a in against) + "</tr>"
    table = f'<div class="scroll"><table>{head}{"".join(rows)}</table></div>'
    counts = f"<details><summary>the counts as a table</summary><table>{count_head}{''.join(counted)}</table></details>"
    return category_bars(analysis, judging, found, judge) + table + counts


# Numbers

X0, X1, NONE, TEXT, WIDE, LINE = 120, 440, 458, 480, 700, 36
"""Where the axis starts and ends, where a mark without a value is, where the text on the right
starts, how wide the plot is, and how tall each arm's line is, in pixels."""


def ticks(values: list[int | float]) -> list[float]:
    """Round values for the axis, about five, from at or below the lowest value to at or above the
    highest; whole numbers when every value is one."""
    lo, hi = min(values), max(values)
    if lo == hi:
        lo, hi = lo - 1, hi + 1
    raw = (hi - lo) / 4
    size = 10 ** math.floor(math.log10(raw))
    step = next(m * size for m in (1, 2, 5, 10) if m * size >= raw)
    if all(float(v).is_integer() for v in values):
        step = max(step, 1)
    start, end = math.floor(lo / step) * step, math.ceil(hi / step) * step
    return [start + i * step for i in range(round((end - start) / step) + 1)]


def stacked(xs: list[float]) -> list[float]:
    """How far above or below its line each mark is drawn, so that marks at one place don't hide
    each other."""
    at: dict[int, int] = {}
    for x in xs:
        at[round(x)] = at.get(round(x), 0) + 1
    seen: dict[int, int] = {}
    found = []
    for x in xs:
        k = round(x)
        found.append((seen.get(k, 0) - (at[k] - 1) / 2) * 9)
        seen[k] = seen.get(k, 0) + 1
    return found


def number_chart(analysis: Kept, judging: JudgingRef, case: str, found: list[CaseSummary], row: Row, unit: str) -> str:
    """One number of one case: a line for each arm, a dot for each repeat, a tick at the median
    when every repeat has a value, and a hollow mark after the axis for each repeat with none."""
    judge, number, _ = row
    by = {s.arm: s for s in found if (s.judge, s.check, s.item) == row}
    arms = [a for a in analysis.arms if a in by]
    changed = changes(analysis, judging).get((row, case), {})
    values = [v for s in by.values() for v in s.values() if isinstance(v, int | float)]
    axis = ticks(values) if values else [0.0, 1.0]
    lo, hi = axis[0], axis[-1]

    def x(v: float) -> float:
        return X0 + (v - lo) / (hi - lo) * (X1 - X0)

    bottom = 8 + LINE * len(arms)
    marks = [f'<line class="gridline" x1="{x(t):.1f}" x2="{x(t):.1f}" y1="4" y2="{bottom}"/>' for t in axis]
    marks.append(f'<line class="axis" x1="{X0}" x2="{X1}" y1="{bottom}" y2="{bottom}"/>')
    marks += [f'<text x="{x(t):.1f}" y="{bottom + 15}" text-anchor="middle">{written(t)}</text>' for t in axis]
    marks.append(f'<text class="faint" x="{X1}" y="{bottom + 30}" text-anchor="end">{esc(unit)}</text>')
    for i, arm in enumerate(arms):
        s, cy = by[arm], 8 + LINE * i + LINE / 2
        marks.append(f'<text class="ink" x="0" y="{cy + 4}">{esc(arm)}</text>')
        valued = [o for o in sorted(s.observations, key=lambda o: o.repeat) if isinstance(o.value, int | float)]
        unvalued = [o for o in s.observations if not isinstance(o.value, int | float)]
        points = [float(o.value) for o in valued if isinstance(o.value, int | float)]
        if len(points) > 1 and min(points) != max(points):
            marks.append(
                f'<line class="range" x1="{x(min(points)):.1f}" x2="{x(max(points)):.1f}" y1="{cy}" y2="{cy}"/>'
            )
        complete = len(points) == s.repeats
        if complete:
            m = x(statistics.median(points))
            marks.append(f'<line class="median" x1="{m:.1f}" x2="{m:.1f}" y1="{cy - 11}" y2="{cy + 11}"/>')
        for o, dy in zip(valued, stacked([x(p) for p in points]), strict=True):
            lines = [f"{arm}, repeat {o.repeat}, run {o.run}", f"{number}: {written(o.value)} {unit}"]
            cx = x(float(o.value)) if isinstance(o.value, int | float) else X0
            marks.append(f'<circle class="dot" cx="{cx:.1f}" cy="{cy + dy:.1f}" r="4.5"/>')
            marks.append(f'<circle class="hit" cx="{cx:.1f}" cy="{cy + dy:.1f}" r="12"{tip(*lines)}/>')
        for o, dy in zip(unvalued, stacked([NONE] * len(unvalued)), strict=True):
            why = ", the answer can't be read" if o.value == "NOT JUDGEABLE" else ""
            lines = [f"{arm}, repeat {o.repeat}, run {o.run}", f"{number}: {o.value}{why}"]
            marks.append(f'<circle class="hollow" cx="{NONE}" cy="{cy + dy:.1f}" r="4.5"{tip(*lines)}/>')
        others = {v: s.count(v) for v in NO_VALUES} | {"missing": s.missing}
        text = f"med {written(statistics.median(points))}" if complete else "no median"
        text += "".join(f", {n} {what}" for what, n in others.items() if n)
        if arm in changed:
            marks.append(f'<text x="{TEXT}" y="{cy - 2}">{esc(text)}</text>')
            marks.append(f'<text class="faint" x="{TEXT}" y="{cy + 12}">{esc(changed[arm])}</text>')
        else:
            marks.append(f'<text x="{TEXT}" y="{cy + 4}">{esc(text)}</text>')
    svg = f'<svg viewBox="0 0 {WIDE} {bottom + 36}" style="max-width: {WIDE}px">{"".join(marks)}</svg>'
    head = "<tr><th></th>" + "".join(f"<th>{n}</th>" for n in range(1, analysis.experiment.repeat + 1))
    head += "<th>case summary</th>" + ("<th>against the baseline</th>" if changed else "") + "</tr>"
    rows = []
    for arm in arms:
        seen = by_repeat(by[arm])
        cells = [f'<th class="row">{esc(arm)}</th>']
        cells += [
            f"<td>{esc(written(seen[n].value)) if n in seen else '–'}</td>"
            for n in range(1, analysis.experiment.repeat + 1)
        ]
        cells.append(f'<td class="summary">{esc(by[arm].shown())}</td>')
        cells += [f'<td class="change">{esc(changed.get(arm, ""))}</td>'] if changed else []
        rows.append("<tr>" + "".join(cells) + "</tr>")
    title = number if unit == number else f"{number} ({unit})"
    table = f"<details><summary>the values as a table</summary><table>{head}{''.join(rows)}</table></details>"
    return f'<h4 class="number">{esc(judge)}: {esc(title)}</h4><div class="scroll">{svg}</div>{table}'


# The page


def case_section(analysis: Kept, judging: Judging, case: str, found: list[CaseSummary]) -> str:
    """One case of one judging: the grid of its verdict evaluators, then each category evaluator's
    bars and items, then each number evaluator's numbers, in the order of the judging's evaluator
    set."""
    gives = judging.record.gives
    parts = [f'<section class="case"><h3>{esc(case)}</h3>']
    if any(s.scale == "verdict" for s in found):
        parts.append(verdict_grid(analysis, judging.ref, case, found))
    for e in judging.record.evaluators:
        judge, given = e.evaluator, gives.get(e.evaluator, Gives())
        if given.scale == "category":
            parts.append(f"<h4>{esc(judge)}: each item's category</h4>")
            parts.append(category_chart(analysis, judging.ref, case, found, judge))
        elif given.scale == "number":
            for number, unit in (given.units or {}).items():
                if any((s.judge, s.check) == (judge, number) for s in found):
                    parts.append(number_chart(analysis, judging.ref, case, found, (judge, number, None), unit))
    return "".join([*parts, "</section>"])


def conditions(analysis: Kept) -> str:
    """Each condition and what it found. For `others`, how many evaluators and checks it read, each
    one that is opposite, and those that are neither or undetermined, one by one when they are five
    or fewer, as the terminal's report says them."""
    if not analysis.result.conditions:
        return ""
    rows = []
    for c in analysis.result.conditions:
        if len(c.read) == 1:
            read = esc(c.read[0].counts)
        else:
            lines = []
            for result in ("opposite", "neither", "undetermined"):
                found = [r for r in c.read if r.result == result]
                if result != "opposite" and len(found) > 5:
                    lines.append(f"{result}: {len(found)} of them, each shown in the grids below")
                else:
                    lines += [f"{r.judge}: {result}, {r.counts}" for r in found]
            met = sum(r.result == "met" for r in c.read)
            items = "".join(f"<li>{esc(line)}</li>" for line in lines)
            read = f"{len(c.read)} evaluators and checks, {met} met" + (f"<ul>{items}</ul>" if items else "")
        cells = [esc(c.reads), esc(c.arm), esc(c.expect), f"<strong>{esc(c.result)}</strong>", read]
        rows.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")
    head = "<tr><th>reads</th><th>arm</th><th>expects</th><th>result</th><th>what it read</th></tr>"
    return f'<h2>Conditions</h2><div class="scroll"><table class="conditions">{head}{"".join(rows)}</table></div>'


HINT = (
    '<p class="muted">Hover over or focus a mark for its repeat and run id. Each chart has its values'
    " as a table under it.</p>"
)


def page(analysis: Kept) -> str:
    record, experiment, result = analysis.record, analysis.experiment, analysis.result
    found = summaries(analysis)
    arms = ", ".join(map(str, analysis.arms))
    conclusion = result.conclusion or "none: the manifest has no conditions"
    about = [
        ("experiment", str(experiment.ref)),
        ("question", experiment.question),
        ("arms", f"{arms}: {plural(experiment.repeat, 'repeat')} each"),
    ]
    if record.baseline is not None:
        about.append(("compared", f"each arm with {record.baseline}, by {record.rule}"))
    about += [
        ("conclusion", conclusion + (", exploratory" if record.exploratory else "")),
        ("analysed", f"{record.execution.ended} by {record.evals}"),
        ("kept in", shown(analysis.folder)),
    ]
    parts = [
        f'<p><a href="../../../{INDEX}">All charts</a></p>',
        f"<h1>{esc(record.analysis)}</h1>",
        '<dl class="about">' + "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in about) + "</dl>",
        HINT,
        conditions(analysis),
    ]
    for judging in analysis.judgings:
        parts.append(f"<h2>{esc(judging.ref)}</h2>")
        parts.append(f'<p class="second">judged by {esc(judging.record.evaluator_set)}</p>')
        cases = list(dict.fromkeys(str(s.case) for s in found[judging.ref]))
        for case in cases:
            parts.append(case_section(analysis, judging, case, [s for s in found[judging.ref] if str(s.case) == case]))
    if result.missing:
        lines = "".join(f"<li>{esc(m)}</li>" for m in result.missing)
        n = len(result.missing)
        what = f"{n} case summary has" if n == 1 else f"{n} case summaries have"
        parts.append(
            f"<h2>Missing</h2><details><summary>{what} a repeat with no value</summary><ul>{lines}</ul></details>"
        )
    body = "".join(parts)
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(record.analysis)}</title><style>{STYLE}</style></head>"
        f'<body><main>{body}</main><div id="tip" role="tooltip" hidden></div><script>{SCRIPT}</script></body></html>\n'
    )


def write_page(ref: AnalysisRef) -> Path:
    """Write charts.html in the folder of the kept analysis `ref`, then the index of every page
    beside it, and say where the page is."""
    analysis = kept(ref)
    path = analysis.folder / PAGE
    path.write_text(page(analysis))
    write_index(analysis.folder.parents[2])
    return path


# The index

INDEX = "charts.html"
"""The index of every kept analysis's charts, in runs/, beside the experiments' folders."""


def index_row(folder: Path) -> tuple[str, str, str, str, str]:
    """One kept analysis, as the index lists it: its name, linked to its charts when it has them,
    its conclusion, the judgings it read, when it was analysed, and by what."""
    record = yaml.safe_load((folder / "analysis.yaml").read_text())
    conclusion = (
        json.loads((folder / "result.json").read_text()).get("conclusion")
        if (folder / "result.json").exists()
        else None
    )
    name = esc(record["analysis"])
    if (folder / PAGE).exists():
        name = f'<a href="{esc(folder.relative_to(folder.parents[2]) / PAGE)}">{name}</a>'
    else:
        name += (
            f' <span class="muted">no charts: kept by {esc(record["evals"])}, in a layout charts.py can\'t read</span>'
        )
    shown = (conclusion or "none: no conditions") + (", exploratory" if record.get("exploratory") else "")
    read = "<br>".join(esc(j) for j in record["judgings"])
    return name, esc(shown), read, esc(record["execution"].get("ended", "")), esc(record["evals"])


def write_index(runs: Path) -> Path:
    """runs/charts.html: a link to the charts of each kept analysis in `runs`, by experiment, with
    the experiment's question and arms."""
    by: dict[str, list[Path]] = {}
    for found in sorted(runs.glob(f"*/{ANALYSES}/*/analysis.yaml")):
        by.setdefault(found.parents[2].name, []).append(found.parent)
    parts = ["<h1>Charts of the kept analyses</h1>", f'<p class="muted">{esc(shown(runs))}</p>']
    head = "<tr><th>analysis</th><th>conclusion</th><th>judgings read</th><th>analysed</th><th>by</th></tr>"
    for name, folders in by.items():
        parts.append(f"<h2>{esc(name)}</h2>")
        try:
            experiment = files.local().experiment(ExperimentRef.parse(name))
            arms = ", ".join(map(str, experiment.arms))
            parts.append(f'<p class="second">{esc(experiment.question)}</p>')
            parts.append(f'<p class="muted">arms {esc(arms)}: {plural(experiment.repeat, "repeat")} each</p>')
        except (Invalid, ValueError):
            pass
        rows = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in index_row(f)) + "</tr>" for f in folders)
        parts.append(
            f'<section class="case"><div class="scroll"><table class="index">{head}{rows}</table></div></section>'
        )
    if not by:
        parts.append("<p>No analysis is kept here yet.</p>")
    path = runs / INDEX
    path.write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Analysis charts</title><style>{STYLE}</style></head>"
        f"<body><main>{''.join(parts)}</main></body></html>\n"
    )
    return path


USAGE = """usage, from evaluation/evals/:
  task eval:charts -- <kept analysis, such as ap-understanding-haiku-compare-questions@1> ...
Each page is written beside its analysis's result.json, and the index of every page, charts.html,
in runs/."""


def main(argv: list[str]) -> int:
    if not argv or any(a.startswith("-") for a in argv):
        print(USAGE)
        return 2
    try:
        for text in argv:
            print(write_page(AnalysisRef.parse(text)))
    except (Invalid, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
