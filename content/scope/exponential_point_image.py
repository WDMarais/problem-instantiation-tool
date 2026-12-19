"""In-scope predicates (F1) for the problems in
``content.problems.exponential_point_image``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.exponential_point_image import exponential_point_image
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(exponential_point_image)
def exponential_point_image_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a^x + q (q given, a > 0 not), B(k; y_B) on f, and C on f
    at height y_C. The tutee finds a, the range, sketches f, and reflects C in
    y = x. In scope when q is a nonzero whole number; y_B − q is positive and its
    k-th root a rational a ≠ 1; y_C − q is a whole power of a (so C's x comes out
    by a common base); f's x-intercept, when q < 0, is whole too; and the stored
    a, C's x and C' agree — each power tried by exact rational arithmetic here,
    independently of the generator."""
    g = instance.params
    q, (k, y_b), y_c = g["q"], g["B"], g["y_c"]
    if not isinstance(q, int) or isinstance(q, bool) or q == 0:
        return [f"q = {q!r} is not a nonzero whole number"]
    if k in (0, 1, -1):
        return [f"B is at x = {k}: a is read off, not solved for"]
    power = sympy.Rational(y_b) - q
    if power <= 0:
        return [f"y_B − q = {power} is not positive"]
    a = sympy.root(power, k) if k > 0 else 1 / sympy.root(power, -k)
    if not a.is_Rational or a == 1:
        return [f"a = {a} is not a rational base other than 1"]

    def exponent(value) -> int | None:
        found = [n for n in range(-8, 9) if a**n == value]
        return found[0] if found else None

    reasons = []
    x_c = exponent(sympy.Rational(y_c) - q)
    if x_c is None:
        reasons.append(f"y_C − q = {y_c - q} is not a whole power of {a}")
    if q < 0 and exponent(-q) is None:
        reasons.append(f"the x-intercept, {a}^x = {-q}, is not whole")
    if g["a"] != a:
        reasons.append(f"a = {g['a']} is not {a}")
    if x_c is not None and (g["x_c"] != x_c or tuple(g["image"]) != (y_c, x_c)):
        reasons.append(f"C's x {g['x_c']} or C' {g['image']} is not x = {x_c}")
    return reasons
