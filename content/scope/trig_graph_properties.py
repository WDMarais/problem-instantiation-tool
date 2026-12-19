"""In-scope predicates (F1) for the problems in
``content.problems.trig_graph_properties``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.trig_graph_properties import trig_graph_solve
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(trig_graph_solve)
def trig_graph_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a·sin(nx) − b·cos(nx) = k on [0°, 360°/n], asked for the two
    solutions. Written as R·sin(nx − φ) = k with R = √(a² + b²), solutions exist only
    when |k| < R. Re-derive R from the shown a, b and flag k ≥ R, where the line k does
    not cut the wave twice and the 'two solutions' ask is wrong."""
    p = instance.params
    a, b, k = p["a"], p["b"], p["k"]
    reasons: list[str] = []
    r_squared = a**2 + b**2
    if k**2 >= r_squared:
        reasons.append(
            f"k={k} ≥ R=√{r_squared}: |k| ≥ amplitude, a·sin(nx)−b·cos(nx)=k has no "
            "two solutions in the shown domain"
        )
    return reasons
