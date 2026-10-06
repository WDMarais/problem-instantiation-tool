"""
Calculus templates: first principles, differentiation rules, tangents, stationary
points, optimisation, motion and concavity, and the shared-stem cubic compound.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy

from content.examples.cubic_shared_analysis import cubic_shared_analysis
from worksheets.cards import ProblemCard
from worksheets.templates._compound import PartSpec, PartText, compose_parts
from worksheets.templates._format import (
    _numtex,
    _signed,
)


# ── calculus (ladder 8) ───────────────────────────────────────────────────────
def template_derivative_first_principles(
    params: dict, detail: str = "full"
) -> ProblemCard:
    a, b, c = params["a"], params["b"], params["c"]
    quo = sympy.latex(params["quotient"])
    der = params["derivative_latex"]
    _xh, _hh = sympy.symbols("x h")
    fxh = sympy.expand(a * (_xh + _hh) ** 2 + b * (_xh + _hh) + c)
    full = [
        r"f'(x) = \lim_{h \to 0} \dfrac{f(x+h) - f(x)}{h}",
        rf"f(x+h) = {sympy.latex(fxh)}",
        rf"\dfrac{{f(x+h) - f(x)}}{{h}} = {quo}",
        rf"f'(x) = \lim_{{h \to 0}}\left({quo}\right) = {der}",
    ]
    return ProblemCard(
        instruction=r"Determine $f'(x)$ from first principles.",
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


def template_derivative_rules(params: dict, detail: str = "full") -> ProblemCard:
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


def template_derivative_rules_rational_power(
    params: dict, detail: str = "full"
) -> ProblemCard:
    full = [
        params["rewrite_latex"],
        rf"f'(x) = {params['derivative_latex']}",
    ]
    return ProblemCard(
        instruction=(
            r"Differentiate $f$. Rewrite each quotient and root as a power of $x$ "
            r"first."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


def template_derivative_polynomial(params: dict, detail: str = "full") -> ProblemCard:
    der = params["derivative_latex"]
    full = [rf"f'(x) = {der}"]
    return ProblemCard(
        instruction=r"Determine $\dfrac{d}{dx}\left[\,f(x)\,\right]$.",
        display_math=rf"f(x) = {params['function_latex']}",
        worked_steps=full,
    )


def template_derivative_surd_product(params: dict, detail: str = "full") -> ProblemCard:
    full = [
        rf"g(x) = {params['expanded_latex']}",
        rf"g'(x) = {params['derivative_latex']}",
    ]
    return ProblemCard(
        instruction=(
            r"Determine $g'(x)$. Multiply out and write each term as a power of "
            r"$x$ first."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


def template_common_tangent_parabolas(
    params: dict, detail: str = "full"
) -> ProblemCard:
    x_t, m, y_t = params["x_t"], params["m"], params["y_t"]
    c0, a, b = params["c0"], params["a"], params["b"]
    # g is presented with a, b as literal UNKNOWNS (only the constant is given) —
    # the whole point of the ask is to solve for them, so never print the answers.
    g_unknown = rf"g(x) = ax^{{2}} + bx {_signed(c0) if c0 else ''}".rstrip()
    full = [
        rf"f'(x) = {params['f_prime_latex']}",
        rf"f'(x) = {m} \Rightarrow x = {x_t}",
        rf"\text{{touch point: }}\ y = f({x_t}) = {y_t}",
        rf"g'({x_t}) = 2a({x_t}) + b = {m}",
        rf"g({x_t}) = a({x_t})^2 + b({x_t}) {_signed(c0) if c0 else ''} = {y_t}",
        rf"a = {a},\quad b = {b}",
    ]
    return ProblemCard(
        instruction=(
            r"The line below is a common tangent to $f$ and $g$ (it touches both "
            r"at the same point). Calculate the values of $a$ and $b$."
        ),
        display_math=(rf"{params['line_latex']} \\ {params['f_latex']} \\ {g_unknown}"),
        worked_steps=full if detail == "full" else full[2:],
    )


def template_tangent_line(params: dict, detail: str = "full") -> ProblemCard:
    a, b, c, d = params["a"], params["b"], params["c"], params["d"]
    x0, y0, grad = params["x0"], params["y0"], params["gradient"]
    _xt = sympy.Symbol("x")
    fprime = sympy.latex(sympy.diff(a * _xt**3 + b * _xt**2 + c * _xt + d, _xt))
    k = y0 - grad * x0
    full = [
        rf"f'(x) = {fprime}",
        rf"m = f'({x0}) = {grad}",
        rf"y_0 = f({x0}) = {y0}",
        rf"c = {y0} - ({grad})({x0}) = {k}",
        params["tangent_latex"],
    ]
    return ProblemCard(
        instruction=(
            rf"Find the equation of the tangent to $f$ at ${params['point_latex']}$."
        ),
        display_math=params["function_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


def template_cubic_stationary_points(params: dict, detail: str = "full") -> ProblemCard:
    a, b, c, d = params["a"], params["b"], params["c"], params["d"]
    der = params["derivative_latex"]
    _xc = sympy.Symbol("x")
    fpp = sympy.latex(sympy.diff(a * _xc**3 + b * _xc**2 + c * _xc + d, _xc, 2))
    xs = sorted(params["stationary_x"])
    coords = sorted(params["tp_coords"])
    labels = dict(params["classification"])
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


def template_optimisation_solve(params: dict, detail: str = "full") -> ProblemCard:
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


def template_motion_calculus(params: dict, detail: str = "full") -> ProblemCard:
    t_max, vmax = params["t_max"], params["max_velocity"]
    full = [
        rf"v(t) = s'(t) = {params['velocity_latex']}",
        rf"a(t) = s''(t) = {params['acceleration_latex']}",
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


def template_concavity_inflection(params: dict, detail: str = "full") -> ProblemCard:
    xi, yi = params["inflection_x"], params["inflection_y"]
    fpp = params["second_derivative_latex"]
    a = params["a"]
    rel = ">" if a > 0 else "<"
    word = "concave up" if a > 0 else "concave down"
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


def template_cubic_shared_analysis(params: dict, detail: str = "full") -> ProblemCard:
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
        subparts=compose_parts(CUBIC_PARTS, cubic_shared_analysis, v, detail),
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
    return _CubicValues(
        p=params["p"],
        k=params["k"],
        q=params["q"],
        x2=params["x2"],
        y2=params["y2"],
        lo=params["lo"],
        hi=params["hi"],
        f_expanded=params["f_expanded"],
        f_prime=params["f_prime"],
        f_double=params["f_double"],
        f_double_q=params["f_double_q"],
        concavity_q=params["concavity_q"],
        y_intercept=params["y_intercept"],
        h=params["h"],
        d=params["d"],
        x_star=params["x_star"],
        d_max=params["d_max"],
    )


def _cubic_k(v: _CubicValues) -> PartText:
    b2 = int(v.f_expanded.coeff(_X, 2))  # x²-coefficient = −(p + 2k)
    return PartText(
        rf"Show that $k = {v.k}$.",
        [
            rf"x^2\text{{-coefficient}}:\ {v.p} + 2k = {-b2}",
            rf"\Rightarrow\ 2k = {-b2 - v.p}\ \Rightarrow\ k = {v.k}",
        ],
    )


def _cubic_turning_points(v: _CubicValues) -> PartText:
    k, x2, y2 = v.k, v.x2, v.y2
    # a root at 0 factors out as a bare x, written first: 3x(x - 2), not 3(x + 0)(x - 2)
    factors = "".join(
        "x" if r == 0 else rf"(x {_signed(-r)})" for r in sorted((k, x2), key=bool)
    )
    return PartText(
        "Calculate the coordinates of the turning points of $f$.",
        [
            rf"f'(x) = {sympy.latex(v.f_prime)} = 3{factors}",
            rf"f'(x) = 0\ \Rightarrow\ x = {k}\ \text{{or}}\ x = {x2}",
            rf"f({k}) = 0,\quad f({x2}) = {y2}",
            rf"\text{{turning points: }} ({k};\ 0)\ \text{{and}}\ ({x2};\ {y2})",
        ],
    )


def _cubic_concavity(v: _CubicValues) -> PartText:
    conc_words = v.concavity_q.replace("_", " ")
    conc_sign = "<" if v.f_double_q < 0 else ">"
    return PartText(
        rf"Describe the concavity of $f$ at $x = {v.q}$.",
        [
            rf"f''(x) = {sympy.latex(v.f_double)}",
            rf"f''({v.q}) = {v.f_double_q} {conc_sign} 0"
            rf"\ \Rightarrow\ \text{{{conc_words}}}",
        ],
    )


def _cubic_sketch(v: _CubicValues) -> PartText:
    return PartText(
        "Draw the graph of $f$. Label ALL turning points and intercepts with the axes.",
        [
            rf"x\text{{-intercepts: }} x = {v.p}\ (\text{{single}}),\ "
            rf"x = {v.k}\ (\text{{double — touches the axis}})",
            rf"y\text{{-intercept: }} f(0) = {v.y_intercept}",
            rf"\text{{turning points: }} ({v.k};\ 0),\ ({v.x2};\ {v.y2})",
        ],
    )


def _cubic_max_distance(v: _CubicValues) -> PartText:
    lo, hi = v.lo, v.hi
    xstar_tex = sympy.latex(v.x_star)
    return PartText(
        rf"Calculate the maximum vertical distance between $f$ and $h$ for "
        rf"${lo} < x < {hi}$, if $h(x) = -2f'(x)$.",
        [
            rf"h(x) = -2f'(x) = {sympy.latex(v.h)}",
            rf"d(x) = h(x) - f(x) = {sympy.latex(v.d)}",
            rf"d'(x) = {sympy.latex(sympy.diff(v.d, _X))} = 0\ \Rightarrow\ "
            rf"x = {xstar_tex}\in ({lo};\ {hi})",
            rf"d({xstar_tex}) = {sympy.latex(v.d_max)} \approx "
            rf"{_numtex(round(float(v.d_max), 2))}",
        ],
    )


CUBIC_PARTS = (
    PartSpec("k", _cubic_k, default_marks=2),
    PartSpec("turning_points", _cubic_turning_points, default_marks=4),
    PartSpec("concavity", _cubic_concavity, default_marks=2),
    PartSpec("sketch", _cubic_sketch, default_marks=4),
    PartSpec("max_distance", _cubic_max_distance, default_marks=6),
)
