"""
Sequences & series — ``shrinking_circles`` (2024 November P1 3): circles drawn
one inside the next, each through the last one's centre and touching it
internally, asked about three ways.

Printed: the first circle's radius R. Asked:

- **radius**: the radius of circle k. Each circle's diameter is the radius of the
  one before, so the radii halve: rₖ = R(½)^(k − 1);
- **area_sum**: the sum of the areas of the first N circles. The areas are a
  geometric sequence too, with first term πR² and ratio ¼ (the radius ratio
  squared): S_N = πR²((¼)^N − 1)/(¼ − 1);
- **which_circle**: which circle has a printed diameter D. Its radius is D/2;
  setting R(½)^(n − 1) = D/2 gives (½)^(n − 1) = D/(2R), a power of ½ read off.

Graded: rₖ (both marks: the source's memo gives them to the answer); the areas'
first term, their ratio and the sum, with the substitution into the sum formula
marked by hand; the radius D/2, the power D/(2R) and n, with the equation
R(½)^(n − 1) = D/2 itself marked by hand.

**The method is the model.** The generator draws R, k, N and the circle behind D,
then replays ``model()``'s moves through ``content.steps.sequences`` for every
answer.

**The draw.** R from 1 to 20 cm (the source's is 6). The ratio is ½ by the
construction, not drawn. k from 3 to 5 (the source's is 3): circle 2 is one
halving, read off without the sequence. N from 5 to 15 (the source's is 10). The
circle behind D is 7 to 14 (the source's is 10), past every k, so the which-circle
part never asks for the circle the radius part just found. D is exact, a fraction
in its lowest terms (the source's is 3/128). Nothing is rejected.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_ID = "shrinking_circles"


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` for each
    while the generator replays them)."""
    second = Move("inner_radius", {"radius": "R"}, {"r_2": r["r_2"]})
    ratio = Move("ratio_of", {"first": "R", "second": "r_2"}, {"ratio": r["ratio"]})
    return (
        Ask(
            "radius",
            (
                second,
                ratio,
                Move("geo_term", {"a": "R", "r": "ratio", "k": "k"}, {"r_k": r["r_k"]}),
            ),
            answers=("r_k",),
        ),
        Ask(
            "area_sum",
            (
                second,
                Move("circle_area", {"radius": "R"}, {"area_1": r["area_1"]}),
                Move("circle_area", {"radius": "r_2"}, {"area_2": r["area_2"]}),
                Move(
                    "ratio_of",
                    {"first": "area_1", "second": "area_2"},
                    {"area_ratio": r["area_ratio"]},
                ),
                Move(
                    "geo_sum",
                    {"a": "area_1", "r": "area_ratio", "k": "N"},
                    {"S_N": r["S_N"]},
                ),
            ),
            answers=("area_1", "area_ratio", "S_N"),
        ),
        Ask(
            "which_circle",
            (
                Move(
                    "radius_from_diameter",
                    {"diameter": "D"},
                    {"r_target": r["r_target"]},
                ),
                second,
                ratio,
                Move(
                    "geo_power",
                    {"a": "R", "value": "r_target"},
                    {"power": r["power"]},
                ),
                Move(
                    "geo_which_term",
                    {"r": "ratio", "power": "power"},
                    {"circle_n": r["circle_n"]},
                ),
            ),
            answers=("r_target", "power", "circle_n"),
        ),
    )


def _givens(p: dict) -> dict:
    """What the card prints."""
    return {"R": p["R"], "k": p["k"], "N": p["N"], "D": p["D"]}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. One ask per part."""
    return ProblemModel(problem_id=_ID, givens=_givens(params), asks=_asks(params))


def _gen(rng: random.Random) -> dict:
    big_r = rng.randint(1, 20)
    m = rng.randint(7, 14)
    drawn = {
        "R": big_r,
        "k": rng.randint(3, 5),
        "N": rng.randint(5, 15),
        "D": sequences._whole(2 * big_r * sympy.Rational(1, 2) ** (m - 1)),
    }
    blank = ProblemModel(_ID, _givens(drawn), _asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, OPS)}


def _step(key: str, part: str, marks: int = 1) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "part": part,
    }


# These answers are often smaller than the 0,005 a decimal is allowed, so half or
# double would pass: three significant figures instead
_SMALL = {"tolerance": 1e-6, "rel_tol": 5e-3}

shrinking_circles = Problem(
    id=_ID,
    type_id=_ID,
    name="Circles that halve: a radius, the sum of the areas, which circle",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("r_k", "radius", marks=2),
        _step("area_1", "area_sum"),
        _step("area_ratio", "area_sum"),
        _step("S_N", "area_sum"),
        _step("r_target", "which_circle") | _SMALL,
        _step("power", "which_circle") | _SMALL,
        _step("circle_n", "which_circle"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 November P1", question="3", marks=10),
)
