"""
``evaporation_rate_explain`` (0625 2026 May/June P42 5(b)): state two changes that
would make something wet dry faster.

The generator's points are never trusted: what is drying is read again off the
printed question, and each memo point is checked to name its factor in the
direction that speeds evaporation, with the surface-area point fitted to what is
drying. Every tick pattern is marked by the engine: any two points earn the two
marks, and more earn no more. The F1 predicate is exercised both ways. Numbers
only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.evaporation_rate_explain import evaporation_rate_explain
from content.scope.evaporation_rate_explain import evaporation_rate_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = evaporation_rate_explain

# what is drying → a word its surface-area point must use, written out here
# rather than read from the generator
_SPREAD_WORD = {
    "a shirt": "shirt",
    "a puddle": "thinner",
    "a mopped floor": "thinly",
    "a wet towel": "towel",
}


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> str:
    """What is drying, read off the question."""
    m = re.match(r"(.+?) (?:hanging|on|in) .+ is drying", card.instruction)
    assert m, card.instruction
    return m[1][0].lower() + m[1][1:]


def _lines(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_each_point_speeds_drying_for_the_printed_setting(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    thing = _printed(card)
    head, warmer, surface, air, dry = _lines(card)
    assert head == "Any two of:"
    # evaporation is faster when the particles have more energy, more of them sit
    # at the surface, and escaped ones are carried off rather than returning
    assert "higher temperature" in warmer
    assert "larger surface area" in surface and _SPREAD_WORD[thing] in surface
    assert "more air moving" in air.lower()
    assert "drier" in dry.lower() and "lower humidity" in dry


@pytest.mark.parametrize("seed", range(5))
def test_any_two_points_earn_the_two_marks(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(5):
        for ticks in itertools.combinations(range(4), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            assert inst.verifier.rate(attempt).marks_awarded == min(n, 2)


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert evaporation_rate_explain_in_scope(inst) == []


def _broken(seed, change):
    params = _eng().instantiate(P.id, seed=seed).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _swap_setting(p):
    p.update(setting="towel" if p["setting"] != "towel" else "puddle")


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(setting="kettle"),
        _swap_setting,  # the surface-area point no longer fits what is drying
        lambda p: p["points"][0].update(cap=3),
        lambda p: p["points"][0].update(points=p["points"][0]["points"][:3]),
        lambda p: p["points"][0]["points"].__setitem__(0, "A lower temperature."),
        lambda p: p.update(
            points=[{"points": [q], "cap": 1} for q in p["points"][0]["points"][:2]]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert evaporation_rate_explain_in_scope(_broken(1, change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["points"][0].update(cap=5),  # a cap past the four points
        lambda p: p["points"][0].update(points=p["points"][0]["points"][:1], cap=1),
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(1, change)
