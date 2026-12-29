"""
The page for the adults' algebra check, "Could you still pass Matric Algebra?"
(``placement.estimate``): a start, one question at a time, and the result with a link
to share.

Nothing is stored. The form carries the seed and how each question went so far, and a
typed answer is posted, marked and dropped: it is never put in an address, which the
server's log would keep. The result is the reply to the last question. Its link holds
only which kinds were right or wrong (``share_code``), and shows the result to whoever
opens it without the parts written for the person who took the test.

An answer that can't be read asks the same question again. Only a readable wrong
answer, or "I don't know", is a miss. Typed text goes through
``worksheets.grading.read_value``, which never evaluates it.

What a result may say is on the board (placement-test.md, "Per topic"): it is about
one topic, so never "you'd pass"; the headline says about how much of the marks, not
only that 30% is reached; a student always gets something to practise; a parent is told
that solving isn't explaining.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import sympy

from placement.estimate import (
    BORDERLINE,
    EASY,
    HALF,
    KINDS,
    LIKELY,
    MOST,
    NOT_ASKED,
    NOT_YET,
    RIGHT,
    WRONG,
    Answer,
    Estimate,
    EstimateError,
    Item,
    estimate,
    item,
    next_kind,
)
from problem_instantiation_tool.exceptions import ProblemEngineError
from worksheets.generate import _memo_step_html, _tex_html
from worksheets.grading import UnreadableValueError, ValueOverLimitError, read_value
from worksheets.paper import _html_document
from worksheets.variants import variant

PATH = "/check/algebra"
TITLE = "Could you still pass Matric Algebra?"


class CheckRequestError(ProblemEngineError):
    """A posted form or a result link that this page didn't make."""


class AnswerUnreadError(ValueError):
    """What was typed can't be read as an answer. The message is for the reader."""


# ── the boxes ────────────────────────────────────────────────────────────────────

_LESS = {"lt": "<", "le": "≤"}
_MORE = {"gt": ">", "ge": "≥"}


def _number(typed: Mapping[str, str], key: str) -> sympy.Expr | None:
    """The number in a box, or None when it is blank."""
    text = typed.get(key, "").strip()
    if not text:
        return None
    try:
        value = read_value(text)
    except (UnreadableValueError, ValueOverLimitError):
        value = None
    if value is None or not value.is_number or not value.is_finite:
        raise AnswerUnreadError(
            f'We couldn\'t read "{text}" as a number. Type one number in each box, '
            "like -3, 2,5 or 1/2."
        )
    return value


def _some(*values: Any) -> bool:
    return any(v is not None and v != "" for v in values)


def _read_values(it: Item, typed: Mapping[str, str]) -> dict[str, Any]:
    got = [v for k in ("a", "b") if (v := _number(typed, k)) is not None]
    if not got:
        raise AnswerUnreadError("Type your answer first.")
    (name,) = it.names
    if isinstance(it.expected()[name], frozenset):
        return {name: frozenset(got)}
    # A family with one root holds it bare. The boxes still say two, so a second
    # different root is a wrong answer: sent as the set, it equals no number.
    return {name: got[0] if len(set(got)) == 1 else frozenset(got)}


def _read_two(it: Item, typed: Mapping[str, str]) -> dict[str, Any]:
    got = [_number(typed, k) for k in ("a", "b")]
    if None in got:
        raise AnswerUnreadError("This one has two answers: fill in both boxes.")
    if all(v.is_extended_real for v in got):
        got.sort(key=lambda v: v.evalf())
    return dict(zip(it.names, got))


def _read_pairs(it: Item, typed: Mapping[str, str]) -> dict[str, Any]:
    points = []
    for n in ("1", "2"):
        x, y = _number(typed, f"x{n}"), _number(typed, f"y{n}")
        if (x is None) != (y is None):
            raise AnswerUnreadError("Each x needs its y: one of them is still empty.")
        if x is not None:
            points.append((x, y))
    if not points:
        raise AnswerUnreadError("Type your answer first.")
    return {it.names[0]: frozenset(points)}


def _ray(typed: Mapping[str, str], side: str) -> sympy.Set | None:
    sign, end = typed.get(f"{side}_sign", ""), _number(typed, f"{side}_end")
    if not _some(sign, end):
        return None
    if sign not in {**_LESS, **_MORE} or end is None:
        raise AnswerUnreadError("Choose a sign and type a number, for each part.")
    if not end.is_extended_real:
        raise AnswerUnreadError("An end of an inequality has to be a real number.")
    is_open = sign in ("lt", "gt")
    if sign in _LESS:
        return sympy.Interval(-sympy.oo, end, right_open=is_open)
    return sympy.Interval(end, sympy.oo, left_open=is_open)


def _read_inequality(it: Item, typed: Mapping[str, str]) -> dict[str, Any]:
    lo, hi = _number(typed, "lo"), _number(typed, "hi")
    lo_sign, hi_sign = typed.get("lo_sign", ""), typed.get("hi_sign", "")
    rays = [r for side in ("p", "q") if (r := _ray(typed, side)) is not None]
    if _some(lo, hi, lo_sign, hi_sign):
        if rays:
            raise AnswerUnreadError("Use only one of the two lines.")
        if None in (lo, hi) or lo_sign not in _LESS or hi_sign not in _LESS:
            raise AnswerUnreadError("Fill in both numbers and choose both signs.")
        if not (lo.is_extended_real and hi.is_extended_real):
            raise AnswerUnreadError("An end of an inequality has to be a real number.")
        solution = sympy.Interval(
            lo, hi, left_open=lo_sign == "lt", right_open=hi_sign == "lt"
        )
    elif rays:
        solution = sympy.Union(*rays)
    else:
        raise AnswerUnreadError("Type your answer first.")
    return {it.names[0]: solution}


def _box(typed: Mapping[str, str], key: str, label: str) -> str:
    # "$" would be read as maths by the KaTeX pass, attributes included
    value = html.escape(typed.get(key, ""), quote=True).replace("$", "&#36;")
    return (
        f'<input name="{key}" value="{value}" aria-label="{label}" maxlength="40" '
        'autocomplete="off" autocapitalize="off" spellcheck="false">'
    )


def _signs(
    typed: Mapping[str, str], key: str, label: str, signs: Mapping[str, str]
) -> str:
    options = "".join(
        f'<option value="{k}"{" selected" if typed.get(key) == k else ""}>{s}</option>'
        for k, s in {"": "?", **signs}.items()
    )
    return f'<select name="{key}" aria-label="{label}">{options}</select>'


def _draw_two(typed: Mapping[str, str], note: str) -> str:
    return (
        f'<div class="line">$x =$ {_box(typed, "a", "first answer")} or '
        f"$x =$ {_box(typed, 'b', 'second answer')}</div>"
        f'<p class="hint">{note}</p>'
    )


def _draw_values(typed: Mapping[str, str]) -> str:
    return _draw_two(typed, "Only one answer? Leave the other box empty.")


def _draw_rounded(typed: Mapping[str, str]) -> str:
    return _draw_two(typed, "In either order, to two decimal places.")


def _draw_pairs(typed: Mapping[str, str]) -> str:
    return (
        "".join(
            f'<div class="line">$x =$ {_box(typed, f"x{n}", f"x, solution {n}")} and '
            f"$y =$ {_box(typed, f'y{n}', f'y, solution {n}')}</div>"
            + ('<div class="or">or</div>' if n == "1" else "")
            for n in ("1", "2")
        )
        + '<p class="hint">Only one solution? Leave the other line empty.</p>'
    )


def _draw_inequality(typed: Mapping[str, str]) -> str:
    both = {**_LESS, **_MORE}
    return (
        '<p class="hint">Use the line that fits your answer.</p>'
        f'<div class="line">{_box(typed, "lo", "smaller end")} '
        f"{_signs(typed, 'lo_sign', 'first sign', _LESS)} $x$ "
        f"{_signs(typed, 'hi_sign', 'second sign', _LESS)} "
        f"{_box(typed, 'hi', 'larger end')}</div>"
        f'<div class="line">$x$ {_signs(typed, "p_sign", "sign, first part", both)} '
        f"{_box(typed, 'p_end', 'number, first part')} or $x$ "
        f"{_signs(typed, 'q_sign', 'sign, second part', both)} "
        f"{_box(typed, 'q_end', 'number, second part')}</div>"
    )


@dataclass(frozen=True)
class Boxes:
    """How a kind's answer is typed: the form's ``draw``, and ``read`` for the values
    ``Item.passed`` takes. Neither gives away how many answers a draw has."""

    draw: Callable[[Mapping[str, str]], str]
    read: Callable[[Item, Mapping[str, str]], dict[str, Any]]


_VALUES = Boxes(_draw_values, _read_values)
BOXES: dict[str, Boxes] = {
    "read_off": _VALUES,
    "factorise": _VALUES,
    "formula": Boxes(_draw_rounded, _read_two),
    "inequality": Boxes(_draw_inequality, _read_inequality),
    "exponential": _VALUES,
    "surd": _VALUES,
    "simultaneous": Boxes(_draw_pairs, _read_pairs),
}

# A served paper's question of each kind: more of the same, with a memo.
PRACTICE: dict[str, tuple[str, str]] = {
    "read_off": ("2024_nov_p1", "1.1.1"),
    "factorise": ("2025_mj_p1", "1.1.1"),
    "formula": ("2024_nov_p1", "1.1.2"),
    "inequality": ("2024_nov_p1", "1.1.3"),
    "exponential": ("2024_nov_p1", "1.1.4"),
    "surd": ("2024_nov_p1", "1.1.5"),
    "simultaneous": ("2025_mj_p1", "1.2"),
}


# ── the result's link ────────────────────────────────────────────────────────────

_VERSION = "1"  # of the kinds and their order: a link is something people keep
_CODE = re.compile(r"1-([01]{3,7})")


def share_code(answers: Sequence[Answer]) -> str:
    """A finished check as its link's code: a 1 or 0 per question, in order."""
    return f"{_VERSION}-{_bits(answers)}"


def _bits(answers: Sequence[Answer]) -> str:
    return "".join("1" if a.passed else "0" for a in answers)


def _answers(bits: str) -> list[Answer]:
    return [Answer(k, b == "1") for k, b in zip(KINDS, bits)]


def _finished(code: str) -> Estimate:
    m = _CODE.fullmatch(code)
    if m is None:
        raise CheckRequestError(f"not a result link: {code[:20]!r}")
    try:
        return estimate(_answers(m[1]))
    except EstimateError as e:
        raise CheckRequestError(str(e)) from e


# ── the pages ────────────────────────────────────────────────────────────────────

_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'
_SANS = "system-ui, -apple-system, 'Segoe UI', sans-serif"
_DARK = "--good: #4ade80; --bad: #f87171;"

_CSS = f"""
:root {{ --good: #176317; --bad: #9b1c1c; }}
@media screen and (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{ {_DARK} }}
}}
@media screen {{ :root[data-theme="dark"] {{ {_DARK} }} }}
.check {{ max-width: 40em; font-family: {_SANS}; line-height: 1.5; }}
.check h1 {{ font-size: 1.6em; line-height: 1.2; margin: .2em 0 .6em; }}
.check h2 {{ font-size: 1.15em; margin: 1.6em 0 .4em; }}
.check p, .check ul {{ margin: .7em 0; }}
.check ul {{ padding-left: 1.3em; }}
.check a {{ color: inherit; }}
.check .step, .check .hint, .check .small {{ color: var(--muted); font-size: .92em; }}
.check .question {{ font-size: 1.1em; margin: 1em 0; }}
.check .katex-display {{ overflow-x: auto; overflow-y: hidden; }}
.check .line {{ display: flex; flex-wrap: wrap; align-items: center; gap: .5em;
  margin: .7em 0; }}
.check input, .check select, .check button, .check .button {{ font: inherit;
  min-height: 44px; box-sizing: border-box; border-radius: 6px;
  border: 1px solid var(--rule-strong); background: var(--sheet); color: var(--ink); }}
.check input {{ width: 5.5em; padding: 0 .5em; }}
.check select {{ padding: 0 .3em; }}
.check .actions {{ display: flex; flex-wrap: wrap; gap: .7em; margin: 1.4em 0; }}
.check button, .check .button {{ padding: .5em 1.2em; cursor: pointer;
  text-decoration: none; display: inline-flex; align-items: center; }}
.check .main {{ background: var(--ink); color: var(--ink-on);
  border-color: var(--ink); }}
.check .problem {{ border-left: 4px solid var(--bad); padding: .3em .8em; }}
.check .last {{ border: 1px solid var(--rule); border-radius: 6px;
  background: var(--tint); padding: .3em .9em; }}
.check .last p {{ margin: .4em 0; }}
.check .good {{ color: var(--good); font-weight: 700; }}
.check .bad {{ color: var(--bad); font-weight: 700; }}
.check .answer {{ border-left: 4px solid var(--ink); background: var(--tint);
  padding: .6em 1em; font-size: 1.15em; }}
.check .kinds {{ list-style: none; padding: 0; }}
.check .kinds > li {{ border-top: 1px solid var(--rule-soft); padding: .6em 0; }}
.check summary {{ cursor: pointer; padding: .3em 0; color: var(--muted);
  font-size: .92em; }}
.check .share input {{ width: 100%; }}
@media (pointer: coarse) {{ .check summary {{ min-height: 44px;
  box-sizing: border-box; padding: .7em 0; }} }}
@media (max-width: 600px) {{
  .check.doc {{ margin: 0; padding: 1em 1em 2em; box-shadow: none; }}
}}
"""


class PageHasNoHeadError(ValueError):
    """The rendered document has no ``<head>`` to put the viewport tag in."""


def document(
    body: str, script: str = "", *, title: str = TITLE, extra_css: str = ""
) -> str:
    """A check's page around *body* (this one, and placement/sequences_page.py)."""
    page = _html_document(
        title,
        f'<div class="doc check">{body}</div>',
        script=script,
        extra_css=_CSS + extra_css,
    )
    if "<head>\n" not in page:
        raise PageHasNoHeadError("the check page has no <head> for the viewport tag")
    return page.replace("<head>\n", f"<head>\n{_VIEWPORT}\n", 1)


def render_start(seed: int) -> str:
    """The first page: what the test is, and the one thing we ask."""
    return document(
        f"<h1>{TITLE}</h1>"
        "<p>Three questions of the kind that open Paper 1. If those go well, four "
        "harder ones. Then you see roughly where you stand, and what you've kept or "
        "lost.</p>"
        "<p>You'll need paper and a calculator. All seven could take 20 to 30 "
        "minutes; it's shorter if the first three don't go well.</p>"
        "<h2>Are you writing matric this year?</h2>"
        "<p>This only changes what we say at the end.</p>"
        f'<form method="post" action="{PATH}">'
        f'<input type="hidden" name="seed" value="{seed}">'
        '<div class="actions">'
        '<button class="main" name="writing" value="no">No, start</button>'
        '<button class="main" name="writing" value="yes">Yes, start</button>'
        "</div></form>"
        '<p class="small">Your answers are sent to us to be marked, and not kept. '
        'No name, no sign-up. <a href="/help#privacy">What we keep</a></p>'
    )


def _working(it: Item) -> str:
    v = variant(it.problem_id, it.seed)
    memo = "".join(f"<p>{_memo_step_html(s)}</p>" for s in v.memo_steps)
    return (
        "<details><summary>The question and its working</summary>"
        f"<p>{v.instruction}</p><p>$${_tex_html(v.display_math)}$$</p>{memo}</details>"
    )


def _verdict(passed: bool) -> str:
    return (
        '<span class="good">✓ Right</span>'
        if passed
        else '<span class="bad">✗ Not right</span>'
    )


def _question_page(
    seed: int,
    writing: str,
    answers: Sequence[Answer],
    kind: str,
    typed: Mapping[str, str],
    problem: str = "",
) -> str:
    n = len(answers) + 1
    out = []
    if answers and not problem:
        last = answers[-1]
        out.append(
            f'<div class="last"><p>Question {n - 1}: {_verdict(last.passed)}</p>'
            f"{_working(item(last.kind, seed))}</div>"
        )
    if n == len(EASY) + 1 and not problem:
        out.append("<p><b>That went well. Four harder ones now.</b></p>")
    it = item(kind, seed)
    v = variant(it.problem_id, it.seed)
    total = len(EASY) if n <= len(EASY) else len(KINDS)
    out.append(
        f'<p class="step">Question {n} of {total}</p>'
        f'<div class="question"><p>{v.instruction}</p>'
        f"<p>$${_tex_html(v.display_math)}$$</p></div>"
    )
    if problem:
        said = html.escape(problem).replace("$", "&#36;")
        out.append(f'<p class="problem" role="alert">{said}</p>')
    out.append(
        f'<form method="post" action="{PATH}">'
        f'<input type="hidden" name="seed" value="{seed}">'
        f'<input type="hidden" name="writing" value="{writing}">'
        f'<input type="hidden" name="so_far" value="{_bits(answers)}">'
        # Enter in a box presses the form's first button
        f"{BOXES[kind].draw(typed)}"
        '<div class="actions">'
        '<button class="main" name="do" value="answer">Check my answer</button>'
        '<button name="do" value="skip">I don\'t know</button>'
        "</div></form>"
    )
    return document("".join(out))


_HEADLINE = {
    MOST: "You'd probably get most of the marks for algebra.",
    HALF: "You'd probably get more than half the marks for algebra.",
    LIKELY: "You'd probably get between 30% and half the marks for algebra.",
    BORDERLINE: "You'd be close to 30% for algebra. It could go either way.",
    NOT_YET: "Right now, you'd probably get less than 30% for algebra.",
}
_SHARED_HEADLINE = {
    MOST: "Probably most of the marks for algebra.",
    HALF: "Probably more than half the marks for algebra.",
    LIKELY: "Probably between 30% and half the marks for algebra.",
    BORDERLINE: "Close to 30% for algebra. It could go either way.",
    NOT_YET: "Probably less than 30% for algebra, for now.",
}
_PASS_MARK = "30% is the lowest pass mark. "
_SCOPE = (
    "<q>Algebra</q> here is Question 1 of Paper 1: about 25 of its 150 "
    "marks, and there is a Paper 2 as well. So this says nothing yet about the rest of "
    "matric maths. It's a rough estimate from a few questions."
)
_STEP_MARKS = (
    "<p>We only marked final answers. In the exam, correct working earns marks even "
    "when the answer is wrong, so a question marked wrong here might not have cost "
    "all its marks.</p>"
)


def _about(result: Estimate) -> str:
    near_a_pass = result.band not in (MOST, HALF)
    return (
        f"<p>{_PASS_MARK if near_a_pass else ''}{_SCOPE}</p>"
        f"{_STEP_MARKS if WRONG in result.kinds.values() else ''}"
    )


_MARK = {
    RIGHT: '<span class="good" aria-label="right">✓</span>',
    WRONG: '<span class="bad" aria-label="not right">✗</span>',
    NOT_ASKED: '<span aria-label="not asked">-</span>',
}


def _kinds_list(result: Estimate, seed: int | None) -> str:
    rows = []
    for kind, how in result.kinds.items():
        title = KINDS[kind].title
        shown = f"{_MARK[how]} {title[0].upper()}{title[1:]}"
        if how == NOT_ASKED:
            shown += ' <span class="small">(not asked)</span>'
        elif seed is not None:
            shown += _working(item(kind, seed))
        rows.append(f"<li>{shown}</li>")
    return f'<ul class="kinds">{"".join(rows)}</ul>'


def _practice(kinds: Sequence[str], seed: int) -> str:
    rows = []
    for kind in kinds:
        pid, part = PRACTICE[kind]
        # not the paper of the test's own seed: that is just another number here
        href = f"/paper/{pid}?seed={seed}&amp;parts={part}"
        rows.append(f'<li><a href="{href}">{KINDS[kind].title}</a></li>')
    return f"<ul>{''.join(rows)}</ul>"


_STUDENT = {
    MOST: "Algebra looks solid. It's one topic, so spend your time on the others, and "
    "come back to this one before the exam.",
    HALF: "That's a good base, not a reason to stop: the kinds you missed are marks "
    "you can still get.",
    LIKELY: "That's a pass in this topic, but not by much, so it's no reason to stop.",
    BORDERLINE: "You have the basics. One more kind of question would make a pass in "
    "this topic much safer.",
    NOT_YET: "These are the marks to get first: the same few kinds of question open "
    "the paper every year.",
}


def _for_a_student(result: Estimate, seed: int) -> str:
    todo = [k for k, how in result.kinds.items() if how != RIGHT]
    if todo:
        # the first few: the kinds are in order of difficulty, so the easiest marks
        what = (
            "<p>Practise these next, from the top. Each link is an exam question with "
            f"new numbers, and its memo:</p>{_practice(todo[:3], seed)}"
        )
    else:
        what = (
            "<p>You got every kind right. Next, try "
            f'<a href="/paper/2024_nov_p1?seed={seed}">a whole Paper 1</a>, to see '
            "how the other 125 marks go.</p>"
        )
    return f"<h2>You're writing this year</h2><p>{_STUDENT[result.band]}</p>{what}"


def _for_an_adult(result: Estimate, seed: int) -> str:
    rusty = [k for k, how in result.kinds.items() if how != RIGHT]
    brush_up = (
        "<p>To brush up, each of these is an exam question with new numbers, and its "
        f"memo:</p>{_practice(rusty[:3], seed)}"
        if rusty
        else ""
    )
    if RIGHT not in result.kinds.values():
        return f"<h2>Want it back?</h2>{brush_up}"
    return (
        "<h2>Thinking of helping someone with it?</h2>"
        "<p>The ticks above show which kinds you can still do yourself. Explaining "
        "one, or spotting where someone else went wrong, is a different skill, and "
        f"this didn't test it.</p>{brush_up}"
    )


def _share(answers: Sequence[Answer], base: str) -> str:
    link = f"{base}{PATH}/result?r={share_code(answers)}"
    said = quote(f"{TITLE} Here's how I did: {link}", safe="")
    return (
        '<h2>Share your result</h2><div class="share">'
        f'<input readonly id="share-link" value="{html.escape(link, quote=True)}" '
        'aria-label="link to your result">'
        '<div class="actions">'
        '<button type="button" id="share-copy" hidden>Copy link</button>'
        f'<a class="button" href="https://wa.me/?text={said}" rel="noopener" '
        'target="_blank">Send on WhatsApp</a></div>'
        '<p class="small">The link shows the result and which kinds you got right and '
        "wrong. It has no name in it, and not what you typed. It's also how to come "
        "back to this result: we don't keep it.</p></div>"
    )


def _result_page(
    seed: int, writing: str, answers: Sequence[Answer], base: str, script: str
) -> str:
    result = estimate(answers)
    stopped = (
        '<p class="small">We stop after the first three when two or more of them go '
        "wrong, so the rest weren't asked.</p>"
        if NOT_ASKED in result.kinds.values()
        else ""
    )
    who = _for_a_student if writing == "yes" else _for_an_adult
    return document(
        f"<h1>{TITLE}</h1>"
        f'<p class="answer"><b>{_HEADLINE[result.band]}</b></p>{_about(result)}'
        f"<h2>How each kind went</h2>{_kinds_list(result, seed)}{stopped}"
        f"{who(result, seed)}{_share(answers, base)}"
        f'<p><a href="{PATH}">Take it again with new numbers</a></p>',
        script=script,
    )


def render_shared(code: str) -> str:
    """The page a result's link opens, for anyone."""
    result = _finished(code)
    return document(
        f"<h1>{TITLE}</h1><p>Someone took this test and shared how it went:</p>"
        f'<p class="answer"><b>{_SHARED_HEADLINE[result.band]}</b></p>{_about(result)}'
        f"{_kinds_list(result, None)}"
        '<div class="actions">'
        f'<a class="button main" href="{PATH}">Could you? Try it</a></div>'
    )


_FIELDS = re.compile(r"[a-z]{1,2}[12]?(_sign|_end)?")


def render_step(form: Mapping[str, str], *, base: str, script: str = "") -> str:
    """The page after a posted ``form``: the next question, the same one again when
    its answer can't be read, or the result. ``base`` is the site's address, for the
    result's link, and ``script`` the copy button's ``<script>`` element."""
    seed_text, writing = form.get("seed", ""), form.get("writing", "")
    if not re.fullmatch(r"[1-9][0-9]{0,3}", seed_text) or writing not in ("yes", "no"):
        raise CheckRequestError("the form has no seed, or not whether you're writing")
    seed, so_far = int(seed_text), form.get("so_far", "")
    if not re.fullmatch(r"[01]{0,6}", so_far):
        raise CheckRequestError(f"not the answers so far: {so_far[:20]!r}")
    answers = _answers(so_far)
    try:
        kind = next_kind(answers)
    except EstimateError as e:
        raise CheckRequestError(str(e)) from e
    if kind is None:
        raise CheckRequestError("this test is already finished")
    do = form.get("do", "")
    if do == "" and not answers:  # from the start page
        return _question_page(seed, writing, answers, kind, {})
    if do == "skip":
        passed = False
    elif do == "answer":
        typed = {k: v for k, v in form.items() if _FIELDS.fullmatch(k)}
        it = item(kind, seed)
        try:
            passed = it.passed(BOXES[kind].read(it, typed))
        except AnswerUnreadError as e:
            return _question_page(seed, writing, answers, kind, typed, str(e))
    else:
        raise CheckRequestError(f"not a button on this page: {do[:20]!r}")
    answers = [*answers, Answer(kind, passed)]
    kind = next_kind(answers)
    if kind is None:
        return _result_page(seed, writing, answers, base, script)
    return _question_page(seed, writing, answers, kind, {})
