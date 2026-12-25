"""Helpers and bounds more than one family's in-scope predicates use."""

from __future__ import annotations

import math

_QUAD_AB_COEFF = 2  # quadratic_inequality / discriminant_nature draw a in {±1, ±2}


def _integer_roots(a: int, b: int, c: int) -> tuple[list[int], str | None]:
    """Solve ax²+bx+c=0 over the integers. Return (roots, reason-if-not-clean).

    ``reason`` is None when the roots are two real integers; otherwise it names why
    they are out of the archetype's scope (complex, irrational, non-integer)."""
    disc = b * b - 4 * a * c
    if disc < 0:
        return [], f"discriminant {disc} < 0: non-real roots"
    root = math.isqrt(disc)
    if root * root != disc:
        return [], f"discriminant {disc} is not a perfect square: irrational roots"
    if (-b + root) % (2 * a) != 0 or (-b - root) % (2 * a) != 0:
        return [], f"(-b ± √Δ)/2a is non-integer for a={a}, b={b}, c={c}"
    return [(-b + root) // (2 * a), (-b - root) // (2 * a)], None


def index_outside(
    n: int, bounds: tuple[int, int], label: str = "answer index"
) -> list[str]:
    """The reason a solved index ``n`` is out of its band ``bounds`` (inclusive), as a
    one-item list, or ``[]`` when it is in band. ``label`` names it in the reason:
    "{label} n={n} outside [lo, hi]"."""
    lo, hi = bounds
    if lo <= n <= hi:
        return []
    return [f"{label} n={n} outside [{lo}, {hi}]"]


_CAC_FN = {"sin": math.sin, "cos": math.cos, "tan": math.tan}


def _ictt_angle(v, r1, r2) -> float:
    """The angle r1-v-r2 in degrees."""
    a1 = math.atan2(r1[1] - v[1], r1[0] - v[0])
    a2 = math.atan2(r2[1] - v[1], r2[0] - v[0])
    d = abs(math.degrees(a1 - a2)) % 360
    return min(d, 360 - d)


def angle_at(pt: dict, v: str, a: str, b: str) -> float:
    """The angle a-v-b in degrees, between 0 and 180, from the points ``pt`` by name."""
    (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
    u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))
