"""
``fission_explain`` (0625 2026 May/June P42 10(a)(i)): describe what happens when
heavy nuclei undergo fission in a power station.

The generator's points are never trusted: the fuel is read again off the printed
question, and the memo is checked to give the three stages of fission in order,
the capture naming that fuel. Every tick pattern is marked by the engine: a mark
a point, three in all. The F1 predicate is exercised both ways. Numbers only:
the words are ours.
"""

import itertools
import re

import pytest

from content.problems.fission_explain import fission_explain
from content.scope.fission_explain import fission_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(40)
P = fission_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> str:
    """The fuel, read off the question."""
    m = re.search(r"nuclei of (\w+-\d+) ", card.instruction)
    assert m, card.instruction
    return m[1]


def _lines(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_memo_gives_the_three_stages_for_the_printed_fuel(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    fuel = _printed(card)
    capture, split, energy = _lines(card)
    # n + heavy nucleus → unstable nucleus → two smaller nuclei + neutrons + energy
    assert "neutron" in capture and "absorbed" in capture and fuel in capture
    assert "splits" in split and "two smaller nuclei" in split
    assert "energy is released" in energy and "less mass" in energy


def test_both_fuels_are_drawn():
    fuels = {_eng().instantiate(P.id, seed=s).params["fuel"] for s in _SEEDS}
    assert fuels == {"uranium", "plutonium"}


@pytest.mark.parametrize("seed", range(2))
def test_each_point_earns_its_mark(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(4):
        for ticks in itertools.combinations(range(3), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            assert inst.verifier.rate(attempt).marks_awarded == n


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert fission_explain_in_scope(inst) == []


def _broken(seed, change):
    params = _eng().instantiate(P.id, seed=seed).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _swap_fuel(p):
    # the capture point still names the other fuel
    p.update(fuel="plutonium" if p["fuel"] == "uranium" else "uranium")


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(fuel="thorium"),
        _swap_fuel,
        lambda p: p["points"][0]["points"].__setitem__(
            1, "Two small nuclei join to make a larger one."
        ),
        lambda p: p["points"][0]["points"].reverse(),
        lambda p: p.update(
            points=[{"points": [q], "cap": 1} for q in p["points"][0]["points"]]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert fission_explain_in_scope(_broken(0, change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["points"][0].update(cap=4),  # a cap past the three points
        lambda p: p["points"][0].update(cap=2),  # caps short of the 3 marks
        lambda p: p["points"][0].update(points=p["points"][0]["points"][:2]),
        lambda p: p["points"][0].update(points=[]),
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(0, change)
