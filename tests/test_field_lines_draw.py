"""
``field_lines_draw`` (0625 2026 May/June P42 8(a)(ii)): draw the electric field
between two charged plates.

The generator's direction is never trusted: the signs are read off the printed
plates, and the memo's arrow must point from the + signs to the − signs. Every tick
pattern is marked by the engine. The F1 predicate is exercised both ways. Numbers
only: the words are ours.
"""

import re

import pytest

from content.problems.field_lines_draw import (
    DIRECTIONS,
    field_lines_draw,
    points_for,
)
from content.scope.field_lines_draw import field_lines_draw_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.items import Drawn

_SEEDS = range(40)
P = field_lines_draw


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _middle(svg, sign):
    at = re.findall(
        rf'<text [^>]*? x="([^"]*)" y="([^"]*)"[^>]*>{re.escape(sign)}</text>', svg
    )
    assert len(at) == 5
    return [sum(float(p[i]) for p in at) / 5 for i in (0, 1)]


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_memo_points_from_the_printed_plus_to_the_printed_minus(seed):
    card = _card(_eng().instantiate(P.id, seed=seed).params)
    assert isinstance(card.response, Drawn)
    assert "field-line" not in card.graph_svg
    (px, py), (mx, my) = (_middle(card.graph_svg, s) for s in "+−")
    if abs(mx - px) > abs(my - py):
        way = "to the right" if mx > px else "to the left"
    else:
        way = "down" if my > py else "up"
    pattern, arrow = (str(line) for line in card.worked_steps)
    assert f"negative plate ({way})" in arrow
    asked = re.search(r"Draw (\w+) lines", card.instruction)[1]
    assert pattern.lower().count(f"{asked} straight lines") == 1
    assert {"three": 3, "four": 4, "five": 5}[asked] == card.memo_svg.count(
        'data-part="field-line"'
    )


def test_every_way_round_is_drawn():
    drawn = {_eng().instantiate(P.id, seed=s).params["positive"] for s in _SEEDS}
    assert drawn == set(DIRECTIONS)


@pytest.mark.parametrize(("ticks", "marks"), [([], 0), ([0], 1), ([1], 1), ([0, 1], 2)])
def test_the_pattern_and_the_direction_earn_a_mark_each(ticks, marks):
    inst = _eng().instantiate(P.id, seed=1)
    attempt = SolutionAttempt(steps=[SubmittedStep(value=ticks)])
    assert inst.verifier.rate(attempt).marks_awarded == marks


def _made(positive, points):
    params = {"positive": positive, "points": points}
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize("positive", sorted(DIRECTIONS))
def test_every_draw_is_in_scope_and_no_other_way_round_is(positive):
    assert field_lines_draw_in_scope(_made(positive, points_for(positive))) == []
    for other in set(DIRECTIONS) - {positive}:
        assert field_lines_draw_in_scope(_made(positive, points_for(other))) != []


@pytest.mark.parametrize(
    ("positive", "points"),
    [
        ("middle", points_for("top")),
        ("top", points_for("top")[::-1]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(positive, points):
    assert field_lines_draw_in_scope(_made(positive, points)) != []


def test_a_missing_point_is_refused_by_the_engine():
    with pytest.raises(PointsSpecError):
        _made("top", points_for("top")[:1])
