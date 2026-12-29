"""
The page for the sequences check (``placement.sequences_check``): a start, one question
at a time, and what it found.

Nothing is stored here. The form carries the seed and how each line went; a typed answer
is posted, marked and dropped, and never put in an address, which the server's log would
keep. What a question showed goes back in the reply as data, and the page's script
(demo/static/sequences-check.js) keeps it in the reader's own browser, for their report.

An answer that can't be read asks the same question again. Typed text goes through
``worksheets.grading.read_value``, which never evaluates it.

What the result may say (board: placement-test.md): which moves were right, missed or
not settled, never a mark or a pass; and always something to do next.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

import sympy

from content.graph.sequences import SEQUENCES
from placement.page import AnswerUnreadError, CheckRequestError, document
from placement.sequences_check import (
    MISSED,
    QUESTIONS,
    RIGHT,
    UNSURE,
    Item,
    Line,
    Outcome,
    Said,
    SequencesCheckError,
    cannot,
    decode,
    encode,
    item,
    mark,
    next_question,
    result,
    skipped,
)
from worksheets.generate import _memo_step_html, _tex_html
from worksheets.grading import UnreadableValueError, ValueOverLimitError, read_value
from worksheets.variants import variant

PATH = "/check/sequences"
TITLE = "Sequences and series: what do you know?"
REPORT = "/me/report"

_N = sympy.Symbol("n")


# ── reading the lines ────────────────────────────────────────────────────────────


def _read(line: Line, text: str) -> sympy.Expr:
    try:
        value = read_value(text)
    except (UnreadableValueError, ValueOverLimitError):
        value = None
    if line.in_n:
        if value is not None and value.free_symbols <= {_N}:
            return value
        raise AnswerUnreadError(
            f'We couldn\'t read "{text}" as a formula in n. Type it like 3n - 5.'
        )
    if value is None or not value.is_number or not value.is_finite:
        raise AnswerUnreadError(
            f'We couldn\'t read "{text}" as a number. Type one number in each box, '
            "like -3, 2,5 or 1/2."
        )
    return value


def read_lines(it: Item, form: Mapping[str, str]) -> dict[str, Any]:
    """The typed lines by result name, blank ones left out."""
    typed = {ln.name: form.get(ln.name, "").strip() for ln in it.lines}
    got = {ln.name: _read(ln, typed[ln.name]) for ln in it.lines if typed[ln.name]}
    if not got:
        raise AnswerUnreadError(
            "Type the lines you can do. If you can't do any, press "
            "'I can't do any of this one'."
        )
    return got


# ── the pages ────────────────────────────────────────────────────────────────────

_CSS = """
.check .lines { display: grid; grid-template-columns: max-content 1fr;
  gap: .6em .7em; align-items: center; margin: 1em 0; }
.check .lines input.long { width: 9em; }
.check .moves { list-style: none; padding: 0; }
.check .moves li { border-top: 1px solid var(--rule-soft); padding: .45em 0; }
"""


def _document(body: str, script: str = "") -> str:
    return document(body, script, title=TITLE, extra_css=_CSS)


def render_start(seed: int) -> str:
    """The first page: what the check is, and what happens to it."""
    return _document(
        f"<h1>{TITLE}</h1>"
        f"<p>Up to {len(QUESTIONS)} short questions on arithmetic, geometric and "
        "quadratic patterns. We ask for the lines of your working, not only the "
        "answer, so you find out which step to work on.</p>"
        "<p>You'll need paper and a calculator. It should take about 20 minutes. You "
        "can stop after any question: what you've done so far is kept.</p>"
        "<p>Leave a line blank if you can't do it. We'd rather say "
        "<q>not sure yet</q> than guess.</p>"
        f'<form method="post" action="{PATH}">'
        f'<input type="hidden" name="seed" value="{seed}">'
        '<div class="actions"><button class="main" name="do" value="start">Start'
        "</button></div></form>"
        '<p class="small">Your answers are sent to us to be marked, and not kept. How '
        "each step went is kept in this browser only, for your report. No name, no "
        'sign-up. <a href="/help#privacy">What we keep</a></p>'
    )


def _box(line: Line, typed: Mapping[str, str]) -> str:
    # "$" would be read as maths by the KaTeX pass, attributes included
    value = html.escape(typed.get(line.name, ""), quote=True).replace("$", "&#36;")
    label = {"S_inf": "sum to infinity", "general_term": "T n"}.get(
        line.name, re.sub(r"\\text\{(.*)\}", r"\1", line.label)
    )
    size = "long" if line.in_n else "short"
    return (
        f'<span>${line.label} =$</span><span><input class="{size}" '
        f'name="{line.name}" value="{value}" aria-label="{label}" maxlength="40" '
        'autocomplete="off" autocapitalize="off" spellcheck="false"></span>'
    )


_ANSWER_NOTE = {
    "arith_term": "$T_n$ is the formula for any term; $n$ is which term it is.",
    "geo_term": "$n$ is which term it is.",
    "geo_infinity": "Leave a fraction as a fraction: 8/3, not 2,67.",
    "quadratic": "$T_n = an^2 + bn + c$. Type a, b and c.",
}

_MARK = {
    RIGHT: '<span class="good">✓ Right</span>',
    MISSED: '<span class="bad">✗ Not right</span>',
    UNSURE: "<span>? Not sure yet</span>",
}


def _working(it: Item, summary: str = "The question and its working") -> str:
    v = variant(it.problem_id, it.seed)
    memo = "".join(f"<p>{_memo_step_html(s)}</p>" for s in v.memo_steps)
    return (
        f"<details><summary>{summary}</summary>"
        f"<p>{v.instruction}</p><p>$${_tex_html(v.display_math)}$$</p>{memo}</details>"
    )


def _last(outcome: Outcome, seed: int) -> str:
    lines = "".join(
        f"<li>${line.label}$: {_MARK[said]}</li>"
        for line, said in zip(QUESTIONS[outcome.key].lines, outcome.lines)
    )
    return (
        f'<div class="last"><p>Your last answer:</p><ul>{lines}</ul>'
        f"{_working(item(outcome.key, seed))}</div>"
    )


def records(outcome: Outcome, seed: int) -> list[dict[str, str]]:
    """What the browser keeps of a question: one result a move that it settled, in the
    shape of demo/static/results.js but for the day, which is the browser's."""
    return [
        {
            "skill": f"node:{node}",
            "result": "passed" if said == RIGHT else "missed",
            "how": "checked",
            "from": f"check/sequences/{seed}/{outcome.key}",
        }
        for node, said in outcome.nodes().items()
        if said != UNSURE
    ]


def _kept(outcome: Outcome, seed: int) -> str:
    data = json.dumps(records(outcome, seed)).replace("<", "\\u003c")
    return f'<script type="application/json" id="check-results">{data}</script>'


def _question_page(
    seed: int,
    done: Sequence[Outcome],
    key: str,
    typed: Mapping[str, str],
    script: str,
    problem: str = "",
) -> str:
    it = item(key, seed)
    v = variant(it.problem_id, it.seed)
    out = []
    if done and not problem:
        out.append(_last(done[-1], seed) + _kept(done[-1], seed))
    out.append(
        f'<p class="step">Question {len(done) + 1}, of up to {len(QUESTIONS)}</p>'
        f'<div class="question"><p>{v.instruction}</p>'
        f"<p>$${_tex_html(v.display_math)}$$</p></div>"
    )
    if problem:
        said = html.escape(problem).replace("$", "&#36;")
        out.append(f'<p class="problem" role="alert">{said}</p>')
    note = _ANSWER_NOTE.get(key, "")
    out.append(
        f'<form method="post" action="{PATH}">'
        f'<input type="hidden" name="seed" value="{seed}">'
        f'<input type="hidden" name="so_far" value="{encode(done)}">'
        f'<div class="lines">{"".join(_box(ln, typed) for ln in it.lines)}</div>'
        + (f'<p class="hint">{note}</p>' if note else "")
        # Enter in a box presses the form's first button
        + '<div class="actions">'
        '<button class="main" name="do" value="answer">Check my lines</button>'
        '<button name="do" value="cannot">I can\'t do any of this one</button>'
        '<button name="do" value="skip">Skip this one</button>'
        '</div><p class="small">What you skip shows as <q>not sure yet</q>, even if '
        "you know how to do it.</p></form>"
    )
    return _document("".join(out), script)


def _move(node: str, said: Said) -> str:
    does = SEQUENCES.nodes[node].does
    shown = html.escape(does[0].upper() + does[1:])
    if said.credited:
        shown += (
            ' <span class="small">(not asked on its own: you got something right that '
            "needs it)</span>"
        )
    return f"<li>{shown}</li>"


def _moves(title: str, note: str, moves: Mapping[str, Said]) -> str:
    if not moves:
        return ""
    rows = "".join(_move(n, s) for n, s in moves.items())
    return f'<h2>{title}</h2><p>{note}</p><ul class="moves">{rows}</ul>'


def _next(missed: Sequence[str], unsure: Sequence[str]) -> str:
    # the first missed move that no other missed one sits under: where to start
    start = [n for n in missed if not SEQUENCES.below(n) & set(missed)]
    title = "What to do next"
    if start:
        title = "Start with this"
        does = SEQUENCES.nodes[start[0]].does
        what = (
            f"<p><b>{html.escape(does[0].upper() + does[1:])}</b>. Open the working of "
            "its question below, do it again on paper without looking, then take this "
            "check again: the numbers will be new.</p>"
        )
    elif unsure:
        what = (
            "<p>Nothing was missed, but some steps aren't settled. Take the check "
            "again with new numbers, and write down every line you can.</p>"
        )
    else:
        what = (
            "<p>You got every step we asked. Exam questions put several of these "
            'together, so try Question 2 and 3 of <a href="/">a whole Paper 1</a> '
            "next.</p>"
        )
    return (
        f"<h2>{title}</h2>{what}"
        f'<div class="actions"><a class="button main" href="{REPORT}">See my report</a>'
        f'<a class="button" href="{PATH}">Take it again with new numbers</a></div>'
    )


def _result_page(seed: int, done: Sequence[Outcome], script: str) -> str:
    said = result(done)

    def having(state: str) -> dict[str, Said]:
        return {n: s for n, s in said.items() if s.state == state}

    missed, unsure = having(MISSED), having(UNSURE)
    workings = "".join(
        f"<li>{_working(item(o.key, seed), f'Question {i} and its working')}</li>"
        for i, o in enumerate(done, 1)
    )
    return _document(
        f"<h1>{TITLE}</h1>"
        f"{_kept(done[-1], seed)}"
        + _next(list(missed), list(unsure))
        + _moves("Missed", "These are the steps to work on.", missed)
        + _moves(
            "Not sure yet",
            "Left blank, skipped, not asked, right once and wrong once, or lost behind "
            "an earlier line.",
            unsure,
        )
        + _moves("Right", "You did these.", having(RIGHT))
        + _last(done[-1], seed)
        + f'<h2>The questions</h2><ul class="moves">{workings}</ul>'
        + '<p class="small">This was one short check, so one slip can look like a gap. '
        "It says nothing about a whole exam paper, or about the parts of sequences it "
        "didn't ask, such as sigma notation.</p>",
        script,
    )


def render_step(form: Mapping[str, str], *, script: str = "") -> str:
    """The page after a posted ``form``: the next question, the same one again when a
    line can't be read, or the result. ``script`` is the ``<script>`` that keeps the
    results in the browser."""
    seed_text = form.get("seed", "")
    if not re.fullmatch(r"[1-9][0-9]{0,3}", seed_text):
        raise CheckRequestError("the form has no seed")
    seed = int(seed_text)
    try:
        done = decode(form.get("so_far", ""))
        key = next_question(done)
    except SequencesCheckError as e:
        raise CheckRequestError(str(e)) from e
    if key is None:
        raise CheckRequestError("this check is already finished")
    do = form.get("do", "")
    if do == "start" and not done:
        return _question_page(seed, done, key, {}, script)
    if do == "cannot":
        outcome = cannot(key)
    elif do == "skip":
        outcome = skipped(key)
    elif do == "answer":
        it = item(key, seed)
        try:
            outcome = mark(it, read_lines(it, form))
        except AnswerUnreadError as e:
            return _question_page(seed, done, key, form, script, str(e))
    else:
        raise CheckRequestError(f"not a button on this page: {do[:20]!r}")
    done = (*done, outcome)
    key = next_question(done)
    if key is None:
        return _result_page(seed, done, script)
    return _question_page(seed, done, key, {}, script)
