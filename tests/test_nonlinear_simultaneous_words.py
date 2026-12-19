"""
``nonlinear_simultaneous_words`` (2025 November P1 1.2) — a line and a product
equation stated in words.

The generator's answers are never trusted: the test reads k, n, d and the squared
variable back out of the printed sentences and hands the two equations to
``sympy.solve`` as a system. Every mark is round-tripped through the verifier, and
the F1 predicate is exercised both ways.
"""

import random
import re

import pytest
import sympy

from content.problems.nonlinear_simultaneous_words import (
    _gen,
    nonlinear_simultaneous_words,
)
from content.scope.nonlinear_simultaneous_words import (
    nonlinear_simultaneous_words_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)

_SEEDS = range(200)
_ID = nonlinear_simultaneous_words.id
_x, _y = sympy.symbols("x y")
_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: nonlinear_simultaneous_words}))


def _read(statement):
    """The two equations, read off the words (a separate reading from the
    predicate's: one regex per clause, signs from the words)."""
    first, second = statement.split(", and ")
    m = re.fullmatch(r"\$x\$ is the sum of (\d+) and \$y\$", first)
    if m:
        k = int(m.group(1))
    else:
        m = re.fullmatch(r"\$x\$ is (\d+) (more|less) than \$y\$", first)
        k = int(m.group(1)) if m.group(2) == "more" else -int(m.group(1))
    n = _WORDS[second.split()[0]]
    var = _x if second.endswith("$x$") else _y
    m = re.search(r"is (\d+) (more|less) than", second)
    d = 0 if m is None else (int(m.group(1)) * (1 if m.group(2) == "more" else -1))
    return sympy.Eq(_x, _y + k), sympy.Eq(n * _x * _y, var**2 + d)


def _solve(p):
    """The answers recomputed from what the card prints, not from the draw."""
    sols = sympy.solve(list(_read(p["statement"])), [_x, _y], dict=True)
    pairs = frozenset((s[_x], s[_y]) for s in sols)
    return frozenset(y for _, y in pairs), pairs


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        assert _solve(p) == (p["y_values"], p["solution_pairs"]), seed


def test_the_printed_equations_are_the_ones_read_off_the_words():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(_ID, seed=seed).params
        line, product = _read(p["statement"])
        assert p["line_latex"] == sympy.latex(line), seed
        assert p["product_latex"] == sympy.latex(product), seed


class _Picker(random.Random):
    """Feeds the source's choices to the draw: n = 5, k = 2, the square of x, the
    integer root y = 1."""

    def __init__(self, ints, choices):
        super().__init__(0)
        self._ints, self._choices = list(ints), list(choices)

    def randint(self, a, b):
        return self._ints.pop(0)

    def choice(self, seq):
        want = self._choices.pop(0)
        return want if want in seq else seq[0]


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q1.2 (numbers only): x = y + 2, 5xy = x² + 6;
    # (3; 1) and (−1/2; −5/2).
    p = _gen(_Picker([5, 1], [2, "x", "$x$ is the sum of 2 and $y$"]))
    assert p["d"] == 6
    assert p["solution_pairs"] == frozenset(
        {
            (sympy.Integer(3), sympy.Integer(1)),
            (sympy.Rational(-1, 2), sympy.Rational(-5, 2)),
        }
    )
    assert p["statement"] == (
        "$x$ is the sum of 2 and $y$, and five times the product of $x$ and $y$ "
        "is 6 more than the square of $x$"
    )
    assert _solve(p) == (p["y_values"], p["solution_pairs"])


def test_full_marks_round_trip_exact_and_from_terminating_decimals():
    eng = _eng()
    decimals = 0
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        r = _rate(inst, p["y_values"], p["solution_pairs"])
        assert r.marks_awarded == r.marks_possible == 2, seed
        if all(sympy.Rational(v).q in (1, 2, 4, 5) for v in p["y_values"]):
            ys = frozenset(float(v) for v in p["y_values"])
            pairs = frozenset((float(x), float(y)) for x, y in p["solution_pairs"])
            assert _rate(inst, ys, pairs).marks_awarded == 2, seed
            decimals += 1
    assert decimals > 10


def test_a_single_pair_loses_the_pairs_mark():
    inst = _eng().instantiate(_ID, seed=3)
    p = inst.params
    one = frozenset(sorted(p["solution_pairs"])[:1])
    r = _rate(inst, p["y_values"], one)
    assert r.marks_awarded == 1


def test_fractional_roots_turn_up():
    eng = _eng()
    fracs = sum(
        any(
            sympy.Rational(v).q > 1
            for v in eng.instantiate(_ID, seed=s).params["y_values"]
        )
        for s in _SEEDS
    )
    assert 30 < fracs < 170


def test_both_squares_and_both_signs_of_k_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["square"] for p in ps} == {"x", "y"}
    assert {p["k"] > 0 for p in ps} == {True, False}
    assert any(p["d"] == 0 for p in ps)


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert nonlinear_simultaneous_words_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "statement, why",
    [
        (
            "$x$ is 1 more than $y$, and two times the product of $x$ and $y$ "
            "is 1 more than the square of $y$",
            "not a perfect square",
        ),
        (
            "$x$ is 1 more than $y$, and two times the product of $x$ and $y$ "
            "is 50 less than the square of $y$",
            "≤ 0",
        ),
        ("x and y are friends", "does not read"),
    ],
)
def test_the_predicate_rejects_ill_posed_words(statement, why):
    inst = _eng().instantiate(_ID, seed=0)
    reasons = nonlinear_simultaneous_words_in_scope(_with(inst, statement=statement))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_a_wrong_stored_answer():
    inst = _eng().instantiate(_ID, seed=0)
    wrong = frozenset({sympy.Integer(99), sympy.Integer(-99)})
    reasons = nonlinear_simultaneous_words_in_scope(_with(inst, y_values=wrong))
    assert any("stored y-values" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.algebra import template_nonlinear_simultaneous_words

    assert PROBLEMS[_ID].template is template_nonlinear_simultaneous_words
