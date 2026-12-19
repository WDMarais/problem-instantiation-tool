"""In-scope predicates (F1) for the problems in
``content.problems.parabola_inverse``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parabola_inverse import parabola_inverse
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parabola_inverse)
def parabola_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = ax². The tutee finds f′ from first principles, restricts
    the domain, and finds f⁻¹ on the branch asked for. In scope when a is a nonzero
    whole number, the branch is f⁻¹ ≤ 0 or f⁻¹ ≥ 0, f′ is 2ax, and the stored f⁻¹
    undoes f (f(f⁻¹(x)) = x) with the branch's sign at x = a, where |f⁻¹| = 1 —
    checked here by substitution, independently of the generator."""
    g = instance.params
    a, branch = g["a"], g["branch"]
    if not isinstance(a, int) or isinstance(a, bool) or a == 0:
        return [f"a = {a!r} is not a nonzero whole number"]
    if branch not in ("le", "ge"):
        return [f"the branch {branch!r} is not f⁻¹ ≤ 0 or f⁻¹ ≥ 0"]
    x = sympy.Symbol("x")
    reasons = []
    if sympy.expand(g["derivative"] - 2 * a * x) != 0:
        reasons.append(f"f′ = {g['derivative']} is not {2 * a}x")
    inv = g["inverse"]
    if sympy.simplify(a * inv**2 - x) != 0:
        reasons.append(f"f⁻¹ = {inv} does not undo f")
    if inv.subs(x, a) != (-1 if branch == "le" else 1):
        reasons.append(f"f⁻¹ = {inv} is not on the branch {branch}")
    return reasons
