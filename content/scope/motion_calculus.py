"""In-scope predicates (F1) for the problems in
``content.problems.motion_calculus``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.motion_calculus import motion_calculus
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(motion_calculus)
def motion_calculus_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: displacement s(t) = α·t³ + β·t² + γ·t + δ, asked for the *maximum*
    velocity. v(t) = 3α·t² + 2β·t + γ; its stationary point (a(t) = 6α·t + 2β = 0) is a
    maximum only when the parabola opens downward, i.e. 3α < 0, and lands in the
    physical domain t > 0. Re-derive t* = −β/(3α) and flag α ≥ 0 (the stationary
    velocity is a minimum, so 'maximum velocity' is wrong) and t* ≤ 0 (outside
    t ≥ 0)."""
    p = instance.params
    alpha, beta = p["alpha"], p["beta"]
    reasons: list[str] = []

    if alpha >= 0:
        reasons.append(
            f"α={alpha} ≥ 0: velocity v=3α·t²+… opens upward, its turning point is a "
            "minimum — 'maximum velocity' is wrong"
        )
        return reasons

    t_star = sympy.Rational(-beta, 3 * alpha)
    if t_star <= 0:
        reasons.append(
            f"time of maximum velocity t*={t_star} ≤ 0: outside the physical domain t≥0"
        )
        return reasons
    if t_star != p["t_max"]:
        reasons.append(f"recovered time t*={t_star} disagrees with stored {p['t_max']}")
    return reasons
