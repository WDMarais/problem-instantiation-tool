"""
Steps on a two-stage tree diagram, as an op catalogue (``OPS``) the problem models'
moves name (``problem_instantiation_tool.model``).

A branch's partner carries the rest of the probability; a path's probability is the
product of its branches; outcomes reached by more than one path add. Probabilities
are exact rationals.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op


class NotAProbabilityError(TypeError):
    """A branch value that is not an exact rational."""


def _exact(x) -> sympy.Rational:
    r = exact(x)
    if not r.is_Rational:
        raise NotAProbabilityError(f"{x!r} is not an exact rational")
    return r


def complement(p) -> sympy.Rational:
    """The other branch at a fork: 1 − p."""
    return 1 - _exact(p)


def path(first, second) -> sympy.Rational:
    """Along a path, the branches multiply."""
    return _exact(first) * _exact(second)


def either(one, other) -> sympy.Rational:
    """Two paths to the same outcome add (they cannot both happen)."""
    return _exact(one) + _exact(other)


def expected(n, p) -> sympy.Rational:
    """Over n independent trials, an event of chance p is expected n·p times."""
    return _exact(n) * _exact(p)


OPS: dict[str, Op] = {
    "complement": lambda p: (complement(p),),
    "path": lambda first, second: (path(first, second),),
    "either": lambda one, other: (either(one, other),),
    "expected": lambda n, p: (expected(n, p),),
}
