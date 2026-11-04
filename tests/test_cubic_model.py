"""
The single-ask cubic families on the problem model: cubic_stationary_points,
concavity_inflection, tangent_line and motion_calculus each have a model whose
givens are what the card prints and whose one ask names ops in
``content.steps.cubic``.

The answers are checked against independent solves that never differentiate by
rule (neighbouring values, finite differences, polynomial division, the
first-principles limit), against the graded params, and by replaying the ops.
Numbers only.
"""

import pytest
import sympy

from content.problems import (
    concavity_inflection,
    cubic_stationary_points,
    motion_calculus,
    tangent_line,
)
from content.steps.cubic import (
    FlatSecondDerivativeError,
    NotOneRootError,
    NoVariableError,
    concavity_at,
    derivative,
    only_zero,
    zero_between,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_MODULES = [
    cubic_stationary_points,
    concavity_inflection,
    tangent_line,
    motion_calculus,
]
_SEEDS = range(200)
x, t, h = sympy.symbols("x t h")


def _problem(mod):
    return getattr(mod, mod.__name__.rsplit(".", 1)[1])


def _models(mod):
    prob = _problem(mod)
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    for seed in _SEEDS:
        p = eng.instantiate(prob.id, seed=seed).params
        yield seed, p, mod.model(p)


@pytest.mark.parametrize("mod", _MODULES, ids=lambda m: m.__name__.rsplit(".", 1)[1])
def test_replaying_the_ops_gives_every_stored_result(mod):
    for seed, _, m in _models(mod):
        got = replay(m, mod.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("mod", _MODULES, ids=lambda m: m.__name__.rsplit(".", 1)[1])
def test_the_answers_are_the_graded_params_in_order(mod):
    keys = [s["param_key"] for s in _problem(mod).verifier_spec]
    for seed, p, m in _models(mod):
        (ask,) = m.asks
        assert list(ask.answers) == keys
        assert all(same(m.answers()[k], p[k]) for k in keys), seed


def test_turning_points_beat_their_neighbours():
    for seed, _, m in _models(cubic_stationary_points):
        f = m.givens["f"]
        ans = m.answers()
        kinds = dict(ans["classification"])
        for x0, y0 in ans["tp_coords"]:
            assert f.subs(x, x0) == y0, seed
            left = f.subs(x, x0 - sympy.Rational(1, 100))
            right = f.subs(x, x0 + sympy.Rational(1, 100))
            want = "local_max" if left < y0 > right else "local_min"
            assert (left - y0) * (right - y0) > 0 and kinds[x0] == want, seed
        assert ans["stationary_x"] == frozenset(kinds), seed


def test_the_second_differences_change_sign_at_the_inflection():
    for seed, _, m in _models(concavity_inflection):
        f, ans = m.givens["f"], m.answers()
        xi = ans["inflection_x"]

        def bend(c):  # f(c − 1) − 2f(c) + f(c + 1): the curve's bend around c
            return f.subs(x, c - 1) - 2 * f.subs(x, c) + f.subs(x, c + 1)

        assert bend(xi) == 0 and bend(xi - 2) * bend(xi + 2) < 0, seed
        want = "concave_up" if bend(xi + 2) > 0 else "concave_down"
        assert ans["concavity_right"] == want, seed


def test_the_tangent_touches_the_curve_twice_over():
    for seed, _, m in _models(tangent_line):
        f, x0 = m.givens["f"], m.givens["x0"]
        line = m.answers()["tangent_rhs"]
        assert sympy.rem(sympy.expand(f - line), (x - x0) ** 2, x) == 0, seed


def test_the_velocity_is_the_limit_and_its_maximum_is_the_answer():
    for seed, _, m in _models(motion_calculus):
        s, ans = m.givens["s"], m.answers()
        v = sympy.limit((s.subs(t, t + h) - s) / h, h, 0)
        assert sympy.expand(v - ans["velocity"]) == 0, seed
        grid = [v.subs(t, sympy.Rational(k, 4)) for k in range(0, 41)]
        assert max(grid) == ans["max_velocity"], seed
        assert v.subs(t, ans["t_max"]) == ans["max_velocity"], seed


def test_a_slip_in_the_gradient_is_followed_through_to_the_tangent():
    # numbers only: f′(x₀) with its sign dropped; the line through (x₀; f(x₀))
    # with that gradient earns follow-through
    _, p, m = next(s for s in _models(tangent_line) if s[1]["gradient"] != 0)
    wrong = -p["gradient"]
    typed = {"gradient": wrong, "tangent_rhs": wrong * x + p["y0"] - wrong * p["x0"]}
    status = {v.name: v.status for v in check(m, tangent_line.OPS, typed)}
    assert {k: status[k] for k in typed} == {
        "gradient": "wrong",
        "tangent_rhs": "follow_through",
    }


def test_a_slip_in_the_time_is_followed_through_to_the_velocity():
    # numbers only: a(t) = 0 solved one second late; v at that time earns
    # follow-through
    _, p, m = next(_models(motion_calculus))
    late = p["t_max"] + 1
    typed = {"t_max": late, "max_velocity": p["velocity"].subs(t, late)}
    status = {v.name: v.status for v in check(m, motion_calculus.OPS, typed)}
    assert {k: status[k] for k in typed} == {
        "t_max": "wrong",
        "max_velocity": "follow_through",
    }


def test_the_ops_refuse_what_they_cannot_do():
    with pytest.raises(NotOneRootError):
        only_zero(x**2 - 1)
    with pytest.raises(NotOneRootError):
        zero_between(x * (x - 3), 0, 3)  # both zeros are the ends
    assert zero_between(t * (3 * t - 2 * 9), 0, 9) == 6
    with pytest.raises(FlatSecondDerivativeError):
        concavity_at(6 * x - 12, 2)
    with pytest.raises(NoVariableError):
        derivative(x * t)
