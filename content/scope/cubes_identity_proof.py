"""In-scope predicates (F1) for the problems in
``content.problems.cubes_identity_proof``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.cubes_identity_proof import cubes_identity_proof
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubes_identity_proof)
def cubes_identity_proof_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: tan(base° ± x) times 1 − cos²x (or 1 − sin²x) plus the other
    square, to be proved equal to a factored sum or difference of cubes over
    ±cos x or sin x. The tutee reduces the tan, swaps the Pythagorean square,
    writes one fraction and factors the cubes. In scope when the base is a whole
    number of quarter turns in [0°; 540°], the argument is not a bare + x, the
    square printed matches the ratio the reduction leaves (1 − cos²x with tan x,
    1 − sin²x with 1/tan x, so the fraction clears), and the two printed sides
    agree in floats at points away from the asymptotes — computed from the
    printed angle and the printed right side, independently of the generator.
    The variable is x, θ, α or β."""
    p = instance.params
    reasons = []
    base, sign, eps, left = p["base"], p["sign"], p["eps"], p["left"]
    if p["letter"] not in ("x", "theta", "alpha", "beta"):
        reasons.append(f"the variable {p['letter']!r} is not x, θ, α or β")
    if base % 90 or not 0 <= base <= 540:
        reasons.append(f"tan({base}° ± x) is not a quarter-turn reduction in range")
    if base == 0 and sign > 0:
        reasons.append("tan x is printed as it is, no reduction")
    half_turns = base % 180 == 0
    if (left == "tan") != half_turns:
        reasons.append(f"the square printed ({left}) does not suit tan({base}° ± x)")
    for deg in (17.0, 71.0, 133.0, 208.0, 299.0, 341.0):
        r = math.radians(deg)
        s_, c_ = math.sin(r), math.cos(r)
        t = math.tan(math.radians(base + sign * deg))
        lhs = t * s_**2 + c_**2 if left == "tan" else t * c_**2 + s_**2
        if eps < 0:
            num = (s_ - c_) * (1 + s_ * c_)
        else:
            num = (s_ + c_) * (1 - s_ * c_)
        if left == "tan":
            den = -c_ if eps < 0 else c_
        else:
            den = s_
        if not math.isclose(lhs, num / den, rel_tol=1e-9, abs_tol=1e-9):
            reasons.append(f"at x = {deg}°: LHS = {lhs:.6f}, RHS = {num / den:.6f}")
            break
    return reasons
