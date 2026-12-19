"""
``nested_radical_equation`` (2025 November P1 1.1.5): √(a√(1/x) + q) = 1/√x.

The generator's answers are never trusted: a and q are read off the printed
equation, squared twice in x by hand here to q²x² − (2q + a²)x + 1 = 0, its
roots found by the quadratic formula, and each checked against the printed
equation in exact arithmetic; exactly one must hold, and it is the answer. The
memo's standard-form line must be that quadratic. Every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways. Numbers
only.
"""

import re

import pytest
import sympy

from content.problems.nested_radical_equation import (
    ROOTS,
    nested_radical_equation,
    solve,
    source_params,
)
from content.scope.nested_radical_equation import nested_radical_equation_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.algebra import template_nested_radical_equation

_SEEDS = range(200)
_ID = nested_radical_equation.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: nested_radical_equation}))


def _read(params):
    shown = template_nested_radical_equation(params).display_math
    m = re.match(r"\\sqrt\{(\d*)\\sqrt\{\\dfrac\{1\}\{x\}\} \+ (\d+)\}", shown)
    return int(m.group(1) or 1), int(m.group(2))


def _holds(x, a, q):
    lhs = sympy.sqrt(a * sympy.sqrt(1 / x) + q)
    return sympy.simplify(lhs - 1 / sympy.sqrt(x)) == 0


def _solve(params):
    """(the quadratic's coefficients, the one root that holds)."""
    a, q = _read(params)
    A, B, C = q * q, -(2 * q + a * a), 1
    disc = sympy.Integer(B * B - 4 * A * C)
    roots = {(-B + sign * sympy.sqrt(disc)) / (2 * A) for sign in (1, -1)}
    held = [x for x in roots if x > 0 and _holds(x, a, q)]
    assert len(held) == 1, held
    return (A, B, C), held[0]


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        (A, B, _), x = _solve(p)
        assert x == p["x"], seed
        steps = template_nested_radical_equation(p).worked_steps
        assert rf"{A}x^{{2}} - {-B}x + 1 = 0" in steps, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 1.1.5 (numbers only): a = 1, q = 2; 4x² − 5x + 1 = 0;
    # x = 1/4, x = 1 rejected
    p = source_params()
    assert _read(p) == (1, 2)
    assert _solve(p) == ((4, -5, 1), sympy.Rational(1, 4))
    assert p["rejected"] == 1


def test_every_root_is_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["r"] for p in ps} == set(ROOTS)
    assert {p["a"] for p in ps} >= {1, 2, 3}


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        r = _rate(inst, inst.params["x"])
        assert r.marks_awarded == r.marks_possible == 1, seed


def test_a_four_place_decimal_earns_the_mark():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        x = round(float(inst.params["x"]), 4)
        assert _rate(inst, x).marks_awarded == 1, seed


def test_the_extraneous_root_loses_the_mark():
    inst = _eng().instantiate(_ID, seed=0)
    assert _rate(inst, inst.params["rejected"]).marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert nested_radical_equation_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


def _source():
    return _with(_eng().instantiate(_ID, seed=0), **source_params())


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"a": 0}, "at least 1"),
        # u² − u − 3 = 0: u = (1 + √13)/2, so x is not 1/n²
        ({"q": 3}, "not whole"),
        ({"x": sympy.Rational(1, 9)}, "stored x"),
        ({"rejected": sympy.Rational(1, 4)}, "stored rejected"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_equation(changes, why):
    reasons = nested_radical_equation_in_scope(_with(_source(), **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_passes_a_wider_draw():
    p = solve(9, 4)  # a = 5, q = 36
    assert nested_radical_equation_in_scope(_with(_source(), **p)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_nested_radical_equation
