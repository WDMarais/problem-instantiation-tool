"""
Which syllabus a problem type belongs to, so that what a student types for it is
read in that syllabus's notation (``worksheets.maths_reader.notation_for``): NSC
``(3 ; 4)`` and ``2,5``, Cambridge ``(3, 4)`` and ``2.5``.

A type's syllabus is that of the papers it sits on, served or draft (a paper's
``curriculum``). A type on no paper takes it from its source item
(``corpus_anchor``): a Cambridge 0580 or 0625 paper is Cambridge. Anything else is
NSC, where the library started.
"""

from __future__ import annotations

import re
from collections import defaultdict
from functools import lru_cache

from problem_instantiation_tool.exceptions import (
    ProblemEngineError,
    ProblemNotFoundError,
)
from worksheets.generate import PROBLEMS
from worksheets.paper import DRAFT_PAPERS, PAPERS

_CAMBRIDGE_SOURCE = re.compile(r"\b(?:0580|0625)\b|Cambridge")


class MixedSyllabusError(ProblemEngineError):
    """A type sits on papers of two syllabi, so which notation its students write
    is not one thing; the caller would have to say."""


@lru_cache(maxsize=1)
def _on_papers() -> dict[str, frozenset[str]]:
    on: dict[str, set[str]] = defaultdict(set)
    for spec in (*PAPERS.values(), *DRAFT_PAPERS.values()):
        for slot in spec.slots:
            if slot.problem_id is not None:
                on[slot.problem_id].add(spec.curriculum)
    return {pid: frozenset(c) for pid, c in on.items()}


def syllabus_of(problem_id: str) -> str:
    """``"nsc"`` or ``"cambridge"``, as a paper's ``curriculum`` names it."""
    if problem_id not in PROBLEMS:
        raise ProblemNotFoundError(problem_id)
    on = _on_papers().get(problem_id, frozenset())
    if len(on) > 1:
        raise MixedSyllabusError(f"{problem_id} is on papers of {sorted(on)}")
    if on:
        return next(iter(on))
    anchor = PROBLEMS[problem_id].problem.corpus_anchor
    if anchor is not None and _CAMBRIDGE_SOURCE.search(anchor.paper):
        return "cambridge"
    return "nsc"
