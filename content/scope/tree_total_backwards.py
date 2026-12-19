"""In-scope predicates (F1) for the problems in
``content.problems.tree_total_backwards``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.tree_total_backwards import tree_total_backwards
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(tree_total_backwards)
def tree_total_backwards_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: N people, a first-stage chance r, one conditional t times the
    other, and the total chance q. The tutee sums the two branch products to q,
    solves for the smaller conditional and scales it to a count. In scope when r
    and q are strictly between 0 and 1, t ≥ 2, both conditionals are probabilities
    and the count asked is whole — solved here by sympy.solve on the printed
    equation, independently of the generator's division."""
    g = instance.params
    r, t, q, n = g["r"], g["t"], g["q"], g["n_people"]
    if not (0 < r < 1 and 0 < q < 1):
        return [f"r = {r}, q = {q}: a chance is not strictly between 0 and 1"]
    if not (isinstance(t, int) and t >= 2):
        return [f"t = {t} is not a whole multiple of at least 2"]
    if g["day"] not in ("yes", "no"):
        return [f"day = {g['day']!r} is neither branch"]
    x = sympy.Symbol("x")
    (sol,) = sympy.solve(sympy.Eq(r * (t * x) + (1 - r) * x, q), x)
    reasons = []
    if not 0 < t * sol <= 1:
        reasons.append(f"the larger conditional {t * sol} is not a probability")
    count = (t * sol if g["day"] == "yes" else sol) * n
    if not count.is_integer:
        reasons.append(f"the count {count} out of {n} is not whole")
    if g["x"] != sol:
        reasons.append(f"stored x {g['x']} ≠ {sol}")
    if g["count"] != count:
        reasons.append(f"stored count {g['count']} ≠ {count}")
    return reasons
