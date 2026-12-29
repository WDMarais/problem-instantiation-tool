"""
Sequences & series: ``geo_series_sigma`` (the shape of 2022 May/June P1 3.1): work out
a geometric series given in sigma notation.

Printed: Σ from k = low to high of c·baseᵏ⁻ˢ. Asked: its value.

**The method.** Put k = low and k = low + 1 into the summand for the first two terms,
so a and r; count the terms, n = high − low + 1; then Sₙ = a(rⁿ − 1)/(r − 1). Graded as
the source's memo ticks it: the first term (1), n (1), the sum (2).

**The draw.** The exponent is k − s with s = 0 or 1 (k alone, or the k − 1 of the
general term), and the lower limit is mostly 1, sometimes 0, 2, 3 or 4: a limit other
than 1 is where n is not simply the upper limit. s is never more than the lower limit,
so no exponent is negative.

- Growing: base ±2 or ±3, c from ±1 to ±5, 4 to 8 terms.
- Shrinking (the source's kind, first term 1 024 and nine terms): base 1/q with q
  from 2 to 4 and c = u·q^(…) as ``geometric_sequence._shrinking_term`` has it, so the
  last term is u, u/q or u/q² and the sum's denominator is at most q². 4 to 9 terms, c
  at most 2 048.

The value c = base, where the summand is a bare power written with a coefficient, is
kept. Nothing else is rejected.
"""

from __future__ import annotations

import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS
_ID = "geo_series_sigma"
_C_MAX = 2048


def _limits(rng: random.Random, terms: tuple[int, int]) -> tuple[int, int, int]:
    """(low, shift, n)."""
    low = rng.choice((1, 1, 1, 0, 2, 3, 4))
    return low, rng.randint(0, min(low, 1)), rng.randint(*terms)


def _gen(rng: random.Random) -> dict:
    if rng.random() < 0.5:
        base = sympy.Integer(rng.choice((-3, -2, 2, 3)))
        c = rng.choice([c for c in range(-5, 6) if c])
        low, shift, n = _limits(rng, (4, 8))
    else:
        while True:
            q = rng.choice((2, 3, 4))
            low, shift, n = _limits(rng, (4, 9))
            last_exponent = low - shift + n - 1
            t = rng.randint(0, 2)
            c = rng.randint(1, 6) * q ** (last_exponent - t)
            if c <= _C_MAX:
                break
        base = sympy.Rational(1, q)
    first = sequences.sigma_term(c, base, low - shift)
    return {
        "c": c,
        "base": base,
        "low": low,
        "high": low + n - 1,
        "shift": shift,
        "first": first,
        "n_terms": n,
        "answer": sequences.geo_sum(first, base, n),
    }


def model(p: dict) -> ProblemModel:
    """a and r from the summand at the first two values of k, the number of terms,
    then the sum."""
    e = p["low"] - p["shift"]  # the exponent at k = low
    return ProblemModel(
        problem_id=_ID,
        givens={
            "c": p["c"],
            "base": p["base"],
            "shift": p["shift"],
            "low": p["low"],
            "high": p["high"],
        },
        asks=(
            Ask(
                "sum",
                (
                    Move(
                        "sigma_term",
                        {"coefficient": "c", "base": "base", "p": e},
                        {"first": p["first"]},
                    ),
                    Move(
                        "sigma_term",
                        {"coefficient": "c", "base": "base", "p": e + 1},
                        {
                            "second": sequences.sigma_term(p["c"], p["base"], e + 1),
                        },
                    ),
                    Move(
                        "ratio_of",
                        {"first": "first", "second": "second"},
                        {"r": sequences._whole(p["base"])},
                    ),
                    Move(
                        "sigma_count",
                        {"low": "low", "high": "high"},
                        {"n_terms": p["n_terms"]},
                    ),
                    Move(
                        "geo_sum",
                        {"a": "first", "r": "r", "k": "n_terms"},
                        {"answer": p["answer"]},
                    ),
                ),
                answers=("first", "n_terms", "answer"),
            ),
        ),
    )


def _step(key: str, marks: int, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        # a decimal is right to 0,005, however large the sum: the default 0,1% band
        # would take 3 268 for 3 267
        "rel_tol": 1e-9,
        **extra,
    }


geo_series_sigma = Problem(
    id=_ID,
    type_id="geometric_series",
    name="Evaluate a geometric series given in sigma notation",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("first", 1, pad="number", asks="the first term"),
        _step("n_terms", 1, pad="number", asks="the number of terms"),
        _step("answer", 2, pad="number", asks="the value"),
    ],
)
