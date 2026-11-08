"""
Trigonometry, 3-D — ``mast_area_angle`` (2023 Nov P2 Q7, 7 marks).

A vertical mast MN stands at N; N, A and B lie in a horizontal plane. AN̂B = α,
NA = p and the area of △NAB is q. An angle β ties the mast to B. Three parts on
the one stem:

    side    NB in terms of p, q and α, by the area rule:  NB = 2q / (p sin α)  (2)
    show    MN from NB in the vertical right triangle MNB:
              β at B (a depression from M, or the elevation of M):
                  MN = 2q tan β / (p sin α)
              β at the top, NM̂B:   MN = 2q / (p sin α tan β)                  (2)
    angle   α from numbers for MN, p, q and β, acute or obtuse as the question
            says: sin α from the shown formula, then the calculator          (3)

**The draw.** Where β sits (three ways, two formulas), and whether α is acute
(the source's) or obtuse: the area rule cannot tell them apart, so the question
says which. MN and p run 20 to 150 m in fives, q 200 to 6 000 m² in fifties and
β 15° to 75°. A draw where sin α ≥ 1 has no triangle and is redrawn.

Engine-graded: NB as an expression (1, the answer line) and α (1, the last line).
The area rule, the show-that and the substitution are hand-marked (5).
"""

from __future__ import annotations

import random

from content.steps import trig_3d as t3
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

AT = t3.AT
LENGTHS = range(20, 151, 5)
AREAS = range(200, 6001, 50)
BETAS = range(15, 76)


def _results(p: dict) -> dict:
    side = t3.area_side(t3.Q, t3.P, t3.ALPHA)
    height = t3.mast_height(side, p["at"], t3.BETA)
    sin_value = t3.sin_from_height(height, p["h"], p["p"], p["q"], p["beta"])
    return {
        "answer_side": side,
        "height": height,
        "sin_value": sin_value,
        "answer_alpha": t3.angle_from_sin(sin_value, p["acute"]),
    }


def _gen(rng: random.Random) -> dict:
    at = rng.choice(AT)
    acute = rng.choice((True, False))
    while True:
        params = {
            "at": at,
            "acute": acute,
            "h": rng.choice(LENGTHS),
            "p": rng.choice(LENGTHS),
            "q": rng.choice(AREAS),
            "beta": rng.choice(BETAS),
        }
        side = t3.area_side(t3.Q, t3.P, t3.ALPHA)
        height = t3.mast_height(side, at, t3.BETA)
        value = t3.sin_from_height(
            height, params["h"], params["p"], params["q"], params["beta"]
        )
        if float(value) < 1:
            return params | _results(params)


def _step(kind: str, key: str, part: str, **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part} | extra


mast_area_angle = Problem(
    id="mast_area_angle",
    type_id="trig_3d",
    name="A mast over a triangle of known area: a side, the height, the angle",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("symbolic_equality", "answer_side", "side"),
        _step("numeric_equality", "answer_alpha", "angle", tolerance=0.01),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="7", marks=7),
)


OPS = t3.OPS


def model(p: dict) -> ProblemModel:
    """NB by the area rule; MN from NB and β; sin α from the numbers, then α."""
    return ProblemModel(
        problem_id=mast_area_angle.id,
        givens={
            "p": t3.P,
            "q": t3.Q,
            "alpha": t3.ALPHA,
            "beta": t3.BETA,
            "at": p["at"],
            "acute": p["acute"],
            "h_num": p["h"],
            "p_num": p["p"],
            "q_num": p["q"],
            "beta_num": p["beta"],
        },
        asks=(
            Ask(
                "side",
                (
                    Move(
                        "area_side",
                        {"area": "q", "side": "p", "angle": "alpha"},
                        {"answer_side": p["answer_side"]},
                    ),
                ),
                answers=("answer_side",),
            ),
            Ask(
                "show",
                (
                    Move(
                        "mast_height",
                        {"base": "answer_side", "at": "at", "angle": "beta"},
                        {"height": p["height"]},
                    ),
                ),
                answers=(),  # a show-that: the result is printed
            ),
            Ask(
                "angle",
                (
                    Move(
                        "sin_from_height",
                        {"height": "height", "h": "h_num", "p": "p_num"}
                        | {"q": "q_num", "beta_deg": "beta_num"},
                        {"sin_value": p["sin_value"]},
                    ),
                    Move(
                        "angle_from_sin",
                        {"value": "sin_value", "acute": "acute"},
                        {"answer_alpha": p["answer_alpha"]},
                    ),
                ),
                answers=("answer_alpha",),
            ),
        ),
    )
