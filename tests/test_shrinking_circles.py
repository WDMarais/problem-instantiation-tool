"""
``shrinking_circles`` (2024 November P1 3): circles each drawn through the last
one's centre and touching it internally — circle k's radius, the total area of the
first N circles, and which circle has a printed diameter.

The generator's answers are never trusted: ``_solve`` builds the circles one at a
time from the printed R (each radius half the last), adds their areas term by
term, and walks down the diameters until one matches D. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Source numbers only.
"""

import types
from collections import defaultdict

import pytest
import sympy

from content.problems.shrinking_circles import shrinking_circles
from content.scope.shrinking_circles import shrinking_circles_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_ID = shrinking_circles.id
_KEYS = [s["param_key"] for s in shrinking_circles.verifier_spec]
_SEEDS = range(200)


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: shrinking_circles}))


def _solve(big_r, k, n_circles, d) -> dict:
    """Every graded result from the printed stem, circle by circle."""
    radii = [sympy.Rational(big_r)]
    while len(radii) < 40:
        radii.append(radii[-1] / 2)
    areas = [sympy.pi * r**2 for r in radii]
    circle = next(i + 1 for i, r in enumerate(radii) if 2 * r == d)
    return {
        "r_k": radii[k - 1],
        "area_1": areas[0],
        "area_ratio": areas[1] / areas[0],
        "S_N": sum(areas[:n_circles]),
        "r_target": d / 2,
        "power": (d / 2) / big_r,
        "circle_n": circle,
    }


def _printed(p):
    return p["R"], p["k"], p["N"], sympy.Rational(p["D"])


def test_every_result_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        want = _solve(*_printed(p))
        for key in _KEYS:
            assert sympy.simplify(p[key] - want[key]) == 0, (seed, key)


def _source(**changes):
    """The source's numbers as params, through the generator's own replay."""
    from content.problems import shrinking_circles as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(R=6, k=3, N=10, D=sympy.Rational(3, 128))
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2024 November P1 Q3, numbers only: R = 6; r3 = 1.5; a = 36π, r = 1/4,
    # S10 ≈ 150.80; diameter 3/128 → radius 3/256, (1/2)^(n−1) = 1/512, n = 10
    got = _source()
    assert got["r_k"] == sympy.Rational(3, 2)
    assert (got["area_1"], got["area_ratio"]) == (36 * sympy.pi, sympy.Rational(1, 4))
    assert round(float(got["S_N"]), 2) == 150.80
    assert got["r_target"] == sympy.Rational(3, 256)
    assert got["power"] == sympy.Rational(1, 512)
    assert got["circle_n"] == 10


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(400)]
    assert len({p["R"] for p in ps}) == 20
    assert {p["k"] for p in ps} == {3, 4, 5}
    assert len({p["N"] for p in ps}) == 11
    assert {p["circle_n"] for p in ps} == set(range(7, 15))
    # D/2R is always a power of 1/2, but D itself is not when R is not one
    assert {sympy.Rational(p["D"]).p for p in ps} != {1}


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(_ID, seed=seed))
        assert r.marks_awarded == 8 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=3)
    # the area ratio taken as the radius ratio, 1/2
    assert _rate(inst, {"area_ratio": sympy.Rational(1, 2)}).marks_awarded == 7


def test_the_sum_takes_a_calculator_decimal():
    eng = _eng()
    inst = eng.instantiate(_ID, seed=0)
    rounded = round(float(inst.params["S_N"]), 2)
    assert _rate(inst, {"S_N": rounded}).marks_awarded == 8


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert shrinking_circles_in_scope(inst) == [], seed


def _in_scope(params):
    return shrinking_circles_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source():
    assert _in_scope(_source()) == []


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"D": sympy.Rational(1, 128)}, "no circle has diameter"),
        ({"D": sympy.Rational(3, 1)}, "circle 3's, found in the radius part"),
        ({"D": 6, "k": 4}, "circle 2's, read off the stem"),
        ({"k": 2}, "read off the stem"),
        ({"N": 2}, "add by hand"),
    ],
)
def test_predicate_rejects(changes, reason):
    p = {**_source(), **changes}
    assert any(reason in r for r in _in_scope(p)), _in_scope(p)


def test_template_builds_three_parts():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_shrinking_circles

    assert PROBLEMS[_ID].template is template_shrinking_circles
    card = template_shrinking_circles(_source())
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("radius", 2, 2),
        ("area_sum", 4, 3),
        ("which_circle", 4, 3),
    ]
    assert "radius of 6 cm" in card.instruction
    assert card.subparts[1].memo_steps[-1].endswith(r"\approx 150{,}80\text{ cm}^2")
    assert r"\frac{3}{128}" in card.subparts[2].instruction
    assert card.subparts[2].memo_steps[-1].startswith(r"n - 1 = 9")


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.shrinking_circles import model

    return model(_eng().instantiate(_ID, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in shrinking_circles.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["radius", "area_sum", "which_circle"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.shrinking_circles import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_wrong_radius_is_followed_through_to_its_circle():
    # numbers only: D halved the wrong way (2D taken as the radius); the power and
    # the circle worked honestly from it earn follow-through, if a circle has it
    from content.problems.shrinking_circles import OPS
    from problem_instantiation_tool.model import check

    m = _model(5)
    d = sympy.Rational(m.givens["D"])
    big_r = m.givens["R"]
    typed = {
        "r_target": 2 * d,
        "power": 2 * d / big_r,
        "circle_n": m.results()["circle_n"] - 2,
    }
    status = {v.name: v.status for v in check(m, OPS, typed) if v.name in typed}
    assert status == {
        "r_target": "wrong",
        "power": "follow_through",
        "circle_n": "follow_through",
    }


def test_a_value_that_is_no_power_of_the_ratio_raises():
    from content.steps.sequences import NotAPowerError, geo_which_term

    with pytest.raises(NotAPowerError):
        geo_which_term(sympy.Rational(1, 2), sympy.Rational(3, 512))
    with pytest.raises(NotAPowerError):
        geo_which_term(1, 4)
