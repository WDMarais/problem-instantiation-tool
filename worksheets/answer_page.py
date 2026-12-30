"""
Answering one question on screen: its card, an answer pad per graded step, and the
marks each answer earns.

The page works without a script: a plain box per answer, posted and marked. With one,
``demo/static/pad.js`` puts the step's pad (``worksheets.pads``) in each box's place;
the pad writes the same text into the same box, so there is one way in, and the marking
(``worksheets.grading.grade``) can't tell a pad from typing.

Final answers only. A step a later one implies (Cambridge: a right final answer earns
the method marks before it) is offered as optional working.

An answer that can't be read is asked for again, and a blank one is "not answered":
neither is called wrong. Nothing typed is kept or put in an address.

A draft: served with ``PIT_DRAFTS=1`` only.
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace

from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.number_words import NumberWordsReadError, number_said
from worksheets import pads
from worksheets.cards import ProblemCard
from worksheets.conventions import NSC
from worksheets.generate import PROBLEMS, _tex_html
from worksheets.grading import SeedOutOfScopeError, answer_format, grade
from worksheets.paper import _html_document
from worksheets.templates.number import _whole_text
from worksheets.variants import variants

MAX_ANSWER_CHARS = 200  # as worksheets.grading.LIMITS["length"]


class NoAnswerPadError(ProblemEngineError):
    """The problem type doesn't exist, or has a step no pad can answer yet."""


@dataclass(frozen=True)
class Slot:
    """One answer: a graded step and how it is asked."""

    index: int
    part: str | None
    pad: str
    marks: int
    optional: bool  # working that a right final answer makes up for
    asks: str = ""  # which answer goes here, where the question takes several
    max_items: int | None = None  # the longest line of maths its pad takes


@dataclass(frozen=True)
class Outcome:
    """What one answer came to: ``unread``, ``blank``, ``implied`` (blank, its marks
    earned by a later answer), ``right``, ``part`` (some of its marks) or ``wrong``."""

    state: str
    marks: int
    out_of: int


def _specs(problem_id: str) -> list[dict]:
    spec = PROBLEMS[problem_id].problem.verifier_spec
    return spec if isinstance(spec, list) else [spec]


def _made_up_for(specs: list[dict], i: int) -> bool:
    return any(
        (later.get("implies_from") or later.get("implies_earlier"))
        and later.get("part") == specs[i].get("part")
        for later in specs[i + 1 :]
    )


def slots(problem_id: str) -> list[Slot]:
    """The answers ``problem_id`` asks for. Raises ``NoAnswerPadError`` where the page
    can't ask for all of them."""
    if problem_id not in PROBLEMS or not PROBLEMS[problem_id].problem.verifier_spec:
        raise NoAnswerPadError(f"no answers to give for {problem_id!r}")
    steps, specs = answer_format(problem_id), _specs(problem_id)
    if without := [s["index"] for s in steps if s["pad"] is None]:
        raise NoAnswerPadError(f"{problem_id}: no pad yet for steps {without}")
    return [
        Slot(
            s["index"],
            s["part"],
            s["pad"],
            s["marks"],
            _made_up_for(specs, i),
            specs[i].get("asks", ""),
            s["max_items"],
        )
        for i, s in enumerate(steps)
    ]


def mark(
    problem_id: str, seed: int, typed: Mapping[str, str]
) -> dict[int, Outcome] | None:
    """Each answer's outcome by step, or None where every box was left blank."""
    asked = slots(problem_id)
    given = [typed.get(f"a{s.index}", "").strip() for s in asked]
    if not any(given):
        return None
    graded = grade(problem_id, seed, [{"value": v} for v in given])
    out = {}
    for text, step in zip(given, graded["steps"]):
        got, most = step["marks_awarded"], step["marks_possible"]
        if text and not step["value_read"]:
            state = "unread"
        elif not text:
            state = "implied" if got else "blank"
        else:
            state = "right" if got == most else "part" if got else "wrong"
        out[step["index"]] = Outcome(state, got, most)
    return out


# ── the page ─────────────────────────────────────────────────────────────────

# the plain box, where there is no script: what to type in it
_HINT = {
    pads.NUMBER: "A number, like -3, 2.5 or 1/2.",
    pads.EXPRESSION: "Like 3(x + 4) or (x + 4)/3.",
    pads.RATIO: "Like 3 : 4.",
    pads.CLOCK: "A 24-hour time, like 08 20.",
    pads.DIFFERENCE: "Like 3 hours 30 minutes ahead.",
    pads.NAMED: "Like x = 4, y = -2.",
    pads.WORDS: "The number in words.",
    pads.POINT: "Like (3 ; -4).",
    pads.INTERVAL: "Like x < 2 or x ≥ 5.",
    pads.SOLUTIONS: "Like 2 or -6.",
    pads.LOG: "Like log_2(x) + 1.",
}

_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'


# a part with nothing to type, such as a "show that"
_ON_PAPER = '<p class="hint">Work this one out on paper: it isn\'t marked here.</p>'


def _shown(tex: str) -> str:
    """Maths on a line of its own, or nothing where there is none."""
    return f"<p>$${_tex_html(tex)}$$</p>" if tex else ""


def _marks(n: int) -> str:
    return f"{n} mark{'' if n == 1 else 's'}"


def _words_say(text: str, instruction: str, number: int) -> str:
    """What a wrong answer in words says, read back. ``number``, the right one, is
    named only where ``instruction`` prints it: anywhere else it is the answer."""
    try:
        said = number_said(text)
    except NumberWordsReadError:
        return "These words don't make a number."
    asked = _whole_text(number, NSC)
    printed = re.search(rf"(?<!\d){re.escape(asked)}(?!\d)", instruction)
    return f"Your words say {_whole_text(said, NSC)}" + (
        f"; the question asks for {asked}." if printed else "."
    )


def _said(o: Outcome, note: str = "") -> str:
    if o.state == "unread":
        words = "We couldn't read this answer, so it isn't marked yet."
    elif o.state == "blank":
        words = "Not answered."
    elif o.state == "implied":
        words = f"✓ {_marks(o.marks)}, earned by your answer below"
    elif o.state == "right":
        words = f"✓ Right: {_marks(o.marks)}"
    elif o.state == "part":
        words = f"{o.marks} of {_marks(o.out_of)}"
    else:
        words = f"✗ Not right: 0 of {_marks(o.out_of)}{f'. {note}' if note else ''}"
    return f'<span class="said {o.state}">{words}</span>'


def _answer_html(
    slot: Slot,
    card: ProblemCard,
    letters: list[str],
    text: str,
    outcome: Outcome | None,
    note: str,
) -> str:
    name = f"a{slot.index}"
    lead = (
        pads.asked_letter(card.instruction)
        if slot.pad in (pads.NUMBER, pads.EXPRESSION, pads.LOG) and not slot.asks
        else None
    )
    if slot.optional:
        label = "Working, if you want to show it: a time you worked out"
    elif slot.asks:
        label = f"Your answer: {slot.asks}"
    else:
        label = "Your answer"
    # "$" would be read as maths by the KaTeX pass, attributes included
    value = html.escape(text, quote=True).replace("$", "&#36;")
    return (
        f'<div class="answer" data-pad="{slot.pad}" data-letters="{" ".join(letters)}"'
        f"{f' data-items={slot.max_items}' if slot.max_items else ''}"
        f"{' data-optional' if slot.optional else ''}>"
        f'<label for="{name}">{label} <span class="worth">({_marks(slot.marks)})'
        "</span></label>"
        f'<div class="line">{f"${lead} =$" if lead else ""}'
        f'<input id="{name}" name="{name}" value="{value}"'
        f' maxlength="{MAX_ANSWER_CHARS}" autocomplete="off" autocapitalize="off"'
        ' spellcheck="false"></div>'
        f'<p class="hint">{_HINT[slot.pad]}</p>'
        f'<p class="result" role="status">{_said(outcome, note) if outcome else ""}</p>'
        "</div>"
    )


class PageHasNoHeadError(ValueError):
    """The rendered document has no ``<head>`` to put the viewport tag in."""


def _tally(typed: Mapping[str, str] | None, marked: dict[int, Outcome] | None) -> str:
    if typed is None:
        return ""
    if marked is None:
        return "Fill in an answer first."
    if any(o.state == "unread" for o in marked.values()):
        return ""
    got = sum(o.marks for o in marked.values())
    return f"{got} of {_marks(sum(o.out_of for o in marked.values()))}"


def render_answer_html(
    problem_id: str,
    seed: int,
    typed: Mapping[str, str] | None,
    *,
    head: str = "",
    script: str = "",
) -> str:
    """The page for one seed of ``problem_id``; with ``typed``, marked."""
    asked = slots(problem_id)
    drawn = variants(problem_id, [seed])
    if not drawn.variants:
        raise SeedOutOfScopeError(f"{problem_id} seed {seed} serves no question")
    params = drawn.variants[0].params
    card = PROBLEMS[problem_id].template(params, detail="full")
    marked = mark(problem_id, seed, typed) if typed is not None else None
    specs = _specs(problem_id)
    asks = {None: card.instruction} | {
        sp.part: sp.instruction for sp in card.subparts or []
    }

    def note(s: Slot) -> str:
        if s.pad != pads.WORDS or not marked or marked[s.index].state != "wrong":
            return ""
        number = params[specs[s.index].get("param_key", "answer")]
        return _words_say(typed[f"a{s.index}"], asks[s.part], number)

    def answers(part: str | None) -> str:
        return "".join(
            _answer_html(
                replace(s, asks=pads.asks_text(s.asks, asks[s.part])),
                card,
                pads.letters_of(specs[s.index], card),
                (typed or {}).get(f"a{s.index}", ""),
                (marked or {}).get(s.index),
                note(s),
            )
            for s in asked
            if s.part == part
        )

    body = [f'<p class="stem">{card.instruction}</p>']
    body.append(_shown(card.display_math))
    if card.graph_svg:
        body.append(f'<div class="slot-graph">{card.graph_svg}</div>')
    parts = {sp.part: sp for sp in card.subparts or []}
    if stray := {s.part for s in asked} - parts.keys() - {None}:
        raise NoAnswerPadError(f"{problem_id}: steps for parts not on the card {stray}")
    body.append(answers(None))
    for sp in parts.values():
        body.append(
            f"<section><p><b>{sp.suffix}</b> {sp.instruction}</p>"
            f"{_shown(sp.display_math)}"
            f"{answers(sp.part) or _ON_PAPER}</section>"
        )
    page = _html_document(
        "Answer a question",
        '<div class="doc answers">'
        f'<form method="post" action="/answer/{problem_id}?seed={seed}">'
        f"{''.join(body)}"
        '<div class="actions"><button class="main">Check</button>'
        f'<span class="tally" role="status">{_tally(typed, marked)}</span></div></form>'
        f'<p><a href="/answer/{problem_id}">Another one like this</a></p></div>',
        script=script,
    )
    if "<head>\n" not in page or "</head>" not in page:
        raise PageHasNoHeadError("the answer page has no <head>")
    page = page.replace("<head>\n", f"<head>\n{_VIEWPORT}\n", 1)
    return page.replace("</head>", f"{head}</head>", 1)
