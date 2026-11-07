"""
Trigonometry — ``tan_and_double_angle`` (2024 Nov P2 Q7, 11 marks).

f(x) = t·tan x (t = ±1) is drawn on x ∈ [−180°; 180°], and g(x) = 1 ± cos 2x is
given.

    1    the asymptote of f in one half of the domain     x = ±90°
    2    where f ≤ 0 (or ≥ 0) in one half of the domain   a zero and a half-open
                                                          piece, or the reverse
    3.1  the period of g                                  360°/2 = 180°
    3.2  draw g (hand-marked)                             turning points on the axis
    4    the general solution of an equation that the     45t° + k·180°, and k·180°
         double-angle identity turns into f(x) = g(x)     for 1 − cos 2x
         (hand-marked)

The halves of 1 and 2, t and the inequality are drawn on their own; f's sign set
takes four forms (t = −1 with ≤ is t = 1 with ≥), each reached two ways. The
equation in 4 is 2cos³x − t·sin x = 0 for 1 + cos 2x (2cos²x = t·tan x) and
2sin²x·cos x − t·sin x = 0 for 1 − cos 2x (2sin²x = t·tan x). g's period is
180° on every draw: 1 ± cos 2x is the only g the identity in 4 rewrites, so the
period is the source's own.

The 11 headline marks split 4 engine-graded (1, 2, 3.1) + 7 hand-marked (the
sketch and the general solution, as for the other general solutions). Every draw
is well-posed, so there is no F1 scope predicate.
"""

from __future__ import annotations

import random

from content.steps import trig_graphs as tg
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

HALVES = {"neg": (-180, 0), "pos": (0, 180)}


def _gen(rng: random.Random) -> dict:
    t = rng.choice((1, -1))
    g_sign = rng.choice((1, -1))
    asym_half = rng.choice(tuple(HALVES))
    sign_half = rng.choice(tuple(HALVES))
    sign_rel = rng.choice(("le", "ge"))
    return {
        "t": t,
        "g_sign": g_sign,
        "asym_half": asym_half,
        "sign_half": sign_half,
        "sign_rel": sign_rel,
        "meets": tg.double_angle_meets(t, g_sign),
        "answer_asymptote": tg.tan_asymptote(*HALVES[asym_half]),  # 1
        "answer_sign": tg.tan_sign(t, sign_rel, *HALVES[sign_half]),  # 2
        "answer_period": tg.period(2),  # 3.1
    }


def _step(kind: str, marks: int, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


tan_and_double_angle = Problem(
    id="tan_and_double_angle",
    type_id="tan_and_double_angle",
    name="Trig graphs — tan x and 1 ± cos 2x, a general solution (Q7)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("numeric_equality", 1, "answer_asymptote", "asymptote"),
        _step("set_solution", 2, "answer_sign", "sign"),
        _step("numeric_equality", 1, "answer_period", "period"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="7", marks=11),
)


OPS = tg.OPS


def model(p: dict) -> ProblemModel:
    """f = t·tan x on [−180°; 180°] and g = 1 ± cos 2x: f's asymptote and sign on a
    half of the domain, and g's period."""
    a_lo, a_hi = HALVES[p["asym_half"]]
    s_lo, s_hi = HALVES[p["sign_half"]]
    return ProblemModel(
        problem_id=tan_and_double_angle.id,
        givens={
            "t": p["t"],
            "a_lo": a_lo,
            "a_hi": a_hi,
            "s_lo": s_lo,
            "s_hi": s_hi,
            "rel": p["sign_rel"],
            "b": 2,
        },
        asks=(
            Ask(
                "asymptote",
                (
                    Move(
                        "tan_asymptote",
                        {"lo": "a_lo", "hi": "a_hi"},
                        {"answer_asymptote": p["answer_asymptote"]},
                    ),
                ),
                answers=("answer_asymptote",),
            ),
            Ask(
                "sign",
                (
                    Move(
                        "tan_sign",
                        {"t": "t", "rel": "rel", "lo": "s_lo", "hi": "s_hi"},
                        {"answer_sign": p["answer_sign"]},
                    ),
                ),
                answers=("answer_sign",),
            ),
            Ask(
                "period",
                (Move("period", {"n": "b"}, {"answer_period": p["answer_period"]}),),
                answers=("answer_period",),
            ),
        ),
    )
