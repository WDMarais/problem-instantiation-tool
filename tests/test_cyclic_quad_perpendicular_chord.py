"""
``cyclic_quad_perpendicular_chord`` (2025 November P2 10): a cyclic quad PQRS, the
chord QT meeting SR at right angles at V, PT and ST drawn, Q̂₂ = α and R̂ = Ŝ₁;
QT̂S with reasons, then PQ ∥ SR and PT a diameter.

The generator's answers are never trusted: QT̂S is recomputed two ways from the
printed α, by the theorems (∠s of △QVR, then the same segment) and by coordinates
(a vertical chord QT at an arbitrary offset, R found by turning QT through α about
Q, S where the horizontal through R meets the circle again, QT̂S measured). Every
engine mark is round-tripped through the verifier, with the memo's other route,
and the F1 predicate is exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types

import pytest

from content.problems.cyclic_quad_perpendicular_chord import (
    REASONS,
    cyclic_quad_perpendicular_chord,
)
from content.scope.cyclic_quad_perpendicular_chord import (
    cyclic_quad_perpendicular_chord_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_ID = cyclic_quad_perpendicular_chord.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: cyclic_quad_perpendicular_chord}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(_ID, seed=s).params) for s in _SEEDS]


def _by_theorems(alpha):
    r_hat = 180 - 90 - alpha  # ∠s of △QVR, V̂₂ = 90°
    return r_hat  # QT̂S = R̂, ∠s in the same segment


def _by_coordinates(alpha, offset):
    """QT̂S measured on a figure built from α alone, QT the vertical chord x = offset."""
    h = math.sqrt(1 - offset**2)
    q, t = (offset, h), (offset, -h)
    # QR leaves Q at α to QT (straight down), towards the right
    d = (math.sin(math.radians(alpha)), -math.cos(math.radians(alpha)))
    s = -2 * (d[0] * q[0] + d[1] * q[1])  # second meet of Q + s·d with the circle
    r = (q[0] + s * d[0], q[1] + s * d[1])
    sp = (-r[0], r[1])  # SR horizontal, so ⊥ QT
    a = math.atan2(q[1] - t[1], q[0] - t[0]) - math.atan2(sp[1] - t[1], sp[0] - t[0])
    return abs(math.degrees(math.atan2(math.sin(a), math.cos(a))))


def test_every_answer_matches_both_independent_solves():
    for seed, p in _all_params():
        assert p["answer_angle"] == _by_theorems(p["alpha"]), seed
        for offset in (-0.2, 0.0, 0.25):
            measured = _by_coordinates(p["alpha"], offset)
            assert math.isclose(p["answer_angle"], measured, abs_tol=1e-9), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P2 Q10: Q̂₂ = 35°; R̂ = QT̂S = 55°
    assert _by_theorems(35) == 55
    assert round(_by_coordinates(35, 0.1), 9) == 55


def test_draws_vary_every_choice():
    ps = [p for _, p in _all_params()]
    assert {p["alpha"] for p in ps} == set(range(20, 41))
    assert len({p["u"] for p in ps}) > 100
    assert len({p["labels"]["P"] for p in ps}) == 5
    assert {p["pose"]["reflect"] for p in ps} == {True, False}


# --- the verifier -----------------------------------------------------------


def _rate(inst, value=None, reason="∠s in the same segment"):
    v = inst.params["answer_angle"] if value is None else value
    step = SubmittedStep({"value": v, "reason": reason})
    return inst.verifier.rate(SolutionAttempt(steps=[step]))


def test_both_routes_score_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(_ID, seed=seed))
        assert r.marks_awarded == 2 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=3)
    alpha = inst.params["alpha"]
    # the memo's other route: Ŝ₂ = Q̂₂, then the angles of △SVT
    assert _rate(inst, reason="sum of angles in a triangle").marks_awarded == 2
    # real theorems, but not this step's
    for wrong in ("opp ∠s of cyclic quad", "tan-chord angle", "∠ in semi-circle"):
        assert _rate(inst, reason=wrong).marks_awarded == 1, wrong
    # QT̂S taken as Q̂₂ itself loses the value
    assert _rate(inst, value=alpha).marks_awarded == 1


def test_the_triangle_route_is_its_own_theorem():
    assert not any("triangle" in s for s in REASONS["same_segment"])
    inst = _eng().instantiate(_ID, seed=3)
    # either route's closing theorem, alone or with the other route's
    for reason in (
        "∠s in the same segment",
        "sum of ∠s in △",
        "∠s of △QVR; ∠s in the same segment",
    ):
        assert _rate(inst, reason=reason).marks_awarded == 2, reason
    assert _rate(inst, reason="∠s of △; opp ∠s of cyclic quad").marks_awarded == 1


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = cyclic_quad_perpendicular_chord_in_scope(
            types.SimpleNamespace(params=p)
        )
        assert reasons == [], (seed, reasons)


def _why(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    pos = changes.pop("pos", None)
    if pos:
        p["pos"].update(pos)
    p.update(changes)
    return cyclic_quad_perpendicular_chord_in_scope(types.SimpleNamespace(params=p))


def _layout(alpha, u):
    """The source's shape at α and u, built here (PQ ∥ SR horizontal, PT vertical
    through the centre) for the room rejections."""
    w = 2 * alpha - 90 + u
    return {"P": 90 + u, "Q": 90 - u, "R": w, "S": 180 - w, "T": u - 90}


@pytest.mark.parametrize(
    "change, match",
    [
        ({"alpha": 30.5}, "not a whole number"),
        ({"labels": dict(zip("PQRSTV", "ABCDEO"))}, "six distinct"),
        ({"labels": dict(zip("PQRSTV", "ABCDEA"))}, "six distinct"),
        ({"pos": {"S": -60.0}}, "in order"),
        ({"pos": {"S": 175.0}}, "right angles"),
        ({"pos": {"P": 120.0}}, "PT is not a diameter"),
        ({"alpha": 31, "answer_angle": 59, "pos": _layout(31, 15)}, "no room for"),
        ({"alpha": 20, "answer_angle": 70, "pos": _layout(20, 55)}, "no room for"),
        ({"alpha": 45, "answer_angle": 45, "pos": _layout(45, 18)}, "QV is"),
        ({"alpha": 20, "answer_angle": 70, "pos": _layout(20, 45)}, "VR is"),
        ({"alpha": 20, "answer_angle": 70, "pos": _layout(20, 25)}, "VT is"),
    ],
)
def test_predicate_rejects_an_ill_posed_figure(change, match):
    reasons = _why(**change)
    assert any(match in why for why in reasons), reasons


def test_predicate_rejects_numbers_the_drawing_does_not_have():
    p = dict(_all_params())[3]
    assert any("answer_angle" in w for w in _why(answer_angle=p["alpha"]))
    assert any("alpha" in w for w in _why(alpha=p["alpha"] + 1))


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_cyclic_quad_perpendicular_chord,
    )

    for detail in ("full", "short"):
        for _, p in _all_params()[:20]:
            card = template_cyclic_quad_perpendicular_chord(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [3, 3, 2]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
    assert PROBLEMS[_ID].template is template_cyclic_quad_perpendicular_chord
