"""
A diameter, a chord perpendicular to it, angles in terms of a letter —
``semicircle_perp_chord`` (2026 May/June P2 10).

The generator's answers are never trusted: the figure is rebuilt from its positions
(K where the chord crosses the diameter, R the midpoint of BS), the given angle is
measured off it, and each answer, evaluated at that size, must be the drawn angle it
names. Every engine mark is round-tripped through the verifier (value and reason
move independently), and the F1 predicate is exercised both ways.
"""

import math
import types

import pytest
import sympy

from content.problems.semicircle_perp_chord import THEOREMS, semicircle_perp_chord
from content.scope.semicircle_perp_chord import semicircle_perp_chord_in_scope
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
        registry=InMemoryRegistry({semicircle_perp_chord.id: semicircle_perp_chord})
    )


def _points(p):
    pts = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in p["pos"].items()
    }
    (ax, ay), (bx, by), (sx, sy) = pts["A"], pts["B"], pts["S"]
    pts["O"] = (0.0, 0.0)
    pts["K"] = ((ax + sx) / 2, (ay + sy) / 2)  # the chord's midpoint, on BD
    pts["R"] = ((bx + sx) / 2, (by + sy) / 2)
    return pts


def _angle(pts, v, p, q):
    (vx, vy), (px, py), (qx, qy) = pts[v], pts[p], pts[q]
    ux, uy, wx, wy = px - vx, py - vy, qx - vx, qy - vy
    cos = (ux * wx + uy * wy) / (math.hypot(ux, uy) * math.hypot(wx, wy))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def _drawn(p):
    """The given and the three asked angles, measured off the drawn figure."""
    pts = _points(p)
    b1, d = _angle(pts, "B", "A", "D"), _angle(pts, "D", "A", "B")
    given, first = (b1, d) if p["mode"] == "b1" else (d, b1)
    return given, (first, _angle(pts, "B", "D", "S"), _angle(pts, "S", "K", "O"))


def test_every_answer_is_the_drawn_angle():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(semicircle_perp_chord.id, seed=seed).params
        given, want = _drawn(p)
        x = sympy.Symbol(p["letter"])
        for key, w in zip(
            ("answer_semicircle", "answer_same_segment", "answer_isosceles"), want
        ):
            assert p[key].free_symbols == {x}, (seed, key)
            assert math.isclose(float(p[key].subs(x, given)), w, abs_tol=1e-6), (
                seed,
                key,
            )


def test_the_chord_is_perpendicular_to_the_diameter_between_o_and_d():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(semicircle_perp_chord.id, seed=seed).params
        pts = _points(p)
        assert math.isclose(math.dist(pts["B"], pts["D"]), 2.0), seed
        assert math.isclose(_angle(pts, "K", "A", "D"), 90.0), seed
        assert 0 < math.dist(pts["O"], pts["K"]) < 1, seed


def test_the_source_s_answers():
    # 2026 May/June P2 Q10: B1 = x → D = 90 − x, B2 = x, S1 = 90 − 2x (numbers only)
    eng = _eng()
    for seed in range(200):
        p = eng.instantiate(semicircle_perp_chord.id, seed=seed).params
        if (p["mode"], p["letter"]) == ("b1", "x"):
            break
    else:
        pytest.fail("the source's mode is never drawn")
    x = sympy.Symbol("x")
    assert (
        p["answer_semicircle"],
        p["answer_same_segment"],
        p["answer_isosceles"],
    ) == (90 - x, x, 90 - 2 * x)


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(semicircle_perp_chord.id, seed=s).params for s in _SEEDS]
    assert {p["mode"] for p in ps} == {"b1", "d"}
    assert {p["letter"] for p in ps} == {"x", "y"}
    assert {p["theorem"] for p in ps} == set(THEOREMS)
    assert len({p["labels"]["A"] for p in ps}) > 3
    assert len({p["beta"] for p in ps}) > 10


def test_the_card_renders_every_theorem_and_both_modes():
    from worksheets.templates.euclidean_geometry import template_semicircle_perp_chord

    eng = _eng()
    seen = set()
    for seed in _SEEDS:
        p = eng.instantiate(semicircle_perp_chord.id, seed=seed).params
        card = template_semicircle_perp_chord(p)
        assert [s.marks for s in card.subparts] == [1, 3, 3, 2, 3]
        assert [s.auto_marks for s in card.subparts] == [0, 2, 2, 1, 0]
        quad = "".join(p["labels"][r] for r in "OKSR")
        assert quad in card.subparts[4].instruction
        seen.add((p["mode"], p["theorem"]))
    assert len(seen) == 2 * len(THEOREMS)


# ── grading: value and reason marks move independently ───────────────────────────


def _right(inst):
    one, two, three = (str(v) for v in _values(inst))
    return [
        {"value": one, "reason": "∠ in semi-circle"},
        {"value": two, "reason": "∠s in the same segment"},
        three,
    ]


def _values(inst):
    p = inst.params
    return (p["answer_semicircle"], p["answer_same_segment"], p["answer_isosceles"])


def _rate(inst, steps):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(s) for s in steps]))


@pytest.mark.parametrize("seed", [3, 4])
def test_all_right_scores_every_engine_mark(seed):
    inst = _eng().instantiate(semicircle_perp_chord.id, seed=seed)
    r = _rate(inst, _right(inst))
    assert (r.marks_awarded, r.marks_possible) == (5, 5) and r.is_correct


def test_an_equivalent_form_scores():
    inst = _eng().instantiate(semicircle_perp_chord.id, seed=3)
    x = inst.params["letter"]
    steps = _right(inst)
    steps[2] = f"-2*{x} + 90" if inst.params["mode"] == "b1" else f"-90 + 2*{x}"
    assert _rate(inst, steps).marks_awarded == 5


def test_a_wrong_reason_costs_only_its_mark():
    inst = _eng().instantiate(semicircle_perp_chord.id, seed=3)
    steps = _right(inst)
    steps[0]["reason"] = "sum of ∠s in a △"  # the chase's last line, not its theorem
    steps[1]["reason"] = "∠ in semi-circle"
    r = _rate(inst, steps)
    assert r.marks_awarded == 3
    assert r.steps[0].mistake_type == MistakeType.semantic_error
    assert r.steps[1].mistake_type == MistakeType.semantic_error


def test_a_number_for_the_letter_costs_the_value():
    inst = _eng().instantiate(semicircle_perp_chord.id, seed=3)
    steps = _right(inst)
    steps[0]["value"] = "60"  # a drawn size, not the answer in terms of the letter
    steps[2] = "30"
    r = _rate(inst, steps)
    assert r.marks_awarded == 3  # the first part keeps its reason mark
    assert r.steps[0].mistake_type == MistakeType.computation_error


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(semicircle_perp_chord.id, seed=seed)
        assert semicircle_perp_chord_in_scope(inst) == [], seed


def _source(**changes):
    # the source's mode, the figure drawn at β = 27 (numbers only)
    x = sympy.Symbol("x")
    p = {
        "mode": "b1",
        "letter": "x",
        "pos": {"B": 180.0, "D": 0.0, "A": 54.0, "S": -54.0},
        "answer_semicircle": 90 - x,
        "answer_same_segment": x,
        "answer_isosceles": 90 - 2 * x,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert semicircle_perp_chord_in_scope(_source()) == []


_X = sympy.Symbol("x")


@pytest.mark.parametrize(
    "change, match",
    [
        ({"pos": {"B": 170.0, "D": 0.0, "A": 54.0, "S": -54.0}}, "diameter"),
        ({"pos": {"B": 180.0, "D": 0.0, "A": 54.0, "S": -50.0}}, "perpendicular"),
        ({"pos": {"B": 180.0, "D": 0.0, "A": 100.0, "S": -100.0}}, "between O"),
        ({"pos": {"B": 180.0, "D": 0.0, "A": 80.0, "S": -80.0}}, "narrow"),
        ({"answer_isosceles": 90 - _X}, "answer_isosceles"),
        ({"answer_same_segment": 90 - _X}, "answer_same_segment"),
        ({"mode": "d"}, "answer_same_segment"),
        ({"letter": "y"}, "not in terms"),
    ],
    ids=[
        "not-diameter",
        "not-perp",
        "k-past-o",
        "crowded",
        "s1-wrong",
        "b2-wrong",
        "mode-mismatch",
        "letter",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = semicircle_perp_chord_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import template_semicircle_perp_chord

    assert PROBLEMS[semicircle_perp_chord.id].template is template_semicircle_perp_chord
