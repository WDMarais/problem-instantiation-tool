"""
double_angle_extreme (2024 Nov P2 Q6.3): g(x) with a double angle in disguise, its
maximum or minimum, and the smallest x in the interval where g takes it. The
answers are checked against an independent solve: g evaluated in floats from its
printed coefficients on every whole degree of the interval (each extreme sits on a
multiple of 45°). Then the exact form, the grader, the model and the card. Numbers
only.
"""

import math

import pytest
import sympy

from content.problems import double_angle_extreme as module
from content.problems.double_angle_extreme import double_angle_extreme
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in double_angle_extreme.verifier_spec]


def _eng():
    return Engine(
        registry=InMemoryRegistry({double_angle_extreme.id: double_angle_extreme})
    )


def _all_params(n=300):
    eng = _eng()
    return [
        (seed, eng.instantiate(double_angle_extreme.id, seed=seed).params)
        for seed in range(n)
    ]


def _g(p, deg: int) -> float:
    """g at deg°, from the printed numerator and denominator."""
    c, k, x = p["c"], p["k"], math.radians(deg)
    s, co = math.sin(x), math.cos(x)
    top = {
        "sin_sq": c - 2 * c * s * s,
        "cos_sq": 2 * c * co * co - c,
        "sin_cos": 2 * c * s * co,
    }[p["form"]]
    return top / k


def test_the_answers_are_g_s_extreme_and_its_first_place():
    for seed, p in _all_params():
        lo = p["lo"] + (1 if p["lo_open"] else 0)
        hi = p["hi"] - (1 if p["hi_open"] else 0)
        xs = range(lo, hi + 1)
        vals = [_g(p, d) for d in xs]
        best = max(vals) if p["which"] == "max" else min(vals)
        assert float(p["answer_value"]) == pytest.approx(best), seed
        first = next(d for d, v in zip(xs, vals) if v == pytest.approx(best))
        assert p["answer_x"] == first, seed


def test_the_value_is_exact_and_the_angle_whole():
    for seed, p in _all_params():
        assert p["answer_value"].is_Rational, seed
        assert isinstance(p["answer_x"], int), seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(600)]
    assert {(p["form"], p["which"]) for p in ps} == {
        (f, w) for f in module.FORMS for w in ("max", "min")
    }
    assert {p["lo_open"] for p in ps} == {True, False}
    assert {p["c"] > 0 for p in ps} == {True, False}
    assert any(p["answer_x"] == 0 for p in ps)  # [0°; 360°) reaches x = 0°
    assert any(not p["answer_value"].is_Integer for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_exact_answers_score_four_and_a_decimal_loses_the_value():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(double_angle_extreme.id, seed=seed))
        assert r.marks_awarded == 4 == r.marks_possible, seed
    for seed in range(40):
        inst = eng.instantiate(double_angle_extreme.id, seed=seed)
        v = inst.params["answer_value"]
        if v.is_Integer:
            continue
        # what a calculator gives, to 2 decimals
        if round(float(v), 2) == float(v):  # 1/4, 3/2 … are exact at 2 decimals
            continue
        decimal = sympy.Float(round(float(v), 2))
        assert _rate(inst, {"answer_value": decimal}).marks_awarded == 1
        return
    pytest.fail("no draw with a fraction that rounds")


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    spec = double_angle_extreme.verifier_spec
    for seed, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == [s["part"] for s in spec]
        assert [k for a in m.asks for k in a.answers] == _KEYS
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_two_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_double_angle_extreme

    for _, p in _all_params(60):
        card = template_double_angle_extreme(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [3, 1]
        assert [sp.auto_marks for sp in card.subparts] == [3, 1]
        assert rf"{{{p['k']}}}" in card.instruction
        assert card.subparts[0].memo_steps[-1].endswith(sympy.latex(p["answer_value"]))
        assert card.subparts[1].memo_steps[-1].endswith(f"{p['answer_x']}^\\circ")
    assert PROBLEMS[double_angle_extreme.id].template is template_double_angle_extreme
