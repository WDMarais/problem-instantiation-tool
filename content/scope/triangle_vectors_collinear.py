"""In-scope predicates (F1) for the problems in
``content.problems.triangle_vectors_collinear``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.triangle_vectors_collinear import triangle_vectors_collinear
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(triangle_vectors_collinear)
def triangle_vectors_collinear_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: triangle OAB with OA = a and OB = b, M on OB with OM : MB
    given and N on AB with BN : NA given, then MQ along MN extended. The tutee
    finds AN and MN and shows Q is on OA extended. In scope when each ratio is two
    whole numbers 1 to 5 in lowest terms, and the line MN meets OA's line beyond
    A: with M a fraction s of the way up OB and N a fraction t of the way from B
    to A, that is s + t > 1 (at s + t = 1, MN is parallel to OA) — checked
    independently of the generator."""
    p = instance.params
    reasons = []
    for name in ("om", "mb", "bn", "na"):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 5:
            reasons.append(f"{name} = {v!r} is not a whole number 1 to 5")
    if reasons:
        return reasons
    for x, y in (("om", "mb"), ("bn", "na")):
        if math.gcd(p[x], p[y]) != 1:
            reasons.append(f"{x} : {y} = {p[x]} : {p[y]} is not in lowest terms")
    s = Fraction(p["om"], p["om"] + p["mb"])
    t = Fraction(p["bn"], p["bn"] + p["na"])
    if s + t <= 1:
        reasons.append(f"MN does not meet OA beyond A (s + t = {s + t})")
    return reasons
