"""In-scope predicates (F1) for the problems in
``content.problems.reduce_sqrt_real``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.reduce_sqrt_real import reduce_sqrt_real
from content.scope import in_scope_of
from content.scope._shared import _CAC_FN
from problem_instantiation_tool.schemas import ProblemInstance


def _rsr_value(fn: str, base: int, sign: int, x: float) -> float:
    """A printed factor fn(base° + sign·x) in floats, rounded off near 0."""
    v = _CAC_FN[fn](math.radians(base + sign * x))
    return 0.0 if abs(v) < 1e-9 else v


@in_scope_of(reduce_sqrt_real)
def reduce_sqrt_real_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: E, a quotient of three factors sin or cos of (base° ± x) or −x,
    two over one; E as one ratio, then where √E is real on [0°; 360°]. The tutee
    reduces each factor, cancels, and reads the sign of the ratio off the circle,
    leaving out where E is undefined. In scope when every base is a whole number
    of quarter turns, at least one is past 360°, none is a bare + x, the
    simplified ratio is ± sin x or ± cos x and agrees with E wherever E is
    defined, and the set holds exactly the half-degrees where E is defined and
    ≥ 0 — checked in floats from the printed factors, independently of the
    generator."""
    p = instance.params
    reasons = []
    factors = [
        (p[f"{f}_fn"], p[f"{f}_base"], p[f"{f}_sign"]) for f in ("f1", "f2", "f3")
    ]
    for fn, base, sign in factors:
        if base % 90 or base < 0:
            reasons.append(f"{fn}({base}° ± x) is not a quarter-turn reduction")
        if base == 0 and sign > 0:
            reasons.append(f"{fn} x is printed as it is, no reduction")
    if max(base for _, base, _ in factors) <= 360:
        reasons.append("no base is past 360°: no whole turn to take off")
    x = sympy.Symbol("x")
    ratio = sympy.sympify(p["answer_simplify"])
    if ratio not in (
        sympy.sin(x),
        -sympy.sin(x),
        sympy.cos(x),
        -sympy.cos(x),
    ):
        reasons.append(f"E simplifies to {ratio}, not a single ratio")
        return reasons
    real_set = p["answer_real"]
    pieces = real_set.args if isinstance(real_set, sympy.Union) else (real_set,)
    spans = []
    for i in pieces:  # an isolated point is a closed span of no width
        if isinstance(i, sympy.FiniteSet):
            spans += [(float(v), float(v), False, False) for v in i]
        else:
            spans.append((float(i.start), float(i.end), i.left_open, i.right_open))

    def in_set(deg: float) -> bool:
        return any(
            (lo < deg if l_open else lo <= deg) and (deg < hi if r_open else deg <= hi)
            for lo, hi, l_open, r_open in spans
        )

    fn = math.sin if ratio.has(sympy.sin) else math.cos
    sign = -1 if ratio.could_extract_minus_sign() else 1
    for step in range(721):
        deg = step / 2
        a, b, c = (_rsr_value(*f, deg) for f in factors)
        if c == 0:
            if in_set(deg):
                reasons.append(f"x = {deg}° is in the set but E is undefined there")
            continue
        e = a * b / c
        if not math.isclose(e, sign * fn(math.radians(deg)), abs_tol=1e-9):
            reasons.append(f"E = {e:.6f} at x = {deg}°, not {ratio}")
            break
        if in_set(deg) != (e >= -1e-12):
            reasons.append(f"x = {deg}°: E = {e:.6f}, but the set says otherwise")
            break
    return reasons
