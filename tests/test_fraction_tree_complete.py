"""
``fraction_tree_complete`` (Cambridge 0580 2025 specimen P4 7). Numbers only.

The generator's answers are never trusted: the three fractions and the period are
read back off the card, and the answers recomputed by counting days — a stretch of
days split by those fractions, no tree formula. Both trees' branch labels are read
back out of their figures. Every mark is round-tripped through the verifier, the
model is replayed, and the F1 predicate is exercised both ways.
"""

import re
from collections import defaultdict
from fractions import Fraction
from math import lcm

import pytest
import sympy

from content.problems.fraction_tree_complete import (
    CONTEXTS,
    OPS,
    _asks,
    fraction_tree_complete,
    model,
)
from content.scope.fraction_tree_complete import fraction_tree_complete_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.probability import template_fraction_tree_complete

_SEEDS = range(200)
_FRAC = re.compile(r"\\tfrac\{(\d+)\}\{(\d+)\}")


def _eng():
    return Engine(
        registry=InMemoryRegistry({fraction_tree_complete.id: fraction_tree_complete})
    )


def _card(p):
    return template_fraction_tree_complete(p, conv=CAMBRIDGE)


def _read(card):
    """(n, p, q1, q2) as the card prints them."""
    p, q1, q2 = (Fraction(int(a), int(b)) for a, b in _FRAC.findall(card.instruction))
    (n,) = map(int, re.findall(r"period of (\d+) days", card.subparts[0].instruction))
    return n, p, q1, q2


def _solve(card):
    """The expected count and the total, by counting a stretch of days long enough
    that every split is whole."""
    n, p, q1, q2 = _read(card)
    days = lcm(p.denominator, q1.denominator, q2.denominator) * p.denominator
    first = days * p
    second = first * q1 + (days - first) * q2
    return n * p, Fraction(second, days)


def _labels(svg):
    return re.findall(r">([^<>]+)</text>", svg)


def test_every_answer_matches_an_independent_count():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(fraction_tree_complete.id, seed=seed).params
        expected, total = _solve(_card(p))
        assert expected.denominator == 1, seed
        assert (expected, total) == (p["expected"], Fraction(str(p["answer"]))), seed


def test_the_memo_prints_the_answers_it_grades():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(fraction_tree_complete.id, seed=seed).params
        card = _card(p)
        expected, total = _solve(card)
        a, _, c = card.subparts
        assert a.memo_steps[-1].endswith(f"= {expected}"), seed
        last = _FRAC.findall(c.memo_steps[-1])[-1]
        assert Fraction(int(last[0]), int(last[1])) == total, seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 specimen P4 Q7: 1/3, 3/5, 3/4 over 60 days → 20 days,
    # tree 2/3, 2/5, 3/4, 1/4, total 7/10
    p = {
        "n": 60,
        "p": sympy.Rational(1, 3),
        "q1": sympy.Rational(3, 5),
        "q2": sympy.Rational(3, 4),
        "context": 0,
    }
    card = _card({**p, **_results(p)})
    assert _solve(card) == (20, Fraction(7, 10))
    want = {"2/3", "2/5", "3/4", "1/4"}
    assert want <= set(_labels(card.subparts[1].memo_svg))


def _results(p):
    """What the model's moves yield for hand-built givens."""
    blank = ProblemModel(
        "fraction_tree_complete",
        {k: p[k] for k in ("n", "p", "q1", "q2")},
        _asks(defaultdict(lambda: None)),
    )
    return replay(blank, OPS)


def test_the_card_tree_shows_two_branches_and_the_memo_tree_all_six():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(fraction_tree_complete.id, seed=seed).params
        card = _card(p)
        _, fp, fq1, fq2 = _read(card)
        a, a_not, b, b_not = CONTEXTS[p["context"]]["labels"]
        names = {a, a_not, b, b_not}
        given = [t for t in _labels(card.graph_svg) if t not in names]
        assert sorted(given) == sorted(
            [f"{fp.numerator}/{fp.denominator}", f"{fq1.numerator}/{fq1.denominator}"]
            + ["______"] * 4
        ), seed
        full = [t for t in _labels(card.subparts[1].memo_svg) if t not in names]
        want = [fp, 1 - fp, fq1, 1 - fq1, fq2, 1 - fq2]
        assert sorted(Fraction(t) for t in full) == sorted(want), seed


def test_every_context_and_independent_stages_occur():
    eng = _eng()
    contexts, equal = set(), False
    for seed in range(400):
        p = eng.instantiate(fraction_tree_complete.id, seed=seed).params
        contexts.add(p["context"])
        equal |= p["q1"] == p["q2"]
    assert contexts == set(range(len(CONTEXTS)))
    assert equal


def test_the_model_replays_to_the_graded_values():
    eng = _eng()
    for seed in range(50):
        p = eng.instantiate(fraction_tree_complete.id, seed=seed).params
        m = model(p)
        assert [(a.key, list(a.answers)) for a in m.asks] == [
            ("expected", ["expected"]),
            ("tree", []),
            ("total", ["answer"]),
        ]
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def _rate(inst, *answers):
    steps = [SubmittedStep(str(a)) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(fraction_tree_complete.id, seed=4)
    p = inst.params
    assert _rate(inst, p["expected"], p["answer"]).marks_awarded == 4
    # a correct total earns all three of its marks (Cambridge: full marks)
    assert _rate(inst, -1, p["answer"]).marks_awarded == 3
    assert _rate(inst, p["expected"], -1).marks_awarded == 1


def test_the_parts_split_their_marks_as_the_source_does():
    p = _eng().instantiate(fraction_tree_complete.id, seed=1).params
    a, b, c = _card(p).subparts
    assert [(s.marks, s.auto_marks) for s in (a, b, c)] == [(1, 1), (2, 0), (3, 3)]


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(fraction_tree_complete.id, seed=seed)
        assert fraction_tree_complete_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"p": sympy.Integer(1)}, "p = 1"),
        ({"q2": sympy.Rational(1, 11)}, "q2 = 1/11"),
        ({"n": 9}, "not a whole 10..120"),
        ({"n": 121}, "not a whole 10..120"),
        ({"p": sympy.Rational(1, 7), "n": 20}, "not a whole count"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(fraction_tree_complete.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in fraction_tree_complete_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[fraction_tree_complete.id].template is template_fraction_tree_complete
    )
