"""
Sequences — ``quad_pattern_in_x``: a quadratic pattern whose printed terms carry an
unknown x (NSC P1 quadratic-pattern question).

Four terms are printed, two or three of them as ``px + q``. The parts:

- **x**: the second differences of a quadratic pattern are equal, so equating the
  two (each linear in x) gives x;
- **general**: with x in, the terms are numbers and Tₙ = an² + bn + c follows;
- **n_sum**: the first differences are arithmetic (first term 3a + b, difference
  2a), so the sum of the first n of them is Sₙ = an² + (2a + b)n. The smallest n
  with Sₙ past a target K (below it when a < 0, above when a > 0) is a quadratic
  inequality in n, with its other critical value negative and rejected.

The draw is built backwards: a, b, c and x first, then which terms carry x and
their coefficients (any choice whose second-difference equation keeps an x), then
n and K, with K inside the step from S_{n−1} to Sₙ and of a's sign, so the
inequality's other root is negative.
"""

from __future__ import annotations

import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_n = sympy.Symbol("n")

A_CHOICES = (-3, -2, -1, 1, 2, 3)
B_RANGE = range(-20, 21)
C_RANGE = range(-20, 21)
X_CHOICES = tuple(k for k in range(-6, 7) if k)
P_CHOICES = (-2, -1, 1, 2, 3)  # the coefficient of x in a term that carries one
N_MIN, N_MAX = 8, 40  # the answer to the last part


def terms(a: int, b: int, c: int) -> list[int]:
    return [a * k * k + b * k + c for k in range(1, 5)]


def sum_of_differences(a: int, b: int, n: int) -> int:
    """The first n first differences summed: T_{n+1} − T₁ = an² + (2a + b)n."""
    return a * n * n + (2 * a + b) * n


def past(a: int, s: int, k: int) -> bool:
    """Whether a sum ``s`` is past the target: below it when the differences fall
    (a < 0), above it when they rise."""
    return s < k if a < 0 else s > k


def first_past(a: int, b: int, k: int, limit: int = 1000) -> int:
    """The smallest n whose sum of differences is past ``k``, by counting."""
    for n in range(1, limit + 1):
        if past(a, sum_of_differences(a, b, n), k):
            return n
    raise ValueError(f"no n up to {limit} takes the sum past {k}")


def _targets(a: int, b: int, n: int) -> list[int]:
    """Every K, of a's sign, for which n is the first sum past it."""
    sums = [sum_of_differences(a, b, m) for m in range(1, n + 1)]
    if a < 0:
        ks = range(sums[-1] + 1, min(sums[:-1]) + 1)
        return [k for k in ks if k < 0]
    ks = range(max(sums[:-1]), sums[-1])
    return [k for k in ks if k > 0]


def _gen(rng: random.Random) -> dict:
    a = rng.choice(A_CHOICES)
    b = rng.choice(B_RANGE)
    c = rng.choice(C_RANGE)
    x = rng.choice(X_CHOICES)
    values = terms(a, b, c)
    while True:
        carriers = rng.sample(range(4), rng.choice((2, 3)))
        ps = [rng.choice(P_CHOICES) if i in carriers else 0 for i in range(4)]
        # T₃ − 2T₂ + T₁ = T₄ − 2T₃ + T₂ must keep an x
        if ps[0] - 3 * ps[1] + 3 * ps[2] - ps[3]:
            break
    qs = [v - p * x for v, p in zip(values, ps, strict=True)]
    while True:
        n = rng.randint(N_MIN, N_MAX)
        ks = _targets(a, b, n)
        if ks:
            break
    round_ks = [k for k in ks if k % 10 == 0]
    k = rng.choice(round_ks if round_ks and rng.random() < 0.75 else ks)
    assert first_past(a, b, k) == n
    return {
        "a": a,
        "b": b,
        "c": c,
        "x": x,
        "ps": ps,
        "qs": qs,
        "values": values,
        "target": k,
        "general_term": sympy.Integer(a) * _n**2 + b * _n + c,
        "n_answer": n,
    }


def _step(kind: str, key: str, part: str, marks: int = 1, **extra) -> dict:
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **extra,
    }


quad_pattern_in_x = Problem(
    id="quad_pattern_in_x",
    type_id="quad_pattern_in_x",
    name="Quadratic pattern with x in its terms: x, Tₙ, a sum of first differences",
    artifact_type="practice",
    problem_spec=_gen,
    # x and the last part's n are one answer each, the working the hand marks; the
    # general term grades 3, as the flat quad_seq_nth_term_formula card does.
    verifier_spec=[
        _step("numeric_equality", "x", "x", pad="number"),
        _step(
            "symbolic_equality",
            "general_term",
            "general",
            marks=3,
            pad="expression",
            items=40,
        ),
        _step("numeric_equality", "n_answer", "n_sum", pad="number"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="2.2",  # x from the second differences, Tₙ, the differences summed
        marks=11,
    ),
)


# The problem model: givens as the stem prints them (four terms in x) and the
# target, one ask per part, moves naming ops in content.steps.sequences. The
# generator is unchanged; the model reads its results from the stored params,
# and the tests replay them.

OPS = sequences.OPS


def model(p: dict) -> ProblemModel:
    """x from the second differences; Tₙ from the terms with x put in; the first
    differences' sum against the target."""
    a, b, c, x = p["a"], p["b"], p["c"], p["x"]
    in_x = tuple(
        pi * sequences.pattern_x + qi for pi, qi in zip(p["ps"], p["qs"], strict=True)
    )
    x_move = Move("x_from_second_differences", {"terms": "terms"}, {"x": x})
    general = (
        x_move,
        Move(
            "substitute_x", {"terms": "terms", "x": "x"}, {"values": tuple(p["values"])}
        ),
        Move("second_difference", {"terms": "values"}, {"s": 2 * a}),
        Move("first_difference", {"terms": "values"}, {"f1": 3 * a + b}),
        Move("first_term", {"terms": "values"}, {"t1": p["values"][0]}),
        Move("quad_a", {"s": "s"}, {"a": a}),
        Move("quad_b", {"a": "a", "f1": "f1"}, {"b": b}),
        Move("quad_c_from_first", {"a": "a", "b": "b", "t1": "t1"}, {"c": c}),
        Move(
            "quad_general_term",
            {"a": "a", "b": "b", "c": "c"},
            {"general_term": p["general_term"]},
        ),
    )
    return ProblemModel(
        problem_id=quad_pattern_in_x.id,
        givens={"terms": in_x, "target": p["target"]},
        asks=(
            Ask("x", (x_move,), answers=("x",)),
            Ask("general", general, answers=("general_term",)),
            Ask(
                "n_sum",
                general[:6]
                + (
                    Move(
                        "arith_sum_general",
                        {"a": "f1", "d": "s"},
                        {"sum_formula": a * _n**2 + (2 * a + b) * _n},
                    ),
                    Move(
                        "first_n_past",
                        {"sum_formula": "sum_formula", "target": "target"},
                        {"n_answer": p["n_answer"]},
                    ),
                ),
                answers=("n_answer",),
            ),
        ),
    )
