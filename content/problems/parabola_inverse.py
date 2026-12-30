"""
First principles and the inverse of y = ax² — ``parabola_inverse`` (2024 Nov P1
8.3, 9 marks).

Printed: f(x) = ax². Asked, on that one stem:

- **first_principles** (8.3.1, 5): f′(x) from the limit definition. The
  difference quotient (3) and its limit (2) are graded, as in
  ``derivative_first_principles``, so the power rule alone earns only the 2;
- **restrict** (8.3.2, 1): how to restrict f's domain so that f⁻¹ is a function.
  Either side of the turning point will do (x ≥ 0 or x ≤ 0, as the memo allows),
  so it is hand-marked;
- **inverse** (8.3.3, 3): f⁻¹ on the branch asked for (f⁻¹ ≤ 0 or f⁻¹ ≥ 0), as
  y = .... Swapping x and y and the ± root are hand-marked lines; the equation is
  graded.

**The method is the model.** The quotient simplified until h cancels, then h → 0;
the two halves either side of x = 0; x = ay², y² = x/a, y = ±√(x/a), and the sign
the branch asks for.

**The draw.** a is a whole number from ±1 to ±9, either sign (so x/a is under the
root with x ≤ 0 or x ≥ 0), and the branch is drawn half and half. The source:
f(x) = −6x², f⁻¹ ≤ 0, so y = −√(−x/6) with x ≤ 0.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import inverse
from content.steps.inverse import X
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = inverse.OPS

COEFFICIENTS = [a for a in range(-9, 10) if a]
BRANCHES = ("le", "ge")


def _asks(r) -> tuple[Ask, ...]:
    """The three asks, each move's results read from ``r`` by name (``None``
    while the generator replays them)."""
    return (
        Ask(
            "first_principles",
            (
                Move("difference_quotient", {"f": "f"}, {"quotient": r["quotient"]}),
                Move(
                    "limit_h0",
                    {"quotient": "quotient"},
                    {"derivative": r["derivative"]},
                ),
            ),
            answers=("quotient", "derivative"),
        ),
        Ask(
            "restrict",
            (Move("halves", {"f": "f"}, {"halves": r["halves"]}),),
            answers=(),
        ),
        Ask(
            "inverse",
            (
                Move("swap_xy", {"f": "f"}, {"swapped": r["swapped"]}),
                Move("y_squared", {"swapped": "swapped"}, {"square": r["square"]}),
                Move("both_roots", {"square": "square"}, {"roots": r["roots"]}),
                Move(
                    "pick_branch",
                    {"roots": "roots", "branch": "branch"},
                    {"inverse": r["inverse"]},
                ),
            ),
            answers=("inverse",),
            givens={"branch": r["branch"]},
        ),
    )


def _givens(p: dict) -> dict:
    return {"f": p["a"] * X**2}


def model(params: dict) -> ProblemModel:
    """The printed f as a problem model: the coefficient a and the branch."""
    return ProblemModel("parabola_inverse", _givens(params), _asks(params))


def solve(drawn: dict) -> dict:
    """The drawn f and branch with every move's result."""
    blank_results = defaultdict(lambda: None, branch=drawn["branch"])
    blank = ProblemModel("parabola_inverse", _givens(drawn), _asks(blank_results))
    return {**drawn, "f": drawn["a"] * X**2, **replay(blank, OPS)}


def _gen(rng: random.Random) -> dict:
    return solve({"a": rng.choice(COEFFICIENTS), "branch": rng.choice(BRANCHES)})


def source_params() -> dict:
    """The source's f (2024 Nov P1 8.3): f(x) = −6x², f⁻¹ ≤ 0."""
    return solve({"a": -6, "branch": "le"})


def _step(kind: str, key: str, part: str, marks: int = 1, **pad: str) -> dict:
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **pad,
    }


parabola_inverse = Problem(
    id="parabola_inverse",
    type_id="parabola_inverse",
    name="First principles and the inverse of y = ax²",
    artifact_type="practice",
    problem_spec=_gen,
    # six answer marks of the 9: the quotient (3) and f′ (2), and f⁻¹ (1); the
    # restriction, the swap and the ± root are hand-marked lines
    verifier_spec=[
        _step(
            "symbolic_equality",
            "quotient",
            "first_principles",
            3,
            pad="expression",
            asks="the difference quotient, simplified",
            letters="xh",
        ),
        _step(
            "symbolic_equality",
            "derivative",
            "first_principles",
            2,
            pad="expression",
            asks="$f'(x)$",
            letters="x",
        ),
        _step(
            "symbolic_equality",
            "inverse",
            "inverse",
            pad="expression",
            asks="$y$",
            letters="x",
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="8.3", marks=9),
)
