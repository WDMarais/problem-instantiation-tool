"""
Probability — ``two_way_independent_cell`` (2025 November P1 11.1, 6 marks).

Printed: a two-way table of a survey, two groups (rows) by two choices
(columns), with totals. The second group's two counts and the grand total N are
printed; the other cells and totals are letters:

                 choice 1   choice 2   total
    group 1         a          b         c
    group 2         m₁         m₂        f
    total           e          d         N

Asked:

    show   group 2 and choice 1 are independent: show that e = (printed)      (3)
    joint  the probability that a member chosen at random from the whole
           survey is in group 1 and made choice 2                             (3)

**The method.** P(group 2 and choice 1) = P(group 2) × P(choice 1), so
m₁/N = (f/N)(e/N) with f = m₁ + m₂, and e = m₁N/f. Then d = N − e,
b = d − m₂ (or c = N − f, b = c − a) and the probability is b/N.

**The draw (backward, from independence).** N from 60 to 300; the group-2 total
f and the choice-1 total e each from a fifth to four fifths of N, kept when
m₁ = fe/N is whole (an independent table's cells are row total × column total
÷ N). Rejected, as ill-posed: any cell under 1, where the "survey" has an empty
group or choice and independence says nothing. The source: N = 210, m₁ = 36,
m₂ = 54 (f = 90), e = 84; d = 126, b = 72, 72/210 = 12/35.

Engine-graded: P(group 2 and choice 1) and P(group 2) (the product rule
hand-marked); b and the probability (the first total, d or c, hand-marked, since
the memo takes either).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

TOTALS = range(60, 301)

# Display only. Each: the stem, the two groups (rows), the two choices (columns).
CONTEXTS: tuple[dict, ...] = (
    {
        "stem": "Learners at a school were asked which of two cold drinks they "
        "prefer. The results are shown in the table below.",
        "rows": ("Female", "Male"),
        "cols": ("Juice", "Energy drink"),
        "row_noun": ("female", "male"),
        "col_noun": ("prefers juice", "prefers energy drinks"),
    },
    {
        "stem": "Grade 11 and Grade 12 learners were asked how they usually get to "
        "school. The results are shown in the table below.",
        "rows": ("Grade 11", "Grade 12"),
        "cols": ("Walk", "Taxi"),
        "row_noun": ("in Grade 11", "in Grade 12"),
        "col_noun": ("walks to school", "takes a taxi to school"),
    },
)


class NoIndependentTableError(ValueError):
    """No group total and choice total give whole cells for this N."""


def solve(drawn: dict) -> dict:
    """The drawn table with every answer."""
    total, f, e = drawn["total"], drawn["row2"], drawn["col1"]
    m1 = sympy.Rational(f * e, total)
    if m1.q != 1:
        raise NoIndependentTableError(f"f e / N = {m1}")
    m1 = int(m1)
    m2 = f - m1
    d = total - e
    a, b, c = e - m1, d - m2, total - f
    return {
        **drawn,
        "m1": m1,
        "m2": m2,
        "a": a,
        "b": b,
        "c": c,
        "d": d,
        "p_joint": sympy.Rational(m1, total),
        "p_row": sympy.Rational(f, total),
        "p_answer": sympy.Rational(b, total),
    }


def _tables(total: int) -> list[tuple[int, int]]:
    """Every (f, e) with whole cells, each at least 1."""
    low, high = -(-total // 5), 4 * total // 5
    out = []
    for f in range(low, high + 1):
        for e in range(low, high + 1):
            if f * e % total:
                continue
            m1 = f * e // total
            cells = (m1, f - m1, e - m1, total - f - e + m1)
            if min(cells) >= 1:
                out.append((f, e))
    return out


def _gen(rng: random.Random) -> dict:
    while True:
        total = rng.choice(TOTALS)
        options = _tables(total)
        if options:
            break  # else no whole independent table for this N (a prime, say)
    f, e = rng.choice(options)
    return solve(
        {
            "context": rng.randrange(len(CONTEXTS)),
            "total": total,
            "row2": f,
            "col1": e,
        }
    )


def source_params() -> dict:
    """The source's table (2025 Nov P1 11.1): N = 210, f = 90, e = 84."""
    return solve({"context": 0, "total": 210, "row2": 90, "col1": 84})


def _step(key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
    }


two_way_independent_cell = Problem(
    id="two_way_independent_cell",
    type_id="two_way_independent_cell",
    name="A two-way table with independent events: a missing total, then a probability",
    artifact_type="practice",
    problem_spec=_gen,
    # four answer marks of the 6; the product rule and the first total by hand
    verifier_spec=[
        _step("p_joint", "show"),
        _step("p_row", "show"),
        _step("b", "joint"),
        _step("p_answer", "joint"),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="11.1", marks=6),
)
