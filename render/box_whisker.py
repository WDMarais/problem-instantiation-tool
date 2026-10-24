"""
A box-and-whisker diagram with a label over (or under) each of its five values.

The values place the drawing to scale between the minimum and the maximum; the
labels are whatever the card prints there, a plain string or a fraction (a
numerator over a denominator, then a suffix), so a quartile printed as
(3x − 3)/2 % reads as it does on a paper. Labels go above the diagram, and one
that would run into a label already placed drops to a row below it (then a
second row above, a second below).

A label is centred on its value's line (a fraction's bar, with the suffix
hanging to its right), and a dotted leader runs from it to that line: when two
values sit close, one label above and one below would otherwise leave the reader
to guess which is which.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

_STROKE = "#222"
_SIZE = 13
WIDTH = 320
_PAD = 34  # room at each end for a label centred on the min / max
_BOX_H = 30
_ROW_H = 34  # one label row, room for a fraction
_GAP = 12  # between a label row and the diagram, room for the leader
_LEADER = 'stroke="#777" stroke-width="0.8" stroke-dasharray="2,2"'


class BoxWhiskerError(ValueError):
    """The five values are not in order, or there are not five labels."""


@dataclass(frozen=True)
class BoxLabel:
    """A plain label, or with ``den`` a fraction num/den followed by ``suffix``."""

    num: str
    den: str | None = None
    suffix: str = ""

    def width(self) -> float:
        w = 0.58 * _SIZE
        if self.den is None:
            return w * len(self.num + self.suffix)
        return w * (max(len(self.num), len(self.den)) + len(self.suffix))

    def extent(self) -> tuple[float, float]:
        """How far the label reaches left and right of its value's line."""
        if self.den is None:
            return self.width() / 2, self.width() / 2
        bar = 0.58 * _SIZE * max(len(self.num), len(self.den))
        return bar / 2, bar / 2 + 0.58 * _SIZE * len(self.suffix) + 1


def box_whisker(values: tuple[float, ...], labels: tuple[BoxLabel, ...]) -> str:
    """The diagram for the five-number summary ``values`` (min, Q₁, median, Q₃,
    max), each labelled by the matching entry of ``labels``."""
    if len(values) != 5 or len(labels) != 5:
        raise BoxWhiskerError(f"want five values and labels, got {values} {labels}")
    if any(b <= a for a, b in zip(values, values[1:])):
        raise BoxWhiskerError(f"values {values} are not strictly increasing")
    lo, hi = values[0], values[-1]

    def sx(v: float) -> float:
        return _PAD + (v - lo) / (hi - lo) * (WIDTH - 2 * _PAD)

    # rows: 0 above, 1 below, 2 above that, 3 below that; greedy, left to right
    placed: list[tuple[int, float, float]] = []
    rows = []
    for v, lab in zip(values, labels):
        cx = sx(v)
        left, right = lab.extent()
        lo_x, hi_x = cx - left - 3, cx + right + 3
        for row in range(4):
            if not any(r == row and lo_x < b and a < hi_x for r, a, b in placed):
                break
        placed.append((row, lo_x, hi_x))
        rows.append(row)

    above = 1 + (2 in rows)
    below = (1 in rows) + (3 in rows)
    box_top = _GAP + above * _ROW_H
    mid = box_top + _BOX_H / 2
    height = int(box_top + _BOX_H + _GAP + below * _ROW_H + 2)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}"'
        f' viewBox="0 0 {WIDTH} {height}" style="display:block;max-width:100%;'
        f'height:auto" font-family="Georgia, serif">',
    ]
    x0, x1, x2, x3, x4 = (sx(v) for v in values)
    line = f'stroke="{_STROKE}" stroke-width="1.5"'
    out += [
        f'<line x1="{x0:.1f}" y1="{mid}" x2="{x1:.1f}" y2="{mid}" {line}/>',
        f'<line x1="{x3:.1f}" y1="{mid}" x2="{x4:.1f}" y2="{mid}" {line}/>',
        f'<rect x="{x1:.1f}" y="{box_top}" width="{x3 - x1:.1f}" height="{_BOX_H}"'
        f' fill="none" {line}/>',
        f'<line x1="{x2:.1f}" y1="{box_top}" x2="{x2:.1f}"'
        f' y2="{box_top + _BOX_H}" {line}/>',
    ]
    for xe in (x0, x4):
        out.append(
            f'<line x1="{xe:.1f}" y1="{mid - 8}" x2="{xe:.1f}" y2="{mid + 8}" {line}/>'
        )
    xs = (x0, x1, x2, x3, x4)
    for i, (row, lab) in enumerate(zip(rows, labels)):
        cx = xs[i]
        whisker = i in (0, 4)  # the end ticks are shorter than the box's sides
        if row % 2 == 0:  # above: the label's foot sits a row-height per level up
            foot = box_top - _GAP - (row // 2) * _ROW_H
            top = foot - _ROW_H
            near, far = foot + 2, (mid - 8 if whisker else box_top) - 2
        else:
            top = box_top + _BOX_H + _GAP + (row // 2) * _ROW_H
            near, far = top - 2, (mid + 8 if whisker else box_top + _BOX_H) + 2
        out.append(
            f'<line x1="{cx:.1f}" y1="{near:.1f}" x2="{cx:.1f}" y2="{far:.1f}"'
            f" {_LEADER}/>"
        )
        out += _label(cx, top, lab)
    out.append("</svg>")
    return "".join(out)


def _text(x: float, y: float, s: str, anchor: str = "middle") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{_SIZE}" text-anchor="{anchor}"'
        f' fill="{_STROKE}">{escape(s)}</text>'
    )


def _label(cx: float, top: float, lab: BoxLabel) -> list[str]:
    """A label in the row whose top edge is ``top``: a plain one on the row's
    middle, a fraction filling the row."""
    if lab.den is None:
        return [_text(cx, top + _ROW_H / 2 + 4, lab.num + lab.suffix)]
    w = 0.58 * _SIZE * max(len(lab.num), len(lab.den))
    fx = cx  # the bar on the value's line; the suffix hangs right
    bar = top + _ROW_H / 2 - 1
    out = [
        _text(fx, bar - 4, lab.num),
        f'<line x1="{fx - w / 2:.1f}" y1="{bar}" x2="{fx + w / 2:.1f}" y2="{bar}"'
        f' stroke="{_STROKE}" stroke-width="1"/>',
        _text(fx, bar + 13, lab.den),
    ]
    if lab.suffix:
        out.append(_text(fx + w / 2 + 1, bar + 4, lab.suffix, anchor="start"))
    return out
