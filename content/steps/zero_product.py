"""
Steps for reading the roots off a factorised equation k·(x − m)(x − n) = 0, as an
op catalogue (``OPS``) the problem models' moves name.

The zero-product rule: a product is 0 only when one of its factors is. The
constant k is never 0, so only the two linear factors can be; each one set to 0
gives a root, and the roots together are the answer. Values are exact.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op

X = sympy.Symbol("x")


class ZeroFactorError(ValueError):
    """A constant factor of 0: the equation holds for every x, so it has no roots
    to read off."""


def factor(root) -> sympy.Expr:
    """The linear factor x − root (just x when the root is 0)."""
    return X - exact(root)


def nonzero(k) -> sympy.Expr:
    """The constant factor, checked: k ≠ 0, so it cannot make the product 0."""
    if exact(k) == 0:
        raise ZeroFactorError("the constant factor is 0")
    return exact(k)


def zero_of(f) -> sympy.Expr:
    """The x that makes the linear factor f zero: f = 0, solved."""
    (root,) = sympy.solve(f, X)
    return root


def each_zero(factors) -> frozenset:
    """Each linear factor set to 0 and solved: the roots as a set (one, when a
    factor is repeated)."""
    return frozenset(zero_of(f) for f in factors)


def either(first, second) -> frozenset:
    """x = first or x = second: the roots as a set (one, when they agree)."""
    return frozenset({first, second})


OPS: dict[str, Op] = {
    "nonzero": lambda k: (nonzero(k),),
    "zero_of": lambda f: (zero_of(f),),
    "each_zero": lambda factors: (each_zero(factors),),
    "either": lambda first, second: (either(first, second),),
}
