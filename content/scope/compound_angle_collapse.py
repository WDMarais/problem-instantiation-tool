"""In-scope predicates (F1) for the problems in
``content.problems.compound_angle_collapse``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.compound_angle_collapse import compound_angle_collapse
from content.scope import in_scope_of
from content.scope._shared import _CAC_FN
from problem_instantiation_tool.schemas import ProblemInstance

# The exact values a student reads off the special-angle table, by function.
_CAC_SPECIAL = {
    "sin": (0.0, 0.5, math.sqrt(2) / 2, math.sqrt(3) / 2, 1.0),
    "cos": (0.0, 0.5, math.sqrt(2) / 2, math.sqrt(3) / 2, 1.0),
    "tan": (0.0, math.sqrt(3) / 3, 1.0, math.sqrt(3)),
}


def _cac_rhs(p: dict, x: float) -> float:
    a = math.radians(p["alpha"] + p["a_x_sign"] * x)
    b = math.radians(p["beta"] + p["b_x_sign"] * x)
    if p["outer"] == "sin":
        first, second = math.sin(a) * math.cos(b), math.cos(a) * math.sin(b)
        return first + p["form_sign"] * second
    first, second = math.cos(a) * math.cos(b), math.sin(a) * math.sin(b)
    return first - p["form_sign"] * second


@in_scope_of(compound_angle_collapse)
def compound_angle_collapse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k·g(x) equal to a compound-angle expansion over (α ± x) and
    (β ± x), on [0°; 360°]. The tutee collapses the expansion to one ratio of a
    constant angle, divides by k, and solves g(x) = a special value. In scope when
    x really cancels (the right-hand side does not move with x), the value g must
    take is one off the special-angle table, and the graded set is every whole
    degree that solves it — checked numerically from the printed angles,
    independently of the generator."""
    p = instance.params
    reasons = []
    c = _cac_rhs(p, 0.0)
    if any(not math.isclose(_cac_rhs(p, x), c, abs_tol=1e-9) for x in (23, 140, 301)):
        return ["x does not cancel: the right-hand side moves with x"]
    w = c / float(p["k"])
    if not any(math.isclose(abs(w), s, abs_tol=1e-9) for s in _CAC_SPECIAL[p["g"]]):
        reasons.append(f"{p['g']} x = {w:.4f} is not a special value")
    fn = _CAC_FN[p["g"]]
    found = {
        x
        for x in range(361)
        if not (p["g"] == "tan" and x % 180 == 90)
        and math.isclose(fn(math.radians(x)), w, abs_tol=1e-9)
    }
    graded = {int(s) for s in p["answer_solutions"]}
    if not found or graded != found:
        reasons.append(
            f"graded solutions {sorted(graded)}, but {sorted(found)} solve it"
        )
    return reasons
