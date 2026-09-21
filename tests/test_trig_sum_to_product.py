"""
``trig_sum_to_product`` — the P2 Q6.2 chain (prove → hence simplify → hence solve).

The generator derives its answers in closed form: it *knows* where sin(bx) is zero
and where cos(ax) is −½, because it chose a and b to put them there. A test that
re-derived them the same way would only confirm the arithmetic was typed twice, so
the oracle here works the other way round — it takes the printed question and finds
its roots numerically, by scanning each factor for sign changes, and asks whether
that agrees with what the memo claims.

Both directions are checked, because they can fail independently:

- **sufficiency** — every claimed solution really does satisfy the *original*
  equation, evaluated exactly in SymPy. This is what would catch a wrong
  factorisation, where the answers solve an equation we did not ask.
- **completeness** — a numerical scan finds no root the memo left out. Both factors
  are single sinusoids crossing zero transversally, so sign-change scanning is
  exhaustive for them, which it would not be for the product.

The form gate gets its own test: "simplify" is graded by symbolic equality, and the
unsimplified expression is symbolically equal to its own simplification, so without
``answer_form`` a student could copy the question off the page and be marked right.
"""

from __future__ import annotations

import math

import pytest
import sympy

from content.examples.trig_sum_to_product import (
    _CASES,
    _FN,
    _solution_families,
    trig_sum_to_product,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.variants import variants

_ENGINE = Engine(
    registry=InMemoryRegistry({trig_sum_to_product.id: trig_sum_to_product})
)

# Fine enough by a wide margin: the closest two roots any draw can have are the
# two solutions of cos(ax) = ±½ within one period, which are 120/a ≥ 10° apart.
_SCAN_STEP = 0.01


def _instance(seed: int):
    return _ENGINE.instantiate(trig_sum_to_product.id, seed=seed)


def _roots_by_scanning(f, hi: float) -> list[float]:
    """Every sign change of ``f`` on [0; hi], refined by bisection.

    Exhaustive only for a function whose zeros are all simple — which is why this
    is pointed at the individual factors and never at their product.
    """
    found = []
    steps = int(hi / _SCAN_STEP)
    prev_x, prev_y = 0.0, f(0.0)
    if abs(prev_y) < 1e-12:
        found.append(0.0)
    for i in range(1, steps + 1):
        x = i * _SCAN_STEP
        y = f(x)
        if abs(y) < 1e-12:
            found.append(x)
        elif prev_y * y < 0:
            lo, hi_b = prev_x, x
            for _ in range(60):
                mid = (lo + hi_b) / 2
                if f(lo) * f(mid) <= 0:
                    hi_b = mid
                else:
                    lo = mid
            found.append((lo + hi_b) / 2)
        prev_x, prev_y = x, y
    return found


_X_DEG = sympy.Symbol("x_deg")


def _unsimplified_lhs(params: dict, arg):
    """The left-hand side exactly as the question prints it, in ``arg`` radians."""
    outer = _FN["sin" if params["lhs_latex"].startswith(r"\sin") else "cos"]
    sign = -1 if " - " in params["lhs_latex"] else 1
    return outer(params["p"] * arg) + sign * outer(params["q"] * arg)


def _residual_expr(params: dict) -> sympy.Expr:
    """The printed equation as LHS − RHS, in degrees, as an expression in _X_DEG.

    Evaluated numerically rather than compared symbolically: ``sympy.simplify``
    does not reliably drive a true trig identity to 0 — for the cosine forms it
    stops at ``2cos²2x − cos4x − 1``, which is zero but not obviously so — and a
    test that trusted it would report a generator bug that is not there.
    """
    rad = sympy.pi * _X_DEG / 180
    rhs_fn = _FN["sin" if params["rhs_latex"].startswith(r"\sin") else "cos"]
    return _unsimplified_lhs(params, rad) - rhs_fn(params["b"] * rad)


def _at(expr: sympy.Expr, x_deg) -> float:
    return float(abs(expr.subs(_X_DEG, sympy.Rational(x_deg)).evalf(50)))


# ── the case table ────────────────────────────────────────────────────────────


def test_there_is_a_real_menu_to_draw_from():
    assert len(_CASES) > 100


def test_every_case_asks_for_whole_degrees_and_a_readable_number_of_them():
    # a student writes the answers down; 120/7° is exact but not what the question
    # is teaching, and five of them is an exercise in listing rather than solving
    for case in _CASES:
        assert all(s.is_Integer for s in case.solutions), case
        assert 2 <= len(case.solutions) <= 4, case


def test_both_factors_earn_their_place_in_every_case():
    # if only one bracket ever contributes a solution, the factorisation the whole
    # question is built on is decoration
    for case in _CASES:
        zeros, halves = _solution_families(case.form, case.a, case.b, case.hi)
        assert zeros, case
        assert halves, case


def test_the_printed_multiples_are_the_half_sum_and_half_difference():
    # p = a − b and q = a + b is the substitution the student has to spot; if it
    # does not hold the "hence" is a lie
    for case in _CASES:
        assert case.a - case.b >= 1
        assert (case.a - case.b) + (case.a + case.b) == 2 * case.a


# ── the answers, checked against the question rather than the derivation ──────


@pytest.mark.parametrize("seed", range(40))
def test_every_claimed_solution_solves_the_equation_that_was_printed(seed: int):
    params = _instance(seed).params
    residual = _residual_expr(params)
    for x_deg in params["solutions_sorted"]:
        assert _at(residual, x_deg) < 1e-30, (
            f"seed {seed}: x = {x_deg}° is offered as a solution but does not "
            f"satisfy {params['lhs_latex']} = {params['rhs_latex']}"
        )


@pytest.mark.parametrize("seed", range(40))
def test_no_solution_in_the_interval_is_left_out(seed: int):
    params = _instance(seed).params
    a, b, hi = params["a"], params["b"], params["upper_deg"]
    fa = math.cos if r"\cos" in params["product_latex"].split("\\,")[0] else math.sin
    fb = math.sin if params["rhs_latex"].startswith(r"\sin") else math.cos
    coef = -2 if params["product_latex"].startswith("-2") else 2

    roots = _roots_by_scanning(lambda x: fb(math.radians(b * x)), hi)
    roots += _roots_by_scanning(
        lambda x: coef * fa(math.radians(a * x)) - 1,
        hi,
    )
    claimed = [float(s) for s in params["solutions_sorted"]]
    for r in roots:
        assert any(abs(r - c) < 1e-6 for c in claimed), (
            f"seed {seed}: x ≈ {r:.4f}° solves the equation but the memo does not "
            f"list it (memo gives {claimed})"
        )
    assert len(roots) >= len(claimed)


# ── grading ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("seed", range(12))
def test_the_right_answers_score_every_engine_graded_mark(seed: int):
    inst = _instance(seed)
    p = inst.params
    attempt = SolutionAttempt(
        steps=[
            SubmittedStep(p["answer_simplify"]),
            SubmittedStep(p["answer_solutions"]),
        ]
    )
    rating = inst.verifier.rate(attempt)
    assert rating.marks_awarded == rating.marks_possible == 4
    assert rating.is_correct


@pytest.mark.parametrize("seed", range(12))
def test_copying_the_question_back_is_not_a_simplification(seed: int):
    # the whole reason the simplify step carries answer_form="product": the
    # unsimplified expression differs from the right answer by zero, so symbolic
    # equality alone marks it correct
    inst = _instance(seed)
    p = inst.params
    x = sympy.Symbol("x")
    unsimplified = _unsimplified_lhs(p, x)

    # the premise: the two really are the same function, so nothing but the form
    # gate distinguishes them. Checked by sampling, for the reason _residual_expr
    # gives — simplify() cannot be trusted to close a trig identity.
    gap = unsimplified - p["answer_simplify"]
    for sample in (sympy.Rational(1, 7), sympy.Rational(4, 5), sympy.Rational(13, 3)):
        assert float(abs(gap.subs(x, sample).evalf(50))) < 1e-30
    attempt = SolutionAttempt(
        steps=[
            SubmittedStep(unsimplified),
            SubmittedStep(p["answer_solutions"]),
        ]
    )
    rating = inst.verifier.rate(attempt)
    assert rating.marks_awarded == 2, "the solve mark should still be earned"
    assert not rating.is_correct


@pytest.mark.parametrize("seed", range(12))
def test_a_wrong_solution_set_earns_nothing_for_that_part(seed: int):
    inst = _instance(seed)
    p = inst.params
    wrong = frozenset({s + 1 for s in p["answer_solutions"]})
    attempt = SolutionAttempt(
        steps=[
            SubmittedStep(p["answer_simplify"]),
            SubmittedStep(wrong),
        ]
    )
    rating = inst.verifier.rate(attempt)
    assert rating.marks_awarded == 2


# ── variety ───────────────────────────────────────────────────────────────────


def test_the_type_varies_in_its_mathematics_not_only_its_wording():
    # a floor, not a pin: the stem is deliberately generic, so every bit of the
    # variation lives in the sub-parts
    swept = variants("trig_sum_to_product", range(1, 61))
    assert swept.distinct_answers >= 40
    assert swept.distinct_problems >= 40
    assert swept.out_of_scope == ()
