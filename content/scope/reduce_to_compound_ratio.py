"""In-scope predicates (F1) for the problems in
``content.problems.reduce_to_compound_ratio``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.reduce_to_compound_ratio import reduce_to_compound_ratio
from content.scope import in_scope_of
from content.scope._shared import _CAC_FN
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(reduce_to_compound_ratio)
def reduce_to_compound_ratio_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sum of two products of ratios to simplify without a calculator,
    then a double angle in terms of p. The tutee reduces each factor and reads off
    a compound-angle expansion. In scope when every printed angle is past 90° and
    off the axes (each factor is a reduction), the printed sum equals f(θ) for an
    acute θ that is not a multiple of 15° (else p is a known value), and the
    double angle asked for is 2θ — checked numerically from the printed numbers,
    independently of the generator."""
    p = instance.params
    reasons = []
    for fn, phi in p["factors"]:
        if phi <= 90 or phi % 90 == 0:
            reasons.append(f"{fn} {phi}° needs no reduction or lies on an axis")
    (f1, a1), (f2, a2), (f3, a3), (f4, a4) = p["factors"]

    def val(fn, deg):
        return _CAC_FN[fn](math.radians(deg))

    total = val(f1, a1) * val(f2, a2) + p["printed_sign"] * val(f3, a3) * val(f4, a4)
    theta = p["theta"]
    if not 0 < theta < 90 or theta % 15 == 0:
        reasons.append(f"θ = {theta}° is not acute, or is special")
    if not math.isclose(total, val(p["f"], theta), abs_tol=1e-12):
        reasons.append(f"the expression is {total:.6f}, not {p['f']} {theta}°")
    if p["target_latex"] != rf"\{p['target']} {2 * theta}^\circ":
        reasons.append(f"6.1.2 asks {p['target_latex']}, not a ratio of 2θ")
    return reasons
