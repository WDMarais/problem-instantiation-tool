"""
``nuclear_compare_explain`` (0625 2026 May/June P42 10(a)(iii)): one advantage and
one disadvantage of nuclear power compared with another resource.

The generator's points are never trusted: the rival is read again off the
printed question, and the memo is checked to give the advantages, then the
disadvantages, each as an "any one of" group, the reliability point fitted to
what the rival needs. Every tick pattern is marked by the engine: a mark for any
advantage, a mark for any disadvantage. The F1 predicate is exercised both ways.
Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.nuclear_compare_explain import nuclear_compare_explain
from content.scope.nuclear_compare_explain import nuclear_compare_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(40)
P = nuclear_compare_explain

# the rival → what it needs to generate, written out here rather than read from
# the generator
_NEEDS = {"solar cells": "sunlight", "wind turbines": "wind"}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> str:
    """The rival, read off the question."""
    m = re.search(r"compared with (.+?)\.$", card.instruction)
    assert m, card.instruction
    return m[1]


def _lines(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_memo_gives_advantages_then_disadvantages_for_the_printed_rival(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    rival = _printed(card)
    head1, reliable, scale, head2, waste, leak, fuel = _lines(card)
    assert head1 == head2 == "Any one of:"
    # nuclear runs whatever the weather, on a small site; against it, the waste,
    # the risk of a leak, and a fuel that is used up
    assert reliable.startswith("Advantage:") and "day and night" in reliable
    assert f"{rival} need {_NEEDS[rival]}" in reliable
    assert scale.startswith("Advantage:") and "small area" in scale
    assert waste.startswith("Disadvantage:") and "radioactive waste" in waste
    assert leak.startswith("Disadvantage:") and "accident" in leak
    assert fuel.startswith("Disadvantage:") and "not renewable" in fuel


def test_both_rivals_are_drawn():
    rivals = {_eng().instantiate(P.id, seed=s).params["rival"] for s in _SEEDS}
    assert rivals == {"solar", "wind"}


@pytest.mark.parametrize("seed", range(2))
def test_a_mark_for_any_advantage_and_any_disadvantage(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(6):
        for ticks in itertools.combinations(range(5), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            want = any(t < 2 for t in ticks) + any(t >= 2 for t in ticks)
            assert inst.verifier.rate(attempt).marks_awarded == want


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert nuclear_compare_explain_in_scope(inst) == []


def _broken(seed, change):
    params = _eng().instantiate(P.id, seed=seed).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _swap_rival(p):
    # the reliability point still names the other rival
    p.update(rival="wind" if p["rival"] == "solar" else "solar")


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(rival="coal"),
        _swap_rival,
        lambda p: p["points"].reverse(),
        lambda p: p["points"][1]["points"].__setitem__(
            0, "Disadvantage: it gives out carbon dioxide."
        ),
        lambda p: p["points"][0]["points"].__setitem__(
            1, "It gives a large output of power from a small area of land."
        ),
        lambda p: p.update(
            points=[
                {
                    "points": p["points"][0]["points"] + p["points"][1]["points"],
                    "cap": 2,
                }
            ]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert nuclear_compare_explain_in_scope(_broken(0, change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["points"][0].update(cap=3),  # a cap past the two advantages
        lambda p: p["points"][1].update(points=[]),
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(0, change)
