"""
``monomial_quotient_indices`` (Cambridge 0580 2025 Specimen P4 3). Numbers only.

The generator's answers are never trusted: the card's printed quotient is read back
into SymPy and divided there, and each letter's index is read off the result. Every
mark is round-tripped through the verifier, and the F1 predicate is exercised both
ways.
"""

import re

import pytest
import sympy

from content.problems.monomial_quotient_indices import monomial_quotient_indices
from content.scope.monomial_quotient_indices import monomial_quotient_indices_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.exponents import template_monomial_quotient_indices

_SEEDS = range(200)
_PRINTED = re.compile(r"^\\left\((.+)\\right\) \\div \\left\((.+)\\right\)$")
_POWER = re.compile(r"([a-z])(?:\^\{(-?\d+)\})?")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {monomial_quotient_indices.id: monomial_quotient_indices}
        )
    )


def _monomial(tex: str) -> sympy.Expr:
    """A printed monomial such as ``x^{8}y^{-1}`` or ``ab^{3}``, read into SymPy."""
    powers = _POWER.findall(tex)
    assert "".join(f"{c}^{{{i}}}" if i else c for c, i in powers) == tex, tex
    expr = sympy.Integer(1)
    for letter, index in powers:
        expr *= sympy.Symbol(letter, positive=True) ** int(index or 1)
    return expr


def _solve(display_math: str) -> tuple[list[str], list[int]]:
    """The letters, and each one's index in the quotient as printed."""
    m = _PRINTED.match(display_math)
    assert m, display_math
    top, below = _monomial(m[1]), _monomial(m[2])
    letters = [c for c, _ in _POWER.findall(m[1])]
    quotient = sympy.powsimp(top / below)
    return letters, [
        int(sympy.degree(quotient, sympy.Symbol(c, positive=True))) for c in letters
    ]


def _card(p):
    return template_monomial_quotient_indices(p, conv=CAMBRIDGE)


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(monomial_quotient_indices.id, seed=seed).params
        letters, indices = _solve(_card(p).display_math)
        assert indices == [p["x_index"], p["y_index"]], seed
        x, y = (sympy.Symbol(c, positive=True) for c in letters)
        assert sympy.simplify(p["answer"] - x ** indices[0] * y ** indices[1]) == 0


def test_the_memo_ends_on_the_answer():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(monomial_quotient_indices.id, seed=seed).params
        last = _card(p).worked_steps[-1]
        assert last.startswith("= "), seed
        letters, indices = _solve(_card(p).display_math)
        x, y = (sympy.Symbol(c, positive=True) for c in letters)
        assert _monomial(last[2:]) == x ** indices[0] * y ** indices[1], seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q3: (x^8 y^7) ÷ (x^-1 y^3) → x^9 y^4
    p = {"letters": ("x", "y"), "top": (8, 7), "below": (-1, 3)}
    p |= {"x_index": 9, "y_index": 4}
    card = _card(p)
    assert _solve(card.display_math) == (["x", "y"], [9, 4])
    assert card.worked_steps[-1] == "= x^{9}y^{4}"


def test_an_index_of_one_prints_as_the_bare_letter():
    p = {"letters": ("a", "b"), "top": (3, 2), "below": (1, -2)}
    p |= {"x_index": 2, "y_index": 4}
    card = _card(p)
    assert card.display_math == r"\left(a^{3}b^{2}\right) \div \left(ab^{-2}\right)"
    assert card.worked_steps[-1] == "= a^{2}b^{4}"


def test_the_negative_index_falls_on_either_letter_and_a_bare_letter_occurs():
    eng = _eng()
    sides, bare = set(), False
    for seed in _SEEDS:
        p = eng.instantiate(monomial_quotient_indices.id, seed=seed).params
        sides.add(0 if p["below"][0] < 0 else 1)
        bare |= 1 in (p["x_index"], p["y_index"], *p["below"])
    assert sides == {0, 1}
    assert bare


def _rate(inst, x_index, y_index):
    steps = [SubmittedStep(x_index), SubmittedStep(y_index)]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(monomial_quotient_indices.id, seed=1)
    x, y = inst.params["x_index"], inst.params["y_index"]
    assert _rate(inst, x, y).marks_awarded == 2
    # one index right earns one mark, either one (the source's B1)
    assert _rate(inst, x, y + 1).marks_awarded == 1
    assert _rate(inst, x + 1, y).marks_awarded == 1
    assert _rate(inst, x + 1, y + 1).marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(monomial_quotient_indices.id, seed=seed)
        assert monomial_quotient_indices_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"letters": ("x", "x")}, "both letters"),
        ({"top": (1, 5), "below": (-1, 3)}, "outside [2, 9]"),
        ({"top": (5, 5), "below": (-1, -2)}, "2 negative"),
        ({"top": (5, 5), "below": (2, 3)}, "0 negative"),
        ({"top": (5, 5), "below": (-7, 3)}, "outside [-5, -1]"),
        ({"top": (5, 5), "below": (-1, 5)}, "one less than 5"),
        ({"top": (5, 5), "below": (-1, 0)}, "one less than 5"),
        ({"top": (5, 5), "below": (-1, sympy.Rational(1, 2))}, "not all integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(monomial_quotient_indices.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in monomial_quotient_indices_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[monomial_quotient_indices.id].template
        is template_monomial_quotient_indices
    )
