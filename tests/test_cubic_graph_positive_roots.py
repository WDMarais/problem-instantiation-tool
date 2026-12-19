"""
Calculus — ``cubic_graph_positive_roots`` (2024 Nov P1 Q9: a cubic read off its
graph, both turning points right of the y-axis).

The generator's answers are never trusted: from the plotted f alone, where it
decreases and where it is concave up are solved from f′ and f″ afresh, the
turning points from f′'s roots, and k's range by counting f(x) + k's positive
real roots either side of each end. Every mark is round-tripped through the
verifier, the model is replayed, and the F1 predicate is exercised both ways.
Numbers only.
"""

import types

import sympy

from content.problems import cubic_graph_positive_roots as module
from content.problems.cubic_graph_positive_roots import cubic_graph_positive_roots
from content.scope.cubic_graph_positive_roots import cubic_graph_positive_roots_in_scope
from content.steps.cubic import NoPositiveRootsError, k_positive_roots
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [
    "decreasing_set",
    "derivative_roots",
    "inflection_x",
    "concave_up_set",
    "k_set",
]
_SEEDS = range(200)
_x = sympy.Symbol("x")
_R = sympy.S.Reals


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {cubic_graph_positive_roots.id: cubic_graph_positive_roots}
        )
    )


def _params():
    eng = _eng()
    for seed in _SEEDS:
        yield seed, eng.instantiate(cubic_graph_positive_roots.id, seed=seed).params


def _positive_roots(f, k) -> int:
    roots = sympy.Poly(f + k, _x).real_roots()
    return len({r for r in roots if r > 0}) if len(set(roots)) == 3 else 0


def test_every_answer_matches_an_independent_solve():
    for seed, p in _params():
        f = p["f_expanded"]
        f1, f2 = sympy.diff(f, _x), sympy.diff(f, _x, 2)
        assert p["decreasing_set"] == sympy.solveset(f1 < 0, _x, _R), seed
        assert set(p["derivative_roots"]) == set(sympy.solve(f1, _x)), seed
        assert sympy.solve(f2, _x) == [p["inflection_x"]], seed
        assert p["concave_up_set"] == sympy.solveset(f2 > 0, _x, _R), seed
        assert (p["t1"], p["y1"]) == (min(p["derivative_roots"]), f.subs(_x, p["t1"]))
        assert p["d"] == f.subs(_x, 0), seed


def test_the_k_range_is_where_three_positive_roots_meet():
    for seed, p in list(_params())[:60]:
        f, ks = p["f_expanded"], p["k_set"]
        for k in range(ks.start - 2, ks.end + 3):
            for kk in (k, k + sympy.Rational(1, 2)):
                assert (kk in ks) == (_positive_roots(f, kk) == 3), (seed, kk)


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q9: turning points (1; 9) and (5/2; 8), y-intercept 7, a > 0;
    # 9.4's −9 < k < −8 (numbers only). The source's graph is schematic: no
    # cubic with f′ zero at 1 and 5/2 passes through all three labelled points,
    # so only the read-off is pinned.
    assert k_positive_roots(9, 8, 7, 1, 1) == sympy.Interval.open(-9, -8)
    # 9.1 and 9.3 from the same reading: between the turning points, and right
    # of the inflection halfway between them
    m = module.model(
        {
            "a": 1,
            "t1": 1,
            "t2": sympy.Rational(5, 2),
            "y1": 9,
            "y2": 8,
            "d": 7,
            "decreasing_set": sympy.Interval.open(1, sympy.Rational(5, 2)),
            "derivative_roots": frozenset((1, sympy.Rational(5, 2))),
            "inflection_x": sympy.Rational(7, 4),
            "concave_up_set": sympy.Interval.open(sympy.Rational(7, 4), sympy.oo),
            "k_set": sympy.Interval.open(-9, -8),
        }
    )
    got = replay(m, module.OPS)
    assert all(same(got[k], v) for k, v in m.results().items())


def test_the_y_intercept_can_cut_the_range_short():
    # a > 0 and f(0) between the heights: the line must clear (0; d) as well
    assert k_positive_roots(12, -20, 5, 1, 1) == sympy.Interval.open(-12, -5)
    # a < 0: the left arm falls from +∞, so the line must be below f(0)
    assert k_positive_roots(-6, 26, 20, -1, 2) == sympy.Interval.open(-20, 6)


def test_k_positive_roots_refuses_a_turning_point_left_of_the_axis():
    for t1 in (0, -1):
        try:
            k_positive_roots(9, 8, 7, 1, t1)
        except NoPositiveRootsError:
            pass
        else:
            raise AssertionError(f"took t1 = {t1}")


def test_draws_exercise_variety():
    ps = [p for _, p in _params()]
    assert {p["a"] for p in ps} == {-2, -1, 1, 2}
    assert len({(p["t1"], p["t2"]) for p in ps}) == 5
    assert len({p["d"] for p in ps}) > 40
    # the y-intercept between the heights (a cut range) is reached, and so is
    # the clean case
    cut = [p for p in ps if p["k_set"] != _full(p)]
    assert 0 < len(cut) < len(ps)


def _full(p):
    lo, hi = sorted((p["y1"], p["y2"]))
    return sympy.Interval.open(-hi, -lo)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(cubic_graph_positive_roots.id, seed=seed))
        assert r.marks_awarded == 8 == r.marks_possible, seed
    # the heights alone, ignoring the y-intercept, where it cuts the range
    inst = next(
        i
        for s in _SEEDS
        if (i := eng.instantiate(cubic_graph_positive_roots.id, seed=s)).params["k_set"]
        != _full(i.params)
    )
    assert _rate(inst, {"k_set": _full(inst.params)}).marks_awarded == 6


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in list(_params())[:60]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in cubic_graph_positive_roots.verifier_spec:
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
        inst = eng.instantiate(cubic_graph_positive_roots.id, seed=seed)
        assert cubic_graph_positive_roots_in_scope(inst) == [], seed


def _stem(a, t1, t2, d):
    f = sympy.expand(sympy.integrate(3 * a * (_x - t1) * (_x - t2), _x) + d)
    return types.SimpleNamespace(
        params={
            "f_expanded": f,
            "t1": t1,
            "y1": f.subs(_x, t1),
            "t2": t2,
            "y2": f.subs(_x, t2),
            "d": d,
        }
    )


def test_predicate_accepts_a_well_posed_stem():
    assert cubic_graph_positive_roots_in_scope(_stem(1, 2, 4, 3)) == []


def test_predicate_rejects_a_turning_point_left_of_the_axis():
    (why,) = cubic_graph_positive_roots_in_scope(_stem(1, -1, 3, 3))
    assert "right of the y-axis" in why


def test_predicate_rejects_a_misprinted_y_intercept():
    stem = _stem(1, 2, 4, 3)
    stem.params["d"] = 4
    (why,) = cubic_graph_positive_roots_in_scope(stem)
    assert "not f(0)" in why


def test_predicate_rejects_a_half_integer_inflection_and_a_tall_graph():
    reasons = cubic_graph_positive_roots_in_scope(_stem(2, 1, 6, 0))
    assert any("odd" in why for why in reasons)
    assert any("beyond" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_four_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.calculus import template_cubic_graph_positive_roots

    for _, p in list(_params())[:30]:
        for detail in ("full", "short"):
            card = template_cubic_graph_positive_roots(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 2, 2, 2]
            assert [sp.auto_marks for sp in card.subparts] == [2, 2, 2, 2]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg and f"(0; {p['d']})" in card.graph_svg
    assert (
        PROBLEMS[cubic_graph_positive_roots.id].template
        is template_cubic_graph_positive_roots
    )
