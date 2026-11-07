"""
Steps on trig graphs, as an op catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

Angles are in degrees throughout. The domain of the analysis families is
[−180°; 180°]. Sign intervals are found from where a product of sines changes sign
(its zeros), not from a case table. An op takes a move's resolved inputs as keyword
arguments and returns one value per result.
"""

from __future__ import annotations

import math

import sympy

from problem_instantiation_tool.model import Op

X = sympy.Symbol("x", real=True)
DOMAIN = (-180, 180)


class IllPosedDrawError(ValueError):
    """The two curves touch, or cross too close together, to be counted off a
    sketch; or a shifted tan has other than two asymptotes in the domain."""


class NotSpecialError(ValueError):
    """A cosine level has no special angle (−1 ≤ c ≤ 1 with a whole-degree
    arccos)."""


def _sin_deg(x: float) -> float:
    return math.sin(math.radians(x))


# ── read off the equation ───────────────────────────────────────────────────────


def amplitude(a: int) -> sympy.Integer:
    """The amplitude of a·fn(…): |a|."""
    return sympy.Integer(abs(a))


def range_bounds(a: int, q: int) -> tuple[sympy.Integer, sympy.Integer]:
    """The least and greatest values of a·fn(…) + q: q ∓ |a|."""
    return sympy.Integer(q - abs(a)), sympy.Integer(q + abs(a))


def period(n: int) -> sympy.Integer:
    """The period of fn(nx), sin or cos: 360°/n."""
    return sympy.Integer(360 // n)


def decreasing_interval(fn: str, n: int) -> tuple[sympy.Integer, sympy.Integer]:
    """The ends of the first interval on which fn(nx) strictly decreases: from a
    maximum to the next minimum (cos from 0°, sin from 90°/n)."""
    if fn == "cos":
        return sympy.Integer(0), sympy.Integer(180 // n)
    return sympy.Integer(90 // n), sympy.Integer(270 // n)


# ── a sin(nx) − b cos(nx) = k by the R-form ─────────────────────────────────────


def r_form(a: int, b: int) -> tuple[sympy.Expr, float]:
    """a sin θ − b cos θ = R sin(θ − φ): R = √(a² + b²) exact, φ = arctan(b/a)
    in degrees."""
    return sympy.sqrt(a**2 + b**2), math.degrees(math.atan2(b, a))


def reference_angle(k: int, R: sympy.Expr) -> float:
    """The angle α with sin α = k/R, in degrees."""
    return math.degrees(math.asin(k / float(R)))


def rform_solutions(a: int, b: int, n: int, k: int) -> tuple[float, float]:
    """The two x in [0°; 360°/n) with a sin(nx) − b cos(nx) = k, ascending:
    nx − φ = α or 180° − α."""
    R = math.sqrt(a**2 + b**2)
    phi = math.atan2(b, a)
    alpha = math.asin(k / R)
    per = 360.0 / n
    x1 = math.degrees(phi + alpha) / n % per
    x2 = math.degrees(phi + math.pi - alpha) / n % per
    return tuple(sorted([x1, x2]))


# ── sign intervals on [−180°; 180°] ─────────────────────────────────────────────


def sine_product_positive(
    coeff: int, freqs: tuple[int, ...]
) -> tuple[tuple[tuple[int, int], ...], sympy.Set]:
    """Where coeff·sin(f₁x)·sin(f₂x)… > 0 on the domain: the open intervals
    between consecutive zeros (multiples of 180°/f, the domain's ends included)
    on which the middle value is positive; and their union as a set."""
    zeros = {k * 180 // f for f in freqs for k in range(-f, f + 1)} | set(DOMAIN)
    cuts = sorted(zeros)

    def value(x):
        out = coeff
        for f in freqs:
            out = out * _sin_deg(f * x)
        return out

    ivs = tuple((lo, hi) for lo, hi in zip(cuts, cuts[1:]) if value((lo + hi) / 2) > 0)
    return ivs, sympy.Union(*(sympy.Interval.open(lo, hi) for lo, hi in ivs))


def cos_level(a: int, q: int) -> sympy.Rational:
    """a cos x + q ≤ 0 ⇔ a cos x ≤ −q: the level −q/a cos x is compared to."""
    return sympy.Rational(-q, a)


def special_angle(c: sympy.Rational) -> int:
    """The angle in [0°; 180°] whose cosine is c, when it is a whole degree."""
    deg = sympy.acos(c) * 180 / sympy.pi
    if not deg.is_Integer:
        raise NotSpecialError(f"cos x = {c} has no special angle")
    return int(deg)


def cos_at_most_zero(a: int, boundary: int) -> sympy.Set:
    """Where a cos x + q ≤ 0 on the domain, given the angle B with cos B = −q/a:
    cos x ≤ cos B (a > 0) is the two ends, cos x ≥ cos B (a < 0) the middle."""
    if a > 0:
        return sympy.Union(
            sympy.Interval(-180, -boundary), sympy.Interval(boundary, 180)
        )
    return sympy.Interval(-boundary, boundary)


def shifted_sine(b: int, s: int) -> sympy.Expr:
    """sin(bx) moved s° right, sin(b(x − s°)), simplified (to one ±sin/±cos when
    s is a multiple of 90°/b)."""
    return sympy.simplify(sympy.sin(b * X - b * (sympy.pi * sympy.Rational(s, 180))))


# ── a shifted sinusoid and a tan curve ──────────────────────────────────────────

MIN_GAP = 6.0  # degrees between two roots of g − f, so a sketch can tell them apart
MIN_DIP = 0.25  # how close g and f may come without crossing
_STEP = 0.01  # grid step for the crossings (degrees)


def sinusoid_value(fn: str, a: int, p: int, x: float) -> float:
    """a·fn(x − p) at x, in floats."""
    t = math.radians(x - p)
    return a * (math.sin(t) if fn == "sin" else math.cos(t))


def _bisect(fun, lo: float, hi: float) -> float:
    flo = fun(lo)
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = fun(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def crossings(fn: str, a: int, p: int, k: int) -> list[float]:
    """Every x in [−180°; 180°] with k·tan x = a·fn(x − p), sorted. Raises
    ``IllPosedDrawError`` on a near-touch or two roots under ``MIN_GAP`` apart."""

    def d(x):
        return k * math.tan(math.radians(x)) - sinusoid_value(fn, a, p, x)

    roots: list[float] = []
    # the three tan branches, stopping just short of the asymptotes ±90°; the grid
    # is offset so it never lands on a whole degree, where exact roots sit
    for lo, hi in ((-180.0, -90.0), (-90.0, 90.0), (90.0, 180.0)):
        n = int((hi - lo) / _STEP)
        xs = [lo + 0.0037 + i * _STEP for i in range(n)]
        if lo == -180.0:
            xs[0] = -180.0
        if hi == 180.0:
            xs.append(180.0)
        vs = [d(x) for x in xs]
        for i in range(len(xs) - 1):
            if (vs[i] > 0) != (vs[i + 1] > 0):
                roots.append(_bisect(d, xs[i], xs[i + 1]))
            elif (
                0 < i
                and (vs[i - 1] > 0) == (vs[i] > 0)
                and abs(vs[i]) <= min(abs(vs[i - 1]), abs(vs[i + 1]))
            ):
                if abs(vs[i]) < MIN_DIP:
                    raise IllPosedDrawError(f"g and f nearly touch at x ≈ {xs[i]:.1f}°")
    roots.sort()
    for r0, r1 in zip(roots, roots[1:]):
        if r1 - r0 < MIN_GAP:
            raise IllPosedDrawError(f"roots {r0:.1f}° and {r1:.1f}° too close")
    return roots


def _turns(fn: str, p: int) -> list[int]:
    first = p + 90 if fn == "sin" else p  # a turning point; the rest are 180° apart
    return sorted(t for t in range(first - 720, first + 721, 180) if -180 < t < 180)


def turning_points(fn: str, a: int, p: int) -> list[tuple[int, int]]:
    """a·fn(x − p)'s turning points in the open domain, as (x, ±|a|)."""
    return [(x, round(sinusoid_value(fn, a, p, x))) for x in _turns(fn, p)]


def deriv_intervals(fn: str, a: int, p: int, rel: str) -> list[tuple[int, int]]:
    """The closed intervals of [−180°; 180°] where f′(x) ≥ 0 (``rel`` "ge") or
    ≤ 0 ("le"): between consecutive turning points of f, tested at the middle."""
    cuts = sorted(set(_turns(fn, p)) | set(DOMAIN))
    sign = 1 if rel == "ge" else -1

    def fprime(x):
        t = math.radians(x - p)
        return a * (math.cos(t) if fn == "sin" else -math.sin(t))

    keep = [
        (lo, hi) for lo, hi in zip(cuts, cuts[1:]) if sign * fprime((lo + hi) / 2) > 0
    ]
    merged: list[tuple[int, int]] = []
    for lo, hi in keep:
        if merged and merged[-1][1] == lo:
            merged[-1] = (merged[-1][0], hi)
        else:
            merged.append((lo, hi))
    return merged


def closed_union(ivs) -> sympy.Set:
    """The union of closed intervals [lo; hi]."""
    return sympy.Union(*(sympy.Interval(lo, hi) for lo, hi in ivs))


def tan_value(k: int, x0: int) -> sympy.Expr:
    """k·tan x₀, exact."""
    return k * sympy.tan(sympy.pi * sympy.Rational(x0, 180))


def exact_sinusoid(fn: str, a: int, p: int, x0: int) -> sympy.Expr:
    """a·fn(x₀ − p), exact."""
    t = sympy.pi * sympy.Rational(x0 - p, 180)
    return a * (sympy.sin(t) if fn == "sin" else sympy.cos(t))


def tan_asymptotes(s: int) -> tuple[int, int]:
    """The two asymptotes of tan(x − s) in [−180°; 180°], ascending."""
    xs = [s + 90 + 180 * m for m in range(-3, 3) if -180 < s + 90 + 180 * m < 180]
    if len(xs) != 2:
        raise IllPosedDrawError(f"a shift of {s}° gives asymptotes {xs}")
    return xs[0], xs[1]


def _counted(roots: list[float]) -> tuple[list[float], sympy.Integer]:
    return [round(r, 2) for r in roots], sympy.Integer(len(roots))


OPS: dict[str, Op] = {
    "amplitude": lambda a: (amplitude(a),),
    "range_bounds": lambda a, q: range_bounds(a, q),
    "closed_interval": lambda lo, hi: (sympy.Interval(lo, hi),),
    "period": lambda n: (period(n),),
    "cos_derivative": lambda a: (-a,),  # (a cos x + q)′ = −a sin x
    "decreasing_interval": lambda fn, n: decreasing_interval(fn, n),
    "r_form": lambda a, b: r_form(a, b),
    "reference_angle": lambda k, R: (reference_angle(k, R),),
    "rform_solutions": lambda a, b, n, k: rform_solutions(a, b, n, k),
    "sine_product_positive": lambda coeff, freqs: sine_product_positive(coeff, freqs),
    "cos_level": lambda a, q: (cos_level(a, q),),
    "special_angle": lambda c: (special_angle(c),),
    "cos_at_most_zero": lambda a, boundary: (cos_at_most_zero(a, boundary),),
    "shifted_sine": lambda b, s: (shifted_sine(b, s),),
    "turning_points": lambda fn, a, p: (turning_points(fn, a, p),),
    "deriv_intervals": lambda fn, a, p, rel: (deriv_intervals(fn, a, p, rel),),
    "closed_union": lambda ivs: (closed_union(ivs),),
    "tan_value": lambda k, x0: (tan_value(k, x0),),
    "exact_sinusoid": lambda fn, a, p, x0: (exact_sinusoid(fn, a, p, x0),),
    "difference": lambda left, right: (sympy.nsimplify(left - right),),
    "crossings": lambda fn, a, p, k: _counted(crossings(fn, a, p, k)),
    "tan_asymptotes": lambda s: tuple(sympy.Integer(x) for x in tan_asymptotes(s)),
}
