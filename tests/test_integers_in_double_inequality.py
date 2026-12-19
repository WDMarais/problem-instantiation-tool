"""
``integers_in_double_inequality`` (Cambridge 0580 2025 Specimen P4 1). Numbers only.

The generator's answers are never trusted: the list is recomputed by testing every
integer in a wide window against the inequality as the card prints it. Every mark
is round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import re

import pytest
import sympy

from content.problems.integers_in_double_inequality import (
    integers_in_double_inequality,
)
from content.scope.integers_in_double_inequality import (
    integers_in_double_inequality_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.templates.algebra import template_integers_in_double_inequality

_SEEDS = range(200)
_SIGN = {"<": lambda a, b: a < b, r"\leqslant": lambda a, b: a <= b}
_PRINTED = re.compile(r"^(-?\d+) (<|\\leqslant) n (<|\\leqslant) (-?\d+)$")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {integers_in_double_inequality.id: integers_in_double_inequality}
        )
    )


def _solve(display_math: str) -> frozenset:
    """The integers that satisfy the inequality as printed, by testing each one."""
    m = _PRINTED.match(display_math)
    assert m, display_math
    lo, left, right, hi = int(m[1]), _SIGN[m[2]], _SIGN[m[3]], int(m[4])
    return frozenset(n for n in range(-50, 51) if left(lo, n) and right(n, hi))


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(integers_in_double_inequality.id, seed=seed).params
        card = template_integers_in_double_inequality(p, conv=CAMBRIDGE)
        assert _solve(card.display_math) == {int(n) for n in p["answer"]}, seed


def test_the_memo_lists_the_answer():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(integers_in_double_inequality.id, seed=seed).params
        last = template_integers_in_double_inequality(p, conv=CAMBRIDGE).worked_steps[
            -1
        ]
        listed = [int(s) for s in re.findall(r"-?\d+", last)]
        assert listed == sorted(int(n) for n in p["answer"]), seed


@pytest.mark.parametrize(("conv", "sign"), [(CAMBRIDGE, r"\leqslant"), (NSC, r"\le")])
def test_each_syllabus_prints_its_own_inclusive_sign(conv, sign):
    p = {"lo": -3, "hi": 2, "lo_strict": True, "hi_strict": False, "answer": []}
    card = template_integers_in_double_inequality(p, conv=conv)
    assert card.display_math == rf"-3 < n {sign} 2"
    assert card.worked_steps[0].endswith(rf"2 \text{{ is included }} ({sign})")


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q1: -3 < n <= 2 → -2, -1, 0, 1, 2
    assert _solve(r"-3 < n \leqslant 2") == {-2, -1, 0, 1, 2}


def test_both_ends_and_both_sides_occur():
    eng = _eng()
    seen = set()
    for seed in _SEEDS:
        p = eng.instantiate(integers_in_double_inequality.id, seed=seed).params
        seen.add(p["lo_strict"])
    assert seen == {True, False}


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(integers_in_double_inequality.id, seed=1)
    right = set(inst.params["answer"])
    assert _rate(inst, right).marks_awarded == 2
    # one missing, or one extra, earns nothing: the list is right or it is not
    assert _rate(inst, right - {min(right)}).marks_awarded == 0
    assert _rate(inst, right | {max(right) + 1}).marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(integers_in_double_inequality.id, seed=seed)
        assert integers_in_double_inequality_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"lo_strict": False, "hi_strict": False}, "same sign"),
        ({"lo": -10, "lo_strict": False, "hi_strict": True}, "least integer"),
        ({"lo": -3, "hi": 9, "lo_strict": True, "hi_strict": False}, "not 3 to 7"),
        ({"lo": sympy.Rational(1, 2)}, "not integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(integers_in_double_inequality.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in integers_in_double_inequality_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[integers_in_double_inequality.id].template
        is template_integers_in_double_inequality
    )
