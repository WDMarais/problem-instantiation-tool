"""In-scope predicates (F1) for the problems in
``content.problems.rform_skills``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.rform_skills import rform_solve
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(rform_solve)
def rform_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: R·sin(x − φ) = k with R = √(a² + b²), asked for the two solutions in
    [0°, 360°]. Those exist only when |k| < R (arcsin(k/R) is defined and the line k
    cuts the wave twice). Re-derive R from the shown a, b and flag k ≥ R, where the
    equation has at most one solution — the 'two solutions' ask is wrong."""
    p = instance.params
    a, b, k = p["a"], p["b"], p["k"]
    reasons: list[str] = []
    r_squared = a**2 + b**2
    if k**2 >= r_squared:
        reasons.append(
            f"k={k} ≥ R=√{r_squared}: |k| ≥ amplitude, R·sin(x−φ)=k has no two "
            "solutions in [0°,360°]"
        )
    return reasons
