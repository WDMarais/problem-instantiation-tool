"""
Circle geometry — ``chord_through_small_circle`` (2023 November P2 8.3), numbers
only. O is the centre of the larger circle and OB a diameter of the smaller one;
the larger circle's chord AB meets the smaller circle again at M.

    right   OM̂B = 90°   (∠ in semi-circle: OB is the smaller circle's diameter)
    length  MB = ½AB    (line from centre ⊥ chord bisects chord), then
            Pythagoras in △OMB for OB (mode "OB", the source's) or OM (mode "OM")

**The figure is the geometry.** B is on the larger circle, so OB is its radius R;
the smaller circle's centre is the midpoint of OB. M is the foot of the
perpendicular from O to AB (the angle in the semicircle makes it so), at a/R of
OB from O at the angle φ = arccos(a/R) from OB, and A is B reflected in OM.

**The draw.** R (= OB) is a whole number from 4 to 20 and a (= OM) a whole number
with 0.3 ≤ a/R ≤ 0.9: below that M crowds O's label, above it MB is too short for
M's. AB = 2√(R² − a²) is printed as the source prints it, √(4(R² − a²)) unsimplified,
and as a whole number when that is a perfect square (a Pythagorean triple, at its
natural rate). The answer, OB or OM, is whole in both modes.

Engine-graded: 8.3.1's 90° with its reason (value_and_reason, 1 + 1) and 8.3.2's
length (1). The bisection, Pythagoras and the working are marked by hand.
"""

import math
import random

import sympy

from content.problems.semicircle_perp_chord import REASONS
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

ROLES = ("A", "B", "M")
# O stays the centre; I is left out (a one).
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "M"),
    ("P", "Q", "R"),
    ("K", "L", "N"),
    ("D", "E", "F"),
    ("S", "T", "U"),
    ("C", "D", "E"),
)
R_RANGE = (4, 20)
RATIO_RANGE = (0.3, 0.9)  # a/R: label room for O and M
MODES = ("OB", "OM")


def pairs() -> list[tuple[int, int]]:
    """Every (R, a) the draw can give."""
    lo, hi = RATIO_RANGE
    return [
        (r, a)
        for r in range(R_RANGE[0], R_RANGE[1] + 1)
        for a in range(1, r)
        if lo <= a / r <= hi
    ]


_PAIRS = pairs()


def _gen(rng: random.Random) -> dict:
    big_r, a = rng.choice(_PAIRS)
    mode = rng.choice(MODES)
    phi = math.acos(a / big_r)
    m = a / big_r
    pts = {
        "O": (0.0, 0.0),
        "B": (1.0, 0.0),
        "M": (m * math.cos(phi), m * math.sin(phi)),
        "A": (math.cos(2 * phi), math.sin(2 * phi)),
        "C": (0.5, 0.0),  # the smaller circle's centre, not drawn
    }
    return {
        "mode": mode,
        "R": big_r,
        "a": a,
        "ab_sq": 4 * (big_r * big_r - a * a),
        "labels": {"O": "O", **dict(zip(ROLES, rng.choice(_NAMINGS)))},
        "pts": pts,
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_right": sympy.Integer(90),
        "reason_right": "angle_in_semicircle",
        "answer_length": sympy.Integer(big_r if mode == "OB" else a),
        "variant": f"ctsc-{mode}",
    }


chord_through_small_circle = Problem(
    id="chord_through_small_circle",
    type_id="circle_geometry",
    name="A chord through a smaller circle on a radius: the right angle, a length",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "value_and_reason",
            "marks_possible": 2,
            "value_key": "answer_right",
            "part": "right",
            "value_kind": "symbolic_equality",
            "reason_key": "reason_right",
            "reason_set": REASONS,
            "normalize": ["whitespace"],
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_length",
            "part": "length",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P2", question="8.3", marks=6),
)
