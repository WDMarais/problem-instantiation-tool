"""
Calculus — ``cubic_double_root``: a cubic drawn with a turning point on the x-axis
(NSC P1 cubic question).

h(x) = a(x − r)²(x − s), drawn with A(s; 0), C(r; 0) — a turning point, so a
double root — and B, the y-intercept. The parts:

- **coefficients**: h(x) = ax³ + px² + qx + r (that r is a coefficient, not the
  root below); p, q and r from the roots;
- **ob**: the length OB, |h(0)|;
- **inflection**: h″(x) = 0 gives the point of inflection, both coordinates;
- **tangent**: a tangent makes an angle θ with the x-axis, tan θ = m, at a point
  on the far side of C from the other turning point. h′(x) = m has two roots,
  symmetric about the point of inflection; the side picks one, and the tangent
  through it follows.

h′(x) = a(x − r)(3x − r − 2s): the other turning point is at (r + 2s)/3 and the
point of inflection at (2r + s)/3, both whole when r and s are a multiple of 3
apart, so every coordinate the parts ask is a whole number. Neither root is 0
(B would sit on A or C). The tangent's point is 1 to 3 from C, away from the
other turning point; when B lies that way too and the point is strictly between
B and C, the card says "between B and C", as the source does, else "to the left
(right) of C".
"""

from __future__ import annotations

import random

import sympy

from content.steps import cubic
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

A_CHOICES = (-2, -1, 1, 2)
ROOTS = range(-6, 7)
LIMIT = 60  # |h| at the other turning point and at B: a graph that prints legibly


def h_of(a: int, r: int, s: int) -> sympy.Expr:
    return sympy.expand(a * (_x - r) ** 2 * (_x - s))


def admissible(a: int, r: int, s: int) -> bool:
    if 0 in (a, r, s) or r == s or (r - s) % 3:
        return False
    t2 = (r + 2 * s) // 3
    h = h_of(a, r, s)
    return max(abs(h.subs(_x, t2)), abs(h.subs(_x, 0))) <= LIMIT


STEMS = tuple(
    (a, r, s) for a in A_CHOICES for r in ROOTS for s in ROOTS if admissible(a, r, s)
)


def side_words(r: int, xt: int) -> str:
    """Where the tangent touches, as the card says it: between B and C when the
    y-intercept is on that side and the point strictly between, else left or
    right of C."""
    if min(0, r) < xt < max(0, r):
        return "between B and C"
    return "to the left of C" if xt < r else "to the right of C"


def _gen(rng: random.Random) -> dict:
    a, r, s = rng.choice(STEMS)
    h = h_of(a, r, s)
    hp = sympy.diff(h, _x)
    xi = (2 * r + s) // 3
    away = 1 if r > xi else -1  # from C, away from the other turning point
    xt = r + away * rng.randint(1, 3)
    m = int(hp.subs(_x, xt))
    yt = int(h.subs(_x, xt))
    poly = sympy.Poly(h, _x)
    _, p, q, t = (int(c) for c in poly.all_coeffs())
    return {
        "a": a,
        "c_x": r,
        "a_x": s,
        "p": p,
        "q": q,
        "r": t,
        "ob": abs(t),
        "t2": (r + 2 * s) // 3,
        "inflection_x": xi,
        "inflection_y": int(h.subs(_x, xi)),
        "m": m,
        "tangent_x": xt,
        "other_x": 2 * xi - xt,  # h′ is symmetric about the point of inflection
        "tangent_y": yt,
        "side": side_words(r, xt),
        "tangent_rhs": m * _x + (yt - m * xt),
    }


def _step(kind: str, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part}


cubic_double_root = Problem(
    id="cubic_double_root",
    type_id="cubic_double_root",
    name="Cubic with a turning point on the x-axis: coefficients, OB, inflection, "
    "a tangent of given inclination",
    artifact_type="practice",
    problem_spec=_gen,
    # Eight answer-value marks; the paper layer adds the hand-marked lines (h′ and
    # h″, the gradient from tan θ, equating h′ to it).
    verifier_spec=[
        _step("numeric_equality", "p", "coefficients"),
        _step("numeric_equality", "q", "coefficients"),
        _step("numeric_equality", "r", "coefficients"),
        _step("numeric_equality", "ob", "ob"),
        _step("numeric_equality", "inflection_x", "inflection"),
        _step("numeric_equality", "inflection_y", "inflection"),
        _step("numeric_equality", "tangent_x", "tangent"),
        _step("symbolic_equality", "tangent_rhs", "tangent"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="8",  # the whole cubic question
        marks=13,
    ),
)


OPS = cubic.OPS


def model(p: dict) -> ProblemModel:
    """h written from its roots and expanded; OB from h(0); h″ = 0 for the point of
    inflection; h′ = m, the side the card names, the line through that point."""
    h = p["a"] * (_x - p["c_x"]) ** 2 * (_x - p["a_x"])
    h_expanded = sympy.expand(h)
    h1 = sympy.diff(h_expanded, _x)
    write = Move(
        "write_double_root", {"a": "a", "double": "c_x", "single": "a_x"}, {"h": h}
    )
    expand = Move("expand", {"f": "h"}, {"h_expanded": h_expanded})
    differentiate = Move("derivative", {"f": "h_expanded"}, {"h1": h1})
    return ProblemModel(
        problem_id=cubic_double_root.id,
        givens={
            "a": p["a"],
            "c_x": p["c_x"],
            "a_x": p["a_x"],
            "m": p["m"],
            "side": p["side"],
        },
        asks=(
            Ask(
                "coefficients",
                (
                    write,
                    expand,
                    Move("coefficient", {"f": "h_expanded", "power": 2}, {"p": p["p"]}),
                    Move("coefficient", {"f": "h_expanded", "power": 1}, {"q": p["q"]}),
                    Move("coefficient", {"f": "h_expanded", "power": 0}, {"r": p["r"]}),
                ),
                answers=("p", "q", "r"),
            ),
            Ask(
                "ob",
                (
                    write,
                    Move("evaluate", {"f": "h", "at": 0}, {"b_y": p["r"]}),
                    Move("absolute", {"value": "b_y"}, {"ob": p["ob"]}),
                ),
                answers=("ob",),
            ),
            Ask(
                "inflection",
                (
                    write,
                    expand,
                    differentiate,
                    Move("derivative", {"f": "h1"}, {"h2": sympy.diff(h1, _x)}),
                    Move("only_zero", {"f": "h2"}, {"inflection_x": p["inflection_x"]}),
                    Move(
                        "evaluate",
                        {"f": "h", "at": "inflection_x"},
                        {"inflection_y": p["inflection_y"]},
                    ),
                ),
                answers=("inflection_x", "inflection_y"),
            ),
            Ask(
                "tangent",
                (
                    write,
                    expand,
                    differentiate,
                    Move(
                        "solve_equal",
                        {"f": "h1", "value": "m"},
                        {"roots": frozenset((p["tangent_x"], p["other_x"]))},
                    ),
                    Move(
                        "root_on_side",
                        {"roots": "roots", "at": "c_x", "side": "side"},
                        {"tangent_x": p["tangent_x"]},
                    ),
                    Move(
                        "evaluate",
                        {"f": "h", "at": "tangent_x"},
                        {"tangent_y": p["tangent_y"]},
                    ),
                    Move(
                        "line_through",
                        {"m": "m", "x0": "tangent_x", "y0": "tangent_y"},
                        {"tangent_rhs": p["tangent_rhs"]},
                    ),
                ),
                answers=("tangent_x", "tangent_rhs"),
            ),
        ),
    )
