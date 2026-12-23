"""In-scope predicate (F1) for ``content.problems.pressure_on_area``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.pressure_on_area import pressure_on_area
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's force (N) and area (its own unit) as (least, most, step),
# written apart from the generator's grids
_RANGES = {
    "shoes": ((300, 900, 1), ("150", "600", "1")),
    "skis": ((500, 1000, 10), ("0.25", "0.40", "0.01")),
    "car tyres": ((8000, 20_000, 100), ("600", "1000", "10")),
    "elephant": ((30_000, 60_000, 1000), ("0.30", "0.60", "0.01")),
    "drawing pin": ((10, 50, 1), ("0.010", "0.050", "0.001")),
}


def _on(x, least, most, step) -> bool:
    x = Fraction(str(x))
    least, most, step = Fraction(least), Fraction(most), Fraction(step)
    return least <= x <= most and ((x - least) / step).denominator == 1


@in_scope_of(pressure_on_area)
def pressure_on_area_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a setting, a force (N) and the area it acts on, in the
    setting's unit. The tutee finds the pressure in pascals. In scope when the
    setting is one of the five and both givens are on its grid (shoes: 300 to
    900 N on 150 to 600 cm², and so on) — checked independently of the
    generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    force, area = _RANGES[p["setting"]]
    reasons = []
    if not _on(p["weight"], *force):
        reasons.append(f"{p['setting']}: force {p['weight']} N, not on {force}")
    if not _on(p["area"], *area):
        reasons.append(f"{p['setting']}: area {p['area']}, not on {area}")
    return reasons
