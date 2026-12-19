"""
``diameter_tangent_angles`` (2025 November P2 9.2): a diameter PF, the tangent at
F, MO cutting the circle at L, the chord PL and P̂ = θ; Ô₂ and M̂ with reasons.

The generator's answers are never trusted: they are recomputed two ways from what
the card prints, by the theorems (Ô₂ = 2P̂, then the right angle at F and the
triangle MOF) and by coordinates (P and F at the ends of a vertical diameter, L
found from the printed θ alone by turning the chord PF through θ about P, M where
OL meets the tangent y = −1). Every mark is round-tripped through the verifier,
with the memo's other route to Ô₂, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import functools
import math
import types

import pytest

from content.problems.diameter_tangent_angles import (
    CENTRAL_REASONS,
    TANGENT_REASONS,
    diameter_tangent_angles,
)
from content.scope.diameter_tangent_angles import diameter_tangent_angles_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry({diameter_tangent_angles.id: diameter_tangent_angles})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(diameter_tangent_angles.id, seed=s).params) for s in _SEEDS
    ]


def _by_theorems(theta):
    central = 2 * theta  # ∠ at centre = 2 × ∠ at circumference
    return central, 180 - 90 - central  # tan ⊥ radius, ∠s of △MOF


def _by_coordinates(theta):
    """Ô₂ and M̂ measured on a figure built from θ alone."""
    p, f = (0.0, 1.0), (0.0, -1.0)
    # the chord PL leaves P at θ to PF (straight down), towards the left
    d = (-math.sin(math.radians(theta)), -math.cos(math.radians(theta)))
    s = -2 * (d[0] * p[0] + d[1] * p[1])  # second meet of P + s·d with the circle
    lx, ly = p[0] + s * d[0], p[1] + s * d[1]
    central = math.degrees(math.acos(lx * f[0] + ly * f[1]))
    t = -1.0 / ly  # OL produced reaches the tangent y = −1
    mx = t * lx
    # M̂ between MO and MF: MF is horizontal, MO rises at atan(1 / |MF|)
    m_hat = math.degrees(math.atan2(1.0, abs(mx)))
    return central, m_hat


def test_every_answer_matches_both_independent_solves():
    for seed, p in _all_params():
        assert (p["answer_central"], p["answer_tangent"]) == _by_theorems(p["theta"]), (
            seed
        )
        central, m_hat = _by_coordinates(p["theta"])
        assert math.isclose(p["answer_central"], central, abs_tol=1e-9), seed
        assert math.isclose(p["answer_tangent"], m_hat, abs_tol=1e-9), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P2 Q9.2: P̂ = 32°; Ô₂ = 64°, M̂ = 26°
    assert _by_theorems(32) == (64, 26)
    central, m_hat = _by_coordinates(32)
    assert round(central, 9) == 64 and round(m_hat, 9) == 26


def test_draws_vary_every_choice():
    ps = [p for _, p in _all_params()]
    assert {p["theta"] for p in ps} == set(range(20, 34))
    assert len({p["labels"]["P"] for p in ps}) == 5
    assert {p["pose"]["reflect"] for p in ps} == {True, False}


# --- the verifier -----------------------------------------------------------


def _rate(inst, central=None, tangent=None):
    p = inst.params
    steps = [
        central
        or {
            "value": p["answer_central"],
            "reason": "∠ at centre = 2 × ∠ at circumference",
        },
        tangent or {"value": p["answer_tangent"], "reason": "tan ⊥ radius"},
    ]
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(s) for s in steps]))


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(diameter_tangent_angles.id, seed=seed))
        assert r.marks_awarded == 4 == r.marks_possible, seed
    inst = eng.instantiate(diameter_tangent_angles.id, seed=3)
    p = inst.params
    # the memo's other route: isosceles △OLP, then the exterior angle
    ext = {"value": p["answer_central"], "reason": "ext ∠ of Δ"}
    assert _rate(inst, central=ext).marks_awarded == 4
    # the diameter named for the radius is the same theorem
    diam = {"value": p["answer_tangent"], "reason": "Tan ⊥ diameter"}
    assert _rate(inst, tangent=diam).marks_awarded == 4
    # the tan-chord angle is a real theorem, but not this one
    wrong = {"value": p["answer_tangent"], "reason": "tan-chord angle"}
    assert _rate(inst, tangent=wrong).marks_awarded == 3
    # Ô₂ taken as P̂ itself (the angle at the circumference) loses the value
    same = {"value": p["theta"], "reason": "angle at centre"}
    assert _rate(inst, central=same).marks_awarded == 3
    # M̂ as 90° − θ (the triangle taken with P̂ for Ô₂) loses the value
    slip = {"value": 90 - p["theta"], "reason": "tan ⊥ radius"}
    assert _rate(inst, tangent=slip).marks_awarded == 3


def test_each_part_s_reason_is_a_distractor_in_the_other():
    assert "tan_perp_radius" in CENTRAL_REASONS
    assert "centre_double_circumference" in TANGENT_REASONS
    # the exterior angle is accepted for Ô₂ only
    assert "ext ∠ of △" in CENTRAL_REASONS["centre_double_circumference"]
    assert "ext ∠ of △" not in TANGENT_REASONS["centre_double_circumference"]


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        assert (
            diameter_tangent_angles_in_scope(types.SimpleNamespace(params=p)) == []
        ), seed


def _why(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    pos = changes.pop("pos", None)
    if pos:
        p["pos"].update(pos)
    p.update(changes)
    return diameter_tangent_angles_in_scope(types.SimpleNamespace(params=p))


@pytest.mark.parametrize(
    "change, match",
    [
        ({"theta": 30.5}, "not a whole number"),
        ({"pos": {"P": 80.0}}, "not a diameter"),
        ({"pos": {"L": 100.0}}, "never meets the tangent"),
        ({"pos": {"L": 190.0}}, "off the page"),
        ({"pos": {"L": 250.0}}, "too close"),
    ],
)
def test_predicate_rejects_an_ill_posed_figure(change, match):
    reasons = _why(**change)
    assert any(match in why for why in reasons), reasons


def test_predicate_rejects_answers_the_drawing_does_not_have():
    p = dict(_all_params())[3]
    assert any("answer_central" in w for w in _why(answer_central=p["theta"]))
    assert any("answer_tangent" in w for w in _why(answer_tangent=90 - p["theta"]))
    assert any("theta" in w for w in _why(theta=p["theta"] + 1))


def test_template_builds_two_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import template_diameter_tangent_angles

    for detail in ("full", "short"):
        for _, p in _all_params()[:20]:
            card = template_diameter_tangent_angles(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 3]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
    assert (
        PROBLEMS[diameter_tangent_angles.id].template
        is template_diameter_tangent_angles
    )
