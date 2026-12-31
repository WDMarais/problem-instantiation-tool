"""
Functions & Graphs — ``function_kind``: what kind of relation a graph shows, by tapping
(CAPS Grade 12, Term 1: functions, one-to-one and many-to-one, and whether the inverse
is a function; increasing or decreasing as 2023 May/June P1 4.1.1, the reason a graph is
a function as 2026 May/June P1 4.7).

A graph with no equation is drawn. Three taps, a mark each:

    kind      a one-to-one function, a many-to-one function, or not a function
    inverse   is its inverse a function?
    way       as x increases, is y increasing, decreasing or neither?

The method is the two line tests on the graph's arcs (``content.steps.relation``).

**The draw.** First what the graph is, each of the three as often, then a shape that is
that, then where it sits and which way up. A hyperbola rises or falls on each branch but
jumps between them, so its third question asks about each branch. A vertical line is
never drawn on the y-axis, nor a horizontal one on the x-axis: the figure could not show
them.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import relation
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = relation.OPS
_ID = "function_kind"

ONE_TO_ONE = "a one-to-one function"
MANY_TO_ONE = "a many-to-one function"
NOT_ONE = "not a function"
KINDS = (ONE_TO_ONE, MANY_TO_ONE, NOT_ONE)
INVERSES = ("a function", "not a function")
WAYS = ("increasing", "decreasing", "neither")

SHAPES = {
    ONE_TO_ONE: (
        "line",
        "half_parabola",
        "exponential",
        "logarithm",
        "hyperbola",
        "cubic_no_turn",
    ),
    MANY_TO_ONE: ("parabola", "cubic_turns", "horizontal"),
    NOT_ONE: ("sideways_parabola", "circle", "vertical"),
}
SHIFTS = (-2, -1, 0, 1, 2)
_oo = sympy.oo


def arcs_of(shape: str, h: int, k: int, up: int, right: int) -> tuple:
    """The arcs of a shape about (h; k). ``up`` = −1 turns it upside down (y about k)
    and ``right`` = −1 turns it round (x about h)."""
    whole, fall = sympy.Interval(-_oo, _oo), sympy.Rational(8, 3)
    left_of, right_of = sympy.Interval(-_oo, 0), sympy.Interval(0, _oo)
    circle = sympy.Interval(-3, 0), sympy.Interval(0, 3)
    # as drawn about the origin with up = right = 1: (x-values, y-values, way)
    base = {
        "line": [(whole, whole, "up")],
        "cubic_no_turn": [(whole, whole, "up")],
        "half_parabola": [(right_of, right_of, "up")],
        "exponential": [(whole, right_of, "up")],
        "logarithm": [(right_of, whole, "up")],
        "hyperbola": [(right_of, right_of, "down"), (left_of, left_of, "down")],
        "parabola": [(left_of, right_of, "down"), (right_of, right_of, "up")],
        "cubic_turns": [
            (sympy.Interval(-_oo, -2), sympy.Interval(-_oo, fall), "up"),
            (sympy.Interval(-2, 2), sympy.Interval(-fall, fall), "down"),
            (sympy.Interval(2, _oo), sympy.Interval(-fall, _oo), "up"),
        ],
        "horizontal": [(whole, sympy.FiniteSet(0), "flat")],
        "vertical": [(sympy.FiniteSet(0), whole, "upright")],
        "sideways_parabola": [(right_of, right_of, "up"), (right_of, left_of, "down")],
        "circle": [(x, y, "down" if x == y else "up") for x in circle for y in circle],
    }[shape]
    turned = {"up": "down", "down": "up"} if up * right < 0 else {}
    return tuple(
        {
            "x": _moved(xs, right, h),
            "y": _moved(ys, up, k),
            "way": turned.get(way, way),
        }
        for xs, ys, way in base
    )


def _moved(values: sympy.Set, sign: int, by: int) -> sympy.Set:
    """Every value times ±1, then shifted."""
    if isinstance(values, sympy.FiniteSet):
        return sympy.FiniteSet(*(sign * v + by for v in values))
    ends = sorted((sign * values.inf + by, sign * values.sup + by))
    return sympy.Interval(*ends)


def _gen(rng: random.Random) -> dict:
    shape = rng.choice(SHAPES[rng.choice(KINDS)])
    h = rng.choice([v for v in SHIFTS if v or shape != "vertical"])
    k = rng.choice([v for v in SHIFTS if v or shape != "horizontal"])
    return drawn(shape, h, k, rng.choice((1, -1)), rng.choice((1, -1)))


def drawn(shape: str, h: int, k: int, up: int, right: int) -> dict:
    """The params for one graph: what is drawn, and the three blanks with the answers
    the model works out from its arcs."""
    p = {"shape": shape, "h": h, "k": k, "up": up, "right": right}
    p["arcs"] = arcs_of(**p)
    r = replay(_built(p, defaultdict(lambda: None)), OPS)
    blanks = [
        {"options": list(options), "accepted": [r[key]]}
        for key, options in (("kind", KINDS), ("inverse", INVERSES), ("way", WAYS))
    ]
    return {**p, **r, "blanks": blanks}


def _built(p: dict, r) -> ProblemModel:
    def move(op: str, name: str, **inputs) -> Move:
        return Move(op, inputs, {name: r[name]})

    asks = (
        Ask(
            "kind",
            (
                move("vertical_line_test", "vertical", arcs="arcs"),
                move("horizontal_line_test", "horizontal", arcs="arcs"),
                move("kind_of", "kind", vertical="vertical", horizontal="horizontal"),
            ),
            ("kind",),
        ),
        Ask(
            "inverse",
            (move("inverse_kind", "inverse", horizontal="horizontal"),),
            ("inverse",),
        ),
        Ask("way", (move("direction", "way", arcs="arcs"),), ("way",)),
    )
    return ProblemModel(_ID, {"arcs": p["arcs"]}, asks)


def model(p: dict) -> ProblemModel:
    """The graph as its arcs, then the three questions about it."""
    return _built(p, p)


function_kind = Problem(
    id=_ID,
    type_id=_ID,
    name="Tell what kind of function a graph shows",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(paper="2023 May/June P1", question="4.1.1"),
)
