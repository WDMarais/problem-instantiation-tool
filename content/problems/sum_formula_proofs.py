"""
Sequences & series: the proofs of the two sum formulas, ``arith_sum_proof`` and
``geo_sum_proof``. CAPS (Grade 12, Term 1) and the DBE's teaching plan list "derivation
and application" of both.

**Arithmetic.** Write Sₙ forwards and backwards and add: n pairs, each a + l, so
2Sₙ = n(a + l). The formula is drawn as n/2 [2a + (n − 1)d] or n/2 (a + l); the plan
lists both.

**Geometric.** Write Sₙ and r·Sₙ and subtract: every term but two cancels. Drawn as
a(rⁿ − 1)/(r − 1), from rSₙ − Sₙ, or a(1 − rⁿ)/(1 − r), from Sₙ − rSₙ.

Nothing else varies: it is one proof each. Wholly hand-marked, as every mark is a line
of the method. The models hold the lines with something to work out (a pair's sum, what
the subtraction leaves, the formula), so a next-line item can ask those.
"""

from __future__ import annotations

import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS
a, d, last, n, r = sympy.symbols("a d l n r")
ARITH_FORMS = ("with_d", "with_last")
GEO_FORMS = ("r_minus_1", "1_minus_r")
# with l given, there is no last term to work out
ARITH_SCENARIOS = {form: {"form": form} for form in ARITH_FORMS}


def _filled(problem_id: str, givens: dict, moves) -> ProblemModel:
    """The proof's model, its results replayed from the givens: nothing is drawn but
    the form."""

    def built(got: dict) -> ProblemModel:
        ask = Ask(
            "proof",
            tuple(
                Move(op, inputs, {name: got.get(name)}) for op, inputs, name in moves
            ),
            answers=("S_n",),
        )
        return ProblemModel(problem_id, givens, (ask,))

    return built(replay(built({}), OPS))


def arith_model(p: dict) -> ProblemModel:
    """The last term, one pair's sum, n pairs, and half of that."""
    known = {"a": a, "n": n}
    if p["form"] == "with_last":
        givens, moves = known | {"last": last}, []
    else:
        givens = known | {"d": d}
        moves = [("arith_term", {"a": "a", "d": "d", "k": "n"}, "last")]
    return _filled(
        "arith_sum_proof",
        givens,
        [
            *moves,
            ("pair_sum", {"first": "a", "last": "last"}, "pair"),
            ("all_pairs", {"pair": "pair", "k": "n"}, "twice_S_n"),
            ("half_of", {"twice": "twice_S_n"}, "S_n"),
        ],
    )


def geo_model(p: dict) -> ProblemModel:
    """r times the last term, what the subtraction leaves, and the division."""
    return _filled(
        "geo_sum_proof",
        {"a": a, "r": r, "n": n, "last": a * r ** (n - 1), "form": p["form"]},
        [
            ("times_ratio", {"term": "last", "r": "r"}, "beyond"),
            (
                "shifted_difference",
                {"a": "a", "beyond": "beyond", "form": "form"},
                "left",
            ),
            ("divide_out", {"left": "left", "r": "r", "form": "form"}, "S_n"),
        ],
    )


def _proof(problem_id: str, type_id: str, name: str, forms) -> Problem:
    def gen(rng: random.Random) -> dict:
        return {"form": rng.choice(forms)}

    return Problem(
        id=problem_id,
        type_id=type_id,
        name=name,
        artifact_type="practice",
        problem_spec=gen,
        verifier_spec=[],
    )


arith_sum_proof = _proof(
    "arith_sum_proof",
    "arithmetic_series",
    "Prove the formula for the sum of an arithmetic series",
    ARITH_FORMS,
)
geo_sum_proof = _proof(
    "geo_sum_proof",
    "geometric_series",
    "Prove the formula for the sum of a geometric series",
    GEO_FORMS,
)
