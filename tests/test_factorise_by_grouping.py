"""
``factorise_by_grouping`` (Cambridge 0580 2025 Specimen P4 10). Numbers only.

The generator's answers are never trusted: the card's printed four terms are read
back into SymPy and factorised there; the answer must equal them, have no common
factor left, and the memo's lines must read back to the same expression. Every mark
is round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.factorise_by_grouping import factorise_by_grouping
from content.scope.factorise_by_grouping import factorise_by_grouping_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.algebra import template_factorise_by_grouping

_SEEDS = range(200)
X, Y = sympy.symbols("x y")
_READ = (*standard_transformations, implicit_multiplication_application)


def _eng():
    return Engine(
        registry=InMemoryRegistry({factorise_by_grouping.id: factorise_by_grouping})
    )


def _read(tex: str) -> sympy.Expr:
    """A printed line, its note and leading '=' dropped, read into SymPy."""
    tex = re.sub(r"\\quad \\text\{.*\}$", "", tex).removeprefix("= ").strip()
    assert "\\" not in tex, tex
    return parse_expr(tex, local_dict={"x": X, "y": Y}, transformations=_READ)


def _card(p):
    return template_factorise_by_grouping(p, conv=CAMBRIDGE)


def test_every_answer_matches_an_independent_factorisation():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(factorise_by_grouping.id, seed=seed).params
        printed = _read(_card(p).display_math)
        assert sympy.expand(p["answer"] - printed) == 0, seed
        content, factors = sympy.factor_list(printed)
        # completely factorised: no number left over, two linear brackets
        assert abs(content) == 1, seed
        assert sorted(sympy.Poly(f, X, Y).total_degree() for f, _ in factors) == [1, 1]
        assert sympy.expand(p["bracket"] - X) in range(-6, 7), seed
        assert sympy.rem(printed, p["bracket"], X) == 0, seed


def test_every_memo_line_reads_back_to_the_printed_terms():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(factorise_by_grouping.id, seed=seed).params
        card = _card(p)
        printed = _read(card.display_math)
        for line in card.worked_steps:
            assert sympy.expand(_read(line) - printed) == 0, (seed, line)


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q10: 2x + 6 − 3xy − 9y → (x + 3)(2 − 3y)
    card = _card({"p": 2, "q": 3, "s": -3})
    assert card.display_math == "2x + 6 - 3xy - 9y"
    assert card.worked_steps[-1] == "= (x + 3)(2 - 3y)"
    assert card.worked_steps[0].startswith("2(x + 3) - 3y(x + 3)")


def test_signs_and_a_bare_y_all_occur():
    eng = _eng()
    seen = set()
    for seed in _SEEDS:
        p = eng.instantiate(factorise_by_grouping.id, seed=seed).params
        seen |= {("q", p["q"] > 0), ("s", p["s"] > 0), ("bare", abs(p["s"]) == 1)}
    assert seen >= {("q", True), ("q", False), ("s", True), ("s", False)}
    assert ("bare", True) in seen


def _rate(inst, bracket, product):
    steps = [SubmittedStep(bracket), SubmittedStep(product)]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(factorise_by_grouping.id, seed=1)
    p = inst.params
    bracket = f"x + ({p['q']})"
    product = f"(x + ({p['q']}))*({p['p']} + ({p['s']})*y)"
    four_terms = sympy.expand(p["answer"])
    assert _rate(inst, bracket, product).marks_awarded == 2
    # a correct product implies the M1 (Cambridge: full marks for a correct answer)
    assert _rate(inst, "0", product).marks_awarded == 2
    # the bracket seen earns M1 even when the product goes wrong
    assert _rate(inst, bracket, f"(x + ({p['q']}))*({p['p']} - y)").marks_awarded == 1
    # the four terms copied back are equal to the answer but not factorised
    assert _rate(inst, "x", four_terms).marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(factorise_by_grouping.id, seed=seed)
        assert factorise_by_grouping_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"p": 4, "s": -2}, "share the factor 2"),
        ({"p": 3, "s": 6}, "share the factor 3"),
        ({"p": 1}, "outside [2, 6]"),
        ({"q": 0}, "q = 0"),
        ({"s": 7, "p": 2}, "s = 7"),
        ({"q": sympy.Rational(1, 2)}, "not all integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(factorise_by_grouping.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in factorise_by_grouping_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[factorise_by_grouping.id].template is template_factorise_by_grouping
