"""In-scope predicates (F1) for the problems in
``content.problems.monic_factorise``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.monic_factorise import problem as monic_factorise
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_MONIC_ROOT_BOUND = 8  # monic_factorise draws roots in [-8, 8]


@in_scope_of(monic_factorise)
def monic_factorise_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: x² + bx + c. Read b, c only — NOT root1/root2.

    Re-derive the roots from the presented coefficients and demand they are real,
    rational, integer, distinct-or-repeated within band, with b, c non-degenerate.
    """
    p = instance.params
    b, c = p["b"], p["c"]
    reasons: list[str] = []

    if b == 0:
        reasons.append("b == 0: difference-of-squares case, excluded by this generator")
    if c == 0:
        reasons.append("c == 0: trivial zero root, excluded by this generator")

    disc = b * b - 4 * c
    if disc < 0:
        reasons.append(f"discriminant b²−4c = {disc} < 0: complex roots (out of scope)")
        return reasons  # can't reason about root band on complex roots

    root_disc = math.isqrt(disc)
    if root_disc * root_disc != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: irrational roots")
        return reasons
    if (-b + root_disc) % 2 != 0:
        reasons.append(f"(-b ± √disc) is odd: roots are non-integer for b={b}, c={c}")
        return reasons

    r1 = (-b + root_disc) // 2
    r2 = (-b - root_disc) // 2
    for r in (r1, r2):
        if abs(r) > _MONIC_ROOT_BOUND:
            reasons.append(f"root {r} exceeds magnitude bound {_MONIC_ROOT_BOUND}")
    return reasons
