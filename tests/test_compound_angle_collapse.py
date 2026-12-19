"""
Derive a compound-angle expansion, hence solve the equation it collapses —
``compound_angle_collapse`` (2026 May/June P2 5.1).

The generator's answers are never trusted: the right-hand side is evaluated
numerically from the printed angles at several x (it must not move), and
k·g(x) = that constant is solved by scanning every whole degree in [0°; 360°].
Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways.
"""

import math
import types

import pytest
import sympy

from content.problems.compound_angle_collapse import compound_angle_collapse
from content.scope.compound_angle_collapse import compound_angle_collapse_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(300)
_TRIG = {"sin": math.sin, "cos": math.cos, "tan": math.tan}


def _eng():
    return Engine(
        registry=InMemoryRegistry({compound_angle_collapse.id: compound_angle_collapse})
    )


def _rhs(p, x: float) -> float:
    """The printed right-hand side at x degrees, term by term."""
    a = math.radians(p["alpha"] + p["a_x_sign"] * x)
    b = math.radians(p["beta"] + p["b_x_sign"] * x)
    if p["outer"] == "sin":
        first, second = math.sin(a) * math.cos(b), math.cos(a) * math.sin(b)
        return first + second if p["form_sign"] > 0 else first - second
    first, second = math.cos(a) * math.cos(b), math.sin(a) * math.sin(b)
    return first - second if p["form_sign"] > 0 else first + second


def _solve(p) -> frozenset:
    c = _rhs(p, 0.0)
    for x in (17.0, 111.0, 250.0):
        assert math.isclose(_rhs(p, x), c, abs_tol=1e-12), "x does not cancel"
    k = float(p["k"])
    g = _TRIG[p["g"]]
    found = set()
    for x in range(361):
        if p["g"] == "tan" and x % 180 == 90:
            continue
        if math.isclose(k * g(math.radians(x)), c, abs_tol=1e-9):
            found.add(sympy.Integer(x))
    return frozenset(found)


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(compound_angle_collapse.id, seed=seed).params
        assert _solve(p) == p["answer_solutions"], seed
        assert p["answer_solutions"], seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q5.1.2: √3·cos x against sin(50° + x)cos(10° − x) +
    # cos(50° + x)sin(10° − x) on [0°; 360°] gives 60° and 300° (numbers only)
    p = {
        "outer": "sin",
        "form_sign": 1,
        "alpha": 50,
        "beta": 10,
        "a_x_sign": 1,
        "b_x_sign": -1,
        "k": sympy.sqrt(3),
        "g": "cos",
    }
    assert _solve(p) == {60, 300}


def test_every_form_and_function_is_drawn():
    eng = _eng()
    seen = {
        (p["form"], p["g"])
        for p in (
            eng.instantiate(compound_angle_collapse.id, seed=s).params
            for s in range(400)
        )
    }
    assert {f for f, _ in seen} == {"sin_sum", "sin_diff", "cos_sum", "cos_diff"}
    assert {g for _, g in seen} == {"sin", "cos", "tan"}


def test_the_memo_derives_the_formula_it_states():
    # the derivation's last line is the derived formula's right-hand side
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(compound_angle_collapse.id, seed=seed).params
        assert "=" + p["derived_latex"].split("=", 1)[1] == p["derive_steps"][-1]


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_the_solution_set_round_trips_through_the_verifier():
    eng = _eng()
    for seed in range(20):
        inst = eng.instantiate(compound_angle_collapse.id, seed=seed)
        right = _rate(inst, inst.params["answer_solutions"])
        assert right.is_correct and right.marks_awarded == 2, seed
        assert _rate(inst, frozenset({sympy.Integer(7)})).marks_awarded == 0, seed


def _source(**changes):
    """The source's 5.1.2, as the predicate reads it."""
    p = {
        "outer": "sin",
        "form_sign": 1,
        "alpha": 50,
        "beta": 10,
        "a_x_sign": 1,
        "b_x_sign": -1,
        "k": sympy.sqrt(3),
        "g": "cos",
        "answer_solutions": frozenset({sympy.Integer(60), sympy.Integer(300)}),
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert compound_angle_collapse_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"b_x_sign": 1}, "x does not cancel"),
        ({"k": sympy.Integer(5)}, "special"),
        ({"answer_solutions": frozenset({sympy.Integer(60)})}, "solutions"),
    ],
    ids=["x-stays", "not-special", "wrong-set"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    assert any(match in r for r in compound_angle_collapse_in_scope(_source(**change)))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_compound_angle_collapse

    assert (
        PROBLEMS[compound_angle_collapse.id].template
        is template_compound_angle_collapse
    )
