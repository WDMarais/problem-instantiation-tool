"""
Calculus — ``speed_distance`` (2024 Nov P1 Q10: motion given by its speed; the
greatest speed, and the distance to where it stops).

The generator's answers are never trusted: from the printed s′ alone, the greatest
speed is found by maximising s′ afresh, the stop as s′'s positive real root, s as
the antiderivative with s(0) = 0 (checked by differentiating back), and the
distance by integrating s′ from 0 to the stop. Every mark is round-tripped through
the verifier, the model is replayed, and the F1 predicate is exercised both ways.
Numbers only.
"""

import types

import sympy

from content.problems import speed_distance as module
from content.problems.speed_distance import speed_distance
from content.scope.speed_distance import speed_distance_in_scope
from content.steps.cubic import NotOneRootError, only_positive, undo_derivative
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["t_max", "max_speed", "t_stop", "distance_fn", "distance"]
_SEEDS = range(200)
_t = sympy.Symbol("t")


def _eng():
    return Engine(registry=InMemoryRegistry({speed_distance.id: speed_distance}))


def _params():
    eng = _eng()
    for seed in _SEEDS:
        yield seed, eng.instantiate(speed_distance.id, seed=seed).params


def test_every_answer_matches_an_independent_solve():
    for seed, p in _params():
        v = p["speed"]
        top = sympy.maximum(v, _t, sympy.Interval(0, sympy.oo))
        assert p["max_speed"] == top, seed
        assert v.subs(_t, p["t_max"]) == top, seed
        (stop,) = [r for r in sympy.Poly(v, _t).real_roots() if r > 0]
        assert p["t_stop"] == stop, seed
        s = p["distance_fn"]
        assert sympy.expand(sympy.diff(s, _t) - v) == 0, seed
        assert s.subs(_t, 0) == 0, seed
        assert p["distance"] == sympy.integrate(v, (_t, 0, stop)), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q10: s′(t) = −3t² + 18t; greatest speed 27 at t = 3, it stops
    # at t = 6, s(t) = −t³ + 9t², 108 (numbers only)
    v = -3 * _t**2 + 18 * _t
    p = {
        "speed": v,
        "t_max": 3,
        "max_speed": 27,
        "t_stop": 6,
        "distance_fn": -(_t**3) + 9 * _t**2,
        "distance": 108,
    }
    m = module.model(p)
    got = replay(m, module.OPS)
    assert all(same(got[k], val) for k, val in m.results().items())
    assert all(same(got[k], p[k]) for k in _KEYS)


def test_the_steps_refuse_what_they_cannot_read():
    try:
        only_positive(frozenset((-1, 2, 3)))
    except NotOneRootError:
        pass
    else:
        raise AssertionError("took two positive roots")
    assert undo_derivative(-6 * _t**2 + 6 * _t + 12) == -2 * _t**3 + 3 * _t**2 + 12 * _t


def test_draws_exercise_variety():
    ps = [p for _, p in _params()]
    assert {p["m"] for p in ps} == {1, 2}
    assert {p["t_stop"] for p in ps} == set(range(2, 11))
    # starting from rest (the source's case) and starting already moving
    assert 0 < sum(p["r"] == 0 for p in ps) < len(ps)
    assert len({p["speed"] for p in ps}) > 40


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(speed_distance.id, seed=seed))
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(speed_distance.id, seed=0)
    p = inst.params
    # s′ integrated with the coefficients left as they were (no 1/(n + 1))
    slip = sympy.expand(p["speed"] * _t)
    assert _rate(inst, {"distance_fn": slip}).marks_awarded == 4
    # the time of the greatest speed given as the speed
    assert _rate(inst, {"max_speed": p["t_max"]}).marks_awarded == 4


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in list(_params())[:60]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in speed_distance.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in list(_params())[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(speed_distance.id, seed=seed)
        assert speed_distance_in_scope(inst) == [], seed


def _stem(v):
    return types.SimpleNamespace(params={"speed": sympy.expand(v)})


def test_predicate_accepts_the_source_and_a_moving_start():
    assert speed_distance_in_scope(_stem(-3 * _t**2 + 18 * _t)) == []
    assert speed_distance_in_scope(_stem(-3 * (_t - 3) * (_t + 1))) == []


def test_predicate_rejects_an_upward_speed():
    reasons = speed_distance_in_scope(_stem(3 * _t**2 - 18 * _t))
    assert any("opens up" in why for why in reasons)


def test_predicate_rejects_fractional_distance_coefficients():
    (why,) = speed_distance_in_scope(_stem(-2 * _t**2 + 8 * _t))
    assert "fractional" in why


def test_predicate_rejects_a_stop_at_an_irrational_time():
    reasons = speed_distance_in_scope(_stem(-3 * _t**2 + 6 * _t + 3))
    assert any("not one whole time" in why for why in reasons)


def test_predicate_rejects_a_half_time_greatest_speed():
    # s′ = −6(t − 3)t: stops at 3, fastest at 3/2
    (why,) = speed_distance_in_scope(_stem(-6 * (_t - 3) * _t))
    assert "s″ = 0" in why


# --- template + registration ------------------------------------------------


def test_template_builds_two_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.calculus import template_speed_distance

    for _, p in list(_params())[:30]:
        for detail in ("full", "short"):
            card = template_speed_distance(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [3, 5]
            assert [sp.auto_marks for sp in card.subparts] == [2, 3]
            assert all(sp.memo_steps for sp in card.subparts)
            assert sympy.latex(p["speed"]) in card.display_math
    assert PROBLEMS[speed_distance.id].template is template_speed_distance
