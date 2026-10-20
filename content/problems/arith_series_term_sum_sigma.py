"""
Sequences & series — ``arith_series_term_sum_sigma``: one arithmetic series from
its first three terms; which term takes a value, Sₙ in terms of n, then a Σ of
its terms that starts part-way (NSC P1 sequences, the arithmetic question).

The parts, for the series a + (a + d) + (a + 2d) + …:

- **term**: Tₙ = a + (n − 1)d = v gives the term number N;
- **sum_formula**: Sₙ = n/2[2a + (n − 1)d] = (d/2)n² + (a − d/2)n, simplified;
- **sigma**: Σ from n = m to N of (dn + a − d), the series' own terms, is
  S_N − S_(m−1) by the formula just found.

d is even, so Sₙ has whole coefficients, and a ≠ d/2, so Sₙ keeps its n term:
the simplified-form check reads a sum of two terms.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_n = sympy.Symbol("n")

D_CHOICES = (-6, -4, -2, 2, 4, 6, 8)


def s_of(a: int, d: int) -> sympy.Expr:
    return sympy.expand(_n / 2 * (2 * a + (_n - 1) * d))


def _gen(rng: random.Random) -> dict:
    d = rng.choice(D_CHOICES)
    a = rng.choice([v for v in range(-10, 16) if v not in (0, d // 2)])
    big_n = rng.randint(40, 200)
    m = rng.randint(big_n // 3, big_n - 10)
    s = s_of(a, d)
    return {
        "a": a,
        "d": d,
        "terms": [a, a + d, a + 2 * d],
        "value": a + (big_n - 1) * d,
        "n_term": big_n,
        "sum_expr": s,
        "m": m,
        "sigma": int(s.subs(_n, big_n) - s.subs(_n, m - 1)),
    }


def _step(kind: str, key: str, part: str, **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


arith_series_term_sum_sigma = Problem(
    id="arith_series_term_sum_sigma",
    type_id="arith_series_term_sum_sigma",
    name="Arithmetic series: which term, Sₙ in terms of n, a Σ from part-way",
    artifact_type="practice",
    problem_spec=_gen,
    # Three answer marks; the paper layer adds the hand-marked lines (equating
    # Tₙ, substituting into Sₙ, substituting into S_N − S_(m−1)).
    verifier_spec=[
        _step("numeric_equality", "n_term", "term"),
        _step("symbolic_equality", "sum_expr", "sum_formula", answer_form="sum"),
        _step("numeric_equality", "sigma", "sigma"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="2.1",  # the whole arithmetic question
        marks=6,
    ),
)
