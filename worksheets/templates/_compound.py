"""
Composing a compound (shared-stem) card from its parts.

A compound template splits into a stem — the shared values and the ``ProblemCard``
fields every part hangs off — and a tuple of ``PartSpec``, one per numbered
sub-part, in the order the paper prints them. ``compose_parts`` renders each part
against the shared values, numbers it and applies the short-memo trim.

A part's auto marks are not declared: they are the marks on the compound's verifier
steps tagged with its key, so the engine-graded split cannot drift from the steps
that grade it.
"""

from __future__ import annotations

import dataclasses
import functools
import inspect
from dataclasses import dataclass
from typing import Any, Callable

from problem_instantiation_tool.schemas import Problem
from worksheets.cards import SubPart
from worksheets.conventions import Conventions
from worksheets.items import Explain, Taps


class PartTagError(ValueError):
    """A compound's parts and its verifier steps' ``"part"`` tags disagree: a step
    is untagged or names a part the compound does not declare, or two parts share
    a key."""


@dataclass(frozen=True)
class PartText:
    """What a part renders from the shared values: its instruction, its memo and
    any per-part givens."""

    instruction: str  # plain text; inline math in $...$
    memo_steps: list[str]  # LaTeX bodies (no $ delimiters)
    display_math: str = ""  # optional per-part givens (LaTeX body)
    memo_svg: str | None = None  # a figure under the memo lines (e.g. a filled Venn)
    # the kind of answer it takes (worksheets.items); None → working space
    response: Taps | Explain | None = None


@dataclass(frozen=True)
class PartSpec:
    """One sub-part of a compound. ``key`` is the ``"part"`` tag its verifier steps
    carry; ``render`` turns the compound's shared values into its text. ``suffix``
    numbers it explicitly (e.g. ``"4.1"``); left unset, it is numbered by
    position."""

    key: str
    render: Callable[[Any], PartText]
    default_marks: int  # headline marks
    suffix: str | None = None  # printed number; None → its 1-based position
    # another marking or form of a part, for papers to pick (see SubPart)
    paper_only: bool = False


def bind_conv(parts: tuple[PartSpec, ...], conv: Conventions) -> tuple[PartSpec, ...]:
    """``parts`` with ``conv`` bound into each renderer, for a compound whose parts
    print through a syllabus's conventions: into every renderer that takes a
    keyword-only ``conv``; one that prints nothing they decide leaves it out.
    ``compose_parts`` then renders them from the shared
    values as before."""
    return tuple(
        dataclasses.replace(s, render=functools.partial(s.render, conv=conv))
        if "conv" in inspect.signature(s.render).parameters
        else s
        for s in parts
    )


def part_auto_marks(parts: tuple[PartSpec, ...], problem: Problem) -> dict[str, int]:
    """Each part's engine-graded marks: the ``marks_possible`` (default 1) of
    ``problem``'s verifier steps tagged with its key, summed. Raises
    ``PartTagError`` if two parts share a key, or a step's tag is missing or names
    none of the parts."""
    auto = {spec.key: 0 for spec in parts}
    if len(auto) != len(parts):
        raise PartTagError(
            f"{problem.id}: duplicate part keys {[s.key for s in parts]}"
        )
    spec = problem.verifier_spec
    for i, step in enumerate(spec if isinstance(spec, list) else [spec]):
        key = step.get("part")
        if key not in auto:
            raise PartTagError(
                f"{problem.id}: verifier step {i} is tagged part={key!r}, "
                f"which is none of its parts {list(auto)}"
            )
        auto[key] += int(step.get("marks_possible", 1))
    return auto


def compose_parts(
    parts: tuple[PartSpec, ...], problem: Problem, values: Any, detail: str
) -> list[SubPart]:
    """Render ``parts`` in order, each numbered by its ``suffix`` or else its
    1-based position, with auto marks derived from ``problem``'s tagged verifier
    steps; a ``detail`` other than ``"full"`` keeps only each part's last memo
    step."""
    auto = part_auto_marks(parts, problem)
    subparts = []
    for i, spec in enumerate(parts, start=1):
        text = spec.render(values)
        memo = text.memo_steps if detail == "full" else text.memo_steps[-1:]
        subparts.append(
            SubPart(
                spec.suffix if spec.suffix is not None else str(i),
                text.instruction,
                spec.default_marks,
                memo,
                auto_marks=auto[spec.key],
                display_math=text.display_math,
                part=spec.key,
                memo_svg=text.memo_svg,
                paper_only=spec.paper_only,
                response=text.response,
            )
        )
    return subparts
