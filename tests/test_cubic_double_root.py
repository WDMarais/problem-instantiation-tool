"""
Calculus — ``cubic_double_root`` (the shared-stem compound, NSC P1 cubic drawn with
a turning point on the x-axis).

The generator's answers are never trusted: from each instance's presented a, A and
C, p, q and r are solved from h(A) = 0, h(C) = 0 and h′(C) = 0 (three linear
equations), the point of inflection from h″ = 0, and the tangent by solving
h′(x) = tan θ and keeping the root the stated side allows. All eight marks are
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import types

import sympy

from content.problems.cubic_double_root import (
    STEMS,
    cubic_double_root,
    side_words,
)
from content.scope.cubic_double_root import cubic_double_root_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [
    "p",
    "q",
    "r",
    "ob",
    "inflection_x",
    "inflection_y",
    "tangent_x",
    "tangent_rhs",
]
_SEEDS = range(150)
_x = sympy.Symbol("x")


def _eng():
    return Engine(registry=InMemoryRegistry({cubic_double_root.id: cubic_double_root}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _solve(a, ax, cx, m, side) -> dict:
    p, q, r = sympy.symbols("p q r")
    h = a * _x**3 + p * _x**2 + q * _x + r
    hp = sympy.diff(h, _x)
    sol = sympy.solve([h.subs(_x, ax), h.subs(_x, cx), hp.subs(_x, cx)], [p, q, r])
    h, hp = h.subs(sol), hp.subs(sol)
    (xi,) = sympy.solve(sympy.diff(h, _x, 2), _x)
    if side == "between B and C":
        kept = [t for t in sympy.solve(hp - m, _x) if min(0, cx) < t < max(0, cx)]
    elif side == "to the left of C":
        kept = [t for t in sympy.solve(hp - m, _x) if t < cx]
    else:
        kept = [t for t in sympy.solve(hp - m, _x) if t > cx]
    (xt,) = kept
    return {
        "p": sol[p],
        "q": sol[q],
        "r": sol[r],
        "ob": abs(h.subs(_x, 0)),
        "inflection_x": xi,
        "inflection_y": h.subs(_x, xi),
        "tangent_x": xt,
        "tangent_rhs": m * (_x - xt) + h.subs(_x, xt),
    }


def test_every_answer_matches_a_solve_of_what_is_presented():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cubic_double_root.id, seed=seed).params
        got = _solve(p["a"], p["a_x"], p["c_x"], p["m"], p["side"])
        for key in _KEYS:
            assert sympy.expand(p[key] - got[key]) == 0, (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q8: a = −1, A(5; 0), C(2; 0), tan θ = −9, the point
    # between B and C (numbers, not words)
    got = _solve(-1, 5, 2, -9, "between B and C")
    assert (got["p"], got["q"], got["r"]) == (9, -24, 20)
    assert got["ob"] == 20
    assert (got["inflection_x"], got["inflection_y"]) == (3, 2)
    assert got["tangent_x"] == 1
    assert sympy.expand(got["tangent_rhs"] - (-9 * _x + 13)) == 0
    assert (-1, 2, 5) in STEMS
    assert side_words(2, 1) == "between B and C"


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(cubic_double_root.id, seed=s).params for s in _SEEDS]
    assert len({(p["a"], p["c_x"], p["a_x"]) for p in ps}) > 50
    assert {p["side"] for p in ps} == {
        "between B and C",
        "to the left of C",
        "to the right of C",
    }
    assert {p["a"] for p in ps} == {-2, -1, 1, 2}
    # tan θ = a·d·(2(C − A) + 3d), d the point's distance from C: it does not move
    # with the cubic, so it repeats; the tangent it picks out does not
    assert len({p["m"] for p in ps}) > 15
    assert len({str(p["tangent_rhs"]) for p in ps}) > 80


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(cubic_double_root.id, seed=seed))
        assert r.marks_awarded == 8 == r.marks_possible, seed
    inst = eng.instantiate(cubic_double_root.id, seed=3)
    p = inst.params
    # the classic slip: the tangent through the other root of h′(x) = tan θ
    assert _rate(inst, {"tangent_x": p["other_x"]}).marks_awarded == 7
    # OB as the signed y-intercept when it is below the axis
    neg = next(
        i
        for s in _SEEDS
        if (i := eng.instantiate(cubic_double_root.id, seed=s)).params["r"] < 0
    )
    assert _rate(neg, {"ob": neg.params["r"]}).marks_awarded == 7


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cubic_double_root.id, seed=seed)
        assert cubic_double_root_in_scope(inst) == [], seed


def _source(**changes):
    p = {"a": -1, "c_x": 2, "a_x": 5, "m": -9, "side": "between B and C"}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert cubic_double_root_in_scope(_source()) == []


def test_predicate_rejects_an_intercept_on_the_y_axis():
    (why,) = cubic_double_root_in_scope(_source(c_x=0, a_x=3, side="to the left of C"))
    assert "y-axis" in why


def test_predicate_rejects_a_fractional_inflection():
    # A and C one apart: x = (2·2 + 3)/3
    reasons = cubic_double_root_in_scope(_source(a_x=3, m=-1, side="to the left of C"))
    assert any("not whole" in why for why in reasons)


def test_predicate_rejects_a_side_that_keeps_both_points():
    # h′(x) = 9/4 at x = 2,5 and 3,5, both right of C
    (why,) = cubic_double_root_in_scope(
        _source(m=sympy.Rational(9, 4), side="to the right of C")
    )
    assert "not one point" in why


def test_predicate_rejects_a_tangent_point_that_is_not_whole():
    # h′(x) = −21/4 at x = 3 ± √11/2: the one between B and C is irrational
    (why,) = cubic_double_root_in_scope(_source(m=sympy.Rational(-21, 4)))
    assert "not a whole number" in why


def test_predicate_rejects_a_gradient_no_tangent_has():
    # h′ peaks at the inflection: h′(3) = 3, so no tangent has gradient 10
    (why,) = cubic_double_root_in_scope(_source(m=10))
    assert "not two" in why


# --- template + registration ------------------------------------------------


def test_template_builds_four_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.calculus import template_cubic_double_root

    p = _eng().instantiate(cubic_double_root.id, seed=2).params
    for detail in ("full", "short"):
        card = template_cubic_double_root(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [3, 1, 4, 5]
        assert [sp.auto_marks for sp in card.subparts] == [3, 1, 2, 2]
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.graph_svg and card.graph_svg.count(">A<") == 1
    assert PROBLEMS[cubic_double_root.id].template is template_cubic_double_root


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "8"]
    assert [rs.slot.number for rs in rows] == ["8", "8.1", "8.2", "8.3", "8.4"]
    assert [rs.slot.marks for rs in rows[1:]] == [3, 1, 4, 5]
    assert not any(rs.warnings or rs.mark_warning for rs in rows)
