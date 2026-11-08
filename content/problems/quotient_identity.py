"""
Trigonometry — ``quotient_identity`` (2023 Nov P2 Q5.2, 8 marks).

A quotient that simplifies to 1 ∓ a ratio:

    (cos⁴x + sin²x·cos²x) / (1 ± sin x) = 1 ∓ sin x
    (sin⁴x + sin²x·cos²x) / (1 ± cos x) = 1 ∓ cos x

(the numerator's two terms in either order). Three parts on the one stem:

    prove      the identity: take out the common square, sin²x + cos²x = 1, then
               1 − ratio² as a difference of squares cancels the denominator (4,
               hand-marked: the result is printed)
    undefined  the x in an interval where the denominator is 0, ratio = ∓1 (2)
    minimum    the least value of y = quotient + q (2)

The intervals are [0°; 360°] (the source's), [−180°; 180°] and [−360°; 0°], so
cos x = 1 can be undefined at one angle or two. q runs −3 to 3 (the source's is
0). The least value of 1 ∓ ratio is 0, where the ratio is ±1 on the side the
denominator allows; its greatest, 2, is never reached (it is where the quotient is
undefined), so only the minimum is asked.
"""

from __future__ import annotations

import random

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

RATIOS = ("sin", "cos")
INTERVALS = ((0, 360), (-180, 180), (-360, 0))
ORDERS = ("quartic_first", "product_first")


def _letters(ratio: str) -> tuple:
    """(the ratio's letter, the other's): the numerator is other²·(…)."""
    return (tr.S, tr.C) if ratio == "sin" else (tr.C, tr.S)


def _gen(rng: random.Random) -> dict:
    ratio = rng.choice(RATIOS)
    den_sign = rng.choice((1, -1))
    lo, hi = rng.choice(INTERVALS)
    q = rng.randint(-3, 3)
    keep, swap = _letters(ratio)
    num = swap**4 + tr.S**2 * tr.C**2
    den = 1 + den_sign * keep
    num1 = tr.pythagoras_sub(num, keep, swap)
    simplified = tr.cancel_quotient(num1, den)
    zero = tr.ratio_zero(den, keep)
    least = tr.least_on_range(simplified, keep, zero)
    return {
        "ratio": ratio,
        "den_sign": den_sign,
        "order": rng.choice(ORDERS),
        "lo": lo,
        "hi": hi,
        "q": q,
        "num": num,
        "den": den,
        "num1": num1,
        "simplified": simplified,
        "zero": zero,
        "least": least,
        "answer_undefined": tr.unit_angles(ratio, zero, lo, hi),
        "answer_min": tr.add(least, q),
    }


def _step(kind: str, marks: int, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


quotient_identity = Problem(
    id="quotient_identity",
    type_id="quotient_identity",
    name="A quotient identity — prove it, where it is undefined, its minimum",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("set_equality", 2, "answer_undefined", "undefined"),
        _step("numeric_equality", 2, "answer_min", "minimum"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="5.2", marks=8),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """The identity by Pythagoras and a cancelled difference of squares; where the
    denominator is 0; the least value of the simplified form, moved up q."""
    keep, swap = _letters(p["ratio"])
    return ProblemModel(
        problem_id=quotient_identity.id,
        givens={
            "num": p["num"],
            "den": p["den"],
            "keep": keep,
            "swap": swap,
            "fn": p["ratio"],
            "lo": p["lo"],
            "hi": p["hi"],
            "q": p["q"],
        },
        asks=(
            Ask(
                "prove",
                (
                    Move(
                        "pythagoras_sub",
                        {"expr": "num", "keep": "keep", "swap": "swap"},
                        {"num1": p["num1"]},
                    ),
                    Move(
                        "cancel_quotient",
                        {"num": "num1", "den": "den"},
                        {"simplified": p["simplified"]},
                    ),
                ),
                answers=(),  # a proof: the result is printed, so hand-marked
            ),
            Ask(
                "undefined",
                (
                    Move(
                        "ratio_zero",
                        {"den": "den", "ratio": "keep"},
                        {"zero": p["zero"]},
                    ),
                    Move(
                        "unit_angles",
                        {"fn": "fn", "value": "zero", "lo": "lo", "hi": "hi"},
                        {"answer_undefined": p["answer_undefined"]},
                    ),
                ),
                answers=("answer_undefined",),
            ),
            Ask(
                "minimum",
                (
                    Move(
                        "least_on_range",
                        {"expr": "simplified", "ratio": "keep", "excluded": "zero"},
                        {"least": p["least"]},
                    ),
                    Move(
                        "add",
                        {"value": "least", "q": "q"},
                        {"answer_min": p["answer_min"]},
                    ),
                ),
                answers=("answer_min",),
            ),
        ),
    )
