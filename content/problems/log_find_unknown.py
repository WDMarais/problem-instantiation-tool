"""
Logarithms: ``log_find_unknown``: solve for x in log_b k = x, log_b x = c or
log_x k = c, by writing it in exponential form.

2021 November P1 6.1 and 2024 May/June P1 5.2 (2 marks each) ask the third: the base,
from a point on a log graph. Here the equation is given, so it is the definition alone.

**The method.** Exponential form (1, by hand), then x (1). For the base, x^c = k has
one positive root, and a base can't be negative.

**The draw.** Which of the three is unknown, equally often, always called x: seeing
which place it is in is the question. The base is 2 to 10 or 1/2 to 1/5, and base 10 is
printed as "log". c is a whole number, and b^c and 1/b^c stay within 1000, except:

- 1 in 5 of the logs asked for are fractions, as log_9 3 = 1/2. That takes a second
  idea, both sides as powers of one base (3^(2x) = 3), so it is kept a small share;
- 1 in 10 of the "log_b x = c" have c = 1/2 or -1/2: a square root.

c = 0 and c = 1 (log_b 1 = 0, log_b b = 1) come at their natural rate, but not c = 0
with the base unknown: log_x 1 = 0 for every base.
"""

from __future__ import annotations

import random

import sympy

from content.problems.log_exp_convert import BASES
from content.steps import logs
from content.steps.exact import exact
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = logs.OPS
_ID = "log_find_unknown"
LIMIT = 1000
FRACTION_SHARE = 1 / 5  # of the draws with the log unknown
ROOT_SHARE = 1 / 10  # of the draws with log_b x = c

# powers of a smaller whole number, and two of them upside down
_WHOLE = (4, 8, 9, 16, 25, 27, 32, 36, 49, 64, 81, 100, 125)
POWER_BASES = (*_WHOLE, sympy.Rational(1, 4), sympy.Rational(1, 9))
SQUARE_BASES = tuple(b for b in POWER_BASES if sympy.sqrt(b).is_Rational)
HALVES = (sympy.Rational(1, 2), sympy.Rational(-1, 2))

# the unknown ("fraction": the log, when it is not whole) → its op, and the two
# printed numbers the op takes
_MOVES = {
    "value": ("value", {"base": "base", "of": "of"}),
    "fraction": ("value_by_base", {"base": "base", "of": "of"}),
    "argument": ("argument", {"base": "base", "value": "value"}),
    "base": ("base_of", {"of": "of", "value": "value"}),
}
UNKNOWNS = ("value", "argument", "base")


def exponents(base) -> list[int]:
    """The whole c with b^c no larger than ``LIMIT``, and no smaller than 1/LIMIT."""
    big = max(exact(base), 1 / exact(base))
    top = next(c for c in range(1, 20) if big ** (c + 1) > LIMIT)
    return list(range(-top, top + 1))


def fractions(base) -> list[sympy.Rational]:
    """The c that are not whole with b^c a whole number or one over one, in the same
    range."""
    r, m, _ = logs.common_base(base, base)
    logs_ = [sympy.Rational(n, m) for n in exponents(r)]
    return [c for c in logs_ if c.q != 1]


def _gen(rng: random.Random) -> dict:
    unknown = rng.choice(UNKNOWNS)
    if unknown == "value" and rng.random() < FRACTION_SHARE:
        base = rng.choice(POWER_BASES)
        return drawn(unknown, base, rng.choice(fractions(base)))
    if unknown == "argument" and rng.random() < ROOT_SHARE:
        return drawn(unknown, rng.choice(SQUARE_BASES), rng.choice(HALVES))
    base = rng.choice(BASES)
    c = rng.choice([c for c in exponents(base) if c or unknown != "base"])
    return drawn(unknown, base, c)


def _kind(p: dict) -> str:
    """The key in ``_MOVES`` for these params."""
    if p["unknown"] == "value" and not logs.has_whole_log(p["base"], p["of"]):
        return "fraction"
    return p["unknown"]


def drawn(unknown: str, base, c) -> dict:
    """The params for log_base (base^c) = c with one of the three unknown. Only the two
    printed are kept, and the answer is worked out from them by the model's own move."""
    whole = {"base": exact(base), "of": exact(base) ** exact(c), "value": c}
    p = {"unknown": unknown, **{k: v for k, v in whole.items() if k != unknown}}
    if unknown == "argument":
        del p["of"]
    return {**p, **replay(ProblemModel(_ID, _givens(p), _asks(p, {})), OPS)}


def _givens(p: dict) -> dict:
    return {name: p[name] for name in _MOVES[_kind(p)][1].values()}


def _asks(p: dict, r: dict) -> tuple[Ask, ...]:
    op, inputs = _MOVES[_kind(p)]
    return (Ask("solve", (Move(op, inputs, {"x": r.get("x")}),), answers=("x",)),)


def model(p: dict) -> ProblemModel:
    """The two printed numbers, then x."""
    return ProblemModel(_ID, _givens(p), _asks(p, p))


SCENARIOS = {
    "value": drawn("value", 3, 4),
    "fraction": drawn("value", 9, sympy.Rational(1, 2)),
    "argument": drawn("argument", 2, 5),
    "root": drawn("argument", 9, sympy.Rational(1, 2)),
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
