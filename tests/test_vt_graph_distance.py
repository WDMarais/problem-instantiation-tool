"""
``vt_graph_distance`` (Cambridge 0625 2026 May/June P42 1(a)(ii)). Numbers only.

The generator's answers are never trusted: t and v are read off the card, and
the distance found by summing the speed over thin slices of the straight line,
not by ½tv. The memo's rounded answer is checked, every mark round-tripped
through the verifier, and the F1 predicate exercised both ways.
"""

from fractions import Fraction

import pytest

from content.problems.vt_graph_distance import answers, vt_graph_distance
from content.scope.vt_graph_distance import vt_graph_distance_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from tests.physics_card import last_number, numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_vt_graph_distance

_SEEDS = range(300)


def _eng():
    return Engine(registry=InMemoryRegistry({vt_graph_distance.id: vt_graph_distance}))


def _card(seed):
    inst = _eng().instantiate(vt_graph_distance.id, seed=seed)
    return inst, template_vt_graph_distance(inst.params, conv=CAMBRIDGE)


def _printed(card):
    v, t, _zero, t_again = numbers(card.instruction)
    assert t == t_again
    return t, v


def _solve(t, v, slices=1000):
    """The distance as a sum of speed × time over slices (midpoints: exact for
    a straight line)."""
    dt = Fraction(t, slices)
    return sum(v * (i + Fraction(1, 2)) / slices * dt for i in range(slices))


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["distance"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert last_number(card.worked_steps[-1]) == sf(_solve(*_printed(card)), 2)


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 1(a)(ii): 18 s, 14 m/s → 126 m, marked 130
    assert answers(18, 14)["distance"] == 126
    assert sf(126, 2) == 130


@pytest.mark.parametrize(
    ("typed", "marks"), [("130", 2), ("126", 2), ("126.0", 2), ("120", 0), ("252", 0)]
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    chain = build_verifier_chain(
        vt_graph_distance.verifier_spec, {"t": 18, "v": 14} | answers(18, 14)
    )
    rating = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 2
    assert sum(x.hand for x in lines) == 0


def test_the_graph_numbers_t_and_v():
    _, card = _card(1)
    t, v = _printed(card)
    assert f">{t}<" in card.graph_svg and f">{v}<" in card.graph_svg


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        assert (
            vt_graph_distance_in_scope(eng.instantiate(vt_graph_distance.id, seed=seed))
            == []
        )


@pytest.mark.parametrize(
    "change", [{"t": 4}, {"t": 31}, {"v": 4}, {"v": 31}, {"t": 12.5}]
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    inst = _eng().instantiate(vt_graph_distance.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert vt_graph_distance_in_scope(bad)


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[vt_graph_distance.id].template is template_vt_graph_distance
