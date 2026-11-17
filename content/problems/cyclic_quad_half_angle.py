"""
Circle geometry — ``cyclic_quad_half_angle`` (2024 November P2 9): A, B, C, D lie
on a circle in that order, BC is produced to E and the diagonal AC is drawn. The
angles at A and C are numbered: Â₁ = CÂD, Â₂ = BÂC, Ĉ₁ = DĈE (the exterior
angle), Ĉ₂ = AĈD, Ĉ₃ = BĈA. Printed: Â₂ and Ĉ₁ in degrees, and Â₁ = ½B̂ (or,
as often, B̂ = 2Â₁).

    exterior   Â₁ = Ĉ₁ − Â₂          ext ∠ of cyclic quad (Ĉ₁ = DÂB = Â₁ + Â₂)
    isosceles  prove AD = DC          B̂ = 2Â₁, D̂ = 180° − B̂ (opp ∠s of cyclic
                                      quad), Ĉ₂ = 180° − D̂ − Â₁ (∠s of △ACD) = Â₁,
                                      so the sides opposite are equal

**The method.** The exterior angle at C equals the interior opposite angle DÂB,
which the diagonal splits into Â₁ and Â₂. The relation Â₁ = ½B̂ then gives B̂, the
opposite angle gives D̂, and the triangle ACD gives Ĉ₂ = B̂ − Â₁ = Â₁.

**The figure is the geometry.** With Â₁ = t and Â₂ = a, going round the circle
A → B → C → D the arcs are AB = 2(180° − 2t − a) (the arc Ĉ₃ stands on), BC = 2a,
CD = 2t and DA = 2t, so B̂ stands on 4t and every printed angle is the drawn one.
E sits on BC produced beyond C.

**The draw.** t is a whole number from 15° to 75° and a from 15° to 165° − 2t:
each bound keeps one of the arcs at least 30° (Ĉ₃ = 180° − 2t − a, Â₂ = a,
Â₁ = Ĉ₂ = t), the room a numeral needs at its vertex and the gap two vertices
need. The source's t = 40°, a = 46° (so Ĉ₁ = 86°) is inside. The relation is
printed as Â₁ = ½B̂ (the source's) or B̂ = 2Â₁; the five letters and the pose vary.

Engine-graded: 9.1's value and reason (value_and_reason, 1 + 1). 9.2's proof is
marked by hand.

Anchor: 2024 November P2 Q9 (6).
"""

from __future__ import annotations

import random

import sympy

from content.problems.cyclic_quad_opposite_angles import CYCLIC_QUAD_REASONS
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# Letters by role, in the source's order: A, B, C, D round the circle and E on BC
# produced. O and I are left out (read as 0 and 1).
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "C", "D", "E"),
    ("P", "Q", "R", "S", "T"),
    ("K", "L", "M", "N", "P"),
    ("D", "E", "F", "G", "H"),
    ("W", "X", "Y", "Z", "V"),
)
_ROLES = ("A", "B", "C", "D", "E")
MIN_ANGLE = 15  # degrees: each numbered angle, so each arc is at least 30°
RELATIONS: tuple[str, ...] = ("half", "double")


def _gen(rng: random.Random) -> dict:
    t = rng.randint(MIN_ANGLE, 90 - MIN_ANGLE)
    a = rng.randint(MIN_ANGLE, 180 - MIN_ANGLE - 2 * t)
    c3 = 180 - 2 * t - a
    arcs = {"AB": 2 * c3, "BC": 2 * a, "CD": 2 * t, "DA": 2 * t}
    # positions in layout degrees, anticlockwise from A
    pos, at = {}, 90.0
    for role, arc in zip("ABCD", ("AB", "BC", "CD", "DA")):
        pos[role] = at % 360
        at += arcs[arc]
    return {
        "t": t,
        "a2": a,
        "c1": t + a,
        "relation": rng.choice(RELATIONS),
        "labels": dict(zip(_ROLES, rng.choice(_NAMINGS))),
        "arcs": arcs,
        "pos": pos,
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_exterior": sympy.Integer(t),
        "reason_exterior": "ext_angle_cyclic_quad",
        "variant": "cqha",
    }


cyclic_quad_half_angle = Problem(
    id="cyclic_quad_half_angle",
    type_id="circle_geometry",
    name="Cyclic quad with a diagonal: a split angle, then two equal sides",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "value_and_reason",
            "marks_possible": 2,
            "value_key": "answer_exterior",
            "part": "exterior",
            "value_kind": "symbolic_equality",
            "reason_key": "reason_exterior",
            "reason_set": CYCLIC_QUAD_REASONS,
            "normalize": ["whitespace"],
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 November P2", question="9", marks=6),
)
