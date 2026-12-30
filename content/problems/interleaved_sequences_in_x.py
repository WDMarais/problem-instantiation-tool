"""
Sequences & series: ``interleaved_sequences_in_x`` (2023 May/June P1 2.2, 13 marks): one
sequence whose odd places are an arithmetic sequence in x and whose even places are a
geometric sequence of numbers.

Printed: the first six terms, x; 1/3; 2x; 1/9; 3x; 1/27 in the source's numbers. Asked:

    next      the next two terms                                                (2)
    general   the general term of the terms in x                                (2)
    far_term  a term far along, in an even place                                (3)
    x         x, from the sum of the first N terms                              (6)

**The method.** Split the places. Place 2j is the j-th term of the geometric sequence;
of the first N = 2m + 1 terms, m + 1 are in x and m are numbers, so N terms add to an
arithmetic sum in x plus a geometric sum.

**The draw.** The terms in x have coefficients c, c + e, c + 2e with c and e from 1 to
4; the numbers start at 1/q with ratio 1/q, q from 2 to 5. The far place is 2j, j from 8
to 15; m from 5 to 12. x is a whole number or a half from ½ to 10, and the sum is given
to two decimal places, as the source's is rounded: the geometric sum is a long fraction.
The rounding moves x by less than 0,001, so x to one decimal place is the x drawn. The
source: c = e = 1, q = 3, j = 13, m = 10, x = ½.

Engine-graded: both next terms (2), the general term (2), the place, the ratio and the
far term (3); the two counts, the two sums and x (5). Hand-marked: the equation (1).
"""

from __future__ import annotations

import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_ID = "interleaved_sequences_in_x"
x = sequences.pattern_x


def _asks(r: dict) -> tuple[Ask, ...]:
    def move(op: str, inputs: dict, *names: str) -> Move:
        return Move(op, inputs, {name: r.get(name) for name in names})

    split = move(
        "split_places",
        {"terms": "terms"},
        "in_x",
        "numbers",
        "a_x",
        "a_num",
        "second_num",
    )
    difference = move("common_difference", {"terms": "in_x"}, "d")
    ratio = move("ratio_of", {"first": "a_num", "second": "second_num"}, "r")
    return (
        Ask(
            "next",
            (
                split,
                difference,
                ratio,
                move("arith_term", {"a": "a_x", "d": "d", "k": 4}, "next_x"),
                move("geo_term", {"a": "a_num", "r": "r", "k": 4}, "next_num"),
            ),
            answers=("next_x", "next_num"),
        ),
        Ask(
            "general",
            (
                split,
                difference,
                move("arith_general_term", {"a": "a_x", "d": "d"}, "T_n"),
            ),
            answers=("T_n",),
        ),
        Ask(
            "far_term",
            (
                split,
                move("place_among_even", {"place": "place"}, "j"),
                ratio,
                move("geo_term", {"a": "a_num", "r": "r", "k": "j"}, "far"),
            ),
            answers=("j", "r", "far"),
        ),
        Ask(
            "x",
            (
                split,
                move("count_places", {"places": "N"}, "n_x", "n_num"),
                difference,
                ratio,
                move("arith_sum", {"a": "a_x", "d": "d", "k": "n_x"}, "sum_x"),
                move("geo_sum", {"a": "a_num", "r": "r", "k": "n_num"}, "sum_num"),
                move(
                    "x_from_total",
                    {"in_x": "sum_x", "number": "sum_num", "total": "total"},
                    "x",
                ),
            ),
            answers=("n_x", "n_num", "sum_x", "sum_num", "x"),
        ),
    )


def _givens(p: dict) -> dict:
    return {k: p[k] for k in ("terms", "place", "N", "total")}


def drawn(c: int, e: int, q: int, j: int, m: int, value) -> dict:
    """The params for x = value, the answers worked out by the model's own moves."""
    r = sympy.Rational(1, q)
    in_x = [(c + i * e) * x for i in range(3)]
    terms = tuple(t for i in range(3) for t in (in_x[i], r ** (i + 1)))
    exact = sum((c + i * e) * value for i in range(m + 1)) + sum(
        r ** (i + 1) for i in range(m)
    )
    total = sympy.Rational(sympy.floor(exact * 100 + sympy.Rational(1, 2)), 100)
    p = {"c": c, "e": e, "q": q, "terms": terms, "place": 2 * j, "N": 2 * m + 1}
    p["total"] = total
    return {**p, **replay(ProblemModel(_ID, _givens(p), _asks({})), OPS)}


def model(p: dict) -> ProblemModel:
    """The six printed terms, the far place, N and its sum; one ask per part."""
    return ProblemModel(_ID, _givens(p), _asks(p))


def _gen(rng: random.Random) -> dict:
    return drawn(
        c=rng.randint(1, 4),
        e=rng.randint(1, 4),
        q=rng.randint(2, 5),
        j=rng.randint(8, 15),
        m=rng.randint(5, 12),
        value=sympy.Rational(rng.randint(1, 20), 2),
    )


def _step(key: str, part: str, marks: int = 1, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        "rel_tol": 1e-9,  # a decimal is right to 0,005, however large
        **extra,
    }


interleaved_sequences_in_x = Problem(
    id=_ID,
    type_id=_ID,
    name="An arithmetic sequence in x and a geometric sequence, taken in turn",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("next_x", "next", pad="expression", asks="the next term"),
        # often smaller than the 0,005 a decimal is allowed: three figures instead
        _step("next_num", "next", pad="number", asks="the term after that")
        | {"tolerance": 1e-6, "rel_tol": 5e-3},
        _step("T_n", "general", 2, pad="expression"),
        _step("j", "far_term", pad="number", asks="its place among the numbers"),
        _step("r", "far_term", pad="number", asks="$r$"),
        # (1/q)^j is smaller than the 0,005 a decimal is allowed
        _step("far", "far_term", pad="expression", items=40, asks="the term")
        | {"require_exact_form": True},
        _step("n_x", "x", pad="number", asks="how many terms have $x$"),
        _step("n_num", "x", pad="number", asks="how many are numbers"),
        _step("sum_x", "x", pad="expression", asks="the sum of the terms with $x$"),
        _step("sum_num", "x", pad="number", asks="the sum of the numbers"),
        _step("x", "x", pad="number", asks="$x$"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 May/June P1", question="2.2", marks=13),
)
