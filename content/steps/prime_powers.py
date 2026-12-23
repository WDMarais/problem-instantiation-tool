"""
Steps on an equation between sums of powers of two different primes, as an op
catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

One side is p^(m+hi) ± p^(m+lo), the other q^(n+hi) ± q^(n+lo). Each side factors as
its lower power times a bracket, b^(hi − lo) ± 1, and each bracket is a power of the
other side's prime. Values are exact integers. An op takes a move's resolved inputs
as keyword arguments and returns one value per result.
"""

from __future__ import annotations

from problem_instantiation_tool.model import Op


class NotAPowerError(ValueError):
    """``exact_power`` was given a value that is not a whole power of the prime."""


def bracket(base: int, hi: int, lo: int, sign: int) -> int:
    """b^(v+hi) ± b^(v+lo) = b^(v+lo)·(b^(hi − lo) ± 1): the bracket's value."""
    return base ** (hi - lo) + sign


def exact_power(value: int, prime: int) -> int:
    """The j with prime^j = value (j = 0 for 1)."""
    if value < 1:  # 0 divides by the prime for ever; no power of a prime is ≤ 0
        raise NotAPowerError(f"{value} is not a power of {prime}")
    j, rest = 0, value
    while rest % prime == 0:
        rest //= prime
        j += 1
    if rest != 1:
        raise NotAPowerError(f"{value} is not a power of {prime}")
    return j


def exponent(power: int, offset: int) -> int:
    """p^(v+offset)·q^j = q^(…)·p^power: two different primes, so the powers of p
    agree, v + offset = power."""
    return power - offset


OPS: dict[str, Op] = {
    "bracket": lambda base, hi, lo, sign: (bracket(base, hi, lo, sign),),
    "exact_power": lambda value, prime: (exact_power(value, prime),),
    "exponent": lambda power, offset: (exponent(power, offset),),
    "pair": lambda m, n: ((m, n),),
    "add": lambda a, b: (a + b,),
}
