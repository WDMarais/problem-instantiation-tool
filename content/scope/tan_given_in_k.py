"""In-scope predicates (F1) for the problems in
``content.problems.tan_given_in_k``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.tan_given_in_k import DENOMINATORS as _TGK_DENOMINATORS
from content.problems.tan_given_in_k import tan_given_in_k
from content.scope import in_scope_of
from content.scope._shared import _CAC_FN
from problem_instantiation_tool.schemas import ProblemInstance


def _tgk_denominator(latex: str, half: float) -> float:
    """The quotient's printed denominator, evaluated at the half angle (degrees)
    from its LaTeX."""
    text = latex.replace(r"\sin^2 {a}", "*sin(a)**2").replace(
        r"\cos^2 {a}", "*cos(a)**2"
    )
    a = sympy.Symbol("a")
    return float(sympy.sympify(text).subs(a, sympy.rad(half)))


@in_scope_of(tan_given_in_k)
def tan_given_in_k_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: tan θ = k for a whole θ, then a co-function of 90° − θ, a
    quotient 2 sin a cos a over a disguised ±2 cos θ (a = θ/2), and sin |2θ − 90°|,
    each in terms of k. The tutee builds the k-1 triangle and uses the
    co-function, double-angle and compound-angle rules. In scope when θ is acute
    and not special (k would be known), a is whole, the three printed angles
    differ and none is 0°, and each answer, at k = tan θ, equals its ratio
    computed in floats from the printed angles — independently of the generator."""
    p = instance.params
    reasons = []
    theta, half = p["theta"], p["half"]
    if not 0 < theta < 90 or theta % 15 == 0:
        reasons.append(f"θ = {theta}° is not acute, or tan θ is a known value")
    if 2 * half != theta:
        reasons.append(f"the half angle {half}° is not θ/2")
    angles = {theta, p["cof_angle"], p["comp_angle"]}
    if len(angles) < 3 or 0 in angles:
        reasons.append(f"the printed angles {sorted(angles)} repeat or include 0°")
    k = math.tan(math.radians(theta))
    den = _tgk_denominator(_TGK_DENOMINATORS[p["den_form"]][0], half)
    h = math.radians(half)
    want = {
        "ans_cof": _CAC_FN[p["cof_fn"]](math.radians(p["cof_angle"])),
        "ans_quot": 2 * math.sin(h) * math.cos(h) / den,
        "ans_comp": math.sin(math.radians(p["comp_angle"])),
    }
    for key, value in want.items():
        got = float(sympy.sympify(p[key]).subs(sympy.Symbol("k"), k))
        if not math.isclose(got, value, abs_tol=1e-12):
            reasons.append(f"{key} is {got:.9f} at k = tan θ, not {value:.9f}")
        if sympy.sympify(p[key]).free_symbols != {sympy.Symbol("k")}:
            reasons.append(f"{key} is not written in terms of k")
    return reasons
