"""
A memo substitutes numbers the way a teacher writes them on the board: a subtracted
number is bracketed only when it is negative (4 − 3, 4 − (−3), never 4 − (3)), a
negative term after a plus reads as a minus (+ 7(…), − 7(…), never + −7(…)), and a
value already in simplest form isn't repeated (√10, not √10 = √10).
"""

from __future__ import annotations

import random
import re

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY, _generate_cards

_ENGINE = Engine(registry=InMemoryRegistry(REGISTRY))

_CARDS = ("circle_tangent", "analytic_geometry_triangle")


def _steps(pid: str) -> list[str]:
    steps = []
    for seed in range(40):
        (card,) = _generate_cards(_ENGINE, PROBLEMS[pid], random.Random(seed), 1, 1)
        steps.extend(card.worked_steps)
    return steps


@pytest.mark.parametrize("pid", _CARDS)
def test_a_subtracted_number_is_bracketed_only_when_negative(pid):
    steps = _steps(pid)
    assert not [s for s in steps if re.search(r"-\s*\((?:\d+)\)", s)]
    assert any(re.search(r"-\s*\(-\d+\)", s) for s in steps)


@pytest.mark.parametrize("pid", _CARDS)
def test_no_plus_minus_and_no_value_equal_to_itself(pid):
    for step in _steps(pid):
        assert not re.search(r"\+\s*-", step), step
        sides = [side.strip() for side in step.split("=")]
        assert all(a != b for a, b in zip(sides, sides[1:])), step
