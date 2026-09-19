"""
One problem type, seen across many seeds, as data.

A page — a sheet, a paper, a class set — is the unit a *reader* meets. It is the
wrong unit for asking whether a generator is any good: a paper shows one draw of
each of forty types, so forty pages tell you almost nothing about any one of them.
This module takes the other cut. Fix a problem type, vary the seed, and hand back
the instruction, the givens and the memo of each draw as structured values rather
than as rendered HTML.

That is what both consumers want:

- **us**, when building or widening a generator — "do these two hundred draws
  actually differ, or is the answer 12 every time?" is a question about a column
  of values, not about a page;
- **an outside auditor**, whose pipeline reads the same column and reports back
  against ``problem_id`` + ``seed``.

That pair, ``problem_id`` and ``seed``, is the address here — a variant is
reproduced by asking for the same seed again, and it is a *different* address
from the demo site's, where a seed names a whole page. Nothing is stored: a
variant is rebuilt on demand, from the generator, exactly as a page is.

Out-of-scope draws are held back rather than listed as variants. A type with an F1
predicate rejects and redraws when a draw is pedagogically wrong
(``_generate_unique_retry``), so such a seed reaches no reader, and showing it
would send an auditor hunting bugs in output that never ships.

In a healthy library that set is empty: ``tests/test_scope.py`` sweeps two thousand
seeds per gated type and requires every draw in scope, so a seed landing under
``out_of_scope`` here means that sweep would now be red. It carries the predicate's
own reasons for exactly that case — the finding is the rejection, not a statistic
about it. Scope is one bit today because the problems and their parameter ranges
are designed so that it can be; a later graded scope (in band / valid but atypical
/ wrong) would make this set routine rather than alarming, and would want reading
differently.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache

from content.scope_predicates import PREDICATES
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import ProblemNotFoundError
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.cards import ProblemCard, WorksheetEntry
from worksheets.generate import PROBLEMS, REGISTRY, set_card_marks


@cache
def _engine() -> Engine:
    """The one engine every sweep draws from — building it re-reads the registry."""
    return Engine(registry=InMemoryRegistry(REGISTRY))


@dataclass(frozen=True)
class VariantPart:
    """One sub-part of a compound draw, priced as the compound's own default.

    A paper may re-price a part (``PartPick.marks``) or ask only some of them; this
    is the generator's own numbering and marks, before any paper has an opinion.
    """

    suffix: str
    part: str | None
    instruction: str
    display_math: str
    marks: int
    auto_marks: int  # engine-graded portion; marks − auto_marks are hand-marked
    memo_steps: tuple[str, ...]


@dataclass(frozen=True)
class Variant:
    """One draw of one problem type: what it asks, and what the memo answers.

    The LaTeX is the generators' own — bodies without ``$`` delimiters, unrendered.
    A reader's page puts these through KaTeX; a consumer reading the maths wants
    the source, and the KaTeX pass is the expensive half.
    """

    problem_id: str
    seed: int
    instruction: str
    display_math: str
    memo_steps: tuple[str, ...]
    params: dict  # the drawn values — the thing that varies between seeds
    marks: int | None  # None where the type prices nothing (no verifier_spec)
    graph_svg: str | None
    parts: tuple[VariantPart, ...]  # non-empty → a compound, and memo_steps is empty


@dataclass(frozen=True)
class Rejected:
    """A seed whose draw the type's F1 predicate turned down, and why.

    The reasons are the predicate's own words — the same ones ``ScopeViolationError``
    carries — so a sweep says what kept failing, not merely how often.
    """

    seed: int
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class Sweep:
    """Every draw of one problem type across a run of seeds."""

    problem_id: str
    variants: tuple[Variant, ...]
    out_of_scope: tuple[Rejected, ...]

    @property
    def seeds_asked(self) -> int:
        return len(self.variants) + len(self.out_of_scope)


def variant(problem_id: str, seed: int) -> Variant:
    """The draw ``problem_id`` makes at ``seed``, whether or not it is in scope.

    Raises ``ProblemNotFoundError`` for a type we do not have. Use :func:`variants`
    to sweep a range — it is the same work, with the out-of-scope draws separated
    out rather than returned as if a reader could meet them.
    """
    entry = _entry(problem_id)
    return _variant(entry, seed, *_draw(entry, seed))


def _draw(entry: WorksheetEntry, seed: int) -> tuple[dict, ProblemCard]:
    """One seed's params and the card the template builds from them."""
    instance = _engine().instantiate(entry.problem.id, seed=seed)
    card = entry.template(instance.params, detail="full")
    set_card_marks(card, entry)
    return instance.params, card


def _variant(
    entry: WorksheetEntry, seed: int, params: dict, card: ProblemCard
) -> Variant:
    parts = tuple(
        VariantPart(
            suffix=sp.suffix,
            part=sp.part,
            instruction=sp.instruction,
            display_math=sp.display_math,
            marks=sp.marks,
            auto_marks=sp.auto_marks,
            memo_steps=tuple(sp.memo_steps),
        )
        for sp in (card.subparts or [])
    )
    return Variant(
        problem_id=entry.problem.id,
        seed=seed,
        instruction=card.instruction,
        display_math=card.display_math,
        # a compound's memo lives on its parts; the stem answers nothing itself
        memo_steps=() if parts else tuple(card.worked_steps),
        params=dict(params),
        marks=card.marks,
        graph_svg=card.graph_svg,
        parts=parts,
    )


def variants(problem_id: str, seeds: Iterable[int]) -> Sweep:
    """Sweep ``problem_id`` over ``seeds``, keeping the in-scope draws in order."""
    entry = _entry(problem_id)
    predicate = PREDICATES.get(problem_id)
    kept: list[Variant] = []
    rejected: list[Rejected] = []
    for seed in seeds:
        instance = _engine().instantiate(problem_id, seed=seed)
        reasons = predicate(instance) if predicate is not None else []
        if reasons:
            rejected.append(Rejected(seed, tuple(reasons)))
            continue
        card = entry.template(instance.params, detail="full")
        set_card_marks(card, entry)
        kept.append(_variant(entry, seed, instance.params, card))
    return Sweep(problem_id, tuple(kept), tuple(rejected))


def _entry(problem_id: str) -> WorksheetEntry:
    """The worksheet entry for ``problem_id``, or a loud miss on the name."""
    try:
        return PROBLEMS[problem_id]
    except KeyError:
        raise ProblemNotFoundError(problem_id) from None
