"""In-scope predicates (F1) for the problems in
``content.problems.hyperbola_properties``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.hyperbola_properties import hyperbola_properties
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(hyperbola_properties)
def hyperbola_properties_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the equation ``f(x) = a/(x - m) + q`` (m = -p). Every sub-part is
    well-posed only if, re-derived from ``a, p, q`` alone (not the stored answers):

    - ``a`` is a positive perfect square — the closest point A = (-p+√a, q+√a) is a
      lattice point (4.5), and A is a genuine distance-minimiser (``u⁴ = a²`` gives
      the real ``u = √a`` iff ``a`` is a square);
    - ``q ≠ 0`` and ``q | a`` — the 4.4 region is one non-empty half-open interval
      with an *integer* x-intercept ``C = -a/q - p``: ``f ≤ 0`` on ``[C, m)`` for
      ``q > 0``, its mirror ``f ≥ 0`` on ``(m, C]`` for ``q < 0``;
    - ``q + √a ≠ 0`` — A is off the x-axis, so it does not collide with C;
    - ``p ≠ 0`` — M = (m, q) is off the y-axis (4.1);
    - ``A_x = -p + √a ≠ 0`` — A is off the y-axis, so under the y-axis reflection
      (4.6) A′ ≠ A and ``AA′ = 2|A_x| ≠ 0``, and A does not collide with D;
    - ``C ≠ 0`` — the x-intercept is off the y-axis (distinct from the y-intercept D).
    """
    p = instance.params
    a, pp, q = p["a"], p["p"], p["q"]
    reasons: list[str] = []

    if a <= 0:
        reasons.append(f"a = {a} ≤ 0: hyperbola opens the wrong way for this archetype")
        return reasons
    r = int(math.isqrt(a))
    if r * r != a:
        reasons.append(f"a = {a} is not a perfect square: A is not a lattice point")
    if q == 0:
        reasons.append("q = 0: the x-axis is an asymptote, so f has no x-intercept C")
    elif a % q != 0:
        reasons.append(f"q = {q} does not divide a = {a}: x-intercept is non-integer")
    elif q + r == 0:
        reasons.append(f"A_y = q+√a = {q + r}: A on the x-axis ⇒ A = C")
    if pp == 0:
        reasons.append("p = 0: asymptote intersection M lies on the y-axis")
    a_x = -pp + r
    if a_x == 0:
        reasons.append(f"A_x = -p+√a = {a_x}: A on the y-axis ⇒ AA′ = 0 and A = D")
    if q != 0:
        c_x = sympy.Rational(-a, q) - pp
        if c_x == 0:
            reasons.append("x-intercept C = 0: C coincides with the y-axis / D")
    return reasons
