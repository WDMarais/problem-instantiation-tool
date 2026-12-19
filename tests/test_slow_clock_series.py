"""
Sequences and series — ``slow_clock_series`` (the shared-stem compound, NSC P1
geometric series from words: two clocks).

The generator's answers are never trusted: from each instance's presented times,
interval and fractions, clock B is stepped interval by interval with exact
rationals (no series formula), the time read off to the nearest minute, and
"ever" decided by stepping on until the hand passes T or the remaining distance
to S∞ (a/(1 − r), checked against the stepped sums) proves it never will. All
seven marks are round-tripped through the verifier, and the F1 predicate is
exercised both ways.
"""

import collections
import math
import types

import sympy

from content.problems.slow_clock_series import clock, slow_clock_series
from content.scope.slow_clock_series import slow_clock_series_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["n", "a", "r", "s_n", "time", "s_inf", "ever"]
_SEEDS = range(200)


def _eng():
    return Engine(registry=InMemoryRegistry({slow_clock_series.id: slow_clock_series}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _minutes(t: str) -> int:
    h, m = t.split(":")
    return 60 * int(h) + int(m)


def _solve(start, end, b, f, r, target) -> dict:
    n = (_minutes(end) - _minutes(start)) // b
    step, moved = sympy.Rational(f) * b, sympy.Integer(0)
    first = step
    for _ in range(n):
        moved += step
        step *= r
    shown = _minutes(start) + int(math.floor(moved + sympy.Rational(1, 2)))
    k = _minutes(target) - _minutes(start)
    s_inf = first / (1 - sympy.Rational(r))
    # S∞ − Sₙ is what is left to move: the stepped sums agree with the limit
    assert s_inf - moved == step / (1 - sympy.Rational(r))
    ever = "yes" if k < s_inf else "no"
    if ever == "yes":  # step on until the hand passes T, as a check
        while moved < k:
            moved += step
            step *= r
    return {
        "n": n,
        "a": first,
        "r": sympy.Rational(r),
        "s_n": first * (1 - sympy.Rational(r) ** n) / (1 - sympy.Rational(r)),
        "time": clock(shown),
        "s_inf": s_inf,
        "ever": ever,
    }


def _presented(p):
    return p["start"], p["end"], p["b"], p["f"], p["r"], p["target"]


def test_every_answer_matches_a_step_by_step_run_of_the_clock():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(slow_clock_series.id, seed=seed).params
        got = _solve(*_presented(p))
        for key in _KEYS:
            assert p[key] == got[key], (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q3: 12 five-minute intervals in the hour from 9:00, a = 2,5,
    # r = 1/2, so 9:05; S∞ = 5 minutes, so never 9:06 (numbers, not words)
    got = _solve("9:00", "10:00", 5, sympy.Rational(1, 2), sympy.Rational(1, 2), "9:06")
    assert (got["n"], got["a"], got["r"]) == (12, sympy.Rational(5, 2), sympy.S.Half)
    assert got["time"] == "9:05"
    assert (got["s_inf"], got["ever"]) == (5, "no")


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(slow_clock_series.id, seed=s).params for s in _SEEDS]
    assert len({(p["b"], p["duration"], p["f"], p["r"]) for p in ps}) > 100
    assert len({p["time"] for p in ps}) > 120
    assert len({p["n"] for p in ps}) >= 8
    ever = collections.Counter(p["ever"] for p in ps)
    assert min(ever.values()) > 70, ever  # neither answer a given
    assert any(not p["a"].is_integer for p in ps)  # a decimal a, as the source's


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(slow_clock_series.id, seed=seed))
        assert r.marks_awarded == 7 == r.marks_possible, seed
    inst = eng.instantiate(slow_clock_series.id, seed=3)
    p = inst.params
    # the classic slip: n − 1 intervals, counting the fence posts wrong
    assert _rate(inst, {"n": p["n"] - 1}).marks_awarded == 6
    # Sₙ to two places scores; the time a minute out does not
    assert _rate(inst, {"s_n": round(float(p["s_n"]), 2)}).marks_awarded == 7
    off = clock(_minutes(p["time"]) + 1)
    assert _rate(inst, {"time": off}).marks_awarded == 6
    flip = "no" if p["ever"] == "yes" else "yes"
    assert _rate(inst, {"ever": flip}).marks_awarded == 6


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(slow_clock_series.id, seed=seed)
        assert slow_clock_series_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "start": "9:00",
        "end": "10:00",
        "b": 5,
        "f": sympy.Rational(1, 2),
        "r": sympy.Rational(1, 2),
        "target": "9:06",
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert slow_clock_series_in_scope(_source()) == []


def test_predicate_rejects_intervals_that_do_not_fit():
    (why,) = slow_clock_series_in_scope(_source(end="9:58"))
    assert "whole number" in why


def test_predicate_rejects_a_hand_that_does_not_slow():
    (why,) = slow_clock_series_in_scope(_source(r=sympy.Rational(3, 2)))
    assert "does not slow" in why


def test_predicate_rejects_a_sum_on_the_half_minute():
    # b = 2, f = 1/2, r = 1/2 over 2 minutes: S₁ = 1; over 4: S₂ = 1,5
    reasons = slow_clock_series_in_scope(_source(b=2, end="9:04", target="9:03"))
    assert any("half minute" in why for why in reasons)


def test_predicate_rejects_a_target_the_clock_already_shows():
    # S₁₂ rounds to 9:05, so 9:04 is behind the hand already
    (why,) = slow_clock_series_in_scope(_source(target="9:04"))
    assert "not past" in why


def test_predicate_rejects_a_target_on_the_limit():
    # S∞ = 5 exactly; over two intervals S₂ = 3,75 shows 9:04, so 9:05 is ahead
    # of the hand but on the limit
    (why,) = slow_clock_series_in_scope(_source(end="9:10", target="9:05"))
    assert "limit" in why


# --- template + registration ------------------------------------------------


def test_template_builds_two_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_slow_clock_series

    p = _eng().instantiate(slow_clock_series.id, seed=2).params
    for detail in ("full", "short"):
        card = template_slow_clock_series(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [5, 2]
        assert [sp.auto_marks for sp in card.subparts] == [5, 2]
        assert all(sp.memo_steps for sp in card.subparts)
    assert p["start"] in template_slow_clock_series(p).instruction
    assert PROBLEMS[slow_clock_series.id].template is template_slow_clock_series


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "3"]
    assert [rs.slot.number for rs in rows] == ["3", "3.1", "3.2"]
    assert [rs.slot.marks for rs in rows[1:]] == [5, 2]
    assert not any(rs.warnings or rs.mark_warning for rs in rows)


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.slow_clock_series import model

    return model(_eng().instantiate(slow_clock_series.id, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in slow_clock_series.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["time", "ever"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.slow_clock_series import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_slip_in_n_is_followed_through_to_the_time():
    # numbers only: one interval too many; Sₙ and the time worked honestly from
    # that n earn follow-through
    from content.problems.slow_clock_series import OPS
    from content.steps.sequences import clock_after
    from problem_instantiation_tool.model import check

    m = _model(1)
    got = m.results()
    n, a, r = got["n"] + 1, got["a"], got["r"]
    s_n = a * (1 - r**n) / (1 - r)
    typed = {"n": n, "s_n": s_n, "time": clock_after(m.givens["start"], s_n)}
    status = {v.name: v.status for v in check(m, OPS, typed) if v.name in typed}
    assert status == {"n": "wrong", "s_n": "follow_through", "time": "follow_through"}
