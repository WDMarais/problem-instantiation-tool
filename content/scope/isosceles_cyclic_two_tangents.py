"""In-scope predicates (F1) for the problems in
``content.problems.isosceles_cyclic_two_tangents``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.isosceles_cyclic_two_tangents import (
    NUMBERED as ISOSCELES_TANGENTS_NUMBERED,
)
from content.problems.isosceles_cyclic_two_tangents import (
    ROLES as ISOSCELES_TANGENTS_ROLES,
)
from content.problems.isosceles_cyclic_two_tangents import isosceles_cyclic_two_tangents
from content.scope import in_scope_of
from content.scope._shared import _ictt_angle
from problem_instantiation_tool.schemas import ProblemInstance


def _ictt_on_line(x, p, q, tol=1e-9) -> bool:
    return abs((q[0] - p[0]) * (x[1] - p[1]) - (q[1] - p[1]) * (x[0] - p[0])) <= tol


def _ictt_between(x, p, q, tol=1e-9) -> bool:
    """x on the segment pq, strictly inside it."""
    return (
        math.isclose(math.dist(p, x) + math.dist(x, q), math.dist(p, q), abs_tol=tol)
        and math.dist(p, x) > tol
        and math.dist(x, q) > tol
    )


@in_scope_of(isosceles_cyclic_two_tangents)
def isosceles_cyclic_two_tangents_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cyclic quad PQRS with PQ = PR, the tangents at P and R meeting at
    A on QS produced, B where RS produced meets AP, C where PS produced meets AR, M
    where PR cuts QS. The tutee proves Ŝ₂ = Ŝ₃, that SMRC is cyclic, and that RP
    touches the circle PSA at P; nothing is computed. In scope when the drawing is
    that figure, checked from the drawn points alone: P, Q, R, S concyclic and in
    that order round the circle, PQ = PR, AP and AR tangent (perpendicular to the
    radius), S between Q and A, S between R and B and B between P and A, S between
    P and C and C between R and A, M inside both PR and QS; every numbered angle
    at least 15° and every two points at least 0,3 radii apart (room for the
    numerals and letters); eight distinct point letters."""
    p = instance.params
    reasons: list[str] = []
    lab = p["labels"]
    letters = [lab[k] for k in ISOSCELES_TANGENTS_ROLES]
    if len(set(letters)) != 8 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not eight distinct point letters")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    P, Q, R, S, A, B, C, M = (pt[k] for k in ISOSCELES_TANGENTS_ROLES)
    # The circle through P, Q and R.
    (x1, y1), (x2, y2), (x3, y3) = P, Q, R
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return ["P, Q and R are collinear: no circle"]
    s1, s2, s3 = x1**2 + y1**2, x2**2 + y2**2, x3**2 + y3**2
    centre = (
        (s1 * (y2 - y3) + s2 * (y3 - y1) + s3 * (y1 - y2)) / d,
        (s1 * (x3 - x2) + s2 * (x1 - x3) + s3 * (x2 - x1)) / d,
    )
    rad = math.dist(centre, P)
    if not math.isclose(math.dist(centre, S), rad, rel_tol=1e-9):
        reasons.append("S is not on the circle through P, Q and R")
    if not math.isclose(math.dist(P, Q), math.dist(P, R), rel_tol=1e-9):
        reasons.append("PQ is not PR")

    def side(x):  # which side of PR a point is on
        return (R[0] - P[0]) * (x[1] - P[1]) - (R[1] - P[1]) * (x[0] - P[0])

    if side(Q) * side(S) >= 0:
        reasons.append("PQRS is not a quad in that order: S is on Q's side of PR")
    for t, name in ((P, "P"), (R, "R")):
        radius = (t[0] - centre[0], t[1] - centre[1])
        along = (A[0] - t[0], A[1] - t[1])
        dot = radius[0] * along[0] + radius[1] * along[1]
        if abs(dot) > 1e-9 * rad * max(math.hypot(*along), rad):
            reasons.append(f"A{name} is not the tangent at {name}")
    tol = 1e-9 * rad
    if not (_ictt_on_line(A, Q, S, tol) and _ictt_between(S, Q, A, tol)):
        reasons.append("A is not on QS produced")
    if not (_ictt_on_line(B, R, S, tol) and _ictt_between(S, R, B, tol)):
        reasons.append("B is not on RS produced")
    elif not _ictt_between(B, P, A, tol):
        reasons.append("B is not on AP")
    if not (_ictt_on_line(C, P, S, tol) and _ictt_between(S, P, C, tol)):
        reasons.append("C is not on PS produced")
    elif not _ictt_between(C, R, A, tol):
        reasons.append("C is not on AR")
    if not (_ictt_between(M, P, R, tol) and _ictt_between(M, Q, S, tol)):
        reasons.append("M is not where PR cuts QS")
    narrow = [
        f"{v}{num}"
        for v, num, r1, r2 in ISOSCELES_TANGENTS_NUMBERED
        if _ictt_angle(pt[v], pt[r1], pt[r2]) < 15.0
    ]
    if narrow:
        reasons.append(f"the numbered angles {narrow} leave no room for the numeral")
    names = list(ISOSCELES_TANGENTS_ROLES)
    close = [
        a + b
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if math.dist(pt[a], pt[b]) < 0.3 * rad
    ]
    if close:
        reasons.append(f"the points {close} crowd each other's letters")
    return reasons
