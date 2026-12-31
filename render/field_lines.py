"""
The electric field between two parallel, oppositely charged plates (0625 2026
May/June P42 8(a)(ii)): the plates a student draws on, and the same plates with the
field lines drawn in.

``positive`` says which plate carries the positive charge: "top" or "bottom" for
plates one above the other, "left" or "right" for plates side by side.
"""

from __future__ import annotations

_STROKE = "#222"
_FIELD = "#2563EB"
SIDES = ("top", "bottom", "left", "right")

_LENGTH, _GAP = 260, 130  # a plate's length, and the space between the plates
_THICK = 8
_MARGIN = 34  # room outside each plate for its signs
_SIGNS = 5


class FieldLinesError(ValueError):
    """The plates can't be drawn: an unknown side, or too few lines to be evenly
    spaced."""


def _place(positive: str, along: float, across: float) -> tuple[float, float]:
    """A point ``along`` the plates and ``across`` from the first plate's inner
    face, in pixels: the first plate is the top one, or the left one."""
    a, b = _MARGIN + along, _MARGIN + across
    return (a, b) if positive in ("top", "bottom") else (b, a)


def _check(positive: str) -> None:
    if positive not in SIDES:
        raise FieldLinesError(f"the positive plate is one of {SIDES}, got {positive!r}")


def _setup(positive: str) -> list[str]:
    first = positive in ("top", "left")
    parts = []
    for name, face, out, sign in (
        ("first", 0, -1, "+" if first else "−"),
        ("second", _GAP, 1, "−" if first else "+"),
    ):
        x1, y1 = _place(positive, 0, min(face, face + out * _THICK))
        x2, y2 = _place(positive, _LENGTH, max(face, face + out * _THICK))
        kind = "positive" if sign == "+" else "negative"
        parts.append(
            f'<rect data-part="plate-{kind}" x="{x1:g}" y="{y1:g}"'
            f' width="{x2 - x1:g}" height="{y2 - y1:g}" fill="#e5e7eb"'
            f' stroke="{_STROKE}" stroke-width="1.5"/>'
        )
        for k in range(_SIGNS):
            x, y = _place(
                positive, _LENGTH * (k + 0.5) / _SIGNS, face + out * (_THICK + 13)
            )
            parts.append(
                f'<text data-part="sign-{kind}" x="{x:g}" y="{y:g}"'
                ' text-anchor="middle" dominant-baseline="central" font-size="19"'
                f' font-family="sans-serif" fill="{_STROKE}">{sign}</text>'
            )
    return parts


def _svg(positive: str, label: str, body: list[str]) -> str:
    w, h = _LENGTH + 2 * _MARGIN, _GAP + 2 * _MARGIN
    if positive in ("left", "right"):
        w, h = h, w
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"'
        f' viewBox="0 0 {w} {h}" role="img" aria-label="{label}"'
        ' style="display:block;max-width:100%;height:auto">' + "".join(body) + "</svg>"
    )


def charged_plates_setup_svg(positive: str) -> str:
    """The figure to draw on: the two plates and their charges."""
    _check(positive)
    return _svg(positive, "Two oppositely charged parallel plates", _setup(positive))


def charged_plates_answer_svg(positive: str, lines: int = 4) -> str:
    """The model drawing: ``lines`` straight, evenly spaced field lines from plate
    to plate, each with an arrow from the positive plate to the negative one."""
    _check(positive)
    if lines < 3:
        raise FieldLinesError(f"even spacing needs at least 3 lines, got {lines}")
    start, end = (0, _GAP) if positive in ("top", "left") else (_GAP, 0)
    step = 1 if end > start else -1
    body = _setup(positive)
    for k in range(lines):
        along = _LENGTH * (k + 0.5) / lines
        (x1, y1), (x2, y2) = (_place(positive, along, c) for c in (start, end))
        body.append(
            f'<line data-part="field-line" x1="{x1:g}" y1="{y1:g}" x2="{x2:g}"'
            f' y2="{y2:g}" stroke="{_FIELD}" stroke-width="2"/>'
        )
        middle = _GAP / 2
        corners = [
            _place(positive, along, middle + step * 7),
            _place(positive, along - 5, middle - step * 5),
            _place(positive, along + 5, middle - step * 5),
        ]
        points = " ".join(f"{x:g},{y:g}" for x, y in corners)
        body.append(
            f'<polygon data-part="field-arrow" points="{points}" fill="{_FIELD}"/>'
        )
    return _svg(positive, "The same plates with the field lines drawn in", body)
