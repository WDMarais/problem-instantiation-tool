"""
Logarithms: ``log_find_unknown``: solve for x in log_b k = x, log_b x = c or
log_x k = c, by writing it in exponential form.

2021 November P1 6.1 and 2024 May/June P1 5.2 (2 marks each) ask the third: the base,
from a point on a log graph. Here the equation is given, so it is the definition alone.

**The method.** Exponential form (1, by hand), then x (1). A fraction is not a new
method: any number may stand in any of the three places, and what is left is the laws
of exponents, both sides written as powers of one base (9^x = 27 is 3^(2x) = 3^3).
The model names those moves from ``content.steps.exponents``. For the base, x^c = k
has one positive root, and a base can't be negative.

**The draw.** Which of the three is unknown, equally often, always called x: seeing
which place it is in is the question. 1 in 3 have a c that is a fraction, whichever is
unknown; there the base is a power of a smaller whole number, or 1 over one. Otherwise
c is whole and the base is 2 to 10 or 1/2 to 1/5. Base 10 is printed as "log". b^c and
1/b^c stay within 1000.

c = 0 and c = 1 (log_b 1 = 0, log_b b = 1) come at their natural rate, but not c = 0
with the base unknown: log_x 1 = 0 for every base.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.problems.log_exp_convert import BASES
from content.steps import exponents as powers
from content.steps import logs
from content.steps.exact import exact
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = {**powers.OPS, **logs.OPS}
_ID = "log_find_unknown"
LIMIT = 1000
FRACTION_SHARE = 1 / 3  # of the draws, whichever is unknown

# powers of a smaller whole number, and two of them upside down
_WHOLE = (4, 8, 9, 16, 25, 27, 32, 36, 49, 64, 81, 100, 125)
POWER_BASES = (*_WHOLE, sympy.Rational(1, 4), sympy.Rational(1, 9))

UNKNOWNS = ("value", "argument", "base")
# the unknown → the place in log_base of = value it takes
PLACE = {"value": "value", "argument": "of", "base": "base"}


def exponents(base) -> list[int]:
    """The whole c with b^c no larger than ``LIMIT``, and no smaller than 1/LIMIT."""
    big = max(exact(base), 1 / exact(base))
    top = next(c for c in range(1, 20) if big ** (c + 1) > LIMIT)
    return list(range(-top, top + 1))


def fractions(base) -> list[sympy.Rational]:
    """The c that are not whole with b^c a whole number or one over one, in the same
    range."""
    r, m = powers.as_power(base)
    return [c for n in exponents(r) if (c := sympy.Rational(n, m)).q != 1]


def _gen(rng: random.Random) -> dict:
    unknown = rng.choice(UNKNOWNS)
    if rng.random() < FRACTION_SHARE:
        base = rng.choice(POWER_BASES)
        return drawn(unknown, base, rng.choice(fractions(base)))
    base = rng.choice(BASES)
    c = rng.choice([c for c in exponents(base) if c or unknown != "base"])
    return drawn(unknown, base, c)


def drawn(unknown: str, base, c) -> dict:
    """The params for log_base (base^c) = c with one of the three unknown. Only the two
    printed are kept, and the answer is worked out from them by the model's moves."""
    whole = {"base": exact(base), "of": exact(base) ** exact(c), "value": c}
    printed = {k: v for k, v in whole.items() if k != PLACE[unknown]}
    p = {"unknown": unknown, **printed}
    return {**p, "x": model(p).answers()["x"]}


def _moves(p: dict, r) -> tuple[Move, ...]:
    """The method for what is printed, each move's results read from ``r`` by name."""

    def move(op: str, *names: str, **inputs) -> Move:
        return Move(op, inputs, {n: r[n] for n in names})

    unknown = p["unknown"]
    places = {k: k for k in PLACE.values()} | {PLACE[unknown]: sympy.Symbol("x")}
    form = move("exponential_form", "form", **places)
    if unknown == "value":  # b^x = k: r^(mx) = r^n
        return (
            form,
            move("common_base", "r", "m", "n", base="base", value="of"),
            move("equate", "x", coefficient="m", power="n"),
        )
    whole = exact(p["value"]).q == 1
    if unknown == "argument":  # x = b^c = (r^m)^c
        if whole:
            return form, move("power", "x", base="base", exponent="value")
        return (
            form,
            move("as_power", "r", "m", value="base"),
            move("power_of_power", "x", base="r", inner="m", outer="value"),
        )
    if whole:  # x^c = k
        return form, move("base_of", "x", of="of", value="value")
    return (  # x = k^(1/c) = (r^m)^(1/c)
        form,
        move("undo", "flipped", exponent="value"),
        move("as_power", "r", "m", value="of"),
        move("power_of_power", "x", base="r", inner="m", outer="flipped"),
    )


def model(p: dict) -> ProblemModel:
    """The two printed numbers, then x, worked forwards from them."""
    givens = {k: p[k] for k in PLACE.values() if k != PLACE[p["unknown"]]}

    def built(r) -> ProblemModel:
        return ProblemModel(_ID, givens, (Ask("solve", _moves(p, r), answers=("x",)),))

    return built(replay(built(defaultdict(lambda: None)), OPS))


SCENARIOS = {
    # log_3 81 = 4 has the same moves
    "value": drawn("value", 9, sympy.Rational(1, 2)),
    "argument": drawn("argument", 2, 5),
    "argument_fraction": drawn("argument", 9, sympy.Rational(3, 2)),
    "base": drawn("base", 5, 2),
    "base_fraction": drawn("base", 4, sympy.Rational(3, 2)),
}


log_find_unknown = Problem(
    id=_ID,
    type_id=_ID,
    name="Solve a logarithmic equation with the definition",
    artifact_type="practice",
    problem_spec=_gen,
    # the exponential form's mark is by hand
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "x",
            # the default band of 0.005 would take 2/729 for 1/729; this one still
            # takes 0.00137. No rel_tol: it would let a whole answer be near
            "tolerance": 5e-5,
            "pad": "number",
        }
    ],
)
