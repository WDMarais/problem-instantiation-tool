"""
A point prints its coordinates the South African way, ``(x; y)``, in the card text
as well as on the figure. A comma separator reads as a decimal comma in SA
convention, so (8, 3) looks like the one number 8,3.
"""

from __future__ import annotations

import random
import re

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY, _generate_cards

_ENGINE = Engine(registry=InMemoryRegistry(REGISTRY))

# cards whose text names a point by its coordinates
_POINT_CARDS = (
    "analytic_geometry_triangle",
    "angle_between_lines",
    "circle_tangent",
    "circumcentre",
    "inclination_angle",
    "line_equation",
    "nonlinear_simultaneous",
    "perpendicular_foot",
)

_NUMBER = r"-?(?:\d+|[a-z])"
_COMMA_POINT = re.compile(rf"\(\s*{_NUMBER}\s*,(?:\\,|\s)*{_NUMBER}\s*\)")
_SEMICOLON_POINT = re.compile(rf"\(\s*{_NUMBER}\s*;(?:\\ |\s)*{_NUMBER}\s*\)")


def _texts(pid: str, seed: int) -> list[str]:
    (card,) = _generate_cards(_ENGINE, PROBLEMS[pid], random.Random(seed), 1, 1)
    return [card.instruction, card.display_math or "", *card.worked_steps]


@pytest.mark.parametrize("pid", _POINT_CARDS)
def test_a_point_separates_its_coordinates_with_a_semicolon(pid):
    texts = [t for seed in range(10) for t in _texts(pid, seed)]
    assert not [m for t in texts for m in _COMMA_POINT.findall(t)]
    assert any(_SEMICOLON_POINT.search(t) for t in texts)
