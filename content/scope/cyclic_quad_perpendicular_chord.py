"""In-scope predicates (F1) for the problems in
``content.problems.cyclic_quad_perpendicular_chord``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.cyclic_quad_perpendicular_chord import (
    NUMBERED as PERPENDICULAR_CHORD_NUMBERED,
)
from content.problems.cyclic_quad_perpendicular_chord import (
    cyclic_quad_perpendicular_chord,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cyclic_quad_perpendicular_chord)
def cyclic_quad_perpendicular_chord_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cyclic quad PQRS, the chord QT meeting SR at right angles at V,
    the chords PT and ST, Q̂₂ = RQ̂T in whole degrees and R̂ = Ŝ₁. The tutee finds
    QT̂S with reasons, then proves PQ ∥ SR and that PT is a diameter. In scope when
    the drawing is that figure, checked from the circle points' positions alone
    with V rebuilt as the meet of QT and SR: P, Q, R, T, S in that order round the
    circle, V strictly inside both chords and QV̂S = 90°, the drawn RQ̂T the given,
    QR̂S = PŜR, PQ ∥ SR and PT through the centre (what the riders prove), the
    drawn QT̂S the answer; every numbered angle at least 18° (room for its numeral),
    QV at least 0,8 radii (Q̂₂'s numeral and value clear V's corner), VR at least
    0,35 and VT at least 0,5 (V's numerals clear R and T); six distinct point
    letters, none of them O or I."""
    p = instance.params
    reasons: list[str] = []
    lab = p["labels"]
    letters = [lab[k] for k in "PQRSTV"]
    if len(set(letters)) != 6 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not six distinct point letters")
    alpha = p["alpha"]
    if not isinstance(alpha, int):
        reasons.append(f"the given {alpha!r} is not a whole number of degrees")
        return reasons
    deg = {k: float(p["pos"][k]) for k in "PQRST"}
    pt = {
        k: (math.cos(math.radians(d)), math.sin(math.radians(d)))
        for k, d in deg.items()
    }
    # clockwise from P, each next point a positive turn further, all within one lap
    turns = [(deg["P"] - deg[k]) % 360.0 for k in "PQRTS"]
    if not all(a < b for a, b in zip(turns, turns[1:])) or turns[-1] <= 0:
        reasons.append("the points are not P, Q, R, T, S in order round the circle")
        return reasons
    (qx, qy), (tx, ty), (sx, sy), (rx, ry) = pt["Q"], pt["T"], pt["S"], pt["R"]
    den = (tx - qx) * (ry - sy) - (ty - qy) * (rx - sx)
    if abs(den) < 1e-12:
        reasons.append("QT and SR are parallel: they never meet")
        return reasons
    # Q + a (T − Q) = S + b (R − S)
    a = ((sx - qx) * (ry - sy) - (sy - qy) * (rx - sx)) / den
    b = ((sx - qx) * (ty - qy) - (sy - qy) * (tx - qx)) / den
    if not (0 < a < 1 and 0 < b < 1):
        reasons.append("QT and SR do not cross inside both chords")
        return reasons
    pt["V"] = (qx + a * (tx - qx), qy + a * (ty - qy))

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    if not math.isclose(angle("V", "Q", "S"), 90.0, abs_tol=1e-6):
        reasons.append("QT does not meet SR at right angles")
    if not math.isclose(angle("Q", "R", "T"), alpha, abs_tol=1e-6):
        reasons.append(
            f"alpha is {alpha}° but the drawing has {angle('Q', 'R', 'T'):.3f}°"
        )
    if not math.isclose(angle("R", "Q", "S"), angle("S", "P", "R"), abs_tol=1e-6):
        reasons.append("R̂ is not Ŝ₁ as drawn")
    pq = (pt["Q"][0] - pt["P"][0], pt["Q"][1] - pt["P"][1])
    if abs(pq[0] * (ry - sy) - pq[1] * (rx - sx)) > 1e-9:
        reasons.append("PQ is not parallel to SR")
    if not math.isclose(math.dist(pt["P"], pt["T"]), 2.0, abs_tol=1e-9):
        reasons.append("PT is not a diameter")
    drawn = angle("T", "Q", "S")
    if not math.isclose(float(p["answer_angle"]), drawn, abs_tol=1e-6):
        reasons.append(
            f"answer_angle is {p['answer_angle']}° but the drawing has {drawn:.3f}°"
        )
    narrow = [
        f"{v}{num}"
        for v, num, r1, r2 in PERPENDICULAR_CHORD_NUMBERED
        if angle(v, r1, r2) < 18.0 - 1e-9
    ]
    if narrow:
        reasons.append(f"the numbered angles {narrow} leave no room for the numeral")
    for seg, least in (("QV", 0.8), ("VR", 0.35), ("VT", 0.5)):
        length = math.dist(pt[seg[0]], pt[seg[1]])
        if length < least - 1e-9:
            reasons.append(f"{seg} is {length:.3f} radii, under {least} for the labels")
    return reasons
