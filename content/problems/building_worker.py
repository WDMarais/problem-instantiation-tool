"""
Trigonometry, 3-D — ``building_worker`` (2024 Nov P2 Q8, 9 marks).

A vertical building KL (K the foot, L the top) of height h; observers P and Q
stand d metres apart in the horizontal plane through K. A worker is at W on KL.
Given the angle of elevation of L from P (or of depression from L to P, the same
angle), PK̂Q and an angle that ties W to Q:

    base    PK = h / tan θ                                                  (2)
    below   LW: the cosine rule in △PKQ is a quadratic in KQ, x² + b x + c = 0;
            its positive root is KQ; then KW from the vertical right triangle
            QKW, and LW = h − KW                                            (7)

How W is tied to Q is drawn: the obtuse angle LŴQ (the source's), so the angle
QŴK is its supplement and KW = KQ / tan QŴK; or the angle of elevation of W from
Q, so KW = KQ·tan φ.

**The draw.** h runs 8 to 40 m and PK 6 to 40 m, both whole, and θ is the angle
they make, to two decimals: of the 2dp angles next to the exact one, the one that
gives PK back whole, as the source's does. On a steep angle none may (about one
draw in thirteen); PK is then a 2dp value and the memo carries it on. d is
whole and longer than PK, so the quadratic has exactly one positive root. PK̂Q
runs 30° to 150° to two decimals; LŴQ 95° to 165°, or φ 10° to 80°, whole. A
draw that puts W off the building is redrawn. Every length is rounded to two
decimals as the memo rounds it, and the memo works on from the rounded value.

Engine-graded: PK (1) and LW (1), the memo's answer lines. The rest of the
working is hand-marked (7).
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import trig_3d as t3
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

AT_P = ("elevation", "depression")
AT_W = t3.AT_W
GIVEN_W = {"obtuse_at_w": range(95, 166), "elevation_of_w": range(10, 81)}


def _results(p: dict) -> dict:
    base = t3.base_from_elevation(p["h"], p["theta"])
    b, c = t3.cosine_quadratic(base, p["d"], p["angle_k"])
    side = t3.positive_root(b, c)
    angle_w = t3.angle_in_right_triangle(p["at_w"], p["given_w"])
    rise = t3.rise_to_point(side, p["at_w"], angle_w)
    return {
        "answer_base": base,
        "b": b,
        "c": c,
        "side": side,
        "angle_w": angle_w,
        "rise": rise,
        "answer_below": t3.below_top(p["h"], rise),
    }


def _whole_base_angle(h: int, pk: int) -> sympy.Rational:
    """θ to two decimals with h / tan θ = pk to two decimals: the nearest 2dp
    angle, or a neighbour when rounding the angle moved PK off the whole."""
    near = t3.r2(sympy.deg(sympy.atan(sympy.Rational(h, pk))))
    step = sympy.Rational(1, 100)
    for theta in (near, near - step, near + step):
        if t3.base_from_elevation(h, theta) == pk:
            return theta
    return near


def _gen(rng: random.Random) -> dict:
    at_p, at_w = rng.choice(AT_P), rng.choice(AT_W)
    while True:
        h, pk = rng.randint(8, 40), rng.randint(6, 40)
        theta = _whole_base_angle(h, pk)
        params = {
            "at_p": at_p,
            "at_w": at_w,
            "h": h,
            "theta": theta,
            # longer than PK, up to 60 m: one positive root
            "d": rng.randint(
                math.floor(float(t3.base_from_elevation(h, theta))) + 1, 60
            ),
            "angle_k": sympy.Rational(rng.randint(3000, 15000), 100),
            "given_w": rng.choice(GIVEN_W[at_w]),
        }
        try:
            return params | _results(params)
        except t3.PointOffBuildingError:
            continue


def _step(key: str, part: str, tolerance: float) -> dict:
    return {
        "kind": "numeric_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        "tolerance": tolerance,
    }


building_worker = Problem(
    id="building_worker",
    type_id="trig_3d",
    name="A worker on a building: the foot's distance, then the cosine rule and up",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("answer_base", "base", 0.05),
        # the memo rounds at every step; a student who carries full precision
        # can differ by a few hundredths after a tan near 80°
        _step("answer_below", "below", 0.1),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="8", marks=9),
)


OPS = t3.OPS


def model(p: dict) -> ProblemModel:
    """PK by tan; KQ from the cosine rule's quadratic; KW by tan in the vertical
    triangle QKW; LW as what is left of the height."""
    return ProblemModel(
        problem_id=building_worker.id,
        givens={
            "h": p["h"],
            "theta": p["theta"],
            "d": p["d"],
            "angle_k": p["angle_k"],
            "at_w": p["at_w"],
            "given_w": p["given_w"],
        },
        asks=(
            Ask(
                "base",
                (
                    Move(
                        "base_from_elevation",
                        {"height": "h", "elevation": "theta"},
                        {"answer_base": p["answer_base"]},
                    ),
                ),
                answers=("answer_base",),
            ),
            Ask(
                "below",
                (
                    Move(
                        "cosine_quadratic",
                        {"adjacent": "answer_base", "opposite": "d"}
                        | {"angle": "angle_k"},
                        {"b": p["b"], "c": p["c"]},
                    ),
                    Move("positive_root", {"b": "b", "c": "c"}, {"side": p["side"]}),
                    Move(
                        "angle_in_right_triangle",
                        {"at": "at_w", "given": "given_w"},
                        {"angle_w": p["angle_w"]},
                    ),
                    Move(
                        "rise_to_point",
                        {"base": "side", "at": "at_w", "angle": "angle_w"},
                        {"rise": p["rise"]},
                    ),
                    Move(
                        "below_top",
                        {"height": "h", "rise": "rise"},
                        {"answer_below": p["answer_below"]},
                    ),
                ),
                answers=("answer_below",),
            ),
        ),
    )
