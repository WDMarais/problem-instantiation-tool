"""
sine_compound_equation (2023 Nov P2 Q5.3): derive sin(A ∓ B) from cos(A − B), then
the general solution of an equation whose left side is that expansion read
backwards. Both parts are hand-marked, so the memo's families are what is checked:
against every whole degree in two turns where the printed equation holds (in
floats), since every solution is a whole degree. Numbers only.
"""

import math

import pytest

from content.problems import sine_compound_equation as module
from content.problems.sine_compound_equation import sine_compound_equation
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry


def _eng():
    return Engine(
        registry=InMemoryRegistry({sine_compound_equation.id: sine_compound_equation})
    )


def _all_params(n=200):
    eng = _eng()
    return [
        (seed, eng.instantiate(sine_compound_equation.id, seed=seed).params)
        for seed in range(n)
    ]


def _holds(p, d) -> bool:
    """The printed equation at x = d degrees, in floats."""
    a, x = math.radians(p["a"]), math.radians(d)
    if p["a_first"]:
        left = math.sin(a) * math.cos(x) + p["op"] * math.cos(a) * math.sin(x)
    else:
        left = math.sin(x) * math.cos(a) - math.cos(x) * math.sin(a)
    right = (math.cos if p["rhs"] == "cos" else math.sin)(2 * x)
    return abs(left - right) < 1e-9


def _family(base, period, lo, hi):
    base, period = int(base), int(period)
    return {x for x in range(lo, hi) if (x - base) % period == 0}


def test_the_two_families_are_every_solution():
    lo, hi = -360, 360
    for seed, p in _all_params():
        scanned = {d for d in range(lo, hi) if _holds(p, d)}
        ours = _family(p["base1"], p["period1"], lo, hi) | _family(
            p["base2"], p["period2"], lo, hi
        )
        assert scanned == ours, seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(300)]
    assert {(p["op"], p["a_first"]) for p in ps} == set(module.LEFTS)
    assert {p["rhs"] for p in ps} == set(module.RIGHTS)
    assert len({p["a"] for p in ps}) > 20


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_both_parts_are_hand_marked():
    assert sine_compound_equation.verifier_spec == []
    for _, p in _all_params(10):
        m = module.model(p)
        assert [a.key for a in m.asks] == ["derive", "general"]
        assert all(a.answers == () for a in m.asks)


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_prints_the_equation_and_the_families(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_sine_compound_equation

    for _, p in _all_params(60):
        card = template_sine_compound_equation(p, detail=detail)
        derive, general = card.subparts
        pm = "+" if p["op"] > 0 else "-"
        assert rf"\sin(A {pm} B)" in derive.instruction
        assert rf"{p['a']}^\circ" in general.instruction
        assert rf"\{p['rhs']} 2x" in general.instruction
        last = general.memo_steps[-1]
        for b, t in ((p["base1"], p["period1"]), (p["base2"], p["period2"])):
            assert rf"x = {b}^\circ + k \cdot {t}^\circ" in last
        assert [s.marks for s in card.subparts] == [3, 5]
    tmpl = PROBLEMS[sine_compound_equation.id].template
    assert tmpl is template_sine_compound_equation
