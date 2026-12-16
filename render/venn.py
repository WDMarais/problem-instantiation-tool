"""
Three-set Venn diagrams: blank, for a card that asks the student to complete one, and
filled, for its memo. Two-set ones (``venn2``) the same way, and part-filled too, for
a card that prints some counts and asks for the rest.

Three equal circles in a box, labelled. The blank one leaves the regions empty for
the student's numbers; the filled one writes a count in each of the eight regions,
on the same drawing, so the memo looks like the diagram the student filled in.
"""

from __future__ import annotations

from collections.abc import Mapping
from html import escape

_STROKE = "#222"
WIDTH, HEIGHT = 320, 250
_R = 68
_CENTRES = ((122, 98), (198, 98), (160, 162))  # A top-left, B top-right, C bottom
# each label sits outside its circle, away from the middle
_LABEL_SPOTS = ((40, 38), (280, 38), (254, 232))
# a point well inside each region (checked against the circles in the tests)
REGION_SPOTS = {
    "a_only": (88, 82),
    "b_only": (232, 82),
    "c_only": (160, 206),
    "ab_only": (160, 68),
    "ac_only": (118, 146),
    "bc_only": (202, 146),
    "abc": (160, 120),
    "none": (34, 214),
}


class VennCountsError(ValueError):
    """A filled diagram was given other than exactly one count per region."""


def blank_venn3(labels: tuple[str, str, str] = ("A", "B", "C")) -> str:
    """Three overlapping circles in a universal box: top-left, top-right, bottom."""
    return _venn3(labels, {})


def filled_venn3(
    counts: Mapping[str, int], labels: tuple[str, str, str] = ("A", "B", "C")
) -> str:
    """The same diagram with a count in each region; ``counts`` is keyed by
    ``REGION_SPOTS``' names, every one of them."""
    if set(counts) != set(REGION_SPOTS):
        raise VennCountsError(
            f"want a count for each of {sorted(REGION_SPOTS)}, got {sorted(counts)}"
        )
    return _venn3(labels, counts)


def _venn3(labels: tuple[str, str, str], counts: Mapping[str, int]) -> str:
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}"'
        f' viewBox="0 0 {WIDTH} {HEIGHT}" style="display:block;max-width:100%;'
        f'height:auto" font-family="Georgia, serif">',
        f'<rect x="4" y="4" width="{WIDTH - 8}" height="{HEIGHT - 8}" fill="none"'
        f' stroke="{_STROKE}" stroke-width="1.6"/>',
    ]
    for cx, cy in _CENTRES:
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{_R}" fill="none" stroke="{_STROKE}"'
            f' stroke-width="1.6"/>'
        )
    for (x, y), label in zip(_LABEL_SPOTS, labels, strict=True):
        out.append(
            f'<text x="{x}" y="{y}" font-size="18" font-style="italic"'
            f' text-anchor="middle">{escape(label)}</text>'
        )
    for region, n in counts.items():
        x, y = REGION_SPOTS[region]
        out.append(
            f'<text x="{x}" y="{y}" font-size="16" text-anchor="middle"'
            f' dominant-baseline="central">{int(n)}</text>'
        )
    out.append("</svg>")
    return "".join(out)


# two sets: A left, B right, overlapping in the middle
_R2 = 78
_CENTRES2 = ((122, 128), (198, 128))
_LABEL_SPOTS2 = ((46, 44), (274, 44))
REGION_SPOTS2 = {
    "a_only": (84, 128),
    "b_only": (236, 128),
    "ab": (160, 128),
    "none": (34, 222),
}


def venn2(
    counts: Mapping[str, int] | None = None, labels: tuple[str, str] = ("A", "B")
) -> str:
    """Two overlapping circles in a universal box, with a count in each region
    ``counts`` names (keyed by ``REGION_SPOTS2``' names): none for a blank diagram,
    some for a part-filled one, all four for a filled one."""
    counts = counts or {}
    unknown = set(counts) - set(REGION_SPOTS2)
    if unknown:
        raise VennCountsError(
            f"no region {sorted(unknown)}; the regions are {sorted(REGION_SPOTS2)}"
        )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}"'
        f' viewBox="0 0 {WIDTH} {HEIGHT}" style="display:block;max-width:100%;'
        f'height:auto" font-family="Georgia, serif">',
        f'<rect x="4" y="4" width="{WIDTH - 8}" height="{HEIGHT - 8}" fill="none"'
        f' stroke="{_STROKE}" stroke-width="1.6"/>',
    ]
    for cx, cy in _CENTRES2:
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{_R2}" fill="none" stroke="{_STROKE}"'
            f' stroke-width="1.6"/>'
        )
    for (x, y), label in zip(_LABEL_SPOTS2, labels, strict=True):
        out.append(
            f'<text x="{x}" y="{y}" font-size="18" font-style="italic"'
            f' text-anchor="middle">{escape(label)}</text>'
        )
    for region, n in counts.items():
        x, y = REGION_SPOTS2[region]
        out.append(
            f'<text x="{x}" y="{y}" font-size="16" text-anchor="middle"'
            f' dominant-baseline="central">{int(n)}</text>'
        )
    out.append("</svg>")
    return "".join(out)
