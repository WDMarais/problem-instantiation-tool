"""
Circle geometry — ``semicircle_perp_chord`` (2026 May/June P2 10): a circle with
centre O and diameter BOD, a chord AS perpendicular to BD at K, R on BS, and the
segments AB, AD, OS and OR drawn. One angle is given as a letter, x, and three
others are asked for in terms of it; then, given BR = RS, OKSR is proved cyclic.

    mode "b1": given B̂₁ = ∠ABD = x
        semicircle    D̂  = 90° − x      ∠DAB = 90° (∠ in semi-circle), ∠s of △ABD
        same_segment  B̂₂ = x            Ŝ₁ + Ŝ₂ = D̂ (∠s in the same segment),
                                        ∠s of △BKS
        isosceles     Ŝ₁ = 90° − 2x     Ŝ₂ = B̂₂ (∠s opp equal sides, OB = OS)
    mode "d": given D̂ = ∠ADB = x
        semicircle    B̂₁ = 90° − x
        same_segment  B̂₂ = 90° − x
        isosceles     Ŝ₁ = 2x − 90°

The first part is a theorem statement to complete (one of the theorems the figure
uses), and the last a proof: R̂₂ = 90° (line from the centre to the midpoint of a
chord) and K̂₃ = 90° (given), so OKSR has opposite angles supplementary.

**The method.** Each angle part is a two-column chase of two lines: the theorem
the part turns on, then a triangle (or a subtraction) to the angle asked for.

**The figure is the geometry.** B and D sit at the ends of a diameter, A and S
mirror each other across it, and R is the midpoint of BS, as 10.3 later gives. The
drawn B̂₁ is β, so A and S are 2β either side of D. β is the figure's layout only:
no printed number depends on it, and the answers are in the letter.

**The draw.** β is a whole number from 20° to 36°: under 45° puts K between O and
D, as the source's is, and keeps Ŝ₁ = 90° − 2β at least 18° wide for its numeral
(mode "d" draws the same figure, with D̂ = 90° − β the given x, so there 45° < x
and Ŝ₁ = 2x − 90° is positive). The letter is x or y; the six point letters vary
(O stays the centre); the theorem to complete is one of six; the pose varies.
B̂₂ = B̂₁ in both modes: the diameter is the chord's axis of symmetry, so that is
the figure, not a coincidence.

Engine-graded: each angle part's value, and for the first two the theorem the
step turns on (value_and_reason, 1 + 1). The rest — the first line of each chase,
the theorem statement and the proof — is marked by hand.

Anchor: 2026 May/June P2 Q10 (12).
"""

from __future__ import annotations

import random

import sympy

from content.problems.cyclic_quad_equal_chords import REASONS as _CYCLIC_REASONS
from content.problems.tangent_chord_angle_chase import TANGENT_CHORD_REASONS
from content.reasons import widen
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# The two theorems the angle parts turn on, and real circle theorems that are wrong
# for them — each a right answer for one part and a distractor for the other.
REASONS: dict[str, list[str]] = widen(
    {
        **TANGENT_CHORD_REASONS,
        "angle_in_semicircle": [
            "angle in a semi-circle",
            "angle in a semicircle",
            "angle in semicircle",
            "angle in semi-circle",
            "∠ in semi-circle",
            "∠ in semicircle",
            "∠ in a semi-circle",
            "∠s in semi-circle",
        ],
        "same_segment": [
            "angles in the same segment",
            "∠s in the same segment",
            "∠s in same segment",
            "angles in same segment",
            "same segment",
            "∠s in the same seg",
        ],
        "angles_sum_triangle": _CYCLIC_REASONS["angles_sum_triangle"],
        "angles_opp_equal_sides": [
            "angles opposite equal sides",
            "∠s opp equal sides",
            "∠s opposite equal sides",
            "isosceles triangle",
            "base angles of an isosceles triangle",
        ],
    }
)

# The theorem statements 10.1 may ask to complete: each one the figure uses.
THEOREMS = (
    "same_segment",
    "semicircle",
    "centre_double",
    "midpoint_perpendicular",
    "perpendicular_bisects",
    "cyclic_opposite",
)

# Letters by role: A, B, D at the circumference, K the foot of the chord on the
# diameter, R on BS, S the chord's other end. O stays the centre; I, X and Y are
# left out (a one, and the angle's letter).
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "D", "K", "R", "S"),
    ("P", "Q", "T", "M", "N", "R"),
    ("K", "L", "M", "N", "P", "Q"),
    ("E", "F", "G", "H", "J", "K"),
    ("C", "D", "E", "F", "G", "H"),
)
_ROLES = ("A", "B", "D", "K", "R", "S")


def _step(part: str, key: str) -> dict:
    return {
        "kind": "value_and_reason",
        "marks_possible": 2,
        "value_key": f"answer_{key}",
        "part": part,
        "value_kind": "symbolic_equality",
        "reason_key": f"reason_{key}",
        "reason_set": REASONS,
        "normalize": ["whitespace"],
    }


def _gen(rng: random.Random) -> dict:
    beta = rng.randint(20, 36)  # the drawn B̂₁
    mode = rng.choice(("b1", "d"))
    letter = rng.choice(("x", "y"))
    x = sympy.Symbol(letter)
    if mode == "b1":
        answers = (90 - x, x, 90 - 2 * x)
    else:
        answers = (90 - x, 90 - x, 2 * x - 90)
    names = rng.choice(_NAMINGS)
    return {
        "mode": mode,
        "letter": letter,
        "beta": beta,
        "labels": {"O": "O", **dict(zip(_ROLES, names))},
        # layout degrees on the unit circle: the diameter along 0°–180°
        "pos": {"B": 180.0, "D": 0.0, "A": 2.0 * beta, "S": -2.0 * beta},
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "theorem": rng.choice(THEOREMS),
        "answer_semicircle": answers[0],
        "reason_semicircle": "angle_in_semicircle",
        "answer_same_segment": answers[1],
        "reason_same_segment": "same_segment",
        "answer_isosceles": answers[2],
        "variant": f"spc-{mode}",
    }


semicircle_perp_chord = Problem(
    id="semicircle_perp_chord",
    type_id="circle_geometry",
    name="Diameter perpendicular to a chord: angles in x, then a cyclic quad",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("semicircle", "semicircle"),
        _step("same_segment", "same_segment"),
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_isosceles",
            "part": "isosceles",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="10", marks=12),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry({semicircle_perp_chord.id: semicircle_perp_chord})
    )
    for seed in range(6):
        p = engine.instantiate(semicircle_perp_chord.id, seed=seed).params
        print(
            f"seed {seed}: {p['mode']} β={p['beta']} {p['theorem']} "
            f"{p['answer_semicircle']}, {p['answer_same_segment']}, "
            f"{p['answer_isosceles']}"
        )
