"""
``impulse_define_explain`` (0625 2026 May/June P42 4(a)): define impulse in
words.

The memo is checked to give impulse both ways the physics has it, force × time
and the change of momentum, in words. Every tick pattern is marked by the
engine: either point earns the one mark, both earn no more. The F1 predicate is
exercised both ways. Numbers only: the words are ours.
"""

import pytest

from content.problems.impulse_define_explain import impulse_define_explain
from content.scope.impulse_define_explain import impulse_define_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.items import Explain

P = impulse_define_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def test_the_memo_gives_impulse_both_ways_in_words():
    card = _card(_eng().instantiate(P.id, seed=1).params)
    assert card.instruction == "Define impulse, in words."
    assert isinstance(card.response, Explain)
    head, ft, dp = (str(line).lower() for line in card.worked_steps)
    assert "any one of" in head
    # impulse = F Δt = Δ(mv)
    assert "force multiplied by the time" in ft and "acts" in ft
    assert "change of momentum" in dp


@pytest.mark.parametrize(("ticks", "marks"), [([], 0), ([0], 1), ([1], 1), ([0, 1], 1)])
def test_either_point_earns_the_mark(ticks, marks):
    inst = _eng().instantiate(P.id, seed=1)
    attempt = SolutionAttempt(steps=[SubmittedStep(value=ticks)])
    assert inst.verifier.rate(attempt).marks_awarded == marks


@pytest.mark.parametrize("seed", range(20))
def test_every_seed_is_the_one_item_and_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert inst.params == _eng().instantiate(P.id, seed=0).params
    assert impulse_define_explain_in_scope(inst) == []


def _broken(points):
    return _eng().instantiate(P.id, params={"points": points})


@pytest.mark.parametrize(
    "points",
    [
        [{"points": ["Force × time.", "Δp."], "cap": 1}],
        [{"points": ["The force on it.", "The change of momentum."], "cap": 1}],
        [{"points": ["The force multiplied by the time it acts."], "cap": 1}],
        [
            {"points": ["The force multiplied by the time it acts."], "cap": 1},
            {"points": ["The change of momentum."], "cap": 1},
        ],
        [
            {
                "points": [
                    "The force multiplied by the time for which it acts.",
                    {"text": "The change of momentum.", "needs": 0},
                ],
                "cap": 1,
            }
        ],
    ],
)
def test_ill_posed_draws_are_out_of_scope(points):
    assert impulse_define_explain_in_scope(_broken(points)) != []


def test_a_cap_past_the_points_is_refused_by_the_engine():
    with pytest.raises(PointsSpecError):
        _broken([{"points": ["a", "b"], "cap": 3}])
