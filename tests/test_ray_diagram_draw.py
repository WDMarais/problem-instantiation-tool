"""
``ray_diagram_draw`` (0625 2026 May/June P42 6(b)): find an image with two rays
through a converging lens.

Every tick pattern is marked by the
engine. The F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import itertools

import pytest

from content.problems.ray_diagram_draw import DRAWS, points_for, ray_diagram_draw
from content.scope.ray_diagram_draw import ray_diagram_draw_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

P = ray_diagram_draw


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


@pytest.mark.parametrize("ticks", itertools.product([0, 1], repeat=4))
def test_two_rays_count_and_the_image_is_its_own_mark(ticks):
    inst = _eng().instantiate(P.id, seed=1)
    picked = [i for i, t in enumerate(ticks) if t]
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picked)])
    want = min(2, sum(ticks[:3])) + ticks[3]
    assert inst.verifier.rate(attempt).marks_awarded == want


def test_every_draw_there_is_is_in_scope():
    for u, f, height in DRAWS:
        params = {"u": u, "f": f, "height": height, "points": points_for(u, f, height)}
        inst = _eng().instantiate(P.id, params=params)
        assert ray_diagram_draw_in_scope(inst) == [], params


def test_an_object_at_2f_is_drawn_with_an_image_its_own_size():
    at_2f = [d for d in DRAWS if d[0] == 2 * d[1]]
    assert at_2f
    for u, f, height in at_2f:
        assert f"{u} squares from the lens and {height} squares" in str(
            points_for(u, f, height)
        )


def _broken(**change):
    base = {"u": 20, "f": 11, "height": 8, "points": points_for(20, 11, 8)}
    return _eng().instantiate(P.id, params={**base, **change})


@pytest.mark.parametrize(
    "change",
    [
        {"u": 11},  # at F: no image
        {"u": 9},  # nearer than F: a virtual image
        {"u": 13},  # the image is off the grid
        {"u": 40},  # the object is
        {"height": 18},  # a ray passes the lens by
        {"u": 30, "height": 4, "points": points_for(20, 11, 8)},  # too small
        {"u": 21},  # the memo's image is another object's
        {"height": 0},
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert ray_diagram_draw_in_scope(_broken()) == []
    assert ray_diagram_draw_in_scope(_broken(**change)) != []


def test_a_missing_point_is_refused_by_the_engine():
    with pytest.raises(PointsSpecError):
        _broken(points=points_for(20, 11, 8)[:1])
