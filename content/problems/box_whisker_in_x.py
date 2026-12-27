"""
Statistics — ``box_whisker_in_x``: a box-and-whisker diagram of marks (as a %)
whose minimum, quartiles and median are printed as expressions in x, the maximum
as a number, and the interquartile range is given. Find x, then one of the
five-number values (NSC P2 statistics).

Q₃ − Q₁ = IQR is linear in x: clear the fraction (if a quartile is printed over
2), solve for x, substitute. The asked value is the minimum, the median or the
range (maximum − minimum); it is never Q₁ or Q₃, which sit in the equation.

Each of the four expressions is (c·x + e)/d with c in 1–3, e in −9..9 and d in
{1; 2}; at the drawn x every value is a whole percentage, the five are in order
at least 3 apart (the diagram's labels need the room) inside 0–100, and Q₃ and
Q₁ have different x-coefficients, so the equation has one solution.
"""

from __future__ import annotations

import random

import sympy

from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

x = sympy.Symbol("x")
POSITIONS = ("min", "q1", "median", "q3")
TARGETS = ("min", "median", "range")


def _expr(rng: random.Random) -> tuple[int, int, int]:
    return rng.randint(1, 3), rng.randint(-9, 9), rng.choice((1, 1, 2))


def as_expr(c: int, e: int, d: int) -> sympy.Expr:
    return (c * x + e) / d


def params_of(coeffs: dict, xv: int, maximum: int, target: str) -> dict:
    """The diagram's four expressions ((c, e, d) for (cx + e)/d) at x = xv, its
    maximum, and the value asked for."""
    vals = {pos: (c * xv + e) // d for pos, (c, e, d) in coeffs.items()}
    answer = {
        "min": vals["min"],
        "median": vals["median"],
        "range": maximum - vals["min"],
    }[target]
    return {
        "coeffs": coeffs,
        "x": xv,
        "values": vals,
        "maximum": maximum,
        "iqr": vals["q3"] - vals["q1"],
        "target": target,
        "answer": answer,
    }


_BOX = {"min": (1, -9, 1), "q1": (1, 9, 2), "median": (2, -3, 1), "q3": (2, 8, 1)}
# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    "one of the five": params_of(_BOX, 15, 58, "median"),
    "the range": params_of(_BOX, 15, 58, "range"),
}


def _gen(rng: random.Random) -> dict:
    while True:
        xv = rng.randint(10, 40)
        coeffs = {pos: _expr(rng) for pos in POSITIONS}
        vals = {}
        for pos, (c, e, d) in coeffs.items():
            num = c * xv + e
            if num % d:
                break
            vals[pos] = num // d
        else:
            vs = [vals[p] for p in POSITIONS]
            if vs[0] < 0 or any(b - a < 3 for a, b in zip(vs, vs[1:])):
                continue
            if vs[-1] + 3 > 100:
                continue
            q1c, q3c = coeffs["q1"], coeffs["q3"]
            if sympy.Rational(q1c[0], q1c[2]) == sympy.Rational(q3c[0], q3c[2]):
                continue
            break
    maximum = rng.randint(vals["q3"] + 3, 100)
    return params_of(coeffs, xv, maximum, rng.choice(TARGETS))


box_whisker_in_x = Problem(
    id="box_whisker_in_x",
    type_id="statistics",
    name="Box-and-whisker diagram in x: solve the IQR equation for a value",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "x",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="2.2", marks=3),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """Q₃ − Q₁ = IQR solved for x, then the asked value: the minimum or the median
    at that x, or the maximum less the minimum."""
    e = {pos: as_expr(*p["coeffs"][pos]) for pos in POSITIONS}
    xv, vals = p["x"], p["values"]
    find = {
        "min": (Move("evaluate", {"expr": "min", "at": "x"}, {"answer": p["answer"]}),),
        "median": (
            Move("evaluate", {"expr": "median", "at": "x"}, {"answer": p["answer"]}),
        ),
        "range": (
            Move("evaluate", {"expr": "min", "at": "x"}, {"min_value": vals["min"]}),
            Move(
                "difference",
                {"a": "maximum", "b": "min_value"},
                {"answer": p["answer"]},
            ),
        ),
    }[p["target"]]
    return ProblemModel(
        problem_id=box_whisker_in_x.id,
        givens={**e, "maximum": p["maximum"], "iqr": p["iqr"]},
        asks=(
            Ask(
                "value",
                (
                    Move(
                        "difference",
                        {"a": "q3", "b": "q1"},
                        {"spread": e["q3"] - e["q1"]},
                    ),
                    Move("solve_for_x", {"lhs": "spread", "rhs": "iqr"}, {"x": xv}),
                    *find,
                ),
                answers=("x", "answer"),
            ),
        ),
    )
