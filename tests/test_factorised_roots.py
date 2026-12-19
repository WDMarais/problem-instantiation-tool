"""
Roots off a factorised equation — ``factorised_roots`` (2024 Nov P1 1.1.1).

The generator's answers are never trusted: the printed equation is parsed back
off the card and solved by SymPy, and the memo's last line must give those roots
in the order of the printed factors. Every mark is round-tripped through the
verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import re
import types
from collections import Counter

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.problems import factorised_roots as module
from content.problems.factorised_roots import factorised_roots
from content.scope.factorised_roots import factorised_roots_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.algebra import template_factorised_roots as template

_x = sympy.Symbol("x")


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({factorised_roots.id: factorised_roots}))
    return [(s, eng.instantiate(factorised_roots.id, seed=s)) for s in range(n)]


def _printed(card) -> sympy.Expr:
    """The left side of the printed equation, parsed back: "-(x - 4)^2 = 0"."""
    left, right = card.display_math.split(" = ")
    assert right == "0"
    return parse_expr(
        left.replace("^", "**"),
        {"x": _x},
        standard_transformations + (implicit_multiplication,),
    )


def _factor_roots(card) -> list:
    """The roots in the order the printed factors give them, read off the text:
    "x" is 0, "(x - 3)" is 3, a squared factor once."""
    left = card.display_math.split(" = ")[0]
    found = re.findall(r"\(x ([+-]) (\d+)\)|x(?![^(]*\))", left)
    roots = [
        0 if not sign else int(n) * (1 if sign == "-" else -1) for sign, n in found
    ]
    return roots if "^2" not in left else roots[:1]


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        card = template(p)
        solved = set(sympy.solve(_printed(card), _x))
        assert set(p["roots"]) == solved, seed
        assert set(_factor_roots(card)) == solved, seed


def test_the_memo_gives_the_roots_in_the_factors_order():
    for seed, inst in _all():
        card = template(inst.params)
        last = card.worked_steps[-1]
        got = [int(r) for r in re.findall(r"x = (-?\d+)", last)]
        assert got == _factor_roots(card), seed
        assert ("equal roots" in last) is (len(got) == 1), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q1.1.1: x(x − 3) = 0; x = 0 or x = 3
    p = module.source_params()
    assert p["roots"] == frozenset({0, 3})
    card = template(p)
    assert card.display_math == "x(x - 3) = 0"
    assert card.worked_steps[-1] == r"x = 0 \;\text{ or }\; x = 3"


def test_equal_factors_print_squared():
    card = template(module.solve({"k": -1, "m": 4, "n": 4}))
    assert card.display_math == "-(x - 4)^2 = 0"
    assert card.worked_steps[-1].startswith("x = 4")
    assert template(module.solve({"k": 2, "m": 0, "n": 0})).display_math == "2x^2 = 0"


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    shapes = Counter("common" if p["m"] == 0 else "binomials" for p in ps)
    assert 150 < shapes["common"] < 250
    assert {p["k"] for p in ps} == set(module.CONSTANTS)
    assert any(p["n"] < 0 for p in ps) and any(p["n"] > 0 for p in ps)
    assert any(p["m"] < 0 for p in ps) and any(p["m"] > 0 for p in ps)
    assert any(len(p["roots"]) == 1 for p in ps)


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(60):
        roots = inst.params["roots"]
        full = _rate(inst, roots)
        assert full.marks_awarded == 2 == full.marks_possible, seed
        if len(roots) == 2:
            first, second = inst.params["first_root"], inst.params["second_root"]
            # a sign slip on one root (x - 3 = 0 read as x = -3)
            if second != 0:
                assert _rate(inst, frozenset({first, -second})).marks_awarded == 1
            # both signs slipped
            if first and second and first != -second:
                assert _rate(inst, frozenset({-first, -second})).marks_awarded == 0


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert factorised_roots_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source_and_a_repeated_root():
    assert factorised_roots_in_scope(_fake()) == []
    assert factorised_roots_in_scope(_fake(m=3, roots=frozenset({3}))) == []


def test_predicate_rejects_bad_numbers_and_wrong_roots():
    assert factorised_roots_in_scope(_fake(k=0))
    assert factorised_roots_in_scope(_fake(n=sympy.Rational(1, 2)))
    assert factorised_roots_in_scope(_fake(roots=frozenset({0, -3})))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[factorised_roots.id].template is template
