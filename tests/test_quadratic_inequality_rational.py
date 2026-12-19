"""
``quadratic_inequality_rational``: the p/q-critical-values sibling of
``quadratic_inequality`` (numbers only: built for 2025 Nov P1 1.1.3's shape).

Nothing the generator stores is trusted: each card's printed inequality is parsed
and re-solved with ``sympy.solveset``, the printed factorisation is expanded and
compared with the printed polynomial, and the F1 predicate is shown to pass the
draws and to flag a doctored one.
"""

import copy

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.scope.quadratic_inequality import quadratic_inequality_rational_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS, REGISTRY

_ID = "quadratic_inequality_rational"
_x = sympy.Symbol("x")
_REL = {
    r"\le": sympy.LessThan,
    r"\ge": sympy.GreaterThan,
    "<": sympy.StrictLessThan,
    ">": sympy.StrictGreaterThan,
}


def _instances(seeds):
    eng = Engine(registry=InMemoryRegistry(REGISTRY))
    return [eng.instantiate(_ID, seed=s) for s in seeds]


def _card(inst, display="standard"):
    return PROBLEMS[_ID].template(inst.params, display=display)


def _parse(side):
    """The integer polynomials these cards print: "- 30 x^{2} + 34 x",
    "-2(5x + 6)(3x - 7)". No fractions appear in a printed inequality."""
    assert "frac" not in side, side
    text = side.replace("x^{2}", "x**2")
    return parse_expr(
        text, {"x": _x}, standard_transformations + (implicit_multiplication,)
    )


def _split(latex):
    """'lhs REL rhs' → (lhs, rel, rhs) as sympy expressions."""
    for rel in (r"\le", r"\ge", "<", ">"):
        if f" {rel} " in latex:
            lhs, rhs = latex.split(f" {rel} ")
            return _parse(lhs), rel, _parse(rhs)
    raise AssertionError(f"no relation in {latex!r}")


def _printed_solution(latex):
    lhs, rel, rhs = _split(latex)
    return sympy.solveset(_REL[rel](lhs - rhs, 0), _x, sympy.S.Reals)


def test_the_printed_inequality_is_solved_by_the_stored_set():
    for inst in _instances(range(80)):
        for display in ("standard", "rearrange"):
            card = _card(inst, display)
            got = _printed_solution(card.display_math)
            assert got == inst.params["solution_set"], (card.display_math, got)


def test_critical_values_are_the_printed_polynomials_roots_and_not_both_integers():
    for inst in _instances(range(80)):
        lhs, _, rhs = _split(_card(inst).display_math)
        roots = set(sympy.solve(sympy.Eq(lhs - rhs, 0), _x))
        assert roots == set(inst.params["critical_values"])
        assert len(roots) == 2
        assert any(not r.is_integer for r in roots)


def test_the_memo_factorisation_expands_to_the_printed_polynomial():
    for inst in _instances(range(80)):
        card = _card(inst)
        lhs, rel, rhs = _split(card.display_math)
        line = next(s for s in card.worked_steps if s.startswith("Factorise"))
        flhs, frel, frhs = _split(line.split("$")[1])
        assert frel == rel and frhs == 0
        assert sympy.expand(flhs - (lhs - rhs)) == 0, line


def test_draws_reach_both_signs_both_regions_and_a_zero_root():
    seen_sign, seen_region, zero = set(), set(), False
    for inst in _instances(range(300)):
        p = inst.params
        seen_sign.add(p["a"] > 0)
        seen_region.add(p["region"])
        zero |= 0 in p["critical_values"]
    assert seen_sign == {True, False}
    assert seen_region == {"between", "outside"}
    assert zero  # the source's 2x(4x − 1) shape occurs at its natural rate


def test_f1_predicate_passes_the_draws_and_flags_a_doctored_instance():
    insts = _instances(range(200))
    assert all(not quadratic_inequality_rational_in_scope(i) for i in insts)
    bad = copy.deepcopy(insts[0])
    bad.params["region"] = "outside" if bad.params["region"] == "between" else "between"
    assert quadratic_inequality_rational_in_scope(bad)


def test_full_marks_for_fractions_typed_as_fractions():
    inst = _instances([1])[0]
    p = inst.params
    steps = [SubmittedStep(p["critical_values"]), SubmittedStep(p["solution_set"])]
    r = inst.verifier.rate(SolutionAttempt(steps=steps))
    assert r.is_correct and r.marks_awarded == 3
