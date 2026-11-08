"""
mast_area_angle (2023 Nov P2 Q7): a vertical mast MN over a horizontal triangle
NAB of area q; NB in letters, the show-that for MN, and α from numbers. α is
recomputed in floats from the printed numbers: the area rule and the right
triangle by hand, then asin. Numbers only.
"""

import math

import pytest

from content.problems import mast_area_angle as module
from content.problems.mast_area_angle import mast_area_angle
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _eng():
    return Engine(registry=InMemoryRegistry({mast_area_angle.id: mast_area_angle}))


def _all(n=300):
    eng = _eng()
    return [(s, eng.instantiate(mast_area_angle.id, seed=s)) for s in range(n)]


def _alpha(p) -> float:
    """α from MN = h: NB = 2q/(p sin α), and MN = NB tan β (β at B) or
    NB / tan β (β at the top)."""
    t = math.tan(math.radians(p["beta"]))
    k = 2 * p["q"] / p["p"] * (1 / t if p["at"] == "top" else t)  # MN·sin α
    first = math.degrees(math.asin(k / p["h"]))
    return first if p["acute"] else 180 - first


def _rate(inst, part, answer):
    steps = [
        SubmittedStep(answer if s["part"] == part else "nothing")
        for s in mast_area_angle.verifier_spec
    ]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_alpha_is_the_angle_the_numbers_give():
    for seed, inst in _all():
        p = inst.params
        assert float(p["answer_alpha"]) == pytest.approx(_alpha(p), abs=0.005), seed
        acute = float(p["answer_alpha"]) < 90
        assert acute == p["acute"], seed


def test_the_source_numbers_give_its_angle():
    # MN = 70, p = 80, q = 2 500, β = 42° at B, α acute: 53,51°
    from content.steps import trig_3d as t3

    height = t3.mast_height(t3.area_side(t3.Q, t3.P, t3.ALPHA), "depression", t3.BETA)
    value = t3.sin_from_height(height, 70, 80, 2500, 42)
    assert float(t3.angle_from_sin(value, True)) == 53.51


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {(p["at"], p["acute"]) for p in ps} == {
        (at, a) for at in module.AT for a in (True, False)
    }
    assert all(0 < float(p["sin_value"]) < 1 for p in ps)


def test_the_side_and_the_angle_score():
    for seed, inst in _all(30):
        p = inst.params
        assert _rate(inst, "side", "2*q/(p*sin(alpha))").marks_awarded == 1, seed
        assert _rate(inst, "side", "q/(p*sin(alpha))").marks_awarded == 0, seed
        assert _rate(inst, "side", "2*q/(p*cos(alpha))").marks_awarded == 0, seed
        typed = f"{float(p['answer_alpha']):.2f}"
        assert _rate(inst, "angle", typed).marks_awarded == 1, seed
        other = f"{180 - float(p['answer_alpha']):.2f}"
        assert _rate(inst, "angle", other).marks_awarded == 0, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(60):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("detail", ["full", "short"])
def test_the_card_prints_the_numbers_and_the_method(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_mast_area_angle

    for _, inst in _all(60):
        p = inst.params
        card = template_mast_area_angle(p, detail=detail)
        side, show, angle = card.subparts
        assert rf"\beta = {p['beta']}^\circ" in angle.instruction
        assert f"MN = {p['h']}$ m" in angle.instruction
        assert ("<" if p["acute"] else ">") + r" 90^\circ" in angle.instruction
        if detail == "full":
            assert len(side.memo_steps) == 3
            assert len(show.memo_steps) == 3
            assert len(angle.memo_steps) == 4
        assert card.graph_svg and "<svg" in card.graph_svg
    assert PROBLEMS[mast_area_angle.id].template is template_mast_area_angle
