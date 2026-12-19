"""
Circle geometry — ``cyclic_quad_half_angle`` (2024 November P2 9), numbers only.

The generator's answers are never trusted: Â₁ is recomputed from the two givens the
card prints (the exterior angle at C equals DÂB = Â₁ + Â₂), and the figure is
rebuilt from the drawn positions to check that the givens, the relation Â₁ = ½B̂
and the claim AD = DC are the drawn geometry. The engine mark is round-tripped
through the verifier, value and reason apart, and the F1 predicate is exercised
both ways.
"""

import math
import re
import types

import pytest

from content.problems.cyclic_quad_half_angle import cyclic_quad_half_angle
from content.scope.cyclic_quad_half_angle import cyclic_quad_half_angle_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry({cyclic_quad_half_angle.id: cyclic_quad_half_angle})
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import (
        template_cyclic_quad_half_angle,
    )

    return template_cyclic_quad_half_angle(params)


def _printed(card, letter, number):
    m = re.search(rf"\\hat{{{letter}}}_{number} = (\d+)\^\\circ", card.instruction)
    return int(m[1])


def _solve(p):
    """Â₁ from what the card prints: Ĉ₁ = Â₁ + Â₂."""
    card, lab = _card(p), p["labels"]
    return _printed(card, lab["C"], 1) - _printed(card, lab["A"], 2)


def _pts(p):
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in p["pos"].items()
    }
    pt["E"] = (2 * pt["C"][0] - pt["B"][0], 2 * pt["C"][1] - pt["B"][1])
    return pt


def _angle(pt, v, x, y):
    (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
    t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cyclic_quad_half_angle.id, seed=seed).params
        assert _solve(p) == p["answer_exterior"], seed


def test_the_figure_is_what_the_card_states():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cyclic_quad_half_angle.id, seed=seed).params
        pt = _pts(p)
        a1 = _angle(pt, "A", "C", "D")
        assert math.isclose(a1, _solve(p)), seed
        assert math.isclose(_angle(pt, "B", "A", "C"), 2 * a1), seed  # Â₁ = ½B̂
        assert math.isclose(_angle(pt, "C", "A", "D"), a1), seed  # Ĉ₂ = Â₁
        assert math.isclose(math.dist(pt["A"], pt["D"]), math.dist(pt["D"], pt["C"]))


def test_the_memo_proves_the_claim_from_the_printed_numbers():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cyclic_quad_half_angle.id, seed=seed).params
        card, lab = _card(p), p["labels"]
        t = _solve(p)
        exterior, isosceles = card.subparts
        assert exterior.memo_steps[-1].endswith(f"= {t}^\\circ"), seed
        steps = isosceles.memo_steps
        assert f"= {2 * t}^\\circ" in steps[0]  # B̂
        assert f"= {180 - 2 * t}^\\circ" in steps[1]  # D̂
        assert f"= {t}^\\circ" in steps[2]  # Ĉ₂
        assert f"{lab['A']}{lab['D']} = {lab['D']}{lab['C']}" in steps[-1]
        assert f"{lab['A']}{lab['D']} = {lab['D']}{lab['C']}" in isosceles.instruction


def test_the_source_numbers_reproduce_its_answers():
    # 2024 November P2 Q9: Â₂ = 46, Ĉ₁ = 86 → Â₁ = 40, B̂ = 80, D̂ = 100, Ĉ₂ = 40
    # (numbers only)
    eng = _eng()
    for seed in range(20000):
        p = eng.instantiate(cyclic_quad_half_angle.id, seed=seed).params
        if (p["a2"], p["c1"]) == (46, 86):
            break
    else:
        pytest.fail("the source's givens are never drawn")
    assert _solve(p) == 40
    steps = _card(p).subparts[1].memo_steps
    assert "= 80^\\circ" in steps[0] and "= 100^\\circ" in steps[1]
    assert steps[2].split("\\quad")[0].endswith("= 40^\\circ")


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(cyclic_quad_half_angle.id, seed=s).params for s in _SEEDS]
    assert len({p["a2"] for p in ps}) > 40
    assert len({p["answer_exterior"] for p in ps}) > 30
    assert {p["relation"] for p in ps} == {"half", "double"}
    assert len({p["labels"]["A"] for p in ps}) > 3


def test_the_card_states_the_relation_in_its_form():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cyclic_quad_half_angle.id, seed=seed).params
        card, lab = _card(p), p["labels"]
        half = rf"\hat{{{lab['A']}}}_1 = \tfrac{{1}}{{2}}\hat{{{lab['B']}}}"
        double = rf"\hat{{{lab['B']}}} = 2\hat{{{lab['A']}}}_1"
        want = half if p["relation"] == "half" else double
        assert want in card.instruction, seed
        assert "<svg" in card.graph_svg
        assert [s.marks for s in card.subparts] == [2, 4]
        assert [s.auto_marks for s in card.subparts] == [2, 0]


# ── grading: value and reason marks move independently ───────────────────────────


def _rate(inst, value, reason):
    step = SubmittedStep({"value": value, "reason": reason})
    return inst.verifier.rate(SolutionAttempt(steps=[step]))


def test_value_and_reason_are_marked_apart():
    inst = _eng().instantiate(cyclic_quad_half_angle.id, seed=7)
    t = int(inst.params["answer_exterior"])
    right = _rate(inst, t, "ext ∠ of cyclic quad")
    assert (right.marks_awarded, right.marks_possible) == (2, 2)
    wrong_reason = _rate(inst, t, "opp ∠s of cyclic quad")
    assert wrong_reason.marks_awarded == 1
    assert wrong_reason.steps[0].mistake_type == MistakeType.semantic_error
    wrong_value = _rate(inst, t + 4, "ext ∠ of cyclic quad")
    assert wrong_value.marks_awarded == 1
    assert wrong_value.steps[0].mistake_type == MistakeType.computation_error


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cyclic_quad_half_angle.id, seed=seed)
        assert cyclic_quad_half_angle_in_scope(inst) == [], seed


_SOURCE_POS = {"A": 90.0, "B": 198.0, "C": 290.0, "D": 10.0}  # arcs 108, 92, 80, 80


def _source(**changes):
    p = {
        "a2": 46,
        "c1": 86,
        "relation": "half",
        "pos": dict(_SOURCE_POS),
        "answer_exterior": 40,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert cyclic_quad_half_angle_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"a2": 47}, "drawn A2"),
        ({"c1": 88}, "drawn C1"),
        ({"answer_exterior": 46}, "not the drawn A1"),
        ({"pos": {**_SOURCE_POS, "D": 0.0}}, "twice"),
        ({"pos": {**_SOURCE_POS, "A": 25.0}}, "apart"),
        ({"pos": {**_SOURCE_POS, "B": 300.0, "C": 198.0}}, "order"),
        ({"relation": "third"}, "named form"),
        ({"a2": 46.5}, "whole degrees"),
    ],
    ids=[
        "a2-not-drawn",
        "c1-not-drawn",
        "wrong-answer",
        "relation-not-drawn",
        "crowded",
        "order",
        "bad-relation",
        "a2-half",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = cyclic_quad_half_angle_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import template_cyclic_quad_half_angle

    assert (
        PROBLEMS[cyclic_quad_half_angle.id].template is template_cyclic_quad_half_angle
    )
