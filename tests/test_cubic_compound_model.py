"""
The cubic compounds on the problem model: cubic_double_root, cubic_shared_analysis,
cubic_graph_analysis and cubic_level_model each have a model with one ask per
graded part, naming ops in ``content.steps.cubic``.

The answers are checked against independent solves (values of h, polynomial
division, grids, the true f the graph-reading model never sees), against the
graded params, and by replaying the ops. Numbers only.
"""

import pytest
import sympy

from content.problems import (
    cubic_double_root,
    cubic_graph_analysis,
    cubic_level_model,
    cubic_shared_analysis,
)
from content.steps.cubic import (
    NotOneRootError,
    NotOnSideError,
    only_other,
    root_on_side,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_MODULES = [
    cubic_double_root,
    cubic_shared_analysis,
    cubic_graph_analysis,
    cubic_level_model,
]
_SEEDS = range(120)
_GRAPH_SEEDS = range(40)  # solveset makes each draw ~0.4 s to replay
x, t = sympy.symbols("x t")


def _name(mod):
    return mod.__name__.rsplit(".", 1)[1]


def _models(mod, seeds=_SEEDS):
    prob = getattr(mod, _name(mod))
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    for seed in seeds:
        p = eng.instantiate(prob.id, seed=seed).params
        yield seed, p, mod.model(p)


@pytest.mark.parametrize("mod", _MODULES, ids=_name)
def test_replaying_the_ops_gives_every_stored_result(mod):
    seeds = _GRAPH_SEEDS if mod is cubic_graph_analysis else _SEEDS
    for seed, _, m in _models(mod, seeds):
        got = replay(m, mod.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("mod", _MODULES, ids=_name)
def test_each_ask_answers_its_parts_graded_keys(mod):
    by_part: dict[str, list[str]] = {}
    for s in getattr(mod, _name(mod)).verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p, m in _models(mod, range(20)):
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def test_double_root_answers_from_values_and_division():
    for seed, p, m in _models(cubic_double_root):
        g, ans = m.givens, m.answers()

        def h(v):
            return g["a"] * (v - g["c_x"]) ** 2 * (v - g["a_x"])

        for v in (-2, -1, 1, 2, 3):
            assert h(v) == g["a"] * v**3 + ans["p"] * v**2 + ans["q"] * v + ans["r"]
        assert ans["ob"] == abs(h(0)), seed

        xi = ans["inflection_x"]

        def bend(c):  # h(c − 1) − 2h(c) + h(c + 1)
            return h(c - 1) - 2 * h(c) + h(c + 1)

        assert bend(xi) == 0 and bend(xi - 2) * bend(xi + 2) < 0, seed
        assert ans["inflection_y"] == h(xi), seed

        line, xt = ans["tangent_rhs"], ans["tangent_x"]
        assert sympy.Poly(line, x).coeff_monomial(x) == g["m"], seed
        touch = sympy.expand(h(x) - line)
        assert sympy.rem(touch, (x - xt) ** 2, x) == 0, seed


def test_the_greatest_gap_beats_a_fine_grid():
    for seed, p, m in _models(cubic_shared_analysis, range(60)):
        g = m.givens
        f = g["f"]
        d = sympy.lambdify(x, -2 * sympy.diff(f, x) - f)
        lo, hi = g["lo"], g["hi"]
        grid = [d(lo + (hi - lo) * i / 400) for i in range(1, 400)]
        best = float(m.answers()["d_max"])
        assert max(abs(v) for v in grid) <= abs(best) + 1e-9, seed
        assert min(abs(abs(v) - abs(best)) for v in grid) < 1e-3, seed


def test_the_turning_points_beat_their_neighbours():
    for seed, p, m in _models(cubic_shared_analysis, range(60)):
        f, ans = m.givens["f"], m.answers()
        x2, y2 = ans["x2"], ans["y2"]
        eps = sympy.Rational(1, 100)
        assert f.subs(x, x2) == y2, seed
        assert (f.subs(x, x2 - eps) - y2) * (f.subs(x, x2 + eps) - y2) > 0, seed


def test_every_set_read_off_the_graph_holds_for_the_true_f():
    for seed, p, m in _models(cubic_graph_analysis, _GRAPH_SEEDS):
        f = p["f_expanded"]  # never given to the model
        f1, f2 = sympy.diff(f, x), sympy.diff(f, x, 2)
        g, ans = m.givens, m.answers()
        h = g["h"]
        for k in range(-30, 31):
            v = sympy.Rational(2 * k + 1, 4)  # off every whole-number boundary
            d1, d2 = f1.subs(x, v), f2.subs(x, v)
            want = d1 < 0 if g["sign_ask"] == "<" else d1 > 0
            assert (v in ans["f_prime_set"]) == want, (seed, v)
            up = d2 > 0
            assert (v in ans["concave_set"]) == (up == (g["concave_ask"] == "up"))
            assert (v in ans["shifted_set"]) == (f1.subs(x, v - h) > 0), (seed, v)
            assert (v in ans["product_set"]) == (d1 * d2 < 0), (seed, v)
        assert ans["derivative_roots"] == frozenset(sympy.solve(f1, x)), seed
        assert sympy.solve(f2, x) == [ans["inflection_x"]], seed
        roots_of = (lambda k: f - k) if g["k_form"] == "equals" else (lambda k: f + k)
        for k in range(-45, 46, 3):
            kk = sympy.Rational(2 * k + 1, 2)
            three = len(sympy.real_roots(sympy.Poly(roots_of(kk), x))) == 3
            assert (kk in ans["k_set"]) == three, (seed, kk)


def test_the_level_model_extremes_win_on_a_grid():
    for seed, p, m in _models(cubic_level_model):
        v, q = m.givens["V"], m.givens["q"]
        ans = m.answers()
        values = [v.subs(t, k) for k in range(q + 1)]
        assert values[0] == ans["start"], seed
        te = ans["t_extreme"]
        best = min(values) if p["a"] > 0 else max(values)
        assert v.subs(t, te) == best and values.count(best) == 1, seed
        # a central difference is V′ plus a constant for a cubic, so it peaks
        # where V′ does
        eps = sympy.Rational(1, 1000)
        rate = [(v.subs(t, k + eps) - v.subs(t, k - eps)) / (2 * eps) for k in range(q)]
        fastest = min(rate) if p["a"] > 0 else max(rate)
        assert rate.index(fastest) == ans["t_fastest"], seed


def test_a_slip_in_the_inflection_x_is_followed_through_to_its_y():
    # numbers only: h″ = 0 solved one off; h there earns follow-through
    _, p, m = next(_models(cubic_double_root))
    g = m.givens
    xi = p["inflection_x"] + 1
    yi = g["a"] * (xi - g["c_x"]) ** 2 * (xi - g["a_x"])
    typed = {"inflection_x": xi, "inflection_y": yi}
    status = {
        v.name: v.status
        for v in check(m, cubic_double_root.OPS, typed)
        if v.ask == "inflection" and v.name in typed
    }
    assert status == {"inflection_x": "wrong", "inflection_y": "follow_through"}


def test_a_slip_in_x_star_is_followed_through_to_the_gap():
    # numbers only: d′ = 0 solved with the wrong root; d there earns follow-through
    _, p, m = next(_models(cubic_shared_analysis))
    wrong = p["x_star"] + 1
    typed = {"x_star": wrong, "d_max": p["d"].subs(x, wrong)}
    status = {
        v.name: v.status
        for v in check(m, cubic_shared_analysis.OPS, typed)
        if v.ask == "max_distance" and v.name in typed
    }
    assert status == {"x_star": "wrong", "d_max": "follow_through"}


def test_the_ops_refuse_what_they_cannot_do():
    with pytest.raises(NotOnSideError):
        root_on_side(frozenset((1, 2)), 0, "to the right of C")  # both are
    with pytest.raises(NotOnSideError):
        root_on_side(frozenset((1, 5)), 3, "above C")
    assert root_on_side(frozenset((1, 5)), 3, "between B and C") == 1
    with pytest.raises(NotOneRootError):
        only_other(frozenset((2,)), 2)
