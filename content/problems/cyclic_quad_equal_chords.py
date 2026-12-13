"""
Circle geometry — ``cyclic_quad_equal_chords`` (2026 May/June P2 9.2): five points
A, B, C, D, E on a circle, BA produced to F, the chords BE and BD drawn from B, and
the angles numbered at their vertices. Given B̂₂ = ∠EBD = b and Ĉ = ∠BCD = c:

    opposite      Ê₂ = ∠BED = 180° − c          opp ∠s of cyclic quad BCDE
    equal_chords  B̂₃ = ∠DBC = b, given ED = DC  equal chords, equal ∠s
    exterior      D̂₁ = ∠BDE = c − b             ∠s of △BDE
                  Â₂ = ∠FAE = D̂₁ = c − b        ext ∠ of cyclic quad ABDE

**The method.** Each part is a two-column statement and reason. The third takes two
steps: the triangle BDE gives D̂₁ from the first part's Ê₂ and the given B̂₂, then the
exterior angle of ABDE at A equals the interior opposite angle at D.

**The figure is the geometry.** Going round the circle B → C → D → E → A, the arcs
are set so every printed angle is the drawn one: CD = DE = 2b (B̂₃ = B̂₂, and the
chords ED and DC are equal, as 9.2.2 gives), BC = 360° − 2(b + c) (so the arc BAED
that Ĉ stands on is 2c), and the remaining 2(c − b) is split between EA and AB.

**The draw.** b is a whole number from 18° to 40° and c from b + 36° to 160° − b:
the bounds keep every arc at least 36° (CD and DE are 2b; EA + AB is 2(c − b), each
part at least 30°; BC is 360° − 2(b + c)), which is the room the numbered angle
labels need at each vertex. The source's b = 27°, c = 88° is inside. A coincidence
such as Â₂ = B̂₂ (c = 2b) is well-posed and kept; the memo names it.

Engine-graded: each part's final angle and its reason (value_and_reason, 1 + 1).
The third part's triangle step (D̂₁) is its third mark, marked by hand.

Anchor: 2026 May/June P2 Q9.2 (7).
"""

from __future__ import annotations

import random

import sympy

from content.problems.cyclic_quad_opposite_angles import CYCLIC_QUAD_REASONS
from content.reasons import widen
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# The two cyclic-quad theorems and their distractors, plus the equal-chords theorem
# and the triangle sum — each a right answer for one part and a wrong one elsewhere.
REASONS: dict[str, list[str]] = widen(
    {
        **CYCLIC_QUAD_REASONS,
        "equal_chords_equal_angles": [
            "equal chords subtend equal angles",
            "equal chords, equal angles",
            "equal chords; equal angles",
            "equal chords equal ∠s",
            "equal chords; equal ∠s",
            "equal chords, equal ∠s",
            "equal chords subtend equal ∠s",
        ],
        "angles_sum_triangle": [
            "sum of angles in a triangle",
            "sum of ∠s in a △",
            "∠s of a △",
            "∠s of △",
            "angles of a triangle",
            "interior angles of a triangle",
        ],
    }
)

# Letters by role, in the source's order: A, B, C, D, E on the circle and F on BA
# produced. O and I are left out (read as 0 and 1).
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "C", "D", "E", "F"),
    ("P", "Q", "R", "S", "T", "U"),
    ("K", "L", "M", "N", "P", "Q"),
    ("G", "H", "J", "K", "L", "M"),
    ("R", "S", "T", "U", "V", "W"),
)
_ROLES = ("A", "B", "C", "D", "E", "F")
_MIN_SIDE = 30  # degrees of arc each of EA and AB keeps


def _step(part: str, value_key: str, reason_key: str, **routes) -> dict:
    return {
        "kind": "value_and_reason",
        "marks_possible": 2,
        "value_key": value_key,
        "part": part,
        "value_kind": "symbolic_equality",
        "reason_key": reason_key,
        "reason_set": REASONS,
        "normalize": ["whitespace"],
        **routes,
    }


def _gen(rng: random.Random) -> dict:
    b = rng.randint(18, 40)
    c = rng.randint(b + 36, 160 - b)
    names = rng.choice(_NAMINGS)

    rest = 2 * (c - b)  # arc E → A → B
    arc_ea = rng.randint(_MIN_SIDE, rest - _MIN_SIDE)
    arcs = {
        "BC": 360 - 2 * (b + c),
        "CD": 2 * b,
        "DE": 2 * b,
        "EA": arc_ea,
        "AB": rest - arc_ea,
    }
    # positions in layout degrees, anticlockwise from B
    pos, at = {}, 180.0
    for role, arc in zip("BCDEA", ("BC", "CD", "DE", "EA", "AB")):
        pos[role] = at % 360
        at += arcs[arc]

    e2 = 180 - c
    d1 = c - b
    return {
        "b": b,
        "c": c,
        "e2": e2,
        "d1": d1,
        "labels": dict(zip(_ROLES, names)),
        "arcs": arcs,
        "pos": pos,
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_opposite": sympy.Integer(e2),
        "reason_opposite": "opp_angles_cyclic_quad",
        "answer_equal_chords": sympy.Integer(b),
        "reason_equal_chords": "equal_chords_equal_angles",
        "answer_exterior": sympy.Integer(d1),
        "reason_exterior": "ext_angle_cyclic_quad",
        "variant": "cqec",
    }


cyclic_quad_equal_chords = Problem(
    id="cyclic_quad_equal_chords",
    type_id="circle_geometry",
    name="Five points on a circle: opposite angle, equal chords, exterior angle",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("opposite", "answer_opposite", "reason_opposite"),
        _step("equal_chords", "answer_equal_chords", "reason_equal_chords"),
        # the part's own working: ∠s of △BDE for D̂₁, then the exterior angle
        _step(
            "exterior",
            "answer_exterior",
            "reason_exterior",
            reason_may_add=["angles_sum_triangle"],
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="9.2", marks=7),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry(
            {cyclic_quad_equal_chords.id: cyclic_quad_equal_chords}
        )
    )
    for seed in range(6):
        p = engine.instantiate(cyclic_quad_equal_chords.id, seed=seed).params
        print(f"seed {seed}: b={p['b']} c={p['c']} E2={p['e2']} A2={p['d1']}")
        print("    arcs", p["arcs"])
