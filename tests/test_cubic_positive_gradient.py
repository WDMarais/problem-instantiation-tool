"""
Calculus — ``cubic_positive_gradient`` (2023 Nov P1 7.3): for which x the tangent
to a cubic has a positive (or negative) gradient.

The generator's answers are never trusted: f is read back off the card's printed
LaTeX, differentiated by SymPy, and the set where f′ has the asked sign is found by
``solveset`` (which never names critical values or f′'s shape). Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import types
from collections import defaultdict

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.problems import cubic_positive_gradient as module
from content.problems.cubic_positive_gradient import cubic_positive_gradient
from content.scope.cubic_positive_gradient import cubic_positive_gradient_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.calculus import template_cubic_positive_gradient as template

_x = sympy.Symbol("x")
_R = sympy.S.Reals
_KEYS = ("derivative", "critical_values", "solution_set")


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry({cubic_positive_gradient.id: cubic_positive_gradient})
    )
    return [(s, eng.instantiate(cubic_positive_gradient.id, seed=s)) for s in range(n)]


def _printed_f(card):
    """f as the card prints it: "f(x) = - 2 x^{3} + 8 x"."""
    head, text = card.display_math.split(" = ", 1)
    assert head == "f(x)"
    text = text.replace("^{", "**(").replace("}", ")")
    return parse_expr(
        text, {"x": _x}, standard_transformations + (implicit_multiplication,)
    )


def _solve(card, relation):
    """f′, its zeros, and where f′ has the asked sign, from the printed f alone."""
    f1 = sympy.diff(_printed_f(card), _x)
    rel = sympy.Gt if relation == ">" else sympy.Lt
    return f1, frozenset(sympy.solve(f1, _x)), sympy.solveset(rel(f1, 0), _x, _R)


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        f1, zeros, region = _solve(template(p), p["relation"])
        assert sympy.expand(p["derivative"] - f1) == 0, seed
        assert len(zeros) == 2 and p["critical_values"] == zeros, seed
        assert p["solution_set"] == region, seed


def test_the_card_asks_the_sign_it_solves_for():
    for _, inst in _all(60):
        p = inst.params
        card = template(p)
        word = "positive" if p["relation"] == ">" else "negative"
        assert f"have a {word} gradient?" in card.instruction


def _results(**d):
    blank = ProblemModel(
        "cubic_positive_gradient", d, module._asks(defaultdict(lambda: None))
    )
    return {**d, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q7.3: f(x) = −2x³ + 8x, positive gradient; ±2/√3, between them
    p = _results(f=-2 * _x**3 + 8 * _x, relation=">")
    assert p["derivative"] == -6 * _x**2 + 8
    r = 2 / sympy.sqrt(3)
    assert p["critical_values"] == frozenset({-r, r})
    assert p["solution_set"] == sympy.Interval.open(-r, r)
    card = template(p)
    assert card.display_math == "f(x) = - 2 x^{3} + 8 x"
    assert card.worked_steps[-1] == (
        r"\therefore\; -\dfrac{2 \sqrt{3}}{3} < x < \dfrac{2 \sqrt{3}}{3}"
    )


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["relation"] for p in ps} == {"<", ">"}
    assert {p["a"] for p in ps} == set(module._A)
    # both regions: an interval between the zeros and the two rays outside them
    assert any(isinstance(p["solution_set"], sympy.Interval) for p in ps)
    assert any(isinstance(p["solution_set"], sympy.Union) for p in ps)
    # integer, fraction and surd critical values; f′ with and without an x term,
    # and with no constant (c = 0, a zero at x = 0)
    vals = [v for p in ps for v in p["critical_values"]]
    assert any(v.is_Integer for v in vals)
    assert any(v.is_Rational and not v.is_Integer for v in vals)
    assert any(not v.is_Rational for v in vals)
    assert any(p["b"] == 0 for p in ps) and any(p["b"] != 0 for p in ps)
    assert any(p["c"] == 0 for p in ps)


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(40):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 3 == full.marks_possible, seed
        # f′ without the power rule's coefficient: ax² + bx + c
        lazy = p["a"] * _x**2 + p["b"] * _x + p["c"]
        assert _rate(inst, derivative=lazy).marks_awarded == 2, seed
        # the critical values with their signs flipped (when that changes them)
        flipped = frozenset(-v for v in p["critical_values"])
        if flipped != p["critical_values"]:
            assert _rate(inst, critical_values=flipped).marks_awarded == 2, seed
        # the other region: between for outside, outside for between
        other = _R - p["solution_set"] - sympy.FiniteSet(*p["critical_values"])
        assert _rate(inst, solution_set=other).marks_awarded == 2, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert cubic_positive_gradient_in_scope(inst) == [], seed


def _fake(f, relation=">"):
    return types.SimpleNamespace(params={"f": f, "relation": relation})


def test_predicate_accepts_the_source_and_both_relations():
    f = -2 * _x**3 + 8 * _x
    assert cubic_positive_gradient_in_scope(_fake(f)) == []
    assert cubic_positive_gradient_in_scope(_fake(f, "<")) == []
    assert cubic_positive_gradient_in_scope(_fake(_x**3 + 3 * _x**2 + _x)) == []


def test_predicate_rejects_a_gradient_that_never_changes_sign():
    # f′ = 3x² + 3 > 0 everywhere; f′ = 3x² has one (double) zero
    assert cubic_positive_gradient_in_scope(_fake(_x**3 + 3 * _x))
    assert cubic_positive_gradient_in_scope(_fake(_x**3))


def test_predicate_rejects_a_non_strict_relation_and_a_non_cubic():
    assert cubic_positive_gradient_in_scope(_fake(-2 * _x**3 + 8 * _x, ">="))
    assert cubic_positive_gradient_in_scope(_fake(_x**2 - 4 * _x))


def test_the_card_shows_the_method():
    from worksheets.generate import PROBLEMS

    for _, inst in _all(60):
        p = inst.params
        card = template(p)
        steps = card.worked_steps
        # f′ against 0, f′ = 0, [divided through], the solve, the roots, shape, set
        assert len(steps) in (6, 7)
        assert steps[0].startswith("f'(x) = ") and steps[0].endswith(
            f"{p['relation']} 0"
        )
        assert ("between" in steps[-2]) == isinstance(p["solution_set"], sympy.Interval)
    assert PROBLEMS[cubic_positive_gradient.id].template is template
