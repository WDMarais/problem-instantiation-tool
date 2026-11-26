"""
Sequences & series — ``quad_pattern_context_max`` (2025 November P1 Q3, 10 marks).

Printed: a quantity measured at the end of each of the first three steps (a
depth each second, visitors each day), said to form a quadratic pattern. Asked, in
the source's order:

    next     the value at step p, a couple of steps past the table             (2)
    general  show that Tₙ = an² + bn + c (printed)                             (3)
    max      the largest value the quantity reaches                            (3)
    again    when one of the table's values comes round a second time          (2)

**The method.** First differences, a constant second difference 2a, carried on
to step p. 2a, 3a + b = T₂ − T₁ and a + b + c = T₁ for Tₙ. The maximum is at
n = −b/(2a), the turning point of the pattern, and is T there. A value Tᵢ comes
round again symmetrically about that n: (n + i)/2 = −b/(2a), so n = 2v − i.

**The draw (backward, from the turning point).** a from −1 to −3 (a maximum, as
the contexts ask; a whole a, since a = −½ cannot keep every term whole). The
turning step v from 4 to 30, whole so the memo's n = −b/(2a) lands on a term and
the table's three values all rise towards it; b = −2av. c from −20 to 20; rejected
when T₁ ≤ 0 (a depth or a count must be positive, and every later term up to
2v − 1 is at least T₁). p from 4 to 6 and i from 1 to 3. The source: a = −1,
v = 19, c = −1 (36; 71; 104), p = 5: 164; the maximum 360 at n = 19; 104 again at
n = 35.

Engine-graded: T_p (1), the turning n and the maximum (2), the second n (1).
Hand-marked: the first differences (1), the whole show-that (3), the n = −b/2a
method (1) and the symmetry or equation set-up (1).
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# Display only. Each: the stem, the table's headings, a step's phrase, how the
# value, the maximum and the second time are asked.
CONTEXTS: tuple[dict[str, str], ...] = (
    {
        "stem": "A torpedo dives and then rises again. Its depth below sea level, "
        "in metres, at the end of each second forms a quadratic pattern.",
        "col": r"\text{Second}",
        "head": r"\text{Depth (m)}",
        "at": "at the end of second {n}",
        "noun": "the depth of the torpedo",
        "unit": " m",
        "max": "the greatest depth the torpedo reaches",
        "again": "After how many seconds is the torpedo {value} m below sea level "
        "for the second time?",
    },
    {
        "stem": "The number of visitors to a pop-up market on each day it is open "
        "forms a quadratic pattern.",
        "col": r"\text{Day}",
        "head": r"\text{Visitors}",
        "at": "on day {n}",
        "noun": "the number of visitors",
        "unit": " visitors",
        "max": "the largest number of visitors on one day",
        "again": "On which day are there {value} visitors for the second time?",
    },
)


def _gen(rng: random.Random) -> dict:
    while True:
        a = rng.choice((-1, -2, -3))
        v = rng.randint(4, 30)
        b = -2 * a * v
        c = rng.randint(-20, 20)
        if a + b + c > 0:
            break  # else the first value is not a positive depth or count
    p = rng.randint(4, 6)
    i = rng.randint(1, 3)

    def term(n: int) -> int:
        return a * n * n + b * n + c

    return {
        "context": rng.randrange(len(CONTEXTS)),
        "a": a,
        "b": b,
        "c": c,
        "terms": [term(n) for n in (1, 2, 3)],
        "p": p,
        "next": term(p),
        "n_max": v,
        "max": term(v),
        "i": i,
        "again": 2 * v - i,
    }


def _step(key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
    }


quad_pattern_context_max = Problem(
    id="quad_pattern_context_max",
    type_id="quad_pattern_context_max",
    name="A quadratic pattern in context: the next term, Tn, the maximum, a value's "
    "second time",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("next", "next"),
        _step("n_max", "max"),
        _step("max", "max"),
        _step("again", "again"),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="3", marks=10),
)
