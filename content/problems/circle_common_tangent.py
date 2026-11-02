"""
Analytical geometry — ``circle_common_tangent`` (2023 November P2 4): two circles,
the small one centred at the origin, with a common tangent between them; the
large circle's centre G(t; 0) is on the x-axis.

Printed: the small circle x² + y² = r², D(p; y_D) on it in a named quadrant (the
tangent touches it there), and E, the midpoint of DF, where F is the large
circle's point of contact. Asked:

- **p**: a show-that. y = y_D in the small circle gives p = ±…; the quadrant
  picks one;
- **f**: F = 2E − D;
- **tangent**: the gradient of DE (E is on the tangent), then c through D;
- **t**: GF ⊥ the tangent (tangent ⊥ radius), and G is where that line meets
  the x-axis;
- **large_circle**: R² = GF², then the circle in general form;
- **translate**: the small circle slid k units along the x-axis touches the large
  one internally when its centre is R − r from G: k = t ∓ (R − r).

**The method is the model.** The generator draws the figure and replays
``model()``'s moves through the ops (``content.steps.lines``,
``content.steps.circle``) for every answer.

**The draw.** D = (p; q), with p and q whole numbers from 1 to 6 in size, either
sign. The tangent at D runs along w = (−q; p) reduced; E = D + i·w and F = D + 2i·w,
with i from 1 to 4 in size, either sign. G = F + s·(p; q) is on the x-axis, so s =
−y_F / q, and R = s·r. Rejected:

- s ≤ 1: G on O's side of the tangent (the source's tangent passes between the
  circles) or the large circle no larger than the small one, so the small one
  cannot touch it from inside;
- t not a whole number: the source's t is, and fractions would be a new kind of
  number for the family;
- s > 5: the diagram draws both circles to one scale, and past five times the
  radius the small circle and its labels are too small to read.

That leaves 108 figures: every quadrant equally, 14 values of r², s from 5/3 to
5. r² is a square in some of them (25), and then the translation's k is a whole
number: kept, as a well-posed coincidence.
"""

from __future__ import annotations

import random
from collections import defaultdict
from math import gcd

import sympy

from content.steps import circle, lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x, _y = sympy.symbols("x y")
OPS = {**lines.OPS, **circle.OPS}
_SIZES = range(1, 7)
_STEPS = range(1, 5)
_MAX_RATIO = 5


class NoCleanInstanceError(RuntimeError):
    """The draw found no figure that meets the constraints in the docstring."""


def quadrant(point) -> int:
    """The quadrant of a point off both axes, 1 to 4."""
    x, y = point
    return {(True, True): 1, (False, True): 2, (False, False): 3}.get((x > 0, y > 0), 4)


def _asks(r) -> tuple[Ask, ...]:
    """The asks, with each move's results read from ``r`` by name (``None`` for
    each one while the generator replays them)."""
    F = ("F_x", "F_y")
    return (
        Ask(
            "p",
            (
                Move(
                    "meets_line",
                    {"circle": "small_circle", "m": 0, "c": "D_y"},
                    {"xs_D": r["xs_D"]},
                ),
                Move("pick_x", {"xs": "xs_D", "side": "D_side"}, {"D_x": r["D_x"]}),
            ),
            answers=(),  # a show-that: p is printed, so hand-marked
        ),
        Ask(
            "f",
            (
                Move(
                    "other_end",
                    {"mid": "E", "end": "D"},
                    {"F_x": r["F_x"], "F_y": r["F_y"]},
                ),
            ),
            answers=("F_x", "F_y"),
        ),
        Ask(
            "tangent",
            (
                Move("gradient", {"p": "D", "q": "E"}, {"tangent_m": r["tangent_m"]}),
                Move(
                    "intercept",
                    {"m": "tangent_m", "point": "D"},
                    {"tangent_c": r["tangent_c"]},
                ),
            ),
            answers=("tangent_m", "tangent_c"),
        ),
        Ask(
            "t",
            (
                Move("perpendicular", {"m": "tangent_m"}, {"m_GF": r["m_GF"]}),
                Move(
                    "meets_x_axis",
                    {"m": "m_GF", "point": F},
                    {"t": r["t"], "G": r["G"]},
                ),
            ),
            answers=("m_GF", "t"),
        ),
        Ask(
            "large_circle",
            (
                Move(
                    "distance_sq", {"p": "G", "q": F}, {"large_r_sq": r["large_r_sq"]}
                ),
                Move(
                    "write_circle",
                    {"centre": "G", "radius_sq": "large_r_sq"},
                    {"large_circle": r["large_circle"]},
                ),
            ),
            answers=("large_r_sq", "large_circle"),
        ),
        Ask(
            "translate",
            (
                Move("radius", {"radius_sq": "small_r_sq"}, {"r_small": r["r_small"]}),
                Move("radius", {"radius_sq": "large_r_sq"}, {"r_large": r["r_large"]}),
                Move(
                    "touch_internally",
                    {"centre_x": "t", "big": "r_large", "small": "r_small"},
                    {"k_left": r["k_left"], "k_right": r["k_right"]},
                ),
            ),
            answers=("k_left", "k_right"),
        ),
    )


def _givens(p: dict) -> dict:
    return {
        "O": (0, 0),
        "small_r_sq": p["small_r_sq"],
        "small_circle": _x**2 + _y**2 - p["small_r_sq"],
        "D_y": p["D_y"],
        "D_side": "right" if p["p"] > 0 else "left",
        "quadrant": quadrant((p["p"], p["D_y"])),
        "D": (p["p"], p["D_y"]),  # 4.1 shows p, so later parts read it
        "E": (p["E_x"], p["E_y"]),
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the stem
    prints: the small circle, D's y and quadrant, p (4.1 shows it) and E. One ask
    per part, in the paper's order."""
    return ProblemModel(
        problem_id="circle_common_tangent",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    for _ in range(1000):
        p = rng.choice(_SIZES) * rng.choice((1, -1))
        q = rng.choice(_SIZES) * rng.choice((1, -1))
        i = rng.choice(_STEPS) * rng.choice((1, -1))
        g = gcd(p, q)
        wx, wy = -q // g, p // g  # along the tangent at D
        fx, fy = p + 2 * i * wx, q + 2 * i * wy
        s = sympy.Rational(-fy, q)  # G = F + s·(p; q) is on the x-axis
        if s <= 1 or s > _MAX_RATIO:
            continue  # G on O's side, the large circle not larger, or too large
        if not (fx + s * p).is_integer:
            continue  # t a fraction
        drawn = {
            "p": p,
            "D_y": q,
            "i": i,
            "small_r_sq": p * p + q * q,
            "E_x": p + i * wx,
            "E_y": q + i * wy,
        }
        blank = ProblemModel(
            "circle_common_tangent",
            _givens(drawn),
            _asks(defaultdict(lambda: None)),  # results come from the replay
        )
        return {**drawn, **replay(blank, OPS)}
    raise NoCleanInstanceError("circle_common_tangent: no clean instance")


def _step(key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
    }


circle_common_tangent = Problem(
    id="circle_common_tangent",
    type_id="circle_tangent",
    name="Two circles, a common tangent: p, F, the tangent, t, the circle, k",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("F_x", "f"),
        _step("F_y", "f"),
        _step("tangent_m", "tangent"),
        _step("tangent_c", "tangent"),
        _step("m_GF", "t"),
        _step("t", "t"),
        _step("large_r_sq", "large_circle"),
        _step("large_circle", "large_circle"),
        _step("k_left", "translate"),
        _step("k_right", "translate"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P2", question="4", marks=20),
)
