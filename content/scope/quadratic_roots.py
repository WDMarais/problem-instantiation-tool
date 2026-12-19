"""In-scope predicates (F1) for the problems in
``content.problems.quadratic_roots``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.quadratic_roots import problem as quadratic_factor
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_QUAD_ROOT_BOUND = 10  # quadratic_factor draws roots in [-10, 10]
_QUAD_COEFF_RANGE = (1, 3)  # ... leading_coeff in [1, 3]


@in_scope_of(quadratic_factor)
def quadratic_factor_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: ax² + bx + c = 0, built from roots the student must
    recover by factorising. Check band and integrality of those roots and the
    leading coefficient — b and c follow from them, so bounding them bounds the
    printed coefficients too."""
    p = instance.params
    reasons: list[str] = []

    for key in ("root1", "root2"):
        r = p[key]
        if int(r) != r:
            reasons.append(f"{key}={r} is not an integer")
        elif abs(r) > _QUAD_ROOT_BOUND:
            reasons.append(f"{key}={r} exceeds magnitude bound {_QUAD_ROOT_BOUND}")

    a = p["leading_coeff"]
    lo, hi = _QUAD_COEFF_RANGE
    if not (lo <= a <= hi):
        reasons.append(f"leading_coeff={a} outside [{lo}, {hi}]")
    return reasons
