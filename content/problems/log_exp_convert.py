"""
Logarithms: ``log_exp_convert``: write y = b^x with x the subject, or y = log_b x with x
the subject: the definition of a logarithm, once each way.

The equation is in two letters, so the answer has to be written in the other form: with
numbers, log_3 81 could be answered "4". It is also the last line of finding an inverse,
after the swap.

**The draw.** Which form is printed, equally often. The base: 2 to 10, or 1/2 to 1/5
(CAPS takes both 0 < b < 1 and b > 1); base 10 is printed as "log", as the exam does.
The letters: x and y either way round, or another pair, since the definition is about
places and not about x. Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from content.steps import logs
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = logs.OPS
_ID = "log_exp_convert"

BASES = (*range(2, 11), *(sympy.Rational(1, q) for q in range(2, 6)))
# (the subject of the printed equation, the letter to make the subject)
LETTERS = (("y", "x"), ("x", "y"), ("k", "m"), ("t", "p"))
# what is printed → the op that reads it the other way
_OP = {"power": "to_log", "log": "to_power"}


def _gen(rng: random.Random) -> dict:
    return drawn(rng.choice(tuple(_OP)), rng.choice(BASES), *rng.choice(LETTERS))


def drawn(shown: str, base, given: str, wanted: str) -> dict:
    """The params for given = base^wanted (``shown`` "power") or given = log_base wanted
    ("log"), the answer worked out by the model's own move."""
    p = {"shown": shown, "base": base, "given": given, "wanted": wanted}
    return {**p, **replay(ProblemModel(_ID, _givens(p), _asks(shown, {})), OPS)}


def _givens(p: dict) -> dict:
    return {"base": p["base"], "given": p["given"]}


def _asks(shown: str, r: dict) -> tuple[Ask, ...]:
    move = Move(
        _OP[shown], {"base": "base", "letter": "given"}, {"answer": r.get("answer")}
    )
    return (Ask("convert", (move,), answers=("answer",)),)


def model(p: dict) -> ProblemModel:
    """The printed equation, then its other letter as the subject."""
    return ProblemModel(_ID, _givens(p), _asks(p["shown"], p))


SCENARIOS = {
    "power": drawn("power", 3, "y", "x"),
    "log": drawn("log", 2, "y", "x"),
}


log_exp_convert = Problem(
    id=_ID,
    type_id=_ID,
    name="Change between exponential and logarithmic form",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
            # the same pad whichever way round it is asked
            "pad": "log",
        }
    ],
)
