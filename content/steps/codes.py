"""
Steps for counting codes slot by slot, as an op catalogue (``OPS``) the problem
models' moves name (``problem_instantiation_tool.model``).

A code is a row of slots, each filled from a pool. By the counting principle the
number of codes is the product of each slot's options. A rule on a slot (a
letter it may not take, a kind of digit it must be) is counted first; a slot
that may not repeat an earlier symbol then has one option fewer than its pool.
"""

from __future__ import annotations

import math

import sympy

from problem_instantiation_tool.model import Op

DIGITS = tuple(range(10))
_PRIMES = (2, 3, 5, 7)


class NoOptionsError(ValueError):
    """A slot was left with no symbol it may take."""


class UnknownDigitRuleError(ValueError):
    """A digit rule this catalogue does not know."""


def _options(n: int) -> int:
    if n <= 0:
        raise NoOptionsError(f"{n} options for a slot")
    return n


def without(pool: int, removed) -> int:
    """A pool's size once the listed symbols are taken out of it."""
    return _options(int(pool) - len(removed))


def one_fewer(pool: int) -> int:
    """A slot that may not repeat the symbol already used from its pool."""
    return _options(int(pool) - 1)


def digits_that(rule: str, k: int) -> tuple[int, ...]:
    """The digits a rule allows: 'odd', 'even', 'prime' or 'more_than' k."""
    tests = {
        "odd": lambda d: d % 2 == 1,
        "even": lambda d: d % 2 == 0,
        "prime": lambda d: d in _PRIMES,
        "more_than": lambda d: d > k,
    }
    if rule not in tests:
        raise UnknownDigitRuleError(rule)
    return tuple(d for d in DIGITS if tests[rule](d))


def slot_count(*options: int) -> int:
    """The counting principle: one choice per slot, multiplied."""
    return math.prod(int(o) for o in options)


def pct_increase(old: int, new: int) -> sympy.Rational:
    """By what percentage ``new`` exceeds ``old``, exact."""
    return sympy.Rational(int(new) - int(old), int(old)) * 100


OPS: dict[str, Op] = {
    "without": lambda pool, removed: (without(pool, removed),),
    "one_fewer": lambda pool: (one_fewer(pool),),
    "digits_that": lambda rule, k: (_options(len(digits_that(rule, k))),),
    "slot_count": lambda options: (slot_count(*options),),
    "pct_increase": lambda old, new: (pct_increase(old, new),),
}
