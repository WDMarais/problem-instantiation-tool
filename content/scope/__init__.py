"""
In-scope predicates (F1) for the currently trust-gated generators.

Each predicate reads the **presented** problem — the coefficients/terms the tutee
actually sees — and re-derives the in-scope conditions *independently of how the
generator constructed the instance*. That independence is the whole point: a predicate
that restates the construction (e.g. "roots are integers" for a generator that picked
integer roots) is vacuous. See `problem_instantiation_tool/scope.py`.

Predicates return a list of human-readable reasons the instance is OUT of scope; an
empty list means in scope. As generators are wired into worksheets, add a predicate
to ``content/scope/<family>.py`` decorated ``@in_scope_of(problem)``, which
registers it in ``PREDICATES``.

Bounds mirror each generator's declared draw ranges. They are kept beside the
predicate (not imported from the generator) on purpose: the predicate is an
*independent* statement of intent, so a generator regression that widens a range is
caught rather than silently followed. A helper or bound more than one family uses
lives in ``_shared.py``.
"""

from __future__ import annotations


class DuplicatePredicateError(ValueError):
    """Two predicates claim the same problem id."""


# problem_id → its Problem object (drives the sweep registry), and → its predicate;
# both filled by @in_scope_of, beside each predicate.
PROBLEMS: dict = {}
PREDICATES: dict = {}


def in_scope_of(*problems):
    """Register the decorated predicate for each problem (and the problem for the
    sweep); returns the predicate unchanged."""

    def deco(predicate):
        for problem in problems:
            if problem.id in PREDICATES:
                raise DuplicatePredicateError(f"{problem.id} has two predicates")
            PREDICATES[problem.id] = predicate
            PROBLEMS[problem.id] = problem
        return predicate

    return deco
