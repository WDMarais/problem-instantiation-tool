"""
Five points on a circle, three angles chased off one figure —
``cyclic_quad_equal_chords`` (2026 May/June P2 9.2).

The generator's answers are never trusted: the five points are rebuilt from the
figure's positions (F on BA produced, as drawn), and each answer is measured off
the drawing — Ê₂ = ∠BED, B̂₃ = ∠DBC and Â₂ = ∠FAE — along with the two givens and
the equal chords the second part states. Every engine mark is round-tripped through
the verifier (value and reason move independently), and the F1 predicate is
exercised both ways.
"""

import math
import re
import types

import pytest

from content.problems.cyclic_quad_equal_chords import cyclic_quad_equal_chords
from content.scope.cyclic_quad_equal_chords import cyclic_quad_equal_chords_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)
from render.geometry import circle_point

_SEEDS = range(200)
_SURFACE = {
    "opp_angles_cyclic_quad": "opp ∠s of cyclic quad",
    "equal_chords_equal_angles": "equal chords; equal ∠s",
    "ext_angle_cyclic_quad": "ext ∠ of cyclic quad",
}


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {cyclic_quad_equal_chords.id: cyclic_quad_equal_chords}
        )
    )


def _points(p):
    pts = {}
    for role in "ABCDE":
        q = circle_point(role, 0.0, 0.0, 1.0, p["pos"][role])
        pts[role] = (q.x, q.y)
    (ax, ay), (bx, by) = pts["A"], pts["B"]
    pts["F"] = (2 * ax - bx, 2 * ay - by)  # on BA produced, beyond A
    return pts


def _angle(pts, v, p, q):
    (vx, vy), (px, py), (qx, qy) = pts[v], pts[p], pts[q]
    ux, uy, wx, wy = px - vx, py - vy, qx - vx, qy - vy
    cos = (ux * wx + uy * wy) / (math.hypot(ux, uy) * math.hypot(wx, wy))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def _solve(p):
    """The three answers measured off the drawn figure, not taken from the draw."""
    pts = _points(p)
    measured = (
        _angle(pts, "E", "B", "D"),  # Ê₂
        _angle(pts, "B", "D", "C"),  # B̂₃
        _angle(pts, "A", "F", "E"),  # Â₂
    )
    for m in measured:
        assert math.isclose(m, round(m), abs_tol=1e-6), measured
    return tuple(round(m) for m in measured)


def test_every_answer_matches_the_drawn_figure():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cyclic_quad_equal_chords.id, seed=seed).params
        assert _solve(p) == (
            p["answer_opposite"],
            p["answer_equal_chords"],
            p["answer_exterior"],
        ), seed


def test_the_givens_and_the_equal_chords_are_drawn():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cyclic_quad_equal_chords.id, seed=seed).params
        pts = _points(p)
        assert math.isclose(_angle(pts, "B", "E", "D"), p["b"]), seed
        assert math.isclose(_angle(pts, "C", "B", "D"), p["c"]), seed
        assert math.isclose(
            math.dist(pts["E"], pts["D"]), math.dist(pts["D"], pts["C"])
        ), seed


def test_the_memo_s_triangle_step_is_the_drawn_angle():
    from worksheets.templates.euclidean_geometry import (
        template_cyclic_quad_equal_chords,
    )

    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(cyclic_quad_equal_chords.id, seed=seed).params
        pts = _points(p)
        card = template_cyclic_quad_equal_chords(p)
        first = card.subparts[2].memo_steps[0]
        d1 = int(re.search(r"= (\d+)\^\\circ\\quad", first)[1])
        assert math.isclose(_angle(pts, "D", "B", "E"), d1), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q9.2: B2 = 27, C = 88 → E2 = 92, B3 = 27, D1 = A2 = 61
    # (numbers only)
    eng = _eng()
    for seed in range(20000):
        p = eng.instantiate(cyclic_quad_equal_chords.id, seed=seed).params
        if (p["b"], p["c"]) == (27, 88):
            break
    else:
        pytest.fail("the source's givens are never drawn")
    assert _solve(p) == (92, 27, 61)


def test_the_givens_vary():
    eng = _eng()
    ps = [eng.instantiate(cyclic_quad_equal_chords.id, seed=s).params for s in _SEEDS]
    assert len({p["b"] for p in ps}) > 15
    assert len({p["c"] for p in ps}) > 40
    assert len({p["labels"]["A"] for p in ps}) > 3


# ── grading: value and reason marks move independently ───────────────────────────


def _right(inst):
    return [
        {"value": cn["value"], "reason": _SURFACE[cn["reason"]]}
        for cn in inst.verifier.canonicals
    ]


def _rate(inst, steps):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(s) for s in steps]))


def test_all_right_scores_every_engine_mark():
    inst = _eng().instantiate(cyclic_quad_equal_chords.id, seed=7)
    r = _rate(inst, _right(inst))
    assert (r.marks_awarded, r.marks_possible) == (6, 6) and r.is_correct


def test_a_wrong_reason_costs_only_its_mark():
    inst = _eng().instantiate(cyclic_quad_equal_chords.id, seed=7)
    steps = _right(inst)
    steps[1]["reason"] = _SURFACE["opp_angles_cyclic_quad"]
    steps[2]["reason"] = "sum of ∠s in a △"  # the triangle step's reason, not A2's
    r = _rate(inst, steps)
    assert r.marks_awarded == 4
    assert r.steps[1].mistake_type == MistakeType.semantic_error
    assert r.steps[2].mistake_type == MistakeType.semantic_error


def test_a_wrong_value_keeps_its_reason_mark():
    inst = _eng().instantiate(cyclic_quad_equal_chords.id, seed=7)
    steps = _right(inst)
    steps[0]["value"] = int(inst.verifier.canonicals[0]["value"]) + 4
    r = _rate(inst, steps)
    assert r.marks_awarded == 5
    assert r.steps[0].mistake_type == MistakeType.computation_error


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cyclic_quad_equal_chords.id, seed=seed)
        assert cyclic_quad_equal_chords_in_scope(inst) == [], seed


def _source(**changes):
    # the source's givens, arcs BC 130, CD = DE 54, EA 62, AB 60 (numbers only)
    p = {
        "b": 27,
        "c": 88,
        "pos": {"B": 180.0, "C": 310.0, "D": 4.0, "E": 58.0, "A": 120.0},
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert cyclic_quad_equal_chords_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"b": 28}, "EBD"),
        ({"c": 90}, "BCD"),
        (
            {"pos": {"B": 180.0, "C": 310.0, "D": 4.0, "E": 50.0, "A": 120.0}},
            "not equal",
        ),
        (
            {"pos": {"B": 180.0, "C": 310.0, "D": 4.0, "E": 58.0, "A": 75.0}},
            "apart",
        ),
        (
            {"pos": {"B": 180.0, "C": 4.0, "D": 310.0, "E": 58.0, "A": 120.0}},
            "order",
        ),
        ({"b": 27.5}, "whole degrees"),
    ],
    ids=["b-not-drawn", "c-not-drawn", "chords-unequal", "crowded", "order", "b-half"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = cyclic_quad_equal_chords_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_cyclic_quad_equal_chords,
    )

    assert (
        PROBLEMS[cyclic_quad_equal_chords.id].template
        is template_cyclic_quad_equal_chords
    )
