"""
Solve a quadratic by factorising — ``quadratic_factor`` (P1 Q1.1.1).

This generator used to print ``a(x − r₁)(x − r₂) = 0`` and grade only the roots.
The paper allots 3 marks for the item and the third was declared a hand-marked
"factorising method line" — but the question arrived factorised, so that line was
not work the student had been asked to do. The question now prints the expanded
form and the factorisation is graded.

Two things have to hold for that to be worth anything, and both are checked here
rather than assumed: the printed question must really be unfactorised (otherwise
the first mark is free), and the form gate must accept every shape a correct
factorisation takes — including the repeated root, which is a ``Pow`` and is why
``answer_form="product"`` could not be used.
"""

from __future__ import annotations

import sympy

from content.problems.quadratic_roots import problem as quadratic_factor
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.algebra import template_quadratic_factor

_x = sympy.Symbol("x")
_ENGINE = Engine(registry=InMemoryRegistry({quadratic_factor.id: quadratic_factor}))


def _inst(seed: int):
    return _ENGINE.instantiate(quadratic_factor.id, seed=seed)


def _rate(inst, factored, roots):
    return inst.verifier.rate(
        SolutionAttempt(
            steps=[SubmittedStep(factored), SubmittedStep(frozenset(roots))]
        )
    )


def test_the_coefficients_are_the_ones_the_roots_imply():
    for seed in range(300):
        p = _inst(seed).params
        a, r1, r2 = p["leading_coeff"], p["root1"], p["root2"]
        assert p["b"] == -a * (r1 + r2)
        assert p["c"] == a * r1 * r2
        # the printed quadratic and the memo's factorisation are the same function
        assert sympy.expand(p["factored"] - (a * _x**2 + p["b"] * _x + p["c"])) == 0


def test_the_question_is_printed_unfactorised():
    # the whole point of the change: if the card printed the factored form there
    # would be nothing to factorise and the first mark would be unearnable
    for seed in range(300):
        p = _inst(seed).params
        card = template_quadratic_factor(p)
        assert isinstance(sympy.sympify(p["factored"]).expand(), sympy.Add)
        assert "(" not in card.display_math, card.display_math
        assert "factorising" in card.instruction


def test_the_memo_shows_the_factorisation_before_the_roots():
    card = template_quadratic_factor(_inst(0).params)
    assert len(card.worked_steps) == 3
    assert "= 0" in card.worked_steps[0]
    # compressed detail keeps only the answer line, as it did before
    brief = template_quadratic_factor(_inst(0).params, detail="brief")
    assert len(brief.worked_steps) == 1


def test_a_correct_attempt_takes_all_three_marks():
    for seed in range(200):
        inst = _inst(seed)
        p = inst.params
        r = _rate(inst, p["factored"], {p["root1"], p["root2"]})
        assert r.marks_awarded == 3
        assert r.is_correct


def test_copying_the_printed_quadratic_back_earns_nothing_for_it():
    # the hollow mark this change closes. The expanded form differs from its own
    # factorisation by zero, so symbolic equality alone pays it in full.
    for seed in range(200):
        inst = _inst(seed)
        p = inst.params
        r = _rate(inst, sympy.expand(p["factored"]), {p["root1"], p["root2"]})
        assert r.steps[0].marks_awarded == 0
        assert r.marks_awarded == 2  # the roots are still right, and still paid


def test_one_fumbled_root_keeps_the_factorising_mark():
    # partial credit is the reason the roots are a set_equality step of their own
    inst = _inst(0)
    p = inst.params
    r = _rate(inst, p["factored"], {p["root1"], p["root2"] + 1})
    assert (r.steps[0].marks_awarded, r.steps[1].marks_awarded) == (1, 1)


def test_a_repeated_root_is_drawn_and_still_scores():
    # (x − r)² is a Pow, not a Mul — the case that rules out answer_form="product".
    # If the draw ever stops producing it, this test says so rather than silently
    # leaving the interesting shape unexercised.
    seeds = [
        s for s in range(400) if _inst(s).params["root1"] == _inst(s).params["root2"]
    ]
    assert seeds, "no repeated-root seed in 400 draws"
    for seed in seeds[:10]:
        inst = _inst(seed)
        p = inst.params
        assert _rate(inst, p["factored"], {p["root1"]}).marks_awarded == 3


def test_a_zero_root_is_drawn_and_factorises_as_a_common_factor():
    seeds = [
        s
        for s in range(400)
        if 0 in (_inst(s).params["root1"], _inst(s).params["root2"])
    ]
    assert seeds, "no zero-root seed in 400 draws"
    for seed in seeds[:10]:
        inst = _inst(seed)
        p = inst.params
        assert _rate(inst, p["factored"], {p["root1"], p["root2"]}).marks_awarded == 3


def test_the_one_degenerate_draw_is_excluded():
    # a·x² = 0 is already factorised, so the first step would be free — the very
    # thing this generator was changed to stop paying for
    for seed in range(1000):
        p = _inst(seed).params
        assert not (p["root1"] == 0 and p["root2"] == 0)


def test_a_repeated_root_is_written_once_as_a_square():
    # The CAPS books' convention (Siyavula Gr 10 §2.2, Gr 12 analytic geometry):
    # (x − 1)² = 0, then x − 1 = 0, then ∴ x = 1 — one root, never "x = 1 or x = 1".
    # The note names it "repeated real roots": CAPS calls the case "real and equal"
    # (Gr 11 nature of roots, Δ = 0), and "real" may be what a marker looks for.
    # Cambridge's mark schemes also write the one root.
    card = template_quadratic_factor(
        {"root1": -4, "root2": -4, "leading_coeff": 2, "b": 16, "c": 32}
    )
    assert card.worked_steps == [
        r"2(x + 4)^2 = 0",
        r"x + 4 = 0 \quad \text{(repeated real roots)}",
        r"x = -4",
    ]
    assert "or" not in "".join(card.worked_steps).replace(r"\text{", "")


def test_distinct_roots_keep_both_factors_and_both_answers():
    card = template_quadratic_factor(
        {"root1": 3, "root2": -2, "leading_coeff": 1, "b": -1, "c": -6}
    )
    assert card.worked_steps[0] == "(x + 2)(x - 3) = 0"
    assert card.worked_steps[-1] == r"x = -2 \;\text{ or }\; x = 3"
