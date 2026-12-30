"""
Functions & Graphs — ``hyperbola_and_line`` (the shared-stem compound, NSC P1
hyperbola-and-line question).

One hyperbola ``f(x) = a/(x + p) + q`` and one line ``g`` share a stem: A is f's
x-intercept, B its y-intercept, and g passes through A. The tagged papers (2026
May, 2025 Nov) set this as a run of parts off that one picture:

    domain        x ∈ ℝ, x ≠ −p                                          (1)
    B             f(0)                                                   (1)
    A             f(x) = 0                                               (2)
    h             the axis of symmetry with positive gradient, y = x + t (2)
    g_h           where g and h meet: equate, solve, substitute back     (3)
    f_plus_g      f + g ≥ 0, read off f and −g                           (3)
    k_area        k for a right triangle on A, D(k; 0) and g of area S   (4)

The coupling is real, not a shared picture only: g is chosen so that −g is the line
through A and B. Then ``f + g ≥ 0`` is ``f ≥ −g``, and since f and −g meet exactly at
A and B, "use the graphs" works: ``f + g = −s·x(x − x_A)/(x + p)`` with s the
gradient of AB, three simple critical points, so the answer is always two intervals.

Every answer is an integer or an integer-bounded set: q and p divide a (A and B
whole), and the draws keep only those where g meets h at a lattice point (about
one in nine of them at A itself, which the memo points out). The triangle in
k_area has its right angle at D on the x-axis: legs |k − x_A| and
|g(k)| = |m||k − x_A|, so ``k = x_A ± d`` with ``|m|d²/2 = S``; d is drawn so S is
whole. Nine marks are engine-graded; the paper layer splits each part's headline
marks into those and hand-marked method lines.

**F1-gated** (``hyperbola_and_line_in_scope``): from the presented a, p and q, A
and B are whole and off the origin, g is not parallel to h, the two meet at a
lattice point, and the figures stay on a printable scale.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

LIMIT = 12  # |x_A|, |y_B| and g ∩ h's coordinates at most this: a legible graph
_A_RANGE = range(-36, 37)
_PQ_RANGE = range(-6, 7)
_D_RANGE = range(2, 21)  # |k − x_A|, the triangle's base


def analyse(a: int, p: int, q: int) -> dict | None:
    """Every answer but k_area's, re-derived from (a, p, q); None when out of
    scope. Shared by the generator and the F1 predicate so they agree by
    construction."""
    if 0 in (a, p, q) or a % q or a % p:
        return None
    xa = -a // q - p  # A: a/(x + p) = −q
    yb = a // p + q  # B: f(0)
    if xa == 0 or yb == 0:  # f through the origin: A and B coincide
        return None
    m = sympy.Rational(yb, xa)  # −g runs through A and B, so g has the gradient
    if m == 1:  # g parallel to h
        return None
    t = p + q  # h(x) = x + t through M(−p; q)
    # A on h (x_A + t = 0) is kept: g then meets h at A, a coincidence the method
    # still reaches honestly, and the memo says so; dropping it would teach that a
    # familiar answer must be a mistake
    gh_x = (t + yb) / (m - 1)  # m·x − y_B = x + t
    if not gh_x.is_integer:
        return None
    gh_y = gh_x + t
    if max(abs(xa), abs(yb), abs(gh_x), abs(gh_y)) > LIMIT:
        return None
    f = a / (_x + p) + q
    g = m * _x - yb
    return {
        "f_expr": f,
        "g_expr": g,
        "g_slope": m,
        "domain_set": sympy.Union(
            sympy.Interval.open(-sympy.oo, -p), sympy.Interval.open(-p, sympy.oo)
        ),
        "a_x": xa,
        "b_y": yb,
        "h_expr": _x + t,
        "t": t,
        "gh_x": int(gh_x),
        "gh_y": int(gh_y),
        "f_plus_g_set": _f_plus_g_set(m, xa, p),
    }


def _f_plus_g_set(m: sympy.Rational, xa: int, p: int) -> sympy.Set:
    """Where f + g ≥ 0. With −g the line through A and B, f + g = m·x(x − x_A)/(x + p):
    a sign table on its three critical points, closed at the zeros 0 and x_A, open
    at the asymptote."""
    cuts = sorted((0, xa, -p))
    edges = [-sympy.oo, *map(sympy.Integer, cuts), sympy.oo]
    pieces = []
    for lo, hi in zip(edges, edges[1:]):
        mid = (
            (lo + hi) / 2
            if lo.is_finite and hi.is_finite
            else (hi - 1 if lo == -sympy.oo else lo + 1)
        )
        if m * mid * (mid - xa) / (mid + p) > 0:
            pieces.append(
                sympy.Interval(
                    lo,
                    hi,
                    left_open=lo in (-p, -sympy.oo),
                    right_open=hi in (-p, sympy.oo),
                )
            )
    return sympy.Union(*pieces)


def k_values(m: sympy.Rational, xa: int, d: int) -> tuple[sympy.Rational, frozenset]:
    """The area S of the right triangle with legs d and |m|·d, and the two k."""
    return abs(m) * d * d / 2, frozenset((xa - d, xa + d))


# Every well-posed (a, p, q), grouped by g's gradient: the generator picks a gradient
# first, so the common −1 (p = q or a = pq give A and B the same distance from O)
# does not crowd out the rest.
_BY_SLOPE: dict[sympy.Rational, list[tuple[int, int, int]]] = defaultdict(list)
for _a in _A_RANGE:
    for _p in _PQ_RANGE:
        for _q in _PQ_RANGE:
            if (_res := analyse(_a, _p, _q)) is not None:
                _BY_SLOPE[_res["g_slope"]].append((_a, _p, _q))
_SLOPES = tuple(sorted(_BY_SLOPE))


def _gen(rng: random.Random) -> dict:
    a, p, q = rng.choice(_BY_SLOPE[rng.choice(_SLOPES)])
    res = analyse(a, p, q)
    assert res is not None
    m, xa = res["g_slope"], res["a_x"]
    d = rng.choice([d for d in _D_RANGE if k_values(m, xa, d)[0].is_integer])
    area, ks = k_values(m, xa, d)
    return {"a": a, "p": p, "q": q, "d": d, "area": int(area), "k_set": ks, **res}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: f and g as givens (f is
    ``hyperbola_properties``'s {a, m, q} with m = −p; g an expression in x), and
    each part's method as moves. Ops: ``content.steps.hyperbola``."""
    a, p, q = params["a"], params["p"], params["q"]
    f = {"a": a, "m": -p, "q": q}
    return ProblemModel(
        problem_id="hyperbola_and_line",
        givens={"f": f, "g": params["g_expr"]},
        asks=(
            Ask(
                "domain",
                (Move("domain_of", {"f": "f"}, {"domain_set": params["domain_set"]}),),
                answers=("domain_set",),
            ),
            Ask(
                "B",
                (Move("substitute", {"f": "f", "x": 0}, {"b_y": params["b_y"]}),),
                answers=("b_y",),
            ),
            Ask(
                "A",
                (Move("solve_zero", {"f": "f"}, {"a_x": params["a_x"]}),),
                answers=("a_x",),
            ),
            Ask(
                "h",
                (
                    Move(
                        "read_asymptotes",
                        {"f": "f"},
                        {"x_asymptote": -p, "y_asymptote": q},
                    ),
                    Move(
                        "intersect",
                        {"x": "x_asymptote", "y": "y_asymptote"},
                        {"m_x": -p, "m_y": q},
                    ),
                    Move(
                        "line_through",
                        {"point": ("m_x", "m_y"), "gradient": 1},
                        {"t": params["t"]},
                    ),
                    Move(
                        "write_line",
                        {"gradient": 1, "const": "t"},
                        {"h_expr": params["h_expr"]},
                    ),
                ),
                answers=("h_expr",),
            ),
            Ask(
                "g_h",
                (
                    Move(
                        "solve_equal",
                        {"left": "g", "right": "h_expr"},
                        {"gh_x": params["gh_x"]},
                    ),
                    Move(
                        "evaluate",
                        {"expr": "h_expr", "x": "gh_x"},
                        {"gh_y": params["gh_y"]},
                    ),
                ),
                answers=("gh_x", "gh_y"),
            ),
            Ask(
                "f_plus_g",
                (
                    # f + g ≥ 0 is f ≥ −g, and −g is the line through A and B
                    Move("negate", {"line": "g"}, {"neg_g": -params["g_expr"]}),
                    # so f meets −g at A and B, and the sign table is cut there and
                    # at the asymptote: a wrong A carries through to the region
                    Move(
                        "sign_table",
                        {
                            "f": "f",
                            "line": "neg_g",
                            "meets": ("a_x", "b_x"),
                            "relation": "rel",
                        },
                        {"f_plus_g_set": params["f_plus_g_set"]},
                    ),
                ),
                answers=("f_plus_g_set",),
                givens={"rel": "ge", "b_x": 0},  # B is on the y-axis
            ),
            Ask(
                "k_area",
                (
                    Move("gradient_of", {"line": "g"}, {"g_slope": params["g_slope"]}),
                    Move(
                        "triangle_base",
                        {"gradient": "g_slope", "area": "area"},
                        {"d": params["d"]},
                    ),
                    Move(
                        "either_side",
                        {"x": "a_x", "d": "d"},
                        {"k_set": params["k_set"]},
                    ),
                ),
                answers=("k_set",),
                givens={"area": params["area"]},
            ),
        ),
    )


def _step(kind: str, key: str, part: str, marks: int = 1, **pad: str) -> dict:
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **pad,
    }


hyperbola_and_line = Problem(
    id="hyperbola_and_line",
    type_id="hyperbola_and_line",
    name="Hyperbola and line off one shared stem (NSC P1 functions)",
    artifact_type="practice",
    problem_spec=_gen,
    # Nine answer-value marks; the paper layer splits each part's headline marks
    # into these and hand-marked method lines.
    verifier_spec=[
        _step("set_solution", "domain_set", "domain", pad="interval", letters="x"),
        _step(
            "symbolic_equality",
            "b_y",
            "B",
            pad="number",
            asks="the $y$-coordinate of $B$",
        ),
        _step(
            "symbolic_equality",
            "a_x",
            "A",
            pad="number",
            asks="the $x$-coordinate of $A$",
        ),
        _step(
            "symbolic_equality",
            "h_expr",
            "h",
            pad="expression",
            asks="$h(x)$",
            letters="x",
        ),
        _step(
            "symbolic_equality", "gh_x", "g_h", pad="number", asks="the $x$-coordinate"
        ),
        _step(
            "symbolic_equality", "gh_y", "g_h", pad="number", asks="the $y$-coordinate"
        ),
        _step(
            "set_solution",
            "f_plus_g_set",
            "f_plus_g",
            marks=2,
            pad="interval",
            letters="x",
            items=40,
        ),
        _step("set_equality", "k_set", "k_area", pad="solutions"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="5",  # the whole hyperbola-and-line question
        marks=16,
    ),
)
