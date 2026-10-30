"""
Groups in ``render.cartesian`` graphs: a primitive (or the axis numbers) with a
``group`` is wrapped in ``<g data-group="…">`` so a page can hide that feature as
one; a scene without groups draws exactly as it did before groups existed. The
hyperbola stem is drawn layered only for the step-by-step page. Numbers only.
"""

from __future__ import annotations

import re

from render.cartesian import CartesianScene, ConstantLine, Point, render_scene
from worksheets.entry import FORMS
from worksheets.templates.functions import (
    HYPERBOLA_LAYERS,
    hyperbola_properties_diagram,
)
from worksheets.variants import variant


def _scene(group=None, tick_group=None):
    return CartesianScene(
        -5,
        5,
        -5,
        5,
        items=(
            ConstantLine("v", 2.0, label="x = 2", group=group),
            Point(1.0, 3.0, label="A", droplines=True, group=group),
        ),
        x_ticks=(2.0,),
        y_ticks=(3.0,),
        tick_group=tick_group,
    )


def _groups(svg: str) -> list[str]:
    return re.findall(r'<g data-group="([^"]+)">', svg)


def test_a_scene_without_groups_has_no_group_elements():
    assert "<g" not in render_scene(_scene())


def test_grouped_parts_are_wrapped_and_nothing_else_changes():
    plain, grouped = render_scene(_scene()), render_scene(_scene("f", "numbers"))
    # in drawing order: the grid, the line, A's drop-lines, each axis number (drawn
    # over the curve), then A's dot and label (placed last, clear of other labels)
    assert _groups(grouped) == ["numbers", "f", "f", "numbers", "numbers", "f"]
    unwrapped = re.sub(r'<g data-group="[^"]+">\n|\n</g>', "", grouped)
    strip_clip = re.compile(r"csc[0-9a-f]{10}")
    assert strip_clip.sub("", unwrapped) == strip_clip.sub("", plain)


def test_the_point_label_sits_in_its_group():
    svg = render_scene(_scene("f"))
    last = svg.rsplit('<g data-group="f">', 1)[1]
    assert "<circle" in last and ">A</text>" in last


def test_the_hyperbola_stem_is_layered_only_when_asked():
    m = FORMS["hyperbola_properties"].model(variant("hyperbola_properties", 3).params)
    assert "<g" not in hyperbola_properties_diagram(m)
    assert set(_groups(hyperbola_properties_diagram(m, layered=True))) == set(
        HYPERBOLA_LAYERS
    )
