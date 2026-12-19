"""In-scope predicates (F1) for the problems in
``content.problems.trig``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.trig import trig_special_angles
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# ── trigonometry family (ladder 9) ──────────────────────────────────────────────
#
# Eleven trig archetypes; three carry F1 surface. The special-angle evaluation is
# rejection-sampled toward an answer in ℚ[√2, √3] — a draw pairing a √2-term with a
# √3-term yields √6, out of Gr10 scope — so it is gated on the *presented* expression.
# The two "solve" archetypes (R-form and its graph twin) construct backward toward a
# solvable equation |k| < R; a draw with k ≥ R leaves the 'two solutions' ask with none,
# so both are gated on R re-derived from the shown coefficients (these two were wired in
# an earlier pass and are gated here for the first time).
#
# The other eight are forward reads with no F1 surface: cast-ratios (a proper-quadrant
# point always gives defined ratios in lowest terms), trig_equation (domain β ∈ [0°,
# 90°/n] forces nβ ∈ [0°, 90°] where each ratio is monotonic, so the tabulated answer is
# unique), and the amplitude / range / decreasing / match / find_R / find_φ read-offs.

_TRIG_FN = {
    "sin": sympy.sin,
    "cos": sympy.cos,
    "tan": sympy.tan,
    "cosec": lambda a: 1 / sympy.sin(a),
    "cot": lambda a: sympy.cos(a) / sympy.sin(a),
}


def _nice_surd(expr: sympy.Basic) -> bool:
    """True iff expr is real, finite, and its only surds are √2 and/or √3."""
    if not expr.is_real or expr.is_infinite:
        return False
    for pw in expr.atoms(sympy.Pow):
        if pw.exp == sympy.Rational(1, 2) and pw.base not in (
            sympy.Integer(2),
            sympy.Integer(3),
        ):
            return False
    return True


@in_scope_of(trig_special_angles)
def trig_special_angles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a two-term special-angle expression f₁(θ₁) OP f₂(θ₂), asked to
    evaluate in exact form. Gr10 scope keeps the answer in ℚ[√2, √3] — a √2-term times a
    √3-term produces √6, out of scope. Re-evaluate the *shown* functions and angles from
    scratch and flag any answer carrying a surd other than √2/√3, or a trivially-zero
    result."""
    p = instance.params
    reasons: list[str] = []
    v1 = _TRIG_FN[p["func1"]](sympy.pi * p["angle1"] / 180)
    v2 = _TRIG_FN[p["func2"]](sympy.pi * p["angle2"] / 180)
    op = p["op"]
    if op == "+":
        result = v1 + v2
    elif op == "-":
        result = v1 - v2
    elif op == "*":
        result = v1 * v2
    else:
        result = v1 / v2
    result = sympy.simplify(result)

    label = f"{p['func1']}{p['angle1']}° {op} {p['func2']}{p['angle2']}°"
    if result == 0:
        reasons.append(
            f"{label} = 0: a trivially-zero result, not a genuine exact-form evaluation"
        )
        return reasons
    if not _nice_surd(result):
        reasons.append(
            f"{label} = {result} carries a surd beyond √2/√3 (e.g. √6): out of Gr10 "
            "exact-form scope"
        )
    return reasons
