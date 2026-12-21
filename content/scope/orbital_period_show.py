"""In-scope predicate (F1) for ``content.problems.orbital_period_show``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.orbital_period_show import orbital_period_show
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# The Sun's GM, m³/s², written here apart from the generator's copy
_GM = 1.32712440018e20


@in_scope_of(orbital_period_show)
def orbital_period_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a planet's orbital radius (km) and speed (km/h), each to 3 sf.
    The tutee shows the period. In scope when the radius is 5.00 × 10⁷ to
    4.50 × 10⁹ km with three figures, and the speed is that of a circular orbit
    of that radius about the Sun, to 3 sf (within half a unit of its third
    figure) — checked independently of the generator."""
    p = instance.params
    reasons = []
    r = p["r"]
    if not isinstance(r, int) or not 5 * 10**7 <= r <= 45 * 10**8:
        reasons.append(f"radius {r!r} km, not 5.00 × 10⁷ to 4.50 × 10⁹")
    elif r % 10 ** (len(str(r)) - 3):
        reasons.append(f"radius {r} km has more than three figures")
    if reasons:
        return reasons
    v = float(p["v"])
    circular = (_GM / (r * 1000)) ** 0.5 * 3.6
    unit = 10 ** (len(str(int(circular))) - 3)  # the third figure's place
    if abs(v - circular) > unit / 2 + 1e-9 * circular:
        reasons.append(f"speed {v} km/h is not {circular:.4g}, the orbit's, to 3 sf")
    return reasons
