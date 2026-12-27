"""
Steps on a cubic (and on the derivatives taken from it), as an op catalogue (``OPS``)
the problem models' moves name (``problem_instantiation_tool.model``).

A function is an expression in one letter: x for a graph, t for a model in time
(displacement, volume). Differentiating, solving and evaluating work in whichever
letter the expression uses, so one catalogue serves both. A function the graph only
shows (its turning points and which way it opens, not its equation) is stood in for
by a *shape*: an expression with the same zeros and signs as f′ (or f″), enough
for every "where is f′ < 0" kind of ask. A cubic multiplied out is held as its four
coefficients, since as an expression the brackets it came from would equal it
(``content.steps.terms``). An op takes a move's resolved inputs as
keyword arguments and returns one value per result.
"""

from __future__ import annotations

import sympy

from content.steps.terms import coefficients, polynomial
from problem_instantiation_tool.model import Op

_x = sympy.Symbol("x")


class NoVariableError(ValueError):
    """The step needs the function's letter, but the expression has no free symbol
    or more than one."""


class NotOneRootError(ValueError):
    """``only_zero`` or ``zero_between`` found no root, or more than one, where the
    step needs exactly one (``in_order``: not exactly two; ``only_positive``: not
    exactly one positive)."""


class FlatSecondDerivativeError(ValueError):
    """f″ is zero at the point, so neither the concavity there nor the
    second-derivative test for a turning point is decided by it."""


class NotOnSideError(ValueError):
    """``root_on_side`` found no root, or more than one, on the named side."""


def _var(f) -> sympy.Symbol:
    free = sympy.sympify(f).free_symbols
    if len(free) != 1:
        raise NoVariableError(f"{f} is not a function of one letter")
    (v,) = free
    return v


def derivative(f, letter: sympy.Symbol | None = None) -> sympy.Expr:
    """f′, expanded. f is an expression, or its coefficients (highest power first)
    with the ``letter`` they are of."""
    if letter is not None:
        return sympy.diff(polynomial(f, letter), letter)
    return sympy.expand(sympy.diff(f, _var(f)))


def expand(f) -> tuple[sympy.Expr, ...]:
    """f multiplied out: its coefficients, from the cube down to the constant."""
    return coefficients(f, _var(f), 3)


def evaluate(f, at) -> sympy.Expr:
    """f at the given value of its letter (a constant f is that constant)."""
    f = sympy.sympify(f)
    if not f.free_symbols:
        return f
    return f.subs(_var(f), at)


def zeros(f) -> frozenset:
    """Every real zero of f."""
    v = _var(f)
    return frozenset(r for r in sympy.solve(f, v) if r.is_real)


def only_zero(f) -> sympy.Expr:
    """The one real zero of f (f″ of a cubic, a(t) of a cubic motion)."""
    roots = zeros(f)
    if len(roots) != 1:
        raise NotOneRootError(f"{f} has {len(roots)} real zeros, not one")
    (root,) = roots
    return root


def zero_between(f, low, high) -> sympy.Expr:
    """The one zero of f strictly between ``low`` and ``high``: the turning point
    inside an interval, rejecting the ends."""
    inside = [r for r in zeros(f) if low < r < high]
    if len(inside) != 1:
        raise NotOneRootError(f"{f} has {len(inside)} zeros in ({low}; {high})")
    return inside[0]


def solve_equal(f, value) -> frozenset:
    """Where f takes ``value``: h′(x) = m for a tangent of given gradient."""
    return zeros(sympy.expand(f - value))


def points_on(f, xs) -> frozenset:
    """The points (x; f(x)) at each of ``xs``."""
    return frozenset((x0, evaluate(f, x0)) for x0 in xs)


def _f2_sign(f2, at) -> int:
    value = evaluate(f2, at)
    if value == 0:
        raise FlatSecondDerivativeError(f"f″({at}) = 0")
    return 1 if value > 0 else -1


def classify(f2, xs) -> frozenset:
    """The second-derivative test at each stationary x: f″ < 0 a local maximum,
    f″ > 0 a local minimum."""
    return frozenset(
        (x0, "local_max" if _f2_sign(f2, x0) < 0 else "local_min") for x0 in xs
    )


def concavity_at(f2, at) -> str:
    """Concave up where f″ > 0, down where f″ < 0."""
    return "concave_up" if _f2_sign(f2, at) > 0 else "concave_down"


def concavity_right(f2) -> str:
    """The concavity right of the point of inflection: f″ is linear, so its sign
    there is its leading coefficient's."""
    lead = sympy.Poly(f2, _var(f2)).LC()
    return "concave_up" if lead > 0 else "concave_down"


def line_through(m, x0, y0) -> sympy.Expr:
    """The right-hand side of y = mx + c through (x₀; y₀)."""
    return m * _x + (y0 - m * x0)


def coefficient(f, power) -> sympy.Expr:
    """The coefficient of the given power in expanded f."""
    f = sympy.expand(f)
    return f.coeff(_var(f), power)


def root_on_side(roots, at, side: str) -> sympy.Expr:
    """The one root the card's words point to: "to the left of C" (below ``at``),
    "to the right of C" (above it), or "between B and C" (strictly between the
    y-axis and ``at``)."""
    if side == "between B and C":
        lo, hi = sorted((0, at))
        match = [r for r in roots if lo < r < hi]
    elif side == "to the left of C":
        match = [r for r in roots if r < at]
    elif side == "to the right of C":
        match = [r for r in roots if r > at]
    else:
        raise NotOnSideError(f"no side called {side!r}")
    if len(match) != 1:
        raise NotOnSideError(f"{len(match)} of {sorted(roots)} are {side}")
    return match[0]


def only_other(roots, known) -> sympy.Expr:
    """The one root of ``roots`` that is not ``known``: the other turning point
    when one is already on the axis."""
    rest = [r for r in roots if r != known]
    if len(rest) != 1:
        raise NotOneRootError(f"{sorted(roots)} has {len(rest)} roots besides {known}")
    return rest[0]


def only_positive(roots) -> sympy.Expr:
    """The one positive root: a time after the start (t = 0 and earlier
    rejected)."""
    pos = [r for r in roots if r > 0]
    if len(pos) != 1:
        raise NotOneRootError(f"{sorted(roots)} has {len(pos)} positive roots")
    return pos[0]


def undo_derivative(f) -> sympy.Expr:
    """The polynomial whose derivative is f and which is 0 where its letter is 0:
    each term c·tⁿ of f comes from c/(n + 1)·tⁿ⁺¹ (s(t) = at³ + bt² + ct matched
    to s′(t) = 3at² + 2bt + c)."""
    v = _var(f)
    poly = sympy.Poly(f, v)
    return sympy.expand(sum(c * v ** (n + 1) / (n + 1) for (n,), c in poly.terms()))


def in_order(pair) -> tuple:
    """The two turning points' x, left first."""
    if len(pair) != 2:
        raise NotOneRootError(f"{sorted(pair)} is not two roots")
    return tuple(sorted(pair))


def f_prime_shape(t1, t2, lead_sign) -> sympy.Expr:
    """f′ as the graph shows it: zero at the turning points, its sign that of the
    leading coefficient outside them (a cubic opening up rises at both ends)."""
    return sympy.expand(lead_sign * (_x - t1) * (_x - t2))


def sign_set(f, relation: str) -> sympy.Set:
    """Where f < 0 (``"<"``) or f > 0 (``">"``)."""
    v = _var(f)
    cond = f < 0 if relation == "<" else f > 0
    return sympy.solveset(cond, v, sympy.S.Reals)


def concave_set(f2, which: str) -> sympy.Set:
    """Where f is concave up (f″ > 0) or down (f″ < 0)."""
    return sign_set(f2, ">" if which == "up" else "<")


def k_three_roots(y1, y2, form: str) -> sympy.Set:
    """k for which f(x) = k (``"equals"``) or f(x) + k = 0 (``"plus"``) has three
    distinct roots: the line strictly between the turning points' heights."""
    lo, hi = sorted((y1, y2))
    if form == "equals":
        return sympy.Interval.open(lo, hi)
    return sympy.Interval.open(-hi, -lo)


class NoPositiveRootsError(ValueError):
    """``k_positive_roots``: the left turning point is not right of the y-axis, so
    no line meets f three times at positive x."""


def k_positive_roots(y1, y2, d, lead_sign, t1) -> sympy.Set:
    """k for which y = f(x) + k has three positive x-intercepts, both turning
    points right of the y-axis: the line y = −k between the turning points'
    heights, and past the y-intercept d on the side the left arm comes from
    (above d when f rises from −∞, below it when f falls from +∞), so that the
    left arm meets it right of the axis."""
    if t1 <= 0:
        raise NoPositiveRootsError(f"the left turning point's x is {t1}, not > 0")
    lo, hi = sorted((y1, y2))
    if lead_sign > 0:
        lo = max(lo, d)
    else:
        hi = min(hi, d)
    if lo >= hi:
        raise NoPositiveRootsError(f"no height between {lo} and {hi}")
    return sympy.Interval.open(-hi, -lo)


def shift_right(f, h) -> sympy.Expr:
    """f(x − h): f moved h to the right."""
    v = _var(f)
    return sympy.expand(f.subs(v, v - h))


OPS: dict[str, Op] = {
    "derivative": lambda f, letter=None: (derivative(f, letter),),
    "expand": expand,
    "evaluate": lambda f, at: (evaluate(f, at),),
    "zeros": lambda f: (zeros(f),),
    "only_zero": lambda f: (only_zero(f),),
    "zero_between": lambda f, low, high: (zero_between(f, low, high),),
    "solve_equal": lambda f, value: (solve_equal(f, value),),
    "other_zero": lambda roots, known: (only_other(roots, known),),
    "in_order": lambda pair: in_order(pair),
    "only_positive": lambda roots: (only_positive(roots),),
    "undo_derivative": lambda f: (undo_derivative(f),),
    "points_on": lambda f, xs: (points_on(f, xs),),
    "classify": lambda f2, xs: (classify(f2, xs),),
    "concavity_at": lambda f2, at: (concavity_at(f2, at),),
    "concavity_right": lambda f2: (concavity_right(f2),),
    "line_through": lambda m, x0, y0: (line_through(m, x0, y0),),
    "coefficient": lambda f, power: (coefficient(f, power),),
    "absolute": lambda value: (abs(value),),
    "write_double_root": lambda a, double, single: (
        a * (_x - double) ** 2 * (_x - single),
    ),
    "scale": lambda f, k: (sympy.expand(k * f),),
    "difference": lambda f, g: (sympy.expand(f - g),),
    "root_on_side": lambda roots, at, side: (root_on_side(roots, at, side),),
    "f_prime_shape": lambda t1, t2, lead_sign: (f_prime_shape(t1, t2, lead_sign),),
    "midway": lambda t1, t2: (sympy.Rational(t1 + t2, 2),),
    "sign_set": lambda f, relation: (sign_set(f, relation),),
    "positive_set": lambda f: (sign_set(f, ">"),),
    "negative_set": lambda f: (sign_set(f, "<"),),
    "concave_set": lambda f2, which: (concave_set(f2, which),),
    "k_three_roots": lambda y1, y2, form: (k_three_roots(y1, y2, form),),
    "k_positive_roots": lambda y1, y2, d, lead_sign, t1: (
        k_positive_roots(y1, y2, d, lead_sign, t1),
    ),
    "shift_right": lambda f, h: (shift_right(f, h),),
    "product": lambda f, g: (sympy.expand(f * g),),
}
