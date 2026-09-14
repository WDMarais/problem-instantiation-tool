"""
Composing a compound (shared-stem) card from its parts.

A compound template splits into a stem — the shared values and the ``ProblemCard``
fields every part hangs off — and a tuple of ``PartSpec``, one per numbered
sub-part, in the order the paper prints them. ``compose_parts`` renders each part
against the shared values, numbers it by position and applies the short-memo trim.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from worksheets.cards import SubPart


@dataclass(frozen=True)
class PartText:
    """What a part renders from the shared values: its instruction, its memo and
    any per-part givens."""

    instruction: str  # plain text; inline math in $...$
    memo_steps: list[str]  # LaTeX bodies (no $ delimiters)
    display_math: str = ""  # optional per-part givens (LaTeX body)


@dataclass(frozen=True)
class PartSpec:
    """One sub-part of a compound. ``key`` is the ``"part"`` tag its verifier steps
    carry; ``render`` turns the compound's shared values into its text."""

    key: str
    render: Callable[[Any], PartText]
    default_marks: int  # headline marks
    auto_marks: int  # engine-graded portion (0..default_marks)


def compose_parts(
    parts: tuple[PartSpec, ...], values: Any, detail: str
) -> list[SubPart]:
    """Render ``parts`` in order, numbered 1, 2, …; a ``detail`` other than
    ``"full"`` keeps only each part's last memo step."""
    subparts = []
    for i, spec in enumerate(parts, start=1):
        text = spec.render(values)
        memo = text.memo_steps if detail == "full" else text.memo_steps[-1:]
        subparts.append(
            SubPart(
                str(i),
                text.instruction,
                spec.default_marks,
                memo,
                auto_marks=spec.auto_marks,
                display_math=text.display_math,
                part=spec.key,
            )
        )
    return subparts
