"""
The hollow-marks screen — ``worksheets.audit_marks``.

The screen's job is to bound a question we could otherwise only guess at: how many
engine-graded marks are awarded for work the student never did? It answers it by
over-approximating (every transformation step with no form gate) and then carrying a
read verdict per candidate.

Both halves can rot, and differently. The screen rots by going quiet — a new
"simplify" problem lands with no gate and nobody notices. The verdicts rot by going
stale — a problem gets fixed and its note keeps describing a hole that is closed. So:

- **no unreviewed candidates.** A new transformation step fails this until someone
  reads it and records what they found. That is the whole mechanism; without it the
  screen is a report nobody runs.
- **no stale reviews.** A note whose problem is no longer a candidate fails until the
  note is deleted, the same self-cleaning rule the skeleton pin's deviations use.
- **the verdicts are true.** A verdict that says "copy-back scores" is checked by
  making the copy-back and reading the marks, not taken on trust — otherwise the
  interesting half of this file is prose.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.audit_marks import _REVIEWED, stale_reviews, steps
from worksheets.generate import REGISTRY

_ENGINE = Engine(registry=InMemoryRegistry(REGISTRY))


def _rate(problem_id: str, submitted, seed: int = 0):
    inst = _ENGINE.instantiate(problem_id, seed=seed)
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(submitted)]))


def test_every_candidate_has_been_read():
    # the anti-rot that makes the screen worth running: a new "simplify"/"factorise"
    # step with no answer_form lands here until somebody says what it does
    unreviewed = sorted(
        {s.problem_id for s in steps() if s.is_candidate} - set(_REVIEWED)
    )
    assert unreviewed == [], (
        "these steps ask for a form with nothing checking it and have no verdict "
        f"in audit_marks._REVIEWED: {unreviewed}. Read them — submit the "
        "untransformed question and see whether it scores — then record what you find."
    )


def test_no_review_outlives_the_thing_it_describes():
    assert stale_reviews() == [], (
        "these problems carry a verdict but are no longer candidates (fixed, or "
        f"reworded): {stale_reviews()}. Delete the notes."
    )


def test_the_screen_still_sees_the_library():
    # a regex or an instruction rename could silently empty the screen; if the whole
    # candidate set ever goes to zero it is far likelier to be a broken screen than
    # a fixed library
    found = steps()
    assert len(found) > 100
    assert any(s.is_candidate or s.is_gated for s in found)


# ── the verdicts, checked against the grader rather than believed ─────────────


def test_monic_factorise_no_longer_pays_the_unfactorised_answer():
    # it did, at 1/1, and its verdict said so until answer_form="factorised"
    # existed to close it. The verdict is gone from _REVIEWED because the problem
    # left the candidate set — which is the self-cleaning rule doing the work, not
    # a note someone remembered to delete.
    inst = _ENGINE.instantiate("monic_factorise", seed=0)
    expanded = sympy.expand(inst.params["answer"])
    assert _rate("monic_factorise", expanded).marks_awarded == 0
    assert _rate("monic_factorise", inst.params["answer"]).marks_awarded == 1
    assert "monic_factorise" not in _REVIEWED


def test_monic_factorise_could_not_have_taken_a_product_gate():
    # why the gate is "factorised" (not an Add) and not "product": a repeated root
    # factorises to a Pow, and a Mul-headed gate would have raised AnswerFormError
    # at instantiation on those seeds rather than grading them
    heads = {
        type(_ENGINE.instantiate("monic_factorise", seed=s).params["answer"]).__name__
        for s in range(400)
    }
    assert heads == {"Mul", "Pow"}, heads
    repeated = next(
        s
        for s in range(400)
        if isinstance(
            _ENGINE.instantiate("monic_factorise", seed=s).params["answer"], sympy.Pow
        )
    )
    p = _ENGINE.instantiate("monic_factorise", seed=repeated).params
    assert _rate("monic_factorise", p["answer"], seed=repeated).marks_awarded == 1


def test_trig_simplify_reduce_really_is_graded_before_the_student_acts():
    # the reduction happens in SymPy's constructors, so the printed quotient *is*
    # the answer by the time any grading rule sees it
    # seed 0's own printed quotient, written the way a student would type it
    copy_back = "sin(pi + x)*cos(2*pi - x)*tan(-x)/(tan(pi - x)*cos(-x))"
    assert _rate("trig_simplify_reduce", copy_back).marks_awarded == 3
    assert _REVIEWED["trig_simplify_reduce"].hollow


def test_reduce_sqrt_real_pays_the_printed_quotient_back():
    # seed 0 prints sin(540° + x)·cos(360° + x) / cos(360° + x); typed back as it
    # stands it is -sin x by the time the grader sees it
    copy_back = "sin(3*pi + x)*cos(2*pi + x)/cos(2*pi + x)"
    assert _ENGINE.instantiate("reduce_sqrt_real", seed=0).params["f1_base"] == 540
    assert _rate("reduce_sqrt_real", copy_back).marks_awarded == 1
    assert _REVIEWED["reduce_sqrt_real"].hollow


def test_the_derivative_step_is_genuinely_earned():
    # the cleared verdict: the stem's "multiply out first" is a method hint, and the
    # mark is for differentiating, which SymPy will not do on construction
    x = sympy.Symbol("x")
    g = 2 * sympy.sqrt(x) * (x - 2) ** 2
    assert _rate("derivative_surd_product", g).marks_awarded == 0
    assert _rate("derivative_surd_product", sympy.expand(g)).marks_awarded == 0
    assert not _REVIEWED["derivative_surd_product"].hollow


def test_a_gated_step_is_not_a_candidate():
    # trig_sum_to_product names a form and checks it, so it must not be reported
    gated = [s for s in steps() if s.problem_id == "trig_sum_to_product" and s.is_gated]
    assert gated and all(not s.is_candidate for s in gated)
