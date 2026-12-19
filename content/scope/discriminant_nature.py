"""In-scope predicates (F1) for the problems in
``content.problems.discriminant_nature``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.discriminant_nature import discriminant_nature
from content.scope import in_scope_of
from content.scope._shared import _QUAD_AB_COEFF
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(discriminant_nature)
def discriminant_nature_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax²+bx+c=0. Recompute Δ and reclassify the nature from a, b, c, then
    confirm the stored discriminant value and nature label match."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    if abs(a) > _QUAD_AB_COEFF or a == 0:
        reasons.append(f"a={a} outside {{±1, ±2}}")
    disc = b * b - 4 * a * c
    if disc != p["discriminant"]:
        reasons.append(f"stored Δ={p['discriminant']} ≠ b²−4ac={disc}")
    if disc < 0:
        nature = "non_real"
    elif disc == 0:
        nature = "real_equal"
    else:
        root = math.isqrt(disc)
        nature = (
            "real_unequal_rational"
            if root * root == disc
            else "real_unequal_irrational"
        )
    if p["nature"] != nature:
        reasons.append(f"stored nature '{p['nature']}' ≠ Δ-classification '{nature}'")
    return reasons
