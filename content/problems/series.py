"""
Reference example: series sums — arithmetic Sₙ, finite geometric Sₙ, and
infinite geometric S∞.

Mirrors the sequence examples (one Problem per exam sub-competency,
symbolic_equality throughout, canonical in the ``answer`` param).

Formulae (docs/history/family-build-specs.md Family 1 #1/#3/#4):
- arithmetic_series_sum:      Sₙ = n/2 · [2a + (n-1)d]           → integer
- geometric_series_finite:    Sₙ = a(rⁿ − 1)/(r − 1)             → integer (int r)
- geometric_series_infinite:  S∞ = a/(1 − r),  guarded |r| < 1   → Rational

Guards: integer-r series keep terms legible; the infinite series draws r as a
proper fraction so |r| < 1 holds by construction (convergence is the assessed
concept — S∞ only exists when |r| < 1).
"""

from __future__ import annotations

import random

import sympy

from content.problems.geometric_sequence import _shrinking_term
from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import Problem

_A_RANGE = [a for a in range(-6, 7) if a != 0]


# ---------------------------------------------------------------------------
# 1. arithmetic_series_sum — Sₙ of an arithmetic series
# ---------------------------------------------------------------------------


def _gen_arith_series_sum(rng: random.Random) -> dict:
    a = rng.randint(-10, 15)
    d = rng.choice([x for x in range(-6, 7) if x != 0])
    n = rng.randint(8, 25)
    # n/2·(2a+(n-1)d) is always integral: (n-1)d + 2a is even whenever n is odd,
    # and n/2 is integral whenever n is even.
    total = n * (2 * a + (n - 1) * d) // 2
    return {
        "a": a,
        "d": d,
        "n": n,
        "variant": f"arith_sum:{a}:{d}:{n}",
        "answer": sympy.Integer(total),
    }


arithmetic_series_sum = Problem(
    id="arith_series_sum",
    type_id="arithmetic_series",
    name="Sum the first n terms of an arithmetic series",
    artifact_type="practice",
    problem_spec=_gen_arith_series_sum,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 3, "pad": "number"},
)


# ---------------------------------------------------------------------------
# 2. geometric_series_finite — Sₙ of a finite geometric series
# ---------------------------------------------------------------------------


def _gen_geo_series_finite(rng: random.Random) -> dict:
    if rng.random() < 0.5:
        a = rng.choice(_A_RANGE)
        r = rng.choice([2, 3])
        n = rng.randint(5, 9)
        # a(rⁿ−1)/(r−1): for r=2 the divisor is 1; for r=3, rⁿ−1 is even → integral.
        total = sympy.Integer(a * (r**n - 1) // (r - 1))
    else:
        # A shrinking series — the papers' "sum of the areas" shape. Writing
        # a = u·qⁿ⁻¹⁻ᵗ leaves Sₙ = u(qⁿ − 1)/(qᵗ(q − 1)), so the denominator is
        # bounded by t rather than by n. See geometric_sequence._shrinking_term.
        while True:
            n = rng.randint(4, 6)
            a, r, _ = _shrinking_term(rng, n)
            if a <= 500:
                break
        total = sympy.nsimplify(sympy.Rational(a) * (1 - r**n) / (1 - r))
    return {
        "a": a,
        "r": r,
        "n": n,
        "variant": f"geo_sum:{a}:{r}:{n}",
        "answer": total,
    }


geometric_series_finite = Problem(
    id="geo_series_finite",
    type_id="geometric_series",
    name="Sum the first n terms of a geometric series",
    artifact_type="practice",
    problem_spec=_gen_geo_series_finite,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 3, "pad": "number"},
)


# ---------------------------------------------------------------------------
# 3. geometric_series_infinite — S∞ of a convergent geometric series
# ---------------------------------------------------------------------------


def _gen_geo_series_infinite(rng: random.Random) -> dict:
    denom = rng.choice([2, 3, 4, 5])
    num = rng.choice([x for x in range(-(denom - 1), denom) if x != 0])
    r = sympy.Rational(num, denom)  # |r| < 1 by construction, r ≠ 0
    a = rng.choice(_A_RANGE)
    total = sympy.Rational(a) / (1 - r)
    return {
        "a": a,
        "r": r,
        "variant": f"geo_inf:{a}:{num}:{denom}",
        "answer": sympy.nsimplify(total),
    }


geometric_series_infinite = Problem(
    id="geo_series_infinite",
    type_id="geometric_series",
    name="Sum to infinity of a convergent geometric series",
    artifact_type="practice",
    problem_spec=_gen_geo_series_infinite,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 3, "pad": "number"},
)


# ---------------------------------------------------------------------------
# 4. find_n_from_sum — given Sₙ, find how many terms (arithmetic)
# ---------------------------------------------------------------------------


def _gen_find_n_from_sum(rng: random.Random) -> dict:
    """Given the sum of the first n terms, find n — i.e. solve the quadratic
    Sₙ = n/2[2a+(n-1)d] for n. Kept a>0, d>0 so the partial sums are strictly
    increasing and n is the unique positive root (no spurious second solution)."""
    a = rng.randint(1, 10)
    d = rng.randint(1, 6)
    n = rng.randint(5, 12)
    total = sum(a + i * d for i in range(n))
    return {
        "a": a,
        "d": d,
        "t1": a,
        "t2": a + d,
        "t3": a + 2 * d,
        "sn": total,
        "answer": sympy.Integer(n),
        "variant": f"find_n:{a}:{d}:{n}",
    }


find_n_from_sum = Problem(
    id="arith_series_find_n",
    type_id="arithmetic_series",
    name="Find the number of terms of an arithmetic series from its sum",
    artifact_type="practice",
    problem_spec=_gen_find_n_from_sum,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 4, "pad": "number"},
)


# ---------------------------------------------------------------------------
# 5. sigma_evaluate — evaluate a linear sum written in sigma notation
# ---------------------------------------------------------------------------


def _gen_sigma_evaluate(rng: random.Random) -> dict:
    """Evaluate Σₖ₌₁ⁿ (p·k + q). It is an arithmetic series (first term p+q,
    difference p), so the value is p·n(n+1)/2 + q·n — always an integer."""
    p = rng.randint(1, 4)
    q = rng.randint(-5, 5)
    n = rng.randint(4, 8)
    total = sum(p * k + q for k in range(1, n + 1))
    return {
        "p": p,
        "q": q,
        "n": n,
        "answer": sympy.Integer(total),
        "variant": f"sigma:{p}:{q}:{n}",
    }


sigma_evaluate = Problem(
    id="arith_series_sigma",
    type_id="arithmetic_series",
    name="Evaluate a linear series given in sigma notation",
    artifact_type="practice",
    problem_spec=_gen_sigma_evaluate,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 3, "pad": "number"},
)


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# The problem models: givens as the card prints them, one ask each, moves naming
# ops in content.steps.sequences. The generators above are unchanged; each model
# reads its results from the stored params, and the tests replay them.
# ---------------------------------------------------------------------------

OPS = sequences.OPS


def _one(problem: Problem, givens: dict, key: str, moves: tuple, answer: str):
    return ProblemModel(
        problem_id=problem.id,
        givens=givens,
        asks=(Ask(key, moves, answers=(answer,)),),
    )


def arith_sum_model(p: dict) -> ProblemModel:
    """Sₙ from the first three terms (or a and d in words: the same numbers)."""
    a, d = p["a"], p["d"]
    return _one(
        arithmetic_series_sum,
        {"terms": (a, a + d, a + 2 * d), "a": a, "k": p["n"]},
        "sum",
        (
            Move("common_difference", {"terms": "terms"}, {"d": d}),
            Move("arith_sum", {"a": "a", "d": "d", "k": "k"}, {"S_k": p["answer"]}),
        ),
        "S_k",
    )


def _geo_givens(p: dict) -> dict:
    a, r = p["a"], p["r"]
    return {"terms": (a, a * r, a * r * r), "t1": a, "t2": a * r, "a": a}


def geo_finite_model(p: dict) -> ProblemModel:
    """Sₙ of a geometric series from its first three terms."""
    return _one(
        geometric_series_finite,
        {**_geo_givens(p), "k": p["n"]},
        "sum",
        (
            Move("ratio_of", {"first": "t1", "second": "t2"}, {"r": p["r"]}),
            Move("geo_sum", {"a": "a", "r": "r", "k": "k"}, {"S_k": p["answer"]}),
        ),
        "S_k",
    )


def geo_infinite_model(p: dict) -> ProblemModel:
    """S∞ from the first three terms: r, then a/(1 − r)."""
    return _one(
        geometric_series_infinite,
        _geo_givens(p),
        "sum_to_infinity",
        (
            Move("ratio_of", {"first": "t1", "second": "t2"}, {"r": p["r"]}),
            Move("geo_inf", {"a": "a", "r": "r"}, {"S_inf": p["answer"]}),
        ),
        "S_inf",
    )


def find_n_model(p: dict) -> ProblemModel:
    """n from Sₙ: d from the terms, then the quadratic in n."""
    return _one(
        find_n_from_sum,
        {"terms": (p["t1"], p["t2"], p["t3"]), "a": p["a"], "total": p["sn"]},
        "terms",
        (
            Move("common_difference", {"terms": "terms"}, {"d": p["d"]}),
            Move(
                "terms_for_sum",
                {"a": "a", "d": "d", "total": "total"},
                {"n_value": p["answer"]},
            ),
        ),
        "n_value",
    )


def sigma_model(p: dict) -> ProblemModel:
    """Σ (p·k + q) from 1 to n, split into p·Σk + Σq."""
    return _one(
        sigma_evaluate,
        {"p": p["p"], "q": p["q"], "k": p["n"]},
        "sigma",
        (Move("linear_sigma", {"p": "p", "q": "q", "k": "k"}, {"value": p["answer"]}),),
        "value",
    )


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    problems = [
        arithmetic_series_sum,
        geometric_series_finite,
        geometric_series_infinite,
    ]
    engine = Engine(registry=InMemoryRegistry({p.id: p for p in problems}))

    def show(label, instance):
        attempt = SolutionAttempt(steps=[SubmittedStep(instance.params["answer"])])
        r = instance.verifier.rate(attempt)
        print(
            f"  {label}: {r.marks_awarded}/{r.marks_possible} correct={r.is_correct} "
            f"answer={instance.params['answer']}"
        )

    for prob in problems:
        inst = engine.instantiate(prob.id, seed=1)
        show(prob.id, inst)
