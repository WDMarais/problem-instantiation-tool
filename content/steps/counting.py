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


def ordered_block(n: int) -> sympy.Integer:
    """Two of n kept side by side in a fixed order: one unit, so n − 1 units in a
    line, (n − 1)!."""
    return sympy.factorial(n - 1)


def ordered_gap_positions(n: int, at_least: int) -> int:
    """The places (i, j), i before j, with at least ``at_least`` others between:
    i = 1 leaves n − at_least − 1 places for j, i = 2 one fewer, down to 1, so
    the triangular number of n − at_least − 1."""
    if at_least + 2 > n:
        raise NoRoomError(
            f"a gap of {at_least} needs {at_least + 2} places; the line has {n}"
        )
    top = n - at_least - 1
    return top * (top + 1) // 2


def ordered_favourable(positions: int, n: int) -> sympy.Integer:
    """The pair's ordered places, × (n − 2)! for the rest (no × 2: the order is
    fixed)."""
    return positions * sympy.factorial(n - 2)


def probability(event: int, total: int) -> sympy.Rational:
    """n(E) / n(S), exact."""
    return sympy.Rational(event, total)


OPS: dict[str, Op] = {
    "arrangements": lambda n: (arrangements(n),),
    "pair_positions": lambda n, gap: (pair_positions(n, gap),),
    "favourable": lambda positions, n: (favourable(positions, n),),
    "probability": lambda event, total: (probability(event, total),),
    "ordered_block": lambda n: (ordered_block(n),),
    "ordered_gap_positions": lambda n, at_least: (ordered_gap_positions(n, at_least),),
    "ordered_favourable": lambda positions, n: (ordered_favourable(positions, n),),
}
