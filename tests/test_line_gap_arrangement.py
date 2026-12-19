"""
line_gap_arrangement (2023 Nov P1 10.3): n people at random in a line; n!, and the
probability of exactly k between a named pair.

The generator's answers are never trusted. n! is recounted as a running product,
and the probability by counting the ordered places (i, j) the pair can take with
|i − j| = k + 1, out of n(n − 1), which never mentions blocks or (n − 2)!. For small
lines both are checked again by listing every permutation. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import itertools
import types
from collections import defaultdict

import sympy

from content.problems import line_gap_arrangement as module
from content.problems.line_gap_arrangement import line_gap_arrangement
from content.scope.line_gap_arrangement import line_gap_arrangement_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry({line_gap_arrangement.id: line_gap_arrangement})
    )
    return [(s, eng.instantiate(line_gap_arrangement.id, seed=s)) for s in range(n)]


def _solve(n, k):
    """The answers recomputed from the printed n and k."""
    total = 1
    for i in range(2, n + 1):
        total *= i
    pairs = sum(1 for i in range(n) for j in range(n) if abs(i - j) == k + 1)
    return total, sympy.Rational(pairs, n * (n - 1))


def _listed(n, k):
    """Both answers by listing every arrangement of 0 … n−1; the pair is 0 and 1."""
    perms = list(itertools.permutations(range(n)))
    hits = sum(1 for q in perms if abs(q.index(0) - q.index(1)) == k + 1)
    return len(perms), sympy.Rational(hits, len(perms))


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        assert _solve(p["n"], p["k"]) == (p["total"], p["p_gap"]), seed


def _results(n, k):
    blank = ProblemModel(
        "line_gap_arrangement",
        {"n": n, "k": k},
        module._asks(defaultdict(lambda: None)),
    )
    return replay(blank, module.OPS)


def test_the_ops_agree_with_listing_every_arrangement():
    for n in range(3, 8):
        for k in range(0, n - 1):
            r = _results(n, k)
            assert (r["total"], r["p_gap"]) == _listed(n, k), (n, k)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q10.3: 10 in a line, 5 between the pair
    r = _results(10, 5)
    assert r["total"] == 3628800
    assert r["positions"] == 4
    assert r["event"] == 322560
    assert r["p_gap"] == sympy.Rational(4, 45)


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["n"] for p in ps} == set(range(6, 13))
    # next to each other, at the two ends, and in between
    assert any(p["k"] == 0 for p in ps)
    assert any(p["k"] == p["n"] - 2 for p in ps)
    assert any(0 < p["k"] < p["n"] - 2 for p in ps)
    assert len({p["noun"] for p in ps}) == len(module.CONTEXTS)


def _rate(inst, total=None, p_gap=None):
    p = inst.params
    vals = [
        p["total"] if total is None else total,
        p["p_gap"] if p_gap is None else p_gap,
    ]
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(v) for v in vals]))


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(30):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 2 == full.marks_possible, seed
        # (n − 1)! for n!, and the event count forgetting the pair can swap
        assert _rate(inst, total=sympy.factorial(p["n"] - 1)).marks_awarded == 1
        assert _rate(inst, p_gap=p["p_gap"] / 2).marks_awarded == 1, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert line_gap_arrangement_in_scope(inst) == [], seed


def _fake(n, k):
    return types.SimpleNamespace(params={"n": n, "k": k})


def test_predicate_accepts_the_source_and_the_edges():
    assert line_gap_arrangement_in_scope(_fake(10, 5)) == []
    assert line_gap_arrangement_in_scope(_fake(6, 0)) == []
    assert line_gap_arrangement_in_scope(_fake(6, 4)) == []


def test_predicate_rejects_a_gap_the_line_cannot_hold():
    assert line_gap_arrangement_in_scope(_fake(6, 5))


def test_predicate_rejects_a_negative_gap_and_a_short_line():
    assert line_gap_arrangement_in_scope(_fake(6, -1))
    assert line_gap_arrangement_in_scope(_fake(2, 0))


def test_the_card_prints_n_k_and_the_method():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.probability import template_line_gap_arrangement

    for _, inst in _all(60):
        p = inst.params
        card = template_line_gap_arrangement(p)
        assert card.instruction.startswith(f"{p['n']} {p['noun']} ")
        gap = card.subparts[1].instruction
        if p["k"] == 0:
            assert "next to each other" in gap
        else:
            assert f"exactly {p['k']} " in gap
        assert [len(sp.memo_steps) for sp in card.subparts] == [2, 5]
    assert PROBLEMS[line_gap_arrangement.id].template is template_line_gap_arrangement
