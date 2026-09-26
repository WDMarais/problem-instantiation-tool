"""
``derivative_rules_rational_power`` — a quotient a/xⁿ and a root ᵍ√(xᵖ),
differentiated after rewriting both as powers.

The answer oracle is the power rule applied by hand to the drawn coefficients,
never ``sympy.diff``. The memo lines are hand-built rather than sympy-printed
(sympy folds x^(−2) back into a quotient), so they are checked by translating
them into sympy's own parser and comparing with the answer.
"""

import re

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.examples.derivative_rules import derivative_rules_rational_power
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS

_x = sympy.Symbol("x")
_ID = derivative_rules_rational_power.id


def _params(seeds):
    eng = Engine(registry=InMemoryRegistry({_ID: derivative_rules_rational_power}))
    return [eng.instantiate(_ID, seed=s).params for s in seeds]


def _from_power_latex(tex: str) -> sympy.Expr:
    """Read a power-form memo line (``- \\frac{15}{4}x^{\\frac{1}{4}}`` …)."""
    tex = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex)
    tex = tex.replace("^{", "**(").replace("}", ")").replace(" ", "")
    transforms = standard_transformations + (implicit_multiplication_application,)
    return parse_expr(tex, local_dict={"x": _x}, transformations=transforms)


def _hand_derivative(p):
    recip = p["a_recip"] * -p["n_recip"] * _x ** (-p["n_recip"] - 1)
    root = p["a_root"] * p["power"] * _x ** (p["power"] - 1)
    return recip + root


# --- generator correctness --------------------------------------------------


def test_derivative_matches_the_hand_power_rule():
    for seed, p in enumerate(_params(range(120))):
        assert sympy.simplify(p["derivative"] - _hand_derivative(p)) == 0, seed


def test_the_rewrite_line_is_the_function():
    for p in _params(range(120)):
        f = p["a_recip"] / _x ** p["n_recip"] + p["a_root"] * _x ** p["power"]
        rewrite = _from_power_latex(p["rewrite_latex"].removeprefix("f(x) = "))
        assert sympy.simplify(rewrite - f) == 0, p["rewrite_latex"]


def test_the_memo_derivative_is_the_answer():
    for p in _params(range(120)):
        memo = _from_power_latex(p["derivative_latex"])
        assert sympy.simplify(memo - p["derivative"]) == 0, p["derivative_latex"]


def test_the_question_prints_a_quotient_and_a_radical():
    for p in _params(range(120)):
        assert r"\frac{" in p["function_latex"] and r"\sqrt" in p["function_latex"]


def test_the_memo_lines_are_left_as_powers():
    """The rewrite is the hand-marked mark; a memo that printed the quotient or
    the radical back would not show it."""
    for p in _params(range(120)):
        for line in (p["rewrite_latex"], p["derivative_latex"]):
            assert r"\sqrt" not in line, line
            assert not re.search(r"\\frac\{[^{}]*\}\{x", line), line


# --- the kind-of-number widening --------------------------------------------


def test_the_power_is_never_a_half_or_whole():
    for p in _params(range(400)):
        assert p["power"].q in (2, 3, 4) and p["power"] != sympy.Rational(1, 2)


def test_cube_and_fourth_roots_both_appear():
    qs = {p["power"].q for p in _params(range(200))}
    assert qs == {2, 3, 4}


def test_the_pool_is_wide():
    assert len({p["variant"] for p in _params(range(400))}) >= 300


# --- verifier ---------------------------------------------------------------


def test_any_equal_form_scores_and_a_dropped_term_does_not():
    eng = Engine(registry=InMemoryRegistry({_ID: derivative_rules_rational_power}))
    inst = eng.instantiate(_ID, seed=4)
    p = inst.params

    def rate(ans):
        return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(ans)]))

    assert rate(p["derivative"]).marks_awarded == 3
    assert rate(_from_power_latex(p["derivative_latex"])).marks_awarded == 3
    only_root = p["a_root"] * p["power"] * _x ** (p["power"] - 1)
    assert rate(only_root).marks_awarded == 0


def test_the_card_shows_the_rewrite_then_the_derivative():
    entry = PROBLEMS[_ID]
    for p in _params(range(10)):
        card = entry.template(p)
        assert card.display_math == p["function_latex"]
        assert card.worked_steps == [
            p["rewrite_latex"],
            f"f'(x) = {p['derivative_latex']}",
        ]
