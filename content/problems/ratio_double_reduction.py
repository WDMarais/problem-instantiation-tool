"""
Trigonometry — ``ratio_double_reduction`` (2023 Nov P2 Q5.1, 9 marks).

One ratio of θ is given (sin θ or cos θ = ±p/q) with an interval of two quadrants;
the ratio's sign picks the quadrant. Without a calculator:

    1  the other ratio          Pythagoras, signed by the quadrant (a surd unless
                                q² − p² is a square)
    2  sin 2θ                   2 sin θ cos θ, from the given ratio and 1's answer
    3  fn(base ± θ), base ≥ 450° drop a whole turn, then reduce: ±sin θ or ±cos θ

The interval always holds one quadrant where the ratio is positive and one where it
is negative: (90°; 270°) or (−90°; 90°) for a given sine, (0°; 180°) or
(180°; 360°) for a given cosine. q runs 3 to 9 with p < q coprime, so the other
ratio is usually a surd (as the source's −2√2/3) and sometimes rational
(3/5 → 4/5). The base is 450°, 540°, 630° or 720°.

All 9 headline marks are engine-graded on the exact value (``require_exact_form``:
it is a no-calculator question, so a decimal earns nothing); a slip in 1 is
followed through into 2 by the model. Every draw is well-posed, so there is no F1
scope predicate.
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

INTERVALS = {"sin": ((90, 270), (-90, 90)), "cos": ((0, 180), (180, 360))}
BASES = (450, 540, 630, 720)


def _gen(rng: random.Random) -> dict:
    fn = rng.choice(("sin", "cos"))
    q = rng.randint(3, 9)
    p = rng.choice([p for p in range(1, q) if math.gcd(p, q) == 1])
    value = rng.choice((1, -1)) * sympy.Rational(p, q)
    lo, hi = rng.choice(INTERVALS[fn])
    quad = tr.quadrant(fn, value, lo, hi)
    other = tr.other_ratio(fn, value, quad)
    s, c = (value, other) if fn == "sin" else (other, value)
    red_fn = rng.choice(("sin", "cos"))
    base = rng.choice(BASES)
    sign = rng.choice((1, -1))
    base0 = tr.drop_turns(base)
    return {
        "fn": fn,
        "value": value,
        "lo": lo,
        "hi": hi,
        "quad": quad,
        "red_fn": red_fn,
        "base": base,
        "sign": sign,
        "base0": base0,
        "answer_other": other,  # 1
        "answer_double": tr.sin_double(s, c),  # 2
        "answer_reduce": tr.reduce_quarter(red_fn, base0, sign, s, c),  # 3
    }


def _step(marks: int, key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        "require_exact_form": True,
    }


ratio_double_reduction = Problem(
    id="ratio_double_reduction",
    type_id="ratio_double_reduction",
    name="One ratio and an interval — the other ratio, sin 2θ, a reduction past 360°",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step(3, "answer_other", "other"),
        _step(3, "answer_double", "double"),
        _step(3, "answer_reduce", "reduce"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="5.1", marks=9),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """sin θ or cos θ given on an interval: the other ratio, sin 2θ, and a ratio of
    an angle past 360°."""
    s, c = ("value", "answer_other") if p["fn"] == "sin" else ("answer_other", "value")
    return ProblemModel(
        problem_id=ratio_double_reduction.id,
        givens={
            "fn": p["fn"],
            "value": p["value"],
            "lo": p["lo"],
            "hi": p["hi"],
            "red_fn": p["red_fn"],
            "base": p["base"],
            "sign": p["sign"],
        },
        asks=(
            Ask(
                "other",
                (
                    Move(
                        "quadrant",
                        {"fn": "fn", "value": "value", "lo": "lo", "hi": "hi"},
                        {"quad": p["quad"]},
                    ),
                    Move(
                        "other_ratio",
                        {"fn": "fn", "value": "value", "quad": "quad"},
                        {"answer_other": p["answer_other"]},
                    ),
                ),
                answers=("answer_other",),
            ),
            Ask(
                "double",
                (
                    Move(
                        "sin_double",
                        {"s": s, "c": c},
                        {"answer_double": p["answer_double"]},
                    ),
                ),
                answers=("answer_double",),
            ),
            Ask(
                "reduce",
                (
                    Move("drop_turns", {"base": "base"}, {"base0": p["base0"]}),
                    Move(
                        "reduce_quarter",
                        {
                            "fn": "red_fn",
                            "base": "base0",
                            "sign": "sign",
                            "s": s,
                            "c": c,
                        },
                        {"answer_reduce": p["answer_reduce"]},
                    ),
                ),
                answers=("answer_reduce",),
            ),
        ),
    )
