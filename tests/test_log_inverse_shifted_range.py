"""
``log_inverse_shifted_range`` (2025 November P1 Q4): f(x) = log_{1/n} x through
(P ; t), its inverse, and the y-values of f⁻¹ moved right.

The generator's answers are never trusted: n, P, the shift d and the bound x_from
are read off the printed card. t comes from n^(−t) = P in floats, rounded and
checked back exactly. f⁻¹ is checked by composing it with f. h's y-values are
found by walking h along x > x_from, not from the memo's h(x_from). Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import math
import re

import pytest
import sympy

from content.problems.log_inverse_shifted_range import (
    BASES,
    LEFT_OF_SHIFT,
    SHIFTS,
    log_inverse_shifted_range,
    solve,
    source_params,
)
from content.scope.log_inverse_shifted_range import log_inverse_shifted_range_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.functions import template_log_inverse_shifted_range

_SEEDS = range(200)
_ID = log_inverse_shifted_range.id
X = sympy.Symbol("x")


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: log_inverse_shifted_range}))


def _read(params):
    """(n, P, d, x_from) as the card prints them."""
    card = template_log_inverse_shifted_range(params)
    n = int(
        re.fullmatch(
            r"f\(x\) = \\log_\{\\frac\{1\}\{(\d+)\}\} x", card.display_math
        ).group(1)
    )
    big_p = int(re.search(r"\$\((\d+);\\ t\)\$", card.instruction).group(1))
    last = card.subparts[5].instruction
    d = int(re.search(r"translated (\d+) units?", last).group(1))
    x_from = int(re.search(r"\$x > (-?\d+)\$", last).group(1))
    return n, big_p, d, x_from


def _solve(params):
    """(t, f⁻¹, h's y-values for x > x_from) from the printed numbers."""
    n, big_p, d, x_from = _read(params)
    t = round(-math.log(big_p) / math.log(n))
    assert sympy.Rational(1, n) ** t == big_p
    inverse = n ** (-X)
    for v in range(-3, 4):  # log_{1/n}(n^(−v)) = v
        assert (
            sympy.simplify(sympy.log(inverse.subs(X, v), sympy.Rational(1, n)) - v) == 0
        )

    def h(x):
        return n ** (-(x - d))

    ys = [h(x_from + 10 ** (-e)) for e in range(1, 8)] + [
        h(x_from + s) for s in range(1, 200)
    ]
    assert all(a > b for a, b in zip(ys[7:], ys[8:]))  # falling
    top = round(max(ys))
    assert top == h(x_from) and min(ys) > 0
    return t, inverse, sympy.Interval.open(0, top)


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        t, inverse, rng = _solve(p)
        assert t == p["t"], seed
        assert sympy.simplify(inverse - p["inverse"]) == 0, seed
        assert rng == p["shifted_range"], seed
        assert tuple(p["A"]) == (1, 0) and p["asymptote"] == 0, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q4 (numbers only): base 1/3, (3 ; t); t = −1; A(1 ; 0);
    # f⁻¹ = (1/3)^x; y = 0; h 5 right, x > 4; 0 < y < 3
    p = source_params()
    assert _read(p) == (3, 3, 5, 4)
    t, inverse, rng = _solve(p)
    assert (t, rng) == (-1, sympy.Interval.open(0, 3))
    assert sympy.simplify(inverse - sympy.Rational(1, 3) ** X) == 0


def test_every_choice_is_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(400)]
    assert {p["n"] for p in ps} == set(BASES)
    assert {p["k"] for p in ps} == {1, 2, 3}
    assert {p["d"] for p in ps} == set(SHIFTS)
    assert {p["j"] for p in ps} == set(LEFT_OF_SHIFT)


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def _answers(p):
    return [p["t"], p["A"], p["inverse"], p["asymptote"], p["shifted_range"]]


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        r = _rate(inst, *_answers(inst.params))
        assert r.marks_awarded == r.marks_possible == 6, seed


def test_the_inverse_as_a_negative_power_earns_the_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[2] = p["n"] ** (-X)
    assert _rate(inst, *answers).marks_awarded == 6


def test_the_log_base_unflipped_loses_the_inverse_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[2] = p["n"] ** X  # the base n, not 1/n
    assert _rate(inst, *answers).marks_awarded == 5


def test_a_closed_end_loses_the_range():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[4] = sympy.Interval.Lopen(0, p["top"])
    assert _rate(inst, *answers).marks_awarded == 4


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert log_inverse_shifted_range_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


def _source():
    return _with(_eng().instantiate(_ID, seed=0), **source_params())


def test_the_predicate_passes_the_source():
    assert log_inverse_shifted_range_in_scope(_source()) == []


def test_the_predicate_passes_a_wider_draw():
    p = solve(7, 2, 9, 3)  # 49 off the window, but well-posed
    assert log_inverse_shifted_range_in_scope(_with(_source(), **p)) == []


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"n": 1}, "not a unit fraction"),
        ({"P": 6}, "not a whole power"),
        ({"P": 1}, "not a whole power"),  # t = 0: the point is A
        ({"t": -2}, "stored t"),
        ({"A": (0, 1)}, "stored A"),
        ({"inverse": 3**X}, "stored inverse"),
        ({"asymptote": 1}, "stored asymptote"),
        ({"x_from": 6}, "not whole"),  # h(6) = 1/3: right of the shift
        ({"shifted_range": sympy.Interval.open(0, 9)}, "stored shifted_range"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(changes, why):
    reasons = log_inverse_shifted_range_in_scope(_with(_source(), **changes))
    assert any(why in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_log_inverse_shifted_range
