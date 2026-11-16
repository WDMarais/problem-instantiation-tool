"""
``set_equality`` grading — what a set answer accepts, and what it still refuses.

The set graders match by *hash*, which is how partial credit is counted (the
size of the intersection). This file pins that behaviour for the element kinds
the library actually submits — integers, strings, (x, y) tuples, surds — so that
widening the grader for rational elements stays invariant for everything else.
"""

from fractions import Fraction

import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    Problem,
    SolutionAttempt,
    SubmittedStep,
)


def _problem(pid, canonical, marks=2):
    return Problem(
        id=pid,
        type_id=pid,
        name=pid,
        artifact_type="practice",
        problem_spec=lambda rng: {"ans": canonical},
        verifier_spec=[
            {"kind": "set_equality", "marks_possible": marks, "param_key": "ans"}
        ],
    )


def _rate(problem, answer):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


# --- integers: the common case ---------------------------------------------


def test_exact_integer_set_scores_full():
    p = _problem("ints", frozenset({-3, 5}))
    assert _rate(p, frozenset({5, -3})).marks_awarded == 2


def test_half_the_integer_set_scores_half():
    p = _problem("ints_partial", frozenset({-3, 5}))
    assert _rate(p, frozenset({5})).marks_awarded == 1


def test_a_wrong_integer_set_scores_nothing():
    p = _problem("ints_wrong", frozenset({-3, 5}))
    assert _rate(p, frozenset({4, 6})).marks_awarded == 0


def test_an_integer_written_as_a_whole_decimal_still_scores():
    """3.0 has always matched 3 — Python hashes them alike. Pinned so the
    rational widening cannot quietly take it away."""
    p = _problem("ints_decimal", frozenset({3, 7}))
    assert _rate(p, frozenset({3.0, 7.0})).marks_awarded == 2


# --- strings: sequence_classification ---------------------------------------


def test_exact_string_set_scores_full():
    p = _problem("strs", frozenset({"arithmetic", "quadratic"}))
    assert _rate(p, frozenset({"quadratic", "arithmetic"})).marks_awarded == 2


def test_a_string_near_miss_scores_nothing():
    p = _problem("strs_near", frozenset({"arithmetic"}), marks=1)
    assert _rate(p, frozenset({"Arithmetic"})).marks_awarded == 0


# --- tuples: the (x, y) pair, graded as one indivisible answer --------------


def test_exact_pairs_score_full():
    p = _problem("pairs", frozenset({(1, 3), (3, 7)}))
    assert _rate(p, frozenset({(3, 7), (1, 3)})).marks_awarded == 2


def test_one_complete_pair_scores_half():
    p = _problem("pairs_partial", frozenset({(1, 3), (3, 7)}))
    assert _rate(p, frozenset({(1, 3)})).marks_awarded == 1


def test_a_half_right_pair_scores_nothing_for_that_pair():
    """The pairing skill: right x, wrong y is not half a pair."""
    p = _problem("pairs_mispaired", frozenset({(1, 3), (3, 7)}))
    assert _rate(p, frozenset({(1, 7), (3, 3)})).marks_awarded == 0


# --- surds: still strict ----------------------------------------------------


def test_an_exact_surd_element_scores():
    p = _problem("surds", frozenset({sympy.sqrt(2)}), marks=1)
    assert _rate(p, frozenset({sympy.sqrt(2)})).marks_awarded == 1


def test_a_rounded_surd_element_scores_nothing():
    """set_equality has no tolerance band and is not gaining one: 1.414 is not
    √2, and a set answer that admitted near-misses could not count partial
    credit by intersection."""
    p = _problem("surds_rounded", frozenset({sympy.sqrt(2)}), marks=1)
    assert _rate(p, frozenset({1.414})).marks_awarded == 0


# --- rationals: the same number, however it is written ----------------------


def test_a_rational_element_scores_from_its_decimal():
    p = _problem("rat_decimal", frozenset({sympy.Rational(7, 2), -1}))
    assert _rate(p, frozenset({3.5, -1})).marks_awarded == 2


def test_a_rational_element_scores_from_a_typed_fraction():
    p = _problem("rat_typed", frozenset({sympy.Rational(7, 2)}), marks=1)
    assert _rate(p, frozenset({"7/2"})).marks_awarded == 1


def test_an_unreduced_fraction_is_the_same_element():
    p = _problem("rat_unreduced", frozenset({sympy.Rational(3, 4)}), marks=1)
    assert _rate(p, frozenset({Fraction(6, 8)})).marks_awarded == 1


def test_a_pair_with_a_rational_coordinate_scores_from_decimals():
    p = _problem(
        "rat_pairs",
        frozenset({(sympy.Rational(7, 2), sympy.Rational(-1, 2)), (1, 4)}),
    )
    assert _rate(p, frozenset({(3.5, -0.5), (1, 4)})).marks_awarded == 2


def test_a_mispaired_rational_still_scores_nothing():
    p = _problem(
        "rat_pairs_wrong",
        frozenset({(sympy.Rational(7, 2), sympy.Rational(-1, 2)), (1, 4)}),
    )
    assert _rate(p, frozenset({(3.5, 4), (1, -0.5)})).marks_awarded == 0


def test_a_wrong_decimal_scores_nothing():
    """The widening is exactness-preserving, not a tolerance: 3.4 ≠ 7/2."""
    p = _problem("rat_wrong", frozenset({sympy.Rational(7, 2)}), marks=1)
    assert _rate(p, frozenset({3.4})).marks_awarded == 0


def test_a_truncated_recurring_decimal_scores_nothing():
    p = _problem("rat_recurring", frozenset({sympy.Rational(1, 3)}), marks=1)
    assert _rate(p, frozenset({0.33})).marks_awarded == 0


# --- wrong extras: each one costs a mark --------------------------------------


def test_a_wrong_extra_root_costs_a_mark():
    p = _problem("extra_root", frozenset({0, 3}))
    assert _rate(p, frozenset({0, 3, 5})).marks_awarded == 1
    assert _rate(p, frozenset({0, 3, 5, 6})).marks_awarded == 0


def test_a_wrong_root_in_place_of_a_right_one_costs_only_its_own_mark():
    p = _problem("swapped_root", frozenset({5, -8}))
    assert _rate(p, frozenset({5, 8})).marks_awarded == 1
    assert _rate(p, frozenset({5, 8, 9})).marks_awarded == 0


def test_extras_never_take_the_marks_below_zero():
    p = _problem("extra_floor", frozenset({0, 3}))
    assert _rate(p, frozenset({0, 4, 5, 6})).marks_awarded == 0
    assert _rate(p, frozenset({0, 3})).marks_awarded == 2
