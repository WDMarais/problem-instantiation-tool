"""
``parabola_at_hyperbola_centre`` (2025 November P1 Q5): f turns at P, where the
asymptotes of g = k/(x − p) + q meet, and the two graphs meet at D.

The generator's answers are never trusted: k, p, q and D are read off the printed
stem, and f's equation off 5.4's show-that. f must be the parabola through D that
turns at (p ; q). Its x-intercepts come from the quadratic formula, T from g = 0,
and the tangent from f′. Each x-set is checked by membership on a grid of
quarters, the ends checked exactly. Every mark is round-tripped through the
verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import re

import pytest
import sympy

from content.problems.parabola_at_hyperbola_centre import (
    DRAWS,
    parabola_at_hyperbola_centre,
    solve,
    source_params,
)
from content.scope.parabola_at_hyperbola_centre import (
    parabola_at_hyperbola_centre_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.functions import template_parabola_at_hyperbola_centre

_SEEDS = range(200)
_ID = parabola_at_hyperbola_centre.id
X = sympy.Symbol("x")
R = sympy.Rational


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: parabola_at_hyperbola_centre}))


def _latex_poly(tex):
    """'-\\frac{1}{2}x^{2} + 3x + \\frac{7}{2}' as a SymPy expression."""
    py = re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"(\1/\2)", tex)
    py = py.replace("x^{2}", "x**2")
    py = re.sub(r"(\d|\))x", r"\1*x", py)
    return sympy.sympify(py, locals={"x": X}, rational=True)


def _read(params):
    """(k, p, q, D, the printed f)."""
    card = template_parabola_at_hyperbola_centre(params)
    stem = card.instruction
    k, p, q = (
        int(v)
        for v in re.search(
            r"g\(x\) = (-)?\\dfrac\{(\d+)\}\{x - (\d+)\} \+ (\d+)", stem
        ).group(2, 3, 4)
    )
    k = -k  # the stem prints k < 0 as a minus before the fraction
    assert "= -\\dfrac" in stem
    d_x, d_y = (int(v) for v in re.search(r"D\((\d+);\\ (-?\d+)\)", stem).groups())
    shown = re.search(r"\$f\(x\) = (.+)\$\.$", card.subparts[4].instruction).group(1)
    return k, p, q, (d_x, d_y), _latex_poly(shown)


def _agrees(stored, holds, lo, hi):
    """``holds`` and membership of ``stored`` agree at every quarter in [lo, hi]."""
    for i in range(int(4 * lo), int(4 * hi) + 1):
        v = R(i, 4)
        verdict = holds(v)
        if verdict is None:  # undefined there
            assert not stored.contains(v), v
            continue
        assert bool(stored.contains(v)) == verdict, v


def _check(params):
    """Every graded answer, checked against the printed numbers."""
    k, p, q, (d_x, d_y), f = _read(params)
    a = R(d_y - q, (d_x - p) ** 2)
    assert sympy.expand(f - (a * (X - p) ** 2 + q)) == 0  # 5.4's f is right
    assert sympy.Poly(f, X).LC() < 0

    def fx(v):
        return f.subs(X, v)

    def gx(v):
        return None if v == p else R(k) / (v - p) + q

    assert gx(d_x) == d_y
    big_a, big_b, big_c = (sympy.Poly(f, X).coeff_monomial(X**e) for e in (2, 1, 0))
    disc = big_b**2 - 4 * big_a * big_c
    roots = sorted((-big_b + sg * sympy.sqrt(disc)) / (2 * big_a) for sg in (1, -1))
    t_x = p - R(k, q)
    assert gx(t_x) == 0
    lo, hi = roots[0] - 4, roots[1] + 4
    _agrees(params["domain_set"], lambda v: v != p or None, lo, hi)
    _agrees(params["g_below_set"], lambda v: None if v == p else gx(v) <= fx(v), lo, hi)
    _agrees(params["below_d_set"], lambda v: fx(v) < d_y, lo, hi)
    top = max(fx(R(i, 4)) for i in range(int(4 * lo), int(4 * hi) + 1))
    assert params["range_set"] == sympy.Interval(-sympy.oo, top)
    slope = sympy.diff(f, X).subs(X, d_x)
    return {
        "m_point": (roots[0], 0),
        "t_x": t_x,
        "mt": t_x - roots[0],
        "tangent_rhs": sympy.expand(slope * (X - d_x) + d_y),
    }


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        got = _check(p)
        assert tuple(p["m_point"]) == got["m_point"], seed
        assert (p["t_x"], p["mt"]) == (got["t_x"], got["mt"]), seed
        assert sympy.expand(p["tangent_rhs"] - got["tangent_rhs"]) == 0, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q5 (numbers only): g = −4/(x − 3) + 8, D(5 ; 6);
    # x ≠ 3; y ≤ 8; 3 < x ≤ 5; x < 1 or x > 5; f = −½x² + 3x + 7/2;
    # M(−1 ; 0), T(7/2 ; 0), MT = 9/2; y = −2x + 16
    p = source_params()
    k, h, q, d, f = _read(p)
    assert (k, h, q, d) == (-4, 3, 8, (5, 6))
    assert sympy.expand(f - (-(X**2) / 2 + 3 * X + R(7, 2))) == 0
    got = _check(p)
    assert got["m_point"] == (-1, 0)
    assert (got["t_x"], got["mt"]) == (R(7, 2), R(9, 2))
    assert got["tangent_rhs"] == 16 - 2 * X
    assert p["g_below_set"] == sympy.Interval.Lopen(3, 5)


def test_every_draw_is_drawn():
    eng = _eng()
    drawn = {
        (p["p"], p["q"], p["k"], p["s"])
        for p in (eng.instantiate(_ID, seed=s).params for s in range(1500))
    }
    assert len(drawn) > 0.9 * len(DRAWS)
    assert {d[3] for d in drawn} == {1, 2, 3, 4}


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


_KEYS = (
    "domain_set",
    "range_set",
    "g_below_set",
    "below_d_set",
    "m_point",
    "t_x",
    "mt",
    "tangent_rhs",
)


def _answers(p):
    return [p[k] for k in _KEYS]


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        r = _rate(inst, *_answers(inst.params))
        assert r.marks_awarded == r.marks_possible == 10, seed


def test_an_open_end_at_d_loses_both_marks():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[2] = sympy.Interval.open(p["p"], p["d_x"])
    assert _rate(inst, *answers).marks_awarded == 8


def test_an_open_range_loses_the_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[1] = sympy.Interval.open(-sympy.oo, p["q"])
    assert _rate(inst, *answers).marks_awarded == 9


def test_the_decimal_mt_earns_the_mark():
    inst = _eng().instantiate(_ID, seed=0)
    answers = _answers(inst.params)
    answers[6] = round(float(inst.params["mt"]), 2)
    assert _rate(inst, *answers).marks_awarded == 10


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert parabola_at_hyperbola_centre_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


def _source():
    return _with(_eng().instantiate(_ID, seed=0), **source_params())


def test_the_predicate_passes_the_source():
    assert parabola_at_hyperbola_centre_in_scope(_source()) == []


def test_the_predicate_passes_a_wider_draw():
    p = solve(2, 25, -1, 1)  # q = 25, past the draw's 16; n = 5
    assert parabola_at_hyperbola_centre_in_scope(_with(_source(), **p)) == []


def test_the_predicate_rejects_m_right_of_the_y_axis():
    p = solve(7, 18, -18, 1)  # n = 1 < p: M(6 ; 0)
    reasons = parabola_at_hyperbola_centre_in_scope(_with(_source(), **p))
    assert any("not whole with M < 0" in r for r in reasons), reasons


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"k": 4}, "not k < 0"),
        ({"d_y": 7}, "not on g's right branch"),
        ({"d_x": 1, "d_y": 10}, "not on g's right branch"),
        ({"q": 2, "d_y": 0}, "not above the x-axis"),
        ({"t_x": 4}, "stored t_x"),
        ({"mt": 5}, "stored mt"),
        ({"range_set": sympy.Interval.open(-sympy.oo, 8)}, "stored range_set"),
        ({"g_below_set": sympy.Interval.open(3, 5)}, "stored g_below_set"),
        ({"tangent_rhs": 16 + 2 * X}, "stored tangent_rhs"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(changes, why):
    reasons = parabola_at_hyperbola_centre_in_scope(_with(_source(), **changes))
    assert any(why in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_parabola_at_hyperbola_centre
