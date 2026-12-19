"""In-scope predicates (F1) for the problems in
``content.problems.fraction_equation_cross_multiply``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.fraction_equation_cross_multiply import (
    fraction_equation_cross_multiply,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(fraction_equation_cross_multiply)
def fraction_equation_cross_multiply_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a y/(b y + c) = p/q. The tutee clears both denominators and solves
    the linear equation left. In scope when a and b are 2 to 9, c is a nonzero
    integer from −9 to 9, p/q is a proper fraction in lowest terms with q from 2 to
    9, and the letter does not cancel (qa ≠ pb), so there is one solution —
    checked independently of the generator."""
    a, b, c, p, q = (instance.params[k] for k in ("a", "b", "c", "p", "q"))
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (a, b, c, p, q)):
        reasons.append(
            f"a, b, c, p, q = {a!r}, {b!r}, {c!r}, {p!r}, {q!r} not integers"
        )
        return reasons
    if not 2 <= a <= 9:
        reasons.append(f"a = {a} outside [2, 9]")
    if not 2 <= b <= 9:
        reasons.append(f"b = {b} outside [2, 9]")
    if c == 0 or abs(c) > 9:
        reasons.append(f"c = {c} is not a nonzero integer in [-9, 9]")
    if not (2 <= q <= 9 and 1 <= p < q):
        reasons.append(f"p/q = {p}/{q} is not proper with q in [2, 9]")
    elif math.gcd(p, q) != 1:
        reasons.append(f"p/q = {p}/{q} is not in lowest terms")
    if q * a == p * b:
        reasons.append(f"q·a = p·b = {q * a}: the letter cancels, no solution")
    return reasons
