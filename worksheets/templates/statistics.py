"""
Statistics templates: one-variable and grouped data, mean and standard deviation,
and the premium-increase and regression-line compounds.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal

import sympy

from content.problems.box_whisker_in_x import POSITIONS, as_expr, box_whisker_in_x
from content.problems.box_whisker_in_x import model as box_model
from content.problems.box_whisker_in_x import x as box_x
from content.problems.cumulative_skew_missing import cumulative_skew_missing
from content.problems.cumulative_skew_missing import (
    model as cumulative_skew_missing_model,
)
from content.problems.grouped_absent import grouped_absent
from content.problems.grouped_absent import model as absent_model
from content.problems.grouped_mean_estimate import (
    grouped_mean_estimate,
    mid_values,
)
from content.problems.grouped_mean_solve import grouped_mean_solve
from content.problems.grouped_mean_solve import model as mean_solve_model
from content.problems.grouped_ogive import grouped_ogive, monotone_cubic
from content.problems.grouped_ogive import model as ogive_model
from content.problems.mean_stddev import mean_stddev
from content.problems.mean_stddev import model as spread_model
from content.problems.ogive_reading import model as ogive_reading_model
from content.problems.ogive_reading import ogive_reading
from content.problems.premium_increase_analysis import model as premium_model
from content.problems.premium_increase_analysis import premium_increase_analysis
from content.problems.regression_depreciation import (
    model as regression_depreciation_model,
)
from content.problems.regression_depreciation import regression_depreciation
from content.problems.regression_line import model as line_model
from content.problems.regression_line import regression_line
from content.problems.regression_outlier import (
    fit,
    loo_residuals,
    regression_outlier,
)
from content.problems.regression_outlier import model as outlier_model
from content.problems.regression_spread import model as regression_spread_model
from content.problems.regression_spread import regression_spread
from content.problems.regression_target import model as regression_target_model
from content.problems.regression_target import regression_target
from content.problems.started_block_charge import started_block_charge
from content.problems.statistics_grouped import model as grouped_model
from content.problems.statistics_grouped import problem as stats_grouped
from content.problems.statistics_one_var import model as one_var_model
from content.problems.statistics_one_var import problem as stats_one_var
from content.steps import stats
from render.box_whisker import BoxLabel, box_whisker
from render.cartesian import CartesianScene, Point, Polyline, render_scene
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import _dec_exact, _half_up

# ── statistics (ladder 6) ───────────────────────────────────────────────────────


def _dataset_latex(data: list, per_row: int = 10) -> str:
    """A raw dataset as a left-aligned array, chunked so long lists wrap.

    A single-line ``$$13,\\ 17,\\ …$$`` is one unbreakable KaTeX box and runs off
    the page for n=25/30. Breaking every ``per_row`` values into array rows keeps
    it inside the margin while reading as one comma-separated list.
    """
    cells = [f"{x}," for x in data[:-1]] + [str(data[-1])]
    rows = [cells[i : i + per_row] for i in range(0, len(cells), per_row)]
    body = r" \\ ".join(r"\ ".join(row) for row in rows)
    return r"\begin{array}{l}" + body + r"\end{array}"


def _grouped_table_latex(
    intervals: list[tuple[int, int]], freqs: list, conv: Conventions
) -> str:
    """A two-column interval/frequency array with SA-convention '\\le x <' labels."""
    rows = r" \\ ".join(
        rf"{a} {conv.le} x < {b} & {f}" for (a, b), f in zip(intervals, freqs)
    )
    return r"\begin{array}{c|c}\text{interval} & f \\ \hline " + rows + r"\end{array}"


@registers(grouped_mean_solve)
def template_grouped_mean_solve(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    xbar = params["mean_given"]
    res = mean_solve_model(params).results()
    k = res["unknown_frequency"]
    m_j = res["m_unknown"]
    sum_kf, sum_kfm = res["sum_f"], res["sum_fx"]
    rhs = xbar * sum_kf - sum_kfm  # (m_j − x̄)·k = rhs
    coeff = m_j - xbar
    full = [
        r"\bar{x} = \frac{\sum f\cdot x}{\sum f}",
        rf"\sum_{{\text{{known}}}} f = {sum_kf}, \quad "
        rf"\sum_{{\text{{known}}}} f\cdot x = {sum_kfm}",
        rf"\frac{{{sum_kfm} + {m_j}k}}{{{sum_kf} + k}} = {xbar}",
        rf"{sum_kfm} + {m_j}k = {xbar}({sum_kf} + k)",
        rf"({m_j} - {xbar})k = {xbar}\cdot {sum_kf} - {sum_kfm} = {rhs}",
        rf"k = \frac{{{rhs}}}{{{coeff}}} = {k}",
    ]
    return ProblemCard(
        instruction=(
            r"The grouped frequency table has one unknown frequency $k$. The "
            rf"estimated mean of the data is ${xbar}$. Determine $k$."
        ),
        display_math=params["table_latex"],
        worked_steps=full if detail == "full" else full[-2:],
    )


@registers(mean_stddev)
def template_mean_stddev(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    data, n = params["data"], params["n"]
    res = spread_model(params).results()
    mean_dec = round(float(res["mean"]), 2)
    sigma = round(float(res["stddev"]), 2)
    within = res["within_1sd"]
    lo = round(mean_dec - sigma, 2)
    hi = round(mean_dec + sigma, 2)
    full = [
        rf"\bar{{x}} = \frac{{\sum x}}{{n}} = \frac{{{sum(data)}}}{{{n}}} = {mean_dec}",
        r"\sigma = \sqrt{\frac{\sum (x - \bar{x})^2}{n}} \approx " + f"{sigma}",
        rf"[\,\bar{{x}} - \sigma,\ \bar{{x}} + \sigma\,] = [{lo};\ {hi}]",
        rf"\text{{values in this interval}} = {within}",
    ]
    return ProblemCard(
        instruction=(
            r"For the data set below, calculate the mean $\bar{x}$, the "
            r"(population) standard deviation $\sigma$, and the number of data "
            r"values within one standard deviation of the mean."
        ),
        display_math=_dataset_latex(params["data"]),
        worked_steps=full if detail == "full" else full[-2:],
    )


@registers(premium_increase_analysis)
def template_premium_increase_analysis(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P2 Q1 premium dataset. The stem lists the 15
    premiums; four sub-parts: the mean (1.1), the standard deviation (1.2), the count
    within one σ (1.3) and a weighted-increase inverse for k (1.4). No diagram.
    Engine-graded auto 1+1+1+1 = the canonical 4; the method lines are hand-marked."""
    return ProblemCard(
        instruction=(
            "An insurance broker signed contracts with 15 people. The monthly premium "
            "(in rands) payable on each contract is given below."
        ),
        display_math=_dataset_latex(params["data"], per_row=5),  # 3 × 5: fits A5
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(PREMIUM_PARTS, conv),
            premium_increase_analysis,
            _premium_values(params),
            detail,
        ),
    )


@dataclass(frozen=True)
class _PremiumValues:
    """The values the premium stem shares with its parts."""

    data: list[int]
    n: int
    mean_dec: float  # 2 dp
    sigma: float  # 2 dp
    within: int  # premiums within one σ of the mean
    lo: float  # x̄ − σ, 2 dp
    hi: float  # x̄ + σ, 2 dp
    thr: int  # the R threshold that splits the increase
    p: int  # % increase below thr
    k: int  # % increase at/above thr (the unknown)
    low_c: int
    high_c: int
    low_s: int
    high_s: int
    low_inc: float  # low_s after the p% increase
    new_mean: float


def _premium_values(params: dict) -> _PremiumValues:
    """The stem's values, its answers and working from the problem model."""
    res = premium_model(params).results()
    mean_dec = round(float(res["mean"]), 2)
    sigma = round(float(res["stddev"]), 2)
    return _PremiumValues(
        data=params["data"],
        n=res["n"],
        mean_dec=mean_dec,
        sigma=sigma,
        within=res["within_1sd"],
        lo=round(mean_dec - sigma, 2),
        hi=round(mean_dec + sigma, 2),
        thr=params["threshold"],
        p=params["low_pct"],
        k=res["k"],
        low_c=res["low_count"],
        high_c=res["high_count"],
        low_s=res["low_sum"],
        high_s=res["high_sum"],
        low_inc=res["low_increased"],
        new_mean=params["new_mean_presented"],
    )


def _premium_mean(v: _PremiumValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the mean of the data.",
        [
            MemoLine.of(
                Ticked(
                    rf"\bar{{x}} = \frac{{\sum x}}{{n}} = "
                    rf"\frac{{{sum(v.data)}}}{{{v.n}}}",
                    hand=1,
                ),
                rf" = {conv.num_tex(v.mean_dec)}",
                engine=1,
            ),
        ],
    )


def _premium_stddev(v: _PremiumValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the standard deviation of the data.",
        [
            MemoLine(
                r"\sigma = \sqrt{\frac{\sum (x - \bar{x})^2}{n}} \approx "
                + conv.num_tex(v.sigma),
                engine=1,
            ),
        ],
    )


def _premium_within_1sd(v: _PremiumValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate how many of the premiums are within ONE standard deviation "
        "of the mean.",
        [
            MemoLine(
                rf"(\bar{{x}} - \sigma;\ \bar{{x}} + \sigma) "
                rf"= ({conv.num_tex(v.lo)};\ {conv.num_tex(v.hi)})",
                hand=1,
            ),
            MemoLine(rf"\text{{premiums in this interval}} = {v.within}", engine=1),
        ],
    )


def _premium_k(v: _PremiumValues, *, conv: Conventions) -> PartText:
    return PartText(
        (
            "The company increased the premiums: those below "
            f"{conv.currency_text}{v.thr} by {v.p}%, and those equal to or above "
            f"{conv.currency_text}{v.thr} by $k$%. The new mean premium was "
            f"{conv.currency_text}{conv.num_text(v.new_mean)}. "
            "Calculate the value of $k$."
        ),
        [
            MemoLine(
                rf"\text{{below R{v.thr} ({v.low_c} values): }} {v.low_s}\times "
                rf"(1 + \tfrac{{{v.p}}}{{100}}) = {conv.num_tex(v.low_inc)}",
                hand=1,
            ),
            MemoLine(
                rf"\text{{at/above R{v.thr} ({v.high_c} values): sum }} = {v.high_s}",
                hand=1,
            ),
            MemoLine(
                rf"\frac{{{conv.num_tex(v.low_inc)} + {v.high_s}\left(1 + "
                rf"\tfrac{{k}}{{100}}\right)}}{{{v.n}}} = {conv.num_tex(v.new_mean)}",
                hand=1,
            ),
            MemoLine(rf"\Rightarrow\ k = {v.k}", engine=1),
        ],
    )


PREMIUM_PARTS = (
    PartSpec("mean", _premium_mean, default_marks=2),
    PartSpec("stddev", _premium_stddev, default_marks=1),
    PartSpec("within_1sd", _premium_within_1sd, default_marks=2),
    PartSpec("k", _premium_k, default_marks=4),
)


@registers(stats_one_var)
def template_stats_one_var(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    n = params["n"]
    res = one_var_model(params).results()
    mode = sympy.latex(res["mode"])
    median = sympy.latex(res["median"])
    q1, q3 = sympy.latex(res["q1"]), sympy.latex(res["q3"])
    rng = sympy.latex(res["data_range"])
    data = params["data"]
    pct = round(res["pct_above_q3"], 1)
    full = [
        rf"\text{{mode}} = {mode}\quad(\text{{most frequent value}})",
        rf"\text{{median: position }} \tfrac{{{n}+1}}{{2}} "
        rf"\;\Rightarrow\; \text{{median}} = {median}",
        rf"Q_1 = {q1}, \quad Q_3 = {q3}",
        rf"\text{{range}} = {data[-1]} - {data[0]} = {rng}",
        rf"\%\text{{ above }} Q_3 \approx {pct}\%",
    ]
    return ProblemCard(
        instruction=(
            rf"For the ordered data set below (${n}$ values), determine the mode, "
            r"median, quartiles $Q_1$ and $Q_3$, the range, and the percentage of "
            r"data above $Q_3$."
        ),
        display_math=_dataset_latex(params["data"]),
        worked_steps=full if detail == "full" else full[-3:],
    )


@registers(stats_grouped)
def template_stats_grouped(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    intervals, freqs, total = params["intervals"], params["freqs"], params["total"]
    p = params["percentile_p"]
    pct_pos = p / 100 * total
    res = grouped_model(params).results()
    modal_freq = res["modal_freq"]
    least = res["least_freq_class"].replace("≤", conv.le + " ")
    pct_class = res["percentile_class"].replace("≤", conv.le + " ")
    angle = res["pie_angle"]
    full = [
        rf"\text{{least frequency }} = {min(freqs)} "
        rf"\;\Rightarrow\; {least}",
        rf"{p}\% \times {total} = {pct_pos:g}\text{{th value}} "
        rf"\;\Rightarrow\; {pct_class}",
        rf"\text{{pie angle}} = \frac{{{modal_freq}}}{{{total}}} \times 360^\circ "
        rf"= {angle}^\circ",
        r"\text{histogram: draw a bar per interval at its frequency}",
    ]
    return ProblemCard(
        instruction=(
            rf"The grouped frequency table below summarises the data. State the "
            rf"least-frequent class, the class containing the ${p}$th percentile, "
            rf"and the angle of the modal class in a pie chart. Then draw the "
            rf"histogram."
        ),
        display_math=_grouped_table_latex(intervals, freqs, conv),
        worked_steps=full if detail == "full" else full[:3],
    )


@registers(regression_line)
def template_regression_line(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P2 regression block. One bivariate
    dataset (x = number of items in an order, y = minutes a packer took) drives seven
    sub-parts: the scatter plot (hand-marked), the least-squares line ŷ = A + Bx, the
    correlation r, a prediction, the always-true "why the intercept is meaningless"
    reason (hand-marked), the mean ȳ, and whether changing every y moves the standard
    deviation. Engine-graded 2+1+1+1+1 = 6 (gradient, intercept, r, prediction, ȳ,
    the effect on the standard deviation). A paper picks the parts it asks. No
    diagram."""
    v = _regression_values(params)
    return ProblemCard(
        instruction=(
            rf"A supermarket recorded, for each of {v.n} online orders, the number of "
            r"items $x$ in the order and the time $y$ (in minutes) a packer took to "
            r"prepare it for delivery. The data are shown below."
        ),
        display_math=params["table_latex"],
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(REGRESSION_PARTS, conv), regression_line, v, detail
        ),
    )


@dataclass(frozen=True)
class _RegressionValues:
    """The values the regression stem shares with its parts."""

    n: int
    b: float  # gradient, 2 dp
    a: float  # intercept, 2 dp
    r: float
    x_pred: int
    pred: float  # ŷ(x_pred) on the 2-dp line A + Bx, 2 dp
    y_sum: int  # Σy
    ybar_tex: str  # "= ȳ" exactly when it terminates, else "≈ ȳ" to 2 dp
    shift_kind: str  # how every y changes: add | subtract | multiply | divide
    shift_by: int
    sd_effect: str  # increase | decrease | stay the same


def _regression_values(params: dict) -> _RegressionValues:
    res = line_model(params).results()
    b, a = _half_up(res["gradient"]), _half_up(res["intercept"])
    return _RegressionValues(
        n=params["n"],
        b=b,
        a=a,
        r=res["correlation"],
        x_pred=params["x_pred"],
        # worked from the 2-dp line the memo substitutes, so its arithmetic checks
        pred=_half_up(
            sympy.Rational(str(a)) + sympy.Rational(str(b)) * params["x_pred"]
        ),
        y_sum=sum(params["ys"]),
        ybar_tex=_mean_tex(res["mean_y"]),
        shift_kind=params["y_shift_kind"],
        shift_by=params["y_shift_by"],
        sd_effect=res["sd_effect"],
    )


def _signed_dp2(x: float, conv: Conventions) -> str:
    """'+ 2{,}18' / '- 0{,}50': a signed decimal term, decimal comma as on a memo."""
    return f"- {conv.dp2tex(abs(x))}" if x < 0 else f"+ {conv.dp2tex(x)}"


def _regression_scatter(v: _RegressionValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Draw a scatter plot of the data on the grid provided.",
        [
            MemoLine(
                rf"\text{{plot the }} {v.n} \text{{ points }} (x_i;\ y_i) "
                rf"\text{{ from the table}}",
                hand=3,
            )
        ],
    )


def _regression_line_part(v: _RegressionValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Determine the equation of the least-squares regression line "
        r"$\hat{y} = A + Bx$.",
        [
            r"\text{enter the }(x;\ y)\text{ pairs in STAT mode and read off }A,B",
            MemoLine.of(  # a tick each for B and A
                Ticked(
                    rf"B = \frac{{\sum(x-\bar{{x}})(y-\bar{{y}})}}"
                    rf"{{\sum(x-\bar{{x}})^2}} "
                    rf"= {conv.dp2tex(v.b)}",
                    engine=1,
                ),
                Ticked(
                    rf",\quad A = \bar{{y}} - B\bar{{x}} = {conv.dp2tex(v.a)}", engine=1
                ),
            ),
            MemoLine(
                rf"\hat{{y}} = {conv.dp2tex(v.a)} {_signed_dp2(v.b, conv)}x", hand=1
            ),
        ],
    )


def _regression_r(v: _RegressionValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the correlation coefficient of the data.",
        [MemoLine(rf"r = {conv.num_tex(f'{v.r:.4f}')}", engine=1)],
    )


def _regression_predict(v: _RegressionValues, *, conv: Conventions) -> PartText:
    return PartText(
        rf"Use the regression line to predict $\hat{{y}}$ when $x = {v.x_pred}$.",
        [
            # the substitution (by hand) and the answer, on one line
            MemoLine.of(
                Ticked(
                    rf"\hat{{y}}({v.x_pred}) = {conv.dp2tex(v.a)} "
                    rf"{_signed_dp2(v.b, conv)}({v.x_pred})",
                    hand=1,
                ),
                rf" = {conv.dp2tex(v.pred)}",
                engine=1,
            )
        ],
    )


def _regression_intercept_reason(
    v: _RegressionValues, *, conv: Conventions
) -> PartText:
    return PartText(
        "Explain why the y-intercept of the regression line does NOT make sense "
        "in this context.",
        [
            MemoLine(
                rf"\text{{at }} x=0:\ \hat{{y}} = {conv.dp2tex(v.a)}\ \text{{min for"
                rf" }} 0 "
                rf"\text{{ items — not meaningful}}",
                hand=1,
            )
        ],
    )


def _mean_tex(q: sympy.Rational) -> str:
    """``= 62.125`` when a mean terminates, else ``\\approx 70.43`` (2 dp). Rounding
    a terminating mean like 497/8 to 2 dp prints Python's half-to-even 62.12, which
    reads as a rounding slip; printed exactly it can't be misread."""
    d = int(q.q)
    for p in (2, 5):
        while d % p == 0:
            d //= p
    if d == 1:
        return f"= {Decimal(int(q.p)) / Decimal(int(q.q))}"
    return rf"\approx {round(float(q), 2)}"


def _regression_mean_y(v: _RegressionValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Calculate the mean of the $y$-data.",
        [
            MemoLine(
                rf"\bar{{y}} = \frac{{\sum y}}{{n}} "
                rf"= \frac{{{v.y_sum}}}{{{v.n}}} {conv.num_tex(v.ybar_tex)}",
                engine=1,
            )
        ],
    )


_TIMES = {2: "twice", 3: "three times"}


def _regression_sd_shift(v: _RegressionValues, *, conv: Conventions) -> PartText:
    by = v.shift_by
    if v.shift_kind in ("add", "subtract"):
        sign, change = ("+", "longer") if v.shift_kind == "add" else ("-", "less")
        phrase = f"{by} minutes {change}"
        why = (
            rf"y \to y {sign} {by}:\ \text{{each deviation }} y - \bar{{y}} "
            r"\text{ is unchanged}"
        )
    elif v.shift_kind == "multiply":
        phrase = f"{_TIMES[by]} as long"
        why = (
            rf"y \to {by}y:\ \text{{each deviation }} y - \bar{{y}} "
            rf"\text{{ is multiplied by }} {by}"
        )
    elif v.shift_kind == "divide" and by == 2:
        phrase = "half as long"
        why = (
            r"y \to \tfrac{1}{2}y:\ \text{each deviation } y - \bar{y} "
            r"\text{ is halved}"
        )
    else:
        raise ValueError(f"no wording for changing every y by {v.shift_kind} {by}")
    return PartText(
        f"Suppose every order had taken the packer {phrase}. Would the standard "
        "deviation of the packing times increase, decrease or stay the same?",
        [
            why,
            MemoLine(rf"\text{{the standard deviation would {v.sd_effect}}}", engine=1),
        ],
    )


REGRESSION_PARTS = (
    PartSpec("scatter", _regression_scatter, default_marks=3),
    PartSpec("line", _regression_line_part, default_marks=3),
    PartSpec("r", _regression_r, default_marks=1),
    PartSpec("predict", _regression_predict, default_marks=2),
    PartSpec(
        "intercept_reason",
        _regression_intercept_reason,
        default_marks=1,
    ),
    PartSpec("mean_y", _regression_mean_y, default_marks=1),
    PartSpec("sd_shift", _regression_sd_shift, default_marks=1),
)


# ── a step rule (the context calculation that can close a P2 statistics question) ─


@registers(started_block_charge)
def template_started_block_charge(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    free, block, rate = params["free"], params["block"], params["rate"]
    minutes, whole, extra = params["minutes"], params["whole"], params["extra"]
    started, charge = params["started"], params["charge"]
    over = minutes - free
    full = [
        rf"{minutes} - {free} = {over}\ \text{{minutes after the free period}}",
        rf"{over} = {whole} \times {block} + {extra} \;\Rightarrow\; "
        rf"{started}\ \text{{blocks started}}",
        MemoLine.of(  # the blocks started, then the charge
            Ticked(
                rf"\text{{charge}} = {started} \times {conv.money_tex(rate, 0)}",
                engine=1,
            ),
            Ticked(rf" = {conv.money_tex(charge, 0)}", engine=1),
        ),
    ]
    return ProblemCard(
        instruction=(
            f"A parking garage charges nothing for the first {free} minutes, then "
            f"{conv.money_text(rate, 0)} for every {block} minutes or part thereof "
            "after that. "
            f"Calculate the charge for a car parked for {minutes} minutes."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


# ── grouped marks: modal class, cumulative frequency, ogive, median ─────────────


def _ogive_table_latex(
    labels: list[str],
    freqs: list[int],
    cum=None,
    variable: str = r"\text{marks (as a \%)}",
    *,
    conv: Conventions,
) -> str:
    """The class/frequency table, with the cumulative column when ``cum`` is given."""
    head = variable + r" & \text{frequency}"
    cols = "c|c"
    if cum is not None:
        head += r" & \text{cumulative frequency}"
        cols += "|c"
    rows = []
    for i, (lab, f) in enumerate(zip(labels, freqs)):
        row = lab.replace("≤", conv.le) + f" & {f}"
        if cum is not None:
            row += f" & {cum[i]}"
        rows.append(row)
    return (
        rf"\begin{{array}}{{{cols}}}{head} \\ \hline "
        + r" \\ ".join(rows)
        + r"\end{array}"
    )


def _ogive_svg(points: list[tuple[int, int]], n: int, median: float) -> str:
    """The memo's ogive: the plotted points, the smooth curve through them, and
    the median read off at n/2."""
    curve = monotone_cubic(points)
    x0, x1 = points[0][0], points[-1][0]
    samples = 160
    line = tuple(
        (x0 + (x1 - x0) * i / samples, curve(x0 + (x1 - x0) * i / samples))
        for i in range(samples + 1)
    )
    y_step = 10 if n <= 100 else 20
    y_max = (n // y_step + 1) * y_step
    x_max = x1 + 10
    items = [Polyline(line)]
    items += [Point(px, py) for px, py in points]
    items.append(
        Polyline(
            ((0, n / 2), (median, n / 2), (median, 0)),
            color="#DC2626",
            width=1.2,
            dashed=True,
        )
    )
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=x_max,
            y_min=0,
            y_max=y_max,
            items=tuple(items),
            x_ticks=tuple(range(0, x_max + 1, 10)),
            y_ticks=tuple(range(0, y_max + 1, y_step)),
            x_label="marks (%)",
            y_label="cumulative frequency",
        ),
        width=380,
        height=260,
    )


@registers(grouped_ogive)
def template_grouped_ogive(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P2 frequency-table question: the modal
    class, the cumulative frequency column (two marks, a half each), the ogive
    (drawn, hand-marked; the memo shows it) and the median read off it at n/2.
    Engine-graded 1 + 2 + 0 + 1 = 4."""
    return ProblemCard(
        instruction=(
            "The marks, as a percentage, that the Grade 12 learners at a school "
            "obtained in an examination are summarised in the frequency table below."
        ),
        display_math=_ogive_table_latex(params["labels"], params["freqs"], conv=conv),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(OGIVE_PARTS, conv), grouped_ogive, params, detail
        ),
    )


def _ogive_modal(p: dict, *, conv: Conventions) -> PartText:
    top = max(p["freqs"])
    modal = ogive_model(p).results()["modal_class"]
    return PartText(
        "Write down the modal class interval for the data.",
        [
            MemoLine(
                rf"\text{{largest frequency}} = {top} \;\Rightarrow\; "
                + modal.replace("≤", conv.le),
                engine=1,
            )
        ],
    )


def _ogive_cumulative(p: dict, *, conv: Conventions) -> PartText:
    res = ogive_model(p).results()
    half = len(res["cum_first"])
    cum = res["cum"]
    return PartText(
        "Complete a cumulative frequency column for the table.",
        [
            MemoLine(
                r"\text{running totals: } " + ";\\ ".join(str(c) for c in cum[:half]),
                engine=1,
            ),
            MemoLine(
                r"\text{then } "
                + ";\\ ".join(str(c) for c in cum[half:])
                + rf"\quad (n = {p['n']})",
                engine=1,
            ),
            _ogive_table_latex(p["labels"], p["freqs"], cum, conv=conv),
        ],
    )


def _ogive_draw(p: dict, *, conv: Conventions) -> PartText:
    res = ogive_model(p).results()
    pts = res["ogive_points"]
    shown = [f"({x};\\ {y})" for x, y in pts[1:]]
    cut = (len(shown) + 1) // 2  # two lines, so the list fits an A5 page
    return PartText(
        "Draw a cumulative frequency curve (ogive) to represent the data.",
        [
            MemoLine(rf"\text{{grounded at }} ({pts[0][0]};\ 0)", hand=1),
            MemoLine(
                r"\text{plotted at the upper boundaries: } " + ";\\ ".join(shown[:cut]),
                hand=1,
            ),
            ";\\ ".join(shown[cut:]),
            MemoLine(r"\text{joined with a smooth curve}", hand=1),
        ],
        memo_svg=_ogive_svg(pts, p["n"], res["median"]),
    )


def _ogive_median(p: dict, *, conv: Conventions) -> PartText:
    n = p["n"]
    half = conv.num_tex(n / 2 if n % 2 else n // 2)
    # a reading off a graph, to the nearest %
    read = math.floor(ogive_model(p).results()["median"] + 0.5)
    return PartText(
        "Use the ogive to estimate the median of the data.",
        [
            MemoLine(
                rf"\tfrac{{n}}{{2}} = \tfrac{{{n}}}{{2}} = {half}"
                rf"\;\Rightarrow\; \text{{median}} \approx {read}"
                r"\ \text{(read off the curve)}",
                engine=1,
            )
        ],
    )


OGIVE_PARTS = (
    PartSpec("modal", _ogive_modal, default_marks=1),
    PartSpec("cumulative", _ogive_cumulative, default_marks=2),
    PartSpec("ogive", _ogive_draw, default_marks=3),
    PartSpec("median", _ogive_median, default_marks=1),
)


# ── a box-and-whisker diagram printed in x ──────────────────────────────────────


def _bw_plain(c: int, e: int) -> str:
    """c·x + e as printed on the diagram: '3x − 3', 'x + 5', '2x'."""
    s = "x" if c == 1 else f"{c}x"
    if e:
        s += f" + {e}" if e > 0 else f" − {-e}"
    return s


def _bw_label(c: int, e: int, d: int) -> BoxLabel:
    if d == 1:
        return BoxLabel(f"({_bw_plain(c, e)})", suffix="%")
    return BoxLabel(_bw_plain(c, e), den=str(d), suffix="%")


def _bw_tex(c: int, e: int, d: int, paren: bool = False) -> str:
    body = sympy.latex(c * box_x + e)
    if d != 1:
        return rf"\frac{{{body}}}{{{d}}}"
    return f"({body})" if paren and e else body


def _bw_sub(c: int, e: int, d: int, xv: int) -> str:
    """The expression with x's value written in: '3(29) − 3', over d."""
    s = f"{xv}" if c == 1 else f"{c}({xv})"
    if e:
        s += f" + {e}" if e > 0 else f" - {-e}"
    return rf"\frac{{{s}}}{{{d}}}" if d != 1 else s


_BW_ASK = {
    "min": "the minimum percentage obtained",
    "median": "the median percentage",
    "range": "the range of the percentages",
}


@registers(box_whisker_in_x)
def template_box_whisker_in_x(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    res = box_model(params).results()
    co, xv, iqr = params["coeffs"], res["x"], params["iqr"]
    vals, top, target = params["values"], params["maximum"], params["target"]
    answer = res["answer"]
    q1, q3 = co["q1"], co["q3"]
    lin = sympy.expand(as_expr(*q3) - as_expr(*q1))
    lcm = sympy.ilcm(q1[2], q3[2])
    full = [
        MemoLine(
            rf"Q_3 - Q_1 = {iqr}:\quad {_bw_tex(*q3)} - {_bw_tex(*q1, paren=True)} "
            rf"= {iqr}",
            hand=1,
        )
    ]
    if lcm != 1:
        full.append(
            rf"{sympy.latex(sympy.expand(lcm * as_expr(*q3)))} - "
            rf"({sympy.latex(sympy.expand(lcm * as_expr(*q1)))}) = {lcm * iqr}"
        )
    full += [
        rf"{sympy.latex(sympy.expand(lcm * lin))} = {lcm * iqr}",
        MemoLine(rf"x = {xv}", engine=1),
    ]
    mn = co["min"]
    if target == "range":
        full.append(
            MemoLine(
                rf"\text{{range}} = {top} - ({_bw_sub(*mn, xv)}) = {top} - "
                rf"{res['min_value']} = {answer}\%",
                engine=1,
            )
        )
    else:
        name = "minimum" if target == "min" else "median"
        cf = co[target]
        full.append(
            MemoLine(
                rf"\text{{{name}}} = ({_bw_sub(*cf, xv)})\% = {answer}\%", engine=1
            )
        )
    labels = tuple(_bw_label(*co[pos]) for pos in POSITIONS) + (BoxLabel(f"{top}%"),)
    five = tuple(vals[pos] for pos in POSITIONS) + (top,)
    return ProblemCard(
        instruction=(
            "The marks, as a percentage, that learners at a school obtained in an "
            "examination are represented in the box-and-whisker diagram below. The "
            f"interquartile range (IQR) of the data is {iqr}%. Calculate "
            f"{_BW_ASK[target]}."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-2:],
        graph_svg=box_whisker(five, labels),
    )


# ── one dataset: the line, a prediction, a count against one σ, an outlier ──────

_SHOWN_WITH = {
    "plot": "in the table and the scatter plot below",
    "grid": "in the table below; a grid is provided if you wish to draw a scatter plot",
    "table": "in the table below",
}


@registers(regression_outlier)
def template_regression_outlier(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P2 Q1 regression block with an outlier
    question: the packing dataset as a table, with its scatter plot, an empty grid
    or nothing beside it (``show``); the line, a prediction, a count against one σ
    and "is there an outlier?". Engine-graded 2 + 1 + 3 + 0 = 6."""
    show = params["show"]
    svg = None
    if show != "table":
        svg = _scatter_svg(params["xs"], params["ys"], points=show == "plot")
    return ProblemCard(
        instruction=(
            rf"A supermarket recorded, for each of {params['n']} online orders, the "
            r"number of items $x$ in the order and the time $y$ (in minutes) a packer "
            rf"took to prepare it. The data are shown {_SHOWN_WITH[show]}."
        ),
        display_math=params["table_latex"],
        worked_steps=[],
        graph_svg=svg,
        subparts=compose_parts(
            bind_conv(REGRESSION_OUTLIER_PARTS, conv),
            regression_outlier,
            params,
            detail,
        ),
    )


def _scatter_svg(
    xs: list[int],
    ys: list[int],
    *,
    points: bool = True,
    odd: tuple[int, int] | None = None,
    line: tuple[float, float] | None = None,
) -> str:
    """The data's scatter plot (or, without ``points``, its empty grid); the memo's
    adds the outlier in red and the others' trend line, dashed."""
    y_step = 20 if max(ys) > 100 else 10
    y_max = (max(ys) // y_step + 1) * y_step
    items: list = []
    if line is not None:
        a, b = line
        items.append(
            Polyline(((0, a), (22, a + 22 * b)), color="#6B7280", width=1, dashed=True)
        )
    if points:
        items += [
            Point(x, y, color="#DC2626" if (x, y) == odd else "#2563EB")
            for x, y in zip(xs, ys)
        ]
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=22,
            y_min=0,
            y_max=y_max,
            items=tuple(items),
            x_ticks=tuple(range(0, 23, 2)),
            y_ticks=tuple(range(0, y_max + 1, y_step)),
            x_label="items in the order",
            y_label="time (minutes)",
        ),
        width=380,
        height=260,
    )


def _ro_line(p: dict) -> tuple[float, float]:
    """The 2-dp line the memo writes, (A, B)."""
    res = outlier_model(p).results()
    return _half_up(res["intercept"]), _half_up(res["gradient"])


def _regression_outlier_line(p: dict, *, conv: Conventions) -> PartText:
    a, b = _ro_line(p)
    return PartText(
        r"Determine the equation of the least-squares regression line.",
        [
            r"\text{enter the }(x;\ y)\text{ pairs in STAT mode and read off }A,B",
            MemoLine.of(  # a tick each for A and B
                Ticked(rf"A = {conv.dp2tex(a)}", engine=1),
                Ticked(rf",\quad B = {conv.dp2tex(b)}", engine=1),
            ),
            MemoLine(rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}x", hand=1),
        ],
    )


def _regression_outlier_predict(p: dict, *, conv: Conventions) -> PartText:
    a, b = _ro_line(p)
    x = p["x_pred"]
    pred = _half_up(sympy.Rational(str(a)) + sympy.Rational(str(b)) * x)
    return PartText(
        rf"Use the regression line to estimate how long the packer would take to "
        rf"prepare an order of {x} items.",
        [
            MemoLine(
                rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}({x})", hand=1
            ),
            MemoLine(rf"\hat{{y}} = {conv.dp2tex(pred)}\text{{ minutes}}", engine=1),
        ],
    )


_COUNT_ASKED = {
    "above": "took more than one standard deviation above the mean time",
    "below": "took more than one standard deviation below the mean time",
    "within": "took a time within one standard deviation of the mean",
}


def _regression_outlier_spread(p: dict, *, conv: Conventions) -> PartText:
    res = outlier_model(p).results()
    ys, n, sd = p["ys"], p["n"], res["sd_y"]
    mean = float(res["mean_y"])
    hi, lo = _half_up(mean + sd), _half_up(mean - sd)
    if p["direction"] == "above":
        edge = rf"\bar{{y}} + \sigma = {conv.dp2tex(hi)}"
        hits, test = [y for y in ys if y > mean + sd], rf"y > {conv.dp2tex(hi)}"
    elif p["direction"] == "below":
        edge = rf"\bar{{y}} - \sigma = {conv.dp2tex(lo)}"
        hits, test = [y for y in ys if y < mean - sd], rf"y < {conv.dp2tex(lo)}"
    else:
        edge = (
            rf"\bar{{y}} - \sigma = {conv.dp2tex(lo)},\quad "
            rf"\bar{{y}} + \sigma = {conv.dp2tex(hi)}"
        )
        hits = [y for y in ys if mean - sd <= y <= mean + sd]
        test = rf"{conv.dp2tex(lo)} {conv.le} y {conv.le} {conv.dp2tex(hi)}"
    listed = r";\ ".join(map(str, sorted(hits))) if hits else r"\text{none}"
    return PartText(
        f"Calculate how many orders {_COUNT_ASKED[p['direction']]}.",
        [
            MemoLine(
                rf"\bar{{y}} = \frac{{{sum(ys)}}}{{{n}}} "
                + conv.num_tex(_mean_tex(res["mean_y"])),
                engine=1,
            ),
            MemoLine(rf"\sigma_y = {conv.dp2tex(sd)}", engine=1),
            MemoLine(edge, hand=1),
            rf"{test}:\ {listed}",
            MemoLine(rf"\text{{number of orders}} = {int(res['count'])}", engine=1),
        ],
    )


def _regression_outlier_outlier(p: dict, *, conv: Conventions) -> PartText:
    xs, ys = p["xs"], p["ys"]
    question = (
        "Is there an outlier in the data? If so, write it down and explain why it "
        "does not fit the trend of the data; if not, explain why not."
    )
    if p["outlier"] is None:
        res = loo_residuals(xs, ys)
        i = max(range(len(xs)), key=lambda j: abs(res[j]))
        steps = [
            MemoLine(
                r"\text{No: every point lies close to the trend of the others}",
                hand=1,
            ),
            rf"\text{{(the furthest, }}({xs[i]};\ {ys[i]})\text{{, is about }}"
            rf"{math.floor(abs(res[i]) + 0.5)}\text{{ minutes off it)}}",
        ]
        line = tuple(map(float, fit(xs, ys)))
        return PartText(question, steps, memo_svg=_scatter_svg(xs, ys, line=line))
    x, y = p["outlier"]
    rest = [(u, v) for u, v in zip(xs, ys) if (u, v) != (x, y)]
    a, b = fit([u for u, _ in rest], [v for _, v in rest])
    expected = float(a + b * x)
    more = "more" if y > expected else "less"
    steps = [
        MemoLine(rf"\text{{Yes: }}({x};\ {y})", hand=1),
        rf"\text{{the other orders' trend gives about }}"
        rf"{math.floor(expected + 0.5)}\text{{ minutes for }}{x}\text{{ items;}}",
        rf"\text{{this order took about }}{math.floor(abs(y - expected) + 0.5)}"
        rf"\text{{ minutes {more} than orders of a similar size}}",
    ]
    return PartText(
        question,
        steps,
        memo_svg=_scatter_svg(xs, ys, odd=(x, y), line=(float(a), float(b))),
    )


REGRESSION_OUTLIER_PARTS = (
    PartSpec("line", _regression_outlier_line, default_marks=3),
    PartSpec("predict", _regression_outlier_predict, default_marks=2),
    PartSpec("spread", _regression_outlier_spread, default_marks=4),
    PartSpec("outlier", _regression_outlier_outlier, default_marks=1),
)


@registers(regression_target)
def template_regression_target(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 Nov P2 1: a table of route lengths and
    parcels delivered, negatively associated, whose regression line the company
    uses as the minimum parcels for a route; the line, r, a target, ȳ, the effect
    on σ of changing every y, and the most extra parcels any driver needs.
    Engine-graded 2 + 1 + 1 + 1 + 1 + 1 = 7."""
    return ProblemCard(
        instruction=(
            rf"A courier company recorded, for each of {params['n']} drivers, the "
            r"length $x$ (in km) of their delivery route and the number of parcels "
            r"$y$ they delivered in one shift. The data are shown below. The company "
            r"uses the least-squares regression line as the minimum number of "
            r"parcels it expects from a driver on a route of that length."
        ),
        display_math=params["table_latex"],
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(REGRESSION_TARGET_PARTS, conv), regression_target, params, detail
        ),
    )


def _rt_res(p: dict) -> dict:
    return regression_target_model(p).results()


def _rt_line(p: dict) -> tuple[float, float]:
    """The 2-dp line the memo writes, (A, B)."""
    res = _rt_res(p)
    return float(res["a_2dp"]), float(res["b_2dp"])


def _regression_target_line(p: dict, *, conv: Conventions) -> PartText:
    a, b = _rt_line(p)
    return PartText(
        r"Determine the equation of the least-squares regression line.",
        [
            r"\text{enter the }(x;\ y)\text{ pairs in STAT mode and read off }A,B",
            MemoLine.of(  # a tick each for A and B
                Ticked(rf"A = {conv.dp2tex(a)}", engine=1),
                Ticked(rf",\quad B = {conv.dp2tex(b)}", engine=1),
            ),
            MemoLine(rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}x", hand=1),
        ],
    )


def _regression_target_r(p: dict, *, conv: Conventions) -> PartText:
    r = _rt_res(p)["correlation"]
    return PartText(
        "Write down the correlation coefficient.",
        [MemoLine(rf"r = {conv.num_tex(f'{r:.4f}')}", engine=1)],
    )


def _regression_target_predict(p: dict, *, conv: Conventions) -> PartText:
    a, b = _rt_line(p)
    x = p["x_pred"]
    pred = _half_up(sympy.Rational(str(a)) + sympy.Rational(str(b)) * x)
    return PartText(
        rf"Predict the minimum number of parcels the company expects from a driver "
        rf"on a route of {x} km.",
        [
            MemoLine(
                rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}({x})", hand=1
            ),
            MemoLine(rf"\hat{{y}} = {conv.dp2tex(pred)}", engine=1),
        ],
    )


def _regression_target_mean_y(p: dict, *, conv: Conventions) -> PartText:
    res = _rt_res(p)
    return PartText(
        "Write down the mean number of parcels delivered.",
        [
            MemoLine(
                rf"\bar{{y}} = \frac{{{sum(p['ys'])}}}{{{p['n']}}} "
                + conv.num_tex(_mean_tex(res["mean_y"])),
                engine=1,
            )
        ],
    )


def _regression_target_sd_shift(p: dict, *, conv: Conventions) -> PartText:
    kind, by = p["y_shift_kind"], p["y_shift_by"]
    effect = _rt_res(p)["sd_effect"]
    if kind in ("add", "subtract"):
        sign, change = ("+", "more") if kind == "add" else ("-", "fewer")
        phrase = f"{by} {change} parcels"
        why = (
            rf"y \to y {sign} {by}:\ \text{{each deviation }} y - \bar{{y}} "
            r"\text{ is unchanged}"
        )
    elif kind == "multiply":
        phrase = f"{_TIMES[by]} as many parcels"
        why = (
            rf"y \to {by}y:\ \text{{each deviation }} y - \bar{{y}} "
            rf"\text{{ is multiplied by }} {by}"
        )
    else:
        raise ValueError(f"no wording for changing every y by {kind} {by}")
    return PartText(
        f"Suppose every driver had delivered {phrase} in the shift. How would this "
        "affect the standard deviation of the number of parcels delivered?",
        [why, MemoLine(rf"\text{{the standard deviation would {effect}}}", engine=1)],
    )


def _regression_target_shortfall(p: dict, *, conv: Conventions) -> PartText:
    res = _rt_res(p)
    a, b = _rt_line(p)
    x, y = res["x_low"], res["y_low"]
    exact = _half_up(res["target_exact"])
    return PartText(
        "Determine the largest number of extra parcels any one of these drivers "
        "would have to deliver to reach the company's minimum.",
        [
            MemoLine(rf"\text{{furthest below the line: }}({x};\ {y})", hand=1),
            rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}({x}) ="
            rf" {conv.dp2tex(exact)}"
            rf"\;\Rightarrow\; \text{{minimum}} = {int(res['target'])}"
            r"\text{ parcels}",
            MemoLine(
                rf"\text{{extra parcels}} = {int(res['target'])} - {y} "
                rf"= {int(res['increase'])}",
                engine=1,
            ),
        ],
    )


REGRESSION_TARGET_PARTS = (
    PartSpec("line", _regression_target_line, default_marks=3),
    PartSpec("r", _regression_target_r, default_marks=1),
    PartSpec("predict", _regression_target_predict, default_marks=2),
    PartSpec("mean_y", _regression_target_mean_y, default_marks=1),
    PartSpec("sd_shift", _regression_target_sd_shift, default_marks=1),
    PartSpec("shortfall", _regression_target_shortfall, default_marks=2),
)


@registers(ogive_reading)
def template_ogive_reading(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 Nov P2 2.1–2.5: an ogive of waiting
    times is printed, and the median, Q₁, the IQR, a box plot (drawn, hand-marked)
    and the percentage at or over a threshold are read off it. Engine-graded
    1 + 1 + 2 + 0 + 2 = 6."""
    return ProblemCard(
        instruction=(
            f"The ogive below shows the time, in minutes, that each of "
            f"{params['n']} patients waited at a clinic on one day."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=_reading_ogive_svg(params),
        subparts=compose_parts(
            bind_conv(OGIVE_READING_PARTS, conv), ogive_reading, params, detail
        ),
    )


def _or_res(p: dict) -> dict:
    return ogive_reading_model(p).results()


def _or_whole(v: float) -> int:
    """A reading off a graph, to the minute."""
    return math.floor(v + 0.5)


def _share_tex(n: int, num: int, den: int, conv: Conventions) -> str:
    """'\\tfrac{3n}{4} = \\tfrac{3(66)}{4} = 49{,}5'."""
    v = num * n / den
    shown = conv.num_tex(int(v)) if v == int(v) else conv.num_tex(v)
    top, sub = ("n", str(n)) if num == 1 else (f"{num}n", f"{num}({n})")
    return rf"\tfrac{{{top}}}{{{den}}} = \tfrac{{{sub}}}{{{den}}} = {shown}"


def _reading_ogive_svg(p: dict, memo: bool = False) -> str:
    """The printed ogive on a grid (every 10 minutes, every 5 patients), its
    plotted points and the smooth curve through them; with ``memo``, the readings
    drawn in: across at n/4, n/2, 3n/4 and down, and up at T and across."""
    pts = p["ogive_points"]
    n = p["n"]
    curve = monotone_cubic(pts)
    x1 = pts[-1][0]
    y_max = (n // 10 + 1) * 10
    grid = "#D1D5DB"
    items: list = [
        Polyline(((x, 0), (x, y_max)), color=grid, width=0.5)
        for x in range(10, x1 + 1, 10)
    ]
    items += [
        Polyline(((0, y), (x1, y)), color=grid, width=0.5)
        for y in range(5, y_max + 1, 5)
    ]
    samples = 200
    items.append(
        Polyline(
            tuple(
                (x1 * i / samples, curve(x1 * i / samples)) for i in range(samples + 1)
            )
        )
    )
    items += [Point(px, py) for px, py in pts]
    if memo:
        res = _or_res(p)
        red = {"color": "#DC2626", "width": 1.2, "dashed": True}
        for key, share in (("q1", 0.25), ("median", 0.5), ("q3", 0.75)):
            x, y = res[key], share * n
            items.append(Polyline(((0, y), (x, y), (x, 0)), **red))
        t, below = p["threshold"], res["below_threshold"]
        items.append(Polyline(((t, 0), (t, below), (0, below)), **red))
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=x1,
            y_min=0,
            y_max=y_max,
            items=tuple(items),
            x_ticks=tuple(range(0, x1 + 1, 20)),
            y_ticks=tuple(range(0, y_max + 1, 10)),
            x_label="waiting time (minutes)",
            y_label="cumulative frequency",
        ),
        width=420,
        height=300,
    )


def _ogive_reading_median(p: dict, *, conv: Conventions) -> PartText:
    m = _or_whole(_or_res(p)["median"])
    return PartText(
        "Estimate the median waiting time.",
        [
            MemoLine(
                _share_tex(p["n"], 1, 2, conv)
                + rf"\;\Rightarrow\; \text{{median}} \approx {m}\ \text{{min}}"
                r"\ \text{(across to the curve, then down)}",
                engine=1,
            )
        ],
        memo_svg=_reading_ogive_svg(p, memo=True),
    )


def _ogive_reading_q1(p: dict, *, conv: Conventions) -> PartText:
    q1 = _or_whole(_or_res(p)["q1"])
    return PartText(
        "Estimate the lower quartile of the waiting times.",
        [
            MemoLine(
                _share_tex(p["n"], 1, 4, conv)
                + rf"\;\Rightarrow\; Q_1 \approx {q1}\ \text{{min}}",
                engine=1,
            )
        ],
    )


def _ogive_reading_iqr(p: dict, *, conv: Conventions) -> PartText:
    res = _or_res(p)
    q1, q3 = _or_whole(res["q1"]), _or_whole(res["q3"])
    return PartText(
        "Estimate the interquartile range of the waiting times.",
        [
            MemoLine(
                _share_tex(p["n"], 3, 4, conv)
                + rf"\;\Rightarrow\; Q_3 \approx {q3}\ \text{{min}}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{IQR}} = Q_3 - Q_1 \approx {q3} - {q1} "
                rf"= {q3 - q1}\ \text{{min}}",
                engine=1,
            ),
        ],
    )


def _ogive_reading_box(p: dict, *, conv: Conventions) -> PartText:
    res = _or_res(p)
    five = (
        p["shortest"],
        _or_whole(res["q1"]),
        _or_whole(res["median"]),
        _or_whole(res["q3"]),
        p["longest"],
    )
    names = (r"\text{min}", "Q_1", r"\text{median}", "Q_3", r"\text{max}")
    return PartText(
        f"The shortest wait was {p['shortest']} minutes and the longest was "
        f"{p['longest']} minutes. Draw a box-and-whisker diagram of the waiting "
        "times.",
        [
            MemoLine(
                r"\text{box } Q_1 \text{ to } Q_3 \text{, median line, whiskers}",
                hand=1,
            ),
            MemoLine(
                r";\ ".join(f"{name} = {v}" for name, v in zip(names, five)), hand=1
            ),
        ],
        memo_svg=box_whisker(five, tuple(BoxLabel(str(v)) for v in five)),
    )


def _ogive_reading_pct(p: dict, *, conv: Conventions) -> PartText:
    res = _or_res(p)
    n, t, count = p["n"], p["threshold"], res["count"]
    pct = res["pct"]
    rel = "=" if (pct * 100).is_integer else r"\approx"
    return PartText(
        f"Patients who waited {t} minutes or longer were given a voucher. "
        "Estimate the percentage of the patients who were given a voucher.",
        [
            rf"\text{{at {t} min the curve reads}} \approx {n - count}"
            r"\ \text{(waited less)}",
            MemoLine(
                rf"{n} - {n - count} = {count}\ \text{{waited {t} min or longer}}",
                engine=1,
            ),
            MemoLine(
                rf"\tfrac{{{count}}}{{{n}}} \times 100 {rel}"
                rf" {conv.dp2tex(float(pct))}\%",
                engine=1,
            ),
        ],
    )


OGIVE_READING_PARTS = (
    PartSpec("median", _ogive_reading_median, default_marks=1),
    PartSpec("q1", _ogive_reading_q1, default_marks=1),
    PartSpec("iqr", _ogive_reading_iqr, default_marks=2),
    PartSpec("box", _ogive_reading_box, default_marks=2),
    PartSpec("pct", _ogive_reading_pct, default_marks=2),
)


@registers(grouped_absent)
def template_grouped_absent(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 Q2: the cumulative column, n,
    a count below a boundary, and the absentees split across two classes found
    from the new mean. Engine-graded 2 + 1 + 1 + 1 = 5."""
    return ProblemCard(
        instruction=(
            "The learners in a grade were asked how many books they read during a "
            "term. The results are summarised in the table below."
        ),
        display_math=_ogive_table_latex(
            params["labels"], params["freqs"], variable=_BOOKS, conv=conv
        ),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(GROUPED_ABSENT_PARTS, conv), grouped_absent, params, detail
        ),
    )


_BOOKS = r"\text{books read}"


def _ga_res(p: dict) -> dict:
    return absent_model(p).results()


def _grouped_absent_cumulative(p: dict, *, conv: Conventions) -> PartText:
    res = _ga_res(p)
    return PartText(
        "Complete a cumulative frequency column for the table.",
        [
            MemoLine(
                r"\text{running totals: } "
                + ";\\ ".join(str(c) for c in res["cum_first"]),
                engine=1,
            ),
            MemoLine(
                r"\text{then } " + ";\\ ".join(str(c) for c in res["cum_last"]),
                engine=1,
            ),
            _ogive_table_latex(
                p["labels"], p["freqs"], res["cum"], variable=_BOOKS, conv=conv
            ),
        ],
    )


def _grouped_absent_n(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "How many learners were asked?",
        [
            MemoLine(
                rf"\text{{the last running total: }} n = {_ga_res(p)['n']}", engine=1
            )
        ],
    )


def _grouped_absent_below(p: dict, *, conv: Conventions) -> PartText:
    at = p["below_at"]
    label = p["labels"][p["uppers"].index(at)].replace("≤", conv.le)
    return PartText(
        f"How many learners read fewer than {at} books during the term?",
        [
            MemoLine(
                rf"\text{{running total of }} {label}\text{{: }} {_ga_res(p)['below']}",
                engine=1,
            )
        ],
    )


def _grouped_absent_k(p: dict, *, conv: Conventions) -> PartText:
    res = _ga_res(p)
    a, b = p["split"]
    la, lb = (p["labels"][i].replace("≤", conv.le) for i in (a, b))
    ma, mb, mean, n = p["mid_a"], p["mid_b"], p["mean_given"], res["n"]
    s, c, k = res["sum_fx"], int(res["split_mid"]), res["k"]
    terms = " + ".join(f"{f}({m})" for f, m in zip(p["freqs"], p["midpoints"]))
    num, den = mean * n - s, c - mean
    if den < 0:
        num, den = -num, -den
        solve = rf"({mean} - {c})k = {s} - {mean}({n})"
    else:
        solve = rf"({c} - {mean})k = {mean}({n}) - {s}"
    return PartText(
        f"On the day the learners were asked, k learners were absent. Half of them "
        f"read ${la}$ books and the rest read ${lb}$ books. With these k learners "
        f"included, the estimated mean is {mean} books per learner. How many "
        "learners were absent?",
        [
            MemoLine(
                r"\text{midpoints: } " + r";\ ".join(str(m) for m in p["midpoints"]),
                hand=1,
            ),
            MemoLine(rf"\textstyle\sum f x = {terms} = {s}", hand=1),
            MemoLine(
                rf"\dfrac{{{s} + \tfrac{{k}}{{2}}({ma}) + \tfrac{{k}}{{2}}({mb})}}"
                rf"{{{n} + k}} = {mean}",
                hand=1,
            ),
            rf"{s} + {c}k = {mean}({n}) + {mean}k",
            solve,
            MemoLine(
                rf"k = \frac{{{num}}}{{{den}}} = {k}" if den != 1 else rf"k = {k}",
                engine=1,
            ),
        ],
    )


GROUPED_ABSENT_PARTS = (
    PartSpec("cumulative", _grouped_absent_cumulative, default_marks=2),
    PartSpec("n", _grouped_absent_n, default_marks=1),
    PartSpec("below", _grouped_absent_below, default_marks=1),
    PartSpec("k", _grouped_absent_k, default_marks=4),
)


@registers(regression_spread)
def template_regression_spread(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 1: a café's daily maximum
    temperature against the cold (or hot) drinks it sold, then the tips its staff
    received on the same days; the line, a prediction, r and what it says, the mean
    tip, σ, and how many tips lie more than σ below the mean.
    Engine-graded 2 + 1 + 1 + 1 + 1 + 1 + 1 = 8."""
    return ProblemCard(
        instruction=(
            rf"A café recorded, on each of {params['n']} days, the maximum "
            r"temperature $x$ (in °C) and the number of "
            rf"{params['drink']} drinks $y$ it sold. The data are shown below."
        ),
        display_math=params["table_latex"],
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(REGRESSION_SPREAD_PARTS, conv), regression_spread, params, detail
        ),
    )


def _rs_res(p: dict) -> dict:
    return regression_spread_model(p).results()


def _rs_line(p: dict) -> tuple[float, float]:
    """The 2-dp line the memo writes, (A, B)."""
    res = _rs_res(p)
    return _half_up(res["intercept"]), _half_up(res["gradient"])


def _regression_spread_line(p: dict, *, conv: Conventions) -> PartText:
    a, b = _rs_line(p)
    return PartText(
        r"Determine the equation of the least-squares regression line.",
        [
            r"\text{enter the }(x;\ y)\text{ pairs in STAT mode and read off }A,B",
            MemoLine.of(  # a tick each for A and B
                Ticked(rf"A = {conv.dp2tex(a)}", engine=1),
                Ticked(rf",\quad B = {conv.dp2tex(b)}", engine=1),
            ),
            MemoLine(rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}x", hand=1),
        ],
    )


def _regression_spread_predict(p: dict, *, conv: Conventions) -> PartText:
    a, b = _rs_line(p)
    x = p["x_pred"]
    pred = _half_up(sympy.Rational(str(a)) + sympy.Rational(str(b)) * x)
    return PartText(
        rf"Predict the number of {p['drink']} drinks the café would sell on a day "
        rf"with a maximum temperature of {x} °C.",
        [
            MemoLine(
                rf"\hat{{y}} = {conv.dp2tex(a)} {_signed_dp2(b, conv)}({x})", hand=1
            ),
            MemoLine(rf"\hat{{y}} = {conv.dp2tex(pred)}", engine=1),
        ],
    )


def _regression_spread_r(p: dict, *, conv: Conventions) -> PartText:
    r = _rs_res(p)["correlation"]
    return PartText(
        "Write down the correlation coefficient.",
        [MemoLine(rf"r = {conv.num_tex(f'{r:.4f}')}", engine=1)],
    )


def _regression_spread_interpret(p: dict, *, conv: Conventions) -> PartText:
    r = _rs_res(p)["correlation"]
    strength, direction = _rs_res(p)["interpretation"].rsplit(" ", 1)
    edges = [e for e, _ in stats.R_BANDS if abs(r) >= e]
    if edges:
        size = (
            rf"|r| = {conv.num_tex(f'{abs(r):.4f}')} {conv.ge} {conv.num_tex(edges[0])}"
        )
    else:
        size = rf"|r| = {conv.num_tex(f'{abs(r):.4f}')} < {conv.num_tex(0.3)}"
    sign = "r > 0" if r > 0 else "r < 0"
    return PartText(
        "Describe the strength and direction of the relationship between the "
        "maximum temperature and the number of drinks sold "
        "(for example: moderate positive).",
        [
            rf"{size}\;\Rightarrow\;\text{{{strength}}}",
            rf"{sign}\;\Rightarrow\;\text{{{direction}}}",
            MemoLine(rf"\text{{{strength} {direction}}}", engine=1),
        ],
    )


def _tips_list(tips: list[int], conv: Conventions) -> str:
    return "; ".join(f"{conv.currency_text}{t}" for t in tips)


def _regression_spread_mean(p: dict, *, conv: Conventions) -> PartText:
    res = _rs_res(p)
    return PartText(
        "On the same days the café's staff received these tips: "
        f"{_tips_list(p['tips'], conv)}. Calculate the mean tip.",
        [
            MemoLine(
                rf"\sum x = {' + '.join(map(str, p['tips']))} = {sum(p['tips'])}",
                hand=1,
            ),
            MemoLine(
                rf"\bar{{x}} = \dfrac{{\sum x}}{{n}} = \dfrac{{{sum(p['tips'])}}}"
                rf"{{{p['n']}}} " + conv.num_tex(_mean_tex(res["mean_tip"])),
                engine=1,
            ),
        ],
    )


def _regression_spread_sd(p: dict, *, conv: Conventions) -> PartText:
    sd = _rs_res(p)["sd_tip"]
    return PartText(
        "Calculate the standard deviation of the tips.",
        [
            r"\text{enter the tips in STAT mode and read off }\sigma",
            MemoLine(rf"\sigma = {conv.dp2tex(_half_up(sd))}", engine=1),
        ],
    )


def _regression_spread_below(p: dict, *, conv: Conventions) -> PartText:
    res = _rs_res(p)
    tips, sd = p["tips"], res["sd_tip"]
    mean = float(res["mean_tip"])
    m2, s2 = _half_up(res["mean_tip"]), _half_up(sd)
    lo = _half_up(m2 - s2)  # tips are kept 0,05 clear of x̄ − σ, so this counts true
    hits = sorted(t for t in tips if t < mean - sd)
    listed = r";\ ".join(map(str, hits)) if hits else r"\text{none}"
    return PartText(
        "On how many days were the tips more than one standard deviation below "
        "the mean?",
        [
            MemoLine(
                rf"\bar{{x}} - \sigma = {conv.dp2tex(m2)} - {conv.dp2tex(s2)} ="
                rf" {conv.dp2tex(lo)}",
                hand=1,
            ),
            rf"\text{{tips below }}{conv.dp2tex(lo)}:\ {listed}",
            MemoLine(rf"\text{{number of days}} = {int(res['count_below'])}", engine=1),
        ],
    )


REGRESSION_SPREAD_PARTS = (
    PartSpec("line", _regression_spread_line, default_marks=3),
    PartSpec("predict", _regression_spread_predict, default_marks=2),
    PartSpec("r", _regression_spread_r, default_marks=1),
    PartSpec("interpret", _regression_spread_interpret, default_marks=1),
    PartSpec("mean", _regression_spread_mean, default_marks=2),
    PartSpec("sd", _regression_spread_sd, default_marks=1),
    PartSpec("below", _regression_spread_below, default_marks=2),
)


@registers(regression_depreciation)
def template_regression_depreciation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 1: n second-hand vehicles of one
    model, each one's age against its asking price; the line, a prediction, r and
    whether that prediction is valid, and the average yearly decrease in price.
    Engine-graded 2 + 1 + 2 + 1 = 6."""
    return ProblemCard(
        instruction=(
            rf"A website lists {params['n']} second-hand {params['vehicle']} of the "
            r"same model. The table gives the age $x$ of each one (in years) and "
            r"its asking price $y$ (in rand)."
        ),
        display_math=_age_price_table(params["xs"], params["ys"], conv),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(REGRESSION_DEPRECIATION_PARTS, conv),
            regression_depreciation,
            params,
            detail,
        ),
    )


def _thousands(y: int, conv: Conventions) -> str:
    return f"{y:,}".replace(",", conv.group_tex)


def _age_price_table(xs: list[int], ys: list[int], conv: Conventions) -> str:
    """Age against price as two column pairs side by side in one array (12 → 6 +
    6, 11 → 6 + 5), so the rows stay few, line up, and a six-figure price fits a
    cell."""
    half = -(-len(xs) // 2)
    cells = [f"{x} & {_thousands(y, conv)}" for x, y in zip(xs, ys)]
    left, right = cells[:half], cells[half:] + ["&"] * (2 * half - len(cells))
    head = r"\text{age } x & \text{price } y\text{ (R)}"
    body = r" \\ ".join(f"{a} & & {b}" for a, b in zip(left, right))
    return (
        r"\begin{array}{c|rcc|r}"
        + head
        + r" & \qquad & "
        + head
        + r" \\ \hline "
        + body
        + r"\end{array}"
    )


def _rd_res(p: dict) -> dict:
    return regression_depreciation_model(p).results()


def _rd_line(p: dict) -> tuple[float, float]:
    """The 2-dp line the memo writes, (A, B)."""
    res = _rd_res(p)
    return _half_up(res["intercept"]), _half_up(res["gradient"])


def _money(x: float, conv: Conventions) -> str:
    r"""A 2-dp amount in rand as the memo writes it inside a sum: 331\,397{,}20."""
    return f"{x:,.2f}".replace(",", conv.group_tex).replace(".", conv.decimal_tex)


def _regression_depreciation_line(p: dict, *, conv: Conventions) -> PartText:
    a, b = _rd_line(p)
    return PartText(
        r"Determine the equation of the least-squares regression line.",
        [
            r"\text{enter the }(x;\ y)\text{ pairs in STAT mode and read off }A,B",
            MemoLine.of(  # a tick each for A and B
                Ticked(rf"A = {_money(a, conv)}", engine=1),
                Ticked(rf",\quad B = -{_money(-b, conv)}", engine=1),
            ),
            MemoLine(rf"\hat{{y}} = {_money(a, conv)} - {_money(-b, conv)}x", hand=1),
        ],
    )


def _regression_depreciation_predict(p: dict, *, conv: Conventions) -> PartText:
    a, b = _rd_line(p)
    x = p["x_pred"]
    pred = _half_up(sympy.Rational(str(a)) + sympy.Rational(str(b)) * x)
    return PartText(
        rf"Predict the asking price of one of these {p['vehicle']} that is {x} years "
        "old.",
        [
            MemoLine(
                rf"\hat{{y}} = {_money(a, conv)} - {_money(-b, conv)}({x})", hand=1
            ),
            MemoLine(rf"\hat{{y}} = {conv.currency_tex}{_money(pred, conv)}", engine=1),
        ],
    )


def _regression_depreciation_valid(p: dict, *, conv: Conventions) -> PartText:
    res = _rd_res(p)
    r, verdict = res["correlation"], res["validity"]
    size = conv.num_tex(f"{abs(r):.4f}")
    if verdict == "valid":
        why = [
            rf"|r| = {size} {conv.ge} {conv.num_tex(0.7)}:\ "
            r"\text{a strong correlation}",
            MemoLine(
                r"\text{the points lie close to the line, so the prediction is valid}",
                engine=1,
            ),
        ]
    else:
        why = [
            rf"|r| = {size} < {conv.num_tex(0.5)}:\ \text{{a weak correlation}}",
            MemoLine(
                r"\text{the points are scattered far from the line, so the prediction "
                r"is not valid}",
                engine=1,
            ),
        ]
    return PartText(
        "Write down the correlation coefficient, and use it to decide whether the "
        "prediction above is valid. (Answer valid or not valid.)",
        [MemoLine(rf"r = {conv.num_tex(f'{r:.4f}')}", engine=1), *why],
    )


def _regression_depreciation_decrease(p: dict, *, conv: Conventions) -> PartText:
    _, b = _rd_line(p)
    return PartText(
        "Use the regression line to write down the average yearly decrease in the "
        f"asking price of these {p['vehicle']}.",
        [
            rf"B = -{_money(-b, conv)}:\ \text{{each year of age lowers }}\hat{{y}}"
            rf"\text{{ by }}{_money(-b, conv)}",
            MemoLine(
                rf"\text{{average yearly decrease}} ="
                rf" {conv.currency_tex}{_money(-b, conv)}",
                engine=1,
            ),
        ],
    )


REGRESSION_DEPRECIATION_PARTS = (
    PartSpec("line", _regression_depreciation_line, default_marks=3),
    PartSpec("predict", _regression_depreciation_predict, default_marks=2),
    PartSpec("valid", _regression_depreciation_valid, default_marks=2),
    PartSpec("decrease", _regression_depreciation_decrease, default_marks=1),
)


@registers(cumulative_skew_missing)
def template_cumulative_skew_missing(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 2: a cumulative frequency table
    of times, then n quiz scores with one withheld; the total, a count between two
    boundaries, the histogram (hand-marked; the memo draws it), the skew, and the
    scores outside one σ. Engine-graded 1 + 1 + 0 + 1 + 3 = 6."""
    return ProblemCard(
        instruction=(
            "The cumulative frequency table below shows the time (in minutes) that "
            f"a group of {params['context'].split(' ', 1)[0]} "
            f"{params['context'].split(' ', 1)[1]}."
        ),
        display_math=_cum_table_latex(params, conv),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CUMULATIVE_SKEW_MISSING_PARTS, conv),
            cumulative_skew_missing,
            params,
            detail,
        ),
    )


def _cum_label(lo: int, hi: int, conv: Conventions) -> str:
    return rf"{lo} < t {conv.le} {hi}"


def _cum_table_latex(p: dict, conv: Conventions) -> str:
    rows = [rf"{_cum_label(0, hi, conv)} & {c}" for hi, c in zip(p["uppers"], p["cum"])]
    return (
        r"\begin{array}{c|c}\text{time } t\text{ (minutes)} & "
        r"\text{cumulative frequency} \\ \hline " + r" \\ ".join(rows) + r"\end{array}"
    )


def _csm_res(p: dict) -> dict:
    return cumulative_skew_missing_model(p).results()


def _csm_total(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "How many people are represented in the table?",
        [
            MemoLine(rf"\text{{the last running total: }} n = {p['total']}", engine=1),
        ],
    )


def _csm_between(p: dict, *, conv: Conventions) -> PartText:
    lo, hi = p["between_lo"], p["between_hi"]
    cum = dict(zip(p["uppers"], p["cum"]))
    return PartText(
        f"How many of them took more than {lo} minutes and up to {hi} minutes?",
        [
            MemoLine(rf"\text{{number}} = {cum[hi]} - {cum[lo]}", hand=1),
            MemoLine(rf"= {_csm_res(p)['between']}", engine=1),
        ],
    )


def _histogram_svg(bounds: list[int], freqs: list[int]) -> str:
    """The memo's histogram: one bar per class at its frequency, no gaps."""
    top = max(freqs)
    step = 5 if top <= 40 else 10
    y_max = (top // step + 1) * step
    items = [
        Polyline(((lo, 0), (lo, f), (hi, f), (hi, 0)), width=1.6)
        for (lo, hi), f in zip(zip(bounds, bounds[1:]), freqs)
    ]
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=bounds[-1] + bounds[1] // 2,
            y_min=0,
            y_max=y_max,
            items=tuple(items),
            x_ticks=tuple(bounds),
            y_ticks=tuple(range(0, y_max + 1, step)),
            x_label="t (minutes)",
            y_label="frequency",
        ),
        width=380,
        height=260,
    )


def _csm_histogram(p: dict, *, conv: Conventions) -> PartText:
    freqs = _csm_res(p)["freqs"]
    b = p["bounds"]
    diffs = [
        rf"{c} - {prev} = {f}" if prev else rf"{c}"
        for prev, c, f in zip([0, *p["cum"][:-1]], p["cum"], freqs)
    ]
    cut = 3
    return PartText(
        "Draw a histogram to represent the information in the table.",
        [
            r"\text{frequencies: differences of the running totals}",
            MemoLine(r";\ ".join(diffs[:cut]), hand=1),  # two frequencies right
            MemoLine(r";\ ".join(diffs[cut:]), hand=1),  # all of them
            r"\text{bars on }"
            + r",\ ".join(_cum_label(lo, hi, conv) for lo, hi in zip(b[:3], b[1:4]))
            + r",\ \ldots",
            MemoLine(
                r"\text{heights }" + r";\ ".join(map(str, freqs)) + r"\text{, no gaps}",
                hand=1,
            ),
        ],
        memo_svg=_histogram_svg(b, freqs),
    )


def _csm_skew(p: dict, *, conv: Conventions) -> PartText:
    b, f = p["bounds"], _csm_res(p)["freqs"]
    skew = _csm_res(p)["skew"]
    mean = stats.grouped_mean(b, f)
    median = stats.grouped_median(b, f)
    if skew == "symmetric":
        steps = [
            r"\text{the frequencies mirror about the middle class: }"
            + r";\ ".join(map(str, f)),
            # the middle class's midpoint: whole, or a half when w is odd
            r"\text{mean} = \text{median} = "
            + (str(int(mean)) if mean == int(mean) else f"{float(mean):.1f}").replace(
                ".", conv.decimal_tex
            ),
        ]
    else:
        side = "right" if skew.startswith("positively") else "left"
        rel = ">" if side == "right" else "<"
        steps = [
            rf"\text{{the bars tail off to the {side}}}",
            rf"\text{{mean}} \approx {conv.dp2tex(_half_up(mean))} {rel} "
            rf"\text{{median}} \approx {conv.dp2tex(_half_up(median))}",
        ]
    return PartText(
        "Comment on the skewness of the data. (Answer positively skewed, "
        "negatively skewed or symmetric.)",
        [*steps, MemoLine(rf"\text{{{skew}}}", engine=1)],
    )


def _csm_outside(p: dict, *, conv: Conventions) -> PartText:
    res = _csm_res(p)
    n, m = p["n_scores"], p["mean_given"]
    shown, x = p["shown"], int(res["missing"])
    sd = _half_up(res["sd"])
    lo, hi = _half_up(m - sd), _half_up(m + sd)
    hits = sorted(v for v in res["scores"] if (v - m) ** 2 > res["variance"])
    listed = r";\ ".join(map(str, hits)) if hits else r"\text{none}"
    return PartText(
        f"A team of {n} learners took part in a quiz. On average, each learner "
        f"scored {m} points. The scores of {n - 1} of the learners are: "
        f"{'; '.join(map(str, shown))}. How many of the learners' scores lie "
        "outside one standard deviation of the mean?",
        [
            MemoLine(
                rf"\dfrac{{{' + '.join(map(str, shown))} + x}}{{{n}}} = {m}", hand=1
            ),
            MemoLine(rf"x + {sum(shown)} = {n * m}\;\Rightarrow\; x = {x}", engine=1),
            MemoLine(rf"\sigma = {conv.dp2tex(sd)}", engine=1),
            MemoLine(
                rf"(\bar{{x}} - \sigma;\ \bar{{x}} + \sigma) = ({conv.dp2tex(lo)};\ "
                rf"{conv.dp2tex(hi)})",
                hand=1,
            ),
            rf"\text{{outside: }}{listed}",
            MemoLine(rf"\text{{number of scores}} = {int(res['outside'])}", engine=1),
        ],
    )


CUMULATIVE_SKEW_MISSING_PARTS = (
    PartSpec("total", _csm_total, default_marks=1, suffix="1.1"),
    PartSpec("between", _csm_between, default_marks=2, suffix="1.2"),
    PartSpec("histogram", _csm_histogram, default_marks=3, suffix="1.3"),
    PartSpec("skew", _csm_skew, default_marks=1, suffix="1.4"),
    PartSpec("outside", _csm_outside, default_marks=5, suffix="2"),
)


@registers(grouped_mean_estimate)
def template_grouped_mean_estimate(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P4 12: the heights of 100
    students grouped in four classes of unequal width; an estimate of the mean
    (see ``content/problems/grouped_mean_estimate.py``)."""
    bounds, freqs = params["bounds"], params["freqs"]
    mids = [_dec_exact(m, conv) for m in mid_values(bounds)]
    sum_fx = _dec_exact(params["sum_fx"], conv)
    # one row per class: a row per column overflows the A4 print width
    rows = r" \\ ".join(
        rf"{a} < h {conv.le} {b} & {f}" for a, b, f in zip(bounds, bounds[1:], freqs)
    )
    products = " + ".join(f"{f}({m})" for f, m in zip(freqs, mids))
    full = [
        MemoLine(r"\text{mid-values } " + r",\ ".join(mids), engine=1),
        MemoLine(rf"\Sigma f x = {products} = {sum_fx}", engine=1),
        MemoLine(rf"\bar{{h}} = {sum_fx} \div {sum(freqs)}", engine=1),
        MemoLine(rf"= {_dec_exact(params['mean'], conv)}\ \text{{cm}}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            f"The table groups the heights, $h$ cm, of {sum(freqs)} students. "
            "Calculate an estimate of their mean height."
        ),
        display_math=(
            r"\begin{array}{c|c}\text{height } (h\text{ cm}) & \text{frequency}"
            r" \\ \hline " + rows + r"\end{array}"
        ),
        worked_steps=full if detail == "full" else full[-2:],
    )
