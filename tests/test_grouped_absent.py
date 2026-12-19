"""
``grouped_absent`` (2023 Nov P2 2): the cumulative frequency column, n, a count
below a class boundary, and k absentees split across two classes found from the
new estimated mean.

The generator's answers are never trusted: the column, n and the count are
recomputed from the printed frequencies, and k by trying every even k up to 40
against the stated mean, so it is also shown to be the only one. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import types
from fractions import Fraction

import pytest

from content.problems import grouped_absent as module
from content.problems.grouped_absent import grouped_absent
from content.scope.grouped_absent import grouped_absent_in_scope
from content.steps import stats
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in grouped_absent.verifier_spec]
_MIDS = [1, 3, 5, 7, 9]


def _eng():
    return Engine(registry=InMemoryRegistry({grouped_absent.id: grouped_absent}))


def _params():
    eng = _eng()
    for seed in _SEEDS:
        yield seed, eng.instantiate(grouped_absent.id, seed=seed).params


def _ks(freqs, a, b, mean):
    """Every even k in 2..40 whose split gives the mean."""
    sfx = sum(f * m for f, m in zip(freqs, _MIDS))
    return [
        k
        for k in range(2, 41, 2)
        if Fraction(sfx + k // 2 * (_MIDS[a] + _MIDS[b]), sum(freqs) + k) == mean
    ]


def test_every_answer_matches_an_independent_solve():
    for seed, p in _params():
        f = p["freqs"]
        run = [sum(f[: i + 1]) for i in range(5)]
        assert list(p["cum_first"]) + list(p["cum_last"]) == run, seed
        assert p["n"] == sum(f), seed
        b = p["below_at"]
        assert p["below"] == sum(fi for fi, hi in zip(f, (2, 4, 6, 8, 10)) if hi <= b)
        assert _ks(f, *p["split"], p["mean_given"]) == [p["k"]], seed


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P2 Q2: 5, 15, 13, 5, 2; n = 40; 33 below 6; k split between the
    # first and third classes with mean 4 gives k = 8
    f = [5, 15, 13, 5, 2]
    assert stats.cumulative(f) == [5, 20, 33, 38, 40]
    assert stats.count_below([2, 4, 6, 8, 10], stats.cumulative(f), 6) == 33
    c = stats.split_midpoint(1, 5)
    assert stats.frequency_from_mean(40, stats.known_sum_fx(_MIDS, f), c, 4) == 8
    assert _ks(f, 0, 2, 4) == [8]


def test_draws_exercise_variety():
    ps = [p for _, p in _params()]
    assert {p["below_at"] for p in ps} == {2, 4, 6, 8}
    assert len({p["split"] for p in ps}) >= 8
    assert {p["k"] for p in ps} >= {2, 4, 10, 20}
    assert len({p["mean_given"] for p in ps}) >= 3


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    for key in ("cum_first", "cum_last"):  # a column is submitted as a set
        vals[key] = set(vals[key])
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(grouped_absent.id, seed=seed))
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(grouped_absent.id, seed=0)
    # half of k given as k
    assert _rate(inst, {"k": inst.params["k"] / 2}).marks_awarded == 4


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in list(_params())[:60]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in grouped_absent.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in list(_params())[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def test_the_new_ops_on_small_cases():
    assert stats.split_midpoint(3, 9) == 6
    assert stats.split_midpoint(1, 3) == 2
    assert stats.count_below([2, 4, 6], [3, 7, 9], 4) == 7


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(grouped_absent.id, seed=seed)
        assert grouped_absent_in_scope(inst) == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(_eng().instantiate(grouped_absent.id, seed=seed).params)
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_wrong_k():
    (why,) = grouped_absent_in_scope(_drawn(k=_drawn().params["k"] + 2))
    assert "does not give the mean" in why


def test_predicate_rejects_an_odd_split():
    # the source's table with k = 3 split between classes 1 and 3: not whole halves
    p = _drawn(freqs=[5, 15, 13, 5, 2], split=(0, 2), mean_given=4, k=3).params
    reasons = grouped_absent_in_scope(types.SimpleNamespace(params=p))
    assert any("two whole halves" in why for why in reasons), reasons


def test_predicate_rejects_a_mean_where_k_cancels():
    # classes 1 and 5 average 5; with Σfx = 5n any k gives a mean of 5
    p = _drawn(
        freqs=[2, 2, 2, 2, 2],
        cum_first=(2, 4),
        cum_last=(6, 8, 10),
        n=10,
        below_at=4,
        below=4,
        split=(0, 4),
        mean_given=5,
        k=4,
    ).params
    reasons = grouped_absent_in_scope(types.SimpleNamespace(params=p))
    assert reasons == ["the absentees' average midpoint is the mean: any k fits"]


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_four_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_grouped_absent

    for _, p in list(_params())[:30]:
        card = template_grouped_absent(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [2, 1, 1, 4]
        assert [sp.auto_marks for sp in card.subparts] == [2, 1, 1, 1]
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.subparts[-1].memo_steps[-1].endswith(f"= {p['k']}")
        assert f"{p['n']}" in card.subparts[1].memo_steps[-1]
    assert PROBLEMS[grouped_absent.id].template is template_grouped_absent
