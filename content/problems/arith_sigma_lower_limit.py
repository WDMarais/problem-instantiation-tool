"""
Sequences & series — ``arith_sigma_lower_limit`` (2025 November P1 2.2, 7 marks).

Printed: Σ_{p=k}^{N} (αp + β) = S, k unknown. Asked, in the source's order:

    diff   the difference between two terms T_i and T_j of the series         (2)
    k      the lower limit k                                                   (5)

**The method.** The difference is (j − i)·α: the terms step by α, wherever the
series starts. For k: n = N + 1 − k terms, the first αk + β, the last αN + β, so
S = n/2·(first + last), a quadratic in k. Its roots sum to 1 − 2β/α (the terms
from the other root up to k − 1 add to 0), so the other root is 1 − 2β/α − k.

**The draw (backward, from k).** α from 3 to 9, β from −9 to 9; rejected when α
divides 2β, since then the other root is whole too and both are lower limits that
give S: two answers. That rules out α = 1 and 2 entirely, and β = 0. N from 30 to
150, i from 1 to 10 and j = i + 1 to i + 12, and k from 1 up to where the series
still has a j-th term. S then follows and is always whole (n odd makes k + N
even). The source: α = 4, β = −1, N = 117, i = 6, j = 14, k = 21: S = 26 675, the
difference 32, the other root −39/2.

Engine-graded: the difference (2); n in terms of k, the last term and k (3).
Hand-marked: the substitution into Sₙ and the standard form (2).
"""

from __future__ import annotations

import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS

K = sympy.Symbol("k")


def _gen(rng: random.Random) -> dict:
    while True:
        alpha = rng.randint(3, 9)
        beta = rng.randint(-9, 9)
        if (2 * beta) % alpha:
            break  # else the other root is whole too: two lower limits give S
    upper = rng.randint(30, 150)
    i = rng.randint(1, 10)
    j = i + rng.randint(1, 12)
    k = rng.randint(1, upper + 1 - j)
    n = upper + 1 - k
    first, last = alpha * k + beta, alpha * upper + beta
    return {
        "alpha": alpha,
        "beta": beta,
        "upper": upper,
        "i": i,
        "j": j,
        "S": n * (first + last) // 2,
        "diff": (j - i) * alpha,
        "n_terms": upper + 1 - K,
        "last": last,
        "k": k,
        "other": sympy.Rational(alpha - 2 * beta, alpha) - k,
    }


def model(p: dict) -> ProblemModel:
    """The Σ as printed, its lower limit the letter k: the gap between two terms, then
    k from the sum."""
    alpha, beta = p["alpha"], p["beta"]
    line = {"alpha": "alpha", "beta": "beta"}
    return ProblemModel(
        problem_id="arith_sigma_lower_limit",
        givens={
            "alpha": alpha,
            "beta": beta,
            "lower": K,
            **{name: p[name] for name in ("upper", "i", "j", "S")},
        },
        asks=(
            Ask(
                "diff",
                (
                    Move(
                        "terms_apart",
                        {"d": "alpha", "i": "i", "j": "j"},
                        {"diff": p["diff"]},
                    ),
                ),
                answers=("diff",),
            ),
            Ask(
                "k",
                (
                    Move(
                        "sigma_count",
                        {"low": "lower", "high": "upper"},
                        {"n_terms": p["n_terms"]},
                    ),
                    Move(
                        "linear_at",
                        {**line, "at": "lower"},
                        {"first": alpha * K + beta},
                    ),
                    Move("linear_at", {**line, "at": "upper"}, {"last": p["last"]}),
                    Move(
                        "lower_limit",
                        {
                            "count": "n_terms",
                            "first": "first",
                            "last": "last",
                            "total": "S",
                        },
                        {"k": p["k"], "other": p["other"]},
                    ),
                ),
                answers=("n_terms", "last", "k"),
            ),
        ),
    )


def _step(key: str, part: str, marks: int = 1, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **extra,
    }


arith_sigma_lower_limit = Problem(
    id="arith_sigma_lower_limit",
    type_id="arith_sigma_lower_limit",
    name="An arithmetic sigma with an unknown lower limit: a term difference, then k",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("diff", "diff", marks=2, pad="number"),
        _step(
            "n_terms",
            "k",
            pad="expression",
            asks="the number of terms, in terms of $k$",
        ),
        _step("last", "k", pad="number", asks="the last term"),
        _step("k", "k", pad="number", asks="$k$"),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="2.2", marks=7),
)
