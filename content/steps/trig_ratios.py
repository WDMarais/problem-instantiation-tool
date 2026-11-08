"""
Moves on one angle's ratios: the quadrant from an interval and a sign, the other
ratio by Pythagoras, the double angles, and reduction of an angle past 360°. All
values are exact (SymPy rationals and surds); angles are whole degrees.
"""

from __future__ import annotations

import sympy


class QuadrantNotFixedError(ValueError):
    """The interval holds no quadrant, or more than one, where the given ratio has
    the given sign, so the sign does not pin the angle down."""


class NotAQuarterTurnError(ValueError):
    """A reduction's base angle is not a whole number of quarter turns."""


class NotInTermsOfGivenError(ValueError):
    """A reduced ratio is not ± the given ratio, so it has no single expression in
    the given letter."""


# sin and cos of the angle a reduction runs on, as letters
S, C = sympy.symbols("S C")


# quadrant → (sign of cos, sign of sin); quadrant k spans (90(k−1)°; 90k°)
SIGNS = {1: (1, 1), 2: (-1, 1), 3: (-1, -1), 4: (1, -1)}


def quadrant(fn: str, value, lo: int, hi: int) -> int:
    """The one quadrant in (lo°; hi°) where fn (sin or cos) has value's sign; an
    interval past 360° counts its quadrants round again."""
    sign = 1 if value > 0 else -1
    found = set()
    for start in range(lo, hi, 90):
        q = (start // 90) % 4 + 1
        c, s = SIGNS[q]
        if (s if fn == "sin" else c) == sign:
            found.add(q)
    if len(found) != 1:
        raise QuadrantNotFixedError(f"{fn} = {value} on ({lo}°; {hi}°)")
    return found.pop()


def other_ratio(fn: str, value, quad: int) -> sympy.Expr:
    """sin from cos or cos from sin: ±√(1 − value²), signed by the quadrant."""
    c, s = SIGNS[quad]
    sign = s if fn == "cos" else c
    return sign * sympy.sqrt(1 - sympy.nsimplify(value) ** 2)


def sin_double(s, c) -> sympy.Expr:
    """sin 2θ = 2 sin θ cos θ."""
    return sympy.nsimplify(2 * s * c)


def cos_double(s, c) -> sympy.Expr:
    """cos 2θ = cos²θ − sin²θ."""
    return sympy.nsimplify(c**2 - s**2)


def drop_turns(base: int) -> int:
    """The base angle less whole turns: in [0°; 360°)."""
    return base % 360


def reduce_quarter(fn: str, base: int, sign: int, s, c) -> sympy.Expr:
    """fn(base° + sign·θ) for a base that is a whole number of quarter turns, by
    the compound-angle expansion with the base's exact sin and cos."""
    if base % 90:
        raise NotAQuarterTurnError(f"{base}°")
    rad = sympy.pi * sympy.Rational(base, 180)
    cb, sb = sympy.cos(rad), sympy.sin(rad)
    sx, cx = sign * s, c  # sin(sign·θ), cos(sign·θ)
    if fn == "sin":
        return sympy.nsimplify(sb * cx + cb * sx)
    return sympy.nsimplify(cb * cx - sb * sx)


def radius(x: int, y: int) -> sympy.Expr:
    """r = √(x² + y²) for a point (x; y) on the terminal arm."""
    return sympy.sqrt(x**2 + y**2)


def point_ratio(fn: str, x: int, y: int, r) -> sympy.Expr:
    """sin = y/r, cos = x/r for a point on the terminal arm."""
    return sympy.nsimplify((y if fn == "sin" else x) / sympy.nsimplify(r))


def compound(fn: str, op: int, sa, ca, sb, cb) -> sympy.Expr:
    """fn(A + op·B): sin(A ± B) = sin A cos B ± cos A sin B, cos(A ± B) =
    cos A cos B ∓ sin A sin B."""
    if fn == "sin":
        return sympy.nsimplify(sa * cb + op * ca * sb)
    return sympy.nsimplify(ca * cb - op * sa * sb)


def double_angle_form(form: str, c, k: int) -> tuple:
    """(amplitude, ratio of 2x) of a double angle printed in disguise:
    (c − 2c·sin²x)/k, (2c·cos²x − c)/k and (c·cos²x − c·sin²x)/k ("diff_sq") are
    (c/k)·cos 2x, (2c·sin x·cos x)/k is (c/k)·sin 2x."""
    fn2 = "sin" if form == "sin_cos" else "cos"
    return sympy.Rational(c, k), fn2


def twice(angle: int) -> int:
    """The shift of 2θ when θ is shifted by angle: θ = angle ± α/2 gives
    2θ = 2·angle ± α."""
    return 2 * angle


def in_terms_of(amp, reduced, given: str, letter) -> sympy.Expr:
    """amp · (± the given ratio) with the given ratio written as the letter."""
    ratio = S if given == "sin" else C
    out = sympy.expand(amp * reduced.subs(ratio, letter))
    if out.has(S) or out.has(C):
        raise NotInTermsOfGivenError(f"{reduced} given {given}")
    return out


class NotAUnitValueError(ValueError):
    """unit_angles was asked for a value other than ±1."""


class NoLeastValueError(ValueError):
    """The least value of an expression falls where it is undefined, so it is never
    reached."""


class NotLinearInRatioError(ValueError):
    """An expression is not linear in the ratio, so its extremes are not at ±1."""


def pythagoras_sub(expr, keep, swap) -> sympy.Expr:
    """expr with swap² written as 1 − keep² (sin²x + cos²x = 1), expanded."""
    return sympy.expand(expr.subs(swap**2, 1 - keep**2))


def cancel_quotient(num, den) -> sympy.Expr:
    """num/den with the common factor cancelled."""
    return sympy.cancel(num / den)


def ratio_zero(den, ratio) -> sympy.Expr:
    """The one value of the ratio where den is 0."""
    (value,) = sympy.solve(den, ratio)
    return value


# the angle in [0°; 360°) where sin or cos is ±1
_UNIT = {("sin", 1): 90, ("sin", -1): 270, ("cos", 1): 0, ("cos", -1): 180}


def unit_angles(fn: str, value, lo: int, hi: int) -> tuple[int, ...]:
    """Every x in [lo°; hi°] with fn x = value, for value ±1: one angle each turn."""
    if (fn, value) not in _UNIT:
        raise NotAUnitValueError(f"{fn} x = {value}")
    first = _UNIT[(fn, value)]
    return tuple(x for x in range(first - 720, hi + 1, 360) if x >= lo)


def least_on_range(expr, ratio, excluded) -> sympy.Expr:
    """The least value of expr, linear in a ratio that runs over [−1; 1] except
    where the quotient is undefined: it sits at an end, ±1, and raises if that end
    is the excluded one."""
    if sympy.degree(expr, ratio) != 1:
        raise NotLinearInRatioError(str(expr))
    end = min((-1, 1), key=lambda r: expr.subs(ratio, r))
    if end == excluded:
        raise NoLeastValueError(f"{expr} at {ratio} = {end}")
    return expr.subs(ratio, end)


def add(value, q) -> sympy.Expr:
    """value + q: a function moved up q."""
    return value + q


class NoUnknownError(ValueError):
    """A case's equation has no x left in it, so it fixes no family of x."""


# the unknown angle, in degrees, of an equation's general solution
X = sympy.Symbol("x")


def sine_of_compound(a: int, op: int, a_first: bool) -> sympy.Expr:
    """The angle whose sine is sin a°·cos x + op·cos a°·sin x (a − x, a + x) or
    sin x·cos a° − cos x·sin a° (x − a): sin(A ± B) read backwards."""
    return a + op * X if a_first else X - a


def co_ratio_arg(n: int) -> sympy.Expr:
    """cos nx = sin(90° − nx): the angle whose sine it is."""
    return 90 - n * X


def sine_cases(u, v) -> tuple:
    """sin u = sin v: u = v + k·360° or u = 180° − v + k·360°, each written as
    (an expression in x) = k·360°."""
    return sympy.expand(u - v), sympy.expand(u - (180 - v))


def solve_case(lin) -> tuple:
    """c·x + d = k·360° gives x = −d/c + k·(360°/|c|): (base, period)."""
    c = lin.coeff(X)
    if c == 0:
        raise NoUnknownError(str(lin))
    d = lin.subs(X, 0)
    return sympy.nsimplify(-d / c), sympy.nsimplify(360 / abs(c))


def extreme_value(amp, which: str) -> sympy.Expr:
    """The maximum (|amp|) or minimum (−|amp|) of amp·sin 2x or amp·cos 2x."""
    return abs(amp) if which == "max" else -abs(amp)


def extreme_x(fn2: str, amp, which: str, lo: int, lo_open: bool) -> int:
    """The smallest x from lo (open or closed) where amp·fn2(2x) takes its max or
    min: there fn2(2x) is +1 or −1, so 2x is one angle plus whole turns, and x
    repeats every 180°."""
    top = (which == "max") == (amp > 0)  # fn2(2x) = +1, else −1
    first = {("cos", True): 0, ("cos", False): 90, ("sin", True): 45}.get(
        (fn2, top), 135
    )
    x = first
    while x < lo or (lo_open and x == lo):
        x += 180
    return x


OPS = {
    "quadrant": lambda fn, value, lo, hi: (quadrant(fn, value, lo, hi),),
    "other_ratio": lambda fn, value, quad: (other_ratio(fn, value, quad),),
    "sin_double": lambda s, c: (sin_double(s, c),),
    "cos_double": lambda s, c: (cos_double(s, c),),
    "drop_turns": lambda base: (drop_turns(base),),
    "radius": lambda x, y: (radius(x, y),),
    "point_ratio": lambda fn, x, y, r: (point_ratio(fn, x, y, r),),
    "compound": lambda fn, op, sa, ca, sb, cb: (compound(fn, op, sa, ca, sb, cb),),
    "reduce_quarter": lambda fn, base, sign, s, c: (
        reduce_quarter(fn, base, sign, s, c),
    ),
    "double_angle_form": lambda form, c, k: double_angle_form(form, c, k),
    "twice": lambda angle: (twice(angle),),
    "in_terms_of": lambda amp, reduced, given, letter: (
        in_terms_of(amp, reduced, given, letter),
    ),
    "pythagoras_sub": lambda expr, keep, swap: (pythagoras_sub(expr, keep, swap),),
    "cancel_quotient": lambda num, den: (cancel_quotient(num, den),),
    "ratio_zero": lambda den, ratio: (ratio_zero(den, ratio),),
    "unit_angles": lambda fn, value, lo, hi: (unit_angles(fn, value, lo, hi),),
    "least_on_range": lambda expr, ratio, excluded: (
        least_on_range(expr, ratio, excluded),
    ),
    "add": lambda value, q: (add(value, q),),
    "sine_of_compound": lambda a, op, a_first: (sine_of_compound(a, op, a_first),),
    "co_ratio_arg": lambda n: (co_ratio_arg(n),),
    "sine_cases": lambda u, v: sine_cases(u, v),
    "solve_case": lambda lin: solve_case(lin),
    "extreme_value": lambda amp, which: (extreme_value(amp, which),),
    "extreme_x": lambda fn2, amp, which, lo, lo_open: (
        extreme_x(fn2, amp, which, lo, lo_open),
    ),
}
