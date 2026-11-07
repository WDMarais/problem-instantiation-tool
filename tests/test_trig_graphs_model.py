"""
The trig graph families on the problem model: trig_graph_amplitude, _range,
_decreasing, _solve, trig_graph_analysis and sinusoid_and_tan each have a model
whose moves name ops in ``content.steps.trig_graphs``.

The answers are checked against independent computations: the curves sampled on a
fine grid (the range, where a function decreases or is positive, where f ≤ 0), the
equation substituted back at the R-form solutions, the shifted sine compared with
sin(b(x − s)) at sample points, and the asymptotes as the zeros of cos(x − s); and
against the graded params, and by replaying the ops.
Numbers only.
"""

import math

import pytest
import sympy

from content.problems import sinusoid_and_tan, trig_graph_analysis
from content.problems import trig_graph_properties as props
from content.steps import trig_graphs as tg
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_CASES = {
    "amplitude": (props.trig_graph_amplitude, props.amplitude_model),
    "range": (props.trig_graph_range, props.range_model),
    "decreasing": (props.trig_graph_decreasing, props.decreasing_model),
    "solve": (props.trig_graph_solve, props.solve_model),
    "analysis": (trig_graph_analysis.trig_graph_analysis, trig_graph_analysis.model),
    "sin_tan": (sinusoid_and_tan.sinusoid_and_tan, sinusoid_and_tan.model),
}
_SEEDS = range(120)


def _models(name, seeds=_SEEDS):
    prob, model = _CASES[name]
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    for seed in seeds:
        p = eng.instantiate(prob.id, seed=seed).params
        yield seed, p, model(p)


def _sin(x):
    return math.sin(math.radians(x))


def _cos(x):
    return math.cos(math.radians(x))


def _grid(lo, hi, step=0.25):
    """Points strictly inside (lo, hi), off every whole degree."""
    x = lo + 0.13
    while x < hi:
        yield x
        x += step


@pytest.mark.parametrize("name", list(_CASES))
def test_replaying_the_ops_gives_every_stored_result(name):
    seeds = range(30) if name == "sin_tan" else _SEEDS  # crossings is a fine grid
    for seed, _, m in _models(name, seeds):
        got = replay(m, tg.OPS)
        for key, value in m.results().items():
            assert same(got[key], value), (seed, key)


@pytest.mark.parametrize("name", list(_CASES))
def test_the_answers_are_the_graded_params_by_part(name):
    spec = [s for s in _CASES[name][0].verifier_spec if "param_key" in s]
    for seed, p, m in _models(name, range(30)):
        if "part" in spec[0]:
            by_part: dict[str, list[str]] = {}
            for s in spec:
                by_part.setdefault(s["part"], []).append(s["param_key"])
            assert [a.key for a in m.asks] == list(by_part)
            for a in m.asks:
                assert list(a.answers) == by_part[a.key], (seed, a.key)
        else:
            (ask,) = m.asks
            assert list(ask.answers) == [s["param_key"] for s in spec]
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def _fn(name):
    return _sin if name == "sin" else _cos


def test_the_range_is_what_the_curve_reaches():
    for seed, p, m in _models("range"):
        fn, a, n, q, th = (p[k] for k in ("fn", "a", "n", "q", "theta"))
        ys = [a * _fn(fn)(n * x + th) + q for x in _grid(0, 360, 0.5)]
        ans = m.answers()
        assert min(ys) == pytest.approx(int(ans["answer_min"]), abs=1e-3), seed
        assert max(ys) == pytest.approx(int(ans["answer_max"]), abs=1e-3), seed


def test_the_curve_falls_on_the_decreasing_interval_and_not_just_outside():
    for seed, p, m in _models("decreasing"):
        fn, a, n = p["fn"], p["a"], p["n"]
        ans = m.answers()
        lo, hi = int(ans["answer_lower"]), int(ans["answer_upper"])

        def slope(x):
            return a * (_fn(fn)(n * (x + 0.01)) - _fn(fn)(n * x))

        assert all(slope(x) < 0 for x in _grid(lo, hi)), seed
        assert slope(lo - 1) > 0 and slope(hi + 1) > 0, seed


def test_the_rform_solutions_satisfy_the_equation():
    for seed, p, m in _models("solve"):
        a, b, n, k = p["a"], p["b"], p["n"], p["k"]
        for key in ("answer_x1", "answer_x2"):
            x = m.answers()[key]
            assert 0 <= x < 360 / n, seed
            assert a * _sin(n * x) - b * _cos(n * x) == pytest.approx(k), seed


def _pieces(s):
    """A union of intervals as (lo, hi, lo_open, hi_open) floats, so membership is
    tested in Python (sympy's ``in`` on a grid is minutes per family)."""
    parts = s.args if isinstance(s, sympy.Union) else (s,)
    assert all(isinstance(iv, sympy.Interval) for iv in parts), s
    return [
        (float(iv.start), float(iv.end), iv.left_open, iv.right_open) for iv in parts
    ]


def _inside(pieces, x):
    return any(
        (lo < x if lo_open else lo <= x) and (x < hi if hi_open else x <= hi)
        for lo, hi, lo_open, hi_open in pieces
    )


def _sample_set(s, keep):
    """Every grid point in [−180; 180] is in ``s`` exactly when ``keep`` holds."""
    pieces = _pieces(s)
    return all(_inside(pieces, x) == keep(x) for x in _grid(-180, 180))


def test_the_analysis_sets_are_where_the_curves_say():
    for seed, p, m in _models("analysis"):
        a, q, b, s = p["a"], p["q"], p["b"], p["shift_deg"]
        ans = m.answers()
        assert ans["answer_range"] == sympy.Interval(q - abs(a), q + abs(a)), seed
        assert int(ans["answer_period"]) * b == 360, seed

        def fprime(x):
            return -a * _sin(x)

        assert _sample_set(ans["answer_increasing"], lambda x: fprime(x) > 0), seed
        assert _sample_set(
            ans["answer_prod_negative"], lambda x: _sin(b * x) * fprime(x) < 0
        ), seed
        assert _sample_set(
            ans["answer_f_nonpositive"], lambda x: a * _cos(x) + q <= 0
        ), seed
        h = sympy.lambdify(tg.X, ans["answer_shift"])
        for x in (-170.3, -61.7, 12.9, 98.1):
            assert h(math.radians(x)) == pytest.approx(_sin(b * (x - s))), seed


def test_the_sin_tan_answers_follow_from_the_curves():
    for seed, p, m in _models("sin_tan", range(40)):
        fn, a, ph, k, x0, s = (p[key] for key in ("fn", "a", "p", "k", "x0", "shift"))
        ans = m.answers()
        assert ans["answer_amplitude"] == abs(a), seed
        f = lambda x: a * _fn(fn)(x - ph)  # noqa: E731
        sign = 1 if p["rel"] == "ge" else -1
        assert _sample_set(
            ans["answer_deriv"], lambda x: sign * (f(x + 0.01) - f(x)) > 0
        ), seed
        want = k * math.tan(math.radians(x0)) - f(x0)
        assert float(ans["answer_diff"]) == pytest.approx(want, abs=1e-9), seed
        asym = (int(ans["answer_asym_1"]), int(ans["answer_asym_2"]))
        assert all(abs(_cos(x - s)) < 1e-12 for x in asym), seed
        assert [x for x in range(-179, 180) if abs(_cos(x - s)) < 1e-12] == list(asym)
