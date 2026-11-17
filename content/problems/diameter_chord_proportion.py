"""
Circle geometry — ``diameter_chord_proportion`` (2024 November P2 10.2): O is the
centre of a circle, P, W and S lie on it with PW a diameter, OR ⊥ PS at R, PS is
produced to T, and SW meets OT at V. Printed: ST, and OV : OT = 1 : n (the
source's) or, as often, OV : VT = 1 : (n − 1).

    ratio    prove OR : WS = 1 : 2    PR = RS (line from centre ⊥ chord), PO = OW
                                      (radii), so OR = ½WS (midpoint theorem in
                                      △PWS)
    length   PT (or RT)               RO ∥ SW, so OV/VT = RS/ST (prop theorem in
                                      △TRO); RS = ST/(n − 1), PR = RS, then
                                      PT = PR + RS + ST (or RT = RS + ST)

**The figure is the geometry.** In layout units the circle has radius 1 and the
chord PS lies along y = −c with R = (0, −c) its midpoint, so RS = h = √(1 − c²),
P = (−h, −c), S = (h, −c) and W = −P = (h, c). T = (nh, −c) makes ST = (n − 1)·RS,
and V = OT/n lies on SW (the line x = h), so the printed ratio is the drawn one.
The radius is never printed, so h is free: only the ratio ST : RS is held to the
numbers.

**The draw.** n is a whole number from 2 to 6 (the source's is 4) and RS a whole
number from 1 to 20 (the source's is 5), so ST = (n − 1)·RS is whole and so are
both answers. h runs from 0,3 (room for R's and S's letters, and O clear of the
chord) up to 0,8 and to 2,6/n, so T is at most 2,6 radii along the chord from
R and within 2,8 of the centre — the room the figure has in its viewport. The
ratio is printed in either form, the length asked is PT (the source's) or RT, and
the six letters (O always the centre) and the pose vary.

Engine-graded: 10.2.2's length (1). 10.2.1's proof and the working of 10.2.2 are
marked by hand.

Anchor: 2024 November P2 Q10.2 (9).
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# Letters by role, in the source's order: P, W (the diameter's far end), S, R (the
# foot of the perpendicular), T, V. The centre is always O; I is left out.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("P", "W", "S", "R", "T", "V"),
    ("A", "B", "C", "D", "E", "F"),
    ("K", "L", "M", "N", "P", "Q"),
    ("D", "E", "F", "G", "H", "J"),
    ("X", "Y", "Z", "W", "T", "V"),
)
ROLES = ("P", "W", "S", "R", "T", "V")
N_RANGE = (2, 6)
RS_RANGE = (1, 20)
H_MIN, H_MAX, T_REACH = 0.3, 0.8, 2.6
RATIO_FORMS: tuple[str, ...] = ("OT", "VT")  # OV : OT = 1 : n, or OV : VT = 1 : n−1
ASKS: tuple[str, ...] = ("PT", "RT")


def _gen(rng: random.Random) -> dict:
    n = rng.randint(*N_RANGE)
    rs = rng.randint(*RS_RANGE)
    st = (n - 1) * rs
    ask = rng.choice(ASKS)
    h = round(rng.uniform(H_MIN, min(H_MAX, T_REACH / n)), 3)
    c = math.sqrt(1 - h * h)
    pts = {
        "O": (0.0, 0.0),
        "P": (-h, -c),
        "W": (h, c),
        "S": (h, -c),
        "R": (0.0, -c),
        "T": (n * h, -c),
        "V": (h, -c / n),
    }
    length = (n + 1) * rs if ask == "PT" else n * rs
    return {
        "n": n,
        "rs": rs,
        "st": st,
        "ask": ask,
        "ratio_form": rng.choice(RATIO_FORMS),
        "labels": dict(zip(ROLES, rng.choice(_NAMINGS))),
        "h": h,
        "pts": pts,
        "pose": {
            "rotate_deg": round(rng.uniform(-30, 30) + rng.choice((0, 180)), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_length": sympy.Integer(length),
        "variant": "dcp",
    }


diameter_chord_proportion = Problem(
    id="diameter_chord_proportion",
    type_id="circle_geometry",
    name="Diameter and a perpendicular to a chord: a half, then a length by proportion",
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
    corpus_anchor=CorpusAnchor(paper="2024 November P2", question="10.2", marks=9),
)
