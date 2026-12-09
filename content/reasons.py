"""
More wordings a geometry reason is accepted in, per theorem id, beyond the
shorthand each family lists. ``widen`` adds them to a family's reason set.

Two sources, kept apart so the DBE-derived one can move out of this repo (to an
addon, as lang-pages does) without touching the other:

- ``DBE``: the acceptable reason(s) and the theorem statement in DBE, Mathematics
  Grade 12 Examination Guidelines (2021), §4.1 "Acceptable reasons: Euclidean
  Geometry". The statements are the CAPS FET Mathematics (2011) ones, which restate
  Euclid (Elements, Book III for the circle theorems). The guidelines encourage the
  short forms, so a statement earns the reason as well. Only the part of a
  statement that names the theorem is listed: a wording is matched as a run of
  whole words, so it must be what a learner writes, not the full sentence.
- ``INTERNATIONAL``: the names other curricula and textbooks use ("alternate
  segment theorem", "intercept theorem"), which a learner or a model may write
  instead. A name that means different theorems in different places stays out:
  "Thales' theorem" is the angle in a semicircle in one tradition and the
  intercept theorem in another; "inscribed angle theorem" covers both the angle at
  the centre and the same segment.

A wording here must name its theorem and only it: tests/test_reason_matching.py
checks that every wording of a step's set names its own id and no other. Symbol
spellings (∆/Δ/△, ∥/||, ⟂/⊥) are one to the matcher, so each is listed once.
"""

from __future__ import annotations

DBE: dict[str, list[str]] = {
    # lines
    "alternate_angles": ["alt ∠s"],
    "cointerior_angles": ["co-int ∠s"],
    # triangles
    "angles_sum_triangle": ["sum of ∠s in △", "int ∠s △"],
    "angles_opp_equal_sides": ["∠s opp equal sides", "angles opposite the equal sides"],
    "prop_theorem": [
        "line || one side of △",
        "line drawn parallel to one side of a triangle",
    ],
    "converse_prop_theorem": ["line divides two sides of △ in prop"],
    "similar_triangles": ["||| △s", "equiangular △s"],
    "midpoint_theorem": ["midpt theorem"],
    # circles
    "tan_perp_radius": [
        "tan ⊥ radius",
        "tan ⊥ diameter",
        "tangent to a circle is perpendicular to the radius",
    ],
    "centre_double_circumference": [
        "∠ at centre = 2 × ∠ at circumference",
        "angle subtended by an arc at the centre",
    ],
    "angle_in_semicircle": [
        "∠s in semi-circle",
        "diameter subtends right angle",
        "∠ in ½ ○",
        "angle subtended by the diameter",
    ],
    "same_segment": [
        "∠s in the same seg",
        "angles subtended by a chord of the circle, on the same side",
    ],
    "equal_chords_equal_angles": [
        "equal chords; equal ∠s",
        "equal chords subtend equal angles",
    ],
    "opp_angles_cyclic_quad": [
        "opp ∠s of cyclic quad",
        "opposite angles of a cyclic quadrilateral",
    ],
    "ext_angle_cyclic_quad": [
        "ext ∠ of cyclic quad",
        "exterior angle of a cyclic quadrilateral",
    ],
    "tan_chord": [
        "tan chord theorem",
        "angle between the tangent to a circle and the chord",
        "angle in the alternate segment",
    ],
    # quadrilaterals
    "opp_angles_parallelogram": [
        "opp ∠s of ||m",
        "opposite angles of a parallelogram",
    ],
}

INTERNATIONAL: dict[str, list[str]] = {
    "alternate_angles": ["alternate interior angles"],
    "cointerior_angles": ["consecutive interior angles", "same-side interior angles"],
    "angles_sum_triangle": ["angle sum of a triangle", "triangle angle sum"],
    "angles_opp_equal_sides": ["isosceles triangle theorem"],
    "prop_theorem": [
        "intercept theorem",
        "theorem of intercepts",
        "basic proportionality theorem",
        "bpt",
        "side splitter theorem",
    ],
    "centre_double_circumference": [
        "angle subtended by a chord at the centre",
        "angle at the centre is double",
        "central angle theorem",
    ],
    "angle_in_semicircle": ["angle subtended by a diameter"],
    "same_segment": [
        "angles subtended by the same chord",
        "angles subtended by the same arc",
    ],
    "equal_chords_equal_angles": ["angles subtended by equal chords"],
    "tan_chord": ["tangent chord theorem", "alternate segment theorem"],
}


def widen(reason_set: dict[str, list[str]]) -> dict[str, list[str]]:
    """``reason_set`` with the DBE and international wordings added after each
    id's own, in order and without repeats. The first wording, the one a menu
    shows, is kept."""
    return {
        rid: list(
            dict.fromkeys([*wordings, *DBE.get(rid, []), *INTERNATIONAL.get(rid, [])])
        )
        for rid, wordings in reason_set.items()
    }
