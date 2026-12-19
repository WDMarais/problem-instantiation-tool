"""In-scope predicates (F1) for the problems in
``content.problems.log_inverse_shifted_range``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.log_inverse_shifted_range import log_inverse_shifted_range
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(log_inverse_shifted_range)
def log_inverse_shifted_range_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = log_{1/n} x with (P ; t) on it, and h, f⁻¹ moved d units
    right, read for x > x_from. The tutee finds t, A, f⁻¹ and its asymptote,
    sketches f⁻¹, and gives h's y-values there. In scope when the base is a unit
    fraction 1/n (n ≥ 2, so f falls as drawn), P > 1 is a whole power of n (t is a
    whole number below 0, and the point sits right of A as drawn), and h's bound
    h(x_from) is a whole number; and every stored answer matches. Checked
    independently of the generator: t by repeated division, f⁻¹ by composing it
    with f at sample points, h's bound by evaluating h.
    """
    p = instance.params
    n, big_p, d, x_from = p["n"], p["P"], p["d"], p["x_from"]
    reasons: list[str] = []
    if n < 2:
        reasons.append(f"the base 1/{n} is not a unit fraction below 1")
        return reasons
    k, rest = 0, big_p
    while rest > 1 and rest % n == 0:
        rest, k = rest // n, k + 1
    if rest != 1 or k == 0:
        reasons.append(f"P = {big_p} is not a whole power of {n} above 1")
    elif p["t"] != -k:
        reasons.append(f"stored t {p['t']} is not log_(1/{n}) {big_p} = {-k}")
    if tuple(p["A"]) != (1, 0):
        reasons.append(f"stored A {p['A']} is not (1 ; 0)")
    x = sympy.Symbol("x")
    inverse = p["inverse"]
    base = sympy.Rational(1, n)
    for v in (-2, 0, 1, 3):  # f(f⁻¹(v)) = v
        if sympy.simplify(sympy.log(inverse.subs(x, v), base) - v) != 0:
            reasons.append(f"stored inverse {inverse} is not f⁻¹ at x = {v}")
            break
    if p["asymptote"] != 0:
        reasons.append(f"stored asymptote y = {p['asymptote']} is not y = 0")
    bound = base ** (x_from - d)  # h(x_from); h falls, so it is the sup
    if not bound.is_Integer:
        reasons.append(f"h({x_from}) = {bound} is not whole")
    elif p["shifted_range"] != sympy.Interval.open(0, bound):
        reasons.append(f"stored shifted_range {p['shifted_range']} is not (0; {bound})")
    return reasons
