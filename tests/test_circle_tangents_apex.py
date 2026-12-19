"""
``circle_tangents_apex`` (2025 Nov P2 4): a circle cut by the x-axis at A and B,
its lowest point E printed and AD = (q − k); p, q (shown), the equation, a
translated gap, A and B, the tangent at B, C where the tangents meet, and AĈB.

The generator's answers are never trusted: q comes from the quadratic formula on
the printed E and k, the rest from the half-chord in floats, and AĈB from the
kite MACB as 2·tan⁻¹(q/AD), not from inclinations as the generator does. Every
mark is round-tripped through the verifier, and the F1 predicate is exercised
both ways. Numbers only.
"""

import copy
import functools
import math
import types
from collections import defaultdict

import pytest
import sympy

from content.problems import circle_tangents_apex as module
from content.problems.circle_tangents_apex import circle_tangents_apex
from content.scope.circle_tangents_apex import circle_tangents_apex_in_scope
from content.steps import circle
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in circle_tangents_apex.verifier_spec]
_x, _y = sympy.symbols("x y")


def _eng():
    return Engine(
        registry=InMemoryRegistry({circle_tangents_apex.id: circle_tangents_apex})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(circle_tangents_apex.id, seed=s).params) for s in _SEEDS
    ]


def _solve(E, k, shift):
    """The answers from what the card prints: E, AD's k and the translation."""
    px, e = E
    b, c = 2 * (e - k), k * k - e * e
    root = math.sqrt(b * b - 4 * c)
    (q,) = [q for q in ((-b + root) / 2, (-b - root) / 2) if q > 0 and q > k and q > e]
    r, a = q - e, q - k
    return {
        "p": px,
        "q": q,
        "radius_sq": r * r,
        "gap": abs(px + shift) - r,
        "A_x": px - a,
        "B_x": px + a,
        "m_MB": -q / a,
        "m_BC": a / q,
        "tangent": (a / q, -(a / q) * (px + a)),
        "C_x": px,
        "C_y": -a * a / q,
        "angle_C": 2 * math.degrees(math.atan(q / a)),
    }


def _check(p, want, label):
    for key in _KEYS:
        if key == "circle":
            got = sympy.sympify(p[key])
            assert float(got.subs({_x: want["p"], _y: want["q"]})) == pytest.approx(
                -want["radius_sq"]
            ), label
            assert sympy.Poly(got, _x, _y).total_degree() == 2, label
        elif key == "tangent":
            line = sympy.sympify(p[key])
            slope, c = want[key]
            assert float(line.diff(_x)) == pytest.approx(slope), label
            assert float(line.subs(_x, 0)) == pytest.approx(c), label
        else:
            tol = 0.02 if key == "angle_C" else 1e-9
            assert float(p[key]) == pytest.approx(want[key], abs=tol), (label, key)


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        _check(p, _solve(p["E"], p["k"], p["shift"]), seed)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q4: E(−6; −1), AD = q − 1, moved 2 left: p = −6, q = 4,
    # (x + 6)² + (y − 4)² = 25, a gap of 3, A(−9; 0), B(−3; 0), m_MB = −4/3,
    # y = ¾x + 9/4, C(−6; −9/4), AĈB = 106,26°
    drawn = {"E": (-6, -1), "k": 1, "shift": -2}
    blank = ProblemModel(
        "circle_tangents_apex",
        module._givens(drawn),
        module._asks(defaultdict(lambda: None)),
    )
    got = replay(blank, module.OPS)
    assert (got["p"], got["q"]) == (-6, 4)
    assert sympy.expand(got["circle"] - ((_x + 6) ** 2 + (_y - 4) ** 2 - 25)) == 0
    assert got["gap"] == 3
    assert (got["A_x"], got["B_x"]) == (-9, -3)
    assert got["m_MB"] == sympy.Rational(-4, 3)
    assert (
        sympy.expand(
            got["tangent"] - (sympy.Rational(3, 4) * _x + sympy.Rational(9, 4))
        )
        == 0
    )
    assert (got["C_x"], got["C_y"]) == (-6, sympy.Rational(-9, 4))
    assert got["angle_C"] == 106.26


def test_the_show_that_raises_on_a_figure_with_no_fit():
    with pytest.raises(circle.NoUniqueHeightError):
        circle.OPS["centre_height"](below=-1, k=-100)


def test_draws_vary_the_triple_the_side_and_the_angle():
    ps = [p for _, p in _all_params()]
    assert {(p["AD"], p["q"]) for p in ps} == {(a, q) for a, q, _ in module.TRIPLES}
    assert any(p["angle_C"] > 90 for p in ps) and any(p["angle_C"] < 90 for p in ps)
    assert any(p["p"] < 0 for p in ps) and any(p["p"] > 0 for p in ps)
    assert {p["shift"] < 0 for p in ps} == {True, False}
    assert len({p["k"] for p in ps}) >= 5


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(circle_tangents_apex.id, seed=seed))
        assert r.marks_awarded == 11 == r.marks_possible, seed
    inst = eng.instantiate(circle_tangents_apex.id, seed=0)
    p = inst.params
    # the radius's gradient given for the tangent's
    assert _rate(inst, {"m_BC": p["m_MB"]}).marks_awarded == 10
    # the acute angle between the lines instead of AĈB, when AĈB is obtuse
    other = round(180 - p["angle_C"], 2)
    assert _rate(inst, {"angle_C": other}).marks_awarded == 10


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_graded_ask_answers_its_parts_keys():
    by_part: dict[str, list[str]] = {}
    for s in circle_tangents_apex.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        m = module.model(p)
        graded = [a for a in m.asks if a.answers]
        assert [a.key for a in graded] == list(by_part), seed
        for a in graded:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = circle_tangents_apex_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_circle_still_on_the_axis():
    p = _drawn().params
    reasons = circle_tangents_apex_in_scope(_drawn(shift=-p["p"]))
    assert any("still meets the y-axis" in why for why in reasons), reasons


def test_predicate_rejects_a_show_that_with_no_figure():
    # E(0; −1) and AD = q + 100: (q + 1)² = (q + 100)² + q² has no real root
    reasons = circle_tangents_apex_in_scope(_drawn(E=(0, -1), k=-100))
    assert any("no real root" in why for why in reasons), reasons


def test_predicate_rejects_a_wrong_apex():
    p = _drawn().params
    reasons = circle_tangents_apex_in_scope(_drawn(C_y=p["C_y"] - 1))
    assert any("C_y disagrees" in why for why in reasons), reasons


def test_template_builds_eight_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import template_circle_tangents_apex

    for detail in ("full", "short"):
        for _, p in _all_params()[:30]:
            card = template_circle_tangents_apex(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [1, 4, 2, 1, 3, 4, 2, 4]
            assert [sp.auto_marks for sp in card.subparts] == [1, 0, 1, 1, 2, 3, 2, 1]
            assert all(sp.memo_steps for sp in card.subparts)
            assert rf"q = {p['q']}" in card.subparts[1].memo_steps[-1]
            assert card.graph_svg
    assert PROBLEMS[circle_tangents_apex.id].template is template_circle_tangents_apex
