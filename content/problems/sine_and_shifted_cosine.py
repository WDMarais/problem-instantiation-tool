"""
Trigonometry — ``sine_and_shifted_cosine`` (2023 Nov P2 Q6, 12 marks).

f(x) = a·sin(bx) and g(x) = c·cos(x + θ) are drawn on the window x ∈ [0°; 180°];
A, a point of f, is marked where f(x) = −e.

    1    the period of f                                360°/b
    2    the range of g on the window                   ends and turning points
    3.1  where f(x)·g(x) > 0 (or < 0)                    signs between the zeros
    3.2  where f(x) + e ≤ 0 (or ≥ 0)                     between the solutions of
                                                         f = −e (A is one)
    4    the k with D(k; d) on p(x) = −f(x)             sin(bk) = −d/a
    5    g moved s° left or right → h, simplest form    c·cos(x + θ + s)

a ∈ {±2, ±4} with e = ±a/2, so f = −e is sin(bx) = ±½; d ∈ {±a/2, ±a}, so
sin(bk) is ±½ or ±1; b ∈ {2, 3}, so both have solutions in the window. θ is ±30°,
±45° or ±60°, so g's range ends in a special value (a surd for 30° and 45°, as
the source's −√2/2), and s is the move that takes θ to 0°, ±90° or 180°, so h is
a single ±sin x or ±cos x. Every part is well-posed for every draw (the product's
sign set is never empty: f changes sign inside the window and g does not vanish
on all of it), so there is no F1 scope predicate.

The 12 headline marks split 10 engine-graded + 2 hand-marked: 2's interval is
graded and its evaluation of g at the ends and the turning point is hand-marked;
4's values of k are graded and the equation p(k) = d is hand-marked. k has 1, 2
or 4 values; the grader gives a mark per value found, up to 2, so with 4 values
any two of them earn both marks.
"""

from __future__ import annotations

import random

import sympy

from content.steps import trig_graphs as tg
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LO, HI = 0, 180
_A = (2, -2, 4, -4)
_B = (2, 3)
_C = (1, -1)
_THETA = (-60, -45, -30, 30, 45, 60)
_TARGETS = (-90, 0, 90, 180)  # θ + s: h is ±sin x or ±cos x


def _shifts(theta: int) -> list[int]:
    return [t - theta for t in _TARGETS if 0 < abs(t - theta) < 180]


def _gen(rng: random.Random) -> dict:
    a, b, c, theta = (rng.choice(o) for o in (_A, _B, _C, _THETA))
    e = rng.choice((abs(a) // 2, -(abs(a) // 2)))
    d = rng.choice((abs(a) // 2, -(abs(a) // 2), abs(a), -abs(a)))
    s = rng.choice(_shifts(theta))
    prod_rel = rng.choice(("gt", "lt"))
    level_rel = rng.choice(("le", "ge"))
    f = ("sin", a, b, 0)
    g = ("cos", c, 1, theta)
    p = ("sin", -a, b, 0)

    g_points = tg.window_points(g, LO, HI)
    g_lo, g_hi = tg.least_greatest(g_points)
    prod_ivs, prod_set = tg.product_sign((f, g), prod_rel, LO, HI)
    level_xs = tg.level_solutions(f, -e, LO, HI)
    level_ivs, level_set = tg.wave_at_most(f, e, level_rel, LO, HI)
    ks = tg.level_solutions(p, d, LO, HI)
    return {
        "a": a,
        "b": b,
        "c": c,
        "theta": theta,
        "e": e,
        "d": d,
        "shift": s,
        "prod_rel": prod_rel,
        "level_rel": level_rel,
        "point_a": (level_xs[0], -e),
        "level_xs": level_xs,
        "g_points": g_points,
        "prod_intervals": prod_ivs,
        "level_intervals": level_ivs,
        "answer_period": tg.period(b),  # 1
        "answer_range": sympy.Interval(g_lo, g_hi),  # 2
        "answer_prod": prod_set,  # 3.1
        "answer_level": level_set,  # 3.2
        "answer_k": ks,  # 4
        "answer_shift": tg.shifted_cosine(c, theta, s),  # 5
    }


def _step(kind: str, marks: int, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


sine_and_shifted_cosine = Problem(
    id="sine_and_shifted_cosine",
    type_id="sine_and_shifted_cosine",
    name="Trig graphs — a sine and a shifted cosine on [0°; 180°] (Q6)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("numeric_equality", 1, "answer_period", "period"),
        _step("set_solution", 1, "answer_range", "range"),
        _step("set_solution", 2, "answer_prod", "prod"),
        _step("set_solution", 2, "answer_level", "level"),
        _step("set_equality", 2, "answer_k", "k"),
        _step("symbolic_equality", 2, "answer_shift", "shift"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="6", marks=12),
)


OPS = tg.OPS


def model(p: dict) -> ProblemModel:
    """f = a·sin(bx) and g = c·cos(x + θ) on [0°; 180°]: f's period; g's range from
    its ends and turning points; where f·g has a sign, from both sets of zeros;
    where f + e ≤ 0 (or ≥ 0), from the solutions of f = −e; the k with p(k) = d for
    p = −f; and g moved s°."""
    a, b, c, theta = p["a"], p["b"], p["c"], p["theta"]
    f, g = ("sin", a, b, 0), ("cos", c, 1, theta)
    window = {"lo": "lo", "hi": "hi"}
    return ProblemModel(
        problem_id=sine_and_shifted_cosine.id,
        givens={
            "f": f,
            "g": g,
            "b": b,
            "lo": LO,
            "hi": HI,
            "e": p["e"],
            "d": p["d"],
            "s": p["shift"],
            "a_g": c,
            "theta": theta,
            "prod_rel": p["prod_rel"],
            "level_rel": p["level_rel"],
        },
        asks=(
            Ask(
                "period",
                (Move("period", {"n": "b"}, {"answer_period": p["answer_period"]}),),
                answers=("answer_period",),
            ),
            Ask(
                "range",
                (
                    Move(
                        "window_points",
                        {"wave": "g", **window},
                        {"g_points": p["g_points"]},
                    ),
                    Move(
                        "least_greatest",
                        {"points": "g_points"},
                        {
                            "g_lo": p["answer_range"].start,
                            "g_hi": p["answer_range"].end,
                        },
                    ),
                    Move(
                        "closed_interval",
                        {"lo": "g_lo", "hi": "g_hi"},
                        {"answer_range": p["answer_range"]},
                    ),
                ),
                answers=("answer_range",),
            ),
            Ask(
                "prod",
                (
                    Move(
                        "wave_zeros",
                        {"wave": "f", **window},
                        {"f_zeros": tg.wave_zeros(f, LO, HI)},
                    ),
                    Move(
                        "wave_zeros",
                        {"wave": "g", **window},
                        {"g_zeros": tg.wave_zeros(g, LO, HI)},
                    ),
                    Move(
                        "product_sign",
                        {"waves": ("f", "g"), "rel": "prod_rel", **window},
                        {
                            "prod_intervals": p["prod_intervals"],
                            "answer_prod": p["answer_prod"],
                        },
                    ),
                ),
                answers=("answer_prod",),
            ),
            Ask(
                "level",
                (
                    Move("move_across", {"value": "e"}, {"level": -p["e"]}),
                    Move(
                        "level_solutions",
                        {"wave": "f", "level": "level", **window},
                        {"level_xs": p["level_xs"]},
                    ),
                    Move(
                        "wave_at_most",
                        {"wave": "f", "shift": "e", "rel": "level_rel", **window},
                        {
                            "level_intervals": p["level_intervals"],
                            "answer_level": p["answer_level"],
                        },
                    ),
                ),
                answers=("answer_level",),
            ),
            Ask(
                "k",
                (
                    Move("negate_wave", {"wave": "f"}, {"p": ("sin", -a, b, 0)}),
                    Move(
                        "level_solutions",
                        {"wave": "p", "level": "d", **window},
                        {"answer_k": p["answer_k"]},
                    ),
                ),
                answers=("answer_k",),
            ),
            Ask(
                "shift",
                (
                    Move(
                        "shifted_cosine",
                        {"amp": "a_g", "phase": "theta", "s": "s"},
                        {"answer_shift": p["answer_shift"]},
                    ),
                ),
                answers=("answer_shift",),
            ),
        ),
    )
