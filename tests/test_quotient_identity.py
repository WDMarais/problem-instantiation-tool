"""
quotient_identity (2023 Nov P2 Q5.2): a quotient that simplifies to 1 ∓ sin x or
1 ∓ cos x; where it is undefined on an interval; the minimum of y = quotient + q.
The answers are checked against an independent float evaluation of the printed
quotient: the identity at many x, the undefined x by scanning the interval's whole
degrees, the minimum by a fine scan where it is defined. Then the grader, the model
and the card. Numbers only.
"""

import math

import pytest

from content.problems import quotient_identity as module
from content.problems.quotient_identity import quotient_identity
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_FN = {"sin": math.sin, "cos": math.cos}


def _eng():
    return Engine(registry=InMemoryRegistry({quotient_identity.id: quotient_identity}))


def _all_params(n=200):
    eng = _eng()
    return [
        (seed, eng.instantiate(quotient_identity.id, seed=seed).params)
        for seed in range(n)
    ]


def _parts(p):
    """(numerator, denominator) of the printed quotient, as float functions of x
    in degrees."""
    r = _FN[p["ratio"]]
    o = _FN["cos" if p["ratio"] == "sin" else "sin"]

    def num(d):
        x = math.radians(d)
        return o(x) ** 4 + math.sin(x) ** 2 * math.cos(x) ** 2

    def den(d):
        return 1 + p["den_sign"] * r(math.radians(d))

    return num, den


def test_the_quotient_is_its_simplified_form_wherever_it_is_defined():
    for seed, p in _all_params():
        num, den = _parts(p)
        r = _FN[p["ratio"]]
        for d in (13, 77, 151, 222, 301, -40):
            simp = 1 - p["den_sign"] * r(math.radians(d))
            assert num(d) / den(d) == pytest.approx(simp, abs=1e-12), (seed, d)


def test_undefined_is_every_whole_degree_where_the_denominator_is_zero():
    for seed, p in _all_params():
        _, den = _parts(p)
        zeros = tuple(d for d in range(p["lo"], p["hi"] + 1) if abs(den(d)) < 1e-12)
        assert zeros == tuple(p["answer_undefined"]), seed


def test_the_minimum_is_the_least_value_where_it_is_defined():
    for seed, p in _all_params(60):
        num, den = _parts(p)
        vals = [
            num(d / 10) / den(d / 10) + p["q"]
            for d in range(0, 3600)
            if abs(den(d / 10)) > 1e-9
        ]
        assert min(vals) == pytest.approx(float(p["answer_min"]), abs=1e-9), seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(400)]
    assert {(p["ratio"], p["den_sign"]) for p in ps} == {
        (r, s) for r in module.RATIOS for s in (1, -1)
    }
    assert {(p["lo"], p["hi"]) for p in ps} == set(module.INTERVALS)
    assert {p["order"] for p in ps} == set(module.ORDERS)
    assert {p["q"] for p in ps} == set(range(-3, 4))
    assert {len(p["answer_undefined"]) for p in ps} == {1, 2}


def _rate(inst, part, answer):
    steps = [
        SubmittedStep(answer if s["part"] == part else "nothing")
        for s in quotient_identity.verifier_spec
    ]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_one_of_two_undefined_angles_earns_one_mark():
    eng = _eng()
    seen = 0
    for seed in range(60):
        inst = eng.instantiate(quotient_identity.id, seed=seed)
        xs = inst.params["answer_undefined"]
        if len(xs) == 2:
            seen += 1
            assert _rate(inst, "undefined", frozenset(xs[:1])).marks_awarded == 1
    assert seen


def test_the_grader_takes_the_answers():
    eng = _eng()
    for seed in range(20):
        inst = eng.instantiate(quotient_identity.id, seed=seed)
        p = inst.params
        right = [frozenset(p["answer_undefined"]), p["answer_min"]]
        assert (
            inst.verifier.rate(
                SolutionAttempt(steps=[SubmittedStep(v) for v in right])
            ).marks_awarded
            == 4
        ), seed
        # the greatest, 2 + q, is never reached: no marks for it
        wrong = [frozenset(p["answer_undefined"]), p["answer_min"] + 2]
        assert (
            inst.verifier.rate(
                SolutionAttempt(steps=[SubmittedStep(v) for v in wrong])
            ).marks_awarded
            == 2
        ), seed


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    spec = quotient_identity.verifier_spec
    for _, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == ["prove", "undefined", "minimum"]
        graded = [k for a in m.asks for k in a.answers]
        assert graded == [s["param_key"] for s in spec]


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_prints_the_quotient_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_quotient_identity

    for _, p in _all_params(60):
        card = template_quotient_identity(p, detail=detail)
        sign = "+" if p["den_sign"] > 0 else "-"
        assert rf"{{1 {sign} \{p['ratio']} x}}" in card.display_math
        assert [s.marks for s in card.subparts] == [4, 2, 2]
    assert PROBLEMS[quotient_identity.id].template is template_quotient_identity
