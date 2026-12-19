"""In-scope predicates (F1) for the problems in
``content.problems.prism_equilateral_surface``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.prism_equilateral_surface import prism_equilateral_surface
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(prism_equilateral_surface)
def prism_equilateral_surface_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a prism's length and the side of its equilateral cross-section.
    The tutee finds the total surface area. In scope when the side is a whole
    number of centimetres from 2 to 15 and the length from 5 to 40 — checked
    independently of the generator."""
    p = instance.params
    reasons = []
    for name, lo, hi in (("side", 2, 15), ("length", 5, 40)):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
        elif not lo <= v <= hi:
            reasons.append(f"{name} = {v} outside {lo} to {hi} cm")
    return reasons
