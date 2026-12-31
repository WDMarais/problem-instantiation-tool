"""
Practice worksheets for the site: one topic, several families, new numbers per seed.

Each is a ``worksheets.generate.BUNDLES`` bundle laid out by the paper renderer, so a
worksheet has what a paper has: marks, a memo with ticks, a phone page, self-marking and
a seed that brings the same questions back. It is not a sitting, so it is not in
``PAPERS``: it has its own address, ``/worksheet/<name>``.

Those in ``LIVE`` are served; the rest are drafts, served with ``PIT_DRAFTS=1`` only.
A worksheet that goes live makes its seeds links people hold, so it first needs a seed
sweep and pins (``worksheets.sweep_seeds worksheet --pins``, then
``worksheets.pin_outputs accept``), which cover ``LIVE``.
"""

from __future__ import annotations

from functools import lru_cache

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import BUNDLES, PROBLEMS, REGISTRY, _problem_marks
from worksheets.paper import PaperSlot, PaperSpec

_DISCLAIMER = (
    "Practice worksheet: all wording and numeric values are independently generated, "
    "with marks in the style of the NSC. Not an official DBE/NSC paper."
)

# name (its bundle's too) → what the page is headed
TITLES: dict[str, str] = {
    "sequences": "Sequences and series: the basics",
    "sequences_mixed": "Sequences: which type is it?",
    "quadratic_sequences": "Quadratic sequences",
    "sequences_unknowns": "Sequences with an unknown",
    "sequences_sigma": "Sigma notation, convergence and proofs",
    "sequences_full": "Sequences and series: full revision",
    "logarithms": "Logarithms: the definition",
    "function_kinds": "What kind of function is it?",
    "inverses": "Functions and their inverses",
    "hyperbolas": "Hyperbolas and their graphs",
}


# served to everyone, in TITLES' order; their seeds are pinned (tests/pins/)
LIVE: tuple[str, ...] = (
    "sequences",
    "sequences_mixed",
    "quadratic_sequences",
    "sequences_unknowns",
    "sequences_sigma",
    "sequences_full",
    "logarithms",
    "function_kinds",
    "inverses",
    "hyperbolas",
)


class UnknownWorksheetError(ProblemEngineError):
    """No practice worksheet has this name."""


class UnmarkedFamilyError(ProblemEngineError):
    """A worksheet's family earns no marks: nothing graded and no ticks in its memo."""


def _marks(problem_id: str) -> tuple[int, int | None]:
    """A question's marks, and the engine's share where some are marked by hand: a
    compound's parts add up to it, else the graded steps and the memo's hand ticks."""
    entry = PROBLEMS[problem_id]
    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    card = entry.template(engine.instantiate(problem_id, seed=1).params, detail="full")
    if card.subparts:
        return sum(sp.marks for sp in card.subparts), None
    graded = _problem_marks(entry.problem) or 0
    by_hand = sum(getattr(line, "hand", 0) for line in card.worked_steps)
    if not graded + by_hand:
        raise UnmarkedFamilyError(f"{problem_id} has no marks to print")
    return graded + by_hand, graded if by_hand else None


@lru_cache(maxsize=None)
def worksheet(name: str) -> PaperSpec:
    """The worksheet called ``name``, one numbered question per draw of its bundle."""
    if name not in TITLES:
        raise UnknownWorksheetError(f"no worksheet {name!r}; one of {list(TITLES)}")
    ids = [pid for pid, count in BUNDLES[name] for _ in range(count)]
    slots = []
    for number, pid in enumerate(ids, 1):
        marks, auto = _marks(pid)
        topic = PROBLEMS[pid].problem.name
        slots.append(
            PaperSlot(str(number), marks, topic, problem_id=pid, auto_marks=auto)
        )
    return PaperSpec(
        title=TITLES[name],
        source=f"Practice worksheet {name}",
        slots=tuple(slots),
        disclaimer=_DISCLAIMER,
    )
