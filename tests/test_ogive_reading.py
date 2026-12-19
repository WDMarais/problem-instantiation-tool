"""
``ogive_reading`` (2024 Nov P2 2.1–2.5): the median, the quartiles, the IQR, a
box plot and the percentage at or over a threshold, read off a printed ogive.

The generator's answers are never trusted: every reading is redone with a ruler
between the plotted points the card prints (straight lines, not the curve), and
must land within the slack the grading allows and in the class whose totals
bracket it; the percentage is recomputed exactly from the count. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import types
from fractions import Fraction

import pytest

from content.problems import ogive_reading as module
from content.problems.ogive_reading import ogive_reading
from content.scope.ogive_reading import ogive_reading_in_scope
from content.steps import stats
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in ogive_reading.verifier_spec]


def _eng():
    return Engine(registry=InMemoryRegistry({ogive_reading.id: ogive_reading}))


def _params():
    eng = _eng()
    for seed in _SEEDS:
        yield seed, eng.instantiate(ogive_reading.id, seed=seed).params


def _ruler_across(pts, y):
    """(x, class index) where straight lines between the points reach y."""
    for i, ((x0, c0), (x1, c1)) in enumerate(zip(pts, pts[1:])):
        if c0 <= y <= c1:
            return x0 + (y - c0) * (x1 - x0) / (c1 - c0), i
    raise AssertionError(y)


def _ruler_up(pts, x):
    for (x0, c0), (x1, c1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return c0 + (x - x0) * (c1 - c0) / (x1 - x0)
    raise AssertionError(x)


def test_every_reading_agrees_with_a_ruler_between_the_plotted_points():
    for seed, p in _params():
        pts = p["ogive_points"]
        n = pts[-1][1]
        assert n == p["n"], seed
        for key, share in (("q1", 1 / 4), ("median", 1 / 2), ("q3", 3 / 4)):
            x, i = _ruler_across(pts, share * n)
            assert abs(p[key] - x) <= 1, (seed, key)
            # in the class whose running totals bracket share·n
            assert pts[i][0] <= p[key] <= pts[i + 1][0], (seed, key)
        assert abs(p["iqr"] - (p["q3"] - p["q1"])) < 1e-9, seed
        assert abs(p["count"] - (n - _ruler_up(pts, p["threshold"]))) <= 1, seed
        assert Fraction(str(p["pct"])) == Fraction(100 * p["count"], n), seed
        assert p["shortest"] < p["q1"] and p["longest"] > p["q3"], seed


def test_the_printed_curve_passes_through_every_plotted_point():
    for seed, p in list(_params())[:40]:
        curve = stats.monotone_cubic(p["ogive_points"])
        for x, c in p["ogive_points"]:
            assert abs(curve(x) - c) < 1e-9, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P2 Q2: n = 60; median 65, Q1 44, Q3 84 so the IQR is 40; 34 (or
    # 35) at or over the threshold, 56,67% (or 58,33%)
    assert 84 - 44 == 40
    assert round(float(stats.percent(34, 60)), 2) == 56.67
    assert round(float(stats.percent(35, 60)), 2) == 58.33


def test_draws_exercise_variety():
    ps = [p for _, p in _params()]
    assert {len(p["freqs"]) for p in ps} == {6, 7}
    assert len({p["threshold"] for p in ps}) >= 6
    assert min(p["n"] for p in ps) <= 55 and max(p["n"] for p in ps) >= 75
    assert len({round(p["median"]) for p in ps}) >= 20


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_whole_minute_readings_score_full_and_a_misread_loses_its_mark():
    eng = _eng()
    for seed in range(20):
        inst = eng.instantiate(ogive_reading.id, seed=seed)
        p = inst.params
        whole = {k: stats.whole(p[k]) for k in ("median", "q1", "q3")}
        whole["iqr"] = whole["q3"] - whole["q1"]
        # the memo's neighbouring reading of the count is accepted too
        other = p["count"] + 1
        whole["count"] = other
        whole["pct"] = stats.percent(other, p["n"])
        r = _rate(inst, whole)
        assert r.marks_awarded == 6 == r.marks_possible, seed
    inst = eng.instantiate(ogive_reading.id, seed=0)
    # Q1 read at n/2 instead of n/4
    assert _rate(inst, {"q1": inst.params["median"]}).marks_awarded == 5
    # the count of those under T given instead
    p = inst.params
    under = p["n"] - p["count"]
    assert abs(under - p["count"]) > 2  # this draw tells the two apart
    slip = {"count": under, "pct": stats.percent(under, p["n"])}
    assert _rate(inst, slip).marks_awarded == 4


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in list(_params())[:60]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in ogive_reading.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in list(_params())[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def test_the_new_ops_on_small_cases():
    # a straight ogive (0; 0) → (10; 10) → (20; 20): every reading is exact
    pts = [(0, 0), (10, 10), (20, 20)]
    assert stats.ogive_read(pts, 0.25) == 5.0
    assert stats.ogive_read(pts, 0.75) == 15.0
    assert stats.ogive_read_y(pts, 12) == 12.0
    assert stats.percent(14, 64) == Fraction(175, 8)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(ogive_reading.id, seed=seed)
        assert ogive_reading_in_scope(inst) == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(_eng().instantiate(ogive_reading.id, seed=seed).params)
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_misread_quartile():
    p = _drawn().params
    (why,) = ogive_reading_in_scope(_drawn(q1=p["q1"] + 3, iqr=p["q3"] - p["q1"] - 3))
    assert "q1" in why


def test_predicate_rejects_a_threshold_at_a_plotted_time():
    t = _drawn().params["ogive_points"][2][0]
    reasons = ogive_reading_in_scope(_drawn(threshold=t))
    assert any("not a reading" in why for why in reasons), reasons


def test_predicate_rejects_a_longest_wait_inside_the_box():
    p = _drawn().params
    reasons = ogive_reading_in_scope(_drawn(longest=int(p["q3"])))
    assert any("longest" in why for why in reasons), reasons


def test_predicate_rejects_a_wrong_percentage():
    p = _drawn().params
    (why,) = ogive_reading_in_scope(_drawn(pct=stats.percent(p["count"] + 1, p["n"])))
    assert "%" in why


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_five_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_ogive_reading

    for _, p in list(_params())[:30]:
        card = template_ogive_reading(p, detail=detail)
        assert card.graph_svg
        assert [sp.marks for sp in card.subparts] == [1, 1, 2, 2, 2]
        assert [sp.auto_marks for sp in card.subparts] == [1, 1, 2, 0, 2]
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.subparts[0].memo_svg and card.subparts[3].memo_svg
        pct = " ".join(card.subparts[-1].memo_steps)
        assert f"{p['count']}}}{{{p['n']}}}" in pct
        box = card.subparts[3].memo_steps[-1]
        assert f"= {p['shortest']};" in box and box.endswith(f"= {p['longest']}")
    assert PROBLEMS[ogive_reading.id].template is template_ogive_reading
