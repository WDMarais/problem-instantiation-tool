"""
The variants layer — ``worksheets.variants``.

What these pin:

- a variant is the generator's own card for that seed, priced as a worksheet
  would price it, in the generators' own LaTeX;
- ``problem_id`` + ``seed`` is a stable address: the same pair rebuilds the same
  variant, and a different seed is free to give a different one;
- a compound's memo lives on its parts, never on the shared stem;
- an out-of-scope draw is held back from ``variants`` with the predicate's reasons,
  never shown as something a reader could meet;
- every type in the library can be swept at all.
"""

from __future__ import annotations

import pytest

from content.scope_predicates import PREDICATES
from problem_instantiation_tool.exceptions import ProblemNotFoundError
from worksheets.generate import PROBLEMS, set_card_marks
from worksheets.variants import Sweep, _report, variant, variants

FLAT = "quadratic_inequality"  # one card, one memo
COMPOUND = "hyperbola_properties"  # shared stem, six sub-parts


def test_a_variant_is_the_generators_own_card():
    entry = PROBLEMS[FLAT]
    v = variant(FLAT, 7)
    card = entry.template(v.params, detail="full")
    set_card_marks(card, entry)
    assert v.instruction == card.instruction
    assert v.display_math == card.display_math
    assert v.memo_steps == tuple(card.worked_steps)
    assert v.marks == card.marks


def test_the_same_address_rebuilds_the_same_variant():
    # nothing is stored; a report naming a type and a seed has to be replayable
    assert variant(FLAT, 31) == variant(FLAT, 31)


def test_different_seeds_are_free_to_differ():
    swept = variants(FLAT, range(1, 40)).variants
    assert len({v.display_math for v in swept}) > 1


def test_a_sweep_keeps_the_seeds_it_was_given_in_order():
    seeds = [9, 2, 40, 5]
    assert [v.seed for v in variants(FLAT, seeds).variants] == seeds


def test_a_compound_carries_its_parts_and_no_memo_of_its_own():
    v = variant(COMPOUND, 7)
    assert v.parts, f"{COMPOUND} is a compound"
    # the stem asks nothing on its own account, so it answers nothing
    assert v.memo_steps == ()
    assert all(p.memo_steps for p in v.parts)
    # the headline price is the parts', and each part says how much of it is graded
    assert v.marks == sum(p.marks for p in v.parts)
    assert all(0 <= p.auto_marks <= p.marks for p in v.parts)


def test_a_flat_type_has_a_memo_and_no_parts():
    v = variant(FLAT, 7)
    assert v.parts == ()
    assert v.memo_steps


def test_the_maths_comes_back_unrendered():
    # the KaTeX pass is the expensive half, and a consumer reading the maths wants
    # the source it is built from
    v = variant(FLAT, 7)
    assert "katex" not in (v.display_math + "".join(v.memo_steps)).lower()


def test_an_unknown_type_is_a_loud_miss():
    with pytest.raises(ProblemNotFoundError):
        variant("no_such_problem", 1)
    with pytest.raises(ProblemNotFoundError):
        variants("no_such_problem", [1])


def test_an_out_of_scope_draw_is_held_back_with_its_reasons(monkeypatch):
    # the library's predicates pass on every seed (tests/test_scope.py sweeps 2000
    # each), so the rejection path is reached here by refusing one draw on purpose
    monkeypatch.setitem(PREDICATES, FLAT, lambda inst: ["too easy", "roots equal"])
    swept = variants(FLAT, [4, 5])
    assert swept.variants == ()
    assert [r.seed for r in swept.out_of_scope] == [4, 5]
    assert swept.out_of_scope[0].reasons == ("too easy", "roots equal")
    assert swept.seeds_asked == 2


def test_a_healthy_type_rejects_nothing():
    gated = variants(FLAT, range(1, 40))
    assert gated.out_of_scope == ()
    assert gated.seeds_asked == len(gated.variants)


@pytest.mark.parametrize("problem_id", sorted(PROBLEMS))
def test_every_type_in_the_library_can_be_swept(problem_id):
    swept = variants(problem_id, range(1, 4))
    assert isinstance(swept, Sweep)
    assert swept.seeds_asked == 3
    for v in swept.variants:
        assert v.instruction, f"{problem_id} asks nothing"
        assert v.memo_steps or v.parts, f"{problem_id} answers nothing"


# ── measuring how much a type varies ──────────────────────────────────────────


def test_a_types_variation_is_counted_over_the_seeds_swept():
    swept = variants(FLAT, range(1, 40))
    assert swept.distinct_problems > 1
    assert swept.distinct_answers > 1
    # the whole memo is at least as discriminating as its last line
    assert swept.distinct_memos >= swept.distinct_answers


def test_a_question_that_lives_in_its_diagram_still_counts_as_varying():
    # the *_from_graph family words every draw identically and puts the question in
    # the picture; counting the text alone would call them constant
    swept = variants("parabola_from_graph", range(1, 30))
    assert len({(v.instruction, v.display_math) for v in swept.variants}) == 1
    assert swept.distinct_problems > 20


def test_a_narrow_answer_pool_shows_up_as_answers_far_below_problems():
    # What the measure is for. A categorical type is the honest example: naming the
    # nature of the roots has a handful of answers by construction and always will,
    # so this stays a demonstration rather than something to go and "fix".
    swept = variants("discriminant_nature", range(1, 61))
    assert swept.distinct_answers <= 6
    assert swept.distinct_problems > 40


def test_depreciation_to_zero_keeps_a_pool_worth_drawing_from():
    # This type answers ⌈1/i⌉ and nothing else, so its rate menu *is* its answer
    # pool. It once drew four rates, which gave a class of thirty students four
    # answers across problems that looked different. A floor, not a pin: widening
    # further is welcome, narrowing back is the regression.
    swept = variants("finance_depreciation_to_zero", range(1, 61))
    assert swept.distinct_answers >= 14
    assert swept.distinct_problems > 45


def test_the_report_puts_the_narrowest_first():
    lines = _report([FLAT, "finance_depreciation_to_zero"], 40).splitlines()
    assert "answers" in lines[0] and "problems" in lines[0]
    assert "finance_depreciation_to_zero" in lines[1]
    assert FLAT in lines[2]
