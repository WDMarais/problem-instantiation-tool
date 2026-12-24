"""
Which *hand-marked* marks pay for work that is not on our page?

``worksheets/audit_marks.py`` screens the marks the engine grades. This screens the
other ledger: the marks a paper slot declares it cannot grade. A slot whose headline
``marks`` exceed its ``auto_marks`` is claiming that the difference is method the
student writes and a human marks — NSC's setup lines, substitutions, reductions,
sketches and show-thats. Across the eight built papers that claim covers 182 marks,
and ``audit_marks`` cannot see one of them: it reads verifier steps, and a
hand-marked mark has no verifier step by definition.

The claim can fail in two ways, and only the first is visible from the data.

**Thin memo (screened here).** The memo is the marker's copy — it is what a human
marks against. If a slot declares 3 hand marks and its memo shows one line of working
before the answer, either the memo is too thin to mark against or the marks are not
there to be earned. Working lines are a proxy for method lines, not a marking scheme,
so this over-includes by design: a sketch slot ("draw the graph", 4 marks, auto 0)
is flagged every time and is perfectly honest, because the work is the drawing and no
memo line can show it. Every candidate therefore carries a read verdict below, the
same shape ``audit_marks._REVIEWED`` uses.

**A step our question skips (invisible here).** The source prints an equation to be
rearranged, and the slot hand-marks the rearranging — but our generator prints it
already tidied, so nobody rearranges anything. No memo count can catch that; it takes
reading our card against the source, and what records it is the stand-in comment on
the slot. The three known instances — 2024 Nov P1 1.1.2, 1.1.4 and 1.1.5 — were
**closed by printing the form the source prints** rather than by writing a note here
(``docs/generalisation-checkpoint.md``, axis A), which is why this list has no hollow
verdict in it today. Only 1.1.2 was ever visible to the screen; its siblings' memos
were never thin, so nothing but reading them against the source would have found
them. Treat a clean run as bounding one failure, not both.

Run it: ``uv run python -m worksheets.audit_hand_marks [paper_id ...]``
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper

# Seeds the screen looks at. The candidate set is the union over these: a memo can in
# principle be shorter on some draws (a repeated root collapses two lines into one),
# and a slot that is thin on any paper it prints is worth a verdict. In practice the
# set is identical on all three — see test_the_candidate_set_does_not_wobble_by_seed.
_SEEDS = (0, 7, 412)


@dataclass(frozen=True)
class Verdict:
    """What reading a candidate concluded.

    ``hollow`` is the finding that matters: the marks are declared hand-marked and
    there is nothing on our page to earn them. ``work`` says what the student does
    for them when the answer is no — one line, naming the work, so the list can be
    re-read rather than trusted. Self-cleaning like the others: an entry whose slot
    is no longer a candidate fails until it is deleted.
    """

    hollow: bool
    work: str
    lever: str = ""
    # how many of the slot's hand marks are the unearned ones. Left 0 on a hollow
    # verdict it means "all of them"; set it where only part of the split is bad,
    # so the headline never claims more than was found.
    hollow_marks: int = 0


_REVIEWED: dict[str, Verdict] = {
    # ── sketches and explanations: the work cannot be a memo line ────────────────
    "2025_mj_p1 5.3": Verdict(
        hollow=False,
        work="reflect f in y = 3, show g' > 0 everywhere, then draw an always-"
        "increasing cubic through a negative y-intercept — the sketch is the work",
    ),
    "2025_mj_p1 9.4": Verdict(
        hollow=False,
        work="plot the cubic with both turning points and all three intercepts "
        "labelled; the memo lists what must appear, the drawing earns the marks",
    ),
    "0625_2026_mj_p42 3(a)(i)": Verdict(
        hollow=False,
        work="a show-that: write m = ρV with V = rate × time (M1) and substitute "
        "to reach the printed mass (A1); the memo shows both lines",
        lever="none: the printed mass is the answer, so only the working earns",
    ),
    "0580_2025_specimen_p4 8(a)": Verdict(
        hollow=False,
        work="rule y = mx and x + y = c across the printed grid; the memo names "
        "two points on each and draws both lines to mark against",
    ),
    "2025_mj_p2 2.1": Verdict(
        hollow=False,
        work="plot eight points on the grid — a drawing, and the only kind of item "
        "where auto 0 is the honest ceiling rather than a gap",
    ),
    "2024_nov_p1 8.3.2": Verdict(
        hollow=False,
        work="choose a side of the parabola's turning point and write it as a "
        "domain; the memo accepts either, so the one line is the whole answer",
        lever="a set_solution step with either half accepted would let the "
        "engine grade it",
    ),
    "2025_mj_p2 2.5": Verdict(
        hollow=False,
        work="explain why an intercept at x = 0 is meaningless in the context; "
        "prose, with no value for a verifier to hold",
    ),
    "2026_mj_p2 10.1": Verdict(
        hollow=False,
        work="complete a circle theorem's statement in words; the one memo line is "
        "the completion, and the words are the mark",
        lever="a closed alias set per theorem, as the reason sets are, would let "
        "the engine grade it",
    ),
    "2026_mj_p2 7.3": Verdict(
        hollow=False,
        work="draw k·tan x on f's axes: asymptotes at ±90°, intercepts at 0° and "
        "±180°, through (±45°; ±k); the memo draws both graphs to mark against",
    ),
    "2024_nov_p2 11.1": Verdict(
        hollow=False,
        work="name four angles equal to x with a reason each; the memo's four lines "
        "carry a statement and a reason apiece, which is where the 6 marks sit",
        lever="the four names are a closed set, so set_equality over angle names "
        "could grade the statements; the reasons would stay by hand",
    ),
    "2024_nov_p2 9.2": Verdict(
        hollow=False,
        work="a rider: B̂ from the given relation, D̂ by opposite angles, Ĉ₂ by the "
        "triangle ACD, then the sides opposite the equal angles; each mark is a "
        "statement with its reason, and the claim is printed",
    ),
    "2024_nov_p2 10.2.1": Verdict(
        hollow=False,
        work="a rider: PR = RS from the perpendicular from the centre, PO = OW as "
        "radii, then the midpoint theorem in the triangle PWS; each mark is a "
        "statement with its reason, and the ratio is printed",
    ),
    "2024_nov_p2 11.2": Verdict(
        hollow=False,
        work="a rider: D̂₁ = AF̂G gives DC ∥ GF, then the proportion theorem; the "
        "marks are each statement and its reason, with no value to grade",
    ),
    # ── show-thats: the result is printed in the question, so it is never graded ──
    "2025_mj_p1 9.1": Verdict(
        hollow=False,
        work="equate the x² coefficient to zero and solve for k. The stated result "
        "is a lifeline for the parts that follow, which is why it grades 0",
    ),
    "2025_mj_p2 3.5": Verdict(
        hollow=False,
        work="write ST's equation, solve it against VR from 3.4, reach the printed V",
    ),
    "2025_mj_p2 4.4": Verdict(
        hollow=False,
        work="substitute x = −3 into the tangent found in 4.2 and reach the printed p",
    ),
    "2025_mj_p2 8.2": Verdict(
        hollow=False,
        work="argue FT ⟂ the horizontal plane, hence tan θ = TF/AF in the right "
        "triangle — a derivation of a relation the question states",
    ),
    "2025_mj_p2 6.2.1": Verdict(
        hollow=False,
        work="expand both compound angles and collect — an identity proof, where "
        "the RHS is given and only the argument can be marked",
    ),
    "0580_2025_specimen_p4 22(b)": Verdict(
        hollow=False,
        work="write OQ = OM + MQ, then see the b terms cancel and conclude OQ is a "
        "multiple of a; the conclusion is the answer line and earns the A1",
    ),
    # ── setup and substitution lines: real work, compressed into one memo line ───
    "2024_nov_p1 12.1": Verdict(
        hollow=False,
        work="give each slot its pool, 26 for a letter and 10 for a digit; the memo "
        "marks the letters and the digits apart, so a slip in one keeps the other's "
        "mark, which the graded product alone cannot",
    ),
    "2025_mj_p1 4.3": Verdict(
        hollow=False,
        work="recognise that an axis of symmetry passes through the centre M, read "
        "M off f, then substitute it into y = x + t",
    ),
    "2025_mj_p1 4.4": Verdict(
        hollow=False,
        work="solve f(x) = 0 for the x-intercept and exclude the vertical asymptote "
        "— the two boundaries the graded interval is assembled from",
    ),
    "2025_mj_p1 6.1": Verdict(
        hollow=False,
        work="set up f(0) = −2 and f(3) = 5 from the two given points; the graded "
        "values are p and q, the equations behind them are the method",
    ),
    "2026_mj_p1 4.7": Verdict(
        hollow=False,
        work="state the reason (one y for every x); the memo line is the answer, "
        "there is no working behind it to show",
    ),
    "2026_mj_p2 5.1.1": Verdict(
        hollow=False,
        work="replace B with −B in the given expansion, then use cos(−B) = cos B "
        "and sin(−B) = −sin B — two moves, a mark each, on two memo lines",
    ),
    "2025_mj_p1 9.5": Verdict(
        hollow=False,
        work="build h from f′, form the difference d = h − f, differentiate it and "
        "keep the root inside the interval",
    ),
    "2025_mj_p1 11.2": Verdict(
        hollow=False,
        work="count the numbers in the range, subtract 11.1's count, form the "
        "fraction over that range",
    ),
    "2025_mj_p2 1.1": Verdict(
        hollow=False,
        work="total fifteen premiums and divide by n — the heaviest single hand "
        "mark in the paper, and one line of memo",
    ),
    "2025_mj_p2 2.4": Verdict(
        hollow=False,
        work="substitute x = 13 into the line found in 2.2",
    ),
    "2025_mj_p2 3.4": Verdict(
        hollow=False,
        work="gradient of ST, negative reciprocal for the perpendicular, substitute "
        "R to fix c",
    ),
    "2025_mj_p2 3.6": Verdict(
        hollow=False,
        work="reflect R in the y-axis, then set up the area of the quadrilateral "
        "over its four vertices",
    ),
    "2025_mj_p2 4.7": Verdict(
        hollow=False,
        work="two radii make △EMT isosceles, find EM̂T, then halve the supplement",
    ),
    "2025_mj_p2 5.1.1": Verdict(
        hollow=False,
        work="Pythagoras for the third side, then the quadrant fixes its sign",
    ),
    "2025_mj_p2 5.1.2": Verdict(
        hollow=False,
        work="state the reduction sin(180° + θ) = −sin θ before evaluating it",
    ),
    "2025_mj_p2 5.1.3": Verdict(
        hollow=False,
        work="write the compound-angle expansion, substitute both special values "
        "and sin θ from 5.1.1, simplify",
    ),
    "2025_mj_p2 5.2": Verdict(
        hollow=False,
        work="reduce each factor to a ratio of x before cancelling. NB the *graded* "
        "3 marks of this slot are the hollow ones — SymPy applies the reduction "
        "formulae on construction (see audit_marks._REVIEWED)",
        lever="none for these marks; the auto half needs evaluate=False parsing",
    ),
    "2025_mj_p2 5.3": Verdict(
        hollow=False,
        work="rewrite each ratio at its reference angle with the right sign before "
        "multiplying",
    ),
    "2024_nov_p2 2.4": Verdict(
        hollow=False,
        work="draw the box from Q1 to Q3 with the median line, whiskers to the given "
        "min and max, to scale; the memo draws it to mark against",
    ),
    "2024_nov_p2 3.1": Verdict(
        hollow=False,
        work="read D and C off the figure and substitute into the gradient formula",
    ),
    "2024_nov_p2 3.4": Verdict(
        hollow=False,
        work="substitute into the distance formula, then simplify √208 to surd form",
    ),
    "2024_nov_p2 3.6": Verdict(
        hollow=False,
        work="the parallel side gives DE/DA = DB/DC, square it for the area ratio, "
        "then take the complement for the quadrilateral",
    ),
    "2024_nov_p2 7.3.2": Verdict(
        hollow=False,
        work="draw 1 ± cos 2x with its turning points on the axis and at 2; the "
        "memo lists what must appear, the drawing earns the marks",
    ),
    "2024_nov_p2 7.4": Verdict(
        hollow=False,
        work="divide by cos x for t·tan x, the double-angle identity for g, read "
        "the meeting points off both graphs, then the general solution",
    ),
    "2023_nov_p2 4.1": Verdict(
        hollow=False,
        work="substitute y_D into the circle for p = ±…, then reject one root by "
        "D's quadrant",
    ),
    "2023_nov_p2 10.1": Verdict(
        hollow=False,
        work="a rider proof: Ŝ₂ by the ext ∠ of the cyclic quad, R̂₃ by the "
        "isosceles triangle, Ŝ₃ in the same segment; each line a statement with "
        "its reason, which is what the marks pay for",
    ),
    "2023_nov_p2 10.2": Verdict(
        hollow=False,
        work="a rider proof: R̂₁ + R̂₂ by the tan-chord theorem, Ŝ₃ from 10.1, then "
        "the converse of the ext ∠ of a cyclic quad; statements with reasons",
    ),
    "2025_nov_p2 5.1.2": Verdict(
        hollow=False,
        work="the numerator as sin 2a = sin θ, the denominator factored to "
        "±2(1 − 2sin²a) or ±2(2cos²a − 1) and read as ±2cos θ, then sin/cos as "
        "tan θ; the memo's lines carry each of those moves",
    ),
    "2025_nov_p2 6.1": Verdict(
        hollow=False,
        work="an identity proof: reduce the tan, swap 1 − cos²x (or 1 − sin²x) for "
        "the other square, one fraction of cubes, factor the sum or difference, "
        "sin²x + cos²x = 1; a memo line per mark",
    ),
    "2025_nov_p2 7.2": Verdict(
        hollow=False,
        work="draw tan 2x ± 1 on f's axes: the asymptotes at 45° + k·90°, the "
        "shape, the intercepts; the memo lists what must appear, the drawing "
        "earns the marks",
    ),
    "2025_nov_p2 10.3": Verdict(
        hollow=False,
        work="a rider proof: Q̂₁ = 90° from the co-int ∠s with 10.2's PQ ∥ SR and "
        "the right angle at V, then PT a diameter by the converse of the ∠ in a "
        "semi-circle; two statements with reasons, a mark each",
    ),
    "2025_nov_p2 11.2.1": Verdict(
        hollow=False,
        work="a rider proof: PR/PW = QR/QE by the prop theorem with WE ∥ PQ, then "
        "PR made the subject; the proportion with its reason and the rearranging, "
        "a mark each",
    ),
}


@dataclass(frozen=True)
class Row:
    """One slot that declares hand-marked marks."""

    paper: str
    number: str
    problem_id: str | None
    marks: int
    auto_marks: int
    instruction: str
    memo_lines: int

    @property
    def key(self) -> str:
        return f"{self.paper} {self.number}"

    @property
    def manual_marks(self) -> int:
        return self.marks - self.auto_marks

    @property
    def working_lines(self) -> int:
        """Memo lines before the answer — the proxy for method lines."""
        return max(self.memo_lines - 1, 0)

    @property
    def is_candidate(self) -> bool:
        return self.working_lines < self.manual_marks


def rows(paper_ids: Iterable[str] | None = None) -> list[Row]:
    """Every generated slot across the papers that declares hand-marked marks.

    A slot is reported once, with the thinnest memo it produced over ``_SEEDS``.
    """
    papers = {**PAPERS, **DRAFT_PAPERS}
    thinnest: dict[str, Row] = {}
    for pid in paper_ids or papers:
        for seed in _SEEDS:
            for rs in build_paper(papers[pid], seed=seed):
                if rs.is_stem or rs.auto_marks is None:
                    continue
                if rs.auto_marks >= rs.slot.marks:
                    continue
                row = Row(
                    paper=pid,
                    number=rs.slot.number,
                    problem_id=rs.slot.problem_id,
                    marks=rs.slot.marks,
                    auto_marks=rs.auto_marks,
                    instruction=rs.instruction,
                    memo_lines=len(rs.memo_steps),
                )
                seen = thinnest.get(row.key)
                if seen is None or row.memo_lines < seen.memo_lines:
                    thinnest[row.key] = row
    return sorted(thinnest.values(), key=lambda r: (r.paper, r.number))


def unreviewed(paper_ids: Iterable[str] | None = None) -> list[str]:
    """Candidates with no verdict — what fails the suite until someone reads them."""
    return sorted({r.key for r in rows(paper_ids) if r.is_candidate} - set(_REVIEWED))


def stale_reviews(paper_ids: Iterable[str] | None = None) -> list[str]:
    """Reviewed slots that are no longer candidates — notes to delete."""
    candidates = {r.key for r in rows(paper_ids) if r.is_candidate}
    scope = (
        {k for k in _REVIEWED if k.split(" ")[0] in set(paper_ids)}
        if paper_ids
        else set(_REVIEWED)
    )
    return sorted(scope - candidates)


def report(paper_ids: Iterable[str] | None = None) -> str:
    found = rows(paper_ids)
    total = sum(r.manual_marks for r in found)
    candidates = [r for r in found if r.is_candidate]
    new = [r for r in candidates if r.key not in _REVIEWED]
    hollow = [r for r in candidates if r not in new and _REVIEWED[r.key].hollow]

    def _marks(rs) -> int:
        return sum(r.manual_marks for r in rs)

    def _hollow_marks(rs) -> int:
        return sum(_REVIEWED[r.key].hollow_marks or r.manual_marks for r in rs)

    lines = [
        f"{len(found)} slots declare hand-marked marks, {total} marks in total",
        f"  {len(candidates):>3} slots ({_marks(candidates)} marks) show less "
        f"working in the memo than they pay for",
        f"       of which {_hollow_marks(hollow)} marks confirmed hollow, "
        f"{_marks(new)} unreviewed",
        "",
        f"CONFIRMED HOLLOW — {_hollow_marks(hollow)} of {total} hand-marked marks",
    ]
    for r in sorted(hollow, key=lambda r: (-r.manual_marks, r.key)):
        v = _REVIEWED[r.key]
        lines += [
            f"  {v.hollow_marks or r.manual_marks:>2}m of {r.manual_marks}  "
            f"{r.key}  ({r.problem_id})",
            f"        asks:  {r.instruction[:66]}",
            f"        why:   {v.work}",
            f"        lever: {v.lever}",
        ]
    if new:
        lines += ["", "NEW — UNREVIEWED (someone has to read these):"]
        for r in sorted(new, key=lambda r: (-r.manual_marks, r.key)):
            lines += [
                f"  {r.manual_marks:>2}m  {r.key}  ({r.problem_id})",
                f"        {r.memo_lines} memo line(s), asks: {r.instruction[:70]}",
            ]
    if stale := stale_reviews(paper_ids):
        lines += [
            "",
            "STALE REVIEWS — no longer candidates, delete the notes:",
            *(f"  {key}" for key in stale),
        ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    """``uv run python -m worksheets.audit_hand_marks [paper_id ...]``"""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("paper_id", nargs="*", help="default: every built paper")
    args = parser.parse_args(argv)
    known = {**PAPERS, **DRAFT_PAPERS}
    for pid in args.paper_id:
        if pid not in known:
            parser.error(f"no such paper: {pid}")
    print(report(args.paper_id or None))


if __name__ == "__main__":  # pragma: no cover — the module's own CLI
    main()
