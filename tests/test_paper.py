"""
Paper-assembly layer — ``worksheets.paper``.

Covers the per-paper marking-scheme model added alongside the M/J P1 spine:
``PaperSlot`` construction invariants, the ``auto_marks`` reconciliation in
``build_paper`` (a false coverage claim raises; an unacknowledged divergence
warns; a correct claim resolves the auto/manual split), and a regression guard
that the shipped 2025 M/J P1 manifest builds with **zero** calibration warnings.

The generator canonical totals these tests pin (quadratic_formula = 2, etc.) are
the ``verifier_spec`` sums — the answer-value marks a verifier step covers — not
the paper's headline part-marks.
"""

import re

import pytest

from worksheets.cards import ProblemCard, SubPart
from worksheets.paper import (
    _MJ2025_P1,
    DRAFT_PAPERS,
    PAPERS,
    PaperSlot,
    PaperSpec,
    PartPick,
    RenderedSlot,
    StaticContent,
    _expand_compound,
    _masthead_html,
    _slot_html,
    build_paper,
    question_of,
    shows_result,
)

_STATIC = StaticContent(
    instruction="Prove that $x = x$.",
    memo_steps=("x = x",),
)


def _spec(*slots: PaperSlot) -> PaperSpec:
    return PaperSpec(title="T", source="src", slots=slots)


# --- PaperSlot construction invariants --------------------------------------


def test_slot_requires_exactly_one_source():
    with pytest.raises(ValueError, match="exactly one"):
        PaperSlot("1", 3, "t")  # neither problem_id nor static
    with pytest.raises(ValueError, match="exactly one"):
        PaperSlot("1", 3, "t", problem_id="quadratic_formula", static=_STATIC)


def test_auto_marks_meaningless_on_static_slot():
    with pytest.raises(ValueError, match="static"):
        PaperSlot("1", 3, "t", static=_STATIC, auto_marks=1)


def test_auto_marks_cannot_exceed_slot_marks():
    with pytest.raises(ValueError, match="can't auto-grade more"):
        PaperSlot("1", 3, "t", problem_id="quadratic_formula", auto_marks=4)


def test_auto_marks_cannot_be_negative():
    with pytest.raises(ValueError, match="must be in"):
        PaperSlot("1", 3, "t", problem_id="quadratic_formula", auto_marks=-1)


def test_total_marks_sums_slots():
    spec = _spec(
        PaperSlot("1", 3, "t", problem_id="quadratic_formula", auto_marks=2),
        PaperSlot("2", 4, "t", static=_STATIC),
    )
    assert spec.total_marks == 7


# --- build_paper: auto_marks reconciliation ---------------------------------


def test_false_auto_marks_claim_raises():
    # quadratic_formula's canonical total is 2; claiming 3 is a wrong coverage
    # claim and must raise (loud, never silently reconciled).
    spec = _spec(PaperSlot("1", 3, "t", problem_id="quadratic_formula", auto_marks=3))
    with pytest.raises(ValueError, match="canonical total"):
        build_paper(spec, seed=0)


def test_a_slot_prices_a_single_answer_below_its_total():
    # arith_series_sum grades one answer for 3; a 2-mark slot asks the same
    # answer, and the slot, not the card, sets what it is worth
    spec = _spec(PaperSlot("1", 2, "t", problem_id="arith_series_sum", auto_marks=2))
    rs = build_paper(spec, seed=0)[0]
    assert (rs.auto_marks, rs.manual_marks, rs.warnings) == (2, 0, [])


def test_a_slot_cannot_price_a_single_answer_at_nothing():
    spec = _spec(PaperSlot("1", 2, "t", problem_id="arith_series_sum", auto_marks=0))
    with pytest.raises(ValueError, match="single answer"):
        build_paper(spec, seed=0)


def test_a_slot_cannot_reprice_a_card_with_several_answers():
    # trig_cast_ratios grades sin, cos and tan for 1 each: which one would the
    # 2 marks pay for? That is a part pick, not a price.
    spec = _spec(PaperSlot("1", 2, "t", problem_id="trig_cast_ratios", auto_marks=2))
    with pytest.raises(ValueError, match="canonical total"):
        build_paper(spec, seed=0)


def test_auto_marks_on_a_compound_slot_raises():
    # a compound's engine-graded marks come from its parts, so a slot-level claim
    # would be ignored; declaring one is a misconfiguration, not a no-op
    for auto in (6, 3):
        spec = _spec(
            PaperSlot("1", 12, "t", problem_id="regression_line", auto_marks=auto)
        )
        with pytest.raises(ValueError, match="compound"):
            build_paper(spec, seed=0)


def test_correct_auto_marks_resolves_manual_split():
    spec = _spec(PaperSlot("1", 3, "t", problem_id="quadratic_formula", auto_marks=2))
    rs = build_paper(spec, seed=0)[0]
    assert rs.auto_marks == 2
    assert rs.manual_marks == 1
    assert rs.mark_warning is None
    assert rs.warnings == []


def test_unacknowledged_divergence_warns_not_raises():
    # marks (3) diverge from the generator total (2) with no auto_marks declared:
    # a calibration gap surfaced loudly, but not fatal.
    spec = _spec(PaperSlot("1", 3, "t", problem_id="quadratic_formula"))
    rs = build_paper(spec, seed=0)[0]
    assert rs.mark_warning is not None
    assert "declare auto_marks" in rs.mark_warning
    assert rs.warnings == [rs.mark_warning]
    # resolved auto falls back to the generator total; the gap is the manual mark
    assert rs.auto_marks == 2
    assert rs.manual_marks == 1


def test_fully_covered_slot_has_no_warning_and_no_manual():
    # marks == generator total, auto_marks unset: the common, fully-covered case.
    spec = _spec(PaperSlot("1", 2, "t", problem_id="quadratic_formula"))
    rs = build_paper(spec, seed=0)[0]
    assert rs.mark_warning is None
    assert rs.auto_marks == 2
    assert rs.manual_marks == 0


# --- build_paper: static passthrough ----------------------------------------


def test_static_slot_passes_through_unmarked():
    spec = _spec(PaperSlot("1", 3, "t", static=_STATIC))
    rs = build_paper(spec, seed=0)[0]
    assert not rs.generated
    assert rs.auto_marks is None
    assert rs.manual_marks == 0  # no verifier, no split — hand-marked in full
    assert rs.instruction == _STATIC.instruction
    assert rs.memo_steps == list(_STATIC.memo_steps)


def test_generated_slot_carries_a_memo():
    spec = _spec(PaperSlot("1", 2, "t", problem_id="quadratic_formula"))
    rs = build_paper(spec, seed=0)[0]
    assert rs.generated
    assert rs.instruction  # engine-authored stem
    assert rs.memo_steps  # engine-derived worked memo


# --- regression guard: the shipped paper is clean ---------------------------


def test_shipped_mj_p1_builds_without_calibration_warnings():
    rendered = build_paper(_MJ2025_P1, seed=0)
    warnings = [w for rs in rendered for w in rs.warnings]
    assert warnings == [], warnings


def test_shipped_mj_p1_marks_reconcile_per_slot():
    for rs in build_paper(_MJ2025_P1, seed=0):
        if rs.is_stem:
            # a compound's shared stem carries no marks of its own
            assert rs.slot.marks == 0 and rs.auto_marks is None
        elif rs.generated:
            # every generated slot's marks fully split into auto + manual
            assert rs.auto_marks is not None
            assert rs.auto_marks + rs.manual_marks == rs.slot.marks
        else:
            assert rs.auto_marks is None


def test_shipped_mj_p1_is_deterministic_per_seed():
    a = build_paper(_MJ2025_P1, seed=11)
    b = build_paper(_MJ2025_P1, seed=11)
    assert [rs.instruction for rs in a] == [rs.instruction for rs in b]


# --- compound (shared-stem) slots -------------------------------------------


def _compound_card(subparts, *, graph="<svg/>"):
    return ProblemCard(
        instruction="shared stem",
        display_math="f(x)=...",
        worked_steps=[],
        graph_svg=graph,
        subparts=subparts,
    )


def _sp(suffix, marks, auto):
    return SubPart(suffix, f"do {suffix}", marks, [f"memo {suffix}"], auto_marks=auto)


def test_expand_emits_stem_plus_one_slot_per_subpart():
    slot = PaperSlot("4", 5, "compound", problem_id="x")
    card = _compound_card([_sp("1", 2, 2), _sp("2", 3, 1)])
    out = _expand_compound(slot, card, gen_marks=3)
    assert [rs.slot.number for rs in out] == ["4", "4.1", "4.2"]
    stem = out[0]
    assert stem.is_stem and stem.slot.marks == 0 and stem.graph_svg == "<svg/>"
    # only the stem carries the diagram; sub-parts inherit none of it
    assert all(rs.graph_svg is None for rs in out[1:])
    # each sub-part carries its own headline + auto split and its memo
    assert (out[1].slot.marks, out[1].auto_marks) == (2, 2)
    assert (out[2].slot.marks, out[2].auto_marks) == (3, 1)
    assert out[2].memo_steps == ["memo 2"]


def test_expand_rejects_auto_sum_not_matching_canonical():
    slot = PaperSlot("4", 5, "compound", problem_id="x")
    card = _compound_card([_sp("1", 2, 2), _sp("2", 3, 2)])  # auto 4, canonical 3
    with pytest.raises(ValueError, match="auto_marks sum 4 ≠"):
        _expand_compound(slot, card, gen_marks=3)


def test_expand_rejects_headline_sum_not_matching_slot():
    slot = PaperSlot("4", 6, "compound", problem_id="x")  # slot says 6
    card = _compound_card([_sp("1", 2, 2), _sp("2", 3, 1)])  # sub-parts sum 5
    with pytest.raises(ValueError, match="marks sum 5 ≠ slot marks 6"):
        _expand_compound(slot, card, gen_marks=3)


# --- compound part picks (composable compounds, step 4) ---------------------


def _keyed_card():
    # parts a (2 marks, 2 auto), b (3, 1), c (1, 0), in that default order
    return _compound_card(
        [
            SubPart(str(i), f"do {k}", m, [f"memo {k}"], auto_marks=a, part=k)
            for i, (k, m, a) in enumerate([("a", 2, 2), ("b", 3, 1), ("c", 1, 0)], 1)
        ]
    )


def test_picks_choose_reorder_and_renumber_the_parts():
    slot = PaperSlot("4", 3, "compound", problem_id="x", parts=("c", "a"))
    out = _expand_compound(slot, _keyed_card(), gen_marks=2)
    assert [rs.slot.number for rs in out] == ["4", "4.1", "4.2"]
    assert [rs.instruction for rs in out[1:]] == ["do c", "do a"]
    assert [(rs.slot.marks, rs.auto_marks) for rs in out[1:]] == [(1, 0), (2, 2)]


def test_a_pick_can_restate_its_marks_and_number():
    parts = (PartPick("a", marks=4, suffix="3.1"), "c")
    slot = PaperSlot("4", 5, "compound", problem_id="x", parts=parts)
    out = _expand_compound(slot, _keyed_card(), gen_marks=2)
    assert [rs.slot.number for rs in out] == ["4", "4.3.1", "4.2"]
    assert (out[1].slot.marks, out[1].auto_marks, out[1].manual_marks) == (4, 2, 2)


@pytest.mark.parametrize(
    "parts, match",
    [
        (("a", "a"), "picked more than once"),
        (("a", "z"), r"has no parts \['z'\]"),
        ((PartPick("a", marks=1),), "engine grades 2"),
        ((PartPick("c", marks=0),), "worth something"),
    ],
    ids=["repeated", "unknown", "below-auto", "worthless"],
)
def test_a_pick_the_compound_cannot_honour_is_loud(parts, match):
    slot = PaperSlot("4", 4, "compound", problem_id="x", parts=parts)
    with pytest.raises(ValueError, match=match):
        _expand_compound(slot, _keyed_card(), gen_marks=2)


def test_a_stand_in_reaches_each_part_and_a_pick_can_name_its_own():
    parts = (PartPick("a", stand_in="direction"), "c")
    slot = PaperSlot("4", 3, "compound", problem_id="x", parts=parts)
    out = _expand_compound(slot, _keyed_card(), gen_marks=2)
    assert [rs.slot.stand_in for rs in out[1:]] == ["direction", None]
    slot = PaperSlot("4", 3, "compound", problem_id="x", parts=parts, stand_in="figure")
    out = _expand_compound(slot, _keyed_card(), gen_marks=2)
    assert [rs.slot.stand_in for rs in out[1:]] == ["direction", "figure"]


def test_a_stand_in_names_a_known_kind():
    with pytest.raises(ValueError, match="stand_in 'vibes'"):
        PaperSlot("1", 3, "t", problem_id="x", stand_in="vibes")
    with pytest.raises(ValueError, match="part 'a': stand_in 'vibes'"):
        PaperSlot("1", 3, "t", problem_id="x", parts=(PartPick("a", stand_in="vibes"),))


def test_parts_are_meaningless_on_a_static_slot():
    with pytest.raises(ValueError, match="static"):
        PaperSlot("1", 3, "t", static=_STATIC, parts=("a",))


def test_parts_when_given_pick_at_least_one():
    with pytest.raises(ValueError, match="at least one"):
        PaperSlot("1", 3, "t", problem_id="x", parts=())


def test_parts_on_a_non_compound_slot_are_loud():
    spec = _spec(PaperSlot("1", 2, "t", problem_id="quadratic_formula", parts=("a",)))
    with pytest.raises(ValueError, match="not a compound"):
        build_paper(spec, seed=0)


def test_a_real_compound_slot_asks_a_subset_of_its_parts():
    # regression_line in another year's Q1 shape: line, predict, r — without the
    # scatter plot or the intercept reason. Picking changes neither the draw nor
    # any part's text, marks or memo; only which parts appear, and their numbers.
    full_slot = PaperSlot("1", 12, "t", problem_id="regression_line")
    full = build_paper(_spec(full_slot), seed=5)
    parts = ("line", "predict", "r")
    slot = PaperSlot("1", 6, "t", problem_id="regression_line", parts=parts)
    picked = build_paper(_spec(slot), seed=5)
    assert picked[0].is_stem and picked[0].instruction == full[0].instruction
    assert [rs.slot.number for rs in picked] == ["1", "1.1", "1.2", "1.3"]
    twins = {rs.instruction: rs for rs in full[1:]}
    for rs in picked[1:]:
        twin = twins[rs.instruction]
        assert (rs.slot.marks, rs.auto_marks, rs.memo_steps) == (
            twin.slot.marks,
            twin.auto_marks,
            twin.memo_steps,
        )


def test_a_wholly_hand_marked_pick_grades_nothing():
    slot = PaperSlot("1", 3, "t", problem_id="regression_line", parts=("scatter",))
    rs = build_paper(_spec(slot), seed=5)[1]
    assert (rs.slot.number, rs.auto_marks, rs.manual_marks) == ("1.1", 0, 3)


@pytest.mark.parametrize("seed", [1, 7, 412])
def test_the_2024_nov_p1_draft_asks_what_the_library_fills(seed):
    # The draft's whole claim is "these are the slots we can fill today, at these
    # marks". Pinning the list is what makes that claim checkable: widening a pool
    # or composing a compound must not quietly change which of another year's
    # questions we reach, and a slot appearing here for free is a result worth
    # having to notice rather than a diff worth ignoring.
    rendered = build_paper(PAPERS["2024_nov_p1"], seed=seed)
    asked = [
        (rs.slot.number, rs.slot.marks, rs.auto_marks)
        for rs in rendered
        if not rs.is_stem
    ]
    assert asked == [
        ("1.1.1", 2, 2),
        ("1.1.2", 4, 2),
        ("1.1.3", 4, 3),
        ("1.1.4", 5, 4),
        ("1.1.5", 4, 3),
        ("1.2", 5, 4),
        ("1.3", 3, 1),
        ("2.1.1", 2, 1),
        # the Σ equation: its value graded, the Σ itself by hand
        ("2.1.2", 4, 1),
        ("2.2.1", 3, 2),
        ("2.2.2", 5, 3),
        ("3.1", 2, 2),
        ("3.2", 4, 3),
        ("3.3", 4, 3),
        ("4.1", 2, 1),
        ("4.2", 1, 1),
        ("4.3", 3, 0),
        ("4.4", 3, 2),
        ("5.1", 1, 1),
        ("5.2", 2, 1),
        ("5.3", 2, 1),
        ("5.4", 3, 2),
        ("5.5", 2, 0),
        ("6.1", 3, 2),
        # a show-that on some seeds: then none of it is the engine's
        ("6.2", 3, 0 if shows_result("2024 November P1", "6.2", seed) else 2),
        ("6.3", 4, 1),
        ("6.4", 5, 1),
        ("7.1", 3, 3),
        ("7.2", 2, 2),
        ("7.3.1", 2, 2),
        ("7.3.2", 7, 3),
        ("8.1.1", 2, 2),
        ("8.1.2", 4, 3),
        ("8.2", 3, 3),
        ("8.3.1", 5, 5),
        ("8.3.2", 1, 0),
        ("8.3.3", 3, 1),
        ("9.1", 2, 2),
        ("9.2", 2, 2),
        ("9.3", 2, 2),
        ("9.4", 2, 2),
        ("10.1", 3, 2),
        ("10.2", 5, 3),
        ("11.1", 3, 2),
        ("11.2", 2, 2),
        ("11.3", 4, 3),
        ("12.1", 2, 1),
        ("12.2", 4, 1),
        ("12.3", 2, 2),
    ]
    assert not [w for rs in rendered for w in rs.warnings]


def test_the_2024_nov_p1_draft_reaches_this_much_of_the_source():
    # The number this whole exercise is for. 150 is the source's total (a fact off
    # its cover page, the numbers-and-citation case the provenance rule allows);
    # the coverage doc classed only 14 of those marks as fitting as-is, so most of
    # the 96 comes from stand-ins whose cost is written next to each slot. When the
    # generalising pass lands after 2023, this is the number that has to move.
    rendered = build_paper(PAPERS["2024_nov_p1"], seed=0)
    asked = [rs for rs in rendered if not rs.is_stem]
    # Q2.1 whole (arithmetic_series, 2026-11-02): 96/70 → 100/70; 2.1.2 adds a
    # graded value, and 2.1.1's substitution is now marked by hand. Q2.2
    # (quad_pattern_from_differences, 2026-11-02): 100/70 → 108/75. Q9 on its own
    # stem (cubic_graph_positive_roots, 2026-11-04): every mark an answer, → 108/78. Q10
    # whole (speed_distance, 2026-11-04): the 3-mark stand-in becomes the 8-mark
    # question, → 113/80. Q1.1.1 (factorised_roots, 2026-11-14): → 115/82. Q8.3 whole
    # (parabola_inverse, 2026-11-14): → 119/83. Q4 whole
    # (exponential_point_image, 2026-11-15): → 125/84. Q11 whole
    # (venn_totals_independence, 2026-11-15): the 4-mark stand-in becomes the
    # 9-mark question, → 130/89. Q12 whole (code_slot_counting, 2026-11-15): the
    # gap filled, → 138/93. Q7.3 whole (loan_extra_payment, 2026-11-15): the flat
    # 7.3.1 card becomes the loan stem with 7.3.2, → 145/96
    # Q5.5 (hand-marked transformation, 2026-11-15): → 147/96. Q1.3
    # (telescoping_product, 2026-11-15): the last gap filled, → 150/97; 6.2 is a
    # show-that at this seed (2027-01-01), its 2 engine marks by hand, → 150/95
    assert sum(rs.slot.marks for rs in asked) == 150
    assert sum(rs.auto_marks or 0 for rs in asked) == 95


@pytest.mark.parametrize("seed", [1, 7, 412])
def test_the_2024_nov_p2_draft_asks_what_the_library_fills(seed):
    rendered = build_paper(PAPERS["2024_nov_p2"], seed=seed)
    asked = [
        (rs.slot.number, rs.slot.marks, rs.auto_marks)
        for rs in rendered
        if not rs.is_stem
    ]
    assert asked == [
        ("1.1", 3, 2),
        ("1.2", 1, 1),
        ("1.3", 2, 1),
        ("1.4", 1, 1),
        ("1.5", 1, 1),
        ("1.6", 2, 1),
        ("2.1", 1, 1),
        ("2.2", 1, 1),
        ("2.3", 2, 2),
        ("2.4", 2, 0),
        ("2.5", 2, 2),
        ("2.6", 2, 2),
        ("3.1", 2, 1),
        ("3.2", 2, 1),
        # a show-that on some seeds: then none of it is the engine's
        ("3.3", 1, 0 if shows_result("2024 November P2", "3.3", seed) else 1),
        ("3.4", 2, 1),
        ("3.5", 2, 1),
        ("3.6", 4, 1),
        ("3.7", 6, 2),
        ("4.1", 2, 2),
        ("4.2", 4, 3),
        ("4.3", 4, 1),
        ("4.4", 2, 0),
        ("4.5", 5, 5),
        ("4.6", 3, 2),
        ("5.1.1", 2, 2),
        ("5.1.2", 2, 2),
        ("5.1.3", 4, 4),
        ("5.2", 4, 4),
        ("6.1.1", 2, None),
        ("6.1.2", 6, None),
        ("6.2", 6, 2),
        ("6.3.1", 3, 3),
        ("6.3.2", 1, 1),
        ("7.1", 1, 1),
        ("7.2", 2, 2),
        ("7.3.1", 1, 1),
        ("7.3.2", 3, 0),
        ("7.4", 4, 0),
        ("8.1", 2, 1),
        ("8.2", 7, 1),
        ("9.1", 2, 2),
        ("9.2", 4, 0),
        ("10.1", 6, None),
        ("10.2.1", 5, 0),
        ("10.2.2", 4, 1),
        ("11.1", 6, 0),
        ("11.2", 4, 0),
        ("11.3", 4, 0),
        ("11.4", 6, 0),
    ]
    assert not [w for rs in rendered for w in rs.warnings]


def test_the_2024_nov_p2_draft_reaches_this_much_of_the_source():
    # The P1 sibling of this number is 66 of 150, reached from nothing by stand-ins
    # alone. Here the same sweep moved 57 to 63: P2's remainder is maths the library
    # does not do, not compositions it has not been asked for. The two numbers
    # together are what the generalising pass is being aimed at. Q4 whole (the
    # circle compound, 2026-11-01) took it from 63 to 70, and Q1 whole (1.6's
    # shortfall, regression_target) to 72, and 2.1–2.5 (ogive_reading) to 80, and
    # Q7 whole (tan_and_double_angle, 2026-11-07) to 90, and Q5.1 whole
    # (terminal_arm_compound, 2026-11-07, replacing a 4-mark stand-in) to 94/50, and
    # Q6.3 whole (double_angle_extreme, 2026-11-07) to 98/54, and Q5.2
    # (double_angle_in_p) to 102/58, and Q6.2 whole (root_trig_quadratic,
    # 2026-11-08) to 108/60, and Q8 whole (building_worker, 2026-11-08) to 117/62,
    # and Q11 whole (touching_circles_tangent, 2026-11-17, all hand-marked) to
    # 137/62, and Q9 whole (cyclic_quad_half_angle, 2026-11-17, replacing a
    # 2-mark stand-in; 9.2 by hand) to 141/62, and Q10.2 whole
    # (diameter_chord_proportion, 2026-11-18; the length engine-graded) to 150/63:
    # the whole paper. 3.3 is a show-that at this seed (2027-01-01): → 150/62.
    rendered = build_paper(PAPERS["2024_nov_p2"], seed=0)
    asked = [rs for rs in rendered if not rs.is_stem]
    assert sum(rs.slot.marks for rs in asked) == 150
    assert sum(rs.auto_marks or 0 for rs in asked) == 62


@pytest.mark.parametrize("seed", [1, 7, 412])
def test_the_2023_nov_p1_draft_asks_what_the_library_fills(seed):
    # Built cold after axes A–D, with nothing added to the library for it: the
    # list is the measurement, so a slot appearing or vanishing must be noticed.
    rendered = build_paper(PAPERS["2023_nov_p1"], seed=seed)
    asked = [
        (rs.slot.number, rs.slot.marks, rs.auto_marks)
        for rs in rendered
        if not rs.is_stem
    ]
    assert asked == [
        ("1.1.1", 3, 3),
        ("1.1.2", 4, 2),
        ("1.1.3", 4, 3),
        # 1.1.4 came after the cold build: the one display option it waited on
        ("1.1.4", 4, 3),
        # Q1.2 whole (reciprocal_simultaneous, 2026-11-14)
        ("1.2", 5, 2),
        # Q1.3 whole (exponential_equation_two_unknowns, 2026-11-11)
        ("1.3", 4, 2),
        ("2.1.1", 3, 2),
        ("2.1.2", 2, 1),
        ("2.1.3", 3, 2),
        # show-thats: the printed results are never graded
        ("2.2.1", 2, 1),
        ("2.2.2", 3, 0),
        ("2.2.3", 3, 2),
        ("3.1.1", 1, 1),
        # a geometric Σ solved for k; its Sₖ substitution is hand-marked
        ("3.1.2", 4, 3),
        ("3.2", 5, 3),
        # Q4 on one stem (exponential_and_line, 2026-11-09)
        ("4.1", 1, 1),
        ("4.2", 2, 1),
        ("4.3", 3, 2),
        ("4.4", 3, 1),
        ("4.5", 1, 1),
        ("4.6", 2, 1),
        ("4.7", 2, 1),
        # Q5 on one stem (parabola_hyperbola, 2026-11-08)
        ("5.1", 2, 2),
        ("5.2", 2, 1),
        ("5.3", 1, 1),
        ("5.4", 1, 1),
        ("5.5", 3, 1),
        ("5.6", 5, 1),
        ("5.7", 4, 1),
        # Q6.1 whole (monthly_growth_rate, 2026-11-14)
        ("6.1.1", 3, 1),
        ("6.1.2", 2, 1),
        ("6.2.1", 2, 2),
        ("6.2.2", 4, 4),
        ("6.3", 5, 5),
        ("7.1", 5, 5),
        ("7.2.1", 2, 2),
        ("7.2.2", 3, 3),
        ("7.3", 3, 3),
        # Q8 on one stem (cubic_inflection_tangent, 2026-11-04)
        ("8.1", 4, 3),
        ("8.2", 4, 0),
        ("8.3", 2, 2),
        ("8.4", 6, 4),
        ("8.5", 2, 1),
        # Q9 on one stem (poster_margins, 2026-11-11)
        ("9.1", 3, 1),
        ("9.2", 3, 2),
        ("10.1.1", 2, 1),
        ("10.1.2", 2, 1),
        # Q10.2 on one stem (conditional_tree, 2026-11-12)
        ("10.2.1", 3, 3),
        ("10.2.2", 3, 1),
        # Q10.3 on one stem (line_gap_arrangement, 2026-11-10)
        ("10.3.1", 1, 1),
        ("10.3.2", 4, 1),
    ]
    assert not [w for rs in rendered for w in rs.warnings]


def test_the_2023_nov_p1_draft_reaches_this_much_of_the_source():
    # The generalisation test: the 2026-09-13 triage classed 22 of 150 as fitting
    # as-is. 2024 P1 reached 66 from its triage's 14 before any axis work. Cold,
    # it was 68/56; 1.1.4's display option (after the measurement) adds 4/3.
    rendered = build_paper(PAPERS["2023_nov_p1"], seed=0)
    asked = [rs for rs in rendered if not rs.is_stem]
    # Q2.1 on one stem (arithmetic_series, 2026-11-02): 2.1.2's substitution is
    # now hand-marked, 59 → 58. Q2.2 (quad_pattern_show, 2026-11-02): 72/58 → 80/61.
    # Q3.1 (geo_sigma_upper_limit, 2026-11-03): 80/61 → 84/64.
    # Q3.2 (linked_series_first_term, 2026-11-03): 84/64 → 89/67
    # Q8 (cubic_inflection_tangent, 2026-11-04): 89/67 → 97/73
    # Q5 (parabola_hyperbola, 2026-11-08): 97/73 → 115/81
    # Q4 (exponential_and_line, 2026-11-09): 115/81 → 129/89
    # Q10.3 (line_gap_arrangement, 2026-11-10): 129/89 → 133/90
    # Q1.3 (exponential_equation_two_unknowns, 2026-11-11): 133/90 → 137/92
    # Q7.3 (cubic_positive_gradient, 2026-11-11): 137/92 → 140/95
    # Q9 (poster_margins, 2026-11-11): 9.1 in, 9.2's stand-in replaced: 143/95
    # Q8.2 (the cubic's sketch, hand-marked, 2026-11-12): 143/95 → 147/95
    # Q10.2 (conditional_tree, 2026-11-12): 10.2.1 in, the stand-in replaced: 150/95
    # the tree's three complements engine-graded (2026-11-12): 150/98
    # Q1.2 (reciprocal_simultaneous, 2026-11-14): the conic stand-in's 4 engine
    # marks were its own shape's; the source's answers are 2: 150/96
    # Q6.1 (monthly_growth_rate, 2026-11-14): the stand-ins paid every mark for
    # the answer; the memo's answer marks are 2 of 5: 150/93
    assert sum(rs.slot.marks for rs in asked) == 150
    assert sum(rs.auto_marks or 0 for rs in asked) == 93


@pytest.mark.parametrize("seed", [1, 7, 412])
def test_the_2023_nov_p2_draft_asks_what_the_library_fills(seed):
    rendered = build_paper(PAPERS["2023_nov_p2"], seed=seed)
    asked = [
        (rs.slot.number, rs.slot.marks, rs.auto_marks)
        for rs in rendered
        if not rs.is_stem
    ]
    assert asked == [
        ("1.1", 3, 2),
        ("1.2", 2, 1),
        ("1.3", 1, 1),
        ("1.4", 1, 1),
        ("1.5.1", 2, 1),
        ("1.5.2", 1, 1),
        ("1.5.3", 2, 1),
        ("2.1", 2, 2),
        ("2.2", 1, 1),
        ("2.3", 1, 1),
        ("2.4", 4, 1),
        ("3.1", 2, 1),
        ("3.2", 2, 1),
        ("3.3", 2, 1),
        ("3.4", 3, 2),
        ("3.5", 3, 1),
        ("3.6", 3, 2),
        ("3.7", 3, 2),
        ("3.8", 2, 1),
        ("4.1", 2, 0),
        ("4.2", 3, 2),
        ("4.3", 4, 2),
        ("4.4", 3, 2),
        ("4.5", 4, 2),
        ("4.6", 4, 2),
        ("5.1.1", 3, 3),
        ("5.1.2", 3, 3),
        ("5.1.3", 3, 3),
        ("5.2.1", 4, 0),
        ("5.2.2", 2, 2),
        ("5.2.3", 2, 2),
        ("5.3.1", 3, 0),
        ("5.3.2", 5, 0),
        ("5.4", 6, 1),
        ("6.1", 1, 1),
        ("6.2", 2, 1),
        ("6.3.1", 2, 2),
        ("6.3.2", 2, 2),
        ("6.4", 3, 2),
        ("6.5", 2, 2),
        ("7.1", 2, 1),
        ("7.2", 2, 0),
        ("7.3", 3, 1),
        ("8.1", 5, None),
        ("8.2", 5, 1),
        ("8.3.1", 2, 2),
        ("8.3.2", 4, 1),
        ("9.1", 3, 1),
        ("9.2", 3, 0),
        ("9.3", 3, 1),
        ("10.1", 5, 0),
        ("10.2", 4, 0),
        ("10.3", 6, 0),
    ]
    assert not [w for rs in rendered for w in rs.warnings]


def test_the_2023_nov_p2_draft_reaches_this_much_of_the_source():
    # The triage classed 3 of 150 as fitting as-is; 2024 P2 reached 63. Q4 whole
    # (2026-11-02) took it from 53/31, Q2 whole (grouped_absent) to 69/39, and Q1
    # whole (regression_spread, 2026-11-06) to 70/40, and Q6 whole
    # (sine_and_shifted_cosine, 2026-11-07) to 77/45, and Q5.1 whole
    # (ratio_double_reduction, 2026-11-07) to 86/54, and Q5.2 whole
    # (quotient_identity, 2026-11-08) to 88/56, and Q5.3 whole
    # (sine_compound_equation, 2026-11-08, hand-marked) to 93/56, and Q5.4 whole
    # (triple_angle_quotient, 2026-11-08) to 99/57, and Q7 whole
    # (mast_area_angle, 2026-11-08) to 106/59, and Q3 whole
    # (right_triangle_circumcentre, 2026-11-09) to 115/60, and Q8.2
    # (centre_cyclic_quad_in_x, 2026-11-18) to 120/61, and Q8.3
    # (chord_through_small_circle, 2026-11-18) to 126/64, and Q9 whole
    # (parallelogram_produced_side, 2026-11-18) to 135/66, and Q10 whole
    # (isosceles_cyclic_two_tangents, 2026-11-18, hand-marked) to 150/66.
    rendered = build_paper(PAPERS["2023_nov_p2"], seed=0)
    asked = [rs for rs in rendered if not rs.is_stem]
    assert sum(rs.slot.marks for rs in asked) == 150
    assert sum(rs.auto_marks or 0 for rs in asked) == 66


def test_draft_papers_stay_off_the_demo_site():
    # the demo lists PAPERS only, so a draft id there would put it on the site
    assert not set(DRAFT_PAPERS) & set(PAPERS)


@pytest.mark.parametrize("pid", sorted({**PAPERS, **DRAFT_PAPERS}))
def test_a_paper_heading_names_its_sitting_in_plain_words(pid):
    # "Mathematics P1 · May/June 2026", from the paper's own source; no em dashes
    # and no "variable instantiation" in what prints at the top
    spec = {**PAPERS, **DRAFT_PAPERS}[pid]
    if spec.curriculum == "cambridge":
        # "Mathematics 0580 P4 · Specimen 2025", from "Cambridge 0580 2025 Specimen
        # P4"; "Physics 0625 P42 · May/June 2026" from "… 2026 May/June P42"
        syllabus, year, sitting, n = re.match(
            r"Cambridge (\d{4}) (\d{4}) (\S+) P(\d+)", spec.source
        ).groups()
        subject = {"0580": "Mathematics", "0625": "Physics"}[syllabus]
        assert spec.title.startswith(f"{subject} {syllabus} P{n} · {sitting} {year}")
    else:
        year, sitting, n = re.match(
            r"(\d{4}) (May/June|November) P(\d)", spec.source
        ).groups()
        assert spec.title.startswith(f"Mathematics P{n} · {sitting} {year}")
    head = _masthead_html(spec, seed=7)
    assert "—" not in head and "instantiation" not in head.lower()
    assert f"{spec.total_marks} marks" in head


def test_shipped_q4_is_one_shared_hyperbola_across_subparts():
    # the whole point of the compound: 4.6's AA' is built from 4.5's A, so the
    # sub-parts must come from ONE instantiation. Re-derive the link from the memos.
    built = build_paper(_MJ2025_P1, seed=3)
    q4 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "4"}
    assert set(q4) == {"4", "4.1", "4.2", "4.3", "4.4", "4.5", "4.6"}
    assert q4["4"].is_stem and q4["4"].graph_svg  # diagram shown once, on the stem
    # A appears in 4.5's memo and its reflection drives 4.6 — a shared-f coupling
    assert any("A = (" in s for s in q4["4.5"].memo_steps)
    assert any("AA'" in s for s in q4["4.6"].memo_steps)
    # header marks are counted once (stem is 0): 2+2+2+4+3+2 = 15
    assert sum(rs.slot.marks for rs in built if rs.slot.number.startswith("4")) == 15


def test_shipped_q4_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=3)
    q4 = [rs for rs in built if rs.slot.number.startswith("4.")]
    assert sum(rs.auto_marks for rs in q4) == 9  # engine-graded (canonical)
    assert sum(rs.manual_marks for rs in q4) == 6  # hand-marked method lines


def test_shipped_q5_is_one_shared_parabola_across_subparts():
    # the second compound: one downward f is instantiated once; 5.1 finds it, 5.2
    # reads its no-real-roots k region, 5.3 reflects it — all off a single stem.
    built = build_paper(_MJ2025_P1, seed=3)
    q5 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "5"}
    assert set(q5) == {"5", "5.1", "5.2", "5.3"}
    assert q5["5"].is_stem and q5["5"].graph_svg  # diagram shown once, on the stem
    # header marks are counted once (stem is 0): 3 + 2 + 4 = 9
    assert sum(rs.slot.marks for rs in built if rs.slot.number.startswith("5")) == 9


def test_shipped_q5_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=3)
    q5 = [rs for rs in built if rs.slot.number.startswith("5.")]
    assert sum(rs.auto_marks for rs in q5) == 2  # engine-graded (canonical)
    assert sum(rs.manual_marks for rs in q5) == 7  # hand-marked (incl. 5.3 sketch)


def test_shipped_q6_is_two_functions_on_one_shared_stem():
    # the third compound, and the first with TWO curves: f (exponential) and g
    # (line) meeting at A, coupled through the g⁻¹-through-B hook (6.3 reads B off f).
    built = build_paper(_MJ2025_P1, seed=3)
    q6 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "6"}
    assert set(q6) == {"6", "6.1", "6.2", "6.3", "6.4"}
    assert q6["6"].is_stem and q6["6"].graph_svg  # both curves drawn once, on the stem
    assert sum(rs.slot.marks for rs in built if rs.slot.number.startswith("6")) == 11


def test_shipped_q6_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=3)
    q6 = [rs for rs in built if rs.slot.number.startswith("6.")]
    assert sum(rs.auto_marks for rs in q6) == 6  # engine-graded (canonical)
    assert sum(rs.manual_marks for rs in q6) == 5  # hand-marked method lines


def test_shipped_q8_is_four_independent_derivative_slots():
    # unlike Q4-Q6, Q8 is NOT a compound: four separate functions, no shared stem
    built = build_paper(_MJ2025_P1, seed=2)
    q8 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "8"}
    assert set(q8) == {"8.1", "8.2.1", "8.2.2", "8.3"}
    assert not any(rs.is_stem for rs in q8.values())  # no stem → not a compound
    assert sum(rs.slot.marks for rs in q8.values()) == 17


def test_shipped_q8_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=2)
    q8 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "8"}
    # the three differentiations grade their whole answer-value (fully auto)
    for n in ("8.1", "8.2.1", "8.2.2"):
        assert q8[n].manual_marks == 0
        assert q8[n].auto_marks == q8[n].slot.marks
    # 8.3 grades only the two answers a, b (2 of 6); the rest is hand-marked method
    assert q8["8.3"].auto_marks == 2 and q8["8.3"].manual_marks == 4


def test_shipped_q9_is_one_shared_cubic_across_subparts():
    # a compound like Q4-Q6, but with NO stem diagram (9.4 asks the student to draw)
    built = build_paper(_MJ2025_P1, seed=2)
    q9 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "9"}
    assert set(q9) == {"9", "9.1", "9.2", "9.3", "9.4", "9.5"}
    assert q9["9"].is_stem and not q9["9"].graph_svg  # shared stem, no diagram
    assert sum(rs.slot.marks for rs in built if rs.slot.number.startswith("9.")) == 18


def test_shipped_q9_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=2)
    q9 = [rs for rs in built if rs.slot.number.startswith("9.")]
    assert sum(rs.auto_marks for rs in q9) == 5  # engine-graded (canonical)
    assert sum(rs.manual_marks for rs in q9) == 13  # method lines, 9.1, 9.4 sketch


def test_shipped_q13_is_generated_and_varies():
    # 1.3 was the paper's one static slot; it is now a generated simplify that
    # re-rolls per seed (auto=2 value + 1 hand-marked set-up line, no static block)
    exprs = set()
    for seed in (0, 1, 7, 13):
        rs = next(
            r for r in build_paper(_MJ2025_P1, seed=seed) if r.slot.number == "1.3"
        )
        assert rs.generated and rs.slot.static is None
        assert rs.auto_marks == 2 and rs.manual_marks == 1
        exprs.add(rs.display_math)
    assert len(exprs) > 1  # genuinely varies across seeds


def test_no_static_slots_remain():
    # the whole paper now re-rolls per seed — no frozen questions
    assert all(rs.slot.static is None for rs in build_paper(_MJ2025_P1, seed=0))


def test_shipped_q10_is_two_independent_probability_slots():
    # like Q8, Q10 is NOT a compound: two separate contexts, no shared stem
    built = build_paper(_MJ2025_P1, seed=2)
    q10 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "10"}
    assert set(q10) == {"10.1", "10.2"}
    assert not any(rs.is_stem for rs in q10.values())  # no stem → not a compound
    assert sum(rs.slot.marks for rs in q10.values()) == 8


def test_shipped_q10_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=2)
    q10 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "10"}
    # 10.1's single answer is graded whole (fully auto)
    assert q10["10.1"].manual_marks == 0
    assert q10["10.1"].auto_marks == q10["10.1"].slot.marks
    # 10.2 grades P(win) + the final payout (2 of 6); the money method is hand-marked
    assert q10["10.2"].auto_marks == 2 and q10["10.2"].manual_marks == 4


def test_shipped_q11_is_one_shared_count_compound():
    # a compound (shared range across 11.1/11.2), with NO diagram
    built = build_paper(_MJ2025_P1, seed=2)
    q11 = {rs.slot.number: rs for rs in built if question_of(rs.slot.number) == "11"}
    assert set(q11) == {"11", "11.1", "11.2"}
    assert q11["11"].is_stem and not q11["11"].graph_svg  # shared stem, no diagram
    assert sum(rs.slot.marks for rs in q11.values() if rs.slot.number != "11") == 7


def test_shipped_q11_auto_manual_split():
    built = build_paper(_MJ2025_P1, seed=2)
    q11 = [rs for rs in built if rs.slot.number.startswith("11.")]
    assert sum(rs.auto_marks for rs in q11) == 2  # count + probability (canonical)
    assert sum(rs.manual_marks for rs in q11) == 5  # casework + complement setup


@pytest.mark.parametrize("number, shown", [("5.1", True), ("4", False)])
def test_a_sub_question_stem_prints_its_number_and_a_question_stem_does_not(
    number, shown
):
    # 5.1's parts are indented under it, so it needs its number; a whole
    # question's number is already the heading
    stem = RenderedSlot(
        slot=PaperSlot(number, 0, "t", problem_id="p"),
        instruction="Given:",
        display_math="",
        memo_steps=[],
        is_stem=True,
    )
    html = _slot_html(stem)
    assert (f'<span class="slot-num">{number}</span>' in html) is shown


def test_a_memo_page_break_starts_its_question_once_and_nowhere_else():
    # the class print pads every copy from one page count, so a paper whose memo
    # straddles a page boundary across seeds fixes where its last questions start
    from worksheets.paper import _memo_section_html

    spec = PAPERS["2024_nov_p2"]
    html = _memo_section_html(
        build_paper(spec, seed=1), page_breaks=spec.memo_page_breaks
    )
    broken = re.findall(
        r'<div class="memo-row memo-break" data-q="\d+">'
        r'<span class="memo-num">([\d.]+)<',
        html,
    )
    assert broken == [
        min(n for n in nums if question_of(n) == q)
        for q in spec.memo_page_breaks
        for nums in [re.findall(r'class="memo-num">([\d.]+)<', html)]
    ]
    assert "memo-break" not in _memo_section_html(build_paper(spec, seed=1))


def test_a_memo_page_break_must_name_a_question_of_the_paper():
    from dataclasses import replace

    from worksheets.paper import UnknownMemoBreak

    with pytest.raises(UnknownMemoBreak, match="12"):
        replace(PAPERS["2024_nov_p2"], memo_page_breaks=("12",))


def test_a_paper_page_break_starts_its_slot_and_nowhere_else():
    # the student copy's counterpart: a question whose last part straddles a page
    # boundary across seeds starts that part on a fresh page, so the count is fixed
    from worksheets.paper import _question_sections, render_paper_html

    spec = {**PAPERS, **DRAFT_PAPERS}["0580_2025_specimen_p4"]
    rendered = build_paper(spec, seed=1)
    html = "".join(h for _, h in _question_sections(rendered, spec.paper_page_breaks))
    broken = re.findall(
        r'<div class="slot depth-\d page-break"><span class="slot-num">([^<]+)<', html
    )
    assert broken == list(spec.paper_page_breaks)
    assert "page-break" not in "".join(h for _, h in _question_sections(rendered))
    assert "page-break" in render_paper_html(spec, rendered, seed=1)


def test_a_paper_page_break_must_name_a_slot_of_the_paper():
    from dataclasses import replace

    from worksheets.paper import UnknownPaperBreak

    spec = {**PAPERS, **DRAFT_PAPERS}["0580_2025_specimen_p4"]
    with pytest.raises(UnknownPaperBreak, match=r"5\(d\)"):
        replace(spec, paper_page_breaks=("5(d)",))
