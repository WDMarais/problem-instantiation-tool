"""
Analytical geometry — ``circle_perpendicular_tangents`` (2024 November P2 4): a circle
with a general centre, the diameter through a given point, the tangents at two points
a quarter turn apart, and the angle a chord makes with that diameter.

Printed: the centre M(a; b), a point P on the circle, and R(d; y_R) on it with the
sign of d. L is the far end of the diameter through P. The figure names the
x-intercepts of PL and RL, and T, where the tangents at P and R meet. Asked:

- **diameter_end**: L = 2M − P;
- **tangent**: the gradient of MP, the tangent at P perpendicular to it, then c;
- **equation**: a show-that. The circle's general form is printed; r² = MP² is
  graded, and the expansion is hand-marked;
- **d**: a show-that. y = y_R in the printed equation gives two roots, one of each
  sign; the printed sign picks R's;
- **angle_l**: L̂ through the inclinations of LP and LR (the exterior angle of the
  triangle they make with the x-axis);
- **perp**: the gradient of RM and the tangent at R perpendicular to it; that the
  product with the tangent at P is −1 is hand-marked.

**The method is the model.** The generator draws the givens and replays
``model()``'s moves through the ops (``content.steps.lines``, ``content.steps.circle``)
to get every answer, so the method is written once.

**The draw.** P = M + (u; v), with u and v whole numbers from 1 to 6 in size (r² = u² +
v², usually not a square). R is P turned a quarter turn about M, either way: R − M is
(−v; u) or (v; −u). The tangents at P and R are then perpendicular (what perp shows),
and L̂ = 45° always, since the chord PR subtends 90° at the centre. That's the
source's structure, not a coincidence of the numbers; the inclinations carry the
variety. Rejected:

- |u| = |v|: LR would be vertical or horizontal, with no inclination or no x-intercept;
- L on the x-axis (b = v): both lines would cut the axis at L, and the triangle the
  memo's exterior angle needs collapses;
- an x-intercept of LP or LR more than 3r from M: the diagram, which draws both
  lines down to the axis, could not hold it.

Both roots of y = y_R are a ± v, so "d > 0" or "d < 0" picks one only when they
straddle 0. So a is drawn with |a| < |v|: a real constraint (the printed sign must
decide R), not a cosmetic one. b is free in −4..6.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import circle, lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x, _y = sympy.symbols("x y")
OPS = {**lines.OPS, **circle.OPS}
_OFFSETS = range(1, 7)


class NoCleanInstanceError(RuntimeError):
    """The draw found no figure that meets the constraints in the docstring."""


def _axis_reach_sq(p, q, centre) -> sympy.Rational:
    """The squared distance from ``centre`` to where the line through ``p`` and ``q``
    cuts the x-axis."""
    grad = lines.gradient(p, q)
    x0 = lines.x_intercept(grad, lines.intercept(grad, q))
    return (x0 - centre[0]) ** 2 + centre[1] ** 2


def _general_form(a, b, radius_sq):
    """The circle's "= 0" side, expanded: x² + y² + Dx + Ey + F."""
    return sympy.expand((_x - a) ** 2 + (_y - b) ** 2 - radius_sq)


def _asks(r) -> tuple[Ask, ...]:
    """The asks, with each move's results read from ``r`` by name (``None`` for
    each one while the generator replays them)."""
    R, L = ("d_shown", "R_y"), ("L_x", "L_y")
    return (
        Ask(
            "diameter_end",
            (
                Move(
                    "diameter_end",
                    {"centre": "centre", "point": "P"},
                    {"L_x": r["L_x"], "L_y": r["L_y"]},
                ),
            ),
            answers=("L_x", "L_y"),
        ),
        Ask(
            "tangent",
            (
                Move("gradient", {"p": "centre", "q": "P"}, {"m_MP": r["m_MP"]}),
                Move("perpendicular", {"m": "m_MP"}, {"tangent_m": r["tangent_m"]}),
                Move(
                    "intercept",
                    {"m": "tangent_m", "point": "P"},
                    {"tangent_c": r["tangent_c"]},
                ),
            ),
            answers=("m_MP", "tangent_m", "tangent_c"),
        ),
        Ask(
            "equation",
            (
                Move(
                    "distance_sq",
                    {"p": "centre", "q": "P"},
                    {"radius_sq": r["radius_sq"]},
                ),
                Move(
                    "write_circle",
                    {"centre": "centre", "radius_sq": "radius_sq"},
                    {"circle": r["circle"]},
                ),
            ),
            answers=("radius_sq",),
        ),
        Ask(
            "d",
            (
                Move(
                    "meets_line",
                    {"circle": "circle_shown", "m": 0, "c": "R_y"},
                    {"xs_R": r["xs_R"]},
                ),
                Move("pick_x", {"xs": "xs_R", "side": "d_side"}, {"d": r["d"]}),
            ),
            answers=(),  # a show-that: d is printed, so hand-marked
        ),
        Ask(
            "angle_l",
            (
                Move("gradient", {"p": "P", "q": L}, {"m_PL": r["m_PL"]}),
                Move("inclination", {"m": "m_PL"}, {"incl_PL": r["incl_PL"]}),
                Move("gradient", {"p": R, "q": L}, {"m_RL": r["m_RL"]}),
                Move("inclination", {"m": "m_RL"}, {"incl_RL": r["incl_RL"]}),
                Move(
                    "angle_between_inclinations",
                    {"theta1": "incl_PL", "theta2": "incl_RL"},
                    {"angle_L": r["angle_L"]},
                ),
            ),
            answers=("m_PL", "incl_PL", "m_RL", "incl_RL", "angle_L"),
        ),
        Ask(
            "perp",
            (
                Move("gradient", {"p": R, "q": "centre"}, {"m_RM": r["m_RM"]}),
                Move("perpendicular", {"m": "m_RM"}, {"m_RT": r["m_RT"]}),
            ),
            answers=("m_RM", "m_RT"),
        ),
    )


def _givens(p: dict) -> dict:
    return {
        "centre": (p["a"], p["b"]),
        "P": (p["P_x"], p["P_y"]),
        "circle_shown": _general_form(p["a"], p["b"], p["P_r_sq"]),
        "R_y": p["R_y"],
        "d_side": "right" if p["d_shown"] > 0 else "left",
        "d_shown": p["d_shown"],
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the stem
    prints: M, P, the circle's general form (4.3 shows it, so later parts read the
    printed one), R's y and the sign of d, and d itself (4.4 shows it). One ask per
    part, in the paper's order."""
    return ProblemModel(
        problem_id="circle_perpendicular_tangents",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    for _ in range(1000):
        u = rng.choice(_OFFSETS) * rng.choice((1, -1))
        v = rng.choice(_OFFSETS) * rng.choice((1, -1))
        turn = rng.choice((1, -1))
        a = rng.randint(-abs(v) + 1, abs(v) - 1)
        b = rng.randint(-4, 6)
        if abs(u) == abs(v) or b == v:
            continue  # LR vertical or horizontal, or L on the x-axis
        rx, ry = a - turn * v, b + turn * u  # R = M + a quarter turn of (u; v)
        lx, ly = a - u, b - v
        if any(
            _axis_reach_sq(q, (lx, ly), (a, b)) > 9 * (u * u + v * v)
            for q in ((a + u, b + v), (rx, ry))
        ):
            continue  # an x-intercept too far out for the diagram
        drawn = {
            "a": a,
            "b": b,
            "u": u,
            "v": v,
            "turn": turn,
            "P_x": a + u,
            "P_y": b + v,
            "P_r_sq": u * u + v * v,
            "R_y": ry,
            "d_shown": rx,
        }
        blank = ProblemModel(
            "circle_perpendicular_tangents",
            _givens(drawn),
            _asks(defaultdict(lambda: None)),  # results come from the replay
        )
        return {**drawn, **replay(blank, OPS)}
    raise NoCleanInstanceError("circle_perpendicular_tangents: no clean instance")


def _step(key: str, part: str, kind: str = "symbolic_equality", **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


def _angle(key: str) -> dict:
    return _step(key, "angle_l", "numeric_equality", tolerance=0.05)


circle_perpendicular_tangents = Problem(
    id="circle_perpendicular_tangents",
    type_id="circle_tangent",
    name="Circle: diameter end, tangent, equation, d, angle at L, ⊥ tangents",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("L_x", "diameter_end"),
        _step("L_y", "diameter_end"),
        _step("m_MP", "tangent"),
        _step("tangent_m", "tangent"),
        _step("tangent_c", "tangent"),
        _step("radius_sq", "equation"),
        _step("m_PL", "angle_l"),
        _angle("incl_PL"),
        _step("m_RL", "angle_l"),
        _angle("incl_RL"),
        _angle("angle_L"),
        _step("m_RM", "perp"),
        _step("m_RT", "perp"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 November P2", question="4", marks=20),
)
