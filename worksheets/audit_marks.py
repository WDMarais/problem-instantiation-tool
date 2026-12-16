"""
Which engine-graded marks are *hollow* — awarded for work the student never did?

``auto_marks`` counts marks a verifier step covers. That is not the same claim as
"the engine checked the skill this mark is for", and P2 5.2 is the case that showed
the gap: ``trig_simplify_reduce`` asks a student to simplify a quotient of reduction
terms to a single ratio, and the step grades the result by symbolic equality — but
SymPy's constructors apply the reduction formulae *on construction*. ``sin(pi + x)``
**is** ``-sin(x)`` the moment it is built, whether it arrives as a SymPy object or as
a string through the grader's own parser. The printed quotient therefore collapses to
the answer before any grading rule runs, and the 3 marks are awarded for a reduction
the parser performed.

The shape of the failure, stated generally: **a mark is hollow when the question asks
for a transformation and the grader cannot distinguish the transformed answer from the
untransformed question.** Symbolic equality is blind to form by design, so wherever a
stem names a form, something else has to check it — that is what ``answer_form`` is
for, and where it is absent the mark rests on nothing.

**This module screens; it does not prove.** Whether the copy-back actually succeeds
depends on which identity family SymPy auto-evaluates, and that varies: it closes the
reduction formulae eagerly, but leaves sum-to-product alone, which is exactly why
``trig_sum_to_product`` could be fixed with a form gate while 5.2 needs the fix one
layer down, in how student input is parsed. Deciding that per problem is a reading
task. What the screen gives you is a **sound over-approximation** — every hollow mark
is in the candidate set, plus some sound ones — and the marks at stake, which is the
number you need to decide whether a coverage push is safe.

A candidate is a ``symbolic_equality`` step where all three hold:

- the governing instruction names a **transformation** ("simplify", "factorise", "as a
  single ratio") rather than asking for a computed value;
- the canonical answer is an **expression**, not a number — a numeric answer has no
  "unsimplified form" to copy back, so the failure cannot arise;
- the step declares no ``answer_form``, so nothing checks the shape.

Steps that clear the screen are reported too, because a gated transformation step is
evidence the lever works and an ungated *value* step is not a concern at all.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.verifier import _compute_canonicals
from worksheets.generate import PROBLEMS, REGISTRY

# Verbs that name a *form* for the answer rather than a value to compute. Kept
# deliberately broad: this is a screen, and a false candidate costs a minute's
# reading while a missed one costs a hollow mark nobody looks at again.
_TRANSFORM = re.compile(
    r"\b(simplif|reduc|factoris|factoriz|expand|as a single|"
    r"as a product|as a sum|write .{0,20}\bas\b|express .{0,20}\bas\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Verdict:
    """What reading a candidate concluded, and what to do about it.

    A screen that reprints the same known-innocent candidate on every run stops
    being read, so each one is recorded here with its reason and its lever. Like
    the skeleton pin's deviations, the list is **self-cleaning**: an entry that is
    no longer a candidate is reported as stale rather than quietly kept, so a fix
    forces the note out instead of leaving a permanent carve-out.
    """

    hollow: bool  # did the copy-back actually score?
    reason: str
    lever: str


_REVIEWED: dict[str, Verdict] = {
    "factorise_by_grouping": Verdict(
        hollow=False,
        reason=(
            "false positive: the flagged step is the M1, the bracket the two pairs "
            "share (x - 4), not the factorised whole. The four terms copied back "
            "are not equal to that bracket, and the A1 is gated 'factorised', so "
            "submitting the question to both steps scores 0/2."
        ),
        lever="none needed",
    ),
    "derivative_surd_product": Verdict(
        hollow=False,
        reason=(
            "false positive: the stem's 'multiply out and write each term as a "
            "power' is a method hint, not the graded form. The mark is for g'(x), "
            "and submitting g(x) — multiplied out or not — scores 0/4, because "
            "SymPy does not differentiate on construction."
        ),
        lever="none needed",
    ),
    "trig_simplify_reduce": Verdict(
        hollow=True,
        reason=(
            "confirmed: SymPy's constructors apply the reduction formulae, so "
            "sin(pi + x) IS -sin(x) before grading runs and the printed quotient "
            "collapses to the answer. Copy-back scores 3/3 on every seed."
        ),
        lever=(
            "parse student input with evaluate=False — parse_expr keeps "
            "sin(x + pi) intact, which restores something for a form gate to "
            "check. An input-layer fix, not a grading-rule one."
        ),
    ),
    "exponent_algebraic_simplify": Verdict(
        hollow=True,
        reason=(
            "confirmed, and the least recoverable of the three: SymPy has no "
            "representation of 2*x**-4 distinct from 2/x**4 — the normalisation is "
            "in the data model, not in evaluation, so evaluate=False does not help "
            "either. 'Positive exponents' is a surface-form property of the "
            "student's writing that never reaches us."
        ),
        lever=(
            "needs input that preserves surface form (the DSL), or accept that "
            "this 1 mark is presentational and hand-mark it."
        ),
    ),
    "reduce_sqrt_real": Verdict(
        hollow=True,
        reason=(
            "confirmed, the same failure as trig_simplify_reduce: the printed "
            "quotient of three reduction factors collapses to ±sin x or ±cos x in "
            "SymPy's constructors, so copying it back scores the 1 engine mark of "
            "the simplify part. The other 3 of its 4 (the reductions) are "
            "hand-marked, and the 2 for the set are earned."
        ),
        lever="the same input-layer fix as trig_simplify_reduce (evaluate=False).",
    ),
}


@dataclass(frozen=True)
class Step:
    """One engine-graded step, with the instruction it is supposed to be grading."""

    problem_id: str
    index: int
    part: str | None
    marks: int
    instruction: str
    answer_form: str | None
    canonical_repr: str
    is_expression: bool

    @property
    def asks_for_a_form(self) -> bool:
        return bool(_TRANSFORM.search(self.instruction))

    @property
    def is_candidate(self) -> bool:
        """A transformation mark with nothing checking the transformation."""
        return self.asks_for_a_form and self.is_expression and self.answer_form is None

    @property
    def is_gated(self) -> bool:
        return self.asks_for_a_form and self.answer_form is not None


def _instruction_for(card, part: str | None) -> str:
    """The instruction a step is grading — a sub-part's own, or the stem's."""
    if part is not None:
        for sp in card.subparts or []:
            if sp.part == part:
                return sp.instruction
    if card.subparts:
        # an untagged step on a compound is graded against the whole question
        return card.instruction + " " + " ".join(sp.instruction for sp in card.subparts)
    return card.instruction


def _is_expression(value) -> bool:
    """True where the answer has a *form* that could be written another way.

    A number does not: there is no "unsimplified 12" for a student to copy back, so
    a numeric step cannot fail this way however its stem is worded.
    """
    try:
        expr = sympy.sympify(value)
    except Exception:
        return False
    return bool(expr.free_symbols)


def steps(problem_ids: Iterable[str] | None = None, seed: int = 0) -> list[Step]:
    """Every ``symbolic_equality`` step in the library, with its instruction."""
    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    out: list[Step] = []
    for pid in problem_ids or sorted(PROBLEMS):
        entry = PROBLEMS[pid]
        instance = engine.instantiate(pid, seed=seed)
        card = entry.template(instance.params, detail="full")
        spec = entry.problem.verifier_spec
        specs = spec if isinstance(spec, list) else [spec]
        canonicals = _compute_canonicals(specs, instance.params)
        for i, (s, canonical) in enumerate(zip(specs, canonicals)):
            if s.get("kind", "symbolic_equality") != "symbolic_equality":
                continue
            out.append(
                Step(
                    problem_id=pid,
                    index=i,
                    part=s.get("part"),
                    marks=s.get("marks_possible", 1),
                    instruction=_instruction_for(card, s.get("part")),
                    answer_form=s.get("answer_form"),
                    canonical_repr=str(canonical)[:60],
                    is_expression=_is_expression(canonical),
                )
            )
    return out


def stale_reviews(problem_ids: Iterable[str] | None = None) -> list[str]:
    """Reviewed problems that are no longer candidates — notes to delete.

    The self-cleaning half. A problem leaves the candidate set when it gains a form
    gate, loses its transformation verb or stops being graded symbolically; when
    that happens the note describes a state of affairs that no longer exists, and
    keeping it would turn this list into the exception list nobody reads.
    """
    candidates = {s.problem_id for s in steps(problem_ids) if s.is_candidate}
    scope = set(problem_ids) if problem_ids else set(_REVIEWED)
    return sorted((set(_REVIEWED) & scope) - candidates)


def report(problem_ids: Iterable[str] | None = None) -> str:
    found = steps(problem_ids)
    total = sum(s.marks for s in found)
    candidates = [s for s in found if s.is_candidate]
    gated = [s for s in found if s.is_gated]
    new = [s for s in candidates if s.problem_id not in _REVIEWED]
    hollow = [
        s for s in candidates if _REVIEWED.get(s.problem_id, Verdict(1, "", "")).hollow
    ]
    cleared = [
        s
        for s in candidates
        if s.problem_id in _REVIEWED and not _REVIEWED[s.problem_id].hollow
    ]

    def _marks(rows) -> int:
        return sum(s.marks for s in rows)

    lines = [
        f"{len(found)} symbolic_equality steps, {total} engine-graded marks",
        f"  {len(gated):>3} steps ({_marks(gated)} marks) gated by answer_form",
        f"  {len(candidates):>3} steps ({_marks(candidates)} marks) name a form with "
        f"nothing checking it",
        f"       of which {_marks(hollow)} marks confirmed hollow, "
        f"{_marks(cleared)} marks cleared on reading, {_marks(new)} unreviewed",
        "",
        f"CONFIRMED HOLLOW — {_marks(hollow)} of {total} marks "
        f"({100 * _marks(hollow) / total:.1f}%)",
    ]
    for s in sorted(hollow, key=lambda s: (-s.marks, s.problem_id)):
        v = _REVIEWED[s.problem_id]
        lines += [
            f"  {s.marks:>2}m  {s.problem_id}[{s.index}]   asks: {s.instruction[:66]}",
            f"        why:   {v.reason}",
            f"        lever: {v.lever}",
        ]
    if cleared:
        lines += ["", "CLEARED ON READING (the screen over-included):"]
        for s in sorted(cleared, key=lambda s: s.problem_id):
            lines += [
                f"  {s.marks:>2}m  {s.problem_id}[{s.index}]",
                f"        {_REVIEWED[s.problem_id].reason}",
            ]
    if new:
        lines += ["", "NEW — UNREVIEWED (someone has to read these):"]
        for s in sorted(new, key=lambda s: (-s.marks, s.problem_id)):
            lines += [
                f"  {s.marks:>2}m  {s.problem_id}[{s.index}]",
                f"        answer: {s.canonical_repr}",
                f"        asks:   {s.instruction[:88]}",
            ]
    if stale := stale_reviews(problem_ids):
        lines += [
            "",
            "STALE REVIEWS — no longer candidates, delete the notes:",
            *(f"  {pid}" for pid in stale),
        ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    """``uv run python -m worksheets.audit_marks [problem_id ...]``"""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("problem_id", nargs="*", help="default: the whole library")
    args = parser.parse_args(argv)
    for pid in args.problem_id:
        if pid not in PROBLEMS:
            parser.error(f"no such problem: {pid}")
    print(report(args.problem_id or None))


if __name__ == "__main__":  # pragma: no cover — the module's own CLI
    main()
