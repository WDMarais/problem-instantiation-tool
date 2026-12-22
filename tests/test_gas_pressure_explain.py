"""
``gas_pressure_explain`` (0625 2026 May/June P42 2(b)(i)): explain, in terms of
particles, how a sealed gas exerts a pressure.

The generator's points are never trusted: the gas is read again off the printed
question, and the memo is checked to say the kinetic picture of pressure (fast
particles hit the walls; each hit pushes on the wall as the particle's momentum
changes; pressure is that force per unit area). Every tick pattern is marked by
the engine: any two of the first three points for two marks, the force at the
walls for the third. The F1 predicate is exercised both ways. Numbers only: the
words are ours.
"""

import itertools
import re

import pytest

from content.problems.gas_pressure_explain import gas_pressure_explain
from content.scope.gas_pressure_explain import gas_pressure_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = gas_pressure_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed_gas(card) -> str:
    m = re.match(r".+ is filled with (.+) and sealed\. ", card.instruction)
    assert m, card.instruction
    return m[1]


def _lines(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_memo_is_the_kinetic_picture_of_pressure(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    gas = _printed_gas(card)
    head, moving, hit, per_area, force = _lines(card)
    assert head == "Any two of:"
    assert f"The {gas} particles move fast" in moving and "random" in moving
    assert "collide with" in hit
    assert per_area == "Pressure is force per unit area."
    # Newton's second law at the wall: the change of momentum is the force
    assert "exerts a force on" in force and "momentum changes" in force


@pytest.mark.parametrize("seed", range(3))
def test_any_two_then_the_force_at_the_walls(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(5):
        for ticks in itertools.combinations(range(4), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            want = min(2, sum(t < 3 for t in ticks)) + (3 in ticks)
            assert inst.verifier.rate(attempt).marks_awarded == want


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert gas_pressure_explain_in_scope(inst) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _other_setting(p):
    p.update(setting="cylinder" if p["setting"] != "cylinder" else "balloon")


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(setting="kettle"),
        _other_setting,  # the points name another setting's gas and walls
        lambda p: p["points"][0].update(cap=3),
        lambda p: p["points"][0]["points"].__setitem__(2, "Pressure is force."),
        lambda p: p["points"][1].update(points=["The particles stop."]),
        lambda p: p.update(points=[p["points"][1], p["points"][0]]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert gas_pressure_explain_in_scope(_broken(change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(points=p["points"][:1]),  # can't reach 3 marks
        lambda p: p["points"][1].update(cap=2),  # a cap past its one point
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(change)
