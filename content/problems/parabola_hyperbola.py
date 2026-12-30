"""
Functions & Graphs — ``parabola_hyperbola`` (2023 Nov P1 Q5, 18 marks).

A parabola ``f(x) = a(x − p)² + q`` and a hyperbola ``g(x) = d/x`` drawn on one
stem: g passes through B, the turning point of f. f's x-intercepts are printed;
C is its y-intercept. A line ``h(x) = mx + k`` comes in for the last two parts:

    turning_point     B = (p; q), read off the vertex form                    (2)
    c_point           C = (0; f(0))                                           (2)
    d_value           d = p·q, g through B                                    (1)
    g_range           y ≠ 0                                                   (1)
    product_sign      f(x)·g(x) ≤ 0: f and g on opposite sides of the x-axis,
                      or f = 0                                                (3)
    k_no_meet         mx + k = d/x has no root: mx² + kx − d = 0 with Δ < 0   (5)
    shift_to_tangent  h touches g at R (right of the y-axis); t with
                      y = f(x) + t through R                                  (4)

**The draw.** a is ±½, ±1 or ±2 (the source's −½), and q has the other sign, so f
cuts the x-axis: q = −a·w² puts the x-intercepts at p ± w, whole. p is 1 to 5
either side of the y-axis, so B, and with it g, lies in any quadrant (the source's
is the first). |q| is at most 18 and |f(0)| at most 24, for the graph. m has the
sign that lets some lines miss g (−d's), and its size is drawn so that both the bound on
k and R come out whole: with |d| = j·s², m = ∓j gives k ∈ (−2js; 2js) and
R = (s; d/s). R is in the first quadrant when d > 0 (as the source's), else the
fourth. An x-intercept at the origin (|p| = w, about one draw in five, as w is
small) is kept: C is then that intercept, and the memo says so. R is B itself
about one draw in seven (t = 0), which the memo says too.

Engine-graded: B (2), f(0), d, the range, the f·g set, the k set and t (1 each).
The rest of the working is hand-marked.
"""

from __future__ import annotations

import random

import sympy

from content.steps import parabola as parabola_steps
from content.steps import reciprocal
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")
_HALF = sympy.Rational(1, 2)
A_CHOICES = (-2, -1, -_HALF, _HALF, 1, 2)
P_CHOICES = (-5, -4, -3, -2, -1, 1, 2, 3, 4, 5)
# |q| and |f(0)| at most these: a graph that prints legibly
Q_LIMIT, C_LIMIT = 18, 24


def square_parts(d: int) -> tuple[int, ...]:
    """The s with s² dividing |d|: each gives m = ∓|d|/s² and R = (s; d/s)."""
    return tuple(s for s in range(1, abs(d) + 1) if abs(d) % (s * s) == 0)


def _results(p: dict) -> dict:
    a, h, q, s = p["a"], p["p"], p["q"], p["s"]
    f = a * (_x - h) ** 2 + q
    d = h * q
    sign = 1 if d > 0 else -1
    j = abs(d) // (s * s)
    m = -sign * j
    bound = 2 * j * s
    r_y = sympy.Rational(d, s)
    return {
        "f_expr": f,
        "g_expr": d / _x,
        "x_roots": (h - p["w"], h + p["w"]),
        "tp_x": h,
        "tp_y": q,
        "c_y": f.subs(_x, 0),
        "d": d,
        "g_range": sympy.Union(
            sympy.Interval.open(-sympy.oo, 0), sympy.Interval.open(0, sympy.oo)
        ),
        "product_set": sympy.solveset(f * d / _x <= 0, _x, sympy.S.Reals),
        "m": m,
        "k_set": sympy.Interval.open(-bound, bound),
        "quadrant": "first" if d > 0 else "fourth",
        "k_tan": sign * bound,
        "r_x": s,
        "r_y": r_y,
        "f_at_r": f.subs(_x, s),
        "t": r_y - f.subs(_x, s),
    }


def _gen(rng: random.Random) -> dict:
    while True:
        a = sympy.Rational(rng.choice(A_CHOICES))
        h, w = rng.choice(P_CHOICES), rng.randint(1, 6)
        q = -a * w * w
        if not q.is_integer or abs(q) > Q_LIMIT:
            continue
        if abs(a * h * h + q) > C_LIMIT:
            continue
        q = int(q)
        s = rng.choice(square_parts(h * q))
        params = {"a": a, "p": h, "w": w, "q": q, "s": s}
        return params | _results(params)


def _step(kind: str, key: str, part: str, **pad: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **pad}


parabola_hyperbola = Problem(
    id="parabola_hyperbola",
    type_id="parabola_hyperbola",
    name="Parabola and hyperbola through its turning point, off one shared stem",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step(
            "symbolic_equality",
            "tp_x",
            "turning_point",
            pad="number",
            asks="the $x$-coordinate of $B$",
        ),
        _step(
            "symbolic_equality",
            "tp_y",
            "turning_point",
            pad="number",
            asks="the $y$-coordinate of $B$",
        ),
        _step(
            "symbolic_equality",
            "c_y",
            "c_point",
            pad="number",
            asks="the $y$-coordinate of $C$",
        ),
        _step("symbolic_equality", "d", "d_value", pad="number"),
        _step("set_solution", "g_range", "g_range", pad="interval", letters="y"),
        _step(
            "set_solution",
            "product_set",
            "product_sign",
            pad="interval",
            letters="x",
            items=40,
        ),
        _step("set_solution", "k_set", "k_no_meet", pad="interval", letters="k"),
        _step("symbolic_equality", "t", "shift_to_tangent", pad="number"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="5", marks=18),
)


OPS = parabola_steps.OPS | reciprocal.OPS


def model(p: dict) -> ProblemModel:
    """f as printed (vertex form) and the gradient of h; one ask per part. The env
    is shared, so 5.7 works from 5.6's k interval."""
    return ProblemModel(
        problem_id=parabola_hyperbola.id,
        givens={"f": p["f_expr"], "m": p["m"], "quadrant": p["quadrant"]},
        asks=(
            Ask(
                "turning_point",
                (
                    Move("turning_x", {"f": "f"}, {"tp_x": p["tp_x"]}),
                    Move("evaluate", {"expr": "f", "x": "tp_x"}, {"tp_y": p["tp_y"]}),
                ),
                answers=("tp_x", "tp_y"),
            ),
            Ask(
                "c_point",
                (Move("evaluate", {"expr": "f", "x": 0}, {"c_y": p["c_y"]}),),
                answers=("c_y",),
            ),
            Ask(
                "d_value",
                (Move("k_through", {"point": ("tp_x", "tp_y")}, {"d": p["d"]}),),
                answers=("d",),
            ),
            Ask(
                "g_range",
                (Move("reciprocal_range", {}, {"g_range": p["g_range"]}),),
                answers=("g_range",),
            ),
            Ask(
                "product_sign",
                (
                    Move("reciprocal_of", {"d": "d"}, {"g_expr": p["g_expr"]}),
                    Move(
                        "product",
                        {"left": "f", "right": "g_expr"},
                        {"fg": p["f_expr"] * p["g_expr"]},
                    ),
                    Move(
                        "where_nonpositive",
                        {"expr": "fg"},
                        {"product_set": p["product_set"]},
                    ),
                ),
                answers=("product_set",),
            ),
            Ask(
                "k_no_meet",
                (
                    Move(
                        "meet_quadratic",
                        {"gradient": "m", "d": "d"},
                        {"quad": reciprocal.meet_quadratic(p["m"], p["d"])},
                    ),
                    Move(
                        "discriminant",
                        {"quad": "quad"},
                        {"disc": reciprocal.K**2 + 4 * p["m"] * p["d"]},
                    ),
                    Move("negative_in_k", {"expr": "disc"}, {"k_set": p["k_set"]}),
                ),
                answers=("k_set",),
            ),
            Ask(
                "shift_to_tangent",
                (
                    Move(
                        "tangent_k",
                        {"k_set": "k_set", "quadrant": "quadrant"},
                        {"k_tan": p["k_tan"]},
                    ),
                    Move(
                        "double_root", {"quad": "quad", "k": "k_tan"}, {"r_x": p["r_x"]}
                    ),
                    Move("evaluate", {"expr": "g_expr", "x": "r_x"}, {"r_y": p["r_y"]}),
                    Move(
                        "evaluate", {"expr": "f", "x": "r_x"}, {"f_at_r": p["f_at_r"]}
                    ),
                    Move(
                        "difference",
                        {"target": "r_y", "value": "f_at_r"},
                        {"t": p["t"]},
                    ),
                ),
                answers=("t",),
            ),
        ),
    )
