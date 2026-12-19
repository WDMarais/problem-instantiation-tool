"""In-scope predicates (F1) for the problems in
``content.problems.surd_identity_coefficients``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.surd_identity_coefficients import surd_identity_coefficients
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(surd_identity_coefficients)
def surd_identity_coefficients_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (u + √k)(u − √k) ± √N on the left (u itself √m in the surd
    form), (αp + β) + (γa + δp)√b on the right, p and a integers. The tutee
    expands, simplifies √N to a multiple of √b, and equates the rational and the
    √b parts. In scope when √b and √k are irrational (so the parts are what they
    look like), √N is a whole multiple, more than one, of √b, and the two linear
    equations give integers p and a."""
    p = instance.params
    reasons: list[str] = []
    b, k, u, s = p["b"], p["k"], p["u"], p["s"]
    if sympy.sqrt(b).is_rational or any(b % (q * q) == 0 for q in range(2, b)):
        reasons.append(f"b = {b} is not square-free: √{b} is not the surd basis")
        return reasons
    if sympy.sqrt(k).is_rational:
        reasons.append(f"√{k} is rational: the product is not a surd conjugate pair")
    first = u * u if p["form"] == "int" else u
    if p["form"] == "surd" and sympy.sqrt(u).is_rational:
        reasons.append(f"√{u} is rational: write the surd form as a whole number")
    rational = first - k
    n = s * s * b
    if s < 2:
        reasons.append(f"√{n} is already √{b}: nothing to simplify")
    pp = sympy.Rational(rational - p["beta"], p["alpha"])
    if not pp.is_integer:
        reasons.append(f"the rational parts give p = {pp}, not an integer")
        return reasons
    aa = sympy.Rational(p["sign"] * s - p["delta"] * pp, p["gamma"])
    if not aa.is_integer:
        reasons.append(f"the √{b} parts give a = {aa}, not an integer")
    return reasons
