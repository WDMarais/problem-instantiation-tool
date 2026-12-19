"""
``derivative_split_quotient`` (2025 November P1 8.2.2) — numbers only.

The generator's answers are never trusted: the printed quotient is parsed back off
the card and differentiated as a quotient with sympy, and the memo's split and
derivative lines are parsed and checked against it. Every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways.
"""

import random
import re
import types

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.problems.derivative_split_quotient import _gen, derivative_split_quotient
from content.scope.derivative_split_quotient import derivative_split_quotient_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.calculus import (
    template_derivative_split_quotient as template,
)

_SEEDS = range(200)
_ID = derivative_split_quotient.id
_x = sympy.Symbol("x")


def _all():
    eng = Engine(registry=InMemoryRegistry({_ID: derivative_split_quotient}))
    return [(s, eng.instantiate(_ID, seed=s)) for s in _SEEDS]


def _expr(tex: str) -> sympy.Expr:
    """A power-form LaTeX sum ("4x - 2x^{-3}") parsed back."""
    tex = re.sub(r"\^\{(-?\d+)\}", r"**(\1)", tex)
    return parse_expr(
        tex, {"x": _x}, standard_transformations + (implicit_multiplication,)
    )


def _printed(card) -> sympy.Expr:
    m = re.fullmatch(r"y = \\dfrac\{(.*)\}\{(.*)\}", card.display_math)
    assert m, card.display_math
    return _expr(m[1]) / _expr(m[2])


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        y = _printed(template(p))
        assert sympy.simplify(sympy.diff(y, _x) - p["derivative"]) == 0, seed


def test_the_memo_lines_are_the_split_and_its_derivative():
    for seed, inst in _all():
        card = template(inst.params)
        y = _printed(card)
        split = _expr(card.worked_steps[0].removeprefix("y = "))
        assert sympy.simplify(split - y) == 0, seed
        # the split really is split: no term left with x in a denominator
        for term in sympy.Add.make_args(split):
            coef, _ = term.as_coeff_exponent(_x)
            assert not coef.has(_x), (seed, term)
        assert len(card.worked_steps) == 3, seed  # the same shape on every draw
        assert card.worked_steps[1].startswith(r"\dfrac{dy}{dx} = "), seed
        der = _expr(card.worked_steps[-1].removeprefix("= "))
        assert sympy.simplify(der - sympy.diff(y, _x)) == 0, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q8.2.2: y = (2x⁴ + 1)/x², split 2x² + x⁻², dy/dx 4x − 2x⁻³
    p = _gen(_Picker(m=2, exponents=[0, 4], a=2, b=1))
    card = template(p)
    assert card.display_math == r"y = \dfrac{2x^{4} + 1}{x^{2}}"
    assert card.worked_steps[0] == "y = 2x^{2} + x^{-2}"
    assert card.worked_steps[1] == r"\dfrac{dy}{dx} = 2(2)x^{1} + 1(-2)x^{-3}"
    assert card.worked_steps[-1] == "= 4x - 2x^{-3}"


class _Picker(random.Random):
    """A Random returning chosen values: choice() for m, a, b; sample() for p, q."""

    def __init__(self, m, exponents, a, b):
        super().__init__(0)
        self._choices = iter([m, a, b])
        self._exponents = exponents

    def choice(self, seq):
        return next(self._choices)

    def sample(self, population, k):
        return list(self._exponents)


def test_a_constant_term_differentiates_to_zero_in_the_power_rule_line():
    for seed, inst in _all():
        p = inst.params
        rule = template(p).worked_steps[1].removeprefix(r"\dfrac{dy}{dx} = ")
        has_zero = "0" in rule.split(" + ")
        assert has_zero == (p["m"] in (p["p"], p["q"])), seed


def test_draws_reach_negative_powers_and_plain_polynomials():
    ps = [inst.params for _, inst in _all()]
    assert any(p["q"] < p["m"] for p in ps)
    assert any(p["q"] > p["m"] for p in ps)
    assert any(p["constant_term"] for p in ps)


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_the_derivative_carries_both_marks_and_a_slip_none():
    for _, inst in _all()[:30]:
        d = inst.params["derivative"]
        assert _rate(inst, d).marks_awarded == 2
        assert _rate(inst, d + _x).marks_awarded == 0


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert derivative_split_quotient_in_scope(inst) == [], seed


def _fake(**over):
    base = {
        "a": 2,
        "b": 1,
        "p": 4,
        "q": 0,
        "m": 2,
        "derivative": 4 * _x - 2 * _x**-3,
    }
    return types.SimpleNamespace(params=base | over)


def test_predicate_accepts_the_source():
    assert derivative_split_quotient_in_scope(_fake()) == []


def test_predicate_rejects_one_term_and_a_wrong_derivative():
    assert derivative_split_quotient_in_scope(_fake(b=0))
    assert derivative_split_quotient_in_scope(_fake(q=4))
    assert derivative_split_quotient_in_scope(_fake(m=0))
    assert derivative_split_quotient_in_scope(_fake(derivative=4 * _x))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template
