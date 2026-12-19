"""
``cubic_product_sign_line`` (2025 November P1 Q9): a cubic drawn with its three
x-intercepts and two turning points; E, concavity, f·f″ < 0 and the line
y = mx + t meeting f three times.

The generator's answers are never trusted: f's coefficients, B and m are read off
the printed card. E comes from the quadratic formula on f′; the other roots from
dividing by (x − B); the f·f″ set from scanning its sign on a grid of 54ths (every
zero of f·f″ is a third); t's bounds from the quadratic formula on f′ − m, and then
checked by counting the real roots of f − (mx + t) inside, on and outside them.
Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways. Numbers only.
"""

import functools
import re

import pytest
import sympy

from content.problems.cubic_product_sign_line import (
    TRIPLES,
    cubic_product_sign_line,
    gradients,
    solve,
    source_params,
)
from content.scope.cubic_product_sign_line import cubic_product_sign_line_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.calculus import template_cubic_product_sign_line

_SEEDS = range(120)
_ID = cubic_product_sign_line.id
X = sympy.Symbol("x")
R = sympy.Rational


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: cubic_product_sign_line}))


def _read(params):
    """(b, c, d, B, m) as the card prints them."""
    card = template_cubic_product_sign_line(params)
    f = sympy.parse_expr(
        card.display_math.removeprefix("f(x) = ")
        .replace("^{", "**(")
        .replace("}", ")")
        .replace(" x", "*x"),
        local_dict={"x": X},
    )
    b, c, d = (int(sympy.Poly(f, X).coeff_monomial(X**k)) for k in (2, 1, 0))
    assert sympy.expand(f - (X**3 + b * X**2 + c * X + d)) == 0
    root_b = int(re.search(r"\$B\((-?\d+);", card.subparts[2].instruction).group(1))
    m = int(re.search(r"y = (-?\d+)x \+ t", card.subparts[3].instruction).group(1))
    return b, c, d, root_b, m


def _quadratic(a, b, c):
    disc = sympy.Integer(b * b - 4 * a * c)
    assert disc > 0 and sympy.sqrt(disc).is_rational
    return sorted(
        ((-b - sympy.sqrt(disc)) / (2 * a), (-b + sympy.sqrt(disc)) / (2 * a))
    )


def _real_roots(coeffs):
    """Distinct real roots, counted exactly (Sturm)."""
    poly = sympy.Poly(coeffs, X)
    return sympy.Poly(sympy.sqf_part(poly.as_expr()), X).count_roots()


def _solve(params):
    """Every graded answer, from the printed numbers."""
    return _solve_printed(*_read(params))


@functools.cache
def _solve_printed(b, c, d, root_b, m):

    def f(v):
        return v**3 + b * v**2 + c * v + d

    _, e_x = _quadratic(3, 2 * b, c)  # f′ = 3x² + 2bx + c; E the larger
    inflection = R(-b, 3)
    # f = (x − B)(x² + px + q) by synthetic division
    p = b + root_b
    q = c + root_b * p
    assert q * root_b + d == 0
    a_x, c_x = _quadratic(1, p, q)
    grid = [a_x - 3 + R(k, 54) for k in range(54 * int(c_x - a_x + 6))]
    product, start = [], None
    for u, v in zip(grid, grid[1:]):
        mid = (u + v) / 2
        neg = f(mid) * (6 * mid + 2 * b) < 0
        if neg and start is None:
            start = u
        if not neg and start is not None:
            product.append(sympy.Interval.open(start, u))
            start = None
    assert start is None
    lo, hi = _quadratic(3, 2 * b, c - m)
    t_a, t_b = sorted((f(lo) - m * lo, f(hi) - m * hi))
    poly = [1, b, c - m, d]
    for t, count in ((t_a - 1, 1), ((t_a + t_b) / 2, 3), (t_b + 1, 1)):
        assert _real_roots([1, b, c - m, d - t]) == count, (poly, t)
    return {
        "e_x": e_x,
        "e_y": f(e_x),
        "concave_down": sympy.Interval.open(-sympy.oo, inflection),
        "a_x": a_x,
        "c_x": c_x,
        "product": sympy.Union(*product),
        "t_low": t_a,
        "t_high": t_b,
        "t_range": sympy.Interval.open(t_a, t_b),
    }


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        for key, want in _solve(p).items():
            assert p[key] == want, (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q9 (numbers only): f = x³ − 8x² + 5x + 14, B(2 ; 0),
    # m = −11; E(5 ; −36); x < 8/3; −1 < x < 2 or 8/3 < x < 7; 14 < t < 634/27
    p = source_params()
    assert _read(p) == (-8, 5, 14, 2, -11)
    got = _solve(p)
    assert (got["e_x"], got["e_y"]) == (5, -36)
    assert got["concave_down"] == sympy.Interval.open(-sympy.oo, R(8, 3))
    assert got["product"] == sympy.Union(
        sympy.Interval.open(-1, 2), sympy.Interval.open(R(8, 3), 7)
    )
    assert got["t_range"] == sympy.Interval.open(14, R(634, 27))


def test_the_inflection_falls_both_sides_of_b():
    sides = {(solve(*t, gradients(*t)[0])["inflection"] > t[1]) for t in TRIPLES}
    assert sides == {True, False}


def test_every_triple_is_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(300)]
    assert {(p["r1"], p["r2"], p["r3"]) for p in ps} == set(TRIPLES)


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


_KEYS = (
    "e_x",
    "e_y",
    "concave_down",
    "a_x",
    "c_x",
    "product",
    "t_low",
    "t_high",
    "t_range",
)


def _answers(p):
    return [p[k] for k in _KEYS]


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(30):
        inst = eng.instantiate(_ID, seed=seed)
        r = _rate(inst, *_answers(inst.params))
        assert r.marks_awarded == r.marks_possible == 11, seed


def test_the_product_with_one_interval_missing_loses_both_marks():
    inst = _eng().instantiate(_ID, seed=0)
    answers = _answers(inst.params)
    answers[5] = inst.params["product"].args[0]
    assert _rate(inst, *answers).marks_awarded == 9


def test_closed_t_bounds_lose_the_interval():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[8] = sympy.Interval(p["t_low"], p["t_high"])
    assert _rate(inst, *answers).marks_awarded == 9


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert cubic_product_sign_line_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


def _source():
    return _with(_eng().instantiate(_ID, seed=0), **source_params())


def test_the_predicate_passes_the_source():
    assert cubic_product_sign_line_in_scope(_source()) == []


def test_the_predicate_passes_a_wider_draw():
    p = solve(-14, 1, 10, -72)  # A off the window, but well-posed
    assert cubic_product_sign_line_in_scope(_with(_source(), **p)) == []


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"r2": 3}, "not on f"),
        ({"d": 15}, "not on f"),
        ({"m": 0}, "no two rational roots with m < 0"),
        ({"m": -12}, "no two rational roots with m < 0"),
        ({"e_y": -35}, "stored e_y"),
        ({"a_x": -2}, "stored a_x"),
        ({"product": sympy.Interval.open(-1, 2)}, "stored product"),
        ({"t_high": 23}, "stored t_high"),
        ({"t_range": sympy.Interval(14, R(634, 27))}, "stored t_range"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(changes, why):
    reasons = cubic_product_sign_line_in_scope(_with(_source(), **changes))
    assert any(why in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_cubic_product_sign_line
