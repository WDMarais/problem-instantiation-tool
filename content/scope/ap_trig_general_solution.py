"""In-scope predicates (F1) for the problems in
``content.problems.ap_trig_general_solution``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

import sympy

from content.problems.ap_trig_general_solution import ap_trig_general_solution
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(ap_trig_general_solution)
def ap_trig_general_solution_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three terms from a·sin²x, b·cos²x and (c/2)·sin 2x, the first
    three of an arithmetic sequence with d ≠ 0; the general solution. The tutee
    equates the differences, factorises in sin x and cos x, rejects the tan x
    that makes d = 0 and writes x₀ + k·180°. In scope when the three terms are
    one of each kind, the middle is not the sin 2x term (that gives only the
    d = 0 root), the two printed tan values are the two solutions of the
    sequence's condition with exactly one of them giving d = 0, cos x = 0 is no
    solution, and x₀ is in (0°; 180°) with tan x₀ the other value and the terms
    a sequence there with d ≠ 0 — all from the printed coefficients, in floats
    and exact fractions, independently of the generator."""
    p = instance.params
    reasons = []
    names = [p["first_name"], p["middle_name"], p["last_name"]]
    if sorted(names) != ["cos", "mixed", "sin"]:
        reasons.append(f"the terms are {names}, not one of each kind")
        return reasons
    if p["middle_name"] == "mixed":
        reasons.append("sin 2x in the middle: a double root, and that one is d = 0")
    a, b, c = Fraction(p["a"]), Fraction(p["b"]), Fraction(p["c"])

    def over_cos2(name: str, t: Fraction) -> Fraction:  # term / cos²x at tan x = t
        return {"sin": a * t * t, "cos": b, "mixed": c * t}[name]

    def at(name: str, deg: float) -> float:
        r = math.radians(deg)
        s_, c_ = math.sin(r), math.cos(r)
        return {"sin": a * s_ * s_, "cos": b * c_ * c_, "mixed": c * s_ * c_}[name]

    f, m, last = names
    # at cos x = 0 only the a·sin²x term survives, so cos x = 0 solves
    # 2m − f − l = 0 only if its sin²x coefficient there is 0
    lead = sum((2 if n == m else -1) * (a if n == "sin" else 0) for n in names)
    if lead == 0:
        reasons.append("the sin²x terms cancel: cos x = 0 is a solution too")
    tans = sorted(
        Fraction(sympy.Rational(t).p, sympy.Rational(t).q) for t in p["answer_tans"]
    )
    if len(tans) != 2 or tans[0] == tans[1]:
        reasons.append(f"tan x values {tans}: not two distinct")
        return reasons
    zero_d = []
    for t in tans:
        if 2 * over_cos2(m, t) != over_cos2(f, t) + over_cos2(last, t):
            reasons.append(f"tan x = {t} does not make the terms a sequence")
        if over_cos2(f, t) == over_cos2(m, t):
            zero_d.append(t)
    if len(zero_d) != 1:
        reasons.append(f"{len(zero_d)} of the tan values give d = 0, not one")
        return reasons
    kept = next(t for t in tans if t not in zero_d)
    x0 = float(p["answer_x"])
    if not 0 < x0 < 180:
        reasons.append(f"x₀ = {x0}° is not in (0°; 180°)")
    if not math.isclose(math.tan(math.radians(x0)), float(kept), rel_tol=1e-3):
        reasons.append(f"tan {x0}° is not {kept}")
    exact = math.degrees(math.atan(float(kept))) % 180
    for deg in (exact, exact + 180):
        t1, t2, t3 = (at(n, deg) for n in names)
        if not math.isclose(t2 - t1, t3 - t2, abs_tol=1e-9):
            reasons.append(f"at x = {deg:.2f}° the differences are not equal")
        if math.isclose(t2 - t1, 0, abs_tol=1e-9):
            reasons.append(f"at x = {deg:.2f}° the common difference is 0")
    return reasons
