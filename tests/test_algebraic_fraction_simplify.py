"""
``algebraic_fraction_simplify`` (Cambridge 0580 2025 Specimen P4 21). Numbers only.

The generator's answers are never trusted: the card's printed fraction is read back
into SymPy and cancelled there; the answer must equal it with no common factor left,
and every expression on every memo line must read back to the printed top, bottom
or fraction. Every mark is round-tripped through the verifier, and the F1 predicate
is exercised both ways.
"""

import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.algebraic_fraction_simplify import algebraic_fraction_simplify
from content.scope.algebraic_fraction_simplify import (
    algebraic_fraction_simplify_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.algebra import template_algebraic_fraction_simplify

_SEEDS = range(200)
_READ = (*standard_transformations, implicit_multiplication_application)
_DFRAC = re.compile(
    r"\\dfrac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}"
)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {algebraic_fraction_simplify.id: algebraic_fraction_simplify}
        )
    )


def _read(tex: str, letter: str) -> sympy.Expr:
    """One printed expression (``\\dfrac``, ``^{2}`` and brackets) read into SymPy."""
    tex = _DFRAC.sub(r"((\1)/(\2))", tex)
    tex = re.sub(r"\^\{(\d+)\}", r"**\1", tex)
    assert "\\" not in tex and "{" not in tex, tex
    v = sympy.Symbol(letter)
    return parse_expr(tex, local_dict={letter: v}, transformations=_READ)


def _sides(line: str, letter: str) -> list[sympy.Expr]:
    """Every expression in a memo line's chain of equalities."""
    line = re.sub(r"\\quad \\text\{.*\}$", "", line).strip()
    return [_read(part.strip(), letter) for part in line.split("=") if part.strip()]


def _card(p):
    return template_algebraic_fraction_simplify(p, conv=CAMBRIDGE)


def _printed(p):
    m = re.fullmatch(_DFRAC, _card(p).display_math)
    assert m, _card(p).display_math
    return _read(m[1], p["letter"]), _read(m[2], p["letter"])


def test_every_answer_matches_an_independent_cancelling():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(algebraic_fraction_simplify.id, seed=seed).params
        top, bottom = _printed(p)
        assert sympy.simplify(p["answer"] - top / bottom) == 0, seed
        n, d = sympy.fraction(sympy.together(p["answer"]))
        assert sympy.gcd(n, d) == 1, seed
        # the answer's bottom is linear: one bracket of the two cancelled
        assert sympy.degree(d, sympy.Symbol(p["letter"])) == 1, seed


def test_every_memo_line_reads_back_to_the_printed_fraction():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(algebraic_fraction_simplify.id, seed=seed).params
        top, bottom = _printed(p)
        steps = _card(p).worked_steps
        for side in _sides(steps[0], p["letter"]):
            assert sympy.expand(side - top) == 0, (seed, steps[0])
        for side in _sides(steps[1], p["letter"]):
            assert sympy.expand(side - bottom) == 0, (seed, steps[1])
        for line in steps[2:]:
            for side in _sides(line, p["letter"]):
                assert sympy.simplify(side - top / bottom) == 0, (seed, line)
        last = _sides(steps[-1], p["letter"])[-1]
        assert sympy.gcd(*sympy.fraction(sympy.together(last))) == 1, seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q21: (5p² − 20p)/(2p² − 32) → 5p/(2(p + 4))
    p = {"letter": "p", "a": 5, "b": 2, "r": 4, "c": -4}
    card = _card(p)
    assert card.display_math == r"\dfrac{5p^{2} - 20p}{2p^{2} - 32}"
    assert card.worked_steps[0] == "5p^{2} - 20p = 5p(p - 4)"
    assert card.worked_steps[1].endswith("= 2(p + 4)(p - 4)")
    assert r"= \dfrac{5p}{2(p + 4)}" in card.worked_steps[-1]


def test_a_shared_number_is_cancelled_too():
    card = _card({"letter": "x", "a": 4, "b": 4, "r": 3, "c": 3})
    assert card.worked_steps[-1].startswith(r"= \dfrac{x}{x - 3}")


def test_either_bracket_cancels_and_a_shared_number_occurs():
    eng = _eng()
    signs, shared = set(), False
    for seed in _SEEDS:
        p = eng.instantiate(algebraic_fraction_simplify.id, seed=seed).params
        signs.add(p["c"] > 0)
        shared |= sympy.gcd(p["a"], p["b"]) > 1
    assert signs == {True, False}
    assert shared


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(algebraic_fraction_simplify.id, seed=2)
    p = inst.params
    v, a, b, r, c = (p[k] for k in ("letter", "a", "b", "r", "c"))
    top, bottom = f"{a}*{v}*({v} + ({c}))", f"{b}*({v} + {r})*({v} - {r})"
    answer = f"{a}*{v}/({b}*({v} - ({c})))"
    assert _rate(inst, top, bottom, answer).marks_awarded == 3
    # each factorisation earns its own mark
    assert _rate(inst, top, "0", "0").marks_awarded == 1
    assert _rate(inst, "0", bottom, "0").marks_awarded == 1
    # the bottom with its number out but not the difference of squares: not yet
    partial = f"{b}*({v}**2 - {r * r})"
    # a correct answer implies both factorisations (Cambridge: full marks) …
    assert _rate(inst, top, partial, answer).marks_awarded == 3
    assert _rate(inst, "0", "0", answer).marks_awarded == 3
    # … and a wrong one leaves each its own mark
    assert _rate(inst, top, partial, "0").marks_awarded == 1
    # the fraction copied back is equal to the answer but not simplified
    copied = f"({sympy.expand(p['num_factored'])})/({sympy.expand(p['den_factored'])})"
    assert _rate(inst, "0", "0", copied).marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(algebraic_fraction_simplify.id, seed=seed)
        assert algebraic_fraction_simplify_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"a": 1}, "a = 1"),
        ({"b": 1}, "b = 1"),
        ({"b": 7}, "b = 7"),
        ({"r": 0, "c": 0}, "r = 0"),
        ({"r": 3, "c": 2}, "c = 2"),
        ({"r": sympy.Rational(1, 2)}, "not all integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(algebraic_fraction_simplify.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in algebraic_fraction_simplify_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[algebraic_fraction_simplify.id].template
        is template_algebraic_fraction_simplify
    )
