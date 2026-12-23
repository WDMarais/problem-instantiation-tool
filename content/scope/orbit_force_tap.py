"""In-scope predicate (F1) for ``content.problems.orbit_force_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.orbit_force_tap import ORBITS, orbit_force_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the four directions, each as a unit vector in the orbit's frame (inward
# radial, along the motion); circular motion needs a force (-1, 0): inward,
# perpendicular to the motion. Written again here
_DIRECTION = {
    "towards the centre of the orbit": (-1, 0),
    "away from the centre of the orbit": (1, 0),
    "in the direction it is moving": (0, 1),
    "opposite to the direction it is moving": (0, -1),
}
_CENTRIPETAL = (-1, 0)


@in_scope_of(orbit_force_tap)
def orbit_force_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: something in a circular orbit and four directions. The tutee
    picks the direction of the force on it. In scope when the orbit is a known
    one, the four directions are offered once each, and only the one towards the
    centre is accepted."""
    if instance.params.get("orbit") not in ORBITS:
        return [f"no such orbit: {instance.params.get('orbit')!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one pick, got {len(blanks)}"]
    blank = blanks[0]
    problems = []
    if sorted(blank["options"]) != sorted(_DIRECTION):
        problems.append(f"the four directions once each, got {blank['options']}")
    if blank.get("multi"):
        problems.append("one direction, not several")
    accepted = [_DIRECTION.get(a) for a in blank["accepted"]]
    if accepted != [_CENTRIPETAL]:
        problems.append(f"accepts {blank['accepted']}, not the one towards the centre")
    return problems
