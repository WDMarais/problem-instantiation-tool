"""
Steps on data, as an op catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

One-variable data is a sorted list of whole values. The mean and the population
variance (÷ n, the DBE convention) are exact; σ is the calculator's value, to 4 dp,
as the problems store it. The quartiles follow the SA convention: Q₁ and Q₃ are the
medians of the lower and upper n // 2 values, the overall median left out of both
halves when n is odd. An op takes a move's resolved inputs as keyword arguments and
returns one value per result.
"""

from __future__ import annotations

from collections import Counter
from decimal import ROUND_HALF_UP, Decimal

import sympy

from problem_instantiation_tool.model import Op

_x = sympy.Symbol("x")


class NoUniqueModeError(ValueError):
    """Two or more values share the highest frequency, so there is no one mode."""


class NoDirectionError(ValueError):
    """``describe_r`` was given r = 0, which is neither positive nor negative."""


class NotOneSolutionError(ValueError):
    """``solve_for_x`` found no solution, or more than one."""


class UnknownDirectionError(ValueError):
    """A count or a change named a direction or kind the op doesn't know."""


# ── one-variable data ───────────────────────────────────────────────────────────


def mean(data) -> sympy.Rational:
    """x̄ = Σx / n, exact."""
    return sympy.Rational(sum(data), len(data))


def variance(data, centre) -> sympy.Rational:
    """The population variance Σ(x − x̄)² / n, exact."""
    return sum((x - centre) ** 2 for x in data) / len(data)


def calculator_sd(var) -> float:
    """σ = √variance, as the calculator gives it, to 4 dp."""
    return round(float(sympy.sqrt(var)), 4)


def count_within(data, centre, var) -> int:
    """How many values lie within one σ of the mean, |x − x̄| ≤ σ, decided exactly
    as (x − x̄)² ≤ σ²."""
    return sum(1 for x in data if (x - centre) ** 2 <= var)


def median(data) -> sympy.Basic:
    """The middle value of sorted data, or the mean of the middle two."""
    m = len(data)
    if m % 2 == 1:
        return sympy.Integer(data[m // 2])
    return sympy.Rational(data[m // 2 - 1] + data[m // 2], 2)


def lower_half(data) -> tuple:
    """The lower n // 2 values (the median left out when n is odd)."""
    return tuple(data[: len(data) // 2])


def upper_half(data) -> tuple:
    """The upper n // 2 values (the median left out when n is odd)."""
    return tuple(data[(len(data) + 1) // 2 :])


def mode(data) -> sympy.Integer:
    """The one most frequent value."""
    top = Counter(data).most_common(2)
    if len(top) < 2 or top[0][1] == top[1][1]:
        raise NoUniqueModeError(f"{list(data)} has no single most frequent value")
    return sympy.Integer(top[0][0])


def data_range(data) -> sympy.Integer:
    """Largest − smallest."""
    return sympy.Integer(max(data) - min(data))


def pct_above(data, bound) -> float:
    """The percentage of values strictly above ``bound``."""
    return sum(1 for x in data if x > float(bound)) / len(data) * 100


def count_beyond(data, centre, var, direction) -> sympy.Integer:
    """How many values lie more than one σ above the mean ("above"), more than one σ
    below it ("below"), or within one σ ("within"), decided exactly by comparing
    (x − x̄)² with σ²."""
    if direction == "above":
        k = sum(1 for x in data if x > centre and (x - centre) ** 2 > var)
    elif direction == "below":
        k = sum(1 for x in data if x < centre and (x - centre) ** 2 > var)
    elif direction == "within":
        k = count_within(data, centre, var)
    elif direction == "outside":
        k = sum(1 for x in data if (x - centre) ** 2 > var)
    else:
        raise UnknownDirectionError(f"no count in the direction {direction!r}")
    return sympy.Integer(k)


# ── two-variable data ───────────────────────────────────────────────────────────


def least_squares(xs, ys) -> tuple[sympy.Rational, sympy.Rational]:
    """The least-squares line ŷ = A + Bx: B = Sxy / Sxx, A = ȳ − Bx̄, exact."""
    xbar, ybar = mean(xs), mean(ys)
    sxx = sum((x - xbar) ** 2 for x in xs)
    sxy = sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys))
    b = sxy / sxx
    return ybar - b * xbar, b


def correlation(xs, ys) -> float:
    """r = Sxy / √(Sxx·Syy), as the calculator gives it, to 4 dp."""
    xbar, ybar = mean(xs), mean(ys)
    sxx = sum((x - xbar) ** 2 for x in xs)
    syy = sum((y - ybar) ** 2 for y in ys)
    sxy = sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys))
    return round(float(sxy / sympy.sqrt(sxx * syy)), 4)


def predict(a, b, at) -> sympy.Rational:
    """ŷ = A + B·x at the given x."""
    return a + b * at


R_BANDS = ((0.9, "very strong"), (0.7, "strong"), (0.5, "moderate"), (0.3, "weak"))


def describe_r(r) -> str:
    """The strength and direction r describes: |r| from 0,9 very strong, from 0,7
    strong, from 0,5 moderate, from 0,3 weak, else very weak; then positive or
    negative. Raises NoDirectionError at r = 0."""
    if r == 0:
        raise NoDirectionError("r = 0 has no direction")
    strength = next((name for edge, name in R_BANDS if abs(r) >= edge), "very weak")
    return f"{strength} {'positive' if r > 0 else 'negative'}"


VALID_FROM, INVALID_BELOW = 0.7, 0.5


class UnclearValidityError(ValueError):
    """``prediction_validity`` was given a moderate r (0,5 ≤ |r| < 0,7), which
    neither clearly supports nor clearly undermines a prediction."""


def prediction_validity(r) -> str:
    """Whether a prediction inside the data's range can be trusted, read off r: a
    strong correlation (|r| ≥ 0,7) puts the points close to the line, so "valid";
    a weak one (|r| < 0,5) does not, so "not valid". Raises UnclearValidityError
    between the two."""
    if abs(r) >= VALID_FROM:
        return "valid"
    if abs(r) < INVALID_BELOW:
        return "not valid"
    raise UnclearValidityError(f"r = {r} is moderate: the verdict is unclear")


def to_2dp(value) -> sympy.Rational:
    """A value as the memo writes it, to 2 dp, a half rounded away from zero (as
    the calculator does: −0,585 → −0,59)."""
    exact = Decimal(int(value.p)) / Decimal(int(value.q))
    return sympy.Rational(str(exact.quantize(Decimal("0.01"), ROUND_HALF_UP)))


def round_up(value) -> sympy.Integer:
    """The least whole number at or above ``value`` (a minimum is met only by
    reaching it)."""
    return sympy.ceiling(value)


def furthest_below(xs, ys, a, b) -> tuple[int, int]:
    """The point (x; y) that falls furthest below the line ŷ = A + Bx."""
    return max(zip(xs, ys), key=lambda pt: a + b * pt[0] - pt[1])


_SD_EFFECT = {
    "add": "stay the same",
    "subtract": "stay the same",
    "multiply": "increase",
    "divide": "decrease",
}


def sd_effect(kind) -> str:
    """What changing every value that way does to σ: adding or subtracting a
    constant leaves every deviation as it was; scaling scales them."""
    if kind not in _SD_EFFECT:
        raise UnknownDirectionError(f"no effect known for changing every y by {kind}")
    return _SD_EFFECT[kind]


# ── grouped data ────────────────────────────────────────────────────────────────


def monotone_cubic(points: list[tuple[float, float]]):
    """f(x) through `points` (x strictly increasing, y non-decreasing): the
    Fritsch–Carlson monotone cubic Hermite interpolant. Raises ValueError outside
    [x₀; xₙ]."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    h = [xs[k + 1] - xs[k] for k in range(n - 1)]
    d = [(ys[k + 1] - ys[k]) / h[k] for k in range(n - 1)]
    m = [d[0]] + [
        (d[k - 1] + d[k]) / 2 if d[k - 1] * d[k] > 0 else 0.0 for k in range(1, n - 1)
    ]
    m.append(d[-1])
    for k in range(n - 1):
        if d[k] == 0:
            m[k] = m[k + 1] = 0.0
            continue
        a, b = m[k] / d[k], m[k + 1] / d[k]
        s = a * a + b * b
        if s > 9:
            tau = 3 / s**0.5
            m[k], m[k + 1] = tau * a * d[k], tau * b * d[k]

    def f(x: float) -> float:
        if not xs[0] <= x <= xs[-1]:
            raise ValueError(f"{x} is outside the ogive's [{xs[0]}; {xs[-1]}]")
        k = max(i for i in range(n - 1) if xs[i] <= x) if x < xs[-1] else n - 2
        t = (x - xs[k]) / h[k]
        h00 = 2 * t**3 - 3 * t**2 + 1
        h10 = t**3 - 2 * t**2 + t
        h01 = -2 * t**3 + 3 * t**2
        h11 = t**3 - t**2
        return h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1]

    return f


def read_x(f, y: float, lo: float, hi: float) -> float:
    """The x where the increasing curve f reaches y, by bisection on [lo; hi]."""
    if not f(lo) <= y <= f(hi):
        raise ValueError(f"{y} is not between f({lo}) and f({hi})")
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) < y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _only(labels, freqs, pick) -> str:
    target = pick(freqs)
    if freqs.count(target) != 1:
        raise NoUniqueModeError(f"{list(freqs)}: {target} is not one class's alone")
    return labels[freqs.index(target)]


def modal_class(labels, freqs) -> str:
    """The class with the largest frequency."""
    return _only(labels, freqs, max)


def least_frequent_class(labels, freqs) -> str:
    """The class with the smallest frequency."""
    return _only(labels, freqs, min)


def cumulative(freqs) -> list[int]:
    """The cumulative frequency column: the running totals."""
    out, run = [], 0
    for f in freqs:
        run += f
        out.append(run)
    return out


def halves(values) -> tuple[tuple, tuple]:
    """A column split into its first len // 2 entries and the rest."""
    half = len(values) // 2
    return tuple(values[:half]), tuple(values[half:])


def percentile_class(labels, cum, pct) -> str:
    """The class holding the pct-th percentile: the first whose running total
    reaches pct% of n."""
    pos = pct / 100 * cum[-1]
    return labels[next(i for i, c in enumerate(cum) if c >= pos)]


def pie_angle(freq, total) -> int:
    """A class's sector in a pie chart, to the nearest degree."""
    return round(freq / total * 360)


def ogive_points(bounds, cum) -> list[tuple[int, int]]:
    """Grounded at the lowest boundary, then each upper boundary with its running
    total."""
    return [(bounds[0], 0)] + list(zip(bounds[1:], cum))


def ogive_median(points) -> float:
    """The median read off the smooth curve through the ogive's points at n / 2,
    to 1 dp."""
    curve = monotone_cubic(points)
    return round(read_x(curve, points[-1][1] / 2, points[0][0], points[-1][0]), 1)


def ogive_read(points, share) -> float:
    """The x where the smooth curve through the ogive's points reaches ``share``
    of n (¼ for Q₁, ½ for the median, ¾ for Q₃), to 1 dp."""
    curve = monotone_cubic(points)
    y = float(share * points[-1][1])
    return round(read_x(curve, y, points[0][0], points[-1][0]), 1)


def ogive_read_y(points, at) -> float:
    """The cumulative frequency the smooth curve through the ogive's points gives
    at x = ``at``, to 1 dp."""
    return round(monotone_cubic(points)(at), 1)


def percent(part, total) -> sympy.Rational:
    """``part`` as a percentage of ``total``, exact."""
    return sympy.Rational(100 * part, total)


def known_sum_f(freqs) -> int:
    """Σf over the classes whose frequency is given (the unknown is None)."""
    return sum(f for f in freqs if f is not None)


def known_sum_fx(mids, freqs) -> int:
    """Σf·x over the classes whose frequency is given, x the class midpoint."""
    return sum(f * m for m, f in zip(mids, freqs) if f is not None)


def unknown_midpoint(mids, freqs):
    """The midpoint of the one class whose frequency is unknown."""
    (m,) = [m for m, f in zip(mids, freqs) if f is None]
    return m


def frequency_from_mean(sum_f, sum_fx, at, mean) -> sympy.Rational:
    """k in (Σfx + at·k) / (Σf + k) = mean: (at − mean)·k = mean·Σf − Σfx."""
    if at == mean:
        raise NotOneSolutionError(f"the unknown class's midpoint {at} is the mean")
    return sympy.Rational(mean * sum_f - sum_fx, at - mean)


def split_midpoint(mid_a, mid_b) -> sympy.Rational:
    """Where an unknown k split evenly between two classes counts in Σfx: half at
    each midpoint is all of k at their average."""
    return sympy.Rational(mid_a + mid_b, 2)


def count_below(uppers, cum, at) -> int:
    """How many fall below the class boundary ``at``: the running total of the
    class that ends there."""
    return cum[list(uppers).index(at)]


def frequencies(cum) -> list[int]:
    """The class frequencies back out of a cumulative column: the differences of
    the running totals."""
    return [c - b for b, c in zip([0, *cum[:-1]], cum)]


def count_between(uppers, cum, lo, hi) -> int:
    """How many lie above the boundary ``lo`` and up to ``hi``: the running total
    at ``hi`` less the one at ``lo``."""
    uppers = list(uppers)
    return cum[uppers.index(hi)] - cum[uppers.index(lo)]


def grouped_mean(bounds, freqs) -> sympy.Rational:
    """The estimated mean Σf·x / Σf, x each class's midpoint, exact."""
    mids = [sympy.Rational(a + b, 2) for a, b in zip(bounds, bounds[1:])]
    return sum(f * m for f, m in zip(freqs, mids)) / sum(freqs)


def grouped_median(bounds, freqs) -> sympy.Rational:
    """The estimated median, by linear interpolation inside the class holding the
    (n/2)-th value, exact."""
    half = sympy.Rational(sum(freqs), 2)
    below = 0
    for (lo, hi), f in zip(zip(bounds, bounds[1:]), freqs):
        if below + f >= half:
            return lo + (half - below) / f * (hi - lo)
        below += f
    raise NotOneSolutionError(f"no class holds the median of {list(freqs)}")


SKEWS = ("positively skewed", "negatively skewed", "symmetric")


def grouped_skew(bounds, freqs) -> str:
    """The skewness the grouped data show, from where the mean sits against the
    median: pulled above it by a tail to the right, "positively skewed"; below it,
    "negatively skewed"; on it, "symmetric"."""
    gap = grouped_mean(bounds, freqs) - grouped_median(bounds, freqs)
    return SKEWS[0] if gap > 0 else SKEWS[1] if gap < 0 else SKEWS[2]


def missing_value(known, n, mean) -> sympy.Integer:
    """The one value left out of a list of n with the stated mean: n·x̄ − Σ(rest)."""
    return sympy.Integer(n * mean - sum(known))


# ── a split at a threshold, and a percentage increase on each side ─────────────


def below(data, threshold) -> tuple:
    """The values under the threshold."""
    return tuple(x for x in data if x < threshold)


def at_or_above(data, threshold) -> tuple:
    """The values equal to or over the threshold."""
    return tuple(x for x in data if x >= threshold)


def increase(amount, pct) -> sympy.Rational:
    """``amount`` after a ``pct``% increase, exact."""
    return amount * (1 + sympy.Rational(pct, 100))


def to_cents(amount) -> float:
    """An amount of money as it is written down, to the cent."""
    return round(float(amount), 2)


def unknown_increase(fixed, base, n, new_mean) -> sympy.Rational:
    """k in (fixed + base·(1 + k/100)) / n = new mean: the % increase on ``base``
    that brings the mean to ``new_mean``."""
    k = sympy.Symbol("k")
    rate = sympy.Rational(str(new_mean))
    fixed = sympy.Rational(str(fixed))
    (sol,) = sympy.solve((fixed + base * (1 + k / 100)) / n - rate, k)
    return sol


def whole(value) -> int:
    """A value rounded to the nearest whole number (a percentage read from a mean
    given to the cent)."""
    return int(sympy.floor(value + sympy.Rational(1, 2)))


# ── a box-and-whisker diagram in x ──────────────────────────────────────────────


def solve_for_x(lhs, rhs) -> sympy.Rational:
    """The one x with lhs = rhs."""
    sols = sympy.solve(sympy.sympify(lhs) - rhs, _x)
    if len(sols) != 1:
        raise NotOneSolutionError(f"{lhs} = {rhs} has {len(sols)} solutions")
    return sols[0]


def evaluate(expr, at):
    """An expression in x at the given x (a number is itself)."""
    expr = sympy.sympify(expr)
    return expr.subs(_x, at) if expr.free_symbols else expr


OPS: dict[str, Op] = {
    "mean": lambda data: (mean(data),),
    "variance": lambda data, centre: (variance(data, centre),),
    "calculator_sd": lambda var: (calculator_sd(var),),
    "count_within": lambda data, centre, var: (count_within(data, centre, var),),
    "median": lambda data: (median(data),),
    "lower_half": lambda data: (lower_half(data),),
    "upper_half": lambda data: (upper_half(data),),
    "mode": lambda data: (mode(data),),
    "data_range": lambda data: (data_range(data),),
    "pct_above": lambda data, bound: (pct_above(data, bound),),
    "count_beyond": lambda data, centre, var, direction: (
        count_beyond(data, centre, var, direction),
    ),
    "least_squares": lambda xs, ys: least_squares(xs, ys),
    "correlation": lambda xs, ys: (correlation(xs, ys),),
    "predict": lambda a, b, at: (predict(a, b, at),),
    "sd_effect": lambda kind: (sd_effect(kind),),
    "describe_r": lambda r: (describe_r(r),),
    "prediction_validity": lambda r: (prediction_validity(r),),
    "decrease_per_unit": lambda b: (to_2dp(-b),),
    "to_2dp": lambda value: (to_2dp(value),),
    "round_up": lambda value: (round_up(value),),
    "furthest_below": lambda xs, ys, a, b: furthest_below(xs, ys, a, b),
    "modal_class": lambda labels, freqs: (modal_class(labels, freqs),),
    "least_frequent_class": lambda labels, freqs: (
        least_frequent_class(labels, freqs),
    ),
    "largest": lambda values: (max(values),),
    "cumulative": lambda freqs: (cumulative(freqs),),
    "halves": lambda values: halves(values),
    "percentile_class": lambda labels, cum, pct: (percentile_class(labels, cum, pct),),
    "pie_angle": lambda freq, total: (pie_angle(freq, total),),
    "ogive_points": lambda bounds, cum: (ogive_points(bounds, cum),),
    "ogive_median": lambda points: (ogive_median(points),),
    "ogive_read": lambda points, share: (ogive_read(points, share),),
    "ogive_read_y": lambda points, at: (ogive_read_y(points, at),),
    "percent": lambda part, total: (percent(part, total),),
    "known_sum_f": lambda freqs: (known_sum_f(freqs),),
    "known_sum_fx": lambda mids, freqs: (known_sum_fx(mids, freqs),),
    "unknown_midpoint": lambda mids, freqs: (unknown_midpoint(mids, freqs),),
    "frequency_from_mean": lambda sum_f, sum_fx, at, mean: (
        frequency_from_mean(sum_f, sum_fx, at, mean),
    ),
    "split_midpoint": lambda mid_a, mid_b: (split_midpoint(mid_a, mid_b),),
    "count_below": lambda uppers, cum, at: (count_below(uppers, cum, at),),
    "frequencies": lambda cum: (frequencies(cum),),
    "count_between": lambda uppers, cum, lo, hi: (count_between(uppers, cum, lo, hi),),
    "grouped_skew": lambda bounds, freqs: (grouped_skew(bounds, freqs),),
    "missing_value": lambda known, n, mean: (missing_value(known, n, mean),),
    "include": lambda values, value: ([*values, value],),
    "below": lambda data, threshold: (below(data, threshold),),
    "at_or_above": lambda data, threshold: (at_or_above(data, threshold),),
    "count": lambda values: (len(values),),
    "total": lambda values: (sum(values),),
    "increase": lambda amount, pct: (increase(amount, pct),),
    "to_cents": lambda amount: (to_cents(amount),),
    "unknown_increase": lambda fixed, base, n, new_mean: (
        unknown_increase(fixed, base, n, new_mean),
    ),
    "whole": lambda value: (whole(value),),
    "solve_for_x": lambda lhs, rhs: (solve_for_x(lhs, rhs),),
    "evaluate": lambda expr, at: (evaluate(expr, at),),
    "difference": lambda a, b: (a - b,),
}
