"""
Logarithms: ``log_find_unknown``: solve for x in log_b k = x, log_b x = c or
log_x k = c, by writing it in exponential form.

2021 November P1 6.1 and 2024 May/June P1 5.2 (2 marks each) ask the third: the base,
from a point on a log graph. Here the equation is given, so it is the definition alone.

**The method.** Exponential form (1, by hand), then x (1). For the base, x^c = k has
one positive root, and a base can't be negative.

**The draw.** Which of the three is unknown, equally often, always called x: seeing
which place it is in is the question. The base is 2 to 10 or 1/2 to 1/5, and base 10 is
printed as "log". c is a whole number, and b^c and 1/b^c stay within 1000. c = 0 and
c = 1 (log_b 1 = 0, log_b b = 1) come at their natural rate, but not c = 0 with the
base unknown: log_x 1 = 0 for every base.
"""

from __future__ import annotations

import random

from content.problems.log_exp_convert import BASES
from content.steps import logs
from content.steps.exact import exact
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = logs.OPS
_ID = "log_find_unknown"
LIMIT = 1000

# the unknown → its op, and the two printed numbers the op takes
_MOVES = {
    "value": ("value", {"base": "base", "of": "of"}),
    "argument": ("argument", {"base": "base", "value": "value"}),
    "base": ("base_of", {"of": "of", "value": "value"}),
}


def exponents(base) -> list[int]:
    """The whole c with b^c no larger than ``LIMIT``, and no smaller than 1/LIMIT."""
    big = max(exact(base), 1 / exact(base))
    top = next(c for c in range(1, 20) if big ** (c + 1) > LIMIT)
    return list(range(-top, top + 1))


def _gen(rng: random.Random) -> dict:
    unknown, base = rng.choice(tuple(_MOVES)), rng.choice(BASES)
    c = rng.choice([c for c in exponents(base) if c or unknown != "base"])
    return drawn(unknown, base, c)


def drawn(unknown: str, base, c: int) -> dict:
    """The params for log_base (base^c) = c with one of the three unknown. Only the two
    printed are kept, and the answer is worked out from them by the model's own move."""
    whole = {"base": exact(base), "of": exact(base) ** c, "value": c}
    p = {"unknown": unknown, **{k: v for k, v in whole.items() if k != unknown}}
    if unknown == "argument":
        del p["of"]
    return {**p, **replay(ProblemModel(_ID, _givens(p), _asks(unknown, {})), OPS)}


def _givens(p: dict) -> dict:
    return {name: p[name] for name in _MOVES[p["unknown"]][1].values()}


def _asks(unknown: str, r: dict) -> tuple[Ask, ...]:
    op, inputs = _MOVES[unknown]
    return (Ask("solve", (Move(op, inputs, {"x": r.get("x")}),), answers=("x",)),)


def model(p: dict) -> ProblemModel:
    """The two printed numbers, then x."""
    return ProblemModel(_ID, _givens(p), _asks(p["unknown"], p))


SCENARIOS = {
    "value": drawn("value", 3, 4),
    "argument": drawn("argument", 2, 5),
    "base": drawn("base", 5, 2),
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
