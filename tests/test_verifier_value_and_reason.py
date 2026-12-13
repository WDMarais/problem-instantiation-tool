"""
The ``value_and_reason`` compound step — DBE two-column (statement/reason)
marking. A geometry angle-chase scores value + reason: the right angle with no
cited theorem is the classic "knows the number, not the why" case and must lose
the reason mark (and, fused, the whole mark). The reason is graded against a closed
set of curated wordings, never NLP: a wording must occur in the reason as whole
words (a gloss around it is fine), the reason must name the expected theorem and no
other, and a phrasing outside the list is wrong.
"""

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import CanonicalResolutionError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    Problem,
    SolutionAttempt,
    SubmittedStep,
)

REASONS = {
    "opp_angles": [
        "opposite angles of a parallelogram",
        "opp angles of a parm",
        "opp ∠s of parm",
    ],
    "cointerior": ["co-interior angles", "cointerior angles"],
    "alternate": ["alternate angles", "alt angles", "z angles"],
}


def _problem(pid, value, reason_id, spec_extra=None):
    spec = {
        "kind": "value_and_reason",
        "marks_possible": 2,
        "value_key": "answer",
        "reason_key": "reason",
        "reason_set": REASONS,
        "normalize": ["whitespace"],
    }
    spec.update(spec_extra or {})
    return Problem(
        id=pid,
        type_id=pid,
        name=pid,
        artifact_type="practice",
        problem_spec=lambda rng: {"answer": value, "reason": reason_id},
        verifier_spec=[spec],
    )


def _rate(problem, value, reason):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    attempt = SolutionAttempt(steps=[SubmittedStep({"value": value, "reason": reason})])
    return inst.verifier.rate(attempt)


# --- partial credit (S/R marking): the four quadrants -----------------------


def test_value_and_reason_both_correct_scores_full():
    prob = _problem("vr_full", 118, "opp_angles")
    r = _rate(prob, 118, "opposite angles of a parallelogram")
    assert r.marks_awarded == 2 and r.is_correct
    assert r.steps[0].mistake_type == MistakeType.correct


def test_value_right_reason_wrong_is_semantic_error_keeps_value_mark():
    # right number, but a *distractor* theorem from the same set → the S/R signal
    prob = _problem("vr_sem", 118, "opp_angles")
    r = _rate(prob, 118, "co-interior angles")
    assert r.marks_awarded == 1 and not r.is_correct
    assert r.steps[0].mistake_type == MistakeType.semantic_error


def test_value_wrong_reason_right_is_computation_error_keeps_reason_mark():
    prob = _problem("vr_comp", 118, "opp_angles")
    r = _rate(prob, 117, "opposite angles of a parallelogram")
    assert r.marks_awarded == 1 and not r.is_correct
    assert r.steps[0].mistake_type == MistakeType.computation_error


def test_both_wrong_scores_zero():
    prob = _problem("vr_zero", 118, "opp_angles")
    r = _rate(prob, 117, "alternate angles")
    assert r.marks_awarded == 0
    assert r.steps[0].mistake_type == MistakeType.computation_error


# --- the reason set is closed, matched by alias after normalization ----------


def test_alias_phrasing_is_accepted():
    prob = _problem("vr_alias", 118, "opp_angles")
    for alias in ("opp angles of a parm", "opp ∠s of parm"):
        assert _rate(prob, 118, alias).marks_awarded == 2, alias


def test_case_and_whitespace_are_normalized():
    prob = _problem("vr_norm", 118, "opp_angles")
    assert (
        _rate(prob, 118, "  Opposite   Angles of a Parallelogram ").marks_awarded == 2
    )


def test_a_phrasing_outside_the_set_is_wrong_not_fuzzy_matched():
    # close but not an enumerated alias → wrong; proves it is closed, not fuzzy
    prob = _problem("vr_closed", 118, "opp_angles")
    r = _rate(prob, 118, "opposite angles because it's a parallelogram shape")
    assert r.marks_awarded == 1  # value kept, reason rejected
    assert r.steps[0].mistake_type == MistakeType.semantic_error


def test_a_wording_inside_a_gloss_is_accepted():
    # the alias occurs whole inside the reason; the explanation around it is ignored
    prob = _problem("vr_gloss", 118, "opp_angles")
    for reason in (
        "ABCD is a parallelogram, so opposite angles of a parallelogram are equal",
        "Opposite angles of a parallelogram (ABCD).",
        "opposite angles of parallelogram",  # a filler word left out
        "opposite-angles of a parallelogram",  # a hyphen for a space
    ):
        assert _rate(prob, 118, reason).marks_awarded == 2, reason


def test_a_wording_must_be_whole_words():
    # "z angles" is an alias; "z angle" or the letters inside "baz angles" are not
    prob = _problem("vr_words", 40, "alternate")
    assert _rate(prob, 40, "baz angles").marks_awarded == 1
    assert _rate(prob, 40, "alternate anglesx").marks_awarded == 1


def test_point_labels_inside_a_wording_are_skipped():
    # "alternate angles" with the lines named in the middle, as a learner writes it
    prob = _problem("vr_labels", 40, "alternate")
    for reason in (
        "alternate AB and CD angles",
        "Alternate B̂₂ = Ĉ₃ angles",
        "alternate PQ = RS angles",
    ):
        assert _rate(prob, 40, reason).marks_awarded == 2, reason


def test_capitals_are_words_when_the_whole_reason_is_in_capitals():
    prob = _problem("vr_caps", 40, "alternate")
    assert _rate(prob, 40, "ALT ANGLES").marks_awarded == 2


def test_dash_and_perpendicular_variants_read_as_one_symbol():
    from problem_instantiation_tool.verifier import reasons_named

    rs = {"tan_perp": ["tan ⊥ radius"], "tc": ["tan-chord angle"]}
    assert reasons_named("Tan ⟂ radius", rs, []) == {"tan_perp"}
    assert reasons_named("tan–chord angle", rs, []) == {"tc"}
    assert reasons_named("tan—chord angle", rs, []) == {"tc"}
    tri = {"sum": ["sum of ∠s in △"], "prop": ["line || one side of △"]}
    for reason in ("sum of ∠s in ∆", "sum of ∠s in Δ", "Sum of ∠s in Δ"):
        assert reasons_named(reason, tri, []) == {"sum"}, reason
    assert reasons_named("line ∥ one side of ∆", tri, []) == {"prop"}


def test_naming_another_theorem_as_well_loses_the_reason_mark():
    # listing the menu must not pay
    prob = _problem("vr_shotgun", 118, "opp_angles")
    r = _rate(prob, 118, "opposite angles of a parallelogram or co-interior angles")
    assert r.marks_awarded == 1
    assert r.steps[0].mistake_type == MistakeType.semantic_error


# --- routes: what else a reason may name ------------------------------------


def test_may_add_accepts_the_parts_own_working_beside_the_theorem():
    # the part's working also uses the companion, so naming both is the method
    prob = _problem("vr_may_add", 118, "opp_angles", {"reason_may_add": ["cointerior"]})
    both = "opposite angles of a parallelogram; co-interior angles"
    assert _rate(prob, 118, both).marks_awarded == 2
    assert _rate(prob, 118, "opposite angles of a parallelogram").marks_awarded == 2


def test_may_add_alone_earns_nothing():
    prob = _problem(
        "vr_may_alone", 118, "opp_angles", {"reason_may_add": ["cointerior"]}
    )
    assert _rate(prob, 118, "co-interior angles").marks_awarded == 1


def test_a_theorem_outside_every_route_still_loses_the_mark():
    prob = _problem("vr_outside", 118, "opp_angles", {"reason_may_add": ["cointerior"]})
    r = _rate(prob, 118, "opposite angles of a parallelogram; alternate angles")
    assert r.marks_awarded == 1


def test_another_route_needs_all_of_its_theorems():
    route = {"reason_routes": [{"needs": ["cointerior", "alternate"]}]}
    prob = _problem("vr_route", 118, "opp_angles", route)
    assert (
        _rate(prob, 118, "co-interior angles and alternate angles").marks_awarded == 2
    )
    assert _rate(prob, 118, "co-interior angles").marks_awarded == 1
    # the routes are alternatives, not a pool: mixing them names too much
    mixed = "opposite angles of a parallelogram, co-interior angles, alt angles"
    assert _rate(prob, 118, mixed).marks_awarded == 1


def test_a_route_naming_an_unknown_theorem_raises_at_instantiation():
    prob = _problem("vr_badroute", 118, "opp_angles", {"reason_may_add": ["nope"]})
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    with pytest.raises(CanonicalResolutionError):
        eng.instantiate(prob.id, seed=0)


def test_a_wording_inside_a_longer_wording_names_only_the_longer():
    from problem_instantiation_tool.verifier import reasons_named

    nested = {
        "same_segment": ["angles in the same segment"],
        "angles": ["angles"],
    }
    assert reasons_named("∴ angles in the same segment", nested, []) == {"same_segment"}
    assert reasons_named("angles", nested, []) == {"angles"}


# --- fused (all-or-nothing) marking -----------------------------------------


def test_fused_requires_both_facets_for_any_mark():
    prob = _problem("vr_fused", 118, "opp_angles", {"partial_credit": False})
    assert _rate(prob, 118, "opposite angles of a parallelogram").marks_awarded == 2
    # value right, reason wrong → the DBE "unjustified answer earns nothing"
    fused = _rate(prob, 118, "alternate angles")
    assert fused.marks_awarded == 0
    assert fused.steps[0].mistake_type == MistakeType.semantic_error


# --- authoring guards fire at instantiation, not silently -------------------


def test_reason_id_not_in_set_raises_at_instantiation():
    prob = _problem("vr_badid", 118, "not_a_real_reason_id")
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    with pytest.raises(CanonicalResolutionError):
        eng.instantiate(prob.id, seed=0)


def test_missing_reason_set_raises_at_instantiation():
    prob = _problem("vr_noset", 118, "opp_angles", {"reason_set": None})
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    with pytest.raises(CanonicalResolutionError):
        eng.instantiate(prob.id, seed=0)


def test_non_dict_attempt_is_rejected():
    from problem_instantiation_tool.exceptions import AttemptValidationError

    prob = _problem("vr_baddict", 118, "opp_angles")
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    inst = eng.instantiate(prob.id, seed=0)
    attempt = SolutionAttempt(steps=[SubmittedStep(118)])  # bare value, no reason
    with pytest.raises(AttemptValidationError):
        inst.verifier.rate(attempt)
