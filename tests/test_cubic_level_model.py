"""
Calculus — ``cubic_level_model`` (the shared-stem compound, NSC P1 calculus in
context: a cubic model on an interval).

The generator's answers are never trusted: from each instance's presented a, q
and c, V is sampled at every whole day of the interval to find where it is least
or greatest, and its day-to-day changes compared to find where it changes
fastest, then both are confirmed exactly by V′ = 0 and V″ = 0 in SymPy. All five
marks are round-tripped through the verifier, and the F1 predicate is exercised
both ways.
"""

import types

import sympy

from content.problems.cubic_level_model import cubic_level_model, v_of
from content.scope.cubic_level_model import cubic_level_model_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["start", "derivative", "t_extreme", "second_derivative", "t_fastest"]
_SEEDS = range(150)
_t = sympy.Symbol("t")


def _eng():
    return Engine(registry=InMemoryRegistry({cubic_level_model.id: cubic_level_model}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _solve(a, q, c) -> dict:
    v = v_of(a, q, c)
    days = [int(v.subs(_t, d)) for d in range(q + 1)]
    pick = min if a > 0 else max
    t_ext = days.index(pick(days[1:-1]))
    # the rate is fastest where V′ is extreme; V′ is exact at whole days
    vp = sympy.diff(v, _t)
    rates = [vp.subs(_t, d) for d in range(q + 1)]
    t_fast = rates.index(pick(rates))
    assert set(sympy.solve(vp, _t)) == {0, t_ext}
    assert sympy.solve(sympy.diff(v, _t, 2), _t) == [t_fast]
    return {
        "start": days[0],
        "derivative": vp,
        "t_extreme": t_ext,
        "second_derivative": sympy.diff(v, _t, 2),
        "t_fastest": t_fast,
    }


def test_every_answer_matches_a_day_by_day_run_of_the_model():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cubic_level_model.id, seed=seed).params
        got = _solve(p["a"], p["q"], p["c"])
        for key in _KEYS:
            assert sympy.expand(p[key] - got[key]) == 0, (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q9: on 0 ≤ t ≤ 15, V′ = 0 at t = 10 (t = 0 the start) and
    # V″ = 0 at t = 5 (numbers, not words)
    got = _solve(1, 15, 600)
    assert (got["t_extreme"], got["t_fastest"]) == (10, 5)


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(cubic_level_model.id, seed=s).params for s in _SEEDS]
    assert len({(p["a"], p["q"], p["c"]) for p in ps}) > 100
    assert len({p["start"] for p in ps}) > 90
    assert {p["extreme_word"] for p in ps} == {"least", "greatest"}
    # both times are fixed by q (2q/3 and q/3): nine intervals, nine of each
    assert len({p["t_extreme"] for p in ps}) == 9


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(cubic_level_model.id, seed=seed))
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(cubic_level_model.id, seed=3)
    p = inst.params
    # the classic slips: t = 0 kept as the extreme, the endpoint as the fastest
    assert _rate(inst, {"t_extreme": 0}).marks_awarded == 4
    assert _rate(inst, {"t_fastest": p["q"]}).marks_awarded == 4


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cubic_level_model.id, seed=seed)
        assert cubic_level_model_in_scope(inst) == [], seed


def _source(**changes):
    p = {"a": 1, "q": 15, "c": 600, "extreme_word": "least"}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert cubic_level_model_in_scope(_source()) == []


def test_predicate_rejects_a_turning_point_off_the_whole_days():
    (why,) = cubic_level_model_in_scope(_source(q=10))
    assert "not one whole day" in why


def test_predicate_rejects_the_wrong_extreme():
    (why,) = cubic_level_model_in_scope(_source(extreme_word="greatest"))
    assert "not the greatest" in why


def test_predicate_rejects_a_volume_that_runs_dry():
    # V(10) = 100·(−5) + 400 = −100
    (why,) = cubic_level_model_in_scope(_source(c=400))
    assert "not positive" in why


# --- template + registration ------------------------------------------------


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.calculus import template_cubic_level_model

    p = _eng().instantiate(cubic_level_model.id, seed=2).params
    for detail in ("full", "short"):
        card = template_cubic_level_model(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [2, 3, 2]
        assert [sp.auto_marks for sp in card.subparts] == [1, 2, 2]
        assert all(sp.memo_steps for sp in card.subparts)
        # memo lines are LaTeX bodies: a $ inside one breaks it out of math
        assert not any("$" in step for sp in card.subparts for step in sp.memo_steps)
    assert rf"(t - {p['q']})" in template_cubic_level_model(p).display_math
    assert PROBLEMS[cubic_level_model.id].template is template_cubic_level_model


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "9"]
    assert [rs.slot.number for rs in rows] == ["9", "9.1", "9.2", "9.3"]
    assert [rs.slot.marks for rs in rows[1:]] == [2, 3, 2]
    assert not any(rs.warnings or rs.mark_warning for rs in rows)
