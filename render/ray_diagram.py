"""
Ray diagrams for a thin converging lens on a square grid (0625 2026 May/June P42
6(b)): the figure a student draws on, and the same figure with the rays and the
image drawn in.

Lengths are in small squares of the grid. The lens stands at 0 with the principal
axis along y = 0; the object is on the left, ``u`` squares from the lens and
``height`` squares tall, and each focal point F is ``f`` squares from the lens. The
image is worked out here with the lens formula only to draw it; a student (and the
tests) find it where the rays cross.
"""

from __future__ import annotations

from fractions import Fraction

_STROKE = "#222"
_GRID = "#cbd5e1"
_RAY = "#2563EB"
_IMAGE = "#DC2626"
_HALO = "#FFFFFF"

SQUARE = 9  # pixels to a small square
HALF_WIDTH, HALF_HEIGHT = 35, 20  # the grid, in squares either side of the lens
LENS_HALF_HEIGHT = 18
_LENS_HALF_THICKNESS = 2.2
_PAST = 3  # how far the rays run on past the image


class RayDiagramError(ValueError):
    """The diagram can't be drawn: no real image (the object is at F or nearer the
    lens), or an object, image or ray that leaves the grid or misses the lens."""


def image_of(u: int, f: int, height: int) -> tuple[Fraction, Fraction]:
    """The image's distance from the lens and its height below the axis."""
    if min(u, f, height) <= 0:
        raise RayDiagramError(f"lengths are positive, got {u=}, {f=}, {height=}")
    if u <= f:
        raise RayDiagramError(f"no real image: the object is {u} from the lens, F {f}")
    return Fraction(u * f, u - f), Fraction(height * f, u - f)


def checked_image(u: int, f: int, height: int) -> tuple[Fraction, Fraction]:
    """``image_of``, for a diagram that fits: the object, the image and every ray
    stay on the grid and meet the lens."""
    v, drop = image_of(u, f, height)
    if u >= HALF_WIDTH or v + _PAST > HALF_WIDTH:
        raise RayDiagramError(f"off the grid: object at {u}, image at {float(v):.1f}")
    if max(height, drop) >= LENS_HALF_HEIGHT:
        raise RayDiagramError(
            f"a ray misses the lens: object {height} tall, image {float(drop):.1f}"
        )
    return v, drop


def _px(x: float, y: float) -> tuple[float, float]:
    """Squares from the lens and the axis (up is positive) to pixels."""
    return (float(x) + HALF_WIDTH) * SQUARE, (HALF_HEIGHT - float(y)) * SQUARE


def _line(
    part: str, a: tuple, b: tuple, color: str, width: float, dash: str = ""
) -> str:
    (x1, y1), (x2, y2) = _px(*a), _px(*b)
    dashed = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line data-part="{part}" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}"'
        f' y2="{y2:.2f}" stroke="{color}" stroke-width="{width}"{dashed}/>'
    )


def _head(tip: tuple, tail: tuple, color: str) -> str:
    """A filled arrowhead with its point at ``tip``, on the line from ``tail``."""
    (x, y), (x0, y0) = _px(*tip), _px(*tail)
    n = ((x - x0) ** 2 + (y - y0) ** 2) ** 0.5
    ux, uy = (x - x0) / n, (y - y0) / n
    bx, by = x - 9 * ux, y - 9 * uy
    return (
        f'<polygon points="{x:.2f},{y:.2f} {bx - 4 * uy:.2f},{by + 4 * ux:.2f}'
        f' {bx + 4 * uy:.2f},{by - 4 * ux:.2f}" fill="{color}"/>'
    )


def _text(part: str, x: float, y: float, words: str, color: str = _STROKE) -> str:
    px, py = _px(x, y)
    return (
        f'<text data-part="{part}" x="{px:.2f}" y="{py:.2f}" text-anchor="middle"'
        f' dominant-baseline="central" font-size="15" font-family="sans-serif"'
        f' fill="{color}" stroke="{_HALO}" stroke-width="5"'
        f' paint-order="stroke">{words}</text>'
    )


def _setup(u: int, f: int, height: int) -> list[str]:
    w, h = 2 * HALF_WIDTH * SQUARE, 2 * HALF_HEIGHT * SQUARE
    squares = "".join(
        f"M{i * SQUARE} 0V{h}" for i in range(2 * HALF_WIDTH + 1)
    ) + "".join(f"M0 {j * SQUARE}H{w}" for j in range(2 * HALF_HEIGHT + 1))
    # two arcs through the lens's ends, bulging to either side of its centre line
    (x, top), (_, bottom) = _px(0, LENS_HALF_HEIGHT), _px(0, -LENS_HALF_HEIGHT)
    half = (bottom - top) / 2
    t = _LENS_HALF_THICKNESS * SQUARE
    r = (half * half + t * t) / (2 * t)
    lens = (
        f"M{x:.2f} {top:.2f}A{r:.2f} {r:.2f} 0 0 1 {x:.2f} {bottom:.2f}"
        f"A{r:.2f} {r:.2f} 0 0 1 {x:.2f} {top:.2f}Z"
    )
    return [
        f'<path data-part="grid" d="{squares}" stroke="{_GRID}" stroke-width="0.7"'
        ' fill="none"/>',
        f'<path data-part="lens" d="{lens}" fill="{_HALO}" stroke="{_STROKE}"'
        ' stroke-width="1.6"/>',
        _line("axis", (-HALF_WIDTH, 0), (HALF_WIDTH, 0), _STROKE, 1.4),
        _line(
            "lens-centre",
            (0, LENS_HALF_HEIGHT),
            (0, -LENS_HALF_HEIGHT),
            _STROKE,
            1.2,
            "6,4",
        ),
        *(_line("focus", (s * f, 0.6), (s * f, -0.6), _STROKE, 1.6) for s in (-1, 1)),
        *(_text("focus-label", s * f, -1.9, "F") for s in (-1, 1)),
        _line("object", (-u, 0), (-u, height), _STROKE, 2.4),
        _head((-u, height), (-u, 0), _STROKE),
        _text("object-label", -u, -1.9, "O"),
        _text("axis-label", -HALF_WIDTH + 5.5, 1.5, "principal axis"),
    ]


def _svg(label: str, body: list[str]) -> str:
    w, h = 2 * HALF_WIDTH * SQUARE, 2 * HALF_HEIGHT * SQUARE
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"'
        f' viewBox="-1 -1 {w + 2} {h + 2}" role="img" aria-label="{label}"'
        ' style="display:block;max-width:100%;height:auto">' + "".join(body) + "</svg>"
    )


def ray_diagram_setup_svg(u: int, f: int, height: int) -> str:
    """The figure to draw on: grid, lens, axis, both focal points, the object."""
    checked_image(u, f, height)
    return _svg("A converging lens and an object on a grid", _setup(u, f, height))


def ray_diagram_answer_svg(u: int, f: int, height: int) -> str:
    """The model drawing: the setup with all three standard rays from the object's
    top and the image where they cross. Two rays are enough, so the third (through
    the near F) is dashed."""
    v, drop = checked_image(u, f, height)
    top, end = (-u, height), v + _PAST
    parallel = height - Fraction(height, f) * end
    centre = -Fraction(height, u) * end
    rays = [
        ("ray-parallel", [top, (0, height), (end, parallel)], ""),
        ("ray-centre", [top, (0, 0), (end, centre)], ""),
        ("ray-focus", [top, (0, -drop), (end, -drop)], "7,4"),
    ]
    body = _setup(u, f, height)
    for part, points, dash in rays:
        for a, b in zip(points, points[1:]):
            body.append(_line(part, a, b, _RAY, 1.8, dash))
            mid = tuple(p + (q - p) * Fraction(11, 20) for p, q in zip(a, b))
            body.append(_head(mid, a, _RAY))
    body += [
        _line("image", (v, 0), (v, -drop), _IMAGE, 2.6),
        _head((v, -drop), (v, 0), _IMAGE),
        _text("image-label", v, 1.5, "I", _IMAGE),
    ]
    return _svg("The same lens with the rays and the image drawn in", body)
