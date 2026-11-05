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

import sympy

from problem_instantiation_tool.model import Op

_x = sympy.Symbol("x")


class NoUniqueModeError(ValueError):
    """Two or more values share the highest frequency, so there is no one mode."""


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
