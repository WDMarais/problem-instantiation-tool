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

from content.steps.exact import exact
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


# ── waves on a window: a·sin(bx + φ) or a·cos(bx + φ) ──────────────────────────
#
# A wave is (fn, amp, freq, phase): amp·fn(freq·x + phase), angles in degrees.


def wave_value(wave, x: float) -> float:
    fn, amp, freq, phase = wave
    t = math.radians(freq * x + phase)
    return amp * (math.sin(t) if fn == "sin" else math.cos(t))


def wave_zeros(wave, lo: int, hi: int) -> list[sympy.Rational]:
    """Every x in [lo; hi] where the wave is 0: freq·x + phase = k·180° (sin) or
    90° + k·180° (cos), exact."""
    fn, _, freq, phase = wave
    base = 0 if fn == "sin" else 90
    out = []
    for k in range(-8, 9):
        x = sympy.Rational(base + 180 * k - phase, freq)
        if lo <= x <= hi:
            out.append(x)
    return sorted(out)


def window_points(wave, lo: int, hi: int) -> list[tuple[sympy.Rational, sympy.Expr]]:
    """Where the wave's least and greatest values on [lo; hi] can be: the window's
    ends and the turning points inside it, as (x, value) exact, by x."""
    fn, amp, freq, phase = wave
    base = 90 if fn == "sin" else 0  # turning points: freq·x + phase = base + k·180°
    xs = {sympy.Integer(lo), sympy.Integer(hi)}
    for k in range(-8, 9):
        x = sympy.Rational(base + 180 * k - phase, freq)
        if lo < x < hi:
            xs.add(x)
    return [(x, exact_wave(wave, x)) for x in sorted(xs)]


def least_greatest(points) -> tuple[sympy.Expr, sympy.Expr]:
    """The least and greatest of the points' values."""
    ys = [y for _, y in points]
    return min(ys, key=float), max(ys, key=float)


def exact_wave(wave, x) -> sympy.Expr:
    """The wave at x, exact."""
    fn, amp, freq, phase = wave
    t = sympy.pi * (freq * sympy.Rational(x) + phase) / 180
    return amp * (sympy.sin(t) if fn == "sin" else sympy.cos(t))


def product_sign(waves, rel: str, lo: int, hi: int) -> tuple[tuple, sympy.Set]:
    """Where the product of the waves is > 0 (``rel`` "gt") or < 0 ("lt") on
    [lo; hi]: the open intervals between consecutive zeros (the window's ends
    included) on which the middle value has that sign; and their union."""
    cuts = sorted(
        {sympy.Integer(lo), sympy.Integer(hi)}.union(
            *(wave_zeros(w, lo, hi) for w in waves)
        )
    )
    sign = 1 if rel == "gt" else -1

    def value(x):
        out = 1.0
        for w in waves:
            out *= wave_value(w, x)
        return out

    ivs = tuple(
        (a, b) for a, b in zip(cuts, cuts[1:]) if sign * value(float(a + b) / 2) > 0
    )
    return ivs, sympy.Union(*(sympy.Interval.open(a, b) for a, b in ivs))


def level_solutions(wave, level, lo: int, hi: int) -> list[sympy.Rational]:
    """Every x in [lo; hi] where the wave equals ``level`` (a special value of
    sin or cos times amp), exact, ascending."""
    fn, amp, freq, phase = wave
    c = sympy.Rational(level) / amp
    if fn == "sin":
        base = sympy.asin(c) * 180 / sympy.pi
        angles = {base, 180 - base}
    else:
        base = sympy.acos(c) * 180 / sympy.pi
        angles = {base, -base}
    if not all(a.is_Rational for a in angles):
        raise NotSpecialError(f"{fn} = {c} has no special angle")
    out = set()
    for a in angles:
        for k in range(-8, 9):
            x = (a + 360 * k - phase) / freq
            if lo <= x <= hi:
                out.add(sympy.Rational(x))
    return sorted(out)


def wave_at_most(wave, shift, rel: str, lo: int, hi: int) -> tuple[tuple, sympy.Set]:
    """Where wave + shift ≤ 0 (``rel`` "le") or ≥ 0 ("ge") on [lo; hi]: the closed
    intervals between the solutions of wave = −shift (the window's ends included)
    whose middle has that sign, merged where they touch; and their union."""
    cuts = sorted(
        {sympy.Integer(lo), sympy.Integer(hi)}
        | set(level_solutions(wave, -shift, lo, hi))
    )
    sign = -1 if rel == "le" else 1
    keep = [
        (a, b)
        for a, b in zip(cuts, cuts[1:])
        if sign * (wave_value(wave, float(a + b) / 2) + shift) > 0
    ]
    merged: list[tuple] = []
    for a, b in keep:
        if merged and merged[-1][1] == a:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return tuple(merged), sympy.Union(*(sympy.Interval(a, b) for a, b in merged))


def shifted_cosine(amp: int, phase: int, s: int) -> sympy.Expr:
    """amp·cos(x + phase) moved s° left (s < 0: right), amp·cos(x + phase + s),
    simplified."""
    return sympy.simplify(
        amp * sympy.cos(X + sympy.pi * sympy.Rational(phase + s, 180))
    )


def _counted(roots: list[float]) -> tuple[list[float], sympy.Integer]:
    return [round(r, 2) for r in roots], sympy.Integer(len(roots))


# ── t·tan x against 1 ± cos 2x ────────────────────────────────────────────────


class NoSingleAsymptoteError(ValueError):
    """The window holds no asymptote of tan x, or more than one."""


def tan_asymptote(lo: int, hi: int) -> sympy.Integer:
    """The one asymptote of tan x, x = 90° + k·180°, in [lo; hi]."""
    xs = [90 + 180 * k for k in range(-4, 4) if lo <= 90 + 180 * k <= hi]
    if len(xs) != 1:
        raise NoSingleAsymptoteError(f"[{lo}; {hi}] holds asymptotes {xs}")
    return sympy.Integer(xs[0])


def tan_sign(t: int, rel: str, lo: int, hi: int) -> sympy.Set:
    """Where t·tan x ≤ 0 (``rel`` "le") or ≥ 0 ("ge") on [lo; hi]: the open pieces
    between the zeros (x = k·180°) and the asymptotes whose middle has that sign,
    and every zero; sympy merges a zero into the piece it ends."""
    zeros = [180 * k for k in range(-4, 5) if lo <= 180 * k <= hi]
    asym = [90 + 180 * k for k in range(-4, 4) if lo < 90 + 180 * k < hi]
    cuts = sorted({lo, hi, *zeros, *asym})
    sign = -1 if rel == "le" else 1
    keep = [
        sympy.Interval.open(a, b)
        for a, b in zip(cuts, cuts[1:])
        if sign * t * math.tan(math.radians((a + b) / 2)) > 0
    ]
    return sympy.Union(*keep, sympy.FiniteSet(*zeros))


def double_angle_meets(t: int, g_sign: int) -> tuple[int, ...]:
    """Where t·tan x = 1 + g_sign·cos 2x, as the angles in (−90°; 90°] that repeat
    every 180°. 1 + cos 2x = 2cos²x, so t·sin x = 2cos³x has t·tan x = 2cos²x, met
    once a period, at tan x = t (there 2cos²x = 1). 1 − cos 2x = 2sin²x, so
    sin x·(t − sin 2x) = 0 (cos x is never 0 on a solution): x = 0° or sin 2x = t."""
    return (45 * t,) if g_sign == 1 else tuple(sorted((0, 45 * t)))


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
    "difference": lambda left, right: (exact(left - right),),
    "crossings": lambda fn, a, p, k: _counted(crossings(fn, a, p, k)),
    "tan_asymptotes": lambda s: tuple(sympy.Integer(x) for x in tan_asymptotes(s)),
    "window_points": lambda wave, lo, hi: (window_points(wave, lo, hi),),
    "least_greatest": lambda points: least_greatest(points),
    "wave_zeros": lambda wave, lo, hi: (wave_zeros(wave, lo, hi),),
    "product_sign": lambda waves, rel, lo, hi: product_sign(waves, rel, lo, hi),
    "move_across": lambda value: (-value,),  # f + e ≤ 0 ⇔ f ≤ −e
    "level_solutions": lambda wave, level, lo, hi: (
        level_solutions(wave, level, lo, hi),
    ),
    "wave_at_most": lambda wave, shift, rel, lo, hi: wave_at_most(
        wave, shift, rel, lo, hi
    ),
    "negate_wave": lambda wave: ((wave[0], -wave[1], wave[2], wave[3]),),
    "shifted_cosine": lambda amp, phase, s: (shifted_cosine(amp, phase, s),),
    "tan_asymptote": lambda lo, hi: (tan_asymptote(lo, hi),),
    "tan_sign": lambda t, rel, lo, hi: (tan_sign(t, rel, lo, hi),),
}
