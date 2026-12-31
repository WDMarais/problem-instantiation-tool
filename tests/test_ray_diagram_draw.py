"""
``ray_diagram_draw`` (0625 2026 May/June P42 6(b)): find an image with two rays
through a converging lens.

The generator's image is never trusted: the object, the lens and both focal points
are read off the printed grid, two rays are followed as straight lines, and where
they cross is compared with the memo's words. Every tick pattern is marked by the
engine. The F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import itertools
import re
from fractions import Fraction

import pytest

from content.problems.ray_diagram_draw import DRAWS, points_for, ray_diagram_draw
from content.scope.ray_diagram_draw import ray_diagram_draw_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.items import Drawn

_SEEDS = range(60)
P = ray_diagram_draw


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _lines(svg, part):
    tags = re.findall(rf'<line data-part="{part}"[^>]*>', svg)
    return [
        [float(re.search(rf' {k}="([^"]*)"', t)[1]) for k in ("x1", "y1", "x2", "y2")]
        for t in tags
    ]


def _image_off_the_card(svg):
    """Where the rays cross, in squares from the lens and below the axis, from the
    printed figure alone."""
    grid = re.search(r'data-part="grid" d="([^"]*)"', svg)[1]
    xs = [float(x) for x in re.findall(r"M([\d.]+) 0V", grid)]
    square = xs[1] - xs[0]
    ((lens, *_),) = _lines(svg, "lens-centre")
    ((x, axis, _, top),) = _lines(svg, "object")
    left, right = sorted(ln[0] for ln in _lines(svg, "focus"))
    u, height = round((lens - x) / square), round((axis - top) / square)
    f = round((right - lens) / square)
    assert f == round((lens - left) / square) and u > f
    # after the lens: through (0, height) and (f, 0); and through the centre
    slope_parallel, slope_centre = Fraction(-height, f), Fraction(-height, u)
    across = height / (slope_centre - slope_parallel)
    return across, -slope_centre * across


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_memo_puts_the_image_where_the_printed_rays_cross(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    assert isinstance(card.response, Drawn)
    assert "ray-" not in card.graph_svg and "ray-" in card.memo_svg
    across, down = _image_off_the_card(card.graph_svg)
    memo = " ".join(str(line) for line in card.worked_steps)
    said = re.findall(r"(about )?(\d+) squares", memo)
    assert len(said) == 2
    for (about, n), want in zip(said, (across, down)):
        assert abs(int(n) - want) <= Fraction(1, 2)
        assert bool(about) == (want.denominator != 1)
    assert down >= 3


def test_the_memo_says_a_wrong_extra_ray_costs_a_mark_and_earns_none_itself():
    *_, note = _card(_eng().instantiate(P.id, seed=1).params).worked_steps
    assert "extra ray" in str(note) and "take off one" in str(note)
    assert note.engine == 0 and "ex-pt" not in str(note)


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
