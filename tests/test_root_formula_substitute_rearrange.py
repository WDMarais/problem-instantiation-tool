"""
``root_formula_substitute_rearrange`` (Cambridge 0580 2025 Specimen P4 15). Numbers
only.

The generator's answers are never trusted: the card's printed formula and (a)'s
printed values are read back into SymPy; (a) is the formula evaluated there and (b)
is the formula solved there for the letter (b) names. Every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways.
"""

import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.root_formula_substitute_rearrange import (
    root_formula_substitute_rearrange,
)
from content.scope.root_formula_substitute_rearrange import (
    root_formula_substitute_rearrange_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.algebra import template_root_formula_substitute_rearrange

_SEEDS = range(200)
_READ = (*standard_transformations, implicit_multiplication_application)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {root_formula_substitute_rearrange.id: root_formula_substitute_rearrange}
        )
    )


def _card(p):
    return template_root_formula_substitute_rearrange(p, conv=CAMBRIDGE)


def _formula(card):
    """The printed formula as (subject letter, right-hand side), letters positive."""
    m = re.fullmatch(r"([a-z]) = \\sqrt\{(.*)\}", card.display_math)
    assert m, card.display_math
    tex = re.sub(r"\^\{(\d+)\}", r"**\1", m[2])
    names = set(re.findall(r"[a-z]", tex)) | {m[1]}
    syms = {n: sympy.Symbol(n, positive=True) for n in names}
    rhs = parse_expr(tex, local_dict=syms, transformations=_READ)
    return syms[m[1]], sympy.sqrt(rhs), syms


def _solve(p):
    """The answers recomputed from what the card prints, not from the draw."""
    card = _card(p)
    y, rhs, syms = _formula(card)
    a, b = card.subparts
    given = dict(re.findall(r"\$([a-z]) = (\d+)\$", a.instruction))
    value = rhs.subs({syms[n]: int(v) for n, v in given.items()})
    asked = re.search(r"write \$([a-z])\$ in terms", b.instruction)[1]
    (subject,) = sympy.solve(sympy.Eq(y, rhs), syms[asked])
    # back to the plain symbols the generator uses
    plain = subject.subs({s: sympy.Symbol(n) for n, s in syms.items()})
    return value, plain


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(root_formula_substitute_rearrange.id, seed=seed).params
        value, subject = _solve(p)
        assert value == p["answer_value"], seed
        assert sympy.simplify(subject - p["answer_subject"]) == 0, seed


def test_every_memo_ends_on_its_answer():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(root_formula_substitute_rearrange.id, seed=seed).params
        a, b = _card(p).subparts
        assert a.memo_steps[-1] == f"{p['y']} = {p['answer_value']}", seed
        assert a.memo_steps[0].endswith(rf"\sqrt{{{p['answer_value'] ** 2}}}"), seed
        assert b.memo_steps[-1].startswith(f"{p['x']} = "), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q15: y = √(u²x), u = 7, x = 25 → 35; x = y²/u²
    p = {"y": "y", "u": "u", "x": "x", "k": 1, "u_val": 7, "x_val": 25}
    p["answer_value"] = 35
    card = _card(p)
    assert card.display_math == r"y = \sqrt{u^{2}x}"
    a, b = card.subparts
    assert "49" in a.memo_steps[0]
    assert a.memo_steps[-1] == "y = 35"
    assert b.memo_steps[0].startswith("y^{2} = u^{2}x")
    assert b.memo_steps[-1] == r"x = \dfrac{y^{2}}{u^{2}}"
    value, subject = _solve(p)
    assert value == 35
    assert subject == sympy.Symbol("y") ** 2 / sympy.Symbol("u") ** 2


def test_every_coefficient_occurs():
    eng = _eng()
    ks = {
        eng.instantiate(root_formula_substitute_rearrange.id, seed=s).params["k"]
        for s in _SEEDS
    }
    assert ks == {1, 2, 3, 4, 5}


def test_the_parts_split_their_marks_as_the_source_does():
    p = _eng().instantiate(root_formula_substitute_rearrange.id, seed=1).params
    a, b = _card(p).subparts
    assert (a.marks, a.auto_marks) == (2, 2)  # B2 the value
    assert (b.marks, b.auto_marks) == (2, 2)  # correct, it implies the M1


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(root_formula_substitute_rearrange.id, seed=2)
    p = inst.params
    y, u, k = p["y"], p["u"], p["k"]
    subject = f"{y}**2/({k}*{u}**2)"
    assert _rate(inst, str(p["answer_value"]), subject).marks_awarded == 4
    assert _rate(inst, str(p["answer_value"]), "0").marks_awarded == 2
    # (y/u)²/k is the same expression, written another way ("oe")
    assert _rate(inst, "0", f"({y}/{u})**2/{k}").marks_awarded == 2
    # stopping at the root of the square is not x
    assert _rate(inst, "0", f"{y}/({k}*{u}**2)").marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(root_formula_substitute_rearrange.id, seed=seed)
        assert root_formula_substitute_rearrange_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"k": 6}, "k = 6"),
        ({"u_val": 1}, "u = 1"),
        ({"x_val": 401}, "x = 401"),
        ({"k": 2, "x_val": 9}, "not a perfect square"),
        ({"y": "q", "u": "q"}, "not distinct"),
        ({"k": sympy.Rational(1, 2)}, "not all integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(root_formula_substitute_rearrange.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in root_formula_substitute_rearrange_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[root_formula_substitute_rearrange.id].template
        is template_root_formula_substitute_rearrange
    )
