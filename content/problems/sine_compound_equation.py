"""
Trigonometry — ``sine_compound_equation`` (2023 Nov P2 Q5.3, 8 marks).

Given cos(A − B) = cos A cos B + sin A sin B:

    derive   deduce sin(A − B) (the source's) or sin(A + B) from it, through
             sin θ = cos(90° − θ) (3)
    general  hence the general solution of an equation whose left side is that
             expansion read backwards, with a° and x (5):

                 sin a°·cos x − cos a°·sin x = sin(a° − x)     (the source's)
                 sin x·cos a° − cos x·sin a° = sin(x − a°)
                 sin a°·cos x + cos a°·sin x = sin(a° + x)

             and whose right side is cos 2x (the source's; = sin(90° − 2x)) or
             sin 2x. sin u = sin v then splits into u = v + k·360° and
             u = 180° − v + k·360°.

Both parts are hand-marked, as the other general solutions are. a runs 1° to 89°,
kept where both families' base angles are whole degrees (as the source's 42° and
−14° are): a new kind of number would be the user's call.
"""

from __future__ import annotations

import random

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (derived formula's sign, a written first?)
LEFTS = ((-1, True), (-1, False), (1, True))
RIGHTS = ("cos", "sin")
N = 2  # the right side's multiple of x


def _right_arg(rhs: str):
    return tr.co_ratio_arg(N) if rhs == "cos" else N * tr.X


def _families(a: int, op: int, a_first: bool, rhs: str) -> tuple:
    u = tr.sine_of_compound(a, op, a_first)
    return tuple(tr.solve_case(c) for c in tr.sine_cases(u, _right_arg(rhs)))


def _whole(a: int, op: int, a_first: bool, rhs: str) -> bool:
    return all(base.is_integer for base, _ in _families(a, op, a_first, rhs))


def params_of(op: int, a_first: bool, rhs: str, a: int) -> dict:
    """sin of the compound angle in a and x equal to cos 2x or sin 2x, solved."""
    u = tr.sine_of_compound(a, op, a_first)
    v = _right_arg(rhs)
    case1, case2 = tr.sine_cases(u, v)
    (base1, period1), (base2, period2) = tr.solve_case(case1), tr.solve_case(case2)
    return {
        "op": op,
        "a_first": a_first,
        "rhs": rhs,
        "a": a,
        "u": u,
        "v": v,
        "case1": case1,
        "case2": case2,
        "base1": base1,
        "period1": period1,
        "base2": base2,
        "period2": period2,
    }


# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    "cos on the right": params_of(-1, True, "cos", 27),
    "sin on the right": params_of(-1, True, "sin", 12),
}


def _gen(rng: random.Random) -> dict:
    op, a_first = rng.choice(LEFTS)
    rhs = rng.choice(RIGHTS)
    a = rng.choice([a for a in range(1, 90) if _whole(a, op, a_first, rhs)])
    return params_of(op, a_first, rhs, a)


sine_compound_equation = Problem(
    id="sine_compound_equation",
    type_id="sine_compound_equation",
    name="Derive sin(A ± B), then a general solution with it",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="5.3", marks=8),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """The left side as one sine, the right as a sine (by the co-ratio when it is
    cos 2x), the two cases of sin u = sin v, and each case's family."""
    rhs_moves = (
        (Move("co_ratio_arg", {"n": "n"}, {"v": p["v"]}),) if p["rhs"] == "cos" else ()
    )
    return ProblemModel(
        problem_id=sine_compound_equation.id,
        givens={
            "a": p["a"],
            "op": p["op"],
            "a_first": p["a_first"],
            "n": N,
            **({} if p["rhs"] == "cos" else {"v": p["v"]}),
        },
        asks=(
            Ask("derive", (), answers=()),  # a derivation: hand-marked
            Ask(
                "general",
                (
                    Move(
                        "sine_of_compound",
                        {"a": "a", "op": "op", "a_first": "a_first"},
                        {"u": p["u"]},
                    ),
                    *rhs_moves,
                    Move(
                        "sine_cases",
                        {"u": "u", "v": "v"},
                        {"case1": p["case1"], "case2": p["case2"]},
                    ),
                    Move(
                        "solve_case",
                        {"lin": "case1"},
                        {"base1": p["base1"], "period1": p["period1"]},
                    ),
                    Move(
                        "solve_case",
                        {"lin": "case2"},
                        {"base2": p["base2"], "period2": p["period2"]},
                    ),
                ),
                answers=(),  # a general solution: hand-marked
            ),
        ),
    )
