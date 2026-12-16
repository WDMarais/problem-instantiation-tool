"""
``answer_form`` — require an answer to have a *shape*, not merely the right value.

``symbolic_equality`` compares by driving the difference to zero, and for almost
every question that is the correct reading: ½ and 0,5 are the same answer and a
grader that says otherwise is wrong. "Simplify" is the exception. The unsimplified
expression is symbolically equal to its own simplification — that is what makes it
a simplification — so a student who copies the question off the page differs from
the memo by zero and scores full marks.

Worse, it is not even consistently wrong. SymPy closes some trig identities and
gives up on others, so without the gate the same wrong move scores 2/2 on one draw
and 0/2 on the next, with nothing in the output to show why. That is the failure
these tests pin: ``test_without_the_gate_*`` records the hole, and the rest check
that naming a form closes it without costing a correct answer its mark.

The gate is deliberately shallow — it looks at the top node of the expression tree
and nothing else. "Is this genuinely simpler?" is not decidable in general, and a
gate that pretended otherwise would start failing correct work, which is a far more
expensive mistake than letting an odd-looking product through.
"""

import pytest
import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import AnswerFormError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    Problem,
    SolutionAttempt,
    SubmittedStep,
)

_x = sympy.Symbol("x")


def _problem(canonical, form=None, marks=2):
    step = {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": "answer",
    }
    if form is not None:
        step["answer_form"] = form
    return Problem(
        id="af",
        type_id="af",
        name="af",
        artifact_type="practice",
        problem_spec=lambda rng: {"answer": canonical},
        verifier_spec=[step],
    )


def _rate(problem, submitted):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(submitted)]))


# The factorisation every "simplify" question is shaped like: the two sides are
# equal as functions, and differ only in form.
_PRODUCT = (_x + 1) * (_x + 2)
_EXPANDED = _x**2 + 3 * _x + 2


def test_the_two_forms_really_are_the_same_expression():
    # the premise of every test below — if this ever fails the others prove nothing
    assert sympy.simplify(_EXPANDED - _PRODUCT) == 0


def test_without_the_gate_the_question_copied_back_scores_full_marks():
    # the hole, recorded rather than fixed: plain symbolic equality cannot tell a
    # simplification from the thing it simplified
    r = _rate(_problem(_PRODUCT), _EXPANDED)
    assert r.marks_awarded == 2
    assert r.is_correct


def test_naming_the_form_rejects_the_unsimplified_answer():
    r = _rate(_problem(_PRODUCT, form="product"), _EXPANDED)
    assert r.marks_awarded == 0
    assert not r.is_correct


def test_naming_the_form_still_pays_the_right_answer():
    r = _rate(_problem(_PRODUCT, form="product"), _PRODUCT)
    assert r.marks_awarded == 2
    assert r.is_correct


def test_the_gate_reads_the_shape_not_the_spelling():
    # an unexpanded product written another way round is still a product
    r = _rate(_problem(_PRODUCT, form="product"), (_x + 2) * (_x + 1))
    assert r.marks_awarded == 2


def test_a_sum_can_be_required_too():
    expanded = _problem(_EXPANDED, form="sum")
    assert _rate(expanded, _EXPANDED).marks_awarded == 2
    assert _rate(expanded, _PRODUCT).marks_awarded == 0


def test_a_wrong_answer_of_the_right_shape_earns_nothing():
    # the form gate is a second hurdle, not a replacement for being correct
    r = _rate(_problem(_PRODUCT, form="product"), (_x + 1) * (_x + 5))
    assert r.marks_awarded == 0


def test_an_answer_that_is_not_an_expression_at_all_fails_the_form():
    r = _rate(_problem(_PRODUCT, form="product"), "not an expression")
    assert r.marks_awarded == 0


# ── authoring mistakes, raised loudly rather than mis-graded ──────────────────


def test_an_unknown_form_names_the_ones_that_exist():
    with pytest.raises(AnswerFormError) as exc:
        _rate(_problem(_PRODUCT, form="simplified"), _PRODUCT)
    assert exc.value.form == "simplified"
    for known in ("product", "sum", "factorised"):
        assert known in exc.value.reason


def test_a_form_the_memo_itself_fails_is_caught_at_instantiation():
    # the dangerous authoring bug: a step demanding a product while its own answer
    # is a sum rejects *every* correct answer, and quietly, because the symbolic
    # comparison still passes. Raised when the problem is built, not at marking.
    with pytest.raises(AnswerFormError) as exc:
        _rate(_problem(_EXPANDED, form="product"), _EXPANDED)
    assert exc.value.form == "product"
    assert "rejected" in exc.value.reason


def test_no_form_named_leaves_grading_exactly_as_it_was():
    # the gate is opt-in; every existing step carries no answer_form and must be
    # untouched by it
    assert _rate(_problem(_PRODUCT), _PRODUCT).marks_awarded == 2
    assert _rate(_problem(sympy.Rational(1, 2)), 0.5).marks_awarded == 2


# ── "factorised": the form that names what it rejects ─────────────────────────
#
# The audit that found the hollow marks (worksheets/audit_marks.py) also found why
# "product" could not close the factorising ones: a correct factorisation is only
# a Mul when the roots are distinct. These pin the three shapes it must accept and
# the one it must not.


def test_a_repeated_root_factorises_to_a_power_and_still_passes():
    # (x - 3)**2 is a Pow, not a Mul. This is the case that makes "product" the
    # wrong gate here — it would reject correct work on a repeated root.
    square = (_x - 3) ** 2
    assert isinstance(square, sympy.Pow)
    assert _rate(_problem(square, form="factorised"), square).marks_awarded == 2


def test_distinct_roots_factorise_to_a_product_and_pass():
    assert _rate(_problem(_PRODUCT, form="factorised"), _PRODUCT).marks_awarded == 2


def test_a_bare_symbol_is_an_honest_factorisation_and_passes():
    # x*x = x**2 collapses on construction, and the factorisation of a*x**2 is the
    # monomial itself; a gate that demanded two visible brackets would fail it
    assert _rate(_problem(_x, form="factorised"), _x).marks_awarded == 2


def test_the_expanded_quadratic_is_rejected():
    # the whole point: x**2 + 3x + 2 equals (x+1)(x+2) by zero, so without a form
    # gate copying the question back scores full marks
    assert _rate(_problem(_PRODUCT, form="factorised"), _EXPANDED).marks_awarded == 0


def test_a_memo_that_is_itself_unfactorised_is_caught_at_instantiation():
    with pytest.raises(AnswerFormError) as exc:
        _rate(_problem(_EXPANDED, form="factorised"), _EXPANDED)
    assert exc.value.form == "factorised"


# ── "lowest_terms": an algebraic fraction with its common factor cancelled ─────

_p = sympy.Symbol("p")
_REDUCED = 5 * _p / (2 * (_p + 4))


def test_a_fraction_in_lowest_terms_passes_in_either_spelling():
    problem = _problem(_REDUCED, form="lowest_terms")
    for answer in ("5*p/(2*(p + 4))", "5*p/(2*p + 8)", "-5*p/(-2*p - 8)"):
        assert _rate(problem, answer).marks_awarded == 2, answer


def test_the_fraction_copied_back_keeps_its_common_factor_and_is_rejected():
    copied = "(5*p**2 - 20*p)/(2*p**2 - 32)"
    assert sympy.simplify(sympy.sympify(copied) - _REDUCED) == 0
    assert _rate(_problem(_REDUCED, form="lowest_terms"), copied).marks_awarded == 0


def test_a_whole_expression_is_in_lowest_terms():
    # nothing over it to cancel against
    assert _rate(_problem(_p + 4, form="lowest_terms"), "p + 4").marks_awarded == 2


# ── "single_ratio": a number times one trig function ───────────────────────────


def test_a_single_ratio_passes_with_or_without_a_number_in_front():
    for ratio in (2 * sympy.sin(_x), -sympy.tan(2 * _x), sympy.cos(_x)):
        assert _rate(_problem(ratio, form="single_ratio"), ratio).marks_awarded == 2


def test_the_quotient_copied_back_is_not_a_single_ratio():
    # (sin 3x + sin x)/(cos 2x + 1) equals 2 sin x by zero, and SymPy does not
    # apply sum-to-product on construction, so the copy-back stays a quotient
    answer = 2 * sympy.sin(_x)
    copied = (sympy.sin(3 * _x) + sympy.sin(_x)) / (sympy.cos(2 * _x) + 1)
    assert sympy.simplify(copied - answer) == 0
    problem = _problem(answer, form="single_ratio")
    assert _rate(problem, copied).marks_awarded == 0


def test_a_ratio_of_two_ratios_is_not_a_single_ratio():
    problem = _problem(sympy.tan(2 * _x), form="single_ratio")
    assert _rate(problem, sympy.sin(2 * _x) / sympy.cos(2 * _x)).marks_awarded == 0
