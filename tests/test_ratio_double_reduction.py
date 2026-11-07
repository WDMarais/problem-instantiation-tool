"""
ratio_double_reduction (2023 Nov P2 Q5.1): sin θ or cos θ given on an interval.
The answers are checked against an independent solve: θ itself is found in the
printed interval (the inverse ratio and its partner angle, moved by whole turns),
then the other ratio, sin 2θ and the asked ratio of base ± θ are evaluated in
floats. Then the exact form, the grader with follow-through, the model and the
card. Numbers only.
"""

import math
import random

import pytest
import sympy
from answer_entry import calc_decimal, exact_at

from content.problems import ratio_double_reduction as module
from content.problems.ratio_double_reduction import ratio_double_reduction
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in ratio_double_reduction.verifier_spec]
_FN = {"sin": math.sin, "cos": math.cos}


def _eng():
    return Engine(
        registry=InMemoryRegistry({ratio_double_reduction.id: ratio_double_reduction})
    )


def _all_params(n=300):
    eng = _eng()
    return [
        (seed, eng.instantiate(ratio_double_reduction.id, seed=seed).params)
        for seed in range(n)
    ]


def _theta(p) -> float:
    """The one angle in (lo°; hi°) with the given ratio, in degrees."""
    v = float(p["value"])
    if p["fn"] == "sin":
        first = math.degrees(math.asin(v))
        seeds = (first, 180 - first)
    else:
        first = math.degrees(math.acos(v))
        seeds = (first, -first)
    found = [
        x + 360 * k
        for x in seeds
        for k in range(-2, 3)
        if p["lo"] < x + 360 * k < p["hi"]
    ]
    assert all(abs(x - found[0]) < 1e-9 for x in found), (p, found)
    return found[0]


def test_the_answers_are_the_ratios_of_the_one_theta_in_the_interval():
    for seed, p in _all_params():
        t = math.radians(_theta(p))
        other = math.cos(t) if p["fn"] == "sin" else math.sin(t)
        assert float(p["answer_other"]) == pytest.approx(other), seed
        assert float(p["answer_double"]) == pytest.approx(math.sin(2 * t)), seed
        angle = math.radians(p["base"]) + p["sign"] * t
        assert float(p["answer_reduce"]) == pytest.approx(
            _FN[p["red_fn"]](angle), abs=1e-12
        ), seed


def test_answers_are_exact_and_the_base_is_past_a_turn():
    for seed, p in _all_params():
        for key in _KEYS:
            assert not p[key].has(sympy.Float), (seed, key)
        assert p["base"] >= 450 and p["base"] % 90 == 0, seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(600)]
    assert {(p["fn"], p["lo"]) for p in ps} == {
        ("sin", 90),
        ("sin", -90),
        ("cos", 0),
        ("cos", 180),
    }
    assert {p["base"] for p in ps} == set(module.BASES)
    assert {(p["red_fn"], p["sign"]) for p in ps} == {
        (f, s) for f in ("sin", "cos") for s in (1, -1)
    }
    # the other ratio is usually a surd, sometimes rational (a triple)
    surd = sum(not p["answer_other"].is_Rational for p in ps)
    assert 0 < len(ps) - surd < surd


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_exact_answers_score_nine_and_a_decimal_scores_nothing():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(ratio_double_reduction.id, seed=seed))
        assert r.marks_awarded == 9 == r.marks_possible, seed
    inst = eng.instantiate(ratio_double_reduction.id, seed=1)
    assert not exact_at(inst.params["answer_double"])
    typed = calc_decimal(inst.params["answer_double"])
    assert _rate(inst, {"answer_double": typed}).marks_awarded == 6


def test_a_wrong_sign_in_the_other_ratio_is_followed_through():
    for seed, p in _all_params(40):
        m = module.model(p)
        slip = -p["answer_other"]
        s, c = (p["value"], slip) if p["fn"] == "sin" else (slip, p["value"])
        submitted = {
            "answer_other": slip,
            "answer_double": 2 * s * c,
            "answer_reduce": p["answer_reduce"],
        }
        status = {v.name: v.status for v in check(m, module.OPS, submitted)}
        assert status["answer_other"] == "wrong", seed
        assert status["answer_double"] == "follow_through", seed


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    spec = ratio_double_reduction.verifier_spec
    for seed, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == [s["part"] for s in spec]
        assert [k for a in m.asks for k in a.answers] == _KEYS
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_three_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_ratio_double_reduction

    for _, p in _all_params(60):
        card = template_ratio_double_reduction(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [3, 3, 3]
        assert [sp.auto_marks for sp in card.subparts] == [3, 3, 3]
        assert all(sp.memo_steps for sp in card.subparts)
        # the memo ends on each answer
        for sp, key in zip(card.subparts, _KEYS):
            assert sp.memo_steps[-1].endswith(sympy.latex(p[key])), key
    assert (
        PROBLEMS[ratio_double_reduction.id].template is template_ratio_double_reduction
    )


def test_the_unsimplified_root_shows_only_when_it_simplifies():
    from worksheets.templates.trigonometry import template_ratio_double_reduction

    rng = random.Random(0)
    for _ in range(200):
        p = module._gen(rng)
        last = template_ratio_double_reduction(p).subparts[0].memo_steps[-1]
        n = sympy.fraction(1 - p["value"] ** 2)[0]
        # θ = −√48/7 = −4√3/7 has two "=", θ = −√21/5 one
        assert (last.count("=") == 2) == isinstance(sympy.sqrt(n), sympy.Mul), last
