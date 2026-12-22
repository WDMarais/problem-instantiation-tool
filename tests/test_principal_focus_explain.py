"""
``principal_focus_explain`` (0625 2026 May/June P42 6(a)): define the principal
focus of a converging lens.

The memo is checked to define the focus as the physics has it: rays parallel to
the principal axis converge to a point after the lens. Every tick pattern is
marked by the engine: the meeting point alone earns one mark, which rays earns
nothing without it, and both earn two. The F1 predicate is exercised both ways.
Numbers only: the words are ours.
"""

import pytest

from content.problems.principal_focus_explain import principal_focus_explain
from content.scope.principal_focus_explain import principal_focus_explain_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.items import Explain

P = principal_focus_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def test_the_memo_defines_the_focus_of_the_printed_lens():
    card = _card(_eng().instantiate(P.id, seed=1).params)
    assert card.instruction == "Define the principal focus of a converging lens."
    assert isinstance(card.response, Explain)
    meet, which = (str(line).lower() for line in card.worked_steps)
    # a converging lens brings a parallel beam to a real point on the axis
    assert "converge" in meet and "single point" in meet and "after" in meet
    assert "parallel to the principal axis" in which and "before" in which
    assert "counts only with the point above" in which


@pytest.mark.parametrize(
    ("ticks", "marks"),
    [([], 0), ([0], 1), ([1], 0), ([0, 1], 2), ([1, 0], 2)],
)
def test_which_rays_counts_only_once_they_meet(ticks, marks):
    inst = _eng().instantiate(P.id, seed=1)
    attempt = SolutionAttempt(steps=[SubmittedStep(value=ticks)])
    assert inst.verifier.rate(attempt).marks_awarded == marks


@pytest.mark.parametrize("seed", range(20))
def test_every_seed_is_the_one_item_and_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert inst.params == _eng().instantiate(P.id, seed=0).params
    assert principal_focus_explain_in_scope(inst) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {
        **params,
        "points": [{**g, "points": list(g["points"])} for g in params["points"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _text_of(p, n):
    q = p["points"][n]["points"][0]
    return q if isinstance(q, str) else q["text"]


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(lens="diverging"),
        # which rays, standing on its own
        lambda p: p["points"][1].update(points=[_text_of(p, 1)]),
        lambda p: p["points"][0].update(points=["The rays spread out."]),
        lambda p: p["points"][1].update(
            points=[{"text": "The rays pass through the centre.", "needs": 0}]
        ),
        # the two points' words swapped, the needs kept in place
        lambda p: p.update(
            points=[
                {"points": [_text_of(p, 1)], "cap": 1},
                {"points": [{"text": _text_of(p, 0), "needs": 0}], "cap": 1},
            ]
        ),
        lambda p: p.update(
            points=[{"points": [_text_of(p, 0), _text_of(p, 1)], "cap": 2}]
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert principal_focus_explain_in_scope(_broken(change)) != []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(points=p["points"][:1]),  # can't reach 2 marks
        lambda p: p["points"][0].update(points=[{"text": "x", "needs": 0}]),
        lambda p: p.update(points=[p["points"][1], p["points"][0]]),  # needs itself
    ],
)
def test_malformed_points_are_refused_by_the_engine(change):
    with pytest.raises(PointsSpecError):
        _broken(change)
