"""
building_worker (2024 Nov P2 Q8): a building KL, observers P and Q, a worker at
W on KL. PK and LW are recomputed in floats from the printed numbers, at full
precision (the cosine rule solved by the quadratic formula, then tan), and must
agree with the memo's step-by-step rounding to within the grader's tolerance.
Numbers only.
"""

import math

import pytest

from content.problems import building_worker as module
from content.problems.building_worker import building_worker
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _eng():
    return Engine(registry=InMemoryRegistry({building_worker.id: building_worker}))


def _all(n=300):
    eng = _eng()
    return [(s, eng.instantiate(building_worker.id, seed=s)) for s in range(n)]


def _float_answers(p) -> tuple[float, float]:
    rad = math.radians
    pk = p["h"] / math.tan(rad(float(p["theta"])))
    # d² = x² + pk² − 2·x·pk·cos K
    b = -2 * pk * math.cos(rad(float(p["angle_k"])))
    c = pk * pk - p["d"] ** 2
    kq = (-b + math.sqrt(b * b - 4 * c)) / 2
    if p["at_w"] == "obtuse_at_w":
        kw = kq / math.tan(rad(180 - p["given_w"]))
    else:
        kw = kq * math.tan(rad(p["given_w"]))
    return pk, p["h"] - kw


def _rate(inst, part, answer):
    steps = [
        SubmittedStep(answer if s["part"] == part else "nothing")
        for s in building_worker.verifier_spec
    ]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_the_answers_are_what_the_numbers_give():
    for seed, inst in _all():
        p = inst.params
        pk, lw = _float_answers(p)
        assert float(p["answer_base"]) == pytest.approx(pk, abs=0.005), seed
        assert float(p["answer_below"]) == pytest.approx(lw, abs=0.1), seed
        assert 0 < float(p["answer_below"]) < p["h"], seed


def test_the_source_numbers_give_its_answers():
    # KL = 16, θ = 46,85°, PQ = 19, K = 105,61°, LŴQ = 122°: 15 m, then 10,81 m
    from sympy import Rational as R

    p = {
        "h": 16,
        "theta": R("46.85"),
        "d": 19,
        "angle_k": R("105.61"),
        "at_w": "obtuse_at_w",
        "given_w": 122,
    }
    r = module._results(p)
    assert (r["answer_base"], r["b"], r["c"]) == (15, R("8.07"), -136)
    assert float(r["answer_below"]) == 10.81


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {(p["at_p"], p["at_w"]) for p in ps} == {
        (a, w) for a in module.AT_P for w in module.AT_W
    }
    whole = sum(p["answer_base"] == int(p["answer_base"]) for p in ps)
    assert whole > 0.8 * len(ps)  # PK whole, as the source's, but for steep angles
    assert all(p["d"] > p["answer_base"] for p in ps)


def test_pk_and_lw_score():
    for seed, inst in _all(30):
        p = inst.params
        pk, lw = _float_answers(p)
        assert _rate(inst, "base", f"{pk:.2f}").marks_awarded == 1, seed
        assert _rate(inst, "below", f"{lw:.2f}").marks_awarded == 1, seed
        # KW, the height of the worker, is not LW
        kw = f"{p['h'] - lw:.2f}"
        if abs(2 * lw - p["h"]) > 0.3:
            assert _rate(inst, "below", kw).marks_awarded == 0, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(60):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("detail", ["full", "short"])
def test_the_card_prints_the_numbers_and_the_method(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_building_worker

    for _, inst in _all(60):
        p = inst.params
        card = template_building_worker(p, detail=detail)
        assert f"KL = {p['h']}$ m" in card.instruction
        assert f"${p['d']}$ m apart" in card.instruction
        base, below = card.subparts
        if detail == "full":
            assert len(base.memo_steps) == 2
            assert len(below.memo_steps) == 7
        assert card.graph_svg and "<svg" in card.graph_svg
    assert PROBLEMS[building_worker.id].template is template_building_worker
