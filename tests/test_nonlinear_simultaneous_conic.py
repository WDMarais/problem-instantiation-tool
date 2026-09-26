"""
``nonlinear_simultaneous_conic`` — a line in ax + by = c against a general
second-degree equation carrying xy and y² terms.

The oracle is an independent ``sympy.solve`` of the printed system; it never
sees the walk-along-the-line construction. The rest pins what the widening is
for: a rational solution turns up about half the time, stays a half, third or
quarter, and grades from the decimal a student would write.
"""

import sympy

from content.examples.nonlinear_simultaneous import nonlinear_simultaneous_conic
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS

_x, _y = sympy.symbols("x y")
_ID = nonlinear_simultaneous_conic.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: nonlinear_simultaneous_conic}))


def _params(seeds):
    eng = _eng()
    return [eng.instantiate(_ID, seed=s).params for s in seeds]


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def _is_fraction(v):
    return sympy.Rational(v).q > 1


# --- generator correctness (independent oracle) -----------------------------


def test_pairs_match_an_independent_system_solve():
    for seed, p in enumerate(_params(range(120))):
        line = sympy.Eq(p["a"] * _x + p["b"] * _y, p["c"])
        conic = sympy.Eq(p["A"] * _x**2 + p["B"] * _x * _y + p["C"] * _y**2, p["D"])
        sols = sympy.solve([line, conic], [_x, _y], dict=True)
        assert {(s[_x], s[_y]) for s in sols} == set(p["solution_pairs"]), seed


def test_the_printed_system_is_the_one_solved():
    for p in _params(range(40)):
        line = sympy.Eq(p["a"] * _x + p["b"] * _y, p["c"])
        conic = sympy.Eq(p["A"] * _x**2 + p["B"] * _x * _y + p["C"] * _y**2, p["D"])
        assert p["line_latex"] == sympy.latex(line)
        assert p["conic_latex"] == sympy.latex(conic)


def test_the_partner_always_carries_xy_and_y_squared():
    for p in _params(range(120)):
        assert p["B"] != 0 and p["C"] != 0


def test_the_two_pairs_share_no_coordinate():
    """The pairing skill: were two x's (or y's) equal, a mispairing could not be
    told from a correct answer."""
    for p in _params(range(120)):
        xs = {x for x, _ in p["solution_pairs"]}
        ys = {y for _, y in p["solution_pairs"]}
        assert len(xs) == 2 and len(ys) == 2


# --- the kind-of-number widening --------------------------------------------


def test_a_fraction_is_asked_for_about_half_the_time():
    params = _params(range(400))
    with_fraction = sum(
        any(_is_fraction(v) for pair in p["solution_pairs"] for v in pair)
        for p in params
    )
    assert 150 <= with_fraction <= 250, with_fraction


def test_fractions_stay_halves_thirds_and_quarters():
    for p in _params(range(400)):
        for pair in p["solution_pairs"]:
            assert all(sympy.Rational(v).q <= 4 for v in pair), pair


def test_the_pool_is_wide():
    variants = {p["variant"] for p in _params(range(400))}
    assert len(variants) >= 350, len(variants)


# --- verifier round-trips ---------------------------------------------------


def _a_fractional_instance():
    eng = _eng()
    for seed in range(100):
        inst = eng.instantiate(_ID, seed=seed)
        if any(_is_fraction(v) for pr in inst.params["solution_pairs"] for v in pr):
            return inst
    raise AssertionError("no fractional instance in 100 seeds")


def test_full_marks_from_the_exact_answer():
    inst = _a_fractional_instance()
    p = inst.params
    r = _rate(inst, p["x_values"], p["solution_pairs"])
    assert r.is_correct and r.marks_awarded == 4


def test_full_marks_from_the_calculator_decimals():
    inst = _a_fractional_instance()
    p = inst.params
    xs = frozenset(float(x) for x in p["x_values"])
    pairs = frozenset((float(x), float(y)) for x, y in p["solution_pairs"])
    r = _rate(inst, xs, pairs)
    assert r.is_correct and r.marks_awarded == 4


def test_a_mispairing_scores_only_the_x_marks():
    inst = _a_fractional_instance()
    (xa, ya), (xb, yb) = sorted(inst.params["solution_pairs"])
    swapped = frozenset({(xa, yb), (xb, ya)})
    r = _rate(inst, inst.params["x_values"], swapped)
    assert r.marks_awarded == 2 and not r.is_correct


# --- card -------------------------------------------------------------------


def test_the_memo_isolates_substitutes_and_pairs():
    entry = PROBLEMS[_ID]
    for p in _params(range(20)):
        card = entry.template(p)
        assert p["line_latex"] in card.display_math
        assert p["conic_latex"] in card.display_math
        assert p["isolate_latex"] in card.worked_steps[0]
        assert p["quadratic_latex"] in card.worked_steps[1]
        for x, y in p["solution_pairs"]:
            assert f"({sympy.latex(x)};\\ {sympy.latex(y)})" in card.worked_steps[-1]
