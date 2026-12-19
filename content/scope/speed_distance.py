"""In-scope predicates (F1) for the problems in
``content.problems.speed_distance``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.speed_distance import speed_distance
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(speed_distance)
def speed_distance_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the speed s′(t) alone. The tutee finds the greatest speed
    (s″ = 0), the time it stops (s′ = 0) and s rebuilt from s′ term by term with
    s(0) = 0. Re-deriving from s′ alone, the archetype is well-posed only when:

    - s′ is a quadratic in t with integer coefficients, opening down (a greatest
      speed);
    - its t² coefficient is a multiple of 3 and its t coefficient even, so s's
      coefficients are whole;
    - s′ ≥ 0 at the start and has exactly one positive zero, a whole time, so the
      particle moves one way until it stops;
    - s″ = 0 at a whole time inside the trip.
    """
    t = sympy.Symbol("t")
    v = instance.params["speed"]
    poly = sympy.Poly(v, t)
    coeffs = poly.all_coeffs()
    if poly.degree() != 2 or not all(c.is_integer for c in coeffs):
        return [f"s′ = {v} is not a quadratic with integer coefficients"]
    reasons: list[str] = []
    a2, a1, a0 = coeffs
    if a2 >= 0:
        reasons.append(f"s′ = {v} opens up: no greatest speed")
    if a2 % 3 or a1 % 2:
        reasons.append(f"s′ = {v}: s would have fractional coefficients")
    if a0 < 0:
        reasons.append(f"s′(0) = {a0} < 0: it moves the other way at the start")
    positive = [z for z in sympy.solve(v, t) if z.is_real and z > 0]
    if len(positive) != 1 or not positive[0].is_integer:
        reasons.append(f"s′ zeros at t > 0: {positive}, not one whole time")
        return reasons
    (stop,) = positive
    (peak,) = sympy.solve(sympy.diff(v, t), t)
    if not peak.is_integer or not 0 < peak < stop:
        reasons.append(f"s″ = 0 at t = {peak}, not a whole time inside (0; {stop})")
    return reasons
