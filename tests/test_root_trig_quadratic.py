"""
root_trig_quadratic (2024 Nov P2 Q6.2): √(a·r² + b·(a reduction of r) + c) = d
on an interval, r = sin x or cos x. The solutions are recomputed in floats from
the printed coefficients: the reduction's sign by evaluating it, the quadratic by
its formula, and the angles by asin/acos over whole turns. Numbers only.
"""

import math

import pytest

from content.problems import root_trig_quadratic as module
from content.problems.root_trig_quadratic import root_trig_quadratic
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _eng():
    return Engine(
        registry=InMemoryRegistry({root_trig_quadratic.id: root_trig_quadratic})
    )


def _all_params(n=300):
    eng = _eng()
    return [
        (seed, eng.instantiate(root_trig_quadratic.id, seed=seed).params)
        for seed in range(n)
    ]


def _fn(name):
    return math.sin if name == "sin" else math.cos


def _f_squared(p, x_deg: float) -> float:
    """The radicand at x, in floats."""
    rfn, base, sign = p["red"]
    x = math.radians(x_deg)
    r = _fn(p["ratio"])(x)
    red = _fn(rfn)(math.radians(base) + sign * x)
    return p["a"] * r * r + p["b"] * red + p["c"]


def _solutions(p) -> list[float]:
    rfn, base, sign = p["red"]
    t = math.radians(37)
    eps = round(_fn(rfn)(math.radians(base) + sign * t) / _fn(p["ratio"])(t))
    a, lin, k = p["a"], p["b"] * eps, p["c"] - p["d"] ** 2
    disc = math.sqrt(lin * lin - 4 * a * k)
    values = [(-lin + s * disc) / (2 * a) for s in (-1, 1)]
    lo, hi, closed = p["interval"]
    out = set()
    for v in values:
        if abs(v) > 1 + 1e-12:
            continue
        v = max(-1.0, min(1.0, v))
        if p["ratio"] == "sin":
            first = math.degrees(math.asin(v))
            bases = (first, 180 - first)
        else:
            first = math.degrees(math.acos(v))
            bases = (first, -first)
        for b in bases:
            for turn in range(-2, 3):
                x = round(b + 360 * turn, 9)
                if lo < x < hi or (closed and lo - 1e-9 <= x <= hi + 1e-9):
                    out.add(round(x, 6))
    return sorted(out)


def test_the_answers_are_every_solution_to_two_places():
    for seed, p in _all_params():
        ours = [float(x) for x in p["answer_x"]]
        theirs = _solutions(p)
        assert len(ours) == len(theirs), seed
        for o, t in zip(ours, theirs):
            assert o == pytest.approx(t, abs=0.0051), seed
            assert _f_squared(p, o) == pytest.approx(p["d"] ** 2, abs=0.01), seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(600)]
    assert {p["ratio"] for p in ps} == set(module.RATIOS)
    assert {p["interval"] for p in ps} == set(module.INTERVALS)
    for ratio in module.RATIOS:
        assert {p["red"] for p in ps if p["ratio"] == ratio} == set(
            module.REDUCTIONS[ratio]
        )
    kinds = {len(p["kept"]) for p in ps}
    assert kinds == {1, 2}
    assert all(p["c"] != 0 and p["answer_x"] for p in ps)
    # the source's: √(6 sin²x − 11 cos(90° + x) + 7) = 2 is in the pool
    assert (6, 11, 3) in module.CASES["one"][(-module.Fraction(1, 3),)]


def test_the_set_scores_and_one_angle_scores_one():
    eng = _eng()
    for seed, p in _all_params(40):
        inst = eng.instantiate(root_trig_quadratic.id, seed=seed)
        typed = frozenset(
            str(x) if x == int(x) else f"{float(x):.2f}" for x in p["answer_x"]
        )
        full = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
        assert full.marks_awarded == 2, seed
        if len(typed) > 1:
            one = frozenset(sorted(typed)[:1])
            part = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(one)]))
            assert part.marks_awarded == 1, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("detail", ["full", "short"])
def test_the_card_prints_the_equation_and_the_method(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_root_trig_quadratic

    for _, p in _all_params(60):
        card = template_root_trig_quadratic(p, detail=detail)
        assert rf"\{p['ratio']}^2 x" in card.instruction
        assert f"f(x) = {p['d']}$" in card.instruction
        steps = card.worked_steps
        assert len(steps) == (6 if detail == "full" else 1)
        if detail == "full":
            assert steps[0].endswith(f"= {p['d'] ** 2}")
    tmpl = PROBLEMS[root_trig_quadratic.id].template
    assert tmpl is template_root_trig_quadratic
