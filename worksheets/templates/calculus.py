"""
Calculus templates: first principles, differentiation rules, tangents, stationary
points, optimisation, motion and concavity, and the shared-stem cubic compound.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

import sympy

from content.problems.common_tangent_parabolas import common_tangent_parabolas
from content.problems.concavity_inflection import concavity_inflection
from content.problems.concavity_inflection import model as concavity_model
from content.problems.cubic_double_root import cubic_double_root, h_of
from content.problems.cubic_double_root import model as double_root_model
from content.problems.cubic_graph_analysis import cubic_graph_analysis
from content.problems.cubic_graph_analysis import model as graph_model
from content.problems.cubic_graph_positive_roots import cubic_graph_positive_roots
from content.problems.cubic_graph_positive_roots import (
    model as positive_roots_model,
)
from content.problems.cubic_inflection_tangent import cubic_inflection_tangent
from content.problems.cubic_inflection_tangent import (
    model as inflection_tangent_model,
)
from content.problems.cubic_level_model import cubic_level_model, v_of
from content.problems.cubic_level_model import model as level_model
from content.problems.cubic_positive_gradient import RELATIONS, cubic_positive_gradient
from content.problems.cubic_product_sign_line import cubic_product_sign_line
from content.problems.cubic_shared_analysis import cubic_shared_analysis
from content.problems.cubic_shared_analysis import model as shared_model
from content.problems.cubic_stationary_points import cubic_stationary_points
from content.problems.cubic_stationary_points import model as stationary_model
from content.problems.cylinder_rolled_sheet import cylinder_rolled_sheet
from content.problems.derivative_first_principles import derivative_first_principles
from content.problems.derivative_first_principles_linear import (
    derivative_first_principles_linear,
)
from content.problems.derivative_polynomial import derivative_polynomial
from content.problems.derivative_rules import (
    derivative_rules,
    derivative_rules_rational_power,
)
from content.problems.derivative_split_quotient import derivative_split_quotient
from content.problems.derivative_surd_product import derivative_surd_product
from content.problems.motion_calculus import model as motion_model
from content.problems.motion_calculus import motion_calculus
from content.problems.optimisation_solve import optimisation_solve
from content.problems.parabola_inverse import parabola_inverse
from content.problems.poster_margins import poster_margins
from content.problems.power_rule_unknowns import power_rule_unknowns
from content.problems.speed_distance import model as speed_model
from content.problems.speed_distance import speed_distance
from content.problems.tangent_line import model as tangent_model
from content.problems.tangent_line import tangent_line
from content.steps import cubic
from render.cartesian import CartesianScene, Label, Polyline, render_scene
from render.cartesian import Point as ScenePoint
from render.geometry import GeometryFigure, Point, Segment, render_figure
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import (
    _par,
    _signed,
)
from worksheets.templates._line_steps import inclination_memo


# ── calculus (ladder 8) ───────────────────────────────────────────────────────
def _terms(tex: str) -> list[str]:
    """A sum's LaTeX cut before each top-level `` + `` / `` - ``: the terms, each
    with its sign, joining back to ``tex``."""
    cuts, depth = [0], 0
    for i, ch in enumerate(tex):
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth == 0 and i and tex[i : i + 3] in (" + ", " - "):
            cuts.append(i)
    return [tex[a:b] for a, b in zip(cuts, cuts[1:] + [len(tex)])]


def _tick_terms(head: str, tex: str, n: int, **ticks: int) -> MemoLine:
    """``head`` + the sum ``tex``: a tick on each term when it has ``n`` terms,
    else all on the line; ``ticks`` (engine/hand) the line's total."""
    terms = _terms(tex)
    if len(terms) != n:
        return MemoLine(head + tex, **ticks)
    each = {k: 1 for k, v in ticks.items() if v}
    rest = {k: v - n for k, v in ticks.items() if v}
    return MemoLine.of(head, *(Ticked(t, **each) for t in terms), **rest)


def _tick_or(
    parts: list[str], sep: str = r" \text{ or } ", *, engine: int = 0, hand: int = 0
) -> MemoLine:
    """Alternatives (roots, points, intervals) joined by ``sep``, ``engine``/``hand``
    ticks each when there are two; any other count carries twice that on the line."""
    if len(parts) != 2:
        return MemoLine(sep.join(parts), engine=2 * engine, hand=2 * hand)
    tick = {"engine": engine, "hand": hand}
    return MemoLine.of(Ticked(parts[0], **tick), sep, Ticked(parts[1], **tick))


@registers(derivative_first_principles)
def template_derivative_first_principles(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, c = params["a"], params["b"], params["c"]
    quo = sympy.latex(params["quotient"])
    der = params["derivative_latex"]
    _xh, _hh = sympy.symbols("x h")
    fxh = sympy.expand(a * (_xh + _hh) ** 2 + b * (_xh + _hh) + c)
    full = [
        r"f'(x) = \lim_{h \to 0} \dfrac{f(x+h) - f(x)}{h}",
        rf"f(x+h) = {sympy.latex(fxh)}",
        MemoLine(rf"\dfrac{{f(x+h) - f(x)}}{{h}} = {quo}", engine=3),
        MemoLine.of(  # the limit written, then its value
            Ticked(rf"f'(x) = \lim_{{h \to 0}}\left({quo}\right)", engine=1),
            Ticked(rf" = {der}", engine=1),
        ),
    ]
    return ProblemCard(
        instruction=r"Determine $f'(x)$ from first principles.",
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(derivative_rules)
def template_derivative_rules(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a_plain, n_plain = params["a_plain"], params["n_plain"]
    a_surd = params["a_surd"]
    a_recip, n_recip = params["a_recip"], params["n_recip"]
    const = params["const"]
    der = params["derivative_latex"]
    rewrite = (
        rf"f(x) = {a_plain}x^{{{n_plain}}} {_signed(a_surd)}x^{{1/2}} "
        rf"{_signed(a_recip)}x^{{-{n_recip}}} {_signed(const)}"
    )
    full = [
        rewrite,
        rf"f'(x) = {der}",
    ]
    return ProblemCard(
        instruction=(
            r"Differentiate $f$. Rewrite each surd and quotient term as a power "
            r"of $x$ first."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(derivative_rules_rational_power)
def template_derivative_rules_rational_power(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    der = params["derivative_latex"]
    if detail == "full":
        # The power-form mark sits on the rewrite, as the NSC memo ticks it
        # (2026 MJ 7.2.2: (1)(1) on the rewrite, (1)(1) on the derivative); the
        # engine earns it from the derivative's powers. Then a tick per derived term.
        steps = [
            MemoLine(params["rewrite_latex"], engine=1, hand=1, key="rewrite"),
            _tick_terms("f'(x) = ", der, 2, engine=2),
        ]
    else:  # no rewrite line: its engine mark stays on the derivative's line
        steps = [_tick_terms("f'(x) = ", der, 2, engine=3)]
    return ProblemCard(
        instruction=(
            r"Differentiate $f$. Rewrite each quotient and root as a power of $x$ "
            r"first."
        ),
        display_math=params["function_latex"],
        worked_steps=steps,
    )


@registers(derivative_polynomial)
def template_derivative_polynomial(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    der = params["derivative_latex"]
    full = [_tick_terms("f'(x) = ", der, 2, engine=2)]  # a tick a term, if two
    return ProblemCard(
        instruction=r"Determine $\dfrac{d}{dx}\left[\,f(x)\,\right]$.",
        display_math=rf"f(x) = {params['function_latex']}",
        worked_steps=full,
    )


@registers(derivative_surd_product)
def template_derivative_surd_product(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    full = [
        rf"g(x) = {params['expanded_latex']}",
        MemoLine(rf"g'(x) = {params['derivative_latex']}", engine=4),
    ]
    return ProblemCard(
        instruction=(
            r"Determine $g'(x)$. Multiply out and write each term as a power of "
            r"$x$ first."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(common_tangent_parabolas)
def template_common_tangent_parabolas(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x_t, m, y_t = params["x_t"], params["m"], params["y_t"]
    c0, a, b = params["c0"], params["a"], params["b"]
    # g is presented with a, b as literal UNKNOWNS (only the constant is given) —
    # the whole point of the ask is to solve for them, so never print the answers.
    g_unknown = rf"g(x) = ax^{{2}} + bx {_signed(c0) if c0 else ''}".rstrip()
    full = [
        rf"f'(x) = {params['f_prime_latex']}",
        MemoLine(rf"f'(x) = {m} \Rightarrow x = {x_t}", hand=1),
        MemoLine(rf"\text{{touch point: }}\ y = f({x_t}) = {y_t}", hand=1),
        MemoLine(rf"g'({x_t}) = 2a({x_t}) + b = {m}", hand=1),
        MemoLine(
            rf"g({x_t}) = a({x_t})^2 + b({x_t}) {_signed(c0) if c0 else ''} = {y_t}",
            hand=1,
        ),
        _tick_or([rf"a = {a}", rf"b = {b}"], r",\quad ", engine=1),
    ]
    return ProblemCard(
        instruction=(
            r"The line below is a common tangent to $f$ and $g$ (it touches both "
            r"at the same point). Calculate the values of $a$ and $b$."
        ),
        display_math=(rf"{params['line_latex']} \\ {params['f_latex']} \\ {g_unknown}"),
        worked_steps=full if detail == "full" else full[2:],
    )


@registers(tangent_line)
def template_tangent_line(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    res = tangent_model(params).results()
    x0, y0, grad = params["x0"], res["y0"], res["gradient"]
    fprime = sympy.latex(res["f1"])
    k = y0 - grad * x0
    full = [
        rf"f'(x) = {fprime}",
        MemoLine(rf"m = f'({x0}) = {grad}", engine=1),
        rf"y_0 = f({x0}) = {y0}",
        rf"c = {y0} - ({grad})({x0}) = {k}",
        MemoLine(params["tangent_latex"], engine=2),
    ]
    return ProblemCard(
        instruction=(
            rf"Find the equation of the tangent to $f$ at ${params['point_latex']}$."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(cubic_stationary_points)
def template_cubic_stationary_points(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    res = stationary_model(params).results()
    der = sympy.latex(res["f1"])
    fpp = sympy.latex(res["f2"])
    xs = sorted(res["stationary_x"])
    coords = sorted(res["tp_coords"])
    labels = dict(res["classification"])
    x_str = r",\ ".join(str(xv) for xv in xs)
    coord_str = r",\quad ".join(rf"({xv};\ {yv})" for xv, yv in coords)
    class_str = r",\quad ".join(
        rf"f''({xv}) {'<' if labels[xv] == 'local_max' else '>'} 0 "
        rf"\Rightarrow \text{{{labels[xv].replace('_', ' ')}}}"
        for xv in xs
    )
    full = [
        rf"f'(x) = {der}",
        rf"f'(x) = 0 \Rightarrow x = {x_str}",
        rf"\text{{turning points:}}\ {coord_str}",
        rf"f''(x) = {fpp}",
        class_str,
    ]
    return ProblemCard(
        instruction=(
            r"Find the turning points of $f$ and classify each as a local maximum "
            r"or minimum."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(optimisation_solve)
def template_optimisation_solve(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    xo, vo = params["optimal_x"], params["optimal_value"]
    full = [
        rf"Q'(x) = {params['derivative_latex']}",
        rf"Q'(x) = 0 \Rightarrow x = {xo}",
        rf"Q({xo}) = {vo}\quad(\text{{minimum}})",
    ]
    return ProblemCard(
        instruction=(
            r"For the quantity $Q(x)$ with $x > 0$, find the value of $x$ that "
            r"minimises $Q$, and the minimum value."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(motion_calculus)
def template_motion_calculus(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    res = motion_model(params).results()
    t_max, vmax = res["t_max"], res["max_velocity"]
    full = [
        rf"v(t) = s'(t) = {sympy.latex(res['velocity'])}",
        rf"a(t) = s''(t) = {sympy.latex(res['acceleration'])}",
        rf"a(t) = 0 \Rightarrow t = {t_max}\ \text{{s}}",
        rf"v({t_max}) = {vmax}\ \text{{m/s}}\quad(\text{{maximum velocity}})",
    ]
    return ProblemCard(
        instruction=(
            r"A body has displacement $s(t)$ metres after $t$ seconds. Find its "
            r"velocity, and its maximum velocity (where the acceleration is zero)."
        ),
        display_math=params["displacement_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(concavity_inflection)
def template_concavity_inflection(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    res = concavity_model(params).results()
    xi, yi = res["inflection_x"], res["inflection_y"]
    fpp = sympy.latex(res["f2"])
    up = res["concavity_right"] == "concave_up"
    rel = ">" if up else "<"
    word = "concave up" if up else "concave down"
    full = [
        rf"f''(x) = {fpp}",
        rf"f''(x) = 0 \Rightarrow x = {xi}",
        rf"\text{{inflection point}}\ ({xi};\ {yi})",
        rf"x > {xi}:\ f''(x) {rel} 0 \Rightarrow \text{{{word}}}",
    ]
    return ProblemCard(
        instruction=(
            r"Determine the point of inflection of $f$ and describe its concavity."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(cubic_shared_analysis)
def template_cubic_shared_analysis(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the NSC Q9 cubic. The stem states the cubic
    in expanded and factored ``(x − p)(x − k)²`` form with ``k`` unknown; no diagram
    (9.4 asks the student to draw it). Five sub-parts: find k (9.1), the turning
    points (9.2), the concavity at a point (9.3), the sketch (9.4, hand-drawn) and
    the maximum vertical gap to h = −2f′ (9.5). Engine-graded auto 0+2+1+0+2 = the
    canonical 5 (9.1 is a "show that": k is given, not graded); every method line
    and the sketch are hand-marked."""
    v = _cubic_values(params)
    fe = sympy.latex(v.f_expanded)
    return ProblemCard(
        instruction=("Given the cubic below, with $k$ a constant to be determined:"),
        # aligned on "=" over two lines: one line overran an A5 print column
        display_math=(
            rf"\begin{{aligned}} f(x) &= {fe} \\ &= (x {_signed(-v.p)})(x - k)^2"
            r"\end{aligned}"
        ),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CUBIC_PARTS, conv), cubic_shared_analysis, v, detail
        ),
    )


_X = sympy.Symbol("x")


@dataclass(frozen=True)
class _CubicValues:
    """The values the cubic stem shares with its parts."""

    p: int  # the single root
    k: int  # the double root (9.1 shows it)
    q: int  # where 9.3 asks the concavity
    x2: int  # the other turning point (x2; y2)
    y2: int
    lo: int  # 9.5's open interval (lo; hi)
    hi: int
    f_expanded: sympy.Expr
    f_prime: sympy.Expr
    f_double: sympy.Expr
    f_double_q: int  # f''(q)
    concavity_q: str  # "concave_up" / "concave_down"
    y_intercept: int
    h: sympy.Expr  # −2f′
    d: sympy.Expr  # h − f
    x_star: sympy.Expr  # where d peaks
    d_max: sympy.Expr


def _cubic_values(params: dict) -> _CubicValues:
    res = shared_model(params).results()
    return _CubicValues(
        p=params["p"],
        k=params["k"],
        q=params["q"],
        x2=res["x2"],
        y2=res["y2"],
        lo=params["lo"],
        hi=params["hi"],
        f_expanded=params["f_expanded"],
        f_prime=res["f_prime"],
        f_double=res["f_double"],
        f_double_q=res["f_double_q"],
        concavity_q=res["concavity_q"],
        y_intercept=params["y_intercept"],
        h=res["h"],
        d=res["d"],
        x_star=res["x_star"],
        d_max=res["d_max"],
    )


def _cubic_k(v: _CubicValues, *, conv: Conventions) -> PartText:
    b2 = int(v.f_expanded.coeff(_X, 2))  # x²-coefficient = −(p + 2k)
    return PartText(
        rf"Show that $k = {v.k}$.",
        [
            MemoLine(rf"x^2\text{{-coefficient}}:\ {v.p} + 2k = {-b2}", hand=1),
            MemoLine(rf"\Rightarrow\ 2k = {-b2 - v.p}\ \Rightarrow\ k = {v.k}", hand=1),
        ],
    )


def _cubic_turning_points(v: _CubicValues, *, conv: Conventions) -> PartText:
    k, x2, y2 = v.k, v.x2, v.y2
    # a root at 0 factors out as a bare x, written first: 3x(x - 2), not 3(x + 0)(x - 2)
    factors = "".join(
        "x" if r == 0 else rf"(x {_signed(-r)})" for r in sorted((k, x2), key=bool)
    )
    return PartText(
        "Calculate the coordinates of the turning points of $f$.",
        [
            MemoLine(rf"f'(x) = {sympy.latex(v.f_prime)} = 3{factors}", hand=1),
            # the x-values solved by hand; the other turning point's x graded
            MemoLine.of(
                Ticked(rf"f'(x) = 0\ \Rightarrow\ x = {k}", hand=1),
                r"\ \text{or}\ ",
                Ticked(rf"x = {x2}", engine=1),
            ),
            MemoLine(rf"f({k}) = 0,\quad f({x2}) = {y2}", engine=1),
            rf"\text{{turning points: }} ({k};\ 0)\ \text{{and}}\ ({x2};\ {y2})",
        ],
    )


def _cubic_concavity(v: _CubicValues, *, conv: Conventions) -> PartText:
    conc_words = v.concavity_q.replace("_", " ")
    conc_sign = "<" if v.f_double_q < 0 else ">"
    return PartText(
        rf"Describe the concavity of $f$ at $x = {v.q}$.",
        [
            MemoLine(rf"f''(x) = {sympy.latex(v.f_double)}", hand=1),
            MemoLine(
                rf"f''({v.q}) = {v.f_double_q} {conc_sign} 0"
                rf"\ \Rightarrow\ \text{{{conc_words}}}",
                engine=1,
            ),
        ],
    )


def _cubic_sketch(v: _CubicValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Draw the graph of $f$. Label ALL turning points and intercepts with the axes.",
        [
            # the intercepts and the shape (it touches at the double root)
            MemoLine.of(
                Ticked(
                    rf"x\text{{-intercepts: }} x = {v.p}\ (\text{{single}})", hand=1
                ),
                r",\ ",
                Ticked(rf"x = {v.k}\ (\text{{double — touches the axis}})", hand=1),
            ),
            MemoLine(rf"y\text{{-intercept: }} f(0) = {v.y_intercept}", hand=1),
            MemoLine(
                rf"\text{{turning points: }} ({v.k};\ 0),\ ({v.x2};\ {v.y2})", hand=1
            ),
        ],
    )


def _cubic_max_distance(v: _CubicValues, *, conv: Conventions) -> PartText:
    lo, hi = v.lo, v.hi
    xstar_tex = sympy.latex(v.x_star)
    return PartText(
        rf"Calculate the maximum vertical distance between $f$ and $h$ for "
        rf"${lo} < x < {hi}$, if $h(x) = -2f'(x)$.",
        [
            MemoLine(rf"h(x) = -2f'(x) = {sympy.latex(v.h)}", hand=1),
            MemoLine(rf"d(x) = h(x) - f(x) = {sympy.latex(v.d)}", hand=1),
            # d' = 0, and the x it gives chosen in the interval
            MemoLine.of(
                Ticked(rf"d'(x) = {sympy.latex(sympy.diff(v.d, _X))} = 0", hand=1),
                Ticked(rf"\ \Rightarrow\ x = {xstar_tex}\in ({lo};\ {hi})", hand=1),
            ),
            MemoLine(
                rf"d({xstar_tex}) = {sympy.latex(v.d_max)} \approx "
                rf"{conv.num_tex(round(float(v.d_max), 2))}",
                engine=2,
            ),
        ],
    )


CUBIC_PARTS = (
    PartSpec("k", _cubic_k, default_marks=2),
    PartSpec("turning_points", _cubic_turning_points, default_marks=4),
    PartSpec("concavity", _cubic_concavity, default_marks=2),
    PartSpec("sketch", _cubic_sketch, default_marks=4),
    PartSpec("max_distance", _cubic_max_distance, default_marks=6),
)


# ── the cubic read off its graph (cubic_graph_analysis) ───────────────────────
@dataclass(frozen=True)
class _CubicGraphValues:
    """The values the drawn-cubic stem shares with its parts."""

    a: int  # f′(x) = 3a(x − t1)(x − t2)
    t1: int
    t2: int
    y1: int  # f(t1)
    y2: int  # f(t2)
    d: int  # f(0)
    p: int  # the point of inflection's x
    f: sympy.Expr
    sign_ask: str  # "<" | ">": which sign of f′ is asked
    concave_ask: str  # "up" | "down"
    k_form: str  # "equals" | "plus"
    h: int  # g(x) = f(x − h)
    f_prime_set: sympy.Set
    concave_set: sympy.Set
    k_set: sympy.Set
    shifted_set: sympy.Set
    product_set: sympy.Set
    decreasing_set: sympy.Set
    increasing_set: sympy.Set
    concave_up_set: sympy.Set
    concave_down_set: sympy.Set


def _cubic_graph_values(params: dict) -> _CubicGraphValues:
    res = graph_model(params).results()
    return _CubicGraphValues(
        **{
            k: params[k]
            for k in "a t1 t2 y1 y2 d sign_ask concave_ask k_form h".split()
        },
        **{
            k: res[k]
            for k in (
                "f_prime_set concave_set k_set shifted_set product_set decreasing_set "
                "increasing_set concave_up_set concave_down_set"
            ).split()
        },
        p=res["inflection_x"],
        f=params["f_expanded"],
    )


def _cubic_graph_scene(v: _CubicGraphValues) -> CartesianScene:
    """f, both turning points labelled with their coordinates, the y-intercept."""
    reach = (v.t2 - v.t1) / 2 + 1  # past each turning point, so both arms show
    x_lo, x_hi = min(v.t1 - reach, -1.0), max(v.t2 + reach, 1.0)
    ys = [0.0, float(v.y1), float(v.y2), float(v.d)]
    pad = max(2.0, 0.15 * (max(ys) - min(ys)))
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    span = y_hi - y_lo
    fn = sympy.lambdify(_X, v.f)

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 200

    curve = tuple(
        (_xs(i), min(max(float(fn(_xs(i))), y_lo - span), y_hi + span))
        for i in range(201)
    )
    # each label clear of the curve: above a maximum, below a minimum
    t1_is_max = v.a > 0
    labels = []
    for t, y, is_max in ((v.t1, v.y1, t1_is_max), (v.t2, v.y2, not t1_is_max)):
        dy = 0.07 * span if is_max else -0.11 * span
        # on the y-axis, start the label just right of it rather than across it
        lx, anchor = (0.15, "start") if t == 0 else (float(t), "middle")
        labels += [
            ScenePoint(float(t), float(y)),
            Label(lx, float(y) + dy, f"({t}; {y})", anchor=anchor),
        ]
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo - 0.1 * span,  # room for a label below the lowest minimum
        y_max=y_hi + 0.1 * span,  # and above the highest maximum
        items=(Polyline(points=curve), *labels),
    )


@registers(cubic_graph_analysis)
def template_cubic_graph_analysis(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a cubic read off its graph: the drawn f
    with its turning points, and parts on f′ and f″ (see
    ``content/problems/cubic_graph_analysis.py``). Papers pick the parts they ask."""
    v = _cubic_graph_values(params)
    return ProblemCard(
        instruction=(
            r"The graph of a cubic function $f$ is drawn below. Its turning points "
            rf"are $({v.t1};\ {v.y1})$ and $({v.t2};\ {v.y2})$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_cubic_graph_scene(v)),
        subparts=compose_parts(
            bind_conv(CUBIC_GRAPH_PARTS, conv), cubic_graph_analysis, v, detail
        ),
    )


def _shape(v: _CubicGraphValues) -> str:
    """Why f rises and falls where it does: the leading coefficient's sign."""
    first, second = ("maximum", "minimum") if v.a > 0 else ("minimum", "maximum")
    rel = ">" if v.a > 0 else "<"
    return (
        rf"a {rel} 0:\ \text{{a {first} at }} x = {v.t1},\ "
        rf"\text{{a {second} at }} x = {v.t2}"
    )


def _cg_derivative_roots(
    v: _CubicGraphValues, engine: int = 2, *, conv: Conventions
) -> PartText:
    return PartText(
        r"Write down the $x$-coordinates of the points where $f'(x) = 0$.",
        [
            r"f'(x) = 0 \text{ at the turning points}",
            # a tick per root when both are graded
            _tick_or([rf"x = {v.t1}", rf"x = {v.t2}"], engine=1)
            if engine == 2
            else MemoLine(rf"x = {v.t1} \text{{ or }} x = {v.t2}", engine=engine),
        ],
    )


def _cg_stationary_x(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    """``_cg_derivative_roots`` where a paper grades both x-values as one mark."""
    return _cg_derivative_roots(v, engine=1, conv=conv)


def _cg_f_prime_sign(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    trend = "decreasing" if v.sign_ask == "<" else "increasing"
    return PartText(
        rf"Determine the values of $x$ for which $f'(x) {v.sign_ask} 0$.",
        [
            rf"{_shape(v)}:\ f'(x) {v.sign_ask} 0 \text{{ where }} f "
            rf"\text{{ is {trend}}}",
            MemoLine(conv.ineq(v.f_prime_set), engine=1),
        ],
    )


def _cg_inflection(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write down the $x$-coordinate of the point of inflection of $f$.",
        [
            r"x = \dfrac{x_1 + x_2}{2} \text{ (halfway between the turning points)}",
            MemoLine(rf"x = \dfrac{{{v.t1} + {_par(v.t2)}}}{{2}} = {v.p}", engine=1),
        ],
    )


def _cg_concavity(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    side = "minimum" if (v.concave_ask == "up") else "maximum"
    return PartText(
        rf"For which values of $x$ is $f$ concave {v.concave_ask}?",
        [
            MemoLine(
                r"\text{point of inflection at }"
                rf" x = \dfrac{{{v.t1} + {_par(v.t2)}}}{{2}} = {v.p}",
                hand=1,
            ),
            MemoLine(
                rf"\text{{concave {v.concave_ask} on the side of the {side}: }} "
                rf"{conv.ineq(v.concave_set)}",
                engine=1,
            ),
        ],
    )


def _cg_k_three_roots(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    lo, hi = sorted((v.y1, v.y2))
    if v.k_form == "equals":
        eq, lines = "f(x) = k", [MemoLine(rf"{lo} < k < {hi}", engine=1)]
    else:
        eq = "f(x) + k = 0"
        lines = [
            rf"f(x) = -k:\quad {lo} < -k < {hi}",
            MemoLine(conv.ineq(v.k_set).replace("x", "k"), engine=1),
        ]
    return PartText(
        rf"For which values of $k$ will ${eq}$ have three distinct real roots?",
        [
            r"\text{three meets when the line } y = "
            + ("k" if v.k_form == "equals" else "-k")
            + r" \text{ lies between the turning points' } y\text{-values}",
            *lines,
        ],
    )


def _cg_shifted(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    shift = f"x - {v.h}" if v.h > 0 else f"x + {-v.h}"
    way = "right" if v.h > 0 else "left"
    return PartText(
        rf"If $g(x) = f({shift})$, for which values of $x$ is $g$ increasing?",
        [
            MemoLine(
                rf"f \text{{ increasing: }} {conv.ineq(v.increasing_set)}", hand=1
            ),
            MemoLine(
                rf"g \text{{ is }} f \text{{ moved }} {abs(v.h)} \text{{ {way}: }} "
                rf"{conv.ineq(v.shifted_set)}",
                engine=1,
            ),
        ],
    )


def _cg_product_sign(v: _CubicGraphValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Determine the values of $x$ for which $f'(x) \cdot f''(x) < 0$.",
        [
            rf"f'(x) < 0:\ {conv.ineq(v.decreasing_set)};\quad "
            rf"f'(x) > 0:\ {conv.ineq(v.increasing_set)}",
            rf"f''(x) < 0 \text{{ (concave down)}}:\ "
            rf"{conv.ineq(v.concave_down_set)};\quad "
            rf"f''(x) > 0:\ {conv.ineq(v.concave_up_set)}",
            MemoLine(
                rf"\text{{opposite signs: }} {conv.ineq(v.product_set)}", engine=1
            ),
        ],
    )


CUBIC_GRAPH_PARTS = (
    PartSpec("derivative_roots", _cg_derivative_roots, default_marks=2),
    PartSpec("f_prime_sign", _cg_f_prime_sign, default_marks=2),
    PartSpec("inflection", _cg_inflection, default_marks=2),
    PartSpec("concavity", _cg_concavity, default_marks=2),
    PartSpec("k_three_roots", _cg_k_three_roots, default_marks=2),
    PartSpec("shifted", _cg_shifted, default_marks=2),
    PartSpec("product_sign", _cg_product_sign, default_marks=3),
    PartSpec("stationary_x", _cg_stationary_x, default_marks=1, paper_only=True),
)


# ── the cubic with a turning point on the x-axis (compound) ──────────────────


def _cubic_double_root_scene(p: dict) -> CartesianScene:
    """h, with A and C on the x-axis and B on the y-axis, labelled."""
    r, s, t2 = p["c_x"], p["a_x"], p["t2"]
    h = sympy.lambdify(_X, p["a"] * (_X - r) ** 2 * (_X - s))
    xs = (0, r, s, t2)
    x_lo, x_hi = min(xs) - 1.5, max(xs) + 1.5
    ys = [0.0, float(h(t2)), float(p["r"])]
    pad = max(2.0, 0.15 * (max(ys) - min(ys)))
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    span = y_hi - y_lo

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 200

    curve = tuple(
        (_xs(i), min(max(float(h(_xs(i))), y_lo - span), y_hi + span))
        for i in range(201)
    )
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo - 0.1 * span,
        y_max=y_hi + 0.1 * span,
        items=(
            Polyline(points=curve),
            ScenePoint(float(s), 0.0, label="A"),
            ScenePoint(0.0, float(p["r"]), label="B"),
            ScenePoint(float(r), 0.0, label="C"),
        ),
    )


def _cubic_tex(a: int) -> str:
    """The printed form, its leading coefficient a number and the rest letters."""
    lead = {1: "", -1: "-"}.get(a, str(a))
    return rf"h(x) = {lead}x^3 + px^2 + qx + r"


@registers(cubic_double_root)
def template_cubic_double_root(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 cubic drawn with a turning point on
    the x-axis (see ``content/problems/cubic_double_root.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            rf"The graph of ${_cubic_tex(p['a'])}$ is drawn below. "
            rf"$A({p['a_x']};\ 0)$ and $C({p['c_x']};\ 0)$ are the $x$-intercepts "
            r"of $h$, and $h$ has a turning point at $C$. $B$ is the $y$-intercept."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_cubic_double_root_scene(p)),
        # the parts read the model's results, laid over the params
        subparts=compose_parts(
            DOUBLE_ROOT_PARTS,
            cubic_double_root,
            {**p, **double_root_model(p).results()},
            detail,
        ),
    )


def _dr_coefficients(p: dict) -> PartText:
    a, r, s = p["a"], p["c_x"], p["a_x"]
    lead = {1: "", -1: "-"}.get(a, str(a))
    sq = sympy.expand((_X - r) ** 2)
    return PartText(
        r"Determine the values of $p$, $q$ and $r$.",
        [
            rf"h(x) = {lead}(x {_signed(-r)})^2(x {_signed(-s)})",
            rf"= {lead}({sympy.latex(sq)})(x {_signed(-s)})",
            rf"= {sympy.latex(h_of(a, r, s))}",
            MemoLine.of(  # a tick per coefficient
                Ticked(rf"p = {p['p']}", engine=1),
                r",\quad ",
                Ticked(rf"q = {p['q']}", engine=1),
                r",\quad ",
                Ticked(rf"r = {p['r']}", engine=1),
            ),
        ],
    )


def _dr_coefficients_show(p: dict) -> PartText:
    """ "coefficients" with p, q and r printed: the factors (two) and the expansion
    (one) earn the marks, by hand."""
    a, r, s = p["a"], p["c_x"], p["a_x"]
    lead = {1: "", -1: "-"}.get(a, str(a))
    sq = sympy.expand((_X - r) ** 2)
    return PartText(
        rf"Show that $p = {p['p']}$, $q = {p['q']}$ and $r = {p['r']}$.",
        [
            MemoLine.of(  # C is a double root, A a single one
                Ticked(rf"h(x) = {lead}(x {_signed(-r)})^2", hand=1),
                Ticked(rf"(x {_signed(-s)})", hand=1),
            ),
            rf"= {lead}({sympy.latex(sq)})(x {_signed(-s)})",
            MemoLine(rf"= {sympy.latex(h_of(a, r, s))}", hand=1),
            rf"p = {p['p']},\quad q = {p['q']},\quad r = {p['r']}",
        ],
    )


def _dr_ob(p: dict) -> PartText:
    return PartText(
        r"Write down the length of $OB$.",
        [rf"B(0;\ {p['r']})", MemoLine(rf"OB = {p['ob']}", engine=1)],
    )


def _dr_inflection(p: dict) -> PartText:
    hp, hpp = p["h1"], p["h2"]
    xi, yi = p["inflection_x"], p["inflection_y"]
    return PartText(
        r"Determine the coordinates of the point of inflection of $h$.",
        [
            MemoLine(rf"h'(x) = {sympy.latex(hp)}", hand=1),
            MemoLine(rf"h''(x) = {sympy.latex(hpp)}", hand=1),
            MemoLine(rf"{sympy.latex(hpp)} = 0 \;\Rightarrow\; x = {xi}", engine=1),
            MemoLine(rf"h({xi}) = {yi}", engine=1),
            rf"({xi};\ {yi})",
        ],
    )


def _dr_tangent(p: dict) -> PartText:
    hp = p["h1"]
    m, xt, yt = p["m"], p["tangent_x"], p["tangent_y"]
    (xo,) = (r for r in p["roots"] if r != xt)
    monic = sympy.expand((hp - m) / (3 * p["a"]))
    lo, hi = sorted((xt, xo))
    return PartText(
        rf"A tangent to $h$ at a point {_math_letters(p['side'])} makes an angle "
        rf"$\theta$ with the positive $x$-axis, where $\tan\theta = {m}$. "
        "Determine the equation of this tangent.",
        [
            MemoLine(rf"m = \tan\theta = {m}", hand=1),
            MemoLine(rf"{sympy.latex(hp)} = {m}", hand=1),
            rf"{sympy.latex(monic)} = 0",
            rf"(x {_signed(-lo)})(x {_signed(-hi)}) = 0",
            MemoLine(rf"x = {lo} \text{{ or }} x = {hi}", hand=1),
            MemoLine(rf"x = {xt}\ \ (x = {xo} \text{{ is not {p['side']}}})", engine=1),
            rf"h({xt}) = {yt}",
            MemoLine(rf"y = {_line_tex(m, yt - m * xt)}", engine=1),
        ],
    )


def _math_letters(words: str) -> str:
    """'between B and C' → 'between $B$ and $C$' for the instruction."""
    return words.replace("B", "$B$").replace("C", "$C$")


def _line_tex(m: int, c: int) -> str:
    """y = mx + c as a memo writes it, x first: '-9x + 13', 'x - 2', '-3x'."""
    head = {1: "x", -1: "-x"}.get(m, f"{m}x")
    return head if c == 0 else f"{head} {_signed(c)}"


DOUBLE_ROOT_PARTS = (
    PartSpec("coefficients", _dr_coefficients, default_marks=3),
    PartSpec("ob", _dr_ob, default_marks=1),
    PartSpec("inflection", _dr_inflection, default_marks=4),
    PartSpec("tangent", _dr_tangent, default_marks=5),
    PartSpec(
        "coefficients_show", _dr_coefficients_show, default_marks=3, paper_only=True
    ),
)


# ── calculus: a cubic model on an interval (compound) ───────────────────────────

_T = sympy.Symbol("t")


def _lead_tex(a: int) -> str:
    return {1: "", -1: "-"}.get(a, str(a))


@registers(cubic_level_model)
def template_cubic_level_model(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 calculus-in-context cubic: the value
    at the start, the turning point inside the interval, and where it changes
    fastest (see ``content/problems/cubic_level_model.py``)."""
    p = params
    a, q, c = p["a"], p["q"], p["c"]
    return ProblemCard(
        instruction=(
            "The volume of water, in kilolitres, in a dam $t$ days after "
            "measuring starts is given by:"
        ),
        # the domain on its own line: one line overran an A5 print column
        display_math=(
            rf"\begin{{gathered}}V(t) = {_lead_tex(a)}t^2(t - {q}) + {c},\\ "
            rf"0 {conv.le} t {conv.le} {q}\end{{gathered}}"
        ),
        worked_steps=[],
        # the parts read the model's results, laid over the params
        subparts=compose_parts(
            LEVEL_PARTS, cubic_level_model, {**p, **level_model(p).results()}, detail
        ),
    )


def _lv_start(p: dict) -> PartText:
    a, q, c = p["a"], p["q"], p["c"]
    return PartText(
        "How much water is in the dam when measuring starts?",
        [
            MemoLine(rf"V(0) = {_lead_tex(a)}(0)^2(0 - {q}) + {c}", hand=1),
            MemoLine(rf"V(0) = {p['start']} \ \text{{kilolitres}}", engine=1),
        ],
    )


def _lv_extreme(p: dict) -> PartText:
    a, q, c = p["a"], p["q"], p["c"]
    v = sympy.expand(v_of(a, q, c))
    te, ve = p["t_extreme"], p["v_extreme"]
    rel = "<" if a > 0 else ">"
    return PartText(
        f"After how many days is the volume of water in the dam the "
        f"{p['extreme_word']}?",
        [
            rf"V(t) = {sympy.latex(v)}",
            # V' graded, set to 0 by hand
            MemoLine.of(
                Ticked(rf"V'(t) = {sympy.latex(p['derivative'])}", engine=1),
                Ticked(" = 0", hand=1),
            ),
            rf"{sympy.latex(sympy.factor(p['derivative']))} = 0",
            rf"t = 0 \ \text{{(the start) or }} t = {te}",
            rf"V({te}) = {ve} {rel} V(0) = V({q}) = {c}",
            MemoLine(rf"t = {te} \ \text{{days}}", engine=1),
        ],
    )


def _lv_fastest(p: dict) -> PartText:
    tf = p["t_fastest"]
    shape = "minimum" if p["a"] > 0 else "maximum"
    return PartText(
        f"After how many days is the volume of water {p['fastest_word']} at the "
        "greatest rate?",
        [
            rf"V'(t) = {sympy.latex(p['derivative'])}",
            MemoLine(rf"V''(t) = {sympy.latex(p['second_derivative'])} = 0", engine=1),
            MemoLine(
                rf"t = {tf} \ \text{{days}} \quad (V' \text{{ has its {shape} there}})",
                engine=1,
            ),
        ],
    )


LEVEL_PARTS = (
    PartSpec("start", _lv_start, default_marks=2),
    PartSpec("extreme", _lv_extreme, default_marks=3),
    PartSpec("fastest", _lv_fastest, default_marks=2),
)


@registers(cubic_inflection_tangent)
def template_cubic_inflection_tangent(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P1 Q8: a cubic with a turning point
    on the x-axis, printed expanded and factorised (see
    ``content/problems/cubic_inflection_tangent.py``)."""
    p = params
    a, r, s = p["a"], p["r"], p["s"]
    lead = _lead_tex(a)
    return ProblemCard(
        instruction="Given:",
        display_math=(
            rf"f(x) = {sympy.latex(p['f_expanded'])} = "
            rf"{lead}(x {_signed(-r)})^2(x {_signed(-s)})"
        ),
        worked_steps=[],
        # the parts read the model's results, laid over the params
        subparts=compose_parts(
            bind_conv(CUBIC_INFLECTION_TANGENT_PARTS, conv),
            cubic_inflection_tangent,
            {**p, **inflection_tangent_model(p).results()},
            detail,
        ),
    )


def _it_turning_points(p: dict) -> PartText:
    t1, t2, y1, y2 = p["t1"], p["t2"], p["y1"], p["y2"]
    monic = sympy.expand(p["f1"] / (3 * p["a"]))
    return PartText(
        r"Determine the coordinates of the turning points of $f$.",
        [
            MemoLine(rf"f'(x) = {sympy.latex(p['f1'])} = 0", hand=1),
            rf"{sympy.latex(monic)} = 0",
            rf"{_it_factors(t1, t2)} = 0",
            MemoLine(rf"x = {t1} \text{{ or }} x = {t2}", engine=1),
            rf"f({t1}) = {y1},\quad f({t2}) = {y2}",
            _tick_or(
                [rf"({t1};\ {y1})", rf"({t2};\ {y2})"], r" \text{ and } ", engine=1
            ),
        ],
    )


def _it_factors(t1: int, t2: int) -> str:
    """(x − t1)(x − t2), with a root at 0 written as the factor x, first:
    x(x − 2), not (x + 0)(x − 2)."""
    if 0 in (t1, t2):
        other = t2 if t1 == 0 else t1
        return rf"x(x {_signed(-other)})"
    return rf"(x {_signed(-t1)})(x {_signed(-t2)})"


def _it_landmarks(p: dict) -> tuple[int, int, int]:
    """The turning point off the axis, (r + 2s)/3 and f there, and f(0)."""
    f = p["f_expanded"]
    t = (p["r"] + 2 * p["s"]) // 3
    return t, int(f.subs(_X, t)), int(f.subs(_X, 0))


def _it_sketch_scene(p: dict) -> CartesianScene:
    """f with its intercepts and turning points, each labelled with its coordinates
    on a side of the curve it leaves clear."""
    r, s = p["r"], p["s"]
    t2, y2, y0 = _it_landmarks(p)
    fn = sympy.lambdify(_X, p["f_expanded"])
    xs = (0, r, s, t2)
    x_lo, x_hi = min(xs) - 1.5, max(xs) + 1.5
    ys = [0.0, float(y2), float(y0)]
    pad = max(2.0, 0.15 * (max(ys) - min(ys)))
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    span = y_hi - y_lo

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 200

    curve = tuple(
        (_xs(i), min(max(float(fn(_xs(i))), y_lo - span), y_hi + span))
        for i in range(201)
    )
    up, down = 0.07 * span, -0.11 * span  # a label's baseline above / below a point
    away = down if y2 > 0 else up  # the side of the axis the hump does not reach
    beyond = "start" if s > t2 else "end"  # past s, on the hump's side, is clear
    items = [
        Polyline(points=curve),
        ScenePoint(float(r), 0.0),
        Label(float(r), away, f"({r}; 0)"),
        ScenePoint(float(s), 0.0),
        Label(float(s) + (0.2 if s > t2 else -0.2), -away, f"({s}; 0)", anchor=beyond),
        ScenePoint(float(t2), float(y2)),
    ]
    if t2 == 0:  # the other turning point is the y-intercept
        items.append(Label(0.15, float(y2) - away, f"(0; {y2})", anchor="start"))
    else:
        items.append(Label(float(t2), float(y2) - away, f"({t2}; {y2})"))
        # right of the y-axis, on the side the curve heads away from
        rising = float(p["f1"].subs(_X, 0)) > 0
        items += [
            ScenePoint(0.0, float(y0)),
            Label(
                0.15, float(y0) + (down if rising else up), f"(0; {y0})", anchor="start"
            ),
        ]
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo - 0.1 * span,
        y_max=y_hi + 0.1 * span,
        items=tuple(items),
    )


def _it_sketch(p: dict) -> PartText:
    r, s = p["r"], p["s"]
    t2, y2, y0 = _it_landmarks(p)
    lead = _lead_tex(p["a"])
    ends = "rises" if p["a"] > 0 else "falls"
    tp = rf"\text{{turning points: }} ({r};\ 0) \text{{ and }} ({t2};\ {y2})"
    if t2 == 0:
        tp += r"\text{, the second also the } y\text{-intercept}"
    return PartText(
        r"Sketch the graph of $f$, showing the coordinates of its turning points "
        "and of its intercepts with the axes.",
        [
            rf"f(x) = 0:\ {lead}(x {_signed(-r)})^2(x {_signed(-s)}) = 0",
            MemoLine(
                rf"x = {r}\ (\text{{double — touches}})\ \text{{or}}\ x = {s}", hand=1
            ),
            MemoLine(rf"f(0) = {y0}", hand=1),
            MemoLine(tp, hand=1),
            MemoLine(
                rf"a {'>' if p['a'] > 0 else '<'} 0:\ f \text{{ {ends} to the right}}",
                hand=1,
            ),
        ],
        memo_svg=render_scene(_it_sketch_scene(p)),
    )


def _it_k_three_roots(p: dict) -> PartText:
    lo, hi = sorted((p["y1"], p["y2"]))
    return PartText(
        r"Determine the values of $k$ for which $f(x) = k$ has three distinct real "
        "roots.",
        [
            r"\text{three meets when the line } y = k \text{ lies strictly between "
            r"the turning points' } y\text{-values}",
            MemoLine(rf"{lo} < k < {hi}", engine=2),
        ],
    )


def _it_tangent(p: dict) -> PartText:
    xi, yi, m = p["inflection_x"], p["inflection_y"], p["m"]
    f2 = p["f2"]
    return PartText(
        r"Determine the equation of the tangent to $f$ at its point of inflection.",
        [
            # f'' by hand, the x it gives graded
            MemoLine.of(
                Ticked(rf"f''(x) = {sympy.latex(f2)} = 0", hand=1),
                Ticked(rf" \;\Rightarrow\; x = {xi}", engine=1),
            ),
            MemoLine(rf"f({xi}) = {yi}:\quad ({xi};\ {yi})", engine=1),
            MemoLine(rf"m = f'({xi}) = {m}", engine=1),
            MemoLine(
                rf"{yi} = {m}({xi}) + c \;\Rightarrow\; c = {yi - m * xi}", hand=1
            ),
            MemoLine(rf"y = {_line_tex(m, yi - m * xi)}", engine=1),
        ],
    )


def _it_inclination(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Calculate the size of the angle $\theta$ that this tangent makes with the "
        r"positive $x$-axis.",
        # tan θ = m by hand, θ graded
        [
            MemoLine(line, engine=i, hand=1 - i)
            for i, line in enumerate(inclination_memo(p["m"], conv=conv))
        ],
    )


CUBIC_INFLECTION_TANGENT_PARTS = (
    PartSpec("turning_points", _it_turning_points, default_marks=4),
    PartSpec("sketch", _it_sketch, default_marks=4),
    PartSpec("k_three_roots", _it_k_three_roots, default_marks=2),
    PartSpec("tangent", _it_tangent, default_marks=6),
    PartSpec("inclination", _it_inclination, default_marks=2),
)


@dataclass(frozen=True)
class _PositiveRootsValues:
    """The drawn-cubic stem's values (the attributes ``_cubic_graph_scene`` reads)
    and its answers, from the problem model."""

    a: int
    t1: int
    t2: int
    y1: int
    y2: int
    d: int
    f: sympy.Expr
    p: int  # the point of inflection's x
    decreasing_set: sympy.Set
    concave_up_set: sympy.Set
    k_set: sympy.Set


def _positive_roots_values(params: dict) -> _PositiveRootsValues:
    res = positive_roots_model(params).results()
    return _PositiveRootsValues(
        **{k: params[k] for k in "a t1 t2 y1 y2 d".split()},
        f=params["f_expanded"],
        p=res["inflection_x"],
        decreasing_set=res["decreasing_set"],
        concave_up_set=res["concave_up_set"],
        k_set=res["k_set"],
    )


def _positive_roots_scene(v: _PositiveRootsValues) -> CartesianScene:
    """``cubic_graph_analysis``'s scene with the y-intercept labelled too: left of
    the axis, above it when f rises into it (the curve is below there), below it
    when f falls into it."""
    scene = _cubic_graph_scene(v)
    span = scene.y_max - scene.y_min
    dy = 0.04 * span if v.a > 0 else -0.08 * span
    return dataclasses.replace(
        scene,
        items=(
            *scene.items,
            ScenePoint(0.0, float(v.d)),
            Label(-0.15, float(v.d) + dy, f"(0; {v.d})", anchor="end"),
        ),
    )


@registers(cubic_graph_positive_roots)
def template_cubic_graph_positive_roots(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a cubic read off its graph with both
    turning points right of the y-axis (see
    ``content/problems/cubic_graph_positive_roots.py``)."""
    v = _positive_roots_values(params)
    return ProblemCard(
        instruction=(
            r"The graph of a cubic function $f$ is drawn below. Its turning points "
            rf"are $({v.t1};\ {v.y1})$ and $({v.t2};\ {v.y2})$, and it cuts the "
            rf"$y$-axis at $(0;\ {v.d})$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_positive_roots_scene(v)),
        subparts=compose_parts(
            bind_conv(CUBIC_GRAPH_POSITIVE_ROOTS_PARTS, conv),
            cubic_graph_positive_roots,
            v,
            detail,
        ),
    )


def _pr_decreasing(v: _PositiveRootsValues, *, conv: Conventions) -> PartText:
    where = "between" if v.a > 0 else "outside"
    return PartText(
        r"For which values of $x$ is $f$ decreasing?",
        [
            rf"{_shape(v)}:\ f \text{{ decreases {where} the turning points}}",
            _decreasing_line(v.decreasing_set, conv),
        ],
    )


def _decreasing_line(s: sympy.Set, conv: Conventions) -> MemoLine:
    """Where f decreases, two marks: a tick per interval when it is two (outside the
    turning points), else both on the one interval."""
    if isinstance(s, sympy.Union):
        return _tick_or([conv.ineq(part) for part in s.args], engine=1)
    return MemoLine(conv.ineq(s), engine=2)


def _pr_concave_up(v: _PositiveRootsValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"For which values of $x$ is $f$ concave up?",
        [
            MemoLine(
                r"\text{point of inflection halfway between the turning points: }"
                rf" x = \dfrac{{{v.t1} + {v.t2}}}{{2}} = {v.p}",
                engine=1,
            ),
            MemoLine(
                r"\text{concave up on the side of the minimum: }"
                + conv.ineq(v.concave_up_set),
                engine=1,
            ),
        ],
    )


def _pr_k_positive_roots(v: _PositiveRootsValues, *, conv: Conventions) -> PartText:
    lo, hi = sorted((v.y1, v.y2))
    lines = [
        r"f(x) + k = 0 \iff f(x) = -k",
        rf"\text{{three meets with }} y = -k:\ {lo} < -k < {hi}",
    ]
    if v.a > 0:
        side, cut, level = "above", lo < v.d, v.d == lo
        bound, turn = rf"-k > {v.d}", "minimum"
    else:
        side, cut, level = "below", v.d < hi, v.d == hi
        bound, turn = rf"-k < {v.d}", "maximum"
    lines.append(
        rf"\text{{all at }} x > 0 \text{{: the line {side} }} (0;\ {v.d}):\ {bound}"
    )
    if cut:
        lines.append(r"\text{the } y\text{-intercept cuts the range short}")
    elif level:
        lines.append(rf"(0;\ {v.d}) \text{{ is level with the {turn}}}")
    lines.append(MemoLine(conv.ineq(v.k_set).replace("x", "k"), engine=2))
    return PartText(
        r"For which values of $k$ will $y = f(x) + k$ have three positive "
        r"$x$-intercepts?",
        lines,
    )


CUBIC_GRAPH_POSITIVE_ROOTS_PARTS = (
    PartSpec("decreasing", _pr_decreasing, default_marks=2),
    PartSpec("derivative_roots", _cg_derivative_roots, default_marks=2),
    PartSpec("concave_up", _pr_concave_up, default_marks=2),
    PartSpec("k_positive_roots", _pr_k_positive_roots, default_marks=2),
)


@registers(speed_distance)
def template_speed_distance(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for motion given by its speed: the greatest
    speed, and the distance to where it stops (see
    ``content/problems/speed_distance.py``)."""
    return ProblemCard(
        instruction=(
            r"A particle moves along a straight line, in one direction, from a point "
            r"$O$ until it stops. Its speed, in m/s, $t$ seconds after it leaves $O$ "
            r"is given by the function below, where $s(t)$ is its distance from $O$ "
            r"in metres."
        ),
        display_math=rf"s'(t) = {sympy.latex(params['speed'])}",
        worked_steps=[],
        # the parts read the model's results, laid over the params
        subparts=compose_parts(
            SPEED_DISTANCE_PARTS,
            speed_distance,
            {**params, **speed_model(params).results()},
            detail,
        ),
    )


def _sd_max_speed(p: dict) -> PartText:
    tm = p["t_max"]
    return PartText(
        "What is the greatest speed of the particle?",
        [
            MemoLine(rf"s''(t) = {sympy.latex(p['rate'])} = 0", hand=1),
            MemoLine(
                rf"t = {tm} \ \text{{s}} \quad "
                rf"(s' \text{{ is a parabola opening down}})",
                engine=1,
            ),
            MemoLine(rf"s'({tm}) = {p['max_speed']} \ \text{{m/s}}", engine=1),
        ],
    )


def _sd_distance(p: dict) -> PartText:
    speed, s, ts = p["speed"], p["distance_fn"], p["t_stop"]
    a, b, c = (cubic.coefficient(s, n) for n in (3, 2, 1))
    others = sorted(r for r in p["stops"] if r != ts)
    reject = "".join(rf"t = {r} \ \text{{(rejected) or }} " for r in others)
    return PartText(
        "How far from $O$ is the particle when it stops?",
        [
            rf"s'(t) = {sympy.latex(speed)} = 0",
            MemoLine(rf"{sympy.latex(sympy.factor(speed))} = 0", hand=1),
            MemoLine(rf"{reject}t = {ts} \ \text{{s}}", engine=1),
            r"s(t) = at^3 + bt^2 + ct \;\Rightarrow\; s'(t) = 3at^2 + 2bt + c",
            rf"3a = {sympy.latex(3 * a)},\quad 2b = {sympy.latex(2 * b)},\quad "
            rf"c = {sympy.latex(c)}",
            MemoLine(rf"a = {sympy.latex(a)},\quad b = {sympy.latex(b)}", hand=1),
            MemoLine(rf"s(t) = {sympy.latex(s)}", engine=1),
            MemoLine(rf"s({ts}) = {p['distance']} \ \text{{m}}", engine=1),
        ],
    )


SPEED_DISTANCE_PARTS = (
    PartSpec("max_speed", _sd_max_speed, default_marks=3),
    PartSpec("distance", _sd_distance, default_marks=5),
)


@registers(cubic_positive_gradient)
def template_cubic_positive_gradient(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """2023 Nov P1 7.3: where the tangent to a cubic has a positive (or negative)
    gradient. The memo sets f′ against 0, finds the critical values (x² = −C/A when
    f′ has no x term, else the formula) and reads the region off f′'s shape (see
    ``content/problems/cubic_positive_gradient.py``)."""
    p = params
    fp = p["derivative"]
    fp_tex = sympy.latex(fp, order="lex")
    big_a, big_b, big_c = (int(fp.coeff(_X, k)) for k in (2, 1, 0))
    rel = p["relation"]
    lo, hi = sorted(p["critical_values"], key=float)
    # f′ = 0 divided by its common factor, made to open upwards
    k = math.gcd(big_a, big_b, big_c) * (1 if big_a > 0 else -1)
    qa, qb, qc = big_a // k, big_b // k, big_c // k
    zero = rf"\text{{critical values: }} {fp_tex} = 0"
    finding = [zero]
    if k != 1:
        q_tex = sympy.latex(qa * _X**2 + qb * _X + qc, order="lex")
        finding.append(rf"{q_tex} = 0")
    if qb == 0:
        finding.append(rf"x^2 = {_root_tex(sympy.Rational(-qc, qa))}")
    elif qc == 0:
        finding.append(rf"x({sympy.latex(qa * _X + qb)}) = 0")
    else:
        disc = qb**2 - 4 * qa * qc
        finding.append(rf"x = \dfrac{{{-qb} \pm \sqrt{{{disc}}}}}{{{2 * qa}}}")
    opens = "downwards" if big_a < 0 else "upwards"
    region = "between" if (big_a < 0) == (rel == ">") else "outside"
    steps = [
        MemoLine(rf"f'(x) = {fp_tex} {rel} 0", engine=1),
        *finding,
        MemoLine(rf"x = {_root_tex(lo)} \text{{ or }} x = {_root_tex(hi)}", engine=1),
        rf"f' \text{{ opens {opens}, so }} f'(x) {rel} 0 \text{{ {region} them}}",
        MemoLine(rf"\therefore\; {_ineq_tex(p['solution_set'], conv)}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            "For which values of $x$ will the tangent to $f$ have a "
            f"{RELATIONS[rel]} gradient?"
        ),
        display_math=rf"f(x) = {sympy.latex(p['f'], order='lex')}",
        worked_steps=steps if detail == "full" else steps[-2:],
    )


def _root_tex(r) -> str:
    """An exact root as a memo writes it: a fraction or a surd over one denominator,
    rational part first: (1 − √73)/6, −2√3/3, 4/3."""
    num, den = sympy.fraction(sympy.together(r))
    if num.is_Rational:
        if den == 1:
            return sympy.latex(r)
        sign = "-" if r < 0 else ""
        return rf"{sign}\dfrac{{{abs(num)}}}{{{den}}}"
    rational, surd = num.as_independent(sympy.Pow, as_Add=True)
    if rational == 0:
        sign, top = ("-" if surd.could_extract_minus_sign() else ""), abs(surd)
        body = sympy.latex(top)
        return f"{sign}{body}" if den == 1 else rf"{sign}\dfrac{{{body}}}{{{den}}}"
    op = "-" if surd.could_extract_minus_sign() else "+"
    top = rf"{rational} {op} {sympy.latex(abs(surd))}"
    return top if den == 1 else rf"\dfrac{{{top}}}{{{den}}}"


def _ineq_tex(s: sympy.Set, conv: Conventions, var: str = "x") -> str:
    """``conv.ineq`` with each end written by ``_root_tex``, for surd or fraction
    ends."""
    if isinstance(s, sympy.Union):
        return r" \text{ or } ".join(_ineq_tex(part, conv, var) for part in s.args)
    lo, hi = s.inf, s.sup
    lop = "<" if s.left_open else conv.le
    hip = "<" if s.right_open else conv.le
    if lo == -sympy.oo:
        return rf"{var} {hip} {_root_tex(hi)}"
    if hi == sympy.oo:
        gt = ">" if s.left_open else conv.ge
        return rf"{var} {gt} {_root_tex(lo)}"
    return rf"{_root_tex(lo)} {lop} {var} {hip} {_root_tex(hi)}"


@registers(poster_margins)
def template_poster_margins(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P1 9: a printed rectangle ABCD of
    area P inside the page's margins, AD = x. The show-that for the page's area
    (hand-marked), then the x that minimises it (A′ and x engine-graded; see
    ``content/problems/poster_margins.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            "The diagram shows a page with a printed rectangle $ABCD$ on it. The "
            rf"area of $ABCD$ is ${p['area']}$ cm$^2$ and $AD = x$ cm. $ABCD$ is "
            rf"${p['a']}$ cm from the left and right edges of the page and "
            rf"${p['b']}$ cm from the top and bottom edges."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(POSTER_MARGINS_PARTS, conv), poster_margins, params, detail
        ),
        graph_svg=_poster_figure(p),
    )


def _pm_sides(p: dict) -> tuple[int, int]:
    """(the margin at AD's ends, the other margin)."""
    if p["direction"] == "across":
        return p["a"], p["b"]
    return p["b"], p["a"]


def _pm_area_tex(p: dict) -> str:
    """A(x) printed as the source prints it: the 1/x term, the x term, the
    constant."""
    (h, v), area = _pm_sides(p), p["area"]
    return rf"\dfrac{{{2 * h * area}}}{{x}} + {2 * v}x + {area + 4 * h * v}"


def _poster_margins_show(p: dict, *, conv: Conventions) -> PartText:
    h, v = _pm_sides(p)
    area, side = p["area"], "AB"
    return PartText(
        rf"Show that the total area of the page is $A(x) = {_pm_area_tex(p)}$.",
        [
            MemoLine(
                rf"x \cdot {side} = {area} \;\Rightarrow\; "
                rf"{side} = \dfrac{{{area}}}{{x}}",
                engine=1,
            ),
            MemoLine(
                rf"A(x) = (x + {2 * h})\left(\dfrac{{{area}}}{{x}} + {2 * v}\right)",
                hand=1,
            ),
            MemoLine(
                rf"= {area} + {2 * v}x + \dfrac{{{2 * h * area}}}{{x}} + {4 * h * v}",
                hand=1,
            ),
            rf"= {_pm_area_tex(p)}",
        ],
    )


def _pm_best(best: sympy.Expr, conv: Conventions) -> str:
    """The least-area x as the memo's last line: whole as it is; otherwise its
    root, cut at two places, then to one decimal place, as a length is measured."""
    if best.is_Integer:
        return rf"x = {best} \quad (x > 0)"
    exact = Decimal(str(sympy.N(best, 30)))
    cut = exact.quantize(Decimal("0.01"), ROUND_DOWN)
    one = exact.quantize(Decimal("0.1"), ROUND_HALF_UP)
    root = sympy.latex(best**2)
    return (
        rf"x = \sqrt{{{root}}} = {conv.num_tex(cut)}\ldots \approx {conv.num_tex(one)}"
        r" \quad (x > 0)"
    )


def _poster_margins_minimise(p: dict, *, conv: Conventions) -> PartText:
    h, v = _pm_sides(p)
    k = 2 * h * p["area"]
    best = p["best_x"]
    # asked to one place every time: leaving it off when x is whole would tell the
    # student so, and would move the paper's page count with the seed
    return PartText(
        "Determine the value of $x$ for which the total area of the page is a "
        "minimum, correct to one decimal place.",
        [
            MemoLine(
                rf"A(x) = {k}x^{{-1}} + {2 * v}x + {p['area'] + 4 * h * v}", hand=1
            ),
            MemoLine(rf"A'(x) = -{k}x^{{-2}} + {2 * v} = 0", engine=1),
            rf"{2 * v}x^2 = {k} \;\Rightarrow\; x^2 = {sympy.latex(best**2)}",
            MemoLine(_pm_best(best, conv), engine=1),
        ],
    )


def _poster_figure(p: dict) -> str:
    """The page and ABCD, not to scale: AD across the top (the source) or down
    the left, with the margins' sizes in them."""
    W, H, M = 200.0, 250.0, 46.0  # page, and the margins as drawn
    x0, x1, y0, y1 = M, W - M, M, H - M
    if p["direction"] == "across":
        corners = {"A": (x0, y1), "D": (x1, y1), "C": (x1, y0), "B": (x0, y0)}
        x_at = ((x0 + x1) / 2, y1 - 14)
    else:
        corners = {"A": (x0, y1), "D": (x0, y0), "C": (x1, y0), "B": (x1, y1)}
        x_at = (x0 + 14, (y1 + y0) / 2)
    # each letter just inside its corner, towards the rectangle's centre
    pts = [
        Point(n, xx, yy, dot=False, label_dir=(W / 2 - xx, H / 2 - yy))
        for n, (xx, yy) in corners.items()
    ]
    page = {"P1": (0, 0), "P2": (W, 0), "P3": (W, H), "P4": (0, H)}
    pts += [Point(n, xx, yy, dot=False, label="") for n, (xx, yy) in page.items()]
    mid_y, mid_x = H / 2, W / 2
    ends = {
        "L0": (0, mid_y), "L1": (x0, mid_y), "R0": (W, mid_y), "R1": (x1, mid_y),
        "T0": (mid_x, H), "T1": (mid_x, y1), "B0": (mid_x, 0), "B1": (mid_x, y0),
    }  # fmt: skip
    pts += [Point(n, xx, yy, dot=False, label="") for n, (xx, yy) in ends.items()]
    a, bb = f"{p['a']} cm", f"{p['b']} cm"
    labels = {
        "la": (M / 2, mid_y + 10, a), "ra": (W - M / 2, mid_y + 10, a),
        "tb": (mid_x + 26, H - M / 2, bb), "bb": (mid_x + 26, M / 2, bb),
        "lx": (*x_at, "x"),
    }  # fmt: skip
    pts += [
        Point(n, xx, yy, dot=False, label=text, label_dir=(0.0, 0.0))
        for n, (xx, yy, text) in labels.items()
    ]
    order = list(corners)
    segs = [Segment(order[i], order[(i + 1) % 4]) for i in range(4)]
    segs += [Segment(f"P{i}", f"P{i % 4 + 1}") for i in range(1, 5)]
    segs += [Segment(f"{e}0", f"{e}1", dashed=True) for e in "LRTB"]
    fig = GeometryFigure(points=pts, segments=segs, width=300, height=340, pad=24)
    return render_figure(fig)


POSTER_MARGINS_PARTS = (
    PartSpec("show", _poster_margins_show, default_marks=3),
    PartSpec("minimise", _poster_margins_minimise, default_marks=3),
)


@registers(parabola_inverse)
def template_parabola_inverse(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for f(x) = ax² (2024 Nov P1 8.3): f′ from first
    principles, the domain restricted, and f⁻¹ on one branch (see
    ``content/problems/parabola_inverse.py``)."""
    return ProblemCard(
        instruction="Given:",
        display_math=rf"f(x) = {_pi_poly([(params['a'], 'x^2')])}",
        worked_steps=[],
        subparts=compose_parts(
            PARABOLA_INVERSE_PARTS, parabola_inverse, params, detail
        ),
    )


def _pi_poly(terms) -> str:
    """Terms (coefficient, monomial) in the order given, as LaTeX: −6x² − 12xh."""
    out = []
    for c, mono in terms:
        if c == 0:
            continue
        mag = "" if abs(c) == 1 and mono else str(abs(c))
        sign = "-" if c < 0 else "+"
        out.append(
            f"{sign} {mag}{mono}" if out else f"{'-' if c < 0 else ''}{mag}{mono}"
        )
    return " ".join(out) if out else "0"


def _pi_over(a: int) -> str:
    """x/a as the memo writes it: -\\dfrac{x}{6}, \\dfrac{x}{3}, -x, x."""
    inner = "x" if abs(a) == 1 else rf"\dfrac{{x}}{{{abs(a)}}}"
    return f"{'-' if a < 0 else ''}{inner}"


def _parabola_inverse_first_principles(p: dict) -> PartText:
    a = p["a"]
    lim = r"\lim_{h \to 0}"
    fxh = _pi_poly([(a, "x^2"), (2 * a, "xh"), (a, "h^2")])
    num = _pi_poly([(2 * a, "xh"), (a, "h^2")])
    quo = _pi_poly([(2 * a, "x"), (a, "h")])
    mag = "" if abs(a) == 1 else abs(a)
    minus_f = f"{'-' if a > 0 else '+'} {mag}x^2"
    lead = {1: "", -1: "-"}.get(a, a)
    return PartText(
        "Determine $f'(x)$ from first principles.",
        [
            rf"f'(x) = {lim} \dfrac{{f(x+h) - f(x)}}{{h}}",
            rf"f(x+h) = {lead}(x + h)^2 = {fxh}",
            rf"f'(x) = {lim} \dfrac{{{fxh} {minus_f}}}{{h}}",
            MemoLine.of(  # expanded and simplified, then the common factor
                Ticked(rf"= {lim} \dfrac{{{num}}}{{h}}", engine=2),
                Ticked(rf" = {lim} \dfrac{{h({quo})}}{{h}}", engine=1),
            ),
            MemoLine.of(  # the limit written, then its value
                Ticked(rf"= {lim} \left({quo}\right)", engine=1),
                Ticked(rf" = {_pi_poly([(2 * a, 'x')])}", engine=1),
            ),
        ],
    )


def _parabola_inverse_restrict(p: dict) -> PartText:
    return PartText(
        r"How can the domain of $f$ be restricted so that $f^{-1}$ is a function?",
        [
            MemoLine(
                r"x \geq 0 \quad \text{or} \quad x \leq 0 "
                r"\quad \text{(one side of the turning point at } x = 0\text{)}",
                hand=1,
            ),
        ],
    )


def _parabola_inverse_inverse(p: dict) -> PartText:
    a, le = p["a"], p["branch"] == "le"
    rel = r"\leq" if le else r"\geq"
    root = rf"\sqrt{{{_pi_over(a)}}}"
    domain = r"x \leq 0" if a < 0 else r"x \geq 0"
    which = "negative" if le else "positive"
    return PartText(
        rf"Find $f^{{-1}}$ on the branch where $f^{{-1}}(x) {rel} 0$, as "
        r"$y = \ldots$",
        [
            MemoLine(
                rf"x = {_pi_poly([(a, 'y^2')])} \quad "
                r"\text{(swap } x \text{ and } y)",
                hand=1,
            ),
            rf"y^2 = {_pi_over(a)}",
            MemoLine(rf"y = \pm{root}", hand=1),
            MemoLine(
                rf"y = {'-' if le else ''}{root}, \quad {domain} "
                rf"\quad \text{{(the {which} root)}}",
                engine=1,
            ),
        ],
    )


PARABOLA_INVERSE_PARTS = (
    PartSpec("first_principles", _parabola_inverse_first_principles, default_marks=5),
    PartSpec("restrict", _parabola_inverse_restrict, default_marks=1),
    PartSpec("inverse", _parabola_inverse_inverse, default_marks=3),
)


@registers(derivative_first_principles_linear)
def template_derivative_first_principles_linear(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The definition written out, the line substituted into it, the numerator
    simplified to bh, then the limit of a constant (2025 November P1 8.1)."""
    b, c = params["b"], params["c"]
    lead = {1: "", -1: "-"}.get(b, str(b))
    const = "" if c == 0 else (f" + {c}" if c > 0 else f" - {-c}")
    fx = params["function_latex"].removeprefix("f(x) = ")
    fxh = rf"{lead}(x + h){const}"
    bh = f"{lead}h"
    lim = r"\lim_{h \to 0}"
    full = [
        rf"f'(x) = {lim} \dfrac{{f(x+h) - f(x)}}{{h}}",
        MemoLine(rf"f(x+h) = {fxh}", hand=1),
        MemoLine(rf"f'(x) = {lim} \dfrac{{{fxh} - ({fx})}}{{h}}", hand=1),
        MemoLine(rf"= {lim} \dfrac{{{bh}}}{{h}}", engine=1),
        MemoLine(rf"= {lim} ({b}) = {b}", engine=1),
    ]
    return ProblemCard(
        instruction=r"Determine $f'(x)$ from first principles.",
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[2:],
    )


@registers(derivative_split_quotient)
def template_derivative_split_quotient(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Split over the denominator into powers of x, then the power rule term by
    term (2025 November P1 8.2.2)."""
    m = params["m"]
    split = [(params["a"], params["p"] - m), (params["b"], params["q"] - m)]
    rule = " + ".join(
        "0" if e == 0 else rf"{_par(c)}({e})x^{{{e - 1}}}" for c, e in split
    )
    full = [
        _tick_terms("y = ", params["split_latex"].removeprefix("y = "), 2, hand=2),
        rf"\dfrac{{dy}}{{dx}} = {rule}",  # the power rule, a term at a time
        _tick_terms("= ", params["derivative_latex"], 2, engine=2),  # a mark a term
    ]
    return ProblemCard(
        instruction=r"Determine $\dfrac{dy}{dx}$.",
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[-1:],
    )


def _cy_volume(s: int) -> str:
    return rf"\dfrac{{{s}x^{{2}}}}{{4\pi}} - \dfrac{{x^{{3}}}}{{4\pi}}"


@registers(cylinder_rolled_sheet)
def template_cylinder_rolled_sheet(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a sheet rolled into a cylinder: its volume
    shown, then the x that maximises it (see
    ``content/problems/cylinder_rolled_sheet.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"A rectangular metal sheet measures $x$ by $h$ units, with $x > h$, and "
            f"has a perimeter of {p['perimeter']} units. The two sides of length "
            "$h$ are joined, rolling the sheet into a cylinder of height $h$ units "
            "that is open at the top and the bottom."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CYLINDER_ROLLED_SHEET_PARTS, conv),
            cylinder_rolled_sheet,
            p,
            detail,
        ),
    )


def _cy_volume_part(p: dict, *, conv: Conventions) -> PartText:
    s = p["s"]
    return PartText(
        f"Show that the volume of the cylinder is $V = {_cy_volume(s)}$.",
        [
            MemoLine(rf"2x + 2h = {p['perimeter']}, \text{{ so }} h = {s} - x", hand=1),
            MemoLine(r"2\pi r = x, \text{ so } r = \dfrac{x}{2\pi}", hand=1),
            rf"V = \pi r^{{2}} h = \pi\left(\dfrac{{x}}{{2\pi}}\right)^{{2}}"
            rf"({s} - x)",
            # the substitution's mark, where the memo ticks it
            MemoLine(
                rf"V = \dfrac{{\pi x^{{2}}}}{{4\pi^{{2}}}}({s} - x) = {_cy_volume(s)}",
                hand=1,
            ),
        ],
    )


def _cy_max_part(p: dict, *, conv: Conventions) -> PartText:
    s, xm = p["s"], p["x_max"]
    over = r"{4\pi}"
    answer = sympy.latex(xm).replace(r"\frac", r"\dfrac")
    if xm.q != 1:
        answer += rf" = {conv.num_tex(f'{float(xm):.2f}')}"
    return PartText(
        "Calculate the value of $x$ that gives the cylinder its greatest volume.",
        [
            MemoLine(
                rf"V'(x) = \dfrac{{{2 * s}x}}{over} - \dfrac{{3x^{{2}}}}{over}",
                engine=1,
            ),
            MemoLine(rf"V'(x) = 0: \quad {2 * s}x - 3x^{{2}} = 0", hand=1),
            rf"x({2 * s} - 3x) = 0",
            MemoLine(rf"x \neq 0, \text{{ so }} x = {answer}", engine=1),
        ],
    )


CYLINDER_ROLLED_SHEET_PARTS = (
    PartSpec("volume", _cy_volume_part, default_marks=3),
    PartSpec("max", _cy_max_part, default_marks=3),
)


# ── a cubic from its roots: f·f″ < 0 and a line of given gradient (compound) ─


def _cp_f(p: dict) -> sympy.Expr:
    return (_X - p["r1"]) * (_X - p["r2"]) * (_X - p["r3"])


def _cp_f_tex(p: dict) -> str:
    return rf"f(x) = {sympy.latex(sympy.expand(_cp_f(p)))}"


def _cp_ineq(s: sympy.Set) -> str:
    """``_ineq`` with the bounds as LaTeX fractions, as the memo writes them."""
    if isinstance(s, sympy.Union):
        return r" \text{ or } ".join(_cp_ineq(part) for part in s.args)
    lo, hi = sympy.latex(s.inf), sympy.latex(s.sup)
    if s.inf == -sympy.oo:
        return rf"x < {hi}"
    if s.sup == sympy.oo:
        return rf"x > {lo}"
    return rf"{lo} < x < {hi}"


def _cp_scene(p: dict) -> CartesianScene:
    """f with A, B, C on the x-axis and its turning points D and E, labelled
    without coordinates."""
    f = sympy.lambdify(_X, _cp_f(p))
    x_lo, x_hi = p["r1"] - 1.0, p["r3"] + 1.0
    y_top, y_bot = float(f(float(p["d_x"]))), float(f(float(p["e_x"])))
    pad = 0.15 * (y_top - y_bot)
    y_lo, y_hi = y_bot - pad, y_top + pad

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 240

    curve = tuple(
        (_xs(i), float(f(_xs(i))))
        for i in range(241)
        if y_lo - pad <= f(_xs(i)) <= y_hi + pad
    )
    return CartesianScene(
        x_min=x_lo - 0.5,
        x_max=x_hi + 0.25 * (x_hi - x_lo),
        y_min=y_lo,
        y_max=y_hi,
        items=(
            Polyline(points=curve),
            ScenePoint(float(p["r1"]), 0.0, label="A"),
            ScenePoint(float(p["r2"]), 0.0, label="B"),
            ScenePoint(float(p["r3"]), 0.0, label="C"),
            ScenePoint(float(p["d_x"]), y_top, label="D"),
            ScenePoint(float(p["e_x"]), y_bot, label="E"),
        ),
    )


@registers(cubic_product_sign_line)
def template_cubic_product_sign_line(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 cubic drawn with its three
    x-intercepts and two turning points (see
    ``content/problems/cubic_product_sign_line.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            r"The graph of $f$ is drawn below. $A$, $B$ and $C$ are the "
            r"$x$-intercepts of $f$, and $D$ and $E$ are its turning points."
        ),
        display_math=_cp_f_tex(p),
        worked_steps=[],
        graph_svg=render_scene(_cp_scene(p)),
        subparts=compose_parts(
            CUBIC_PRODUCT_SIGN_LINE_PARTS, cubic_product_sign_line, p, detail
        ),
    )


def _cp_turning_point(p: dict) -> PartText:
    fp = sympy.diff(sympy.expand(_cp_f(p)), _X)
    return PartText(
        r"Determine the coordinates of $E$.",
        [
            # f' and f' = 0, a mark each, by hand
            MemoLine.of(
                Ticked(rf"f'(x) = {sympy.latex(fp)}", hand=1), Ticked(" = 0", hand=1)
            ),
            rf"{sympy.latex(sympy.factor(fp))} = 0",
            rf"x = {sympy.latex(p['d_x'])} \text{{ or }} x = {p['e_x']}",
            MemoLine(
                rf"E \text{{ is the minimum, to the right: }} x = {p['e_x']}", engine=1
            ),
            MemoLine(rf"f({p['e_x']}) = {p['e_y']}", engine=1),
            rf"E({p['e_x']};\ {p['e_y']})",
        ],
    )


def _cp_concave(p: dict) -> PartText:
    fpp = sympy.expand(sympy.diff(sympy.expand(_cp_f(p)), _X, 2))
    return PartText(
        r"Determine the values of $x$ for which $f$ is concave down.",
        [
            # f'' and f'' < 0, a mark each, by hand
            MemoLine.of(
                Ticked(rf"f''(x) = {sympy.latex(fpp)}", hand=1), Ticked(" < 0", hand=1)
            ),
            rf"6x < {-2 * p['b']}",
            MemoLine(rf"x < {sympy.latex(p['inflection'])}", engine=1),
        ],
    )


def _cp_product(p: dict) -> PartText:
    r1, r2, r3 = p["r1"], p["r2"], p["r3"]
    rest = sympy.expand((_X - r1) * (_X - r3))
    inflection = p["inflection"]
    return PartText(
        rf"$B({r2};\ 0)$. Determine the values of $x$ for which "
        r"$f(x) \cdot f''(x) < 0$.",
        [
            rf"f(x) = (x {_signed(-r2)})({sympy.latex(rest)})",
            rf"= (x {_signed(-r1)})(x {_signed(-r2)})(x {_signed(-r3)})",
            _tick_or([rf"A({r1};\ 0)", rf"C({r3};\ 0)"], r",\quad ", engine=1),
            rf"f(x) > 0:\ {r1} < x < {r2} \text{{ or }} x > {r3};\quad "
            rf"f(x) < 0:\ x < {r1} \text{{ or }} {r2} < x < {r3}",
            rf"f''(x) < 0:\ x < {sympy.latex(inflection)};\quad "
            rf"f''(x) > 0:\ x > {sympy.latex(inflection)}",
            _cp_product_line(p["product"]),
        ],
    )


def _cp_product_line(s: sympy.Set) -> MemoLine:
    """The f·f'' < 0 set, a tick per interval when it is two (else both on the line)."""
    head = r"\text{opposite signs: } {"
    if isinstance(s, sympy.Union) and len(s.args) == 2:
        a, b = (_cp_ineq(part) for part in s.args)
        return MemoLine.of(
            head, Ticked(a, engine=1), r" \text{ or } ", Ticked(b, engine=1), "}"
        )
    return MemoLine(head + _cp_ineq(s) + "}", engine=2)


def _cp_line(p: dict) -> PartText:
    m = p["m"]
    fp = sympy.diff(sympy.expand(_cp_f(p)), _X)
    lo, hi = p["contact_low"], p["contact_high"]
    f = _cp_f(p)
    rows = []
    for x0, t in ((lo, p["t_high"]), (hi, p["t_low"])):
        x_tex, y = sympy.latex(x0), sympy.expand(f.subs(_X, x0))
        rows.append(
            MemoLine(
                rf"x = {x_tex}:\ y = {sympy.latex(y)},\quad "
                rf"t = {sympy.latex(y)} - ({m})\left({x_tex}\right) = {sympy.latex(t)}",
                engine=1,
            )
        )
    return PartText(
        rf"For which values of $t$ will the line $y = {m}x + t$ intersect $f$ at "
        "three distinct points?",
        [
            MemoLine(
                rf"\text{{the tangents to }} f \text{{ with gradient }} {{{m}}}:\quad "
                rf"f'(x) = {m}",
                hand=1,
            ),
            rf"{sympy.latex(fp - m)} = 0",
            rf"{sympy.latex(sympy.factor(fp - m))} = 0",
            MemoLine(
                rf"x = {sympy.latex(lo)} \text{{ or }} x = {sympy.latex(hi)}", hand=1
            ),
            *rows,
            MemoLine(
                rf"{sympy.latex(p['t_low'])} < t < {sympy.latex(p['t_high'])}", engine=2
            ),
        ],
    )


CUBIC_PRODUCT_SIGN_LINE_PARTS = (
    PartSpec("turning_point", _cp_turning_point, default_marks=4),
    PartSpec("concave", _cp_concave, default_marks=3),
    PartSpec("product", _cp_product, default_marks=4),
    PartSpec("line", _cp_line, default_marks=6),
)


@registers(power_rule_unknowns)
def template_power_rule_unknowns(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, p, m, q = params["a"], params["p"], params["m"], params["q"]
    dp, dq = params["dp"], params["dq"]
    full = [
        r"\frac{d}{dx}\left(kx^{n}\right) = knx^{n-1}"
        r"\ \text{: match each term's coefficient}",
        MemoLine(rf"{a}p = {dp} \Rightarrow p = {p}", engine=1),
        MemoLine(rf"{m}q = {dq} \Rightarrow q = {q}", engine=1),
    ]
    return ProblemCard(
        instruction="Find the value of $p$ and the value of $q$.",
        display_math=(
            rf"y = {a}x^{{p}} + qx^{{{m}}}, \qquad "
            rf"\frac{{dy}}{{dx}} = {dp}x^{{p-1}} + {dq}{_x_power(m - 1)}"
        ),
        worked_steps=full if detail == "full" else full[1:],
    )


def _x_power(n: int) -> str:
    """x to a whole power n >= 1, as printed: x, x^{2}, ..."""
    return "x" if n == 1 else f"x^{{{n}}}"
