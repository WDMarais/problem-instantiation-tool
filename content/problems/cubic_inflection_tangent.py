"""
Calculus — ``cubic_inflection_tangent``: a cubic with a turning point on the x-axis,
printed expanded and factorised (2023 Nov P1 Q8).

f(x) = a(x − r)²(x − s), printed as its expansion and as that product. The parts:

- **turning_points** (8.1): f′(x) = 0 gives both stationary x; f there gives the
  points, one of them (r; 0) on the axis;
- **sketch** (8.2): hand-marked — the graph through both x-intercepts (touching
  at the double root), the y-intercept and the turning points; the memo draws it;
- **k_three_roots** (8.3): f(x) = k has three distinct real roots when the line
  y = k lies strictly between the turning points' heights;
- **tangent** (8.4): f″(x) = 0 gives the point of inflection, f′ there the
  tangent's gradient, and the line through the point follows;
- **inclination** (8.5): the angle that tangent makes with the positive x-axis,
  from tan θ = m (θ = 180° + arctan m when m < 0).

The stems are ``cubic_double_root``'s (the same scene, other asks): a ∈ {±1, ±2},
roots r ≠ s, neither 0, a multiple of 3 apart so the other turning point
(r + 2s)/3 and the point of inflection (2r + s)/3 are whole, and the curve's
heights within the limit that cubic's graph prints. f′ at the inflection is
−a(s − r)²/3, never 0, so the tangent always has an angle; the source's
f = −(x − 1)²(x − 4) gives m = 3 and θ = 71,57°.
"""

from __future__ import annotations

import random

import sympy

from content.problems.cubic_double_root import STEMS, h_of
from content.steps import cubic, lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")


def _gen(rng: random.Random) -> dict:
    a, r, s = rng.choice(STEMS)
    f = h_of(a, r, s)
    f1 = sympy.diff(f, _x)
    t2 = (r + 2 * s) // 3
    y2 = int(f.subs(_x, t2))
    xi = (2 * r + s) // 3
    yi = int(f.subs(_x, xi))
    m = int(f1.subs(_x, xi))
    lo, hi = sorted((0, y2))
    return {
        "a": a,
        "r": r,
        "s": s,
        "f_expanded": f,
        "stationary_x": frozenset((r, t2)),
        "tp_coords": frozenset(((r, 0), (t2, y2))),
        "k_set": sympy.Interval.open(lo, hi),
        "inflection_x": xi,
        "inflection_y": yi,
        "m": m,
        "tangent_rhs": m * _x + (yi - m * xi),
        "inclination": round(lines.inclination(m), 2),
    }


def _step(kind: str, key: str, part: str, marks: int = 1, **extra) -> dict:
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **extra,
    }


cubic_inflection_tangent = Problem(
    id="cubic_inflection_tangent",
    type_id="cubic_inflection_tangent",
    name="Cubic with a turning point on the x-axis: turning points, k for three "
    "roots, the tangent at the inflection and its inclination",
    artifact_type="practice",
    problem_spec=_gen,
    # Ten answer-value marks of the 14; the paper layer adds the hand-marked lines
    # (f′, f″ = 0, f′ at the inflection as the gradient, tan θ = m).
    verifier_spec=[
        _step("set_equality", "stationary_x", "turning_points"),
        _step("set_equality", "tp_coords", "turning_points", marks=2),
        _step("set_solution", "k_set", "k_three_roots", marks=2),
        _step("numeric_equality", "inflection_x", "tangent"),
        _step("numeric_equality", "inflection_y", "tangent"),
        _step("numeric_equality", "m", "tangent"),
        _step("symbolic_equality", "tangent_rhs", "tangent"),
        _step("numeric_equality", "inclination", "inclination", tolerance=0.05),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="8", marks=14),
)


OPS = {**cubic.OPS, "inclination": lines.OPS["inclination"]}


def model(p: dict) -> ProblemModel:
    """f′ = 0 for the stationary x and f there for the points; k between the two
    heights; f″ = 0 for the inflection, f′ there for the gradient, the line
    through it, and its inclination."""
    f = p["f_expanded"]
    f1 = sympy.diff(f, _x)
    xs = p["stationary_x"]
    t1, t2 = sorted(xs)
    differentiate = Move("derivative", {"f": "f"}, {"f1": f1})
    stationary = Move("zeros", {"f": "f1"}, {"stationary_x": xs})
    xi, yi, m = p["inflection_x"], p["inflection_y"], p["m"]
    tangent = (
        differentiate,
        Move("derivative", {"f": "f1"}, {"f2": sympy.diff(f1, _x)}),
        Move("only_zero", {"f": "f2"}, {"inflection_x": xi}),
        Move("evaluate", {"f": "f", "at": "inflection_x"}, {"inflection_y": yi}),
        Move("evaluate", {"f": "f1", "at": "inflection_x"}, {"m": m}),
        Move(
            "line_through",
            {"m": "m", "x0": "inflection_x", "y0": "inflection_y"},
            {"tangent_rhs": p["tangent_rhs"]},
        ),
    )
    return ProblemModel(
        problem_id=cubic_inflection_tangent.id,
        givens={"f": f, "k_form": "equals"},
        asks=(
            Ask(
                "turning_points",
                (
                    differentiate,
                    stationary,
                    Move(
                        "points_on",
                        {"f": "f", "xs": "stationary_x"},
                        {"tp_coords": p["tp_coords"]},
                    ),
                ),
                answers=("stationary_x", "tp_coords"),
            ),
            Ask(
                "k_three_roots",
                (
                    differentiate,
                    stationary,
                    Move("in_order", {"pair": "stationary_x"}, {"t1": t1, "t2": t2}),
                    Move("evaluate", {"f": "f", "at": "t1"}, {"y1": f.subs(_x, t1)}),
                    Move("evaluate", {"f": "f", "at": "t2"}, {"y2": f.subs(_x, t2)}),
                    Move(
                        "k_three_roots",
                        {"y1": "y1", "y2": "y2", "form": "k_form"},
                        {"k_set": p["k_set"]},
                    ),
                ),
                answers=("k_set",),
            ),
            Ask(
                "tangent",
                tangent,
                answers=("inflection_x", "inflection_y", "m", "tangent_rhs"),
            ),
            Ask(
                "inclination",
                (
                    *tangent[:5],
                    Move("inclination", {"m": "m"}, {"inclination": p["inclination"]}),
                ),
                answers=("inclination",),
            ),
        ),
    )
