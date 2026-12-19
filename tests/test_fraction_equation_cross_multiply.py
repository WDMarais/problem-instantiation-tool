"""
``fraction_equation_cross_multiply`` (Cambridge 0580 2025 Specimen P4 18). Numbers
only.

The generator's answers are never trusted: the card's printed equation is read back
into SymPy and solved there, and every memo line must read back to an equation with
that one solution and no fraction in the letter. Every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways.
"""

import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.fraction_equation_cross_multiply import (
    fraction_equation_cross_multiply,
)
from content.scope.fraction_equation_cross_multiply import (
    fraction_equation_cross_multiply_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.algebra import template_fraction_equation_cross_multiply

_SEEDS = range(200)
_READ = (*standard_transformations, implicit_multiplication_application)
_DFRAC = re.compile(r"\\dfrac\{([^{}]*)\}\{([^{}]*)\}")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {fraction_equation_cross_multiply.id: fraction_equation_cross_multiply}
        )
    )


def _read(tex: str, letter: str) -> sympy.Expr:
    """One printed expression (``\\dfrac``, ``\\times`` and brackets) into SymPy."""
    tex = _DFRAC.sub(r"((\1)/(\2))", tex).replace(r"\times", "*")
    assert "\\" not in tex and "{" not in tex, tex
    v = sympy.Symbol(letter)
    return parse_expr(tex, local_dict={letter: v}, transformations=_READ)


def _equation(line: str, letter: str) -> tuple[sympy.Expr, sympy.Expr]:
    line = re.sub(r"\\quad \\text\{.*\}$", "", line).strip()
    left, right = line.split("=")
    return _read(left, letter), _read(right, letter)


def _card(p):
    return template_fraction_equation_cross_multiply(p, conv=CAMBRIDGE)


def _solve(p, line=None):
    """The solutions of a printed equation (the question's, by default)."""
    v = sympy.Symbol(p["letter"])
    left, right = _equation(line or _card(p).display_math, p["letter"])
    return tuple(sympy.solve(sympy.Eq(left, right), v))


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(fraction_equation_cross_multiply.id, seed=seed).params
        assert _solve(p) == (p["answer"],), seed


def test_every_memo_line_is_a_fraction_free_equation_with_the_same_solution():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(fraction_equation_cross_multiply.id, seed=seed).params
        v = sympy.Symbol(p["letter"])
        for line in _card(p).worked_steps:
            left, right = _equation(line, p["letter"])
            for side in (left, right):
                assert sympy.fraction(sympy.together(side))[1].free_symbols == set()
            assert sympy.solve(sympy.Eq(left, right), v) == [p["answer"]], (seed, line)
        # the last line is the letter alone
        assert _card(p).worked_steps[-1].startswith(f"{p['letter']} = "), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q18: 3y/(2y − 1) = 3/4 → 12y = 6y − 3, y = −1/2
    p = {"letter": "y", "a": 3, "b": 2, "c": -1, "p": 3, "q": 4}
    p["answer"] = sympy.Rational(-1, 2)
    card = _card(p)
    assert card.display_math == r"\dfrac{3y}{2y - 1} = \dfrac{3}{4}"
    assert card.worked_steps[1] == "12y = 6y - 3"
    assert card.worked_steps[-1] == r"y = -\dfrac{1}{2}"
    assert _solve(p) == (p["answer"],)


def test_a_whole_answer_and_a_unit_coefficient_print_plainly():
    # 2x/(3x + 4) = 1/2: 4x = 3x + 4, so x = 4 with no division line
    p = {"letter": "x", "a": 2, "b": 3, "c": 4, "p": 1, "q": 2, "answer": 4}
    steps = _card(p).worked_steps
    assert steps[0].startswith(r"2 \times 2x = 3x + 4")
    assert steps[-1] == "x = 4"


def test_signs_and_whole_answers_occur_at_their_natural_rate():
    eng = _eng()
    signs, whole = set(), False
    for seed in _SEEDS:
        p = eng.instantiate(fraction_equation_cross_multiply.id, seed=seed).params
        signs.add(p["answer"] > 0)
        whole |= p["answer"].q == 1
    assert signs == {True, False}
    assert whole


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(fraction_equation_cross_multiply.id, seed=2)
    ans = inst.params["answer"]
    # a correct Cambridge answer earns all three marks
    assert _rate(inst, f"{ans.p}/{ans.q}").marks_awarded == 3
    # the value as a decimal scores too ("oe")
    assert _rate(inst, str(float(ans))).marks_awarded == 3
    assert _rate(inst, f"{ans.p + 1}/{ans.q}").marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(fraction_equation_cross_multiply.id, seed=seed)
        assert fraction_equation_cross_multiply_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"a": 1}, "a = 1"),
        ({"b": 10}, "b = 10"),
        ({"c": 0}, "c = 0"),
        ({"p": 5, "q": 4}, "not proper"),
        ({"p": 2, "q": 4}, "lowest terms"),
        ({"a": 2, "b": 6, "p": 1, "q": 3}, "the letter cancels"),
        ({"c": sympy.Rational(1, 2)}, "not integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(fraction_equation_cross_multiply.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in fraction_equation_cross_multiply_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[fraction_equation_cross_multiply.id].template
        is template_fraction_equation_cross_multiply
    )
