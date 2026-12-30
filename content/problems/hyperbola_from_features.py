"""
Functions & Graphs — ``hyperbola_from_features`` (a shared-stem compound).

``hyperbola_properties`` runs forwards: it prints f and asks what can be read off
it. The papers also run the other way (2024 Nov P1 Q5): f(x) = a/(x + p) + q with
a, p and q unknown, and three facts to find them from —

    p  from the excluded value of the domain       x ≠ k       → p = −k
    q  from an axis of symmetry through M(−p; q)    y = x + t   → q = t − p
                                                    y = −x + s  → q = s + p
    a  from the y-intercept                         f(0) = y₀   → a = p(y₀ − q)

and then, with f known, the values of x where f has the sign opposite to q.

That last ask is the q-sign mirror (docs/hyperbola-q-sign-enhancement.md): far
from the asymptote f ≈ q, so f takes the opposite sign only on the bounded piece
between the x-intercept C and the asymptote x = −p. Asking f ≤ 0 when q > 0 and
f ≥ 0 when q < 0 always lands on that piece — closed at C, open at −p — and a's
sign only decides which side of the asymptote it is on.

Both signs of a and q are drawn. p divides a so the given y-intercept is an
integer. Half the draws have q | a (an integer x-intercept); the other half a
fractional one, as the source's −½ is (agreed 2026-09-26). |q| ≤ 4 keeps that
denominator at most 4.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_P = (-4, -3, -2, -1, 1, 2, 3, 4)
_Q = (-4, -3, -2, -1, 1, 2, 3, 4)
_MAX_A = 12


def _gen(rng: random.Random) -> dict:
    want_integer = rng.random() < 0.5
    while True:
        p = rng.choice(_P)
        q = rng.choice(_Q)
        a = p * rng.choice([k for k in range(-_MAX_A, _MAX_A + 1) if k != 0])
        if abs(a) > _MAX_A:
            continue
        cx = -p - sympy.Rational(a, q)  # f(x) = 0
        if cx == 0:  # C and the y-intercept would be one point
            continue
        if (cx.q == 1) != want_integer:
            continue
        break
    y0 = a // p + q  # p | a, so f(0) is whole
    line = rng.choice(("rising", "falling"))
    line_const = p + q if line == "rising" else q - p  # y = x + t  /  y = −x + s
    ask = "le" if q > 0 else "ge"
    mx = -p
    if cx < mx:
        solution_set = sympy.Interval(cx, mx, left_open=False, right_open=True)
    else:
        solution_set = sympy.Interval(mx, cx, left_open=True, right_open=False)
    return {
        "a": a,
        "p": p,
        "q": q,
        "excluded_x": mx,
        "line": line,  # rising: y = x + t · falling: y = −x + s
        "line_const": line_const,
        "y_intercept": y0,
        "ask": ask,  # le: f(x) ≤ 0 · ge: f(x) ≥ 0
        "c_x": cx,
        "solution_set": solution_set,
        "variant": f"hff:{a}:{p}:{q}:{line}",
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. Unlike ``hyperbola_properties``, f is
    not given: the givens are its features, and f is a move's result (``write_f``)
    that the sign region's moves then read. Ops: ``content.steps.hyperbola``."""
    a, p, q, mx = params["a"], params["p"], params["q"], params["excluded_x"]
    gradient = 1 if params["line"] == "rising" else -1
    return ProblemModel(
        problem_id="hyperbola_from_features",
        givens={
            "excluded_x": mx,
            "axis": (gradient, params["line_const"]),  # y = ±x + c
            "y_intercept": (0, params["y_intercept"]),
        },
        asks=(
            Ask(
                "p",
                (Move("p_from_excluded_x", {"excluded": "excluded_x"}, {"p": p}),),
                answers=("p",),
            ),
            Ask(
                "q",
                (Move("centre_on_axis", {"p": "p", "axis": "axis"}, {"q": q}),),
                answers=("q",),
            ),
            Ask(
                "a",
                (
                    Move(
                        "a_from_point",
                        {"p": "p", "q": "q", "point": "y_intercept"},
                        {"a": a},
                    ),
                ),
                answers=("a",),
            ),
            Ask(
                "sign",
                (
                    Move(
                        "write_f",
                        {"a": "a", "p": "p", "q": "q"},
                        {"f": {"a": a, "m": mx, "q": q}},
                    ),
                    Move("solve_zero", {"f": "f"}, {"c_x": params["c_x"]}),
                    Move(
                        "sign_region",
                        {
                            "intercept": "c_x",
                            "asymptote": "excluded_x",
                            "relation": "rel",
                        },
                        {"solution_set": params["solution_set"]},
                    ),
                ),
                answers=("solution_set",),
                givens={"rel": params["ask"]},  # le: f(x) ≤ 0 · ge: f(x) ≥ 0
            ),
        ),
    )


hyperbola_from_features = Problem(
    id="hyperbola_from_features",
    type_id="hyperbola_properties",
    name="Find a hyperbola's a, p, q from its features, then where f has a sign",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "p",
            "pad": "number",
            "part": "p",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "q",
            "pad": "number",
            "part": "q",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "a",
            "pad": "number",
            "part": "a",
        },
        {
            "kind": "set_solution",
            "marks_possible": 2,
            "param_key": "solution_set",
            "pad": "interval",
            "letters": "x",
            "part": "sign",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P1",
        question="5",
        marks=10,
    ),
)
