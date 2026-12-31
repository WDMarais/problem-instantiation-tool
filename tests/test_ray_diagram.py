"""
``render.ray_diagram``: the image is found again from the printed figure. The
object, the focal points and the grid are read off the setup SVG, and the image off
the lens formula and off where the drawn rays cross.
"""

import re

import pytest

from render.ray_diagram import (
    HALF_WIDTH,
    LENS_HALF_HEIGHT,
    RayDiagramError,
    ray_diagram_answer_svg,
    ray_diagram_setup_svg,
)

_CASES = [(20, 11, 8), (20, 10, 6), (30, 12, 9), (14, 9, 5), (11, 8, 5)]


def _lines(svg: str, part: str) -> list[tuple[float, float, float, float]]:
    tags = re.findall(rf'<line data-part="{part}"[^>]*>', svg)
    return [
        tuple(float(re.search(rf' {k}="([^"]*)"', t)[1]) for k in "x1 y1 x2 y2".split())
        for t in tags
    ]


def _square(svg: str) -> float:
    grid = re.search(r'data-part="grid" d="([^"]*)"', svg)[1]
    xs = [float(x) for x in re.findall(r"M([\d.]+) 0V", grid)]
    return xs[1] - xs[0]


def _read(svg: str) -> tuple[float, float, float, float]:
    """u, f on each side and the object's height, in squares, off the figure."""
    s = _square(svg)
    lens = _lines(svg, "lens-centre")[0][0]
    axis = _lines(svg, "axis")[0][1]
    x, foot, _, top = _lines(svg, "object")[0]
    assert foot == axis
    left, right = sorted(ln[0] for ln in _lines(svg, "focus"))
    return (lens - x) / s, (lens - left) / s, (right - lens) / s, (axis - top) / s


def _cross(a, b) -> tuple[float, float]:
    """Where two lines cross, each through its two end points."""
    x1, y1, x2, y2 = a
    x3, y3, x4, y4 = b
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    p, q = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
    return (p * (x3 - x4) - (x1 - x2) * q) / d, (p * (y3 - y4) - (y1 - y2) * q) / d


@pytest.mark.parametrize("u, f, height", _CASES)
def test_the_setup_prints_the_lengths(u, f, height):
    svg = ray_diagram_setup_svg(u, f, height)
    assert _read(svg) == pytest.approx((u, f, f, height))
    assert "ray-" not in svg and 'data-part="image' not in svg


@pytest.mark.parametrize("u, f, height", _CASES)
def test_the_image_is_where_the_rays_cross_and_the_lens_formula_puts_it(u, f, height):
    svg = ray_diagram_answer_svg(u, f, height)
    s = _square(svg)
    lens, axis = _lines(svg, "lens-centre")[0][0], _lines(svg, "axis")[0][1]
    pu, pf, _, ph = _read(ray_diagram_setup_svg(u, f, height))
    v = 1 / (1 / pf - 1 / pu)
    x, foot, _, tip = _lines(svg, "image")[0]
    assert foot == axis
    assert (x - lens) / s == pytest.approx(v, abs=0.01)
    assert (tip - axis) / s == pytest.approx(ph * v / pu, abs=0.01)
    after = [_lines(svg, f"ray-{k}")[1] for k in ("parallel", "centre", "focus")]
    for a, b in ((0, 1), (1, 2), (0, 2)):
        assert _cross(after[a], after[b]) == pytest.approx((x, tip), abs=0.2)


@pytest.mark.parametrize("u, f, height", _CASES)
def test_each_ray_obeys_its_rule(u, f, height):
    svg = ray_diagram_answer_svg(u, f, height)
    lens, axis = _lines(svg, "lens-centre")[0][0], _lines(svg, "axis")[0][1]
    x, _, _, top = _lines(svg, "object")[0]
    left, right = sorted(ln[0] for ln in _lines(svg, "focus"))
    for part in ("parallel", "centre", "focus"):
        first, second = _lines(svg, f"ray-{part}")
        assert first[:2] == (x, top)  # from the object's top
        assert first[2:] == second[:2] and first[2] == lens  # bends at the lens
        assert abs(first[3] - axis) <= LENS_HALF_HEIGHT * _square(svg)
    horizontal = (0, axis, 1, axis)
    first, second = _lines(svg, "ray-parallel")
    assert first[1] == first[3]
    assert _cross(second, horizontal)[0] == pytest.approx(right, abs=0.1)
    first, second = _lines(svg, "ray-centre")
    assert first[3] == axis
    assert (first[3] - first[1]) / (first[2] - first[0]) == pytest.approx(
        (second[3] - second[1]) / (second[2] - second[0]), abs=1e-3
    )
    first, second = _lines(svg, "ray-focus")
    assert _cross(first, horizontal)[0] == pytest.approx(left, abs=0.1)
    assert second[1] == second[3]


@pytest.mark.parametrize(
    "u, f, height",
    [
        (10, 10, 5),  # at F: the rays leave parallel
        (8, 10, 5),  # inside F: a virtual image
        (12, 11, 5),  # the image is off the grid
        (HALF_WIDTH, 10, 5),  # the object is
        (15, 10, 9),  # the ray through F misses the lens
        (20, 10, 0),
    ],
)
def test_what_cannot_be_drawn_is_refused(u, f, height):
    for draw in (ray_diagram_setup_svg, ray_diagram_answer_svg):
        with pytest.raises(RayDiagramError):
            draw(u, f, height)
