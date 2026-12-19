"""
``linked_series_first_term`` (2023 November P1 3.2): an arithmetic and a
geometric sequence share an unknown first term; S_N = S∞ + gap fixes it.

The generator's answers are never trusted: ``_solve`` tries every whole a in a
wide window, adding the arithmetic terms one at a time and taking S∞ as a/(1 − r),
and keeps the one that meets the printed gap. Every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways. Source numbers only.
"""

import types
from collections import defaultdict

import pytest
import sympy

from content.problems.linked_series_first_term import linked_series_first_term
from content.scope.linked_series_first_term import linked_series_first_term_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_ID = linked_series_first_term.id
_KEYS = [s["param_key"] for s in linked_series_first_term.verifier_spec]
_SEEDS = range(200)
a_ = sympy.Symbol("a")


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: linked_series_first_term}))


def _solve(p) -> dict:
    """The graded results from what the card prints."""
    r, d, big_n, gap = sympy.Rational(p["r"]), p["d"], p["N"], p["gap"]
    fits = [
        a
        for a in range(-100, 101)
        if sum(a + (i - 1) * d for i in range(1, big_n + 1)) == a / (1 - r) + gap
    ]
    assert len(fits) == 1, fits
    return {
        "S_N": sum(a_ + (i - 1) * d for i in range(1, big_n + 1)),
        "S_inf": a_ / (1 - r),
        "a": fits[0],
    }


def test_every_result_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        want = _solve(p)
        for key in _KEYS:
            assert sympy.simplify(p[key] - want[key]) == 0, (seed, key)


def _source(**changes):
    """The source's numbers as params, through the generator's own replay."""
    from content.problems import linked_series_first_term as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(r=sympy.Rational(1, 3), d=3, N=22, gap=734)
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2023 November P1 Q3.2, numbers only: r = 1/3, d = 3, S22 = S∞ + 734;
    # S22 = 22a + 693, S∞ = 3a/2, 41a = 82, a = 2
    got = _source()
    assert sympy.expand(got["S_N"] - (22 * a_ + 693)) == 0
    assert sympy.simplify(got["S_inf"] - sympy.Rational(3, 2) * a_) == 0
    assert got["a"] == 2


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(400)]
    assert len({p["a"] for p in ps}) >= 20
    assert {sympy.Rational(p["r"]).q for p in ps} == {2, 3, 4, 5}
    assert any(p["r"] < 0 for p in ps) and any(p["r"] > 0 for p in ps)
    assert any(p["gap"] < 0 for p in ps) and any(p["gap"] > 0 for p in ps)
    assert len({p["N"] for p in ps}) == 21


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
        assert r.marks_awarded == 3 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=1)
    # S∞ taken as a/(1 + r)
    wrong = a_ / (1 + sympy.Rational(inst.params["r"]))
    assert _rate(inst, {"S_inf": wrong}).marks_awarded == 2


def test_a_slip_in_s_infinity_is_followed_through_to_a():
    # numbers only: S∞ as a/(1 + r); a solved honestly from it earns follow-through
    from content.problems.linked_series_first_term import OPS, model
    from content.steps.sequences import solve_first_term
    from problem_instantiation_tool.model import check

    m = model(_source())
    wrong = a_ / (1 + sympy.Rational(1, 3))
    followed = solve_first_term(m.results()["S_N"], wrong, 734)
    typed = {"S_inf": wrong, "a": followed}
    status = {v.name: v.status for v in check(m, OPS, typed) if v.name in typed}
    assert status == {"S_inf": "wrong", "a": "follow_through"}


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert linked_series_first_term_in_scope(inst) == [], seed


def _in_scope(params):
    return linked_series_first_term_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source():
    assert _in_scope(_source()) == []


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"r": sympy.Rational(3, 2)}, "no sum to infinity"),
        ({"d": 0}, "constant"),
        ({"N": 5}, "added by hand"),
        ({"gap": 735}, "not a whole number"),
        ({"gap": 693}, "a = 0"),
    ],
)
def test_predicate_rejects(changes, reason):
    p = {**_source(), **changes}
    assert any(reason in r for r in _in_scope(p)), _in_scope(p)


def test_template_reads_the_gap_both_ways():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_linked_series_first_term

    assert PROBLEMS[_ID].template is template_linked_series_first_term
    card = template_linked_series_first_term(_source())
    assert "$734$ more than" in card.instruction
    assert card.worked_steps[-2:] == ["41 a = 82", "a = 2"]
    below = template_linked_series_first_term(_source(gap=-734))
    assert "$734$ less than" in below.instruction


def test_the_ops_refuse_what_they_cannot_do():
    from content.steps.sequences import (
        NotConvergentError,
        NoUniqueFirstTermError,
        geo_inf_of_first,
        solve_first_term,
    )

    with pytest.raises(NotConvergentError):
        geo_inf_of_first(2)
    with pytest.raises(NoUniqueFirstTermError):
        solve_first_term(2 * a_, 2 * a_, 1)


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.linked_series_first_term import OPS, model
    from problem_instantiation_tool.model import replay, same

    eng = _eng()
    for seed in _SEEDS:
        m = model(eng.instantiate(_ID, seed=seed).params)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)
