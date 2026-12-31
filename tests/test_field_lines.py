"""
``render.field_lines``: the plates' charges are read off the printed signs, and the
model field lines are checked against them.
"""

import re

import pytest

from render.field_lines import (
    SIDES,
    FieldLinesError,
    charged_plates_answer_svg,
    charged_plates_setup_svg,
)


def _parts(svg: str, part: str) -> list[dict[str, str]]:
    tags = re.findall(rf'<\w+ data-part="{part}"[^>]*>', svg)
    return [dict(re.findall(r'([\w-]+)="([^"]*)"', t)) for t in tags]


def _signs(svg: str) -> dict[str, list[tuple[float, float]]]:
    out = {"+": [], "−": []}
    for x, y, sign in re.findall(
        r'<text [^>]*? x="([^"]*)" y="([^"]*)"[^>]*>([+−])</text>', svg
    ):
        out[sign].append((float(x), float(y)))
    return out


def _mean(points, i):
    return sum(p[i] for p in points) / len(points)


@pytest.mark.parametrize("positive", SIDES)
def test_the_setup_prints_the_charges_and_no_lines(positive):
    svg = charged_plates_setup_svg(positive)
    signs = _signs(svg)
    assert len(signs["+"]) == len(signs["−"]) == 5
    axis = 1 if positive in ("top", "bottom") else 0
    gap = _mean(signs["+"], axis) - _mean(signs["−"], axis)
    assert (gap < 0) == (positive in ("top", "left"))
    assert "field-" not in svg


@pytest.mark.parametrize("positive", SIDES)
def test_the_lines_run_evenly_from_the_positive_plate_to_the_negative(positive):
    svg = charged_plates_answer_svg(positive)
    signs = _signs(svg)
    axis = 1 if positive in ("top", "bottom") else 0
    along = 1 - axis
    way = 1 if _mean(signs["−"], axis) > _mean(signs["+"], axis) else -1
    (plus,), (minus,) = _parts(svg, "plate-positive"), _parts(svg, "plate-negative")
    size = ("width", "height")[axis]

    def faces(p):
        near = float(p["xy"[axis]])
        return near, near + float(p[size])

    lines = _parts(svg, "field-line")
    assert len(lines) == 4
    places = []
    for ln in lines:
        a = (float(ln["x1"]), float(ln["y1"]))
        b = (float(ln["x2"]), float(ln["y2"]))
        assert a[along] == b[along]  # at right angles to the plates
        assert (b[axis] - a[axis]) * way > 0
        assert a[axis] in faces(plus) and b[axis] in faces(minus)  # touches both
        places.append(a[along])
    steps = {round(q - p, 6) for p, q in zip(places, places[1:])}
    assert len(steps) == 1 and steps.pop() > 0
    arrows = _parts(svg, "field-arrow")
    assert len(arrows) == 4
    for arrow in arrows:
        tip, *back = [tuple(map(float, c.split(","))) for c in arrow["points"].split()]
        assert (tip[axis] - back[0][axis]) * way > 0


def test_what_cannot_be_drawn_is_refused():
    with pytest.raises(FieldLinesError):
        charged_plates_setup_svg("middle")
    with pytest.raises(FieldLinesError):
        charged_plates_answer_svg("top", lines=2)
