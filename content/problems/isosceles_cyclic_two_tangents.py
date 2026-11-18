"""
Euclidean geometry — ``isosceles_cyclic_two_tangents`` (2023 November P2 10):
PQRS is a cyclic quadrilateral with PQ = PR. The tangents at P and R meet at A,
which is on QS produced; RS produced meets the tangent AP at B, PS produced meets
the tangent AR at C, and PR cuts QS at M. Three riders, no numbers:

    equal     Ŝ₂ = Ŝ₃           ext ∠ of cyclic quad, ∠s opposite equal sides,
                                ∠s in the same segment
    cyclic    SMRC is cyclic    tan-chord theorem, Ŝ₃ from the first part,
                                converse ext ∠ of cyclic quad
    tangent   RP touches the    ext ∠ of △ twice, tan-chord theorem, converse
              circle PSA at P   tan-chord theorem

**The figure is the geometry.** The circle is the unit circle with P at its foot,
so the tangent at P is horizontal. Q and R are at t° either side of P (PQ = PR by
symmetry in the diameter through P). A is the pole of PR, (−tan(t/2), −1), where
the tangents at P and R meet; S is the second point where QA cuts the circle, so
A is on QS produced by construction. B, C and M are the intersections the stem
names.

**The draw.** t is a whole number of degrees from 104 to 134: below that S and B
crowd each other (closer than 0,32 radii), above it the angle at A between AS and
AR is too narrow for its numeral and A runs past 2,6 radii from the centre. Every
numbered angle is then at least about 17° wide. The seven point letters and the
pose vary; no printed number depends on t.

Engine-graded: nothing. The three proofs are marked by hand.

Anchor: 2023 November P2 Q10 (15).
"""

from __future__ import annotations

import math
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

T_RANGE = (104, 134)
ROLES = ("P", "Q", "R", "S", "A", "B", "C", "M")
# Letters by role, the cyclic quad named in order; O is the centre's, I a one.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("P", "Q", "R", "S", "A", "B", "C", "M"),
    ("A", "B", "C", "D", "E", "F", "G", "H"),
    ("K", "L", "M", "N", "T", "U", "V", "W"),
    ("D", "E", "F", "G", "P", "Q", "R", "S"),
    ("W", "X", "Y", "Z", "T", "U", "V", "K"),
)

# Each numbered angle: (vertex role, number, its two rays).
NUMBERED: tuple[tuple[str, str, str, str], ...] = (
    ("S", "1", "A", "B"),
    ("S", "2", "B", "P"),
    ("S", "3", "P", "Q"),
    ("R", "1", "A", "S"),
    ("R", "2", "S", "P"),
    ("R", "3", "P", "Q"),
    ("P", "1", "A", "S"),
    ("P", "2", "S", "R"),
    ("P", "3", "R", "Q"),
    ("A", "1", "P", "S"),
    ("A", "2", "S", "R"),
)


def _meet(p1, p2, p3, p4) -> tuple[float, float]:
    """Where line p1p2 meets line p3p4."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, p3, p4
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    s = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
    return (x1 + s * (x2 - x1), y1 + s * (y2 - y1))


def _second_on_circle(p, q) -> tuple[float, float]:
    """The other point where line pq meets the unit circle, p being on it."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    s = -2 * (p[0] * dx + p[1] * dy) / (dx * dx + dy * dy)
    return (p[0] + s * dx, p[1] + s * dy)


def layout(t: float) -> dict[str, tuple[float, float]]:
    """Every point of the figure for Q and R at ``t``° either side of P."""
    r = math.radians(t)
    p, q, rr = (0.0, -1.0), (math.sin(r), -math.cos(r)), (-math.sin(r), -math.cos(r))
    a = (-math.tan(r / 2), -1.0)
    s = _second_on_circle(q, a)
    return {
        "P": p,
        "Q": q,
        "R": rr,
        "S": s,
        "A": a,
        "B": _meet(rr, s, p, a),
        "C": _meet(p, s, rr, a),
        "M": _meet(p, rr, q, s),
    }


def _gen(rng: random.Random) -> dict:
    t = rng.randint(*T_RANGE)
    return {
        "t": t,
        "pts": layout(t),
        "labels": dict(zip(ROLES, rng.choice(_NAMINGS))),
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "variant": "ictt",
    }


isosceles_cyclic_two_tangents = Problem(
    id="isosceles_cyclic_two_tangents",
    type_id="circle_geometry",
    name="An isosceles cyclic quad and two tangents: three riders",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2023 November P2", question="10", marks=15),
)
