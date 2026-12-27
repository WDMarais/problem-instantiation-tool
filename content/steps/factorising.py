"""
Steps for factorising a quadratic, as an op catalogue (``OPS``) the problem models'
moves name.

A factorised quadratic is held as its constant ``k`` and its linear factors as a set:
2x² − 10x + 12 is k = 2 and {x − 2, x − 3}, and a repeated factor is in the set once.
Not as one expression: two expressions are the same value when their difference is 0,
so the quadratic copied off the page would pass for its own factorisation.

How a quadratic ax² + bx + c factorises is a different move by its shape, so each
shape is an op, which refuses the others: ``common_factor`` (c = 0),
``difference_of_squares`` (b = 0), and with all three terms ``monic_trinomial``
(a = 1), ``scaled_trinomial`` (a divides b and c, so that a monic one is left once it
is taken out) and ``trinomial`` (a ≠ 1 and nothing to take out: 2x² + 5x + 3).

The monic method, x² + bx + c = (x − m)(x − n), goes the long way round: m + n = −b
and mn = c are read off the coefficients, m and n found from them, and the brackets
written. m and n are held as a set, since either can be called m. On the way to them,
``factor_pairs`` lists the pairs to search, and ``signs_of_product`` with
``sign_case`` says which signs m and n have. Values are exact.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op

X = sympy.Symbol("x")

SAME, OPPOSITE = "same sign", "opposite signs"
BOTH_POSITIVE, BOTH_NEGATIVE = "both positive", "both negative"


class FactoriseShapeError(ValueError):
    """The quadratic is not the shape the op factorises: a trinomial op given a
    missing term or the wrong kind of a, or a quadratic with no x² term."""


class NotFactorisableError(ValueError):
    """The quadratic has no linear factors over the rationals."""


class NoSignCaseError(ValueError):
    """No two non-zero numbers have the signs asked for: a product of 0, two numbers
    of the same sign adding to 0, or a name that is neither ``SAME`` nor
    ``OPPOSITE``."""


class NoWholePairError(ValueError):
    """No two whole numbers have the product and the sum asked for."""


def _linear_factors(a, b, c) -> tuple[sympy.Expr, frozenset]:
    """ax² + bx + c as (k, its linear factors), the factors with whole coefficients
    and no common number left in them."""
    a, b, c = exact(a), exact(b), exact(c)
    if a == 0:
        raise FactoriseShapeError("no x² term")
    k, powers = sympy.factor_list(a * X**2 + b * X + c, X)
    if any(sympy.degree(f, X) != 1 for f, _ in powers):
        raise NotFactorisableError(f"{a}x² + {b}x + {c}")
    return k, frozenset(f for f, _ in powers)


def _three_terms(b, c) -> None:
    if exact(b) == 0 or exact(c) == 0:
        raise FactoriseShapeError(f"b = {b}, c = {c}: not three terms")


def monic_trinomial(a, b, c) -> tuple[sympy.Expr, frozenset]:
    """x² + bx + c with all three terms, as k = 1 and its brackets."""
    _three_terms(b, c)
    if exact(a) != 1:
        raise FactoriseShapeError(f"a = {a}: not monic")
    return _linear_factors(a, b, c)


def scaled_trinomial(a, b, c) -> tuple[sympy.Expr, frozenset]:
    """a(x² + ux + v), a ≠ 1, printed multiplied out: k = a and the brackets."""
    _three_terms(b, c)
    a, b, c = exact(a), exact(b), exact(c)
    if a in (0, 1) or not ((b / a).is_Integer and (c / a).is_Integer):
        raise FactoriseShapeError(f"{a}x² + {b}x + {c}: not a monic one times a")
    return _linear_factors(a, b, c)


def trinomial(a, b, c) -> frozenset:
    """ax² + bx + c, a > 1 and no number common to the three whole coefficients, as
    its brackets: 2x² + 5x + 3 is {x + 1, 2x + 3}."""
    _three_terms(b, c)
    a, b, c = exact(a), exact(b), exact(c)
    if not (a.is_Integer and b.is_Integer and c.is_Integer) or a <= 1:
        raise FactoriseShapeError(f"{a}x² + {b}x + {c}: not whole with a > 1")
    if sympy.igcd(a, b, c) != 1:
        raise FactoriseShapeError(f"{a}x² + {b}x + {c}: a common factor to take out")
    return _linear_factors(a, b, c)[1]


def common_factor(a, b) -> tuple[sympy.Expr, frozenset]:
    """ax² + bx with its common factor taken out, k·x(x − r): k, and x and the
    bracket."""
    if exact(b) == 0:
        raise FactoriseShapeError("ax² alone: nothing left to take a factor out of")
    return _linear_factors(a, b, 0)


def difference_of_squares(a, c) -> tuple[sympy.Expr, frozenset]:
    """ax² + c as k(x − r)(x + r): k and the two brackets."""
    if exact(c) == 0:
        raise FactoriseShapeError("ax² alone: no second square")
    return _linear_factors(a, 0, c)


def sum_and_product(b, c) -> tuple[sympy.Expr, sympy.Expr]:
    """m + n = −b and mn = c, from (x − m)(x − n) = x² − (m + n)x + mn."""
    return -exact(b), exact(c)


def factor_pairs(mn) -> frozenset:
    """Every pair of whole numbers (signs left off) whose product is |mn|, each pair a
    set, so 3 × 3 is {3}."""
    n = exact(mn)
    if not n.is_Integer or n == 0:
        raise NoWholePairError(f"product {n}: not a non-zero whole number")
    return frozenset(frozenset({d, abs(n) / d}) for d in sympy.divisors(n))


def signs_of_product(mn) -> str:
    """Whether m and n have the same sign (mn > 0) or opposite signs (mn < 0)."""
    product = exact(mn)
    if product == 0:
        raise NoSignCaseError("mn = 0: m or n is 0")
    return SAME if product > 0 else OPPOSITE


def sign_case(signs, m_plus_n) -> str:
    """The signs of m and n: two of the same sign have their sum's sign; for opposite
    signs the sum decides nothing."""
    if signs == OPPOSITE:
        return OPPOSITE
    total = exact(m_plus_n)
    if signs != SAME or total == 0:
        raise NoSignCaseError(f"{signs!r} with m + n = {total}")
    return BOTH_POSITIVE if total > 0 else BOTH_NEGATIVE


def m_and_n(mn, m_plus_n) -> frozenset:
    """The two whole numbers with product mn and sum m + n (one, when they are
    equal)."""
    product, total = exact(mn), exact(m_plus_n)
    found = sympy.roots(sympy.Poly(X**2 - total * X + product, X))
    if not found or not all(r.is_Integer for r in found):
        raise NoWholePairError(f"product {product}, sum {total}")
    return frozenset(found)


def brackets(pair) -> frozenset:
    """The brackets (x − m) and (x − n), once when m = n."""
    return frozenset(X - exact(r) for r in pair)


OPS: dict[str, Op] = {
    "monic_trinomial": monic_trinomial,
    "scaled_trinomial": scaled_trinomial,
    "trinomial": lambda a, b, c: (trinomial(a, b, c),),
    "common_factor": common_factor,
    "difference_of_squares": difference_of_squares,
    "sum_and_product": sum_and_product,
    "factor_pairs": lambda mn: (factor_pairs(mn),),
    "signs_of_product": lambda mn: (signs_of_product(mn),),
    "sign_case": lambda signs, m_plus_n: (sign_case(signs, m_plus_n),),
    "m_and_n": lambda mn, m_plus_n: (m_and_n(mn, m_plus_n),),
    "brackets": lambda pair: (brackets(pair),),
}
