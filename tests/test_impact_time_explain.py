"""
``impact_time_explain`` (0625 2026 May/June P42 4(b)(ii)): explain, in terms of
force, momentum and time, how a longer stop lowers the force.

The generator's points are never trusted: what cushions the stop is read again
off the printed question, and each memo point is checked to say its step of the
physics (F = Δp / Δt with Δp fixed) about it. Every tick pattern is marked by the
engine: a mark per point, except that "so the force is smaller" earns nothing
without "the change of momentum is the same". The F1 predicate is exercised both
ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.impact_time_explain import impact_time_explain
from content.scope.impact_time_explain import impact_time_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = impact_time_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _printed(card) -> tuple[str, str]:
    """What cushions the stop, and where the force lands, read off the question."""
    m = re.search(r"how (.+) reduces the force (on .+)\.$", card.instruction)
    assert m, card.instruction
    return m[1], m[2]


def _lines(card) -> list[str]:
    return [re.sub(r"<[^>]+>", "", str(line)) for line in card.worked_steps]


@pytest.mark.parametrize("seed", _SEEDS)
def test_each_point_is_its_step_of_the_physics_for_the_printed_setting(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    cushion, on = _printed(card)
    longer, same, smaller = _lines(card)
    # F = Δp / Δt: Δp is fixed by the speed and the stop, so a longer Δt gives a
    # smaller F
    assert longer.lower().startswith(cushion) and "longer" in longer
    assert "change of momentum" in same and "same" in same
    assert "divided by the time" in smaller and f"force {on} is smaller" in smaller
    assert smaller.endswith("(counts only with the point above)")


@pytest.mark.parametrize("seed", range(3))
def test_the_force_point_counts_only_with_the_momentum_point(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    for n in range(4):
        for ticks in itertools.combinations(range(3), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            expected = len(ticks) - (2 in ticks and 1 not in ticks)
            assert inst.verifier.rate(attempt).marks_awarded == expected


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert impact_time_explain_in_scope(inst) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _other_setting(p):
    p.update(setting="mat" if p["setting"] != "mat" else "knees")


def _text_of(p, n):
    q = p["points"][n]["points"][0]
    return q if isinstance(q, str) else q["text"]


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(setting="trampoline"),
        _other_setting,  # the points name another setting's body
        lambda p: p["points"][2].update(points=[_text_of(p, 2)]),  # needs dropped
        lambda p: p["points"][1].update(points=["The change of momentum is larger."]),
        lambda p: p["points"][2].update(
            points=[{"text": "So the force is larger.", "needs": 1}]
        ),
        lambda p: p["points"][0].update(cap=1, points=["It stops sooner."]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert impact_time_explain_in_scope(_broken(change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(points=p["points"][:2]),  # can't reach 3 marks
        lambda p: p["points"][2].update(
            points=[{"text": _text_of(p, 2), "needs": 2}]
        ),  # needs itself
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(change)
