"""
double_angle_in_p (2024 Nov P2 Q5.2): given sin α or cos α as p, an expression in a
shifted half of α written in terms of p. The answer is checked against an
independent evaluation: for several α, the printed expression in floats against
the answer at p = sin α or cos α (an identity, so it holds for every α). Then the
grader, the model and the card. Numbers only.
"""

import math

import pytest
import sympy

from content.problems import double_angle_in_p as module
from content.problems.double_angle_in_p import P, double_angle_in_p
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_FN = {"sin": math.sin, "cos": math.cos}
_EXPR = {
    "sin_cos": lambda t: math.cos(t) * math.sin(t),
    "diff_sq": lambda t: math.cos(t) ** 2 - math.sin(t) ** 2,
    "sin_sq": lambda t: 1 - 2 * math.sin(t) ** 2,
    "cos_sq": lambda t: 2 * math.cos(t) ** 2 - 1,
}


def _eng():
    return Engine(registry=InMemoryRegistry({double_angle_in_p.id: double_angle_in_p}))


def _all_params(n=300):
    eng = _eng()
    return [
        (seed, eng.instantiate(double_angle_in_p.id, seed=seed).params)
        for seed in range(n)
    ]


def test_the_answer_is_the_printed_expression_for_every_alpha():
    for seed, p in _all_params():
        assert p["answer"].free_symbols == {P}, seed
        for a_deg in (17, 101, 199, 287, 343):
            a = math.radians(a_deg)
            theta = math.radians(p["shift"]) + p["sign"] * a / 2
            printed = _EXPR[p["form"]](theta) / p["k"]
            ours = float(p["answer"].subs(P, _FN[p["given"]](a)))
            assert ours == pytest.approx(printed, abs=1e-12), (seed, a_deg)


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(600)]
    assert {(p["given"], p["form"]) for p in ps} == {
        (g, f) for g in ("sin", "cos") for f in module.FORMS
    }
    assert {(p["sign"], p["shift"]) for p in ps} == set(module.SHIFTS)
    assert {p["k"] for p in ps} == {1, 2, 3, 4, 5}
    assert {p["answer"].could_extract_minus_sign() for p in ps} == {True, False}


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_the_expression_scores_four_in_any_equivalent_form():
    eng = _eng()
    for seed in range(12):
        inst = eng.instantiate(double_angle_in_p.id, seed=seed)
        ans = inst.params["answer"]
        assert _rate(inst, ans).marks_awarded == 4, seed
        assert _rate(inst, str(ans)).marks_awarded == 4, seed
        unsimplified = f"({3 * ans})/3"  # e.g. (-3*p/4)/3
        assert _rate(inst, unsimplified).marks_awarded == 4, seed
        assert _rate(inst, str(-ans)).marks_awarded == 0, seed  # the sign slip


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_the_one_ask_answers_the_graded_key():
    spec = double_angle_in_p.verifier_spec
    for seed, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == [s["part"] for s in spec]
        assert [k for a in m.asks for k in a.answers] == ["answer"]
        assert same(m.answers()["answer"], p["answer"]), seed


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_prints_the_expression_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_double_angle_in_p

    for _, p in _all_params(60):
        card = template_double_angle_in_p(p, detail=detail)
        assert rf"\{p['given']}\alpha = p" in card.instruction
        assert rf"{abs(p['shift'])}^\circ" in card.display_math
        assert card.worked_steps[-1] == "= " + sympy.latex(p["answer"])
        if p["form"] == "sin_cos":  # the ×2/2 step is shown
            assert r"2\cos" in card.worked_steps[1]
    assert PROBLEMS[double_angle_in_p.id].template is template_double_angle_in_p
