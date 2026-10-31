"""
Steps on a hyperbola f(x) = a/(x − m) + q, as an op catalogue (``OPS``) the
problem models' moves name (``problem_instantiation_tool.model``).

f is the dict ``{"a": a, "m": m, "q": q}``: m is where the vertical asymptote is,
so the paper's p in a/(x + p) + q is −m. f is a given when the paper prints it
(``hyperbola_properties``) and a move's result when the student works it out
(``hyperbola_from_features``). An op takes a move's resolved inputs as
keyword arguments and returns one value per result. Several hyperbola families
share this catalogue, so a move means the same thing in each of them.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op


class UnknownTransformationError(ValueError):
    """``identify_transformation`` was given an h that is not a transformation of
    f this catalogue knows (only h(x) = f(−x), the reflection in the y-axis)."""


class LinesDoNotMeetOnceError(ValueError):
    """``solve_equal`` was given two expressions that are not equal at exactly one
    x (parallel lines, the same line, or a curve that meets the line twice)."""


_x = sympy.Symbol("x")


def _f_at(f: dict, x) -> sympy.Expr:
    return sympy.Rational(f["a"]) / (x - f["m"]) + f["q"]


def _sign_region(intercept, asymptote, relation: str) -> sympy.Set:
    # the bounded region between the intercept and the asymptote, closed at the
    # intercept and open at the asymptote; ``relation`` (f ≤ 0 or f ≥ 0) picked
    # which region that is, so it does not change where the region's ends are
    if intercept < asymptote:
        return sympy.Interval(intercept, asymptote, right_open=True)
    return sympy.Interval(asymptote, intercept, left_open=True)


def _identify(f: dict, h: dict) -> str:
    if h == {"a": -f["a"], "m": -f["m"], "q": f["q"]}:
        return "reflect_in_y_axis"
    raise UnknownTransformationError(f"h = {h} is not f(-x) for f = {f}")


def _image(point: tuple, by: str) -> tuple:
    if by != "reflect_in_y_axis":
        raise UnknownTransformationError(by)
    return (-point[0], point[1])


def _solve_equal(left, right) -> sympy.Expr:
    roots = sympy.solve(sympy.sympify(left) - sympy.sympify(right), _x)
    if len(roots) != 1:
        raise LinesDoNotMeetOnceError(f"{left} = {right} has roots {roots}")
    return roots[0]


def _region_above(f: dict, line, relation: str) -> sympy.Set:
    # where f is on or above (ge) or on or below (le) the line
    gap = _f_at(f, _x) - line
    rel = gap >= 0 if relation == "ge" else gap <= 0
    return sympy.solve_univariate_inequality(rel, _x, relational=False)


def _distance(**ends) -> tuple:
    (x1, y1), (x2, y2) = ends["from"], ends["to"]
    return (sympy.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2),)


# What each move's op computes, so a move can be re-run on a student's own earlier
# values (follow-through) and the stored results checked against the maths. The
# closest point to the centre of a/(x − m) + q sits √a along both axes, whatever
# the centre.
OPS: dict[str, Op] = {
    "read_asymptotes": lambda f: (f["m"], f["q"]),
    "intersect": lambda x, y: (x, y),
    "substitute": lambda f, x: (_f_at(f, x),),
    "line_through": lambda point, gradient: (point[1] - gradient * point[0],),
    "solve_zero": lambda f: (f["m"] - sympy.Rational(f["a"], f["q"]),),
    "sign_region": lambda intercept, asymptote, relation: (
        _sign_region(intercept, asymptote, relation),
    ),
    "minimise_distance": lambda f, to: (sympy.sqrt(f["a"]),),
    "point_on_branch": lambda centre, u: (centre[0] + u, centre[1] + u),
    "identify_transformation": lambda f, h: (_identify(f, h),),
    "image": lambda point, by: (_image(point, by),),
    "distance": _distance,
    # working back to f from its features (an axis is (gradient, constant): y = ±x + c)
    "p_from_excluded_x": lambda excluded: (-excluded,),
    "centre_on_axis": lambda p, axis: (axis[0] * -p + axis[1],),
    "a_from_point": lambda p, q, point: ((point[1] - q) * (point[0] + p),),
    "write_f": lambda a, p, q: ({"a": a, "m": -p, "q": q},),
    # f with a line (a line is an expression in x: g(x) = mx + c)
    "domain_of": lambda f: (sympy.S.Reals - sympy.FiniteSet(f["m"]),),
    "write_line": lambda gradient, const: (gradient * _x + const,),
    "solve_equal": lambda left, right: (_solve_equal(left, right),),
    "evaluate": lambda expr, x: (sympy.sympify(expr).subs(_x, x),),
    "negate": lambda line: (-line,),
    "region_above": lambda f, line, relation: (_region_above(f, line, relation),),
    "gradient_of": lambda line: (sympy.diff(line, _x),),
    # a right triangle with one leg on the x-axis and the other up to a line of
    # gradient m has legs d and |m|·d, so area S gives |m|·d²/2 = S
    "triangle_base": lambda gradient, area: (
        sympy.sqrt(2 * sympy.Rational(area) / abs(gradient)),
    ),
    "either_side": lambda x, d: (frozenset((x - d, x + d)),),
}
