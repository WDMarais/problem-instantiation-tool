"""
Functions & Graphs — ``parabola_and_exponential`` (the shared-stem compound, NSC P1
parabola-and-exponential question).

One parabola ``g(x) = a(x − r)(x − s)`` and one exponential ``f(x) = ±b^x + q``
share a stem: B and C are g's x-intercepts, D its turning point, and D lies on f's
asymptote, so ``q`` is D's y. T is the point on f straight above or below D. The
tagged paper (2026 May) sets this as a run of parts off that one picture:

    turning_point   D: the axis of symmetry, then g there                  (3)
    monotone        where g increases (or decreases)                       (1)
    roots           B and C: factorise, zero product                       (3)
    k_roots         k for which g(x) = k has two distinct positive roots   (2)
    range           f's range, y < q (or y > q)                            (1)
    base_q          b and q from the length DT                             (4)
    is_function     why f is a function                                    (1)
    h_inverse       h = ∓f ± q = b^x, so h⁻¹(x) = log_b x                  (3)
    sketch          h⁻¹ with its intercept, asymptote and T″               (3)

The coupling is real, not a shared picture only: q is read off g (D on the
asymptote), and DT = b^{x_D} because T sits at D's x, so b comes from D too. g opens
down with f below its asymptote (−b^x + q, as the source), or up with f above it
(b^x + q): either way T lies between f's asymptote and the side f is on, and
h = b^x. T′ = (x_D; DT) on h reflects to T″ = (DT; x_D) on h⁻¹.

Every answer is an integer, a rational base or an integer-bounded set: r + s is
even (D's x is whole), the roots are non-zero and not opposites (so x_D ≠ 0: T is
not f's y-intercept, where DT = 1 for every b, and g(0) ≠ D's y, so the k interval
is not empty). "Positive roots" becomes "negative roots" when D is left of the
y-axis. Ten marks are engine-graded; the paper layer splits each part's headline
marks into those and hand-marked lines (4.7's reason and 4.9's sketch are wholly
hand-marked).

**F1-gated** (``parabola_and_exponential_in_scope``): from the presented g, f's
sign and DT, D is re-derived, q and b solved afresh, and b must be a positive
rational other than 1 with T on the side of the asymptote f is drawn on.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

_A_CHOICES = (-2, -1, -1, 1, 1, 2)  # a = ±1 twice as often as ±2
_ROOTS = tuple(r for r in range(-6, 7) if r)
# the exponential's base: integer, unit fraction or a simple fraction, either side
# of 1 (f rises or falls)
_BASES = tuple(
    sympy.Rational(n, d)
    for n, d in ((2, 1), (3, 1), (3, 2), (5, 2), (1, 2), (1, 3), (2, 3), (2, 5))
)
LIMIT = 16  # |g(0)| and |D's y| at most this: a graph that prints legibly
DT_LIMIT = 9  # DT's numerator and denominator at most this: T stays in the window


def analyse(a: int, r: int, s: int) -> dict | None:
    """Every answer that comes from g alone, re-derived from (a, r, s); None when
    out of scope. Shared by the generator and the F1 predicate."""
    if a == 0 or r == s or 0 in (r, s) or (r + s) % 2 or r + s == 0:
        return None
    g = sympy.expand(a * (_x - r) * (_x - s))
    xd = (r + s) // 2
    yd = int(g.subs(_x, xd))
    cy = a * r * s  # g(0)
    if abs(cy) > LIMIT or abs(yd) > LIMIT:
        return None
    rises_left = a < 0  # opening down: g increases left of D
    lo, hi = sorted((cy, yd))
    return {
        "g_expr": g,
        "b_coeff": -2 * a * xd,
        "c_y": cy,
        "d_x": xd,
        "d_y": yd,
        "x_roots": frozenset((r, s)),
        "increasing_set": (
            sympy.Interval.open(-sympy.oo, xd)
            if rises_left
            else sympy.Interval.open(xd, sympy.oo)
        ),
        "decreasing_set": (
            sympy.Interval.open(xd, sympy.oo)
            if rises_left
            else sympy.Interval.open(-sympy.oo, xd)
        ),
        # g(x) = k twice on D's side of the y-axis: k strictly between g(0) and D's y
        "k_set": sympy.Interval.open(lo, hi),
        "root_sign": "positive" if xd > 0 else "negative",
        # f is −b^x + q below its asymptote when g opens down, b^x + q above it when up
        "f_sign": -1 if a < 0 else 1,
        "q": yd,
        "range_set": (
            sympy.Interval.open(-sympy.oo, yd)
            if a < 0
            else sympy.Interval.open(yd, sympy.oo)
        ),
    }


def bases_for(xd: int) -> tuple[sympy.Rational, ...]:
    """The bases b whose DT = b^{x_D} stays a small fraction."""
    return tuple(b for b in _BASES if max((b**xd).p, (b**xd).q) <= DT_LIMIT)


# Every well-posed (a, r, s) that has at least one base. The roots (and so D) vary
# on their own; the base is drawn second, from those its D's x allows.
_STEMS = tuple(
    (a, r, s)
    for a in sorted(set(_A_CHOICES))
    for r in _ROOTS
    for s in _ROOTS
    if r < s and (res := analyse(a, r, s)) is not None and bases_for(res["d_x"])
)


def _gen(rng: random.Random) -> dict:
    a = rng.choice(_A_CHOICES)
    r, s = rng.choice([(r, s) for aa, r, s in _STEMS if aa == a])
    res = analyse(a, r, s)
    assert res is not None
    xd = res["d_x"]
    base = rng.choice(bases_for(xd))
    dt = base**xd
    q = res["q"]
    ty = q + res["f_sign"] * dt  # T on f at x = x_D, DT from the asymptote
    monotone = rng.choice(("increasing", "decreasing"))
    return {
        "a": a,
        "r": r,
        "s": s,
        **res,
        "monotone": monotone,
        "monotone_set": res[f"{monotone}_set"],
        "base": base,
        "dt": dt,
        "t_y": ty,
        "f_expr": res["f_sign"] * base**_x + q,
        "h_expr": base**_x,
        "h_inverse": sympy.log(_x) / sympy.log(base),
        "t2": (dt, xd),  # T″, the image of T′(x_D; DT) on h⁻¹
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the paper prints:
    g, f's sign (−a^x + q or a^x + q), which way 4.2 asks g to go, the roots' sign
    in 4.4, DT, and, for 4.8 on, f with its numbers in and h's definition from f.
    4.8 works from that printed f, so a slip in b or q does not carry into h⁻¹.
    One ask per part, in the order above; 4.7's reason grades nothing. Ops:
    ``content.steps.parabola`` and ``content.steps.exponential``."""
    p = params
    sign, q = p["f_sign"], p["q"]
    return ProblemModel(
        problem_id="parabola_and_exponential",
        givens={
            "g": p["g_expr"],
            "f_sign": sign,
            "monotone": p["monotone"],
            "root_sign": p["root_sign"],
            "dt": p["dt"],
            "f_shown": p["f_expr"],  # printed in 4.8
            # h(x) = −f(x) + q or f(x) − q, printed in 4.8: h = scale·f + shift
            "h_scale": sign,
            "h_shift": -sign * q,
        },
        asks=(
            Ask(
                "turning_point",
                (
                    Move("turning_x", {"f": "g"}, {"d_x": p["d_x"]}),
                    Move("evaluate", {"expr": "g", "x": "d_x"}, {"d_y": p["d_y"]}),
                ),
                answers=("d_x", "d_y"),
            ),
            Ask(
                "monotone",
                (
                    Move(
                        "monotone_set",
                        {"f": "g", "axis": "d_x", "which": "monotone"},
                        {"monotone_set": p["monotone_set"]},
                    ),
                ),
                answers=("monotone_set",),
            ),
            Ask(
                "roots",
                (Move("solve_zero", {"f": "g"}, {"x_roots": p["x_roots"]}),),
                answers=("x_roots",),
            ),
            Ask(
                "k_roots",
                (
                    Move("evaluate", {"expr": "g", "x": 0}, {"c_y": p["c_y"]}),
                    Move(
                        "open_between",
                        {"ends": ("c_y", "d_y")},
                        {"k_set": p["k_set"]},
                    ),
                ),
                answers=("k_set",),
            ),
            Ask(
                "range",
                (
                    Move(
                        "exp_range",
                        {"sign": "f_sign", "asymptote": "d_y"},
                        {"range_set": p["range_set"]},
                    ),
                ),
                answers=("range_set",),
            ),
            Ask(
                "base_q",
                (
                    Move("asymptote_through", {"point": ("d_x", "d_y")}, {"q": q}),
                    Move(
                        "off_asymptote",
                        {"q": "q", "sign": "f_sign", "distance": "dt"},
                        {"t_y": p["t_y"]},
                    ),
                    Move(
                        "base_from_point",
                        {"sign": "f_sign", "q": "q", "point": ("d_x", "t_y")},
                        {"base": p["base"]},
                    ),
                ),
                answers=("base", "q"),
            ),
            Ask("is_function", (), answers=()),  # a reason, hand-marked
            Ask(
                "h_inverse",
                (
                    Move(
                        "combine",
                        {"f": "f_shown", "scale": "h_scale", "shift": "h_shift"},
                        {"h_expr": p["h_expr"]},
                    ),
                    Move("inverse", {"f": "h_expr"}, {"h_inverse": p["h_inverse"]}),
                ),
                answers=("h_inverse",),
            ),
            Ask(
                "sketch",
                (
                    # T′ sits on h at D's x, DT up from the x-axis
                    Move("evaluate", {"expr": "h_expr", "x": "d_x"}, {"t1_y": p["dt"]}),
                    Move("swap", {"point": ("d_x", "t1_y")}, {"t2": p["t2"]}),
                ),
                answers=(),  # a sketch, hand-marked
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


parabola_and_exponential = Problem(
    id="parabola_and_exponential",
    type_id="parabola_and_exponential",
    name="Parabola and exponential off one shared stem (NSC P1 functions)",
    artifact_type="practice",
    problem_spec=_gen,
    # Ten answer-value marks; the paper layer splits each part's headline marks
    # into these and hand-marked lines. ``monotone_set`` is the increasing or
    # decreasing set, whichever the instance asks.
    verifier_spec=[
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
        _step("set_solution", "monotone_set", "monotone", pad="interval", letters="x"),
        _step("set_equality", "x_roots", "roots", pad="solutions"),
        _step("set_solution", "k_set", "k_roots", marks=2, pad="interval", letters="k"),
        _step("set_solution", "range_set", "range", pad="interval", letters="y"),
        _step("symbolic_equality", "base", "base_q", pad="number", asks="$a$"),
        _step("symbolic_equality", "q", "base_q", pad="number", asks="$q$"),
        _step(
            "symbolic_equality",
            "h_inverse",
            "h_inverse",
            pad="log",
            asks="$y$",
            letters="x",
        ),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="4",  # the whole parabola-and-exponential question
        marks=21,
    ),
)
