"""
``evaporation_cooling_explain`` (0625 2026 May/June P42 5(a)): explain cooling by
evaporation in terms of particles.

The generator's points are never trusted: the liquid and the thing that cools are
read again off the printed question, and each memo point is checked to say its
step of the physics about them. Every tick pattern is marked by the engine, a mark
per point made. The F1 predicate is exercised both ways. Numbers only: the words
are ours.
"""

import itertools
import re

import pytest

from content.problems.evaporation_cooling_explain import evaporation_cooling_explain
from content.scope.evaporation_cooling_explain import (
    evaporation_cooling_explain_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = evaporation_cooling_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> tuple[str, str]:
    """The liquid and the thing that cools, read off the question."""
    m = re.match(
        r"Some (.+?) (?:on|in) .+ evaporates, and (the \w+) cools", card.instruction
    )
    assert m, card.instruction
    return m[1], m[2]


def _points(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_each_point_is_its_step_of_the_physics_for_the_printed_setting(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    liquid, thing = _printed(card)
    escape, left, flow = _points(card)
    # the faster particles leave, so the mean kinetic energy of the rest falls
    assert "more energetic" in escape and "escape" in escape and liquid in escape
    assert "average kinetic energy" in left and "lower" in left and liquid in left
    # heat flows from hot to cold: from the thing, now warmer, into the liquid
    assert flow.index(thing) < flow.index(liquid) and "warmer" in flow


@pytest.mark.parametrize("seed", range(5))
def test_a_mark_per_point_made(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(4):
        for ticks in itertools.combinations(range(3), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            assert inst.verifier.rate(attempt).marks_awarded == n


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert evaporation_cooling_explain_in_scope(inst) == []


def _broken(seed, change):
    params = _eng().instantiate(P.id, seed=seed).params
    params = {**params, "points": [dict(g) for g in params["points"]]}
    change(params)
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(setting="kettle"),
        lambda p: p.update(points=p["points"][:2] + [p["points"][0]]),
        lambda p: p.update(points=[p["points"][1], p["points"][0], p["points"][2]]),
        lambda p: p.update(
            points=[{"points": [g["points"][0] for g in p["points"]], "cap": 3}]
        ),
        lambda p: p["points"][2].update(points=["Heat leaves."]),
        lambda p: p.update(setting="spirit" if p["setting"] != "spirit" else "sweat"),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert evaporation_cooling_explain_in_scope(_broken(1, change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(points=p["points"][:2]),  # can't reach 3 marks
        lambda p: p["points"][0].update(cap=2),  # a cap past its one point
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(1, change)
