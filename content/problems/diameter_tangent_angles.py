"""
Circle geometry — ``diameter_tangent_angles`` (2025 November P2 9.2): a circle
with centre O and diameter PF, the tangent at F, and a line from a point M on the
tangent through O that cuts the circle at L, between M and O; the chord PL is
drawn and P̂ = θ is given in degrees. The parts:

- **central**: Ô₂ = LÔF = 2θ (∠ at centre = 2 × ∠ at circumference, on arc LF);
- **tangent**: PF̂M = 90° (tangent ⊥ radius), then M̂ = 180° − 90° − 2θ = 90° − 2θ
  (∠s of △MOF).

**The method.** Each part is a two-column line or two: the theorem the part
turns on, then (for M̂) the triangle. The memo also takes the other route to Ô₂,
OL = OP so OL̂P = P̂ (∠s opp equal radii), then Ô₂ = 2θ as the exterior angle of
△OLP; the reason set for that part accepts the exterior angle as well.

**The figure is the geometry.** P is at the top of the unit circle and F at the
foot, so the tangent at F is horizontal; L is 2θ round from F, so the drawn P̂,
Ô₂ and M̂ are θ, 2θ and 90° − 2θ, and M is where OL produced meets the tangent.

**The draw.** θ is a whole number from 20° to 33° (the source has 32°). 2θ < 90°
is what makes the line OL meet the tangent on L's side at all; the bounds are the
diagram's room: OM = 1/cos 2θ radii, so θ ≤ 33° keeps M within 2,5 radii of O (past
that the circle shrinks on the page and P̂'s label meets Ô₁'s numeral),
and LM = OM − 1, so θ ≥ 20° keeps M at least 0,3 radii clear of L for both
letters. The point letters vary (O stays the centre), and the pose turns the figure.

Engine-graded: each part's value with the theorem it turns on (value_and_reason,
1 + 1). The PF̂M = 90° line of the second part is marked by hand.

Anchor: 2025 November P2 Q9.2 (5).
"""

from __future__ import annotations

import random

from content.problems.cyclic_quad_equal_chords import REASONS as _CYCLIC_REASONS
from content.problems.tangent_chord_angle_chase import (
    ANGLES_OPP_EQUAL_SIDES,
    TAN_PERP_RADIUS,
    TANGENT_CHORD_REASONS,
)
from content.reasons import widen
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

THETAS = range(20, 34)


_EXTERIOR_ANGLE = [
    "ext ∠ of △",
    "ext ∠ of δ",  # "ext ∠ of Δ", lower-cased by the verifier
    "ext ∠ of ∆",
    "ext ∠ of triangle",
    "exterior angle of a triangle",
    "exterior angle of triangle",
    "ext angle of triangle",
    "ext angle of a triangle",
]

# Real circle theorems shared by both parts: each one a right answer for one and
# a distractor for the other.
_SHARED: dict[str, list[str]] = widen(
    {
        **TANGENT_CHORD_REASONS,
        "angles_sum_triangle": _CYCLIC_REASONS["angles_sum_triangle"],
        "angles_opp_equal_sides": ANGLES_OPP_EQUAL_SIDES,
        "tan_perp_radius": TAN_PERP_RADIUS,
    }
)

# 9.2.1: the centre theorem, or (the memo's other route) the exterior angle of the
# isosceles △OLP.
CENTRAL_REASONS: dict[str, list[str]] = widen(
    {
        **_SHARED,
        "centre_double_circumference": [
            *TANGENT_CHORD_REASONS["centre_double_circumference"],
            *_EXTERIOR_ANGLE,
        ],
    }
)
TANGENT_REASONS: dict[str, list[str]] = _SHARED

# Letters by role: P and F the diameter's ends, L on the circle, M on the
# tangent. O stays the centre; I is left out (a one).
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("P", "F", "L", "M"),
    ("A", "B", "C", "D"),
    ("K", "N", "R", "S"),
    ("Q", "T", "W", "V"),
    ("E", "G", "H", "J"),
)
_ROLES = ("P", "F", "L", "M")


def _step(part: str, reasons: dict[str, list[str]], **routes) -> dict:
    return {
        "kind": "value_and_reason",
        "marks_possible": 2,
        "value_key": f"answer_{part}",
        "part": part,
        "value_kind": "symbolic_equality",
        "reason_key": f"reason_{part}",
        "reason_set": reasons,
        "normalize": ["whitespace"],
        **routes,
    }


def _gen(rng: random.Random) -> dict:
    theta = rng.choice(THETAS)
    names = rng.choice(_NAMINGS)
    return {
        "theta": theta,
        "labels": {"O": "O", **dict(zip(_ROLES, names))},
        # layout degrees on the unit circle: P at the top, F at the foot, L 2θ
        # round from F on the left
        "pos": {"P": 90.0, "F": 270.0, "L": 270.0 - 2.0 * theta},
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_central": 2 * theta,
        "reason_central": "centre_double_circumference",
        "answer_tangent": 90 - 2 * theta,
        "reason_tangent": "tan_perp_radius",
        "variant": "dta",
    }


diameter_tangent_angles = Problem(
    id="diameter_tangent_angles",
    type_id="circle_geometry",
    name="Diameter and tangent: the angle at the centre, then a triangle",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # Ô₂: the centre theorem, or the memo's other route, OL̂P = P̂ (∠s opp
        # equal radii) then the exterior angle of △OLP (its wordings count as
        # the centre theorem's) or, unfolded, the angles of △OLP
        _step(
            "central",
            CENTRAL_REASONS,
            reason_may_add=["angles_opp_equal_sides"],
            reason_routes=[
                {"needs": ["angles_opp_equal_sides", "angles_sum_triangle"]}
            ],
        ),
        # M̂: tan ⊥ radius, then the angles of △MOF
        _step("tangent", TANGENT_REASONS, reason_may_add=["angles_sum_triangle"]),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P2", question="9.2", marks=5),
)
