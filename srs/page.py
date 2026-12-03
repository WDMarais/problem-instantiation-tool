"""
The SRS teaser: one day of a simulated student's route (``/srs/simulated``,
served, linked from the front page once the user has seen it). ``/route`` is left
for a real student's day, once marks are stored.

Written for a reader who arrives cold (a newsletter link, often on a phone): it says
what the page is and why spaced review of method steps beats rereading, then shows
the day. Each item shows what the student would be given: the stem, the parts the
attempt works through (an attempt at A on a compound works M first), with the memo
folded under each, and how the simulated student did, step by step, with when each
step comes back. At the end, every step met so far as a strip of days, so the
spacing (gaps growing after a pass, shrinking after a fail) can be seen. Steps are
named in plain words (``srs.labels``), never by their skill id.
"""

from __future__ import annotations

import html

from problem_instantiation_tool.evidence import Evidence
from srs.items import BOOKKEEPING, attempt_asks, item, params_at, programme
from srs.items import item_skills as _item_skills
from srs.labels import label
from srs.schedule import Route, SkillState, fold
from srs.simulate import Day, run
from worksheets.cards import ProblemCard
from worksheets.generate import PROBLEMS
from worksheets.paper import _html_document

MAX_DAY = 28  # a run is recomputed per request: day 30 takes about 7 s
FIRST_DAY = 7  # the day a reader lands on: a week in, reviews outnumber new items

_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'


class RouteDayError(ValueError):
    """The page was asked for a day before the start or past ``MAX_DAY``."""


class PageHasNoHeadError(ValueError):
    """The rendered document has no ``<head>`` to put the viewport tag in."""


_SANS = "system-ui, -apple-system, 'Segoe UI', sans-serif"

# Right and wrong, drawn for a white page; the dark theme (the paper's, which follows
# the system unless the reader picked one) lightens them, since dark red and dark green
# all but vanish on its page.
_DARK_MARKS = "--srs-right: #4ade80; --srs-wrong: #f87171; --srs-missed: #f87171;"

_CSS = f"""
:root {{ --srs-right: #176317; --srs-wrong: #9b1c1c; --srs-missed: #b42323; }}
@media screen and (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{ {_DARK_MARKS} }}
}}
@media screen {{ :root[data-theme="dark"] {{ {_DARK_MARKS} }} }}
.route {{ max-width: 46em; line-height: 1.45; }}
.route p, .route ul, .route details, .route table {{ margin: .6em 0; }}
.route h1 {{ font-size: 1.6em; line-height: 1.2; margin: .2em 0 .4em; }}
.route h2 {{ font-size: 1.2em; margin: 1.6em 0 .4em; }}
.route .eyebrow, .route .kind, .route nav, .route .steps, .route .how,
.route summary, .route .today {{ font-family: {_SANS}; }}
.route .eyebrow {{ font-size: .8em; text-transform: uppercase; letter-spacing: .06em;
  color: var(--muted); }}
.route .lede {{ font-size: 1.08em; }}
.route ul.plain {{ padding-left: 1.2em; }}
.route summary {{ cursor: pointer; padding: .7em 0; }}
.route .item summary {{ color: var(--muted); font-size: .9em; }}
/* a finger: a fold-out's line is a 44px target on a touch screen */
@media (pointer: coarse) {{
  .route summary {{ min-height: 44px; box-sizing: border-box; }}
}}
.route details.why {{ border: 1px solid var(--rule); border-radius: 6px;
  padding: 0 .8em; }}
.route nav {{ display: flex; gap: .5em; margin: 1em 0; }}
.route nav a, .route nav span {{ flex: 1; min-height: 44px; display: flex;
  align-items: center; justify-content: center; border: 1px solid var(--rule);
  border-radius: 6px; text-decoration: none; color: var(--ink); }}
.route nav span {{ color: var(--faint); border-style: dashed; }}
.route nav b {{ flex: 1.2; display: flex; align-items: center;
  justify-content: center; }}
.route .today {{ background: var(--tint); border-left: 4px solid var(--ink);
  padding: .5em .8em; }}
.route .item {{ border-top: 1px solid var(--rule); margin-top: 1.4em;
  padding-top: .8em; }}
.route .item > p {{ margin: .4em 0; }}
.route .kind {{ font-size: .85em; color: var(--muted); margin-bottom: .3em; }}
.route .badge {{ display: inline-block; font-weight: 600; font-size: .85em;
  padding: .1em .55em; border-radius: 4px; margin-right: .4em; }}
.route .badge.review {{ background: #dbeafe; color: #1e3a8a; }}
.route .badge.new {{ background: var(--badge-bg); color: var(--badge-ink); }}
.route .how {{ list-style: none; padding: 0; font-size: .92em;
  border: 1px solid var(--rule-soft); border-radius: 6px; }}
.route .how li {{ display: flex; gap: .5em; padding: .35em .6em;
  border-top: 1px solid var(--rule-soft); }}
.route .how li:first-child {{ border-top: 0; }}
.route .how .head {{ color: var(--muted); font-size: .9em; }}
.route .mark {{ font-weight: 700; width: 1.1em; flex: none; }}
.route .pass .mark {{ color: var(--srs-right); }}
.route .fail .mark {{ color: var(--srs-wrong); }}
.route .what {{ flex: 1; }}
.route .next {{ color: var(--muted); white-space: nowrap; }}
.route svg {{ max-width: 100%; height: auto; }}
.route .katex-display {{ overflow-x: auto; overflow-y: hidden; }}
.route .steps {{ font-size: .9em; }}
.route .steps .row {{ margin: .7em 0; }}
.route .steps .lab {{ display: flex; justify-content: space-between; gap: .5em; }}
.route .strip {{ display: grid; gap: 2px; margin-top: .2em; max-width: 30em; }}
.route .strip i {{ height: 12px; border-radius: 2px; background: var(--rule-faint); }}
.route .strip i.p {{ background: #2f8f3a; }}
.route .strip i.f {{ background: transparent;
  box-shadow: inset 0 0 0 2px var(--srs-missed); }}
.route .strip i.t {{ outline: 1px solid var(--ink); outline-offset: 1px; }}
.route .key i {{ display: inline-block; width: 12px; height: 12px; border-radius: 2px;
  vertical-align: -1px; margin: 0 .2em 0 .6em; }}
.route .key i.p {{ background: #2f8f3a; }}
.route .key i.f {{ box-shadow: inset 0 0 0 2px var(--srs-missed); }}
.route .key i.n {{ background: var(--rule-faint); }}
@media (max-width: 600px) {{
  .route.doc {{ margin: 0; padding: 1em 1em 2em; box-shadow: none; }}
}}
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
        # the paper's box: in dark mode it puts the figure on a light card of its
        # own, so the labels' white glyph halos don't show against the dark page
        out.append(f'<div class="slot-graph">{card.graph_svg}</div>')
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


def _gap(state: SkillState, day: int) -> str:
    n = state.due_day - day
    return "back tomorrow" if n == 1 else f"back in {n} days"


def _results(ev: list[Evidence], after: dict[str, SkillState], day: int) -> str:
    """How the student did, one line per step: a step with several results (or a
    carried error) is right only if every result passed."""
    by_skill: dict[str, list[Evidence]] = {}
    for e in ev:
        by_skill.setdefault(e.skill, []).append(e)
    rows = []
    for skill, es in by_skill.items():
        passed = all(e.outcome == "pass" for e in es)
        carried = passed and any(e.status == "follow_through" for e in es)
        how = "carried through an earlier slip" if carried else ""
        next_ = "" if skill in BOOKKEEPING else _gap(after[skill], day)
        rows.append(
            f'<li class="{"pass" if passed else "fail"}">'
            f'<span class="mark" aria-label="{"right" if passed else "wrong"}">'
            f"{'✓' if passed else '✗'}</span>"
            f'<span class="what">{html.escape(label(skill))}'
            f"{f' <i>({how})</i>' if how else ''}</span>"
            f'<span class="next">{next_}</span></li>'
        )
    head = '<li class="head">How the simulated student did, step by step</li>'
    return f'<ul class="how">{head}{"".join(rows)}</ul>'


def _history(days: list[Day]) -> dict[str, dict[int, bool]]:
    """Per skill, the days it was worked and whether every record that day passed
    (one review per skill per day, as ``schedule.fold`` counts it)."""
    out: dict[str, dict[int, bool]] = {}
    for d in days:
        for e in d.evidence:
            seen = out.setdefault(e.skill, {})
            seen[e.day] = seen.get(e.day, True) and e.outcome == "pass"
    return out


def _strips(days: list[Day], after: dict[str, SkillState], day: int) -> str:
    history = _history(days)
    order = {
        s: i
        for i, s in enumerate(s for it in programme() for s in _item_skills(it.key))
    }
    skills = sorted(
        (s for s in history if s not in BOOKKEEPING),
        key=lambda s: (min(history[s]), order[s]),
    )
    # the whole preview's days, so a strip fills up as the weeks go by
    cols = f"grid-template-columns: repeat({MAX_DAY + 1}, 1fr)"
    rows = []
    for s in skills:
        cells = []
        for d in range(day + 1):
            worked = history[s].get(d)
            cls = "n" if worked is None else ("p" if worked else "f")
            cls += " t" if d == day else ""
            cells.append(f'<i class="{cls}"></i>')
        worked_on = ", ".join(
            f"day {d} {'right' if ok else 'wrong'}"
            for d, ok in sorted(history[s].items())
        )
        rows.append(
            f'<div class="row"><div class="lab"><span>{html.escape(label(s))}</span>'
            f'<span class="next">{_next(after[s], day)}</span></div>'
            f'<div class="strip" style="{cols}" role="img" '
            f'aria-label="{html.escape(worked_on, quote=True)}">{"".join(cells)}</div>'
            "</div>"
        )
    return (
        '<section class="steps"><h2>Every step so far</h2>'
        f"<p>One row per step, one square per day from day 0 to day {day} (today "
        "outlined):"
        '<span class="key"><i class="p"></i>right<i class="f"></i>wrong'
        '<i class="n"></i>not asked</span></p>'
        "<p>A wrong day brings a step back within a day or two; each right day "
        "after that pushes its next review further out.</p>"
        f"{''.join(rows)}</section>"
    )


def _next(state: SkillState, day: int) -> str:
    if state.due_day > day:
        return f"next: day {state.due_day}"
    return "due, no room today"


def _count(n: int, what: str) -> str:
    return f"{n} {what}{'' if n == 1 else 's'}"


def _summary(r: Route, met: int) -> str:
    """Today's route in a sentence or two."""
    if not r.items:
        return '<p class="today"><b>Today: nothing due and nothing new.</b></p>'
    parts = []
    if r.reviews:
        parts.append(
            f"{_count(len(r.reviews), 'review')} covering "
            f"{_count(len(r.due) - len(r.uncovered), 'due step')}"
        )
    if r.new:
        parts.append(f"{len(r.new)} new")
    head = f"<b>Today: {_count(len(r.items), 'question')}</b>: {', '.join(parts)}."
    before = f" {_count(met, 'step')} met before today." if met else " The first day."
    later = (
        f" {_count(len(r.uncovered), 'more due step')} didn't fit and "
        f"{'waits' if len(r.uncovered) == 1 else 'wait'} for another day."
        if r.uncovered
        else ""
    )
    return f'<p class="today">{head}{before}{later}</p>'


def _nav(student: str, day: int) -> str:
    q = html.escape(student, quote=True)
    cells = []
    for d, text in ((day - 1, f"← Day {day - 1}"), (day + 1, f"Day {day + 1} →")):
        if 0 <= d <= MAX_DAY:
            cells.append(f'<a href="/srs/simulated?student={q}&amp;day={d}">{text}</a>')
        else:
            cells.append(f"<span>{'start' if d < 0 else 'end of the preview'}</span>")
    return f'<nav aria-label="days">{cells[0]}<b>Day {day}</b>{cells[1]}</nav>'


_WHY = """
<details class="why"><summary>Why not just reread your notes?</summary>
<p>Rereading feels like work but checks nothing: the page is in front of you, so
everything looks familiar. Two things reliably make learning stick: <b>pulling it
out of memory</b> (working a question without looking) and <b>spacing</b> those
attempts out, just before you would forget.</p>
<p>Flashcard apps like Anki do both for facts. Maths isn't facts: what has to stick
is a method, a chain of steps. So each step gets its own schedule, and every
review is a fresh question with new numbers, so what gets remembered is how to do
it, not the answer.</p>
</details>
"""

_ABOUT = """
<section class="about"><h2>What you're looking at</h2>
<ul class="plain">
<li>The student is <b>simulated</b>: a model whose chance of getting each step
right rises with practice and fades with time. Their answers are marked by the
same checker that marks typed answers, step by step, including errors carried
from an earlier step.</li>
<li>The questions come from the same generators as the past-paper practice on this
site, at fresh numbers each day. The schedule is FSRS, the scheduler modern Anki
offers, run per step instead of per card.</li>
<li>This is a preview: a real student's marks aren't stored yet, so for now the
schedule is shown, not kept.</li>
</ul>
<p><a href="/">Try a past paper</a></p>
</section>
"""


def render_route_html(student: str, day: int) -> str:
    """Day ``day`` of ``student``'s simulated run, from day 0."""
    if not 0 <= day <= MAX_DAY:
        raise RouteDayError(f"day {day}: pick 0 to {MAX_DAY}")
    days = run(student, day + 1)
    today = days[-1]
    r = today.route
    ledger = [e for d in days for e in d.evidence]
    after = fold(ledger)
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
        badge = (
            '<span class="badge review">Review</span>steps due today, new numbers'
            if key in r.reviews
            else '<span class="badge new">New</span>steps not met before'
        )
        parts.append(
            f'<div class="item" data-item="{html.escape(key, quote=True)}" '
            f'data-seed="{seed}"><div class="kind">{badge}</div>'
            f"{_question(card, attempt_asks(model, it.ask))}"
            f"{_results(ev, after, day)}</div>"
        )
    if not parts:
        parts.append("<p>Nothing due and nothing new: done for today.</p>")
    met = set(fold(e for d in days[:-1] for e in d.evidence)) - BOOKKEEPING
    body = (
        '<div class="doc route">'
        '<p class="eyebrow">Preview · spaced repetition for maths methods</p>'
        f"<h1>One student's maths revision: day {day}</h1>"
        '<p class="lede">A simulated Grade 12 student\'s work for the day. Each '
        "question breaks into the steps of its method, and each step has its own "
        "review date, like a flashcard: get it wrong and it is back within a day or "
        "two; keep getting it right and the gaps grow. Anki for methods, not "
        "facts.</p>"
        f"{_WHY}{_nav(student, day)}{_summary(r, len(met))}{''.join(parts)}"
        f"{_strips(days, after, day)}{_nav(student, day)}{_ABOUT}</div>"
    )
    page = _html_document(
        f"One student's maths revision: day {day}", body, extra_css=_CSS
    )
    if "<head>\n" not in page:
        raise PageHasNoHeadError("the route page has no <head> for the viewport tag")
    return page.replace("<head>\n", f"<head>\n{_VIEWPORT}\n", 1)
