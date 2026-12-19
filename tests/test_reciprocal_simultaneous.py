"""
A line and a reciprocal equation, solved simultaneously —
``reciprocal_simultaneous`` (2023 Nov P1 1.2).

The generator's answers are never trusted: the system is read back off the
printed card and solved by sympy.solve. Every mark is round-tripped through the
verifier, the model is replayed, and the F1 predicate is exercised both ways.
"""

import re
import types

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems import reciprocal_simultaneous as module
from content.problems.reciprocal_simultaneous import reciprocal_simultaneous
from content.scope.reciprocal_simultaneous import reciprocal_simultaneous_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.algebra import template_reciprocal_simultaneous as template

X, Y = sympy.symbols("x y")
_IMPLICIT = (*standard_transformations, implicit_multiplication_application)
_RECIPROCALS = re.compile(
    r"(-?)\\frac\{(\d+)\}\{x\} ([-+]) \\frac\{(\d+)\}\{y\} = (-?\d+)$"
)


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry({reciprocal_simultaneous.id: reciprocal_simultaneous})
    )
    return [(s, eng.instantiate(reciprocal_simultaneous.id, seed=s)) for s in range(n)]


def _read(card):
    """The printed system: the line as an equation, and (p, q, k)."""
    line_tex, recip_tex = card.display_math.split(r" \quad \text{and} \quad ")
    lhs, rhs = line_tex.split("=")
    line = sympy.Eq(
        parse_expr(lhs, {"x": X, "y": Y}, transformations=_IMPLICIT),
        sympy.Integer(rhs),
    )
    sp, p, sq, q, k = _RECIPROCALS.match(recip_tex).groups()
    p, q = int(p) * (-1 if sp else 1), int(q) * (-1 if sq == "-" else 1)
    return line, (p, q, int(k))


def _solve(card):
    """(x-values, y-values, pairs), solved from what the card prints."""
    line, (p, q, k) = _read(card)
    found = sympy.solve([line, sympy.Eq(p / X + q / Y, k)], [X, Y], dict=True)
    pairs = frozenset((s[X], s[Y]) for s in found)
    return frozenset(x for x, _ in pairs), frozenset(y for _, y in pairs), pairs


def _plain(tex: str) -> str:
    return re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"(\1/\2)", tex).replace(" ", "")


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        xs, ys, pairs = _solve(template(p))
        assert (xs, ys) == (p["x_values"], p["y_values"]), seed
        assert pairs == p["solution_pairs"], seed


def test_the_memo_ends_on_the_pairs_it_solved():
    for seed, inst in _all():
        card = template(inst.params)
        printed = re.findall(r"\(([^;]+);\\ ([^)]+)\)", card.worked_steps[-1])
        got = {(sympy.sympify(_plain(x)), sympy.sympify(_plain(y))) for x, y in printed}
        assert got == _solve(card)[2], seed


def test_equal_roots_are_named():
    for seed, inst in _all():
        steps = template(inst.params).worked_steps
        touching = len(inst.params["solution_pairs"]) == 1
        assert ("equal roots" in steps[5]) == touching, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q1.2: x + 2y = 2 and 1/x − 1/y = −1; 2y² − 5y + 2 = 0, so
    # y = 1/2 or 2 and x = 1 or −2 (numbers only)
    card = template(module.source_params())
    assert card.display_math == (
        r"x + 2 y = 2 \quad \text{and} \quad \frac{1}{x} - \frac{1}{y} = -1"
    )
    assert card.worked_steps[3] == "2 y^{2} - 5 y + 2 = 0"
    half = sympy.Rational(1, 2)
    assert _solve(card)[:2] == (frozenset({1, -2}), frozenset({half, 2}))


def _rate(inst, xs, ys):
    steps = [SubmittedStep(xs), SubmittedStep(ys)]
    return inst.verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


def test_every_mark_round_trips():
    for seed, inst in _all(60):
        xs, ys, _ = _solve(template(inst.params))
        assert _rate(inst, xs, ys) == 2, seed
        # the letters swapped: no marks unless the two sets agree
        assert _rate(inst, ys, xs) == 2 * (xs == ys), seed
        # the x-values' signs slipped: the y-values' mark stands
        slipped = frozenset(-v for v in xs)
        assert _rate(inst, slipped, ys) == 1 + (slipped == xs), seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["isolate"] for p in ps} == {"x", "y"}
    assert {p["b"] for p in ps} == set(module.B_VALUES)
    assert {len(p["solution_pairs"]) for p in ps} == {1, 2}
    denominators = {v.q for p in ps for v in (*p["x_values"], *p["y_values"])}
    assert denominators == {1, 2, 3, 4}
    assert any(v < 0 for p in ps for v in p["x_values"])


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert reciprocal_simultaneous_in_scope(inst) == [], seed


def _fake(**over):
    g = {"b": 2, "c": 2, "p": 1, "q": -1, "k": -1, "isolate": "x"}
    return types.SimpleNamespace(params=g | over)


def test_predicate_accepts_the_source():
    assert reciprocal_simultaneous_in_scope(_fake()) == []


def test_predicate_rejects_ill_posed_systems():
    assert reciprocal_simultaneous_in_scope(_fake(c=5))  # irrational roots
    assert reciprocal_simultaneous_in_scope(_fake(b=1, c=0, q=1, k=1))  # none
    assert reciprocal_simultaneous_in_scope(_fake(p=2, q=-2, k=-2))  # a factor
    assert reciprocal_simultaneous_in_scope(_fake(b=0))
    assert reciprocal_simultaneous_in_scope(_fake(isolate="z"))


def test_predicate_rejects_what_a_paper_would_not_print():
    # (−2/3; −1/6): a sixth
    assert reciprocal_simultaneous_in_scope(_fake(b=2, c=-1, p=2, q=-1, k=3))
    # (−10; 5/3): past ±8
    assert reciprocal_simultaneous_in_scope(_fake(b=3, c=-5, p=2, q=2, k=1))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[reciprocal_simultaneous.id].template is template
