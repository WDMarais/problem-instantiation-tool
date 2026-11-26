"""
Similar triangles — ``cyclic_quad_tangent_proportion`` (2025 November P2 11.2):
WVZR is a cyclic quad; RW produced and ZV produced meet at P, RZ is produced to Q
with PQ ∥ WV, WV produced meets ZQ at E, and QS touches the circle at S (on the
other side of QR from W and V). Five riders, no numbers:

    length    PR = PW·QR / QE        prop theorem in △RPQ (WE ∥ PQ)
    square    PQ² = RQ·QZ           from △PQZ ||| △RQP (given)
    similar   △QSZ ||| △QRS         Q̂₂ common, tan-chord theorem, 3rd ∠ (∠∠∠)
    equal     PQ = QS               QS² = QZ·QR from the last part, then the second
    combined  PW = QE·PZ / √(QR·QZ) PR from △PQZ ||| △RQP and from the first part,
                                    then PQ from the second

**The figure is the geometry.** The circle is the unit circle; W, V, Z and R sit
at the polar angles the draw gives (W, V, Z anticlockwise, R across from them).
P, Q, E and S are constructed: P where RW meets ZV, Q where the line through P
parallel to WV meets RZ produced, E where WV produced meets ZQ, and S the point of
contact of the tangent from Q on the far side of QR. △PQZ ||| △RQP holds in every
such figure (QP̂Z = P̂VW alternate, = R̂ by the ext ∠ of the cyclic quad), so the
"if" of the second rider is true of the drawing.

**The draw.** W from 110° to 140°, V 35°–60° past W, Z 20°–40° past V and R from
−15° to 15° (the source's figure is near W 127°, V 176°, Z 204°, R 0°). The rest
is label room: every numbered angle at least ``ANGLE_MIN``, P and Q within
``REACH`` radii of the centre, and the short pieces (PW, PV, VE, ZE, EQ, ZS, SR)
at least ``PIECE_MIN`` radii. The four positions and the pose vary; no printed
number depends on them.

Engine-graded: nothing. The five proofs are marked by hand.

Anchor: 2025 November P2 Q11.2 (13).
"""

from __future__ import annotations

import math
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

W_RANGE = (110, 140)  # polar angle of W, degrees
WV_RANGE = (35, 60)  # V past W
VZ_RANGE = (20, 40)  # Z past V
R_RANGE = (-15, 15)  # polar angle of R
ANGLE_MIN = 14.0  # every numbered angle, degrees
REACH = 3.2  # P and Q from the centre, radii
PIECE_MIN = 0.25  # the short pieces, radii

ROLES = ("W", "V", "Z", "R", "P", "Q", "E", "S")
# Letters by role, the cyclic quad named in order; O is the centre's, I a one.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("W", "V", "Z", "R", "P", "Q", "E", "S"),
    ("A", "B", "C", "D", "P", "Q", "E", "T"),
    ("K", "L", "M", "N", "A", "B", "C", "D"),
    ("D", "E", "F", "G", "H", "J", "K", "T"),
    ("T", "U", "V", "W", "X", "Y", "Z", "S"),
)

# Each numbered angle: (vertex role, number, its two rays).
NUMBERED: tuple[tuple[str, str, str, str], ...] = (
    ("P", "1", "Q", "V"),
    ("P", "2", "V", "W"),
    ("W", "1", "P", "V"),
    ("W", "2", "V", "R"),
    ("V", "1", "P", "W"),
    ("V", "2", "W", "Z"),
    ("R", "1", "W", "Z"),
    ("R", "2", "Z", "S"),
    ("Z", "1", "Q", "S"),
    ("Z", "2", "S", "R"),
    ("Q", "1", "P", "Z"),
    ("Q", "2", "Z", "S"),
    ("S", "1", "Q", "Z"),
    ("S", "2", "Z", "R"),
)


def _on_circle(deg: float) -> tuple[float, float]:
    r = math.radians(deg)
    return (math.cos(r), math.sin(r))


def _meet(p1, p2, p3, p4) -> tuple[float, float]:
    """Where line p1p2 meets line p3p4."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, p3, p4
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    s = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
    return (x1 + s * (x2 - x1), y1 + s * (y2 - y1))


def _side(a, b, c) -> float:
    """The sign of c's side of line ab."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def layout(w: float, v: float, z: float, r: float) -> dict[str, tuple[float, float]]:
    """Every point of the figure for W, V, Z, R at those polar angles."""
    pw, pv, pz, pr = (_on_circle(t) for t in (w, v, z, r))
    p = _meet(pr, pw, pz, pv)
    q = _meet(p, (p[0] + pv[0] - pw[0], p[1] + pv[1] - pw[1]), pr, pz)
    e = _meet(pw, pv, pz, q)
    # the two points of contact from q: at polar angle φ ± acos(1/|q|)
    phi = math.atan2(q[1], q[0])
    half = math.acos(1 / math.hypot(*q))
    s = next(
        c
        for c in (_on_circle(math.degrees(phi + k * half)) for k in (1, -1))
        if _side(pr, q, c) * _side(pr, q, pw) < 0
    )
    return {"W": pw, "V": pv, "Z": pz, "R": pr, "P": p, "Q": q, "E": e, "S": s}


def angle_at(pts, vertex: str, r1: str, r2: str) -> float:
    """The angle r1-vertex-r2 in degrees."""
    (vx, vy), (ax, ay), (bx, by) = pts[vertex], pts[r1], pts[r2]
    a = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(a), math.cos(a))))


PIECES = ("PW", "PV", "VE", "ZE", "EQ", "ZS", "SR")


def fits(w: int, v: int, z: int, r: int) -> bool:
    """Whether the figure is the source's shape with room for its labels."""
    try:
        pts = layout(w, v, z, r)
    except (ZeroDivisionError, ValueError, StopIteration):
        return False
    (px, py), (qx, qy), (zx, zy), (rx, ry) = pts["P"], pts["Q"], pts["Z"], pts["R"]
    # P beyond W and V; Q beyond Z from R
    beyond = (
        math.dist(pts["P"], pts["R"]) > math.dist(pts["W"], pts["R"])
        and math.dist(pts["P"], pts["Z"]) > math.dist(pts["V"], pts["Z"])
        and (qx - zx) * (zx - rx) + (qy - zy) * (zy - ry) > 0
    )
    return (
        beyond
        and math.hypot(px, py) <= REACH
        and math.hypot(qx, qy) <= REACH
        and all(math.dist(pts[s[0]], pts[s[1]]) >= PIECE_MIN for s in PIECES)
        and all(angle_at(pts, *(n[0], n[2], n[3])) >= ANGLE_MIN for n in NUMBERED)
    )


class NoRoomyFigureError(RuntimeError):
    """The draw found no figure with room for its labels in its tries."""


_TRIES = 200


def _gen(rng: random.Random) -> dict:
    for _ in range(_TRIES):
        w = rng.randint(*W_RANGE)
        v = w + rng.randint(*WV_RANGE)
        z = v + rng.randint(*VZ_RANGE)
        r = rng.randint(*R_RANGE)
        if fits(w, v, z, r):
            break
    else:
        raise NoRoomyFigureError(f"no roomy figure in {_TRIES} tries")
    return {
        "w": w,
        "v": v,
        "z": z,
        "r": r,
        "pts": layout(w, v, z, r),
        "labels": dict(zip(ROLES, rng.choice(_NAMINGS))),
        "pose": {
            "rotate_deg": round(rng.uniform(-20, 20), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "variant": "cqtp",
    }


cyclic_quad_tangent_proportion = Problem(
    id="cyclic_quad_tangent_proportion",
    type_id="similar_triangles",
    name="A cyclic quad, a tangent and a parallel: five riders",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2025 November P2", question="11.2", marks=13),
)
