"""
Calculus — ``cubic_graph_positive_roots``: a cubic read off its graph, both turning
points right of the y-axis (2024 Nov P1 Q9).

The drawn f with its two turning points and its y-intercept labelled; the equation
is not printed. The parts, each read off the picture:

- **decreasing** (9.1): f decreases between the turning points when it opens up
  (a > 0), outside them when it opens down;
- **derivative_roots** (9.2): f′'s x-intercepts are the turning points' x;
- **concave_up** (9.3): the point of inflection halfway between the turning
  points, and f concave up on the side of the minimum;
- **k_positive_roots** (9.4): y = f(x) + k has three positive x-intercepts when
  the line y = −k meets f three times right of the y-axis: between the turning
  points' heights, and on the far side of the y-intercept from the arm that comes
  in from the left (above f(0) when f rises from −∞, below it when f falls from
  +∞). When f(0) lies between the heights it cuts the interval short; the memo
  says so.

The scene is ``cubic_graph_analysis``'s (its ``analyse`` builds f from
f′ = 3a(x − t₁)(x − t₂), t₁ + t₂ even so the inflection is whole), with the
turning points' x drawn from 1 to 6 so that both are right of the y-axis, which
9.4 needs. The heights' print limit (±40) leaves the pairs (1; 3), (1; 5), (2; 4),
(2; 6) and (3; 5); the y-intercept ranges over the same ±40, since a further-right
pair's heights sit far from f(0). The source's turning points are (1; 9) and
(5/2; 8), a half-integer the integer inflection rules out; its k is −9 < k < −8.
"""

from __future__ import annotations

import random

import sympy

from content.problems.cubic_graph_analysis import LIMIT, analyse
from content.steps import cubic
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

_A_CHOICES = (-2, -1, -1, 1, 1, 2)  # as cubic_graph_analysis: ±1 twice as often
_T = range(1, 7)  # both turning points right of the y-axis
_D = range(-LIMIT, LIMIT + 1)  # the y-intercept, on the heights' scale


def _gen(rng: random.Random) -> dict:
    while True:
        a = rng.choice(_A_CHOICES)
        t1, t2 = sorted(rng.sample(_T, 2))
        d = rng.choice(_D)
        res = analyse(a, t1, t2, d)
        if res is not None:
            break
    lead_sign = 1 if a > 0 else -1
    return {
        "a": a,
        "t1": t1,
        "t2": t2,
        "d": d,
        "f_expanded": res["f_expanded"],
        "y1": res["y1"],
        "y2": res["y2"],
        "decreasing_set": res["decreasing_set"],
        "derivative_roots": res["derivative_roots"],
        "inflection_x": res["p"],
        "concave_up_set": res["concave_up_set"],
        "k_set": cubic.k_positive_roots(res["y1"], res["y2"], d, lead_sign, t1),
    }


def _step(kind: str, key: str, part: str, marks: int = 1) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


cubic_graph_positive_roots = Problem(
    id="cubic_graph_positive_roots",
    type_id="cubic_graph_positive_roots",
    name="A cubic read off its graph: where it decreases, f′'s roots, concave up, "
    "k for three positive roots",
    artifact_type="practice",
    problem_spec=_gen,
    # All eight of the source's marks are answer values: the two intervals and
    # k's range two each, both x two, and 9.3's inflection and side one each.
    verifier_spec=[
        _step("set_solution", "decreasing_set", "decreasing", marks=2),
        _step("set_equality", "derivative_roots", "derivative_roots", marks=2),
        _step("symbolic_equality", "inflection_x", "concave_up"),
        _step("set_solution", "concave_up_set", "concave_up"),
        _step("set_solution", "k_set", "k_positive_roots", marks=2),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="9", marks=8),
)


OPS = cubic.OPS


def model(p: dict) -> ProblemModel:
    """Read off the graph: the turning points and which way f opens give f′'s
    shape, and f″'s from that. Decreasing where f′ < 0, f′'s zeros the turning
    points, the inflection midway and concave up where f″ > 0; k from the heights
    cut at the y-intercept."""
    lead_sign = 1 if p["a"] > 0 else -1
    shape = cubic.f_prime_shape(p["t1"], p["t2"], lead_sign)
    f1 = Move(
        "f_prime_shape",
        {"t1": "t1", "t2": "t2", "lead_sign": "lead_sign"},
        {"f1": shape},
    )
    return ProblemModel(
        problem_id=cubic_graph_positive_roots.id,
        givens={
            "t1": p["t1"],
            "t2": p["t2"],
            "y1": p["y1"],
            "y2": p["y2"],
            "d": p["d"],
            "lead_sign": lead_sign,
        },
        asks=(
            Ask(
                "decreasing",
                (
                    f1,
                    Move(
                        "negative_set",
                        {"f": "f1"},
                        {"decreasing_set": p["decreasing_set"]},
                    ),
                ),
                answers=("decreasing_set",),
            ),
            Ask(
                "derivative_roots",
                (
                    f1,
                    Move(
                        "zeros",
                        {"f": "f1"},
                        {"derivative_roots": p["derivative_roots"]},
                    ),
                ),
                answers=("derivative_roots",),
            ),
            Ask(
                "concave_up",
                (
                    Move(
                        "midway",
                        {"t1": "t1", "t2": "t2"},
                        {"inflection_x": p["inflection_x"]},
                    ),
                    f1,
                    Move("derivative", {"f": "f1"}, {"f2": cubic.derivative(shape)}),
                    Move(
                        "positive_set",
                        {"f": "f2"},
                        {"concave_up_set": p["concave_up_set"]},
                    ),
                ),
                answers=("inflection_x", "concave_up_set"),
            ),
            Ask(
                "k_positive_roots",
                (
                    Move(
                        "k_positive_roots",
                        {
                            "y1": "y1",
                            "y2": "y2",
                            "d": "d",
                            "lead_sign": "lead_sign",
                            "t1": "t1",
                        },
                        {"k_set": p["k_set"]},
                    ),
                ),
                answers=("k_set",),
            ),
        ),
    )
