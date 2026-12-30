"""
Functions & Graphs — ``line_and_inverse`` (2022 Nov P1 Q5, 13 marks).

A line g(x) = mx + c, printed, with its inverse g⁻¹ and y = x drawn. B is g's
y-intercept, C is g⁻¹'s x-intercept, and A is where g and g⁻¹ meet:

    y_intercept  B = (0; c)                                                    (1)
    inverse      x = my + c, so g⁻¹(x) = (x − c)/m                             (2)
    meet         A lies on y = x, so mx + c = x                                (3)
    length       AB, in surd form                                              (2)
    area         triangle ABC: BC, AB = AC since C is B's image in y = x, the
                 height from A to BC's midpoint, ½ · BC · height               (5)

**The draw.** m is 2, 3 or 4, or one over one of them, either sign (the source's 2).
Not 1, where g and g⁻¹ are parallel, nor −1, where they are the same line. A = (t; t)
with t whole and not 0, so c = t(1 − m) is not 0 either, and c is kept whole. A, B and
C stay within 12 of the origin, so that the figure holds all three.

Engine-graded: B's y, g⁻¹, A's two coordinates, AB and the area (1 each). The rest of
the working is hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import inverse, lines
from content.steps.inverse import X
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = {**lines.OPS, **inverse.OPS}
_ID = "line_and_inverse"
FURTHEST = 12  # the figure holds A, B, C and the origin

_SIZES = (2, 3, 4, *(sympy.Rational(1, n) for n in (2, 3, 4)))
GRADIENTS = tuple(sign * size for size in _SIZES for sign in (1, -1))


def meeting_points(m) -> list[int]:
    """The whole t for which g, of gradient m through (t; t), has a whole y-intercept
    and fits the figure."""
    return [
        t
        for t in range(-FURTHEST, FURTHEST + 1)
        if t and (c := t * (1 - sympy.sympify(m))).is_Integer and abs(c) <= FURTHEST
    ]


def _gen(rng: random.Random) -> dict:
    m = rng.choice(GRADIENTS)
    return drawn(m, rng.choice(meeting_points(m)))


def drawn(m, t: int) -> dict:
    """The params for the line of gradient m that meets its inverse at (t; t). Only g
    is kept, and the answers are worked out from it by the model's moves."""
    m = sympy.sympify(m)
    p = {"m": m, "c": t * (1 - m)}
    return {**p, **replay(_built(p, defaultdict(lambda: None)), OPS)}


def _built(p: dict, r) -> ProblemModel:
    def move(op: str, *names: str, **inputs) -> Move:
        return Move(op, inputs, {n: r[n] for n in names})

    asks = (
        Ask("y_intercept", (move("y_at", "b_y", m="m", c="c", x=0),), ("b_y",)),
        Ask(
            "inverse",
            (
                move("swap_xy", "swapped", f="g"),
                move("y_subject", "g_inv", swapped="swapped"),
            ),
            ("g_inv",),
        ),
        # g and g⁻¹ mirror each other in y = x, and meet on it
        Ask(
            "meet",
            (move("meet_coords", "a_x", "a_y", m1="m", c1="c", m2=1, c2=0),),
            ("a_x", "a_y"),
        ),
        Ask(
            "length",
            (
                move("point", "A", x="a_x", y="a_y"),
                move("point", "B", x=0, y="b_y"),
                move("length", "ab", p="A", q="B"),
            ),
            ("ab",),
        ),
        Ask(
            "area",
            (
                move("point", "C", x="b_y", y=0),
                move("length", "bc", p="B", q="C"),
                move("midpoint", "mid", p="B", q="C"),
                move("length", "height", p="A", q="mid"),
                move("triangle_area", "area", base="bc", height="height"),
            ),
            ("area",),
        ),
    )
    givens = {"m": p["m"], "c": p["c"], "g": p["m"] * X + p["c"]}
    return ProblemModel(_ID, givens, asks)


def model(p: dict) -> ProblemModel:
    """The printed line, then the five asks, worked forwards from it."""
    return _built(p, p)


def source_params() -> dict:
    """The source's line (2022 Nov P1 Q5): g(x) = 2x + 6."""
    return drawn(2, -6)


def _step(key: str, part: str, asks: str, pad: str, **more) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        "asks": asks,
        "pad": pad,
        **more,
    }


line_and_inverse = Problem(
    id=_ID,
    type_id=_ID,
    name="A line, its inverse and the triangle they make",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("b_y", "y_intercept", "the $y$-coordinate of $B$", "number"),
        _step("g_inv", "inverse", "$y$", "expression", letters="x"),
        _step("a_x", "meet", "the $x$-coordinate of $A$", "number"),
        _step("a_y", "meet", "the $y$-coordinate of $A$", "number"),
        _step("ab", "length", "the length of $AB$", "expression", letters="x"),
        _step("area", "area", "the area", "number"),
    ],
    corpus_anchor=CorpusAnchor(paper="2022 Nov P1", question="5", marks=13),
)
