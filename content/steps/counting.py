"""
Steps on arrangements, as an op catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

Distinct objects in a line. Counts are exact integers and probabilities exact
rationals. An op takes a move's resolved inputs as keyword arguments and returns
one value per result.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op


class NoRoomError(ValueError):
    """Two objects with ``gap`` others between them need ``gap + 2`` places, more
    than the line has."""


def arrangements(n: int) -> sympy.Integer:
    """n distinct objects in a line: n!."""
    return sympy.factorial(n)


def pair_positions(n: int, gap: int) -> int:
    """Where a pair with exactly ``gap`` places between them can sit in a line of
    n: the pair and the gap fill ``gap + 2`` places, so the first of the pair stands
    in places 1 to n − gap − 1."""
    if gap + 2 > n:
        raise NoRoomError(f"a gap of {gap} needs {gap + 2} places; the line has {n}")
    return n - gap - 1


def favourable(positions: int, n: int) -> sympy.Integer:
    """The pair's positions, × 2 for the pair's order, × (n − 2)! for the rest."""
    return positions * 2 * sympy.factorial(n - 2)


def probability(event: int, total: int) -> sympy.Rational:
    """n(E) / n(S), exact."""
    return sympy.Rational(event, total)


OPS: dict[str, Op] = {
    "arrangements": lambda n: (arrangements(n),),
    "pair_positions": lambda n, gap: (pair_positions(n, gap),),
    "favourable": lambda positions, n: (favourable(positions, n),),
    "probability": lambda event, total: (probability(event, total),),
}
