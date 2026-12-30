"""
Functions & Graphs — ``exponential_and_line`` (2023 Nov P1 Q4, 14 marks).

An exponential ``f(x) = b^x − c`` drawn on a restricted domain (an interval whose
ends are each open or closed). A is f's y-intercept and B its x-intercept; a line
h runs through both, and g = f + c lifts f onto b^x:

    asymptote          y = −c                                                 (1)
    x_intercept        b^x = c, so B = (n; 0)                                  (2)
    line_equation      A = (0; 1 − c), the gradient AB, h(x) = mx + 1 − c      (3)
    vertical_distance  h and f at one x, the gap between them                  (3)
    shifted            g(x) = f(x) + c = b^x                                   (1)
    inverse_domain     the domain of g⁻¹ is the range of g on f's domain       (2)
    inverse_equation   x = b^y, so g⁻¹(x) = log_b x                            (2)

**The draw.** b is 2, 3, 4 or 5 (the source's 2), or its reciprocal, so f rises or
falls, and c is a whole power of it, b^n with n ≥ 1, so B is whole: at x = n when f
rises, −n when it falls. The domain holds both intercepts: from 1 to 3 units on the
side where f flattens out, and past B, by whole steps, on the side where it grows.
Each end is open or closed, at random (the source's [−2; 4)), and the range of g,
the domain of g⁻¹, carries the brackets over, swapped when f falls. b^x stays at
most 32 on the domain: A sits 1 above the asymptote, and on a taller window the
two would print as one line. The x for the vertical distance is any whole x in the
domain other than A's and B's (where it is 0): between them h is above f (the
source's x = 1), outside them f is above h.

Engine-graded: the asymptote, B, h's gradient and equation, the distance, g, the
domain of g⁻¹ and g⁻¹ (1 each). The rest of the working is hand-marked.
"""

from __future__ import annotations

import random

import sympy

from content.steps import exponential as exponential_steps
from content.steps import parabola as parabola_steps
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")
BASES = (2, 3, 4, 5)
# b^x at most this on the domain: A, 1 above the asymptote, stays apart from it
GROW_LIMIT = 32


def growth_pairs(beta: int) -> tuple[tuple[int, int], ...]:
    """(n, e): c = beta^n, and the domain's end e > n units out on the growing
    side, with beta^e within GROW_LIMIT."""
    return tuple(
        (n, e) for e in range(2, 10) if beta**e <= GROW_LIMIT for n in range(1, e)
    )


def _results(p: dict) -> dict:
    b, c, x_b, domain, x0 = p["b"], p["c"], p["x_b"], p["domain"], p["x0"]
    f = b**_x - c
    m = sympy.Rational(c - 1, x_b)
    h = m * _x + 1 - c
    g = b**_x
    return {
        "f_expr": f,
        "q": -c,
        "a_y": 1 - c,
        "m": m,
        "h_expr": h,
        "h_x0": h.subs(_x, x0),
        "f_x0": f.subs(_x, x0),
        "distance": abs(h.subs(_x, x0) - f.subs(_x, x0)),
        "g_expr": g,
        "inv_domain": exponential_steps.image_of(g, domain),
        "g_inv": sympy.log(_x) / sympy.log(b),
    }


def _gen(rng: random.Random) -> dict:
    while True:
        beta = rng.choice(BASES)
        rising = rng.random() < 0.5
        n, e_grow = rng.choice(growth_pairs(beta))
        e_flat = rng.randint(1, 3)
        side = 1 if rising else -1
        lo, hi = sorted((-side * e_flat, side * e_grow))
        domain = sympy.Interval(lo, hi, rng.random() < 0.5, rng.random() < 0.5)
        x_b = side * n
        pool = [x for x in range(lo, hi + 1) if x in domain and x not in (0, x_b)]
        if not pool:  # a short domain, open at its only spare end
            continue
        params = {
            "b": sympy.Integer(beta) if rising else sympy.Rational(1, beta),
            "c": beta**n,
            "x_b": x_b,
            "domain": domain,
            "x0": rng.choice(pool),
        }
        return params | _results(params)


def _step(kind: str, key: str, part: str, **pad: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **pad}


exponential_and_line = Problem(
    id="exponential_and_line",
    type_id="exponential_and_line",
    name="Exponential on a restricted domain, a line through its intercepts, "
    "and the inverse",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("symbolic_equality", "q", "asymptote", pad="number", asks="$y$"),
        _step(
            "symbolic_equality",
            "x_b",
            "x_intercept",
            pad="number",
            asks="the $x$-coordinate of $B$",
        ),
        _step(
            "symbolic_equality",
            "m",
            "line_equation",
            pad="number",
            asks="the gradient of $h$",
        ),
        _step(
            "symbolic_equality",
            "h_expr",
            "line_equation",
            pad="expression",
            asks="$h(x)$",
            letters="x",
        ),
        _step("symbolic_equality", "distance", "vertical_distance", pad="number"),
        _step(
            "symbolic_equality",
            "g_expr",
            "shifted",
            pad="expression",
            asks="$g(x)$",
            letters="x",
        ),
        _step(
            "set_solution", "inv_domain", "inverse_domain", pad="interval", letters="x"
        ),
        _step(
            "symbolic_equality",
            "g_inv",
            "inverse_equation",
            pad="log",
            asks="$y$",
            letters="x",
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="4", marks=14),
)


OPS = parabola_steps.OPS | exponential_steps.OPS


def model(p: dict) -> ProblemModel:
    """f as printed, its domain, the x of 4.4 and the shift of 4.5; one ask per
    part. The env is shared, so h comes from 4.2's B and g⁻¹ from 4.5's g."""
    return ProblemModel(
        problem_id=exponential_and_line.id,
        givens={"f": p["f_expr"], "domain": p["domain"], "x0": p["x0"], "c": p["c"]},
        asks=(
            Ask(
                "asymptote",
                (Move("asymptote_of", {"f": "f"}, {"q": p["q"]}),),
                answers=("q",),
            ),
            Ask(
                "x_intercept",
                (Move("real_root", {"f": "f"}, {"x_b": p["x_b"]}),),
                answers=("x_b",),
            ),
            Ask(
                "line_equation",
                (
                    Move("evaluate", {"expr": "f", "x": 0}, {"a_y": p["a_y"]}),
                    Move(
                        "gradient_between",
                        {"x1": 0, "y1": "a_y", "x2": "x_b", "y2": 0},
                        {"m": p["m"]},
                    ),
                    Move(
                        "write_line",
                        {"gradient": "m", "const": "a_y"},
                        {"h_expr": p["h_expr"]},
                    ),
                ),
                answers=("m", "h_expr"),
            ),
            Ask(
                "vertical_distance",
                (
                    Move(
                        "evaluate", {"expr": "h_expr", "x": "x0"}, {"h_x0": p["h_x0"]}
                    ),
                    Move("evaluate", {"expr": "f", "x": "x0"}, {"f_x0": p["f_x0"]}),
                    Move(
                        "vertical_distance",
                        {"y1": "h_x0", "y2": "f_x0"},
                        {"distance": p["distance"]},
                    ),
                ),
                answers=("distance",),
            ),
            Ask(
                "shifted",
                (
                    Move(
                        "combine",
                        {"f": "f", "scale": 1, "shift": "c"},
                        {"g_expr": p["g_expr"]},
                    ),
                ),
                answers=("g_expr",),
            ),
            Ask(
                "inverse_domain",
                (
                    Move(
                        "image_of",
                        {"f": "g_expr", "domain": "domain"},
                        {"inv_domain": p["inv_domain"]},
                    ),
                ),
                answers=("inv_domain",),
            ),
            Ask(
                "inverse_equation",
                (Move("log_inverse", {"f": "g_expr"}, {"g_inv": p["g_inv"]}),),
                answers=("g_inv",),
            ),
        ),
    )
