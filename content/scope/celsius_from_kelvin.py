"""In-scope predicate (F1) for ``content.problems.celsius_from_kelvin``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.celsius_from_kelvin import celsius_from_kelvin
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's temperatures in kelvin, least and most, whole numbers;
# written apart from the generator's grids
_RANGES = {
    "balloon": (180, 330),
    "freezer": (248, 263),
    "oven": (393, 523),
    "liquid nitrogen": (63, 77),
    "Mars": (150, 290),
}


@in_scope_of(celsius_from_kelvin)
def celsius_from_kelvin_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a setting and a temperature in kelvin. The tutee gives it in
    °C. In scope when the setting is one of the five and the temperature is a
    whole number of kelvin in its range (a freezer: 248 to 263 K, and so on) —
    checked independently of the generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    least, most = _RANGES[p["setting"]]
    k = p["kelvin"]
    if not isinstance(k, int) or not least <= k <= most:
        return [f"{p['setting']}: {k!r} K is not a whole number from {least} to {most}"]
    return []
