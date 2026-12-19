"""In-scope predicates (F1) for the problems in
``content.problems.exponential_inverse``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.exponential_inverse import exponential_inverse
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(exponential_inverse)
def exponential_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: A(ax, ay), the f–g intersection, and B(0, by), the y-intercept of
    ``f(x) = p^x + q``. Re-deriving from those two points alone, the archetype is
    well-posed only when:

    - ``q = by - 1`` and ``p^ax = ay - q`` give a base that is an integer ``p ≥ 2``
      (A right of the y-axis, f increasing) or a unit fraction ``p = 1/n``, ``n ≥ 2``
      (A left of it, f decreasing) — so ``ay - q`` must be a perfect ``|ax|``-th
      power ``n^|ax|``, 6.1 has an exact answer, and 6.2's range is ``y > q``;
    - ``ay ≠ 0`` — g = mx + c is not horizontal, so g⁻¹ exists (6.3/6.4);
    - ``ax ≠ by`` — g's two points, A and the swapped B(by, 0), have distinct x, so
      the slope ``m = ay/(ax - by)`` is defined.
    """
    p = instance.params
    ax, ay, by = p["ax"], p["ay"], p["by"]
    reasons: list[str] = []

    if ay == 0:
        reasons.append("ay = 0: g is horizontal, so g⁻¹ does not exist")
    if ax == by:
        reasons.append(f"ax = by = {ax}: g's two points share an x, slope undefined")

    q = by - 1
    power = ay - q  # must equal n^|ax|, for p = n (ax > 0) or p = 1/n (ax < 0)
    if power < 2 or ax == 0:
        reasons.append(f"p^ax = ay - q = {power}: no valid exponential base")
    else:
        k = abs(ax)
        root = round(power ** (1.0 / k))
        if not any(n**k == power for n in (root - 1, root, root + 1) if n >= 2):
            kind = "an integer" if ax > 0 else "a unit fraction"
            reasons.append(
                f"p^ax = {power} is not a perfect {k}-th power: p is not {kind}"
            )
    return reasons
