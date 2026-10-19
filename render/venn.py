"""
A blank three-set Venn diagram, for a card that asks the student to complete one.

Three equal circles in a box, labelled; the regions are left empty for the student's
numbers. Nothing in it depends on an instance, so it is a fixed drawing with the set
names passed in.
"""

from __future__ import annotations

from html import escape

_STROKE = "#222"
WIDTH, HEIGHT = 320, 250


def blank_venn3(labels: tuple[str, str, str] = ("A", "B", "C")) -> str:
    """Three overlapping circles in a universal box: top-left, top-right, bottom."""
    r = 68
    centres = ((122, 98), (198, 98), (160, 162))
    # each label sits outside its circle, away from the middle
    spots = ((40, 38), (280, 38), (254, 232))
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}"'
        f' viewBox="0 0 {WIDTH} {HEIGHT}" style="display:block;max-width:100%;'
        f'height:auto" font-family="Georgia, serif">',
        f'<rect x="4" y="4" width="{WIDTH - 8}" height="{HEIGHT - 8}" fill="none"'
        f' stroke="{_STROKE}" stroke-width="1.6"/>',
    ]
    for cx, cy in centres:
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{_STROKE}"'
            f' stroke-width="1.6"/>'
        )
    for (x, y), label in zip(spots, labels, strict=True):
        out.append(
            f'<text x="{x}" y="{y}" font-size="18" font-style="italic"'
            f' text-anchor="middle">{escape(label)}</text>'
        )
    out.append("</svg>")
    return "".join(out)
