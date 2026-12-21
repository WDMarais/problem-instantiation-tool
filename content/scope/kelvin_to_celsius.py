"""In-scope predicate (F1) for ``content.problems.kelvin_to_celsius``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.kelvin_to_celsius import kelvin_to_celsius
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(kelvin_to_celsius)
def kelvin_to_celsius_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an air temperature in kelvin. The tutee gives it in °C. In
    scope when it is a whole number of kelvin from 180 to 330, temperatures air
    has — checked independently of the generator."""
    k = instance.params["kelvin"]
    if not isinstance(k, int) or not 180 <= k <= 330:
        return [f"{k!r} K is not a whole number from 180 to 330"]
    return []
