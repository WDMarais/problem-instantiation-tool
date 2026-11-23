"""
Trigonometry — ``ap_trig_general_solution`` (2025 Nov P2 6.2, 7 marks).

Three terms, a·sin²x, b·cos²x and c·sin x cos x (printed as (c/2)·sin 2x), are
the first three terms of an arithmetic sequence whose constant difference is not
zero; the general solution for x.

**The method.** Equal differences: 2·middle = first + last. sin 2x =
2 sin x cos x; everything to one side gives A sin²x + B sin x cos x + C cos²x =
0. Factorise (or divide by cos²x: cos x = 0 is never a root, since A ≠ 0) for
two values of tan x. One of them makes the three terms equal, so d = 0: it is
rejected. The other gives a reference angle, x in (0°; 180°) and then
x = x₀ + k·180°, k ∈ ℤ.

**The draw.** a and b are coprime squares (1, 4 or 9) and c = ±√(ab): then
the three terms are equal at tan x = b/c, so one root is always the d = 0 one, as
in the source (a = b = c = 1). The middle term is a·sin²x or b·cos²x; the mixed
term in the middle gives (√a·tan x − √b)² = 0, a double root that is the d = 0
one, so no solution: never drawn. The other two terms come in either order. The
kept root is then −2c/a (cos² in the middle) or −c/(2a) (sin² in the middle).

Engine-graded: the two values of tan x (1 mark, as a set) and x₀ (1 mark, to two
decimals). The setting up, the factorising and the general solution are
hand-marked.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (a, b): sin² and cos² coefficients, coprime squares
SQUARES = ((1, 1), (1, 4), (4, 1), (1, 9), (9, 1), (4, 9), (9, 4))
T = sympy.Symbol("t")  # tan x


class NoRejectedRootError(ValueError):
    """Neither root of the quadratic in tan x makes the terms equal, or both do."""


def _value(term, t):
    """A term (coefficients of sin²x, sin x cos x, cos²x) over cos²x at tan x = t."""
    s2, sc, c2 = term
    return s2 * t**2 + sc * t + c2


def _ap_quadratic(first, middle, last):
    """2·middle − first − last, over cos²x: A t² + B t + C."""
    return (sympy.expand(2 * _value(middle, T) - _value(first, T) - _value(last, T)),)


def _tan_roots(quadratic):
    roots = sympy.solve(quadratic, T)
    return (sorted(sympy.Rational(r) for r in roots),)


def _reject_equal(roots, first, middle):
    """The roots where the terms differ (kept) and where they are equal (d = 0)."""
    equal = [r for r in roots if _value(first, r) == _value(middle, r)]
    kept = [r for r in roots if r not in equal]
    if len(equal) != 1 or len(kept) != 1:
        raise NoRejectedRootError(f"roots {roots}: {len(equal)} give d = 0")
    return kept[0], equal[0]


def _base_angle(t):
    """x in (0°; 180°) with tan x = t, to two decimals."""
    ref = math.degrees(math.atan(abs(float(t))))
    return (round(180 - ref if t < 0 else ref, 2),)


OPS = {
    "ap_quadratic": lambda first, middle, last: _ap_quadratic(first, middle, last),
    "tan_roots": lambda quadratic: _tan_roots(quadratic),
    "reject_equal": _reject_equal,
    "both_tans": lambda kept, rejected: (sorted((kept, rejected)),),
    "base_angle": lambda t: _base_angle(t),
}


def terms(a: int, b: int, c: int) -> dict:
    """The three terms by name, as coefficients of sin²x, sin x cos x, cos²x."""
    return {"sin": (a, 0, 0), "cos": (0, 0, b), "mixed": (0, c, 0)}


def _givens(p: dict) -> dict:
    named = terms(p["a"], p["b"], p["c"])
    return {k: named[p[k + "_name"]] for k in ("first", "middle", "last")}


def _asks(r) -> tuple[Ask, ...]:
    return (
        Ask(
            "solve",
            (
                Move(
                    "ap_quadratic",
                    {"first": "first", "middle": "middle", "last": "last"},
                    {"quadratic": r["quadratic"]},
                ),
                Move("tan_roots", {"quadratic": "quadratic"}, {"roots": r["roots"]}),
                Move(
                    "reject_equal",
                    {"roots": "roots", "first": "first", "middle": "middle"},
                    {"tan_kept": r["tan_kept"], "tan_rejected": r["tan_rejected"]},
                ),
                Move(
                    "both_tans",
                    {"kept": "tan_kept", "rejected": "tan_rejected"},
                    {"answer_tans": r["answer_tans"]},
                ),
                Move("base_angle", {"t": "tan_kept"}, {"answer_x": r["answer_x"]}),
            ),
            answers=("answer_tans", "answer_x"),
        ),
    )


def model(params: dict) -> ProblemModel:
    """The three printed terms as a problem model: the sequence's condition to a
    quadratic in tan x, the d = 0 root rejected, the other's angle."""
    return ProblemModel(
        problem_id="ap_trig_general_solution",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    a, b = rng.choice(SQUARES)
    c = rng.choice((-1, 1)) * math.isqrt(a * b)
    middle = rng.choice(("sin", "cos"))
    ends = [n for n in ("sin", "cos", "mixed") if n != middle]
    rng.shuffle(ends)
    drawn = {
        "a": a,
        "b": b,
        "c": c,
        "first_name": ends[0],
        "middle_name": middle,
        "last_name": ends[1],
    }
    blank = ProblemModel(
        "ap_trig_general_solution",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),
    )
    return {**drawn, **replay(blank, OPS)}


ap_trig_general_solution = Problem(
    id="ap_trig_general_solution",
    type_id="trig_equation",
    name="Three trig terms in an arithmetic sequence: a quadratic in tan x, the "
    "d = 0 root rejected, the general solution",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "answer_tans",
            "part": "solve",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_x",
            "tolerance": 0.01,
            "part": "solve",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="6.2", marks=7),
)
