"""
Steps on a three-set Venn diagram of counts, as an op catalogue (``OPS``) the
problem models' moves name (``problem_instantiation_tool.model``).

A set's total is the sum of its four regions: its own "only" region, the two
"these two only" regions it shares, and the centre. Knowing three of them gives
the fourth. Probabilities are counts over the whole, as exact rationals, and two
events are independent exactly when P(X and Y) = P(X) · P(Y).
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op


class NegativeRegionError(ValueError):
    """A region worked out from the counts came out below zero."""


def _region(n: int) -> int:
    if n < 0:
        raise NegativeRegionError(f"a region of {n}")
    return n


def rest_of_set(total: int, *known: int) -> int:
    """The region of a set not yet known: its total less the other three."""
    return _region(int(total) - sum(int(k) for k in known))


def count(*regions: int) -> int:
    """Regions taken together add."""
    return sum(int(r) for r in regions)


def probability(part: int, whole: int) -> sympy.Rational:
    """A count as a probability of the whole."""
    return sympy.Rational(int(part), int(whole))


def product(p, q) -> sympy.Rational:
    """P(X) · P(Y), what P(X and Y) would be if X and Y were independent."""
    return sympy.Rational(p) * sympy.Rational(q)


def verdict(both, product_) -> str:
    """'independent' when P(X and Y) = P(X) · P(Y), else 'not_independent'."""
    return "independent" if sympy.Rational(both) == product_ else "not_independent"


OPS: dict[str, Op] = {
    "rest_of_set": lambda total, known: (rest_of_set(total, *known),),
    "count": lambda regions: (count(*regions),),
    "probability": lambda part, whole: (probability(part, whole),),
    "product": lambda p, q: (product(p, q),),
    "verdict": lambda both, product: (verdict(both, product),),
}
