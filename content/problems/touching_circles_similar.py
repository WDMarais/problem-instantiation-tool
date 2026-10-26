"""
Euclidean geometry — ``touching_circles_similar`` (2026 May/June P2 11): two circles
touch internally at A, with FA their common tangent there. The larger circle's
chords AB and AC cut the smaller at D and E; BC is drawn; the tangent at C meets FA
produced at G, and DE produced meets GC at H.

    similar     prove △ADE ||| △ABC              tan-chord in each circle, ∠∠∠
    length      AD : AB = m : n, and AE (or EC)  DE ∥ BC (corresp ∠s), then the
                given: EC (or AE)                proportion theorem
    ratio       prove EH/EC = CA/CB              △ECH ||| △CBA: alt ∠s, tan-chord
    product     prove EC² = m·EH·CB·DB / (n·AD)   11.3 and the proportion theorem,
                                                 then AB = (n/m)·AD

**The method.** The first part is the similarity the rest hangs on: Â₁ is the
tangent-chord angle in both circles, so Ê₁ = Ĉ₁, and likewise D̂₁ = B̂. That makes
DE ∥ BC, so AD/DB = AE/EC gives the length. The third part is a second similarity
(△ECH and △CBA), and the fourth multiplies its ratio by the proportion theorem's.

**The figure is the geometry.** The larger circle is the unit circle with A at its
foot, so the tangent FG is horizontal; the smaller circle is its image under the
scaling about A by m/n, which is what makes the two touch at A and puts D and E at
m/n of the way along AB and AC. G and H are computed, not placed.

**The draw.** AD : AB is one of 1:2, 1:3 (the source's), 2:5, 2:3, 1:4 and 3:5:
whole numbers in the ratio so the length is whole. The length part gives AE and
asks EC (the source's) or the reverse; AE = m·t and EC = (n − m)·t for a whole t
from 2 to 6, so the answer is whole (with 1:2, AE = EC: E is AC's midpoint, the
figure, not a coincidence). B and C are drawn at whole-degree positions on the
larger circle, rejected until H falls on GC strictly between C and G and beyond E,
at least 0.2 radii from each (or their labels collide), G within 2.2 radii of the
centre's vertical, and every numbered angle at least 15° wide. The proof forms vary:
the third part as a quotient or as a product, the fourth with the ratio's own
constant. The eight letters vary.

Engine-graded: the length (one mark, the answer). The similarity, the parallel
lines and the proportion that reach it, and the three proofs, are marked by hand.

Anchor: 2026 May/June P2 Q11 (17).
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

RATIOS: tuple[tuple[int, int], ...] = ((1, 2), (1, 3), (2, 5), (2, 3), (1, 4), (3, 5))

# Letters by role, in the source's order: A the point of contact, B and C on the
# larger circle, D and E on the smaller, F on the tangent, G where the tangent at C
# meets it, H where DE produced meets GC. O, I, X and Y are left out.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "C", "D", "E", "F", "G", "H"),
    ("P", "Q", "R", "S", "T", "U", "V", "W"),
    ("K", "L", "M", "N", "P", "Q", "R", "S"),
    ("G", "H", "J", "K", "L", "M", "N", "P"),
    ("M", "N", "P", "Q", "R", "S", "T", "U"),
)
_ROLES = ("A", "B", "C", "D", "E", "F", "G", "H")

# Each numbered angle: (vertex role, number, its two rays), as the source numbers
# them. B̂ and Ĝ carry no number.
NUMBERED: tuple[tuple[str, str, str, str], ...] = (
    ("A", "1", "F", "D"),
    ("A", "2", "D", "E"),
    ("A", "3", "E", "G"),
    ("C", "1", "B", "A"),
    ("C", "2", "A", "H"),
    ("D", "1", "A", "E"),
    ("D", "2", "B", "E"),
    ("E", "1", "A", "D"),
    ("E", "2", "D", "C"),
    ("E", "3", "C", "H"),
    ("E", "4", "H", "A"),
    ("H", "1", "E", "C"),
    ("H", "2", "E", "G"),
)
_MIN_ANGLE = 15  # degrees: the room a numeral needs between its rays
_MAX_G = 2.2  # radii: how far right of the centre G may fall
_MIN_H = 0.2  # radii: how near H may come to C or G before their labels collide


class LayoutError(RuntimeError):
    """No well-posed figure: DE parallel to the tangent at C, or no position of B
    and C that works for this ratio."""


def layout(tb: float, tc: float, k: float) -> dict[str, tuple[float, float]]:
    """Every point of the figure for B at ``tb``° and C at ``tc``° on the unit
    circle, and the smaller circle scaled by ``k`` about A = (0, −1). H is where
    DE meets the tangent at C; F is a fixed run along the tangent to A's left."""
    a = (0.0, -1.0)
    b = (math.cos(math.radians(tb)), math.sin(math.radians(tb)))
    c = (math.cos(math.radians(tc)), math.sin(math.radians(tc)))
    d = (a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1]))
    e = (a[0] + k * (c[0] - a[0]), a[1] + k * (c[1] - a[1]))
    g = ((1 + c[1]) / c[0], -1.0)  # the tangent at C, x·cos + y·sin = 1, at y = −1
    h = line_meet(d, e, c, g)
    return {"A": a, "B": b, "C": c, "D": d, "E": e, "F": (-0.9, -1.0), "G": g, "H": h}


def line_meet(p, q, r, s) -> tuple[float, float]:
    """Where line pq meets line rs."""
    ux, uy, vx, vy = q[0] - p[0], q[1] - p[1], s[0] - r[0], s[1] - r[1]
    det = ux * vy - uy * vx
    if abs(det) < 1e-9:
        raise LayoutError("the lines are parallel")
    t = ((r[0] - p[0]) * vy - (r[1] - p[1]) * vx) / det
    return (p[0] + t * ux, p[1] + t * uy)


def _angle(pt: dict, v: str, a: str, b: str) -> float:
    (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
    t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))


def _well_posed(pt: dict) -> bool:
    (cx, cy), (gx, gy), (hx, hy) = pt["C"], pt["G"], pt["H"]
    # H = C + w (G − C); G can sit straight below C, so project rather than divide
    cg2 = (gx - cx) ** 2 + (gy - cy) ** 2
    w = ((hx - cx) * (gx - cx) + (hy - cy) * (gy - cy)) / cg2
    (dx, _), (ex, _) = pt["D"], pt["E"]
    beyond_e = (hx - ex) * (ex - dx) > 0
    return (
        0 < w < 1
        and beyond_e
        and 0 < gx <= _MAX_G
        and min(math.dist(pt["H"], pt["C"]), math.dist(pt["H"], pt["G"])) >= _MIN_H
        and min(_angle(pt, v, a, b) for v, _, a, b in NUMBERED) >= _MIN_ANGLE
    )


def _gen(rng: random.Random) -> dict:
    m, n = rng.choice(RATIOS)
    k = m / n
    for _ in range(200):
        tb, tc = rng.randint(95, 170), rng.randint(-30, 50)
        try:
            pt = layout(tb, tc, k)
        except LayoutError:
            continue
        if _well_posed(pt):
            break
    else:
        raise LayoutError(f"no layout for AD : AB = {m} : {n}")
    t = rng.randint(2, 6)
    ae, ec = m * t, (n - m) * t
    given = rng.choice(("ae", "ec"))  # the length printed; the other is asked
    return {
        "m": m,
        "n": n,
        "ae": ae,
        "ec": ec,
        "given": given,
        "tb": tb,
        "tc": tc,
        "labels": dict(zip(_ROLES, rng.choice(_NAMINGS))),
        "ratio_form": rng.choice(("quotient", "product")),
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_length": sympy.Integer(ec if given == "ae" else ae),
        "variant": f"tcs-{given}",
    }


touching_circles_similar = Problem(
    id="touching_circles_similar",
    type_id="similar_triangles",
    name="Two circles touching at a point: similar triangles, a length, two riders",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_length",
            "part": "length",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="11", marks=17),
)
