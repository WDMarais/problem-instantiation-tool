"""Whether two expressions are the same: the cheap answers come first, and never
change what ``simplify`` alone would have said."""

import pytest
import sympy

from problem_instantiation_tool import verifier
from problem_instantiation_tool.verifier import _differ_at_a_sample, _sympy_equal

x, y = sympy.symbols("x y")
n = sympy.Symbol("n", integer=True)
below = sympy.Symbol("b", negative=True)

SAME = [
    ((x - 1) ** 2 - 4, x**2 - 2 * x - 3),
    (3 / (x - 2) + 1, (x + 1) / (x - 2)),
    (2 ** (x + 1), 2 * 2**x),
    (sympy.sin(x) ** 2 + sympy.cos(x) ** 2, sympy.Integer(1)),
    (sympy.cos(sympy.pi * n), (-1) ** n),  # only for a whole n
    (sympy.sqrt(below**2), -below),  # only for a negative b
    (sympy.sqrt(3 + 2 * sympy.sqrt(2)), 1 + sympy.sqrt(2)),
    ("7/2", 3.5),
]
DIFFERENT = [
    (2 * x + 3, 2 * x + 5),
    (x**2, 2 * x),  # equal at 2 and at 0
    (2 ** (x + 1), 3 * 2**x),
    (x + y, x - y),
    (sympy.sqrt(2), sympy.Rational(141421356, 10**8)),
    (sympy.log(x) / sympy.log(3), sympy.log(2 * x) / sympy.log(3)),
    (sympy.log(-x), sympy.log(x)),  # no real value at the samples
]


@pytest.mark.parametrize("a, b", SAME)
def test_equal_expressions_are_the_same(a, b):
    assert _sympy_equal(a, b) and _sympy_equal(b, a)


@pytest.mark.parametrize("a, b", DIFFERENT)
def test_different_expressions_are_not(a, b):
    assert not _sympy_equal(a, b) and not _sympy_equal(b, a)


def test_a_wrong_answer_is_settled_without_simplify(monkeypatch):
    calls = []
    monkeypatch.setattr(verifier.sympy, "simplify", lambda e: calls.append(e) or e)
    # with simplify, over 12 seconds
    slow = 1 / ((x + 1) ** 10 + 2**x) + 1 / ((x + 3) ** 10 + 3**x)
    assert not _sympy_equal(slow + sympy.log((x - 5) ** 10 + 1), sympy.log(x))
    assert not calls


@pytest.mark.parametrize(
    "a, b",
    [
        (1 / (x - sympy.Rational(37, 13)), x),  # no value at the sample
        (x, x + sympy.Rational(1, 10**20)),  # too close to call
        (sympy.Symbol("local_max"), sympy.Symbol("local_max")),
        (sympy.Interval(0, 1), x),
    ],
)
def test_no_clear_difference_is_left_to_the_exact_comparison(a, b):
    assert not _differ_at_a_sample(a, b)
