"""
A draft page: one day of a simulated student's route (``/srs/simulated``, served
only with PIT_DRAFTS=1, like ``/entry``). ``/route`` is left for a real student's
day, once marks are stored.

Each item shows what the student would be given: the stem, the parts the attempt
works through (an attempt at A on a compound works M first), with the memo folded
under each, and how the simulated student did, skill by skill. The same page is a
day's work for a real reader on paper; their marks don't come back yet (no
storage).
"""

from __future__ import annotations

import html

from problem_instantiation_tool.evidence import Evidence
from srs.items import attempt_asks, item, params_at
from srs.schedule import fold
from srs.simulate import run
from worksheets.cards import ProblemCard
from worksheets.generate import PROBLEMS
from worksheets.paper import _html_document

MAX_DAY = 28  # a run is recomputed per request: day 30 takes about 7 s


class RouteDayError(ValueError):
    """The page was asked for a day before the start or past ``MAX_DAY``."""


_CSS = """
.route .item { border-top: 1px solid #ccc; margin-top: 1.2em; padding-top: .6em; }
.route .kind { font-size: .8em; text-transform: uppercase; letter-spacing: .05em;
  color: #555; }
.route table { border-collapse: collapse; margin: .4em 0; font-size: .9em; }
.route td, .route th { border: 1px solid #ccc; padding: .15em .5em; text-align: left; }
.route .pass { color: #176317; } .route .fail { color: #9b1c1c; }
.route nav a { margin-right: 1em; }
.route svg { max-width: 22em; height: auto; }
"""


def _memo(steps: list[str]) -> str:
    if not steps:
        return ""
    lines = "".join(f"<p>${s}$</p>" for s in steps)
    return f"<details><summary>Memo</summary>{lines}</details>"


def _question(card: ProblemCard, asks: tuple[str, ...]) -> str:
    out = [f"<p>{card.instruction}</p>"]
    if card.display_math:
        out.append(f"<p>$${card.display_math}$$</p>")
    if card.graph_svg:
        out.append(card.graph_svg)
    if not card.subparts:
        out.append(_memo(card.worked_steps))
        return "".join(out)
    for sp in card.subparts:
        if sp.part not in asks:
            continue
        given = f"<p>$${sp.display_math}$$</p>" if sp.display_math else ""
        out.append(f"<p><b>{sp.suffix}</b> {sp.instruction}</p>{given}")
        out.append(_memo(sp.memo_steps))
    return "".join(out)


def _results(ev: list[Evidence]) -> str:
    rows = "".join(
        f'<tr><td>{html.escape(e.skill)}</td><td class="{e.outcome}">'
        f"{e.status.replace('_', '-')}</td></tr>"
        for e in ev
    )
    return f"<table><tr><th>skill</th><th>simulated</th></tr>{rows}</table>"


def render_route_html(student: str, day: int) -> str:
    """Day ``day`` of ``student``'s simulated run, from day 0."""
    if not 0 <= day <= MAX_DAY:
        raise RouteDayError(f"day {day}: pick 0 to {MAX_DAY}")
    days = run(student, day + 1)
    today = days[-1]
    r = today.route
    parts = []
    for key, seed in zip(r.items, today.seeds):
        it = item(key)
        params = params_at(it.family, seed)
        model = it.family.model(params)
        card = PROBLEMS[it.problem_id].template(params, detail="full")
        ev = [
            e
            for e in today.evidence
            if e.seed == seed and e.problem_id == it.problem_id
        ]
        kind = "review" if key in r.reviews else "new"
        parts.append(
            f'<div class="item"><div class="kind">{kind} · {html.escape(key)} · '
            f"seed {seed}</div>{_question(card, attempt_asks(model, it.ask))}"
            f"{_results(ev)}</div>"
        )
    if not parts:
        parts.append("<p>Nothing due and nothing new: done for today.</p>")
    due = ", ".join(html.escape(s) for s in r.due) or "none"
    later = (
        f"<p>Due but no room today ({len(r.uncovered)}): "
        f"{', '.join(html.escape(s) for s in r.uncovered)}</p>"
        if r.uncovered
        else ""
    )
    ledger = [e for d in days[:-1] for e in d.evidence]
    known = len(fold(ledger))
    q = html.escape(student, quote=True)
    nav = "".join(
        f'<a href="/srs/simulated?student={q}&amp;day={d}">{label}</a>'
        for d, label in ((day - 1, "← day before"), (day + 1, "day after →"))
        if 0 <= d <= MAX_DAY
    )
    body = (
        '<div class="doc route">'
        f"<h1>Today's route: day {day}</h1>"
        f"<p>Simulated student <b>{html.escape(student)}</b>, {known} skills met "
        f"before today. {len(r.reviews)} review items, {len(r.new)} new.</p>"
        f"<p>Due ({len(r.due)}), least likely recalled first: {due}</p>{later}"
        f"<nav>{nav}</nav>{''.join(parts)}</div>"
    )
    return _html_document(f"Route day {day}", body, extra_css=_CSS)
