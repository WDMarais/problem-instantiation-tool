"""
Sequences & series — ``geo_series_in_t`` (2025 November P1 2.1, 8 marks).

Printed: an infinite geometric series whose first three terms are t + u₁, t + u₂,
t + u₃, and the value of t to show. Asked, in the source's order:

    t      show that t has the printed value                                  (3)
    term   T_n, written as a single power b^x                                  (3)
    s_inf  the sum to infinity                                                 (2)

**The method.** Equal ratios, (t + u₂)/(t + u₁) = (t + u₃)/(t + u₂), cross-multiply
and expand: the t² cancels, so t is one linear equation's root. Its coefficient
is 2u₂ − u₁ − u₃ = −a(1 − r)², never 0, so t is always unique. Then the terms, r,
T_n = a·r^(n − 1) with a written as a power of r's denominator, and S∞ = a/(1 − r).

**The draw (backward, from the series).** r = ±1/q with q from 2 to 5, and
a = q^j with q^j at most 128 and j ≥ 2, so the first three terms are whole and T_n
is a single power: (1/q)^(n − 1 − j). Those two are what the "b^x" ask needs; a
fraction r = p/q with p > 1 has no such form. n from 10 to 30, odd when r < 0:
otherwise T_n is negative, −(1/q)^m, and no b^x with b > 0 writes it. t from −10
to 10, 0 included (then the terms are printed bare). Nothing else is rejected.
The source: q = 2, r = −1/2, a = 8, t = −2, n = 25: T₂₅ = (1/2)²¹, S∞ = 16/3.

Engine-graded: r and T_n (2), S∞ (1). Hand-marked: the whole show-that (3), the
first terms (1) and the substitution into S∞ (1).
"""

from __future__ import annotations

import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
T = sympy.Symbol("t")

_A_MAX = 128


def _gen(rng: random.Random) -> dict:
    q = rng.randint(2, 5)
    j = rng.choice([j for j in range(2, 8) if q**j <= _A_MAX])
    sign = rng.choice((1, -1))
    a = q**j
    r = sympy.Rational(sign, q)
    t = rng.randint(-10, 10)
    n = rng.choice([n for n in range(10, 31) if sign > 0 or n % 2 == 1])
    terms = [a * r**i for i in range(3)]
    m = n - 1 - j
    return {
        "q": q,
        "j": j,
        "a": a,
        "t": t,
        "u": [int(v - t) for v in terms],
        "n": n,
        "m": m,
        "r": r,
        "term": sympy.Rational(1, q) ** m,
        "s_inf": a / (1 - r),
    }


def model(p: dict) -> ProblemModel:
    """The three terms in t. The t part is a show-that, so nothing in it is graded; the
    later parts read its value, which the question prints."""
    terms = tuple(T + u for u in p["u"])
    a, r = p["a"], p["r"]
    values = {"t_values": frozenset({p["t"]})}
    put = Move(
        "put_in",
        {"terms": "terms", "values": "t_values"},
        {"numbers": (a, int(a * r), int(a * r * r))},
    )
    ratio = Move("ratio_of", {"first": "first", "second": "second"}, {"r": r})
    ends = Move("first_two", {"terms": "numbers"}, {"first": a, "second": int(a * r)})
    return ProblemModel(
        problem_id="geo_series_in_t",
        givens={"terms": terms, "n": p["n"]},
        asks=(
            Ask(
                "t",
                (
                    Move("equal_ratios", {"terms": "terms"}, {"equation": T - p["t"]}),
                    Move("roots_in_x", {"equation": "equation"}, values),
                ),
                answers=(),
            ),
            Ask(
                "term",
                (
                    put,
                    ends,
                    ratio,
                    Move(
                        "geo_term",
                        {"a": "first", "r": "r", "k": "n"},
                        {"term": p["term"]},
                    ),
                ),
                answers=("r", "term"),
            ),
            Ask(
                "s_inf",
                (
                    put,
                    ends,
                    ratio,
                    Move("geo_inf", {"a": "first", "r": "r"}, {"s_inf": p["s_inf"]}),
                ),
                answers=("s_inf",),
            ),
        ),
    )


def _step(key: str, part: str, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        **extra,
    }


geo_series_in_t = Problem(
    id="geo_series_in_t",
    type_id="geo_series_in_t",
    name="An infinite geometric series in t: t, a term as a power, the sum to infinity",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("r", "term", pad="number", asks="$r$"),
        # up to 19 digits as a fraction: typed as a power. Exact, as the term is
        # often smaller than the 0,005 a decimal is allowed
        _step("term", "term", pad="expression", items=50, asks="the term")
        | {"require_exact_form": True},
        _step("s_inf", "s_inf", pad="number"),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="2.1", marks=8),
)
