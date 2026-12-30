"""
Which answer pad a graded step takes: the keys a student gets, so that only valid
input can be entered.

A pad is a property of the problem *type*, never of a draw: what a student is offered
must not say what the answer is. So a step's ``kind`` picks its pad, and a kind that
covers more than one sort of answer (``symbolic_equality``: a number or an expression)
has to be told which, by the step's own ``pad`` entry in its ``verifier_spec``. A step
with neither has no pad yet, and says so with None.

Where one question takes several answers, a step's ``asks`` says which one goes in its
box ("the number of terms", "$d$"), in words that could be said of any draw.

An expression pad's letters do come from the draw, but from its question: every letter
the question prints, whether or not the answer has it. Where that is a compound's whole
stem (points A to D, f, g and h), a step names its own ``letters``: the type's, so the
same on every draw. An interval pad always names its one letter.

A line of maths takes so many items (``items_in``) and no more: ``MAX_ITEMS``, or the
step's own ``items`` where the type's right answers run past half of that. It is the
type's too, so it says nothing of the draw's answer.
"""

from __future__ import annotations

import re

from problem_instantiation_tool.exceptions import ProblemEngineError
from worksheets.cards import ProblemCard

NUMBER = "number"  # one number: digits, point, minus, fraction, mixed number
EXPRESSION = "expression"  # numbers and the question's letters, with brackets
RATIO = "ratio"  # two whole numbers with ":" between
CLOCK = "clock"  # hours and minutes of a 24-hour time
DIFFERENCE = "difference"  # hours, minutes, ahead or behind
NAMED = "named"  # a number for each of the question's letters
WORDS = "words"  # number words
POINT = "point"  # a point's two coordinates
INTERVAL = "interval"  # the values of one letter: x < 2 or x >= 5, x not 1, all real
SOLUTIONS = "solutions"  # one value or several, with "or" between
LOG = "log"  # an expression, with a log to any base
PADS = frozenset(
    {
        NUMBER,
        EXPRESSION,
        RATIO,
        CLOCK,
        DIFFERENCE,
        NAMED,
        WORDS,
        POINT,
        INTERVAL,
        SOLUTIONS,
        LOG,
    }
)

# the pads that are a free line of maths; the others are boxes of so many digits
LINES = frozenset({EXPRESSION, INTERVAL, SOLUTIONS, LOG})
MAX_ITEMS = 20  # twice what nearly every right answer takes

_PAD_OF_KIND = {
    "one_of": NUMBER,
    "common_factor": EXPRESSION,
    "ratio": RATIO,
    "clock_time": CLOCK,
    "time_difference": DIFFERENCE,
    "named_values": NAMED,
    "number_words": WORDS,
}


# the only kind a pad's text is read for; a pad not named here fits any kind that
# doesn't decide its own
_KIND_OF_PAD = {
    INTERVAL: "set_solution",
    SOLUTIONS: "set_equality",
    POINT: "symbolic_equality",
}


class PadSpecError(ProblemEngineError):
    """A step names a pad that doesn't exist, one its kind already decides or can't
    take, or letters or items that pad has no use for. A bug in the content."""


def pad_of(step: dict) -> str | None:
    """The pad for one ``verifier_spec`` step, or None where it has none yet."""
    kind = step.get("kind", "symbolic_equality")
    given = step.get("pad")
    if given is None:
        return _PAD_OF_KIND.get(kind)
    if given not in PADS:
        raise PadSpecError(f"no pad {given!r}; one of {sorted(PADS)}")
    if kind in _PAD_OF_KIND:
        raise PadSpecError(f"a {kind!r} step's pad is {_PAD_OF_KIND[kind]!r} already")
    if _KIND_OF_PAD.get(given, kind) != kind:
        raise PadSpecError(f"a {given!r} pad answers no {kind!r} step")
    return given


def letters_of(step: dict, card: ProblemCard) -> list[str]:
    """The letters a step's pad offers: its own, or the question's for an
    expression or a value per letter."""
    pad, given = pad_of(step), step.get("letters")
    if given is None:
        if pad == INTERVAL:
            raise PadSpecError("an interval pad names the letter its values are of")
        return printed_letters(card) if pad in (EXPRESSION, LOG, NAMED) else []
    if pad not in (EXPRESSION, LOG, INTERVAL, SOLUTIONS):
        raise PadSpecError(f"a {pad!r} pad has no letters")
    if not re.fullmatch("[A-Za-z]+", given) or (pad == INTERVAL and len(given) != 1):
        raise PadSpecError(f"letters {given!r} for a {pad!r} pad")
    return list(given)


# "sqrt", "log", "or" and "<=" are one item each. Brackets, times signs and spaces are
# none: the editor and the reader write them differently, and they make no answer long
_ITEM = re.compile(r"sqrt|log|or|[<>]=|[^\s()*_]")  # and ITEM in demo/static/pad.js


def items_in(text: str) -> int:
    """How many items an answer has, near enough one per key: ``-3x^2 + 18`` is 8."""
    return len(_ITEM.findall(text.replace("**", "^")))


def max_items(step: dict) -> int | None:
    """The most items a step's line of maths takes, or None for any other pad."""
    line, given = pad_of(step) in LINES, step.get("items")
    if given is None:
        return MAX_ITEMS if line else None
    if not line or given <= MAX_ITEMS:
        raise PadSpecError(f"items {given!r}: for a line of maths, over {MAX_ITEMS}")
    return given


_INLINE = re.compile(r"\$([^$]+)\$")
_NOT_LETTERS = re.compile(
    r"\\(?:begin|end)\{[^}]*\}(?:\{[^}]*\})?"  # \begin{array}{ll}
    r"|\\(?:text|mathrm|operatorname)\{[^}]*\}|\\[A-Za-z]+"
)


def printed_letters(card: ProblemCard) -> list[str]:
    """The letters in a question's maths, its parts' included, in the order it first
    prints them."""
    parts = card.subparts or []
    asked = [card.instruction, *(sp.instruction for sp in parts)]
    inline = [m for text in asked for m in _INLINE.findall(text)]
    maths = " ".join([*inline, card.display_math, *(sp.display_math for sp in parts)])
    found = re.findall(r"[A-Za-z]", _NOT_LETTERS.sub(" ", maths))
    # the equations' order, not the instruction's: "make r the subject" of d = 4r + 8
    in_equation = re.findall(r"[A-Za-z]", _NOT_LETTERS.sub(" ", card.display_math))
    return list(dict.fromkeys([*in_equation, *found]))


_TERM = re.compile(r"\$(T_\{\d+\})\$")


def asks_text(asks: str, instruction: str) -> str:
    """A step's ``asks`` as printed: ``$T_?$`` is the numbered term its question asks
    for (``$T_{18}$`` in "Calculate $T_{18}$"), which changes with the draw."""
    if "T_?" not in asks:
        return asks
    terms = set(_TERM.findall(instruction))
    if len(terms) != 1:
        raise PadSpecError(f"{instruction!r} asks for {len(terms)} numbered terms")
    return asks.replace("T_?", terms.pop())


def asked_letter(instruction: str) -> str | None:
    """The one letter an instruction asks for ("Solve for $x$", "Make $r$ the
    subject", "as $x = \\ldots$"), which the answer line starts with; None where it
    names no one letter."""
    asked = re.compile(r"([A-Za-z])(?: = \\ldots)?")
    named = {m[1] for t in _INLINE.findall(instruction) if (m := asked.fullmatch(t))}
    return named.pop() if len(named) == 1 else None
