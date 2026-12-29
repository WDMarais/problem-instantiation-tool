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

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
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
        _step("numeric_equality", "n_term", "term", pad="number"),
        _step(
            "symbolic_equality",
            "sum_expr",
            "sum_formula",
            answer_form="sum",
            pad="expression",
        ),
        _step("numeric_equality", "sigma", "sigma", pad="number"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="2.1",  # the whole arithmetic question
        marks=6,
    ),
)


# The problem model: givens as the stem and the Σ print them, one ask per part,
# moves naming ops in content.steps.sequences. The generator is unchanged; the
# model reads its results from the stored params, and the tests replay them.

OPS = sequences.OPS


def model(p: dict) -> ProblemModel:
    """The series' first three terms, the value, and the Σ's limits m and N
    (the Σ prints the general term, which the term part derives)."""
    a, d = p["a"], p["d"]
    d_move = Move("common_difference", {"terms": "terms"}, {"d": d})
    sum_move = Move(
        "arith_sum_general", {"a": "a", "d": "d"}, {"sum_expr": p["sum_expr"]}
    )
    s, big_n, below = p["sum_expr"], p["n_term"], p["m"] - 1
    return ProblemModel(
        problem_id=arith_series_term_sum_sigma.id,
        givens={
            "terms": tuple(p["terms"]),
            "a": a,
            "value": p["value"],
            "m": p["m"],
            "N": big_n,
        },
        asks=(
            Ask(
                "term",
                (
                    d_move,
                    Move(
                        "arith_general_term",
                        {"a": "a", "d": "d"},
                        {"general_term": sequences.arith_general_term(a, d)},
                    ),
                    Move(
                        "which_term",
                        {"general_term": "general_term", "value": "value"},
                        {"n_term": p["n_term"]},
                    ),
                ),
                answers=("n_term",),
            ),
            Ask("sum_formula", (d_move, sum_move), answers=("sum_expr",)),
            Ask(
                "sigma",
                (
                    d_move,
                    sum_move,
                    Move(
                        "sigma_by_sums",
                        {"sum_formula": "sum_expr", "low": "m", "high": "N"},
                        {
                            "S_high": int(s.subs(_n, big_n)),
                            "S_below": int(s.subs(_n, below)),
                            "sigma": p["sigma"],
                        },
                    ),
                ),
                answers=("sigma",),
            ),
        ),
    )
