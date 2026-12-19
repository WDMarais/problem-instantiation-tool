"""In-scope predicates (F1) for the problems in
``content.problems.cubic_level_model``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_level_model import cubic_level_model
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubic_level_model)
def cubic_level_model_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: V(t) = a·t²(t − q) + c on 0 ≤ t ≤ q, a volume, and which way it
    turns and changes fastest. The tutee expands, solves V′ = 0 rejecting the
    start, and solves V″ = 0. In scope when V′ = 0 has one root inside the
    interval, a whole day, at which V is the extreme the card names over the
    whole interval, V″ = 0 is a whole day inside it, and V stays positive."""
    p = instance.params
    t = sympy.Symbol("t")
    a, q, c = p["a"], p["q"], p["c"]
    reasons: list[str] = []
    v = a * t**2 * (t - q) + c
    vp = sympy.diff(v, t)
    inside = [r for r in sympy.solve(vp, t) if 0 < r < q]
    if len(inside) != 1 or not inside[0].is_integer:
        reasons.append(f"V′ = 0 gives {inside} inside the interval, not one whole day")
        return reasons
    (te,) = inside
    ends = (v.subs(t, 0), v.subs(t, q))
    least = v.subs(t, te) < min(ends)
    word = p["extreme_word"]
    if (word == "least") != least or (word == "greatest") == least:
        reasons.append(f"V({te}) is not the {word} volume on the interval")
    (tf,) = sympy.solve(sympy.diff(vp, t), t)
    if not (tf.is_integer and 0 < tf < q):
        reasons.append(f"V″ = 0 at t = {tf}, not a whole day inside the interval")
    if min(v.subs(t, te), *ends) <= 0:
        reasons.append("V is not positive on the interval: not a volume")
    return reasons
