"""
Circle geometry — ``centre_cyclic_quad_in_x`` (2023 November P2 8.2): O is the
centre of a circle and ABCD a cyclic quadrilateral, with the radii OB and OD drawn.
Printed: the angle at the centre on C's side, Ô₁ = px + q, and the angle at C,
Ĉ = rx + s, both in a letter (x or y). Asked: the letter's value, with reasons.

    Â = ½Ô₁ = (p/2)x + q/2          ∠ at centre = 2 × ∠ at circumference
    Â + Ĉ = 180°                    opp ∠s of cyclic quad
    (p/2 + r)x = 180° − q/2 − s, so x

**The figure is the geometry.** The circle has radius 1 about O, and the vertices
go B, C, D, A counter-clockwise from B at 0°. The arc BCD, the one Â stands on, is
2α, so the drawn Â is α, the drawn Ĉ is 180° − α and the drawn Ô₁ (the angle BOD
on C's side) is 2α, reflex when α > 90°, as the source's is (228°). C sits 35 % to
65 % of the way along its arc and A along the other, so no two vertices crowd.

**The draw.** α, the drawn Â, is a whole number from 40° to 140°: the arcs BCD and
DAB are then each at least 80°, room for a vertex and its letter in each. The
letter's value x is a whole number from 10 to 40 (the source's is 32), drawn
independently of α. p is 2, 4 or 6 and r 1, 2 or 3 (the source's are 4 and 1);
q = 2α − px and s = 180° − α − rx follow, so they may be zero or negative, at
their natural rate. p is even so that Â's expression has whole coefficients:
halves would be a new kind of number. The four letters come from a set in a
random rotation, so which letter carries Ĉ varies, and the pose varies.

Engine-graded: the value (1). The two statements with their reasons are marked by
hand.

Anchor: 2023 November P2 Q8.2 (5).
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

ROLES = ("A", "B", "C", "D")  # in order round the circle; O is the centre
_LETTER_SETS: tuple[str, ...] = ("ABCD", "PQRS", "KLMN", "DEFG", "WXYZ", "EFGH")
ALPHA_RANGE = (40, 140)  # the drawn Â
X_RANGE = (10, 40)
P_CHOICES = (2, 4, 6)  # Ô₁ = px + q
R_CHOICES = (1, 2, 3)  # Ĉ = rx + s
VARS = ("x", "y")


def _gen(rng: random.Random) -> dict:
    alpha = rng.randint(*ALPHA_RANGE)
    x = rng.randint(*X_RANGE)
    p = rng.choice(P_CHOICES)
    r = rng.choice(R_CHOICES)
    q = 2 * alpha - p * x
    s = 180 - alpha - r * x
    letters = rng.choice(_LETTER_SETS)
    k = rng.randrange(4)
    labels = {role: letters[(i + k) % 4] for i, role in enumerate(ROLES)}

    arc_bcd = 2 * alpha
    pos = {
        "B": 0.0,
        "C": arc_bcd * rng.uniform(0.35, 0.65),
        "D": float(arc_bcd),
        "A": arc_bcd + (360 - arc_bcd) * rng.uniform(0.35, 0.65),
    }
    pts = {"O": (0.0, 0.0)}
    for role in ROLES:
        t = math.radians(pos[role])
        pts[role] = (math.cos(t), math.sin(t))
    return {
        "var": rng.choice(VARS),
        "x": x,
        "alpha": alpha,
        "p": p,
        "q": q,
        "r": r,
        "s": s,
        "labels": labels,
        "pts": pts,
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.8, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer": sympy.Integer(x),
    }


centre_cyclic_quad_in_x = Problem(
    id="centre_cyclic_quad_in_x",
    type_id="circle_geometry",
    name="Cyclic quad with the centre: angles in x, find x",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P2", question="8.2", marks=5),
)
