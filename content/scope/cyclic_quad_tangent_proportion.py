"""In-scope predicates (F1) for the problems in
``content.problems.cyclic_quad_tangent_proportion``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.cyclic_quad_tangent_proportion import (
    cyclic_quad_tangent_proportion,
)
from content.scope import in_scope_of
from content.scope._shared import _ictt_angle
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cyclic_quad_tangent_proportion)
def cyclic_quad_tangent_proportion_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cyclic quad WVZR, RW and ZV produced to meet at P, Q on RZ
    produced with PQ ∥ WV, E where WV produced meets ZQ, and the tangent QS. The
    tutee proves five riders by hand; nothing is printed but the letters. In scope
    when the letters are eight distinct point letters and the drawing is that
    figure: W, V, Z, S, R round the circle in that order, W between R and P, V
    between Z and P, Z between R and Q, V between W and E, E between Z and Q,
    PQ ∥ WV, OS ⊥ QS, and room for the letters and numerals (every numbered angle
    at least 14°, P and Q within 3,2 radii of the centre, PW, PV, VE, ZE, EQ, ZS
    and SR at least 0,25 radii) — checked from the drawn points alone,
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    lab = p["labels"]
    letters = [lab[k] for k in "WVZRPQES"]
    if len(set(letters)) != 8 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not eight distinct point letters")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    off = [k for k in "WVZSR" if not math.isclose(math.hypot(*pt[k]), 1.0)]
    if off:
        return reasons + [f"{''.join(off)} not on the circle"]
    turn = [math.degrees(math.atan2(pt[k][1], pt[k][0])) for k in "WVZSR"]
    ahead = [(t - turn[0]) % 360 for t in turn[1:]]
    if ahead != sorted(ahead) or len(set(ahead)) != 4:
        reasons.append("W, V, Z, S and R are not in that order round the circle")

    def between(x: str, y: str, z: str) -> bool:  # y strictly inside xz
        a, b, c = pt[x], pt[y], pt[z]
        return (
            math.isclose(
                math.dist(a, b) + math.dist(b, c), math.dist(a, c), rel_tol=1e-9
            )
            and min(math.dist(a, b), math.dist(b, c)) > 1e-9
        )

    for x, y, z in ("RWP", "ZVP", "RZQ", "WVE", "ZEQ"):
        if not between(x, y, z):
            reasons.append(f"{y} is not between {x} and {z}")

    def cross(a: str, b: str, c: str, d: str) -> float:
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = pt[a], pt[b], pt[c], pt[d]
        return (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)

    if abs(cross("P", "Q", "W", "V")) > 1e-9 * math.dist(pt["P"], pt["Q"]):
        reasons.append("PQ is not parallel to WV")
    (sx, sy), (qx, qy) = pt["S"], pt["Q"]
    if abs(sx * (qx - sx) + sy * (qy - sy)) > 1e-9 * math.dist(pt["S"], pt["Q"]):
        reasons.append("QS is not a tangent at S")
    numbered = [
        ("P", "Q", "V"), ("P", "V", "W"), ("W", "P", "V"), ("W", "V", "R"),
        ("V", "P", "W"), ("V", "W", "Z"), ("R", "W", "Z"), ("R", "Z", "S"),
        ("Z", "Q", "S"), ("Z", "S", "R"), ("Q", "P", "Z"), ("Q", "Z", "S"),
        ("S", "Q", "Z"), ("S", "Z", "R"),
    ]  # fmt: skip
    narrow = [
        f"{a}{v}{b}" for v, a, b in numbered if _ictt_angle(pt[v], pt[a], pt[b]) < 14
    ]
    if narrow:
        reasons.append(f"the numbered angles {narrow} leave no room for the numeral")
    far = [k for k in "PQ" if math.hypot(*pt[k]) > 3.2 + 1e-9]
    if far:
        reasons.append(f"{''.join(far)} more than 3,2 radii from the centre")
    for seg in ("PW", "PV", "VE", "ZE", "EQ", "ZS", "SR"):
        length = math.dist(pt[seg[0]], pt[seg[1]])
        if length < 0.25 - 1e-9:
            reasons.append(f"{seg} is {length:.3f} radii, under 0,25 for the labels")
    return reasons
