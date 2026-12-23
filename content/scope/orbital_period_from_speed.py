"""In-scope predicate (F1) for ``content.problems.orbital_period_from_speed``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.orbital_period_from_speed import orbital_period_from_speed
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's central GM (m³/s²), radius range (km), how many of the speed's
# unit one m/s is, and the second unit's divisor, written apart from the
# generator's settings
_ORBITS = {
    "planet": (1.32712440018e20, 5.00e7, 4.50e9, 3.6, 8760),
    "moon of Jupiter": (1.266865319e17, 1.28e5, 1.88e6, 3.6, 24),
    "satellite of the Earth": (3.986004418e14, 6.58e3, 4.22e4, 0.001, 60),
}


@in_scope_of(orbital_period_from_speed)
def orbital_period_from_speed_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: what orbits what, the orbit's radius (km) and speed, each to
    3 sf. The tutee shows the period. In scope when the setting is one of the
    three, the radius is in its range with three figures, the speed is that of
    a circular orbit of that radius about its central body, to 3 sf, and the
    carried step divides by the setting's own unit count — checked independently
    of the generator."""
    p = instance.params
    if p["setting"] not in _ORBITS:
        return [f"setting {p['setting']!r} is not one of {sorted(_ORBITS)}"]
    gm, least, most, per_m_s, units_per = _ORBITS[p["setting"]]
    reasons = []
    r = p["r"]
    if not isinstance(r, int) or not least <= r <= most:
        reasons.append(f"{p['setting']}: radius {r!r} km, not {least:g} to {most:g}")
    elif r % 10 ** (len(str(r)) - 3):
        reasons.append(f"radius {r} km has more than three figures")
    if p["units_per"] != units_per:
        reasons.append(f"{p['setting']}: divides by {p['units_per']}, not {units_per}")
    if reasons:
        return reasons
    v = float(p["v"])
    circular = (gm / (r * 1000)) ** 0.5 * per_m_s
    unit = 10.0 ** (len(str(int(circular))) - 3)  # the third figure's place (≥ 1)
    if abs(v - circular) > unit / 2 + 1e-9 * circular:
        reasons.append(f"speed {v} is not {circular:.4g}, the orbit's, to 3 sf")
    return reasons
