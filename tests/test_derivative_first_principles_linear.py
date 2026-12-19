"""
``derivative_first_principles_linear`` (2025 November P1 8.1) — numbers only.

The generator's answers are never trusted: the printed line is parsed back off the
card and its difference quotient's limit taken fresh with sympy. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import random
import types

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.problems.derivative_first_principles_linear import (
    _gen,
    derivative_first_principles_linear,
)
from content.scope.derivative_first_principles_linear import (
    derivative_first_principles_linear_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.calculus import (
    template_derivative_first_principles_linear as template,
)

_SEEDS = range(200)
_ID = derivative_first_principles_linear.id
_x, _h = sympy.symbols("x h")


def _all():
    eng = Engine(registry=InMemoryRegistry({_ID: derivative_first_principles_linear}))
    return [(s, eng.instantiate(_ID, seed=s)) for s in _SEEDS]


def _printed(card) -> sympy.Expr:
    rhs = card.display_math.removeprefix("f(x) = ")
    return parse_expr(
        rhs, {"x": _x}, standard_transformations + (implicit_multiplication,)
    )


def _solve(card):
    """(f(x+h) − f(x), f′(x)) from the printed f, by the definition."""
    f = _printed(card)
    numerator = sympy.expand(f.subs(_x, _x + _h) - f)
    return numerator, sympy.limit(numerator / _h, _h, 0)


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        numerator, derivative = _solve(template(p))
        assert sympy.simplify(numerator - p["difference"]) == 0, seed
        assert derivative == p["derivative"], seed
        assert _printed(template(p)).is_polynomial(_x), seed
        assert sympy.degree(_printed(template(p)), _x) == 1, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q8.1: f(x) = −2x + 3 gives −2h over h, f′(x) = −2
    card = template(_gen_with(b=-2, c=3))
    assert card.display_math == "f(x) = -2x + 3"
    numerator, derivative = _solve(card)
    assert numerator == -2 * _h and derivative == -2


def _gen_with(**over):
    """A draw with chosen coefficients, through the real generator's shape."""
    return _gen(_Picker([over["b"], over["c"]]))


class _Picker(random.Random):
    """A Random whose choice() returns the given values in turn."""

    def __init__(self, values):
        super().__init__(0)
        self._values = iter(values)

    def choice(self, seq):
        return next(self._values)


def test_the_memo_shows_every_line_of_the_definition():
    for _, inst in _all()[:40]:
        steps = template(inst.params).worked_steps
        assert len(steps) == 5
        assert steps[1].startswith("f(x+h) = ")
        assert r"\dfrac" in steps[3] and steps[3].endswith("h}{h}")
        assert steps[-1].endswith(f"= {inst.params['b']}")


def test_draws_reach_a_zero_constant_and_both_signs():
    ps = [inst.params for _, inst in _all()]
    assert any(p["c"] == 0 for p in ps)
    assert any(p["b"] > 0 for p in ps) and any(p["b"] < 0 for p in ps)


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_each_graded_line_carries_its_mark():
    for _, inst in _all()[:30]:
        p = inst.params
        assert _rate(inst, p["difference"], p["derivative"]).marks_awarded == 2
        # the power rule's answer alone, without the working: one mark, not two
        assert _rate(inst, p["derivative"], p["derivative"]).marks_awarded == 1
        assert _rate(inst, p["difference"], -p["derivative"]).marks_awarded == 1


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert derivative_first_principles_linear_in_scope(inst) == [], seed


def _fake(**over):
    base = {"b": -2, "c": 3, "difference": -2 * _h, "derivative": sympy.Integer(-2)}
    return types.SimpleNamespace(params=base | over)


def test_predicate_accepts_the_source():
    assert derivative_first_principles_linear_in_scope(_fake()) == []


def test_predicate_rejects_a_constant_and_wrong_answers():
    assert derivative_first_principles_linear_in_scope(_fake(b=0))
    assert derivative_first_principles_linear_in_scope(_fake(difference=-2 * _x))
    assert derivative_first_principles_linear_in_scope(_fake(derivative=2))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template
