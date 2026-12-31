"""
Functions & Graphs — ``parabola_and_inverse``: half of y = ax² and its inverse, from the
graph (CAPS Grade 12, Term 1: the inverse of y = ax², its domain and its range).

Drawn: f(x) = ax² for x ≥ 0 or for x ≤ 0, through P.

    a             P put into y = ax²                                           (2)
    range         of f                                                         (1)
    inverse       x = ay², y² = x/a, and the root whose sign is f's x          (3)
    inv_domain    the range of f                                               (1)
    inv_range     the domain of f                                              (1)
    sketch        f⁻¹, the image of f in y = x, through P′                     (3)
    whole         why the inverse of the whole parabola is not a function      (2)

``parabola_inverse`` (2024 Nov P1 8.3) prints a, starts from first principles and has no
graph. Every move here is an op another family already uses.

**The draw.** P has whole coordinates, x from 1 to 4 on either side and y at most 16
from the axis, past which axes of one scale squeeze f onto the y-axis. a is ±1 to ±4 or
±1/2 to ±1/4. P may lie on y = x, where it is its own image: a coincidence the memo
names.

Engine-graded: a, f⁻¹, and the range and the domains (1 each). The reasons, the sketch
and the rest of the working are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import exponential, inverse, parabola
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = {
    **{
        name: parabola.OPS[name]
        for name in ("a_from_vertex_and_point", "write_vertex_form")
    },
    **{name: exponential.OPS[name] for name in ("image_of", "swap")},
    **{
        name: inverse.OPS[name]
        for name in ("swap_xy", "y_squared", "both_roots", "pick_branch")
    },
}
_ID = "parabola_and_inverse"
Y_LIMIT = 16

_SIZES = tuple(map(sympy.Rational, ("1/4", "1/3", "1/2", 1, 2, 3, 4)))
POINTS = tuple(
    (side * k, int(sign * size * k**2))
    for size in _SIZES
    for k in range(1, 5)
    if (size * k**2).is_Integer and size * k**2 <= Y_LIMIT
    for side in (1, -1)
    for sign in (1, -1)
)


def _gen(rng: random.Random) -> dict:
    return drawn(*rng.choice(POINTS))


def drawn(x: int, y: int) -> dict:
    """The params for the half of y = ax² through (x; y). Only what is printed is kept,
    and the answers are worked out from it by the model."""
    half = sympy.Interval(0, sympy.oo) if x > 0 else sympy.Interval(-sympy.oo, 0)
    p = {"P": (x, y), "domain": half}
    return {**p, **replay(_built(p, defaultdict(lambda: None)), OPS)}


def _built(p: dict, r) -> ProblemModel:
    def move(op: str, *names: str, **inputs) -> Move:
        return Move(op, inputs, {n: r[n] for n in names})

    asks = (
        Ask(
            "a",
            (
                move("a_from_vertex_and_point", "a", vertex="O", point="P"),
                move("write_vertex_form", "f", a="a", vertex="O"),
            ),
            ("a",),
        ),
        Ask("range", (move("image_of", "range", f="f", domain="domain"),), ("range",)),
        Ask(
            "inverse",
            (
                move("swap_xy", "swapped", f="f"),
                move("y_squared", "square", swapped="swapped"),
                move("both_roots", "roots", square="square"),
                move("pick_branch", "f_inv", roots="roots", branch="branch"),
            ),
            ("f_inv",),
            # f⁻¹ gives back f's x, so it has the sign f's x has
            {"branch": "ge" if p["P"][0] > 0 else "le"},
        ),
        Ask(
            "inv_domain",
            (move("image_of", "inv_domain", f="f", domain="domain"),),
            ("inv_domain",),
        ),
        Ask(
            "inv_range",
            (move("image_of", "inv_range", f="f_inv", domain="inv_domain"),),
            ("inv_range",),
        ),
        Ask("sketch", (move("swap", "image", point="P"),), ()),
        Ask("whole", (), ()),  # a reason, hand-marked
    )
    return ProblemModel(_ID, {"P": p["P"], "O": (0, 0), "domain": p["domain"]}, asks)


def model(p: dict) -> ProblemModel:
    """The printed point and half, then the seven asks, worked forwards from them."""
    return _built(p, p)


def _step(key: str, pad: str, **more) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": key,
        "pad": pad,
        **more,
    }


def _set(key: str, letter: str) -> dict:
    return _step(key, "interval", kind="set_solution", letters=letter)


parabola_and_inverse = Problem(
    id=_ID,
    type_id=_ID,
    name="Half a parabola and its inverse, from the graph",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("a", "number", asks="$a$"),
        _set("range", "y"),
        _step("f_inv", "expression", part="inverse", asks="$y$", letters="x"),
        _set("inv_domain", "x"),
        _set("inv_range", "y"),
    ],
)
