"""
Circuit symbols, one component each, drawn as the 0625 syllabus (2026-2028) draws
them in its list of electrical symbols: the component on a horizontal wire, with a
lead in from the left and out to the right.

Only symbols whose drawing alone names them are here; ones that only read inside a
circuit (an earth, a junction, a potential divider) are not; ``render.circuit`` draws
a whole circuit from these.
Every drawing is a ``WIDTH`` x ``HEIGHT`` viewBox, the wire along ``_Y``.
"""

from __future__ import annotations

from collections.abc import Callable

_STROKE = "#222"
WIDTH, HEIGHT = 160, 80
_Y = 40  # the wire
_LEFT, _RIGHT = 10, 150  # the ends of the leads


class UnknownSymbolError(KeyError):
    """A circuit symbol was asked for that this module does not draw."""


def _line(x1: float, y1: float, x2: float, y2: float, width: float = 2) -> str:
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{_STROKE}"'
        f' stroke-width="{width}" stroke-linecap="round"/>'
    )


def _leads(x_in: float, x_out: float) -> list[str]:
    """The wire up to the component and away from it."""
    return [_line(_LEFT, _Y, x_in, _Y), _line(x_out, _Y, _RIGHT, _Y)]


def _box(x: float, y: float, w: float, h: float) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none"'
        f' stroke="{_STROKE}" stroke-width="2"/>'
    )


def _circle(cx: float, cy: float, r: float, fill: str = "none") -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{_STROKE}"'
        f' stroke-width="2"/>'
    )


def _arrow(x1: float, y1: float, x2: float, y2: float) -> list[str]:
    """A line from (x1, y1) with a filled head at (x2, y2)."""
    dx, dy = x2 - x1, y2 - y1
    n = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / n, dy / n
    head, half = 7, 3.5
    bx, by = x2 - ux * head, y2 - uy * head
    tip = f"{x2:.1f},{y2:.1f}"
    left = f"{bx - uy * half:.1f},{by + ux * half:.1f}"
    right = f"{bx + uy * half:.1f},{by - ux * half:.1f}"
    return [
        _line(x1, y1, bx, by, 1.5),
        f'<polygon points="{tip} {left} {right}" fill="{_STROKE}"/>',
    ]


# the resistor's box, shared by the symbols built on it
_BX, _BY, _BW, _BH = 55, 31, 50, 18


def _fixed_resistor() -> list[str]:
    return [*_leads(_BX, _BX + _BW), _box(_BX, _BY, _BW, _BH)]


def _variable_resistor() -> list[str]:
    return [*_fixed_resistor(), *_arrow(_BX - 2, 62, _BX + _BW + 4, 16)]


def _thermistor() -> list[str]:
    # a line across the box, with a short flat foot at its lower end
    return [
        *_fixed_resistor(),
        _line(_BX + 4, 60, _BX + _BW - 2, 18),
        _line(48, 60, _BX + 4, 60),
    ]


def _ldr() -> list[str]:
    cx = _BX + _BW / 2
    return [
        *_fixed_resistor(),
        _circle(cx, _Y, 32),
        *_arrow(30, 10, 46, 22),
        *_arrow(46, 1, 62, 13),
    ]


def _fuse() -> list[str]:
    # a thinner box with the wire running straight through it
    return [_line(_LEFT, _Y, _RIGHT, _Y), _box(_BX, 34, _BW, 12)]


def _heater() -> list[str]:
    x, w = 40, 80
    parts = [*_leads(x, x + w), _box(x, _BY, w, _BH)]
    parts += [_line(x + w * k / 4, _BY, x + w * k / 4, _BY + _BH) for k in (1, 2, 3)]
    return parts


def _diode_body() -> list[str]:
    return [
        *_leads(66, 94),
        _line(66, _Y, 94, _Y),
        f'<polygon points="66,24 66,56 94,40" fill="none" stroke="{_STROKE}"'
        ' stroke-width="2" stroke-linejoin="round"/>',
        _line(94, 24, 94, 56),
    ]


def _diode() -> list[str]:
    return _diode_body()


def _led() -> list[str]:
    return [*_diode_body(), *_arrow(84, 20, 100, 4), *_arrow(96, 24, 112, 8)]


def _dial(mark: str) -> Callable[[], list[str]]:
    """A circle on the wire, with a letter in it (or a cross, for a lamp)."""
    cx, r = 80, 18

    def draw() -> list[str]:
        parts = [*_leads(cx - r, cx + r), _circle(cx, _Y, r)]
        if mark == "x":
            d = r * 0.7071
            parts += [
                _line(cx - d, _Y - d, cx + d, _Y + d),
                _line(cx - d, _Y + d, cx + d, _Y - d),
            ]
        else:
            parts.append(
                f'<text x="{cx}" y="{_Y + 6}" text-anchor="middle" font-size="17"'
                f' fill="{_STROKE}" font-family="Georgia, serif">{mark}</text>'
            )
        return parts

    return draw


def _cells(n: int) -> list[str]:
    """``n`` cells in a row: a long thin plate and a short thick one each."""
    gap, pitch = 10, 22
    x0 = 80 - ((n - 1) * pitch + gap) / 2
    parts = [
        _line(_LEFT, _Y, x0, _Y),
        _line(x0 + (n - 1) * pitch + gap, _Y, _RIGHT, _Y),
    ]
    for k in range(n):
        x = x0 + k * pitch
        parts += [_line(x, 20, x, 60), _line(x + gap, 30, x + gap, 50, 5)]
        if k:
            parts.append(_line(x - pitch + gap, _Y, x, _Y))
    return parts


def _switch() -> list[str]:
    return [
        *_leads(60, 100),
        _circle(60, _Y, 2.5, fill=_STROKE),
        _circle(100, _Y, 2.5, fill=_STROKE),
        _line(60, _Y, 96, 20),
    ]


DRAW: dict[str, Callable[[], list[str]]] = {
    "fixed resistor": _fixed_resistor,
    "variable resistor": _variable_resistor,
    "thermistor": _thermistor,
    "light-dependent resistor": _ldr,
    "fuse": _fuse,
    "heater": _heater,
    "diode": _diode,
    "light-emitting diode": _led,
    "lamp": _dial("x"),
    "motor": _dial("M"),
    "generator": _dial("G"),
    "ammeter": _dial("A"),
    "voltmeter": _dial("V"),
    "cell": lambda: _cells(1),
    "battery": lambda: _cells(3),
    "switch": _switch,
}


def symbol_svg(name: str) -> str:
    """The symbol for the component *name* (a key of ``DRAW``)."""
    if name not in DRAW:
        raise UnknownSymbolError(f"no symbol drawn for {name!r}; have {sorted(DRAW)}")
    body = "".join(DRAW[name]())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH * 1.5:g}"'
        f' height="{HEIGHT * 1.5:g}" viewBox="0 0 {WIDTH} {HEIGHT}"'
        ' style="display:block;max-width:100%;height:auto;overflow:visible">'
        f"{body}</svg>"
    )
