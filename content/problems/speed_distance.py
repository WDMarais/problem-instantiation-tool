"""
Calculus — ``speed_distance``: motion given by its speed, s′(t), with the distance
s(t) to be rebuilt from it (2024 Nov P1 Q10).

A particle moves along a line in one direction from O until it stops; its speed
after t seconds is printed as s′(t), a downward quadratic. The parts:

- **max_speed** (10.1): s″(t) = 0 gives the time of the greatest speed, and s′
  there the speed;
- **distance** (10.2): s′(t) = 0 gives the time it stops (the positive root); s
  is rebuilt from s′ term by term (s(t) = at³ + bt² + ct matched to
  s′(t) = 3at² + 2bt + c, with s(0) = 0 since it starts at O), and s at the stop
  is the distance.

The draw: s′(t) = 3m(T − t)(t + r) with m ∈ {1, 2}, the stop T from 2 to 10 and
0 ≤ r < T of T's parity. Then the t² coefficient −3m and the t coefficient
3m(T − r) rebuild to whole a and b, the greatest speed is at t = (T − r)/2 (whole,
inside the trip), and the distance mT²(T + 3r)/2 is whole. r = 0 is the source's
case, a particle starting from rest; r > 0 starts it moving at 3mTr. The source's
s′(t) = −3t² + 18t is m = 1, T = 6, r = 0: 27 at t = 3, and 108 by t = 6.
"""

from __future__ import annotations

import random

import sympy

from content.steps import cubic
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_t = sympy.Symbol("t")


def _gen(rng: random.Random) -> dict:
    m = rng.choice((1, 2))
    T = rng.randint(2, 10)
    r = rng.choice([r for r in range(T) if (T - r) % 2 == 0])
    speed = sympy.expand(3 * m * (T - _t) * (_t + r))
    distance_fn = sympy.integrate(speed, _t)  # s(0) = 0
    t_max = sympy.Integer(T - r) / 2
    return {
        "m": m,
        "T": T,
        "r": r,
        "speed": speed,
        "t_max": t_max,
        "max_speed": speed.subs(_t, t_max),
        "t_stop": T,
        "distance_fn": sympy.expand(distance_fn),
        "distance": distance_fn.subs(_t, T),
    }


def _step(kind: str, key: str, part: str, marks: int = 1) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


speed_distance = Problem(
    id="speed_distance",
    type_id="speed_distance",
    name="Motion from a given speed: its maximum, and the distance to where it stops",
    artifact_type="practice",
    problem_spec=_gen,
    # Five answer-value marks of the 8; the paper layer adds the hand-marked
    # lines (s″(t) = 0 set up, s′ factorised, s(T) substituted).
    verifier_spec=[
        _step("numeric_equality", "t_max", "max_speed"),
        _step("numeric_equality", "max_speed", "max_speed"),
        _step("numeric_equality", "t_stop", "distance"),
        _step("symbolic_equality", "distance_fn", "distance"),
        _step("numeric_equality", "distance", "distance"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="10", marks=8),
)


OPS = cubic.OPS


def model(p: dict) -> ProblemModel:
    """s″ = 0 for the time of the greatest speed, s′ there; s′ = 0 for the stop,
    s rebuilt from s′, and s at the stop."""
    v = p["speed"]
    stops = cubic.zeros(v)
    return ProblemModel(
        problem_id=speed_distance.id,
        givens={"speed": v},
        asks=(
            Ask(
                "max_speed",
                (
                    Move("derivative", {"f": "speed"}, {"rate": cubic.derivative(v)}),
                    Move("only_zero", {"f": "rate"}, {"t_max": p["t_max"]}),
                    Move(
                        "evaluate",
                        {"f": "speed", "at": "t_max"},
                        {"max_speed": p["max_speed"]},
                    ),
                ),
                answers=("t_max", "max_speed"),
            ),
            Ask(
                "distance",
                (
                    Move("zeros", {"f": "speed"}, {"stops": stops}),
                    Move("only_positive", {"roots": "stops"}, {"t_stop": p["t_stop"]}),
                    Move(
                        "undo_derivative",
                        {"f": "speed"},
                        {"distance_fn": p["distance_fn"]},
                    ),
                    Move(
                        "evaluate",
                        {"f": "distance_fn", "at": "t_stop"},
                        {"distance": p["distance"]},
                    ),
                ),
                answers=("t_stop", "distance_fn", "distance"),
            ),
        ),
    )
