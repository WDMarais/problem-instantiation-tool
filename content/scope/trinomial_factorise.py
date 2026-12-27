"""In-scope predicate (F1) for ``content.problems.trinomial_factorise``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.trinomial_factorise import trinomial_factorise
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(trinomial_factorise)
def trinomial_factorise_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax² + bx + c. The tutee factorises it. Reads a, b and c only. In
    scope when a > 1, no term is missing, the terms share no factor, b² − 4ac is a
    perfect square (so the brackets have whole coefficients) and ac is small enough to
    search by hand."""
    a, b, c = (instance.params[k] for k in "abc")
    if not all(isinstance(v, int) for v in (a, b, c)):
        return [f"a, b, c = {a!r}, {b!r}, {c!r} are not all integers"]
    reasons: list[str] = []
    if a <= 1:
        reasons.append(f"a = {a}: not above 1")
    if b == 0 or c == 0:
        reasons.append(f"b = {b}, c = {c}: a term is missing")
    common = math.gcd(a, b, c)
    if common != 1:
        reasons.append(f"the terms share the factor {common}")
    disc = b * b - 4 * a * c
    if disc < 0 or math.isqrt(disc) ** 2 != disc:
        reasons.append(f"b² − 4ac = {disc} is not a perfect square: no whole brackets")
    if abs(a * c) > 120:
        reasons.append(f"ac = {a * c}: more than 120 in size")
    return reasons
