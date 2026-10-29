"""
Step-by-step answer entry: a second representation of the problem model.

The paper card prints a question and its memo. This page asks for the method
instead: one input per move result (read the asymptotes, then M; f(0), then D; …),
each checked as it is entered, with follow-through. A later value that is right
from the student's own earlier mistake earns the memos' "CA" mark rather than a
second penalty (``problem_instantiation_tool.model.check``).

The words are a catalogue keyed by (op, result), separate from the model, so a
translation is another catalogue. Typed answers go through a strict parser (whole
numbers, fractions, terminating decimals, points, intervals). Nothing typed is ever
evaluated as code.

Pilot: ``hyperbola_properties`` only (docs: the problem-representation split).
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Any, Callable

import sympy

from content.problems import hyperbola_properties as hp
from problem_instantiation_tool.model import Op, ProblemModel, Verdict, check
from worksheets.cards import ProblemCard
from worksheets.generate import PROBLEMS
from worksheets.paper import _html_document
from worksheets.variants import variant


class EntryParseError(ValueError):
    """A typed answer is not in the shape its box asks for (a number, a point
    "(x; y)", an interval "[a; b)", or one of a box's choices)."""


class NoEntryForm(LookupError):
    """A problem has no step-by-step entry form (only the pilot has one)."""


@dataclass(frozen=True)
class EntryForm:
    """What a problem needs for step-by-step entry: its model, the ops to re-run
    its moves, and the words for each move result's box."""

    model: Callable[[dict], ProblemModel]
    ops: dict[str, Op]
    labels: dict[tuple[str, str], str]  # (op, result) → label; inline math in $…$
    choices: dict[str, dict[str, str]]  # result name → {value: words}, for a pick


# The words a box shows, per (op, result). Inline maths in $…$.
_HYPERBOLA_LABELS = {
    ("read_asymptotes", "x_asymptote"): "Vertical asymptote: $x =$",
    ("read_asymptotes", "y_asymptote"): "Horizontal asymptote: $y =$",
    ("intersect", "m_x"): "M: $x$-coordinate",
    ("intersect", "m_y"): "M: $y$-coordinate",
    ("substitute", "d_y"): "$f(0) =$",
    ("line_through", "t"): r"Substitute M into $y = x + t$: $\;t =$",
    ("solve_zero", "c_x"): "Solve $f(x) = 0$: $x =$",
    ("sign_region", "solution_set"): "The interval, e.g. $[-2; 3)$:",
    ("minimise_distance", "u"): r"A is $u$ units right of and above M: $\;u =$",
    ("point_on_branch", "a_x"): "A: $x$-coordinate",
    ("point_on_branch", "a_y"): "A: $y$-coordinate",
    ("identify_transformation", "transformation"): "$f$ to $h$ is a",
    ("image", "a_prime"): "$A'$ as $(x; y)$",
    ("distance", "aa_prime"): "$AA' =$",
}

_TRANSFORMATIONS = {
    "reflect_in_y_axis": "reflection in the y-axis",
    "reflect_in_x_axis": "reflection in the x-axis",
    "reflect_in_y_equals_x": "reflection in the line y = x",
    "translate_horizontally": "horizontal shift",
}

FORMS: dict[str, EntryForm] = {
    "hyperbola_properties": EntryForm(
        model=hp.model,
        ops=hp.OPS,
        labels=_HYPERBOLA_LABELS,
        choices={"transformation": _TRANSFORMATIONS},
    ),
}


# ── reading what was typed ────────────────────────────────────────────────────

_NUM = r"-?\s*\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?"
_NUMBER = re.compile(rf"\s*({_NUM})\s*")
_POINT = re.compile(rf"\s*\(\s*({_NUM})\s*;\s*({_NUM})\s*\)\s*")
_INTERVAL = re.compile(rf"\s*([\[(])\s*({_NUM})\s*;\s*({_NUM})\s*([\])])\s*")


def _number(text: str) -> sympy.Rational:
    text = re.sub(r"\s+", "", text).replace(",", ".")
    num, _, den = text.partition("/")
    value = sympy.Rational(num)  # exact: "2.5" is 5/2, never a float
    if den:
        if int(den) == 0:
            raise EntryParseError(f"{text!r} divides by zero")
        value /= int(den)
    return value


def parse_entry(text: str, like: Any, choices: dict[str, str] | None = None) -> Any:
    """``text`` read as a value of the same shape as ``like`` (the model's value
    for that box): a number, a point, an interval, or a choice's key."""
    if choices is not None:
        if text not in choices:
            raise EntryParseError(f"{text!r} is not one of the choices")
        return text
    if isinstance(like, sympy.Interval):
        m = _INTERVAL.fullmatch(text)
        if not m:
            raise EntryParseError(f"{text!r} is not an interval like [-2; 3)")
        lo, hi = _number(m[2]), _number(m[3])
        return sympy.Interval(lo, hi, left_open=m[1] == "(", right_open=m[4] == ")")
    if isinstance(like, tuple):
        m = _POINT.fullmatch(text)
        if not m:
            raise EntryParseError(f"{text!r} is not a point like (3; -2)")
        return (_number(m[1]), _number(m[2]))
    if not _NUMBER.fullmatch(text):
        raise EntryParseError(f"{text!r} is not a number like -7, 5/3 or 2.5")
    return _number(text)


# ── the page ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Box:
    """One input on the page: the move result it asks for, what was typed, and how
    it fared."""

    name: str
    label: str
    typed: str
    verdict: Verdict | None  # None until something is checked
    problem: str = ""  # why what was typed could not be read


def boxes(
    form: EntryForm, model: ProblemModel, typed: dict[str, str] | None
) -> dict[str, list[Box]]:
    """The page's inputs, grouped by ask. With ``typed`` (name → text), each box
    is read and checked; a box left empty is missing, one that can't be read is
    reported and counted as missing."""
    expected = model.results()
    submitted: dict[str, Any] = {}
    problems: dict[str, str] = {}
    for name, text in (typed or {}).items():
        if name not in expected or not text.strip():
            continue
        try:
            submitted[name] = parse_entry(
                text.strip(), expected[name], form.choices.get(name)
            )
        except EntryParseError as e:
            problems[name] = str(e)
    verdicts = {v.name: v for v in check(model, form.ops, submitted)} if typed else {}
    out: dict[str, list[Box]] = {}
    for ask in model.asks:
        out[ask.key] = [
            Box(
                name,
                form.labels[(move.op, name)],
                (typed or {}).get(name, ""),
                verdicts.get(name),
                problems.get(name, ""),
            )
            for move in ask.moves
            for name in move.results
        ]
    return out


_ENTRY_CSS = """
.entry .part { margin: 6mm 0; }
.entry .box { display: flex; gap: 3mm; align-items: center; margin: 2mm 0 2mm 6mm; }
.entry .box label { min-width: 70mm; }
.entry input, .entry select { font: inherit; padding: 1mm 2mm; }
.entry input, .entry select { width: 60mm; flex: none; }
.entry .v { font-size: 0.9em; }
.entry .correct { color: #047857; }
.entry .follow_through { color: #1d4ed8; }
.entry .wrong { color: #b91c1c; }
.entry .missing { color: #6b7280; }
.entry .why { color: #b91c1c; font-size: 0.85em; }
.entry button { font: inherit; padding: 1.5mm 5mm; margin-top: 4mm; }
.entry .tally { margin-top: 4mm; }
"""

_VERDICT_WORDS = {
    "correct": "✓ correct",
    "follow_through": "✓ follows from your earlier answer",
    "wrong": "✗ not yet",
    "missing": "· not answered",
}


def _box_html(box: Box, choices: dict[str, str] | None) -> str:
    name = html.escape(box.name)
    if choices is not None:
        opts = ['<option value="">choose…</option>'] + [
            f'<option value="{html.escape(k)}"'
            f"{' selected' if k == box.typed else ''}>{html.escape(w)}</option>"
            for k, w in choices.items()
        ]
        field = f'<select id="{name}" name="{name}">{"".join(opts)}</select>'
    else:
        field = (
            f'<input id="{name}" name="{name}" value="{html.escape(box.typed)}" '
            'autocomplete="off">'
        )
    status = ""
    if box.verdict is not None:
        s = box.verdict.status
        status = f'<span class="v {s}">{_VERDICT_WORDS[s]}</span>'
    why = f'<span class="why">{html.escape(box.problem)}</span>' if box.problem else ""
    return (
        f'<div class="box"><label for="{name}">{box.label}</label>'
        f"{field}{status}{why}</div>"
    )


def render_entry_html(problem_id: str, seed: int, typed: dict[str, str] | None) -> str:
    """The entry page for one seed of ``problem_id``: the stem as the paper prints
    it, then each part's question and a box per move result; with ``typed``, each
    box carries its verdict."""
    if problem_id not in FORMS:
        raise NoEntryForm(problem_id)
    form = FORMS[problem_id]
    params = variant(problem_id, seed).params
    card: ProblemCard = PROBLEMS[problem_id].template(params, detail="full")
    model = form.model(params)
    by_ask = boxes(form, model, typed)
    parts = {sp.part: sp for sp in card.subparts or []}
    sections = []
    for ask in model.asks:
        sp = parts[ask.key]
        rows = "".join(_box_html(b, form.choices.get(b.name)) for b in by_ask[ask.key])
        sections.append(
            f'<div class="part"><p><b>{sp.suffix}</b> {sp.instruction}</p>{rows}</div>'
        )
    tally = ""
    if typed:
        verdicts = [b.verdict for bs in by_ask.values() for b in bs if b.verdict]
        good = sum(v.status in ("correct", "follow_through") for v in verdicts)
        tally = f'<p class="tally">{good} of {len(verdicts)} steps right.</p>'
    body = (
        '<div class="doc entry">'
        f"<h1>Step by step</h1><p>Seed {seed}. {card.instruction}</p>"
        f"<p>$${card.display_math}$$</p>{card.graph_svg or ''}"
        f'<form method="post">{"".join(sections)}'
        f'<button type="submit">Check</button>{tally}</form></div>'
    )
    return _html_document("Step by step", body, extra_css=_ENTRY_CSS)
