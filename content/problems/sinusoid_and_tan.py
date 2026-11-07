"""
Trigonometry — ``sinusoid_and_tan`` (the shared-stem P2 Q7 of 2026 May/June).

f(x) = a·sin(x − p) or a·cos(x − p) is drawn on x ∈ [−180°; 180°]; g(x) = k·tan x
is sketched by the student on the same axes, and h is g translated s° sideways.

    1  the amplitude of f                                 |a|
    2  where f′(x) ≥ 0 (or ≤ 0) on the domain             closed interval(s)
    3  sketch g on the same axes                          hand-marked
    4  g(x₀) − f(x₀) at a tan-friendly x₀                 exact, special angles
    5  how many solutions g(x) − f(x) = 0 has             counted off the sketch
    6  the asymptotes of h in the domain                  two x-values

p is a multiple of 15° but never of 90° (so f is a true shift, f′ never vanishes at
the domain's ends, and f(±180°) ≠ 0 = g(±180°)). a takes either sign, so the
amplitude is |a| and f′ ≥ 0 may be two intervals at the domain's ends. x₀ has
tan x₀ ∈ {−1, 0, 1} and x₀ − p a multiple of 30° or 45°, so 4's answer is exact
(a simple surd at worst). s is a multiple of 15° with |s| < 180°, s ≠ 0, ±90°, so h
always has exactly two asymptotes strictly inside the domain.

5 is read off a sketch, so a draw is kept only if the curves cross cleanly: every
root at least ``MIN_GAP``° from the next and no near-touch (|g − f| dipping under
``MIN_DIP`` without crossing). That guard lives in ``trig_graphs.crossings``; the F1
predicate re-checks the count and the spacing from the printed givens.
"""

from __future__ import annotations

import random

import sympy

from content.steps import trig_graphs as tg
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_PHASES = tuple(p for p in range(-165, 180, 15) if p % 90 != 0)
_AMPS = (-3, -2, -1, 1, 2, 3)
_TAN_K = (-2, -1, 1, 2)
_SHIFTS = tuple(s for s in range(-165, 180, 15) if s % 90 != 0)
_X0 = (-135, -45, 0, 45, 135)  # tan x₀ ∈ {−1, 0, 1}


def _arg_latex(p: int) -> str:
    return rf"x - {p}^\circ" if p > 0 else rf"x + {-p}^\circ"


def _coef(c: int) -> str:
    return {1: "", -1: "-"}.get(c, str(c))


def _gen(rng: random.Random) -> dict:
    while True:
        fn = rng.choice(("sin", "cos"))
        a, p, k = rng.choice(_AMPS), rng.choice(_PHASES), rng.choice(_TAN_K)
        try:
            roots = tg.crossings(fn, a, p, k)
        except tg.IllPosedDrawError:
            continue
        x0s = [x for x in _X0 if (x - p) % 30 == 0 or (x - p) % 45 == 0]
        if x0s:
            break
    x0 = rng.choice(x0s)
    rel = rng.choice(("ge", "le"))
    s = rng.choice(_SHIFTS)

    ivs = tg.deriv_intervals(fn, a, p, rel)
    deriv_set = tg.closed_union(ivs)
    g_x0 = tg.tan_value(k, x0)
    f_x0 = tg.exact_sinusoid(fn, a, p, x0)
    asym = tg.tan_asymptotes(s)

    return {
        "fn": fn,
        "a": a,
        "p": p,
        "k": k,
        "x0": x0,
        "rel": rel,
        "shift": s,
        "f_latex": rf"{_coef(a)}\{fn}({_arg_latex(p)})",
        "g_latex": rf"{_coef(k)}\tan x",
        "deriv_intervals": ivs,
        "turning_points": tg.turning_points(fn, a, p),
        "roots": [round(r, 2) for r in roots],
        "g_x0": g_x0,
        "f_x0": f_x0,
        "answer_amplitude": tg.amplitude(a),  # 1
        "answer_deriv": deriv_set,  # 2
        "answer_diff": sympy.nsimplify(g_x0 - f_x0),  # 4
        "answer_count": sympy.Integer(len(roots)),  # 5
        "answer_asym_1": sympy.Integer(asym[0]),  # 6
        "answer_asym_2": sympy.Integer(asym[1]),
    }


sinusoid_and_tan = Problem(
    id="sinusoid_and_tan",
    type_id="sinusoid_and_tan",
    name="Trig graphs — a shifted sinusoid and a tan curve on one set of axes (Q7)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_amplitude",
            "part": "amplitude",
        },
        {
            "kind": "set_solution",
            "marks_possible": 2,
            "param_key": "answer_deriv",
            "part": "deriv",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_diff",
            "part": "diff",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_count",
            "part": "count",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_asym_1",
            "part": "asymptotes",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_asym_2",
            "part": "asymptotes",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P2",
        question="7",
        marks=10,
    ),
)


OPS = tg.OPS


def model(p: dict) -> ProblemModel:
    """f = a·fn(x − p) and g = k·tan x on [−180°; 180°]: |a|; where f′ ≥ 0 or ≤ 0
    from f's turning points; g(x₀) − f(x₀) exactly; the crossings of g and f; and
    the asymptotes of g shifted s°. The sketch of g is hand-marked, so not an ask."""
    f = {"fn": "fn", "a": "a", "p": "p"}
    return ProblemModel(
        problem_id=sinusoid_and_tan.id,
        givens={k: p[k] for k in ("fn", "a", "p", "k", "x0", "rel", "shift")},
        asks=(
            Ask(
                "amplitude",
                (
                    Move(
                        "amplitude",
                        {"a": "a"},
                        {"answer_amplitude": p["answer_amplitude"]},
                    ),
                ),
                answers=("answer_amplitude",),
            ),
            Ask(
                "deriv",
                (
                    Move("turning_points", f, {"turning_points": p["turning_points"]}),
                    Move(
                        "deriv_intervals",
                        {**f, "rel": "rel"},
                        {"deriv_intervals": p["deriv_intervals"]},
                    ),
                    Move(
                        "closed_union",
                        {"ivs": "deriv_intervals"},
                        {"answer_deriv": p["answer_deriv"]},
                    ),
                ),
                answers=("answer_deriv",),
            ),
            Ask(
                "diff",
                (
                    Move("tan_value", {"k": "k", "x0": "x0"}, {"g_x0": p["g_x0"]}),
                    Move("exact_sinusoid", {**f, "x0": "x0"}, {"f_x0": p["f_x0"]}),
                    Move(
                        "difference",
                        {"left": "g_x0", "right": "f_x0"},
                        {"answer_diff": p["answer_diff"]},
                    ),
                ),
                answers=("answer_diff",),
            ),
            Ask(
                "count",
                (
                    Move(
                        "crossings",
                        {**f, "k": "k"},
                        {"roots": p["roots"], "answer_count": p["answer_count"]},
                    ),
                ),
                answers=("answer_count",),
            ),
            Ask(
                "asymptotes",
                (
                    Move(
                        "tan_asymptotes",
                        {"s": "shift"},
                        {
                            "answer_asym_1": p["answer_asym_1"],
                            "answer_asym_2": p["answer_asym_2"],
                        },
                    ),
                ),
                answers=("answer_asym_1", "answer_asym_2"),
            ),
        ),
    )
