"""In-scope predicates (F1) for the problems in
``content.problems.nested_radical_equation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.nested_radical_equation import nested_radical_equation
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(nested_radical_equation)
def nested_radical_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: √(a√(1/x) + q) = 1/√x, to solve. Worked here from the printed
    a and q, not the draw: put u = √(1/x) > 0, so √(au + q) = u; squaring gives
    u² − au − q = 0, and each root is kept only when it is positive and
    √(au + q) = u holds exactly. In scope when a and q are whole numbers at least
    1, exactly one root survives (the equation has one solution), the squared
    equation has a second root to reject, and the stored x and rejected x are
    1/u² for the kept and the rejected root."""
    p = instance.params
    a, q = p["a"], p["q"]
    if not (isinstance(a, int) and isinstance(q, int) and a >= 1 and q >= 1):
        return [f"a = {a!r}, q = {q!r}: want whole numbers, each at least 1"]
    u = sympy.Symbol("u")
    roots = sympy.solve(u**2 - a * u - q, u)
    kept = [
        t for t in roots if t > 0 and sympy.simplify(sympy.sqrt(a * t + q) - t) == 0
    ]
    other = [t for t in roots if t not in kept]
    out = []
    if len(kept) != 1:
        return [f"{len(kept)} solutions survive, not one"]
    if len(other) != 1:
        out.append("the squared equation leaves no root to reject")
    elif not other[0].is_rational:
        out.append(f"the rejected root {other[0]} is not rational")
    if not kept[0].is_integer:
        out.append(f"√(1/x) = {kept[0]} is not whole, so x is not 1/n²")
    if 1 / kept[0] ** 2 != p["x"]:
        out.append(f"stored x {p['x']}, expected {1 / kept[0] ** 2}")
    if other and 1 / other[0] ** 2 != p["rejected"]:
        out.append(f"stored rejected {p['rejected']}, expected {1 / other[0] ** 2}")
    return out
