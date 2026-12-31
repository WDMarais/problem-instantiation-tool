"""
A sensor switching a lamp through a relay, as one circuit diagram: the sensor, a
component marked X and the relay's coil in series with a supply, and the relay's
switch in the lamp's own circuit. The layout is ours: two loops side by side with
the relay between them.

The components come from ``render.circuit_symbols``, each moved to the middle of a
side of its loop (a side is as long as a symbol's wire). The relay's coil and switch
are drawn here, since they only read inside a relay. The switch is drawn open,
leaning away from the coil, so the coil's pull closes it.

Each component sits in a ``<g data-at="...">`` naming its place, never what it is.
"""

from __future__ import annotations

from render.circuit_symbols import DRAW, HEIGHT, WIDTH, UnknownSymbolError

_STROKE = "#222"
_TOP, _MID, _BOTTOM = 40, 110, 180
# the sensor's loop, then the lamp's
_X0, _X1, _X2, _X3 = 34, 174, 236, 376
_VIEW_W, _VIEW_H = 410, 216
_FONT = "Georgia, serif"


def _wire(x1: float, y1: float, x2: float, y2: float) -> str:
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{_STROKE}"'
        ' stroke-width="2" stroke-linecap="round"/>'
    )


def _text(x: float, y: float, words: str, size: int = 15) -> str:
    return (
        f'<text x="{x}" y="{y}" text-anchor="middle" font-size="{size}"'
        f' fill="{_STROKE}" font-family="{_FONT}">{words}</text>'
    )


def _dot(x: float, y: float, r: float, fill: str) -> str:
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{_STROKE}"'
        ' stroke-width="2"/>'
    )


def _placed(at: str, name: str, cx: float, cy: float, turn: int = 0) -> str:
    """The symbol for *name*, its middle at (cx, cy), turned by *turn* degrees."""
    if name not in DRAW:
        raise UnknownSymbolError(f"no symbol drawn for {name!r}; have {sorted(DRAW)}")
    move = f"translate({cx} {cy})"
    if turn:
        move += f" rotate({turn})"
    move += f" translate({-WIDTH // 2} {-HEIGHT // 2})"
    return f'<g data-at="{at}" transform="{move}">{"".join(DRAW[name]())}</g>'


def _supply() -> list[str]:
    """Two terminals in the left side of the sensor's loop, + above -."""
    r, up, down = 3.5, _MID - 15, _MID + 15
    return [
        _wire(_X0, _TOP, _X0, up - r),
        _wire(_X0, down + r, _X0, _BOTTOM),
        _dot(_X0, up, r, "none"),
        _dot(_X0, down, r, "none"),
        _text(_X0 - 15, up + 5, "+"),
        _text(_X0 - 15, down + 5, "\u2212"),
    ]


def _relay() -> list[str]:
    """The coil in the right side of the sensor's loop, the switch in the left side
    of the lamp's, and the dashed box round both."""
    half = 10
    return [
        '<g data-at="coil">',
        _wire(_X1, _TOP, _X1, _MID - half),
        _wire(_X1, _MID + half, _X1, _BOTTOM),
        f'<rect x="{_X1 - 21}" y="{_MID - half}" width="42" height="{2 * half}"'
        f' fill="none" stroke="{_STROKE}" stroke-width="2"/>',
        "</g>",
        '<g data-at="relay switch">',
        _wire(_X2, _TOP, _X2, _MID - 20),
        _wire(_X2, _MID + 20, _X2, _BOTTOM),
        _dot(_X2, _MID - 20, 2.5, _STROKE),
        _dot(_X2, _MID + 20, 2.5, _STROKE),
        _wire(_X2, _MID + 20, _X2 + 18, _MID - 14),
        "</g>",
        f'<rect x="{_X1 - 32}" y="{_MID - 34}" width="{_X2 - _X1 + 62}" height="68"'
        f' fill="none" stroke="{_STROKE}" stroke-width="1.5"'
        ' stroke-dasharray="6 4"/>',
        _text((_X1 + _X2) / 2, _MID - 42, "relay"),
    ]


def sensor_relay_svg(sensor: str, component_x: str) -> str:
    """The circuit with *sensor* and, marked X, *component_x* (keys of
    ``render.circuit_symbols.DRAW``)."""
    left, right = (_X0 + _X1) / 2, (_X2 + _X3) / 2
    body = [
        _placed("X", component_x, left, _TOP),
        _text(left - 16, _TOP - 16, "X"),
        _placed("sensor", sensor, left, _BOTTOM),
        *_supply(),
        *_relay(),
        _placed("lamp supply", "cell", right, _TOP),
        _placed("lamp", "lamp", _X3, _MID, turn=90),
        _wire(_X2, _BOTTOM, _X3, _BOTTOM),
    ]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_VIEW_W * 1.1:g}"'
        f' height="{_VIEW_H * 1.1:g}" viewBox="0 0 {_VIEW_W} {_VIEW_H}"'
        ' style="display:block;max-width:100%;height:auto;overflow:visible">'
        f"{''.join(body)}</svg>"
    )
