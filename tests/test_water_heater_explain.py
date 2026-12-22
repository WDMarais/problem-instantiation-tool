"""
``water_heater_explain`` (0625 2026 May/June P42 3(b)): a water heater at the same
power now gives hotter (or cooler) water; suggest one reason.

The generator's points are never trusted: which way the water changed is read
again off the printed question, and each memo point is checked to change its
cause the way that makes the water come out as printed (ΔE = mcΔθ at the same
power). Either point earns the one mark, both earn no more, as the engine marks
it. The F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.water_heater_explain import water_heater_explain
from content.scope.water_heater_explain import water_heater_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = water_heater_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> str:
    """Which way the water changed, read off the question."""
    m = re.search(r"the water leaves .+? (hotter|cooler) than before", card.instruction)
    assert m, card.instruction
    return m[1]


def _lines(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_each_reason_makes_the_water_come_out_as_printed(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    out = _printed(card)
    assert "fixed power" in card.instruction
    head, inlet, flow = _lines(card)
    assert head == "Any one of:"
    # same energy each second, E = m c Δθ: a warmer start, or less mass sharing
    # the energy (a bigger rise), leaves the water hotter; the reverse, cooler
    if out == "hotter":
        assert "warmer" in inlet and "colder" not in inlet
        assert "lower flow rate" in flow and "less water" in flow
        assert "bigger rise" in flow
    else:
        assert "colder" in inlet and "warmer" not in inlet
        assert "higher flow rate" in flow and "more water" in flow
        assert "smaller rise" in flow


def test_both_heaters_and_both_directions_are_drawn():
    seen = {
        (p["heater"], p["direction"])
        for p in (_eng().instantiate(P.id, seed=s).params for s in _SEEDS)
    }
    assert len(seen) == 4


@pytest.mark.parametrize("seed", range(4))
def test_either_reason_earns_the_mark(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(3):
        for ticks in itertools.combinations(range(2), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            assert inst.verifier.rate(attempt).marks_awarded == min(n, 1)


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert water_heater_explain_in_scope(inst) == []


def _broken(seed, change):
    params = _eng().instantiate(P.id, seed=seed).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _flip_direction(p):
    # the points still run the old way
    p.update(direction="cooler" if p["direction"] == "hotter" else "hotter")


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(heater="kettle"),
        lambda p: p.update(direction="warmer"),
        _flip_direction,
        lambda p: p["points"][0].update(cap=2),
        lambda p: p["points"][0].update(points=p["points"][0]["points"][:1]),
        lambda p: p.update(
            points=[{"points": [q], "cap": 1} for q in p["points"][0]["points"]]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert water_heater_explain_in_scope(_broken(1, change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["points"][0].update(cap=3),  # a cap past the two points
        lambda p: p["points"][0].update(points=[]),
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(1, change)
