"""
Functions & Graphs — ``parabola_and_line`` (the shared-stem compound, NSC P1
parabola-and-line question).

One parabola ``f(x) = a(x − r)(x − s)`` and one line ``g`` share a stem: A and B are
f's x-intercepts, C its y-intercept, D its turning point, and g passes through B and
C. The tagged papers (2020 Nov, 2021 May and Nov, 2022 May, 2023 May, 2024 May and
Nov) set this question as a run of parts off that one picture:

    intercepts      A and B: factorise, zero product                       (3)
    turning_point   D: the axis of symmetry, then f there                  (3)
    range           y ≤ D's y (a < 0) or y ≥ it (a > 0)                    (1)
    g               g through B and C: gradient, then the equation         (3)
    f_vs_g          where f lies on or above g (or on or below, a > 0)     (2)
    max_distance    the largest vertical distance between them, C to B     (4)
    tangent_point   the point on f where the tangent is parallel to g      (4)
    k_tangent       k for which y = mx + k touches f                       (2)
    k_two_meets     k for which y = mx + k meets f twice                   (3)

The coupling is real, not a shared picture only. With B = (r; 0) and C = (0; ars),
g has gradient ``m = −as``, so ``f − g = a·x·(x − r)``: f and g meet exactly at C
and B, and the gap between them peaks halfway, at ``x = r/2``. The tangent parallel
to g touches f at that same x (a parabola's tangent parallel to a chord sits over
the chord's midpoint), which the memo shows by f′(x) = m rather than by quoting it.

Every answer is an integer or an integer-bounded set: ``r`` is even (so ``r/2`` is
whole) and ``r + s`` is even (so D's x is whole). Twelve marks are engine-graded;
the paper layer splits each part's headline marks into those and hand-marked
method lines.

**F1-gated** (``parabola_and_line_in_scope``): from the presented a, r and s, the
roots are distinct and non-zero (C is not an intercept, g is not the x-axis), not
opposites (D would sit on C), r and r + s are even, and the figures stay on a
printable scale.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

_A_CHOICES = (-2, -1, -1, 1, 1, 2)  # a = ±1 twice as often as ±2
_ROOTS = (-8, -6, -4, -2, 2, 4, 6, 8)  # even, so r/2 and (r + s)/2 are whole
LIMIT = 32  # |C| and |D's y| at most this: a graph that prints legibly


def analyse(a: int, r: int, s: int) -> dict | None:
    """Every answer, re-derived from (a, r, s); None when out of scope. Shared by
    the generator and the F1 predicate so they agree by construction."""
    if a == 0 or r == s or 0 in (r, s) or r + s == 0 or r % 2 or (r + s) % 2:
        return None
    f = sympy.expand(a * (_x - r) * (_x - s))
    cy = a * r * s
    dx = (r + s) // 2
    dy = int(f.subs(_x, dx))
    if abs(cy) > LIMIT or abs(dy) > LIMIT:
        return None
    m = -a * s  # g through B(r; 0) and C(0; ars)
    g = sympy.expand(m * _x + cy)
    lo, hi = sorted((0, r))
    tx = r // 2  # f′(x) = m
    ty = int(f.subs(_x, tx))
    k_tangent = ty - m * tx
    return {
        "f_expanded": f,
        "b_coeff": -a * (r + s),
        "c_y": cy,
        "x_roots": frozenset((r, s)),
        "d_x": dx,
        "d_y": dy,
        "range_set": (
            sympy.Interval(-sympy.oo, dy) if a < 0 else sympy.Interval(dy, sympy.oo)
        ),
        "g_slope": m,
        "g_expr": g,
        # a < 0: f is on or above g between C and B; a > 0: on or below
        "f_vs_g_set": sympy.Interval(lo, hi),
        "max_distance": abs(a) * r * r // 4,
        "t_x": tx,
        "t_y": ty,
        "k_tangent": k_tangent,
        "k_two_set": (
            sympy.Interval.open(-sympy.oo, k_tangent)
            if a < 0
            else sympy.Interval.open(k_tangent, sympy.oo)
        ),
    }


def _gen(rng: random.Random) -> dict:
    while True:
        a = rng.choice(_A_CHOICES)
        r, s = rng.choice(_ROOTS), rng.choice(_ROOTS)
        res = analyse(a, r, s)
        if res is not None:
            break
    return {"a": a, "r": r, "s": s, **res}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: f as printed, and where the figure
    puts B (the x-intercept g passes through) relative to A. One ask per part, in
    the order above; a paper picks the parts it asks. ``rel`` is the side f is on
    in f_vs_g: above g when f opens down, below when it opens up. Ops:
    ``content.steps.parabola``."""
    p = params
    f = p["f_expanded"]
    rel = "ge" if p["a"] < 0 else "le"
    gap = sympy.expand(f - p["g_expr"] if rel == "ge" else p["g_expr"] - f)
    tangent_point = ("t_x", "t_y")
    return ProblemModel(
        problem_id="parabola_and_line",
        givens={"f": f, "b_side": "left" if p["r"] < p["s"] else "right", "rel": rel},
        asks=(
            Ask(
                "intercepts",
                (Move("solve_zero", {"f": "f"}, {"x_roots": p["x_roots"]}),),
                answers=("x_roots",),
            ),
            Ask(
                "turning_point",
                (
                    Move("turning_x", {"f": "f"}, {"d_x": p["d_x"]}),
                    Move("evaluate", {"expr": "f", "x": "d_x"}, {"d_y": p["d_y"]}),
                ),
                answers=("d_x", "d_y"),
            ),
            Ask(
                "range",
                (
                    Move(
                        "range_from_extreme",
                        {"f": "f", "extreme": "d_y"},
                        {"range_set": p["range_set"]},
                    ),
                ),
                answers=("range_set",),
            ),
            Ask(
                "g",
                (
                    Move("evaluate", {"expr": "f", "x": 0}, {"c_y": p["c_y"]}),
                    Move(
                        "pick_root",
                        {"roots": "x_roots", "side": "b_side"},
                        {"b_x": p["r"]},
                    ),
                    Move(
                        "gradient_between",
                        {"x1": "b_x", "y1": 0, "x2": 0, "y2": "c_y"},
                        {"g_slope": p["g_slope"]},
                    ),
                    Move(
                        "write_line",
                        {"gradient": "g_slope", "const": "c_y"},
                        {"g_expr": p["g_expr"]},
                    ),
                ),
                answers=("g_slope", "g_expr"),
            ),
            Ask(
                "f_vs_g",
                (
                    Move(
                        "where",
                        {"left": "f", "right": "g_expr", "relation": "rel"},
                        {"f_vs_g_set": p["f_vs_g_set"]},
                    ),
                ),
                answers=("f_vs_g_set",),
            ),
            Ask(
                "max_distance",
                (
                    Move(
                        "gap",
                        {"f": "f", "g": "g_expr", "relation": "rel"},
                        {"gap": gap},
                    ),
                    Move("turning_x", {"f": "gap"}, {"gap_x": p["t_x"]}),
                    Move(
                        "evaluate",
                        {"expr": "gap", "x": "gap_x"},
                        {"max_distance": p["max_distance"]},
                    ),
                ),
                answers=("max_distance",),
            ),
            Ask(
                "tangent_point",
                (
                    Move("derivative", {"f": "f"}, {"f_prime": sympy.diff(f, _x)}),
                    Move(
                        "solve_equal",
                        {"left": "f_prime", "right": "g_slope"},
                        {"t_x": p["t_x"]},
                    ),
                    Move("evaluate", {"expr": "f", "x": "t_x"}, {"t_y": p["t_y"]}),
                ),
                answers=("t_x", "t_y"),
            ),
            Ask(
                "k_tangent",
                (
                    Move(
                        "intercept_through",
                        {"point": tangent_point, "gradient": "g_slope"},
                        {"k_tangent": p["k_tangent"]},
                    ),
                ),
                answers=("k_tangent",),
            ),
            Ask(
                "k_two_meets",
                (
                    Move(
                        "k_meets_twice",
                        {"f": "f", "gradient": "g_slope"},
                        {"k_two_set": p["k_two_set"]},
                    ),
                ),
                answers=("k_two_set",),
            ),
        ),
    )


def _step(kind: str, key: str, part: str, **pad: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **pad}


parabola_and_line = Problem(
    id="parabola_and_line",
    type_id="parabola_and_line",
    name="Parabola and line off one shared stem (NSC P1 functions)",
    artifact_type="practice",
    problem_spec=_gen,
    # Twelve answer-value steps; the paper layer splits each part's headline marks
    # into these and hand-marked method lines.
    verifier_spec=[
        _step("set_equality", "x_roots", "intercepts", pad="solutions"),
        _step(
            "symbolic_equality",
            "d_x",
            "turning_point",
            pad="number",
            asks="the $x$-coordinate of $D$",
        ),
        _step(
            "symbolic_equality",
            "d_y",
            "turning_point",
            pad="number",
            asks="the $y$-coordinate of $D$",
        ),
        _step("set_solution", "range_set", "range", pad="interval", letters="y"),
        _step(
            "symbolic_equality",
            "g_slope",
            "g",
            pad="number",
            asks="the gradient of $g$",
        ),
        _step(
            "symbolic_equality",
            "g_expr",
            "g",
            pad="expression",
            asks="$g(x)$",
            letters="x",
        ),
        _step("set_solution", "f_vs_g_set", "f_vs_g", pad="interval", letters="x"),
        _step("symbolic_equality", "max_distance", "max_distance", pad="number"),
        _step(
            "symbolic_equality",
            "t_x",
            "tangent_point",
            pad="number",
            asks="the $x$-coordinate",
        ),
        _step(
            "symbolic_equality",
            "t_y",
            "tangent_point",
            pad="number",
            asks="the $y$-coordinate",
        ),
        _step("symbolic_equality", "k_tangent", "k_tangent", pad="number"),
        _step("set_solution", "k_two_set", "k_two_meets", pad="interval", letters="k"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 May/June P1",
        question="6",  # the whole parabola-and-line question
        marks=18,
    ),
)
