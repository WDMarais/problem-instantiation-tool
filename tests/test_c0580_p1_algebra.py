"""
The short algebra items of Cambridge 0580 2025 Specimen P1: ``factorise_common_factor``
(12(a)), ``linear_both_sides`` (12(b)), ``linear_formula_subject`` (19) and
``simultaneous_one_multiplier`` (23). Numbers only.

Each question is read back off its card into SymPy and solved there, and every memo
line is checked against that; the marks go through /grade's typed text, and the F1
predicates are exercised both ways.
"""

import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.scope_predicates import PREDICATES
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import line_ticks
from worksheets.conventions import CAMBRIDGE
from worksheets.generate import PROBLEMS
from worksheets.grading import grade
from worksheets.templates import algebra
from worksheets.variants import _engine

FACTOR = "factorise_common_factor"
BOTH = "linear_both_sides"
SUBJECT = "linear_formula_subject"
PAIR = "simultaneous_one_multiplier"
MARKS = {FACTOR: 1, BOTH: 2, SUBJECT: 2, PAIR: 3}

_SEEDS = range(200)
_READ = (*standard_transformations, implicit_multiplication_application)
_x, _y = sympy.symbols("x y")


def _inst(pid, seed):
    return _engine().instantiate(pid, seed=seed)


def _card(pid, params, detail="full"):
    return PROBLEMS[pid].template(params, detail, conv=CAMBRIDGE)


def _expr(tex):
    tex = re.sub(r"\\dfrac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex)
    tex = tex.replace(r"\times", "*")
    assert "\\" not in tex and "{" not in tex, tex
    names = {c: sympy.Symbol(c) for c in re.findall(r"[a-z]", tex)}
    return parse_expr(tex, local_dict=names, transformations=_READ)


def _equation(tex):
    """A printed equation as left minus right; a trailing note is dropped."""
    tex = re.sub(r"\\quad.*$", "", str(tex))
    left, right = tex.split("=")
    return _expr(left) - _expr(right)


def _rows(card):
    body = re.fullmatch(
        r"\\begin\{array\}\{ll\} (.*) & \(1\) \\\\ (.*) & \(2\) \\end\{array\}",
        card.display_math,
    )
    return [_equation(t) for t in body.groups()]


def test_the_factorised_form_is_the_highest_common_factor_times_the_rest():
    for seed in _SEEDS:
        card = _card(FACTOR, _inst(FACTOR, seed).params)
        terms = _expr(card.display_math)
        content, rest = sympy.factor_terms(terms).as_coeff_Mul()
        want = content, sympy.expand(rest)
        k, bracket = re.fullmatch(
            r"= (\d+)\((.*)\)", str(card.worked_steps[-1])
        ).groups()
        assert (int(k), _expr(bracket)) == want, seed
        left, right = str(card.worked_steps[1]).split(" = ")
        assert _expr(left) == _expr(right) == terms, seed
        assert re.search(r": (\d+)\}$", str(card.worked_steps[0]))[1] == k, seed


def test_every_line_of_the_linear_memo_has_the_printed_equations_solution():
    for seed in _SEEDS:
        params = _inst(BOTH, seed).params
        card = _card(BOTH, params)
        (want,) = sympy.solve(_equation(card.display_math), _x)
        assert params["answer"] == want, seed
        for line in card.worked_steps:
            assert sympy.solve(_equation(line), _x) == [want], (seed, line)
        assert str(card.worked_steps[-1]).startswith("x = "), seed


def test_every_line_of_the_subject_memo_solves_the_printed_formula():
    for seed in _SEEDS:
        params = _inst(SUBJECT, seed).params
        card = _card(SUBJECT, params)
        t = sympy.Symbol(re.search(r"\$([a-z])\$", card.instruction)[1])
        (want,) = sympy.solve(_equation(card.display_math), t)
        assert sympy.simplify(params["answer"] - want) == 0, seed
        for line in card.worked_steps:
            (got,) = sympy.solve(_equation(line), t)
            assert sympy.simplify(got - want) == 0, (seed, line)
        assert str(card.worked_steps[-1]).startswith(f"{t} = "), seed


def test_every_line_of_the_simultaneous_memo_holds_at_the_solution():
    seen = set()
    for seed in _SEEDS:
        params = _inst(PAIR, seed).params
        card = _card(PAIR, params)
        rows = _rows(card)
        want = sympy.solve(rows, [_x, _y], dict=True)
        assert want == [{_x: params["x"], _y: params["y"]}], seed
        steps = [str(ln) for ln in card.worked_steps]
        n, k, scaled = re.fullmatch(
            r"\((\d)\) \\times (\d)\\text\{: \} (.*)", steps[0]
        ).groups()
        assert _equation(scaled) == sympy.expand(int(k) * rows[int(n) - 1]), seed
        how, rest = steps[1].split(r"\text{: }")
        first, op, second = re.fullmatch(r"(.*?) ([+-]) (.*)", how).groups()
        parts = [
            _equation(scaled) if "times" in side else rows[int(side[1]) - 1]
            for side in (first, second)
        ]
        combined = parts[0] + parts[1] if op == "+" else parts[0] - parts[1]
        assert sympy.expand(combined - _equation(rest)) == 0, seed
        assert len(_equation(rest).free_symbols) == 1, seed  # a letter has gone
        for line in steps:
            equation = _equation(line.split(r"\text{: }")[-1])
            assert equation.subs(want[0]) == 0, (seed, line)
        seen.add((params["out"], op, params["scaled"]))
    assert {("x", "-", 1), ("x", "-", 2)} <= seen
    assert {("y", op, n) for op in "+-" for n in (1, 2)} <= seen


def test_a_letter_left_alone_by_the_elimination_is_not_printed_twice():
    # 2x + 3y = 7, 4x + 5y = 13: (1) x 2 - (2) is y = 1 at once
    params = {
        "first": (2, 3, 7),
        "second": (4, 5, 13),
        "out": "x",
        "scaled": 1,
        "multiplier": 2,
        "x": 2,
        "y": 1,
    }
    steps = _card(PAIR, params).worked_steps
    assert [line_ticks(ln)[0] for ln in steps] == [0, 2, 0, 1]
    assert str(steps[1]).endswith("y = 1")


@pytest.mark.parametrize("pid", MARKS)
def test_the_memo_ticks_add_up_to_the_marks(pid):
    for seed in range(40):
        for detail in ("full", "short"):
            steps = _card(pid, _inst(pid, seed).params, detail).worked_steps
            assert sum(line_ticks(ln)[0] for ln in steps) == MARKS[pid], seed


@pytest.mark.parametrize("pid", MARKS)
def test_the_answer_grade_reveals_earns_the_marks_typed_back(pid):
    for seed in range(1, 21):
        (step,) = grade(pid, seed, [{"value": "zz"}], reveal=True)["steps"]
        assert (step["marks_awarded"], step["value_read"]) == (0, False)
        shown = grade(pid, seed, [{"value": step["expected_value"]}])
        assert shown["marks_awarded"] == shown["marks_possible"] == MARKS[pid], seed


def _marks(pid, params, value):
    chain = build_verifier_chain(PROBLEMS[pid].problem.verifier_spec, params)
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(value)])).marks_awarded


def test_the_source_numbers_reproduce_their_marks():
    pair = {"answer": (3, 3 * _x + 4)}
    assert _marks(FACTOR, pair, (3, 3 * _x + 4)) == 1
    assert _marks(FACTOR, pair, 9 * _x + 12) == 0
    # 6x - 5 = 2x + 13
    card = _card(BOTH, {"a": 6, "b": -5, "c": 2, "d": 13, "answer": sympy.S(9) / 2})
    assert card.display_math == "6x - 5 = 2x + 13"
    assert _marks(BOTH, {"answer": sympy.Rational(9, 2)}, "4.5") == 2
    assert _marks(BOTH, {"answer": sympy.Rational(9, 2)}, "2") == 0
    # w = 7t - 5
    w, t = sympy.symbols("w t")
    subject = {"answer": (w + 5) / 7}
    assert _marks(SUBJECT, subject, w / 7 + sympy.Rational(5, 7)) == 2
    assert _marks(SUBJECT, subject, (w - 5) / 7) == 0
    assert _marks(SUBJECT, subject, 7 * t - 5) == 0


def _bad(pid, **change):
    inst = _inst(pid, 1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    ("pid", "change"),
    [
        (FACTOR, {"a": 9, "b": 10}),  # nothing in common
        (FACTOR, {"a": 20, "b": 30}),  # factor 10
        (FACTOR, {"a": 21, "b": 3}),  # 7x
        (FACTOR, {"a": 9, "b": 0}),
        (BOTH, {"a": 4, "c": 3}),
        (BOTH, {"a": 3, "c": 3}),
        (BOTH, {"a": 12, "c": 3}),
        (BOTH, {"b": 0}),
        (BOTH, {"d": 16}),
        (SUBJECT, {"whole": "w", "subject": "w"}),
        (SUBJECT, {"subject": "e"}),
        (SUBJECT, {"a": 1}),
        (SUBJECT, {"b": 0}),
        (PAIR, {"first": (2, 3, 5), "second": (4, 6, 10)}),  # the same line
        (PAIR, {"first": (3, 5, 8), "second": (7, 8, 15)}),  # both need multiplying
        (PAIR, {"first": (3, 5, 9), "second": (7, 10, 8)}),  # not whole
        (PAIR, {"first": (3, 5, 0), "second": (7, 10, 0)}),  # 0, 0
        (PAIR, {"first": (1, 5, 6), "second": (7, 10, 17)}),
        (PAIR, {"first": (3, 5.5, 6)}),
    ],
)
def test_the_predicates_reject_out_of_scope_draws(pid, change):
    assert PREDICATES[pid](_bad(pid, **change))


def test_the_source_numbers_are_in_scope():
    for pid, change in (
        (FACTOR, {"a": 9, "b": 12}),
        (BOTH, {"a": 6, "b": -5, "c": 2, "d": 13}),
        (SUBJECT, {"whole": "w", "subject": "t", "a": 7, "b": -5}),
        (PAIR, {"first": (3, -5, 22), "second": (7, 10, 8)}),
    ):
        assert PREDICATES[pid](_bad(pid, **change)) == [], pid


@pytest.mark.parametrize("pid", MARKS)
def test_every_draw_is_in_scope(pid):
    for seed in _SEEDS:
        assert PREDICATES[pid](_inst(pid, seed)) == [], seed


@pytest.mark.parametrize("pid", MARKS)
def test_template_is_registered(pid):
    assert PROBLEMS[pid].template is getattr(algebra, f"template_{pid}")
