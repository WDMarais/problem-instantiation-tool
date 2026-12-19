"""In-scope predicates (F1) for the problems in
``content.problems.cuboid_spheres_left``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.cuboid_spheres_left import cuboid_spheres_left
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cuboid_spheres_left)
def cuboid_spheres_left_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a metal cuboid's volume and the sides of its base, then a count
    of spheres and their radius. The tutee finds the height, then the metal left
    over. In scope when the base is whole centimetres 4 to 15 each way and the
    height they leave a whole number 2 to 12; the radius 0.20 to 0.99 cm to 2
    decimal places; the count a multiple of ten from 10; and the spheres take less
    than the whole cuboid — checked in fractions and floats, independently of the
    generator."""
    p = instance.params
    reasons = []
    for name in ("volume", "length", "width", "count"):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
    if reasons:
        return reasons
    for name in ("length", "width"):
        if not 4 <= p[name] <= 15:
            reasons.append(f"base side {name} = {p[name]} outside 4 to 15 cm")
    height = Fraction(p["volume"], p["length"] * p["width"])
    if height.denominator != 1 or not 2 <= height <= 12:
        reasons.append(f"height {height} is not a whole number from 2 to 12 cm")
    radius = Fraction(str(p["radius"]))
    if (radius * 100).denominator != 1:
        reasons.append(f"radius {radius} is not to 2 decimal places")
    elif not Fraction(20, 100) <= radius <= Fraction(99, 100):
        reasons.append(f"radius {float(radius)} outside 0.20 to 0.99 cm")
    if p["count"] < 10 or p["count"] % 10:
        reasons.append(f"count {p['count']} is not a multiple of ten from 10")
    used = p["count"] * 4 / 3 * math.pi * float(radius) ** 3
    if used >= p["volume"]:
        reasons.append(f"the spheres take {used:.1f} cm³ of {p['volume']}: none left")
    return reasons
