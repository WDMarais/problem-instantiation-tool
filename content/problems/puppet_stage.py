"""
Trigonometry — ``puppet_stage`` (2025 Nov P2 Q8, 10 marks).

A vertical rectangle ABCD stands on BC, an edge of a horizontal base BKLC; the
base gives KB̂C = β and BK̂C = κ; the rectangle's area and the ratio AB : BC =
1 : r are given; the sides ABK and DCL are triangles.

    1   show that AB = s (hand-marked)          BC = r·AB, r·AB² = area
    2   AC                                      AB√(1 + r²), Pythagoras
    3   KC                                      BC·sin β / sin κ, the sine rule
    4   KÂC, given AB = BK                      AK = AB√2 by Pythagoras, then
                                                the cosine rule in AKC

**The draw.** AB a whole number from 6 to 24, r = 2 or 3, β a whole number of
degrees from 100° to 130°: obtuse, so the base flares out to the front as the
source's does (KL longer than BC); other shapes of base are other problems, not
this one's variety. κ is then the angle that makes BK = AB, as in the source (the
"if AB = BK" of 4 is true of the base, not a new condition): sin(β + κ) = sin κ / r,
so tan κ = sin β / (1/r − cos β), printed to one decimal. That needs 1/r > cos β,
which every obtuse β meets. The answers come from the printed numbers, KC to two
decimals and carried into the cosine rule as the memo does.

Engine-graded: AC (exact or a decimal), KC, AK and KÂC; the show-that and the
substitutions are hand-marked: 4 of 10 auto.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

import sympy

from content.steps.trig_3d import r2
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def _rad(deg) -> sympy.Expr:
    return sympy.pi * sympy.Rational(deg) / 180


def base_angle(beta: int, r: int) -> sympy.Rational:
    """κ to one decimal, with BK = AB: tan κ = sin β / (1/r − cos β)."""
    b = math.radians(beta)
    k = math.degrees(math.atan2(math.sin(b), 1 / r - math.cos(b)))
    return sympy.Rational(str(round(k, 1)))


def side_from_area(area: int, r: int) -> sympy.Expr:
    """AB from area = AB·BC with BC = r·AB: AB = √(area / r)."""
    return sympy.sqrt(sympy.Rational(area, r))


def hypotenuse(a, b) -> sympy.Expr:
    """√(a² + b²), exact."""
    return sympy.sqrt(sympy.expand(a**2 + b**2))


def sine_rule_side(known, opposite_known, opposite_wanted) -> sympy.Rational:
    """The side opposite ``opposite_wanted``: known·sin(wanted)/sin(known's), 2dp."""
    return r2(
        known * sympy.sin(_rad(opposite_wanted)) / sympy.sin(_rad(opposite_known))
    )


def cosine_rule_angle(b, c, a) -> sympy.Rational:
    """The angle between b and c opposite a, in degrees to 2dp."""
    cos_a = (b**2 + c**2 - a**2) / (2 * b * c)
    return r2(sympy.Float(math.degrees(math.acos(float(cos_a))), 30))


OPS = {
    "side_from_area": lambda area, r: (side_from_area(area, r),),
    "scale": lambda side, r: (side * r,),
    "hypotenuse": lambda a, b: (hypotenuse(a, b),),
    "sine_rule_side": lambda known, opposite_known, opposite_wanted: (
        sine_rule_side(known, opposite_known, opposite_wanted),
    ),
    "cosine_rule_angle": lambda b, c, a: (cosine_rule_angle(b, c, a),),
}


def _givens(p: dict) -> dict:
    return {"area": p["area"], "r": p["r"], "beta": p["beta"], "kappa": p["kappa"]}


def _asks(r) -> tuple[Ask, ...]:
    return (
        Ask(
            "show",
            (
                Move("side_from_area", {"area": "area", "r": "r"}, {"ab": r["ab"]}),
                Move("scale", {"side": "ab", "r": "r"}, {"bc": r["bc"]}),
            ),
            answers=(),
        ),
        Ask(
            "diagonal",
            (
                Move(
                    "hypotenuse", {"a": "ab", "b": "bc"}, {"answer_ac": r["answer_ac"]}
                ),
            ),
            answers=("answer_ac",),
        ),
        Ask(
            "base",
            (
                Move(
                    "sine_rule_side",
                    {
                        "known": "bc",
                        "opposite_known": "kappa",
                        "opposite_wanted": "beta",
                    },
                    {"answer_kc": r["answer_kc"]},
                ),
            ),
            answers=("answer_kc",),
        ),
        Ask(
            "apex",
            (
                Move(
                    "hypotenuse", {"a": "ab", "b": "ab"}, {"answer_ak": r["answer_ak"]}
                ),
                Move(
                    "cosine_rule_angle",
                    {"b": "answer_ak", "c": "answer_ac", "a": "answer_kc"},
                    {"answer_kac": r["answer_kac"]},
                ),
            ),
            answers=("answer_ak", "answer_kac"),
        ),
    )


def model(params: dict) -> ProblemModel:
    """The stage's printed numbers as a problem model: AB from the area, AC by
    Pythagoras, KC by the sine rule, KÂC by the cosine rule."""
    return ProblemModel(
        problem_id="puppet_stage", givens=_givens(params), asks=_asks(params)
    )


def _gen(rng: random.Random) -> dict:
    side = rng.randint(6, 24)
    r = rng.choice((2, 3))
    beta = rng.randint(100, 130)
    drawn = {
        "area": r * side * side,
        "r": r,
        "beta": beta,
        "kappa": base_angle(beta, r),
    }
    blank = ProblemModel(
        "puppet_stage", _givens(drawn), _asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, OPS)}


def _step(kind: str, key: str, part: str, **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


puppet_stage = Problem(
    id="puppet_stage",
    type_id="trig_3d",
    name="A vertical rectangle on a horizontal base: a side from the area, "
    "Pythagoras, the sine rule, the cosine rule",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("symbolic_equality", "answer_ac", "diagonal"),
        _step("numeric_equality", "answer_kc", "base", tolerance=0.01),
        _step("symbolic_equality", "answer_ak", "apex"),
        _step("numeric_equality", "answer_kac", "apex", tolerance=0.05),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="8", marks=10),
)
