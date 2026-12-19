"""In-scope predicates (F1) for the problems in
``content.problems.reciprocal_simultaneous``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.reciprocal_simultaneous import reciprocal_simultaneous
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(reciprocal_simultaneous)
def reciprocal_simultaneous_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a line u + b·v = c (u one of x, y) and p/x + q/y = k. The tutee
    isolates u, substitutes, clears the fractions and factorises. In scope when the
    numbers are whole and nonzero (c may be 0), p, q and k share no factor, and the
    system has one or two real solutions, all rational with denominators up to 4,
    coordinates within ±8 and neither coordinate 0 — solved here by sympy.solve on
    the system as printed, independently of the generator."""
    g = instance.params
    b, c, p, q, k = (g[key] for key in ("b", "c", "p", "q", "k"))
    if g["isolate"] not in ("x", "y"):
        return [f"isolate = {g['isolate']!r} is neither x nor y"]
    if not all(isinstance(n, int) for n in (b, c, p, q, k)):
        return [f"b, c, p, q, k = {b}, {c}, {p}, {q}, {k} are not all whole"]
    if 0 in (b, p, q, k):
        return [f"b, p, q, k = {b}, {p}, {q}, {k}: a zero drops a term"]
    reasons = []
    if math.gcd(p, q, k) != 1:
        reasons.append(f"p, q, k = {p}, {q}, {k} share a factor")
    x, y = sympy.symbols("x y")
    u, v = (x, y) if g["isolate"] == "x" else (y, x)
    found = sympy.solve(
        [sympy.Eq(u + b * v, c), sympy.Eq(p / x + q / y, k)], [x, y], dict=True
    )
    if not found:
        return reasons + ["the system has no solution"]
    for sol in found:
        sx, sy = sol[x], sol[y]
        if not (sx.is_Rational and sy.is_Rational):
            reasons.append(f"({sx}; {sy}) is not rational")
            continue
        if sx == 0 or sy == 0:
            reasons.append(f"({sx}; {sy}) makes a denominator 0")
        if max(sx.q, sy.q) > 4:
            reasons.append(f"({sx}; {sy}) has a denominator past 4")
        if max(abs(sx), abs(sy)) > 8:
            reasons.append(f"({sx}; {sy}) is past ±8")
    return reasons
