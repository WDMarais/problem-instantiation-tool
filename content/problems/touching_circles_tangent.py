"""
Euclidean geometry — ``touching_circles_tangent`` (2024 November P2 11): two
circles touch internally at A, and EA is a tangent to both there. A line from E
touches the smaller circle at C and cuts the larger at B and F (E, B, C, F in that
order). AC produced meets the larger circle at G; AF cuts the smaller at D; AB, CD
and GF are drawn. One angle is named x:

    four_angles   the four other angles equal to x     tan-chord in each circle and
                                                       at C, vertically opposite ∠s
    product       prove AG·AD = AC·AF (or the ratio)    D̂₁ = AF̂G, so DC ∥ GF, then
                                                       the proportion theorem
    similar       prove △AGF ||| △ABC                   ∠s in the same segment, x,
                                                       ∠∠∠
    square        prove GF² = BC·FC·AF/AD (or with      △AGF ||| △ABC and △ACD |||
                  AD cleared)                          △FGC, then eliminate AC

**The method.** The five angles EÂG, D̂₁, Ĉ₁, Ĉ₄ and AF̂G are all x: the tangent
EA makes x with the chord AG of the larger circle and with the chord AC of the
smaller, the tangent at C makes Ĉ₁ with the chord CA, and Ĉ₄ is opposite Ĉ₁.
The chain starts from whichever angle is named. D̂₁ = AF̂G gives DC ∥ GF; the
two similarities give GF twice over, and AC cancels.

**The figure is the geometry.** The larger circle is the unit circle with A at
its foot, so the tangent at A is horizontal, and the smaller is its image under
the scaling about A by k. That makes G = A + (C − A)/k and D = A + k(F − A), so
DC ∥ GF is the figure, not a coincidence. C sits at φ° on the smaller circle; E
is where the tangent at C meets the tangent at A, and B and F are where it cuts
the larger circle, B the nearer E.

**The draw.** k is 0,45 to 0,7 in steps of 0,05 (a smaller circle crowds
the numerals at A) and φ a whole number of degrees
from 91° to 269°, rejected until A's rays run E, B, G, F in order (so Â₁ + Â₂ +
Â₃ = EÂF), every numbered angle is at least 15° wide for its numeral, no two
points are within 0,3 radii, and E lies within 2,2 radii of the centre's vertical.
x comes out between about 46° and 78°; no printed number depends on it. The angle
named x is EÂG (the source's), D̂₁ or Ĉ₄; the letter is x or y; the last two
proofs are asked as a product or a quotient; the seven point letters and the pose
vary.

Engine-graded: nothing. The four angles with their reasons and the three proofs
are marked by hand.

Anchor: 2024 November P2 Q11 (20).
"""

from __future__ import annotations

import math
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

RADII: tuple[float, ...] = (0.45, 0.5, 0.55, 0.6, 0.65, 0.7)
GIVENS: tuple[str, ...] = ("EAG", "D1", "C4")

# Letters by role, in the source's order: A the point of contact, B and F where
# the tangent at C cuts the larger circle, C its point of contact, D on AF, E where
# the two tangents meet, G where AC produced meets the larger circle. O is left out.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "C", "D", "E", "F", "G"),
    ("P", "Q", "R", "S", "T", "U", "V"),
    ("K", "L", "M", "N", "P", "Q", "R"),
    ("M", "N", "P", "Q", "R", "S", "T"),
    ("H", "J", "K", "L", "M", "N", "P"),
)
_ROLES = ("A", "B", "C", "D", "E", "F", "G")

# Each numbered angle: (vertex role, number, its two rays). Ĝ carries no number.
NUMBERED: tuple[tuple[str, str, str, str], ...] = (
    ("A", "1", "E", "B"),
    ("A", "2", "B", "C"),
    ("A", "3", "C", "F"),
    ("B", "1", "E", "A"),
    ("B", "2", "A", "C"),
    ("C", "1", "B", "A"),
    ("C", "2", "A", "D"),
    ("C", "3", "D", "F"),
    ("C", "4", "F", "G"),
    ("D", "1", "A", "C"),
    ("D", "2", "C", "F"),
    ("F", "1", "A", "C"),
    ("F", "2", "C", "G"),
)
_MIN_ANGLE = 15  # degrees: the room a numeral needs between its rays
_MIN_GAP = 0.3  # radii: how near two points may come before their labels collide
_MAX_E = 2.2  # radii: how far E may fall from the centre's vertical


class LayoutError(RuntimeError):
    """No well-posed figure: the tangent at C is parallel to the tangent at A, or
    no position of C works for this radius."""


def layout(k: float, phi: float) -> dict[str, tuple[float, float]]:
    """Every point of the figure for the smaller circle scaled by ``k`` about
    A = (0, −1) and C at ``phi``° on it."""
    a = (0.0, -1.0)
    oy = -1.0 + k
    c = (k * math.cos(math.radians(phi)), oy + k * math.sin(math.radians(phi)))
    ux, uy = -(c[1] - oy), c[0]  # along the tangent at C
    if abs(uy) < 1e-9:
        raise LayoutError("the tangent at C is parallel to the tangent at A")
    e = (c[0] + (-1.0 - c[1]) / uy * ux, -1.0)
    # C + s·u on the unit circle: a quadratic in s, one root either side of C
    qa = ux * ux + uy * uy
    qb = 2 * (c[0] * ux + c[1] * uy)
    qc = c[0] ** 2 + c[1] ** 2 - 1
    root = math.sqrt(qb * qb - 4 * qa * qc)
    p1, p2 = (
        (c[0] + s * ux, c[1] + s * uy)
        for s in ((-qb - root) / (2 * qa), (-qb + root) / (2 * qa))
    )
    b, f = (p1, p2) if math.dist(p1, e) < math.dist(p2, e) else (p2, p1)
    g = (a[0] + (c[0] - a[0]) / k, a[1] + (c[1] - a[1]) / k)
    d = (a[0] + k * (f[0] - a[0]), a[1] + k * (f[1] - a[1]))
    return {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f, "G": g}


def angle(pt: dict, v: str, a: str, b: str) -> float:
    """The angle at ``v`` between the rays to ``a`` and ``b``, in degrees."""
    (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
    t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))


def well_posed(pt: dict) -> bool:
    eaf = angle(pt, "A", "E", "F")
    parts = angle(pt, "A", "E", "B") + angle(pt, "A", "B", "G")
    parts += angle(pt, "A", "G", "F")
    gaps = (math.dist(pt[p], pt[q]) for p in pt for q in pt if p < q)
    return (
        abs(parts - eaf) < 1e-6
        and abs(pt["E"][0]) <= _MAX_E
        and min(gaps) >= _MIN_GAP
        and min(angle(pt, v, a, b) for v, _, a, b in NUMBERED) >= _MIN_ANGLE
    )


def _gen(rng: random.Random) -> dict:
    k = rng.choice(RADII)
    for _ in range(400):
        phi = rng.randint(91, 269)
        try:
            pt = layout(k, phi)
        except LayoutError:
            continue
        if well_posed(pt):
            break
    else:
        raise LayoutError(f"no layout for k = {k}")
    given = rng.choice(GIVENS)
    return {
        "k": k,
        "phi": phi,
        "given": given,
        "letter": rng.choice(("x", "y")),
        "product_form": rng.choice(("product", "quotient")),
        "square_form": rng.choice(("quotient", "product")),
        "labels": dict(zip(_ROLES, rng.choice(_NAMINGS))),
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "variant": f"tct-{given}",
    }


touching_circles_tangent = Problem(
    id="touching_circles_tangent",
    type_id="similar_triangles",
    name="Two circles touching, a tangent to the smaller: four angles, three riders",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2024 November P2", question="11", marks=20),
)
