"""
A line and a reciprocal equation, solved simultaneously —
``reciprocal_simultaneous`` (2023 Nov P1 1.2, 5 marks).

Printed: a line u + b·v = c, where u is x or y (the letter with coefficient 1),
and p/x + q/y = k. Asked: solve for x and y.

**The method is the model.** Isolate u from the line; substitute it into the
reciprocal equation; multiply through by xy to clear the fractions; multiply out
the brackets; bring it to one side, a quadratic in v; factorise it for v's values;
put each back into the line for its partner. The pairs are the answer.

**The draw.** b is ±1 to ±3; c is −9 to 9; p and q are ±1 or ±2 and k is ±1 to
±4, with no common factor across p, q and k. Which letter has coefficient 1 is
drawn evenly (the source isolates x). Rejected, as ill-posed for this question: a
quadratic without real roots, one with irrational roots (they would not
factorise; surds are another kind of number), and a solution where x or y is 0
(the reciprocal equation is undefined there). Kept within what a paper prints:
roots with denominators up to 4 (this family's halves and quarters, agreed
2026-09-25) and coordinates within ±8. A line that touches the curve (equal
roots, one solution) is well-posed and kept at its natural rate; the memo says
so. The source: x + 2y = 2 and 1/x − 1/y = −1, so 2y² − 5y + 2 = 0, y = ½ or 2,
x = 1 or −2.

Engine-graded: the x-values (1) and the y-values (1), the memo's two answer
marks. They are graded apart from the method: when b is ±1 either letter can be
isolated, and the quadratic is then in the other one. Isolating, substituting, the
standard form and pairing each x with its y are hand-marked.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from fractions import Fraction

import sympy

from content.steps import simultaneous
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = simultaneous.OPS

B_VALUES = (-3, -2, -1, 1, 2, 3)
C_VALUES = range(-9, 10)
PQ_VALUES = (-2, -1, 1, 2)
K_VALUES = (-4, -3, -2, -1, 1, 2, 3, 4)
ISOLATE = ("x", "y")
MAX_DENOM = 4
MAX_COORD = 8


class NotSolvableError(ValueError):
    """A drawn system that the question cannot ask (see the module docstring)."""


def _asks(r) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name (``None`` while
    they are being worked out)."""
    return (
        Ask(
            "solve",
            (
                Move(
                    "isolated",
                    {"b": "b", "c": "c", "isolate": "isolate"},
                    {"sub": r["sub"]},
                ),
                Move(
                    "substituted",
                    {"p": "p", "q": "q", "sub": "sub", "isolate": "isolate"},
                    {"in_one_letter": r["in_one_letter"]},
                ),
                Move(
                    "cleared",
                    {
                        "in_one_letter": "in_one_letter",
                        "k": "k",
                        "sub": "sub",
                        "isolate": "isolate",
                    },
                    {
                        "cleared_left": r["cleared_left"],
                        "cleared_right": r["cleared_right"],
                    },
                ),
                Move(
                    "expanded",
                    {
                        "left": "cleared_left",
                        "right": "cleared_right",
                        "isolate": "isolate",
                    },
                    {
                        "left_terms": r["left_terms"],
                        "right_terms": r["right_terms"],
                    },
                ),
                Move(
                    "one_side",
                    {
                        "left_terms": "left_terms",
                        "right_terms": "right_terms",
                        "isolate": "isolate",
                    },
                    {"quadratic": r["quadratic"]},
                ),
                Move(
                    "roots",
                    {"quadratic": "quadratic", "isolate": "isolate"},
                    {"values": r["values"]},
                ),
                Move(
                    "pairs",
                    {"values": "values", "sub": "sub", "isolate": "isolate"},
                    {"solution_pairs": r["solution_pairs"]},
                ),
                Move(
                    "coordinates",
                    {"solution_pairs": "solution_pairs"},
                    {"x_values": r["x_values"], "y_values": r["y_values"]},
                ),
            ),
            answers=("x_values", "y_values"),
        ),
    )


_GIVENS = ("b", "c", "p", "q", "k", "isolate")
# the results the card reads, kept in the params; the model works out the rest
_STORED = ("sub", "quadratic", "values", "solution_pairs", "x_values", "y_values")


def _worked(drawn: dict) -> dict:
    """Every move's result, from the givens."""
    givens = {key: drawn[key] for key in _GIVENS}
    blank = _asks(defaultdict(lambda: None))
    return replay(ProblemModel("reciprocal_simultaneous", givens, blank), OPS)


def model(params: dict) -> ProblemModel:
    """The drawn system as a problem model."""
    return ProblemModel(
        problem_id="reciprocal_simultaneous",
        givens={key: params[key] for key in _GIVENS},
        asks=_asks(_worked(params)),
    )


def _solve(drawn: dict) -> dict:
    try:
        worked = _worked(drawn)
        out = {name: worked[name] for name in _STORED}
    except simultaneous.NotRationalRootsError as e:
        raise NotSolvableError(str(e)) from e
    for x, y in out["solution_pairs"]:
        if x == 0 or y == 0:
            raise NotSolvableError(f"({x}; {y}) makes a denominator 0")
        if max(x.q, y.q) > MAX_DENOM or max(abs(x), abs(y)) > MAX_COORD:
            raise NotSolvableError(f"({x}; {y}) is past what a paper prints")
    return out


def _quick_reject(d: dict) -> bool:
    """A cheap screen before the exact solve: the quadratic's coefficients in
    whole numbers, then a perfect-square discriminant and roots in range. With
    u = c − b·v, p·y + q·x − k·x·y becomes k·b·v² + (P − Q·b − k·c)·v + Q·c, where
    (P, Q) is (p, q) when x is isolated and (q, p) when y is."""
    b, c, k = d["b"], d["c"], d["k"]
    big_p, big_q = (d["p"], d["q"]) if d["isolate"] == "x" else (d["q"], d["p"])
    a2, a1, a0 = k * b, big_p - big_q * b - k * c, big_q * c
    disc = a1 * a1 - 4 * a2 * a0
    if disc < 0 or math.isqrt(disc) ** 2 != disc:
        return True
    for sign in (1, -1):
        v = Fraction(-a1 + sign * math.isqrt(disc), 2 * a2)
        u = c - b * v
        if v == 0 or u == 0 or max(v.denominator, u.denominator) > MAX_DENOM:
            return True
        if max(abs(u), abs(v)) > MAX_COORD:
            return True
    return False


def _gen(rng: random.Random) -> dict:
    while True:
        drawn = {
            "b": rng.choice(B_VALUES),
            "c": rng.choice(C_VALUES),
            "p": rng.choice(PQ_VALUES),
            "q": rng.choice(PQ_VALUES),
            "k": rng.choice(K_VALUES),
            "isolate": rng.choice(ISOLATE),
        }
        if math.gcd(drawn["p"], drawn["q"], drawn["k"]) != 1:
            continue  # the reciprocal equation would print a common factor
        if _quick_reject(drawn):
            continue
        try:
            return {**drawn, **_solve(drawn)}
        except NotSolvableError:
            continue


def source_params() -> dict:
    """The source's system (2023 Nov P1 1.2), through the same solve."""
    drawn = {"b": 2, "c": 2, "p": 1, "q": -1, "k": -1, "isolate": "x"}
    return {**drawn, **_solve(drawn)}


def _check_source() -> None:
    got = source_params()["solution_pairs"]
    want = {(1, sympy.Rational(1, 2)), (-2, 2)}
    assert got == frozenset(want), got


reciprocal_simultaneous = Problem(
    id="reciprocal_simultaneous",
    type_id="nonlinear_simultaneous",
    name="A line and a reciprocal equation, solved simultaneously",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "x_values",
            "part": "solve",
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "y_values",
            "part": "solve",
        },
    ],
    # the paper's 5 marks are 2 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="1.2"),
)
