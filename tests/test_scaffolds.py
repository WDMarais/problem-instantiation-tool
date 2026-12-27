"""Scaffolded input for placement items (placement/scaffolds.py): what the boxes are,
how typed parts become the values ``grade`` takes, and the mark a scaffolded pass
carries.

Answers are worked from what the card prints, not read off the model."""

from __future__ import annotations

import functools

import pytest
import sympy

from content.graph.skills import NODES_OF, UNPLACED
from content.model_catalogue import MODELS
from placement.next_lines import next_lines
from placement.scaffolds import (
    COEFFICIENTS,
    FORMS,
    LINEAR,
    PAIRS,
    PRODUCT,
    QUADRATIC,
    ROOTS,
    TERMS,
    VALUES,
    NoScaffoldError,
    ScaffoldError,
    grade_scaffold,
    has_scaffold,
    read,
    scaffold,
)
from problem_instantiation_tool.evidence import from_check
from srs.items import qualify
from worksheets.grading import ValueOverLimitError
from worksheets.variants import variant

x = sympy.Symbol("x")


@functools.cache
def _drawn(pid: str, seed: int):
    return MODELS[pid].model(variant(pid, seed).params)


def _scaffold(pid: str, seed: int, k: int, m: int | None = None, ask: str = "solve"):
    return scaffold(next_lines(_drawn(pid, seed), ask, k, m))


def _keys(sc):
    return [b.key for b in sc.boxes()]


def _marks(pid: str, sc, *texts):
    graded = grade_scaffold(sc, MODELS[pid].ops, dict(zip(_keys(sc), texts)))
    return {v.name: v.status for v in graded.verdicts}


# ── k( )( ): quadratic_factor seed 1 is x² − 2x − 48 = 0, or (x − 8)(x + 6) = 0 ──


def test_a_product_has_a_box_for_k_and_two_per_bracket():
    sc = _scaffold("quadratic_factor", 1, 0)
    (part,) = sc.parts
    assert part.form == PRODUCT and part.letter == x
    assert [(b.key, b.role) for b in part.boxes] == [
        ("k", "k"),
        ("factors.first.coefficient", "first.coefficient"),
        ("factors.first.constant", "first.constant"),
        ("factors.second.coefficient", "second.coefficient"),
        ("factors.second.constant", "second.constant"),
    ]


@pytest.mark.parametrize(
    "brackets",
    [("1", "-8", "1", "6"), ("1", "6", "1", "−8"), ("2/2", " -8 ", "1", "6")],
)
def test_the_brackets_are_right_in_either_order(brackets):
    sc = _scaffold("quadratic_factor", 1, 0)
    got = _marks("quadratic_factor", sc, "1", *brackets)
    assert got == {"k": "correct", "factors": "correct"}


def test_a_sign_slip_in_a_bracket_is_wrong_and_k_still_right():
    sc = _scaffold("quadratic_factor", 1, 0)
    got = _marks("quadratic_factor", sc, "1", "1", "8", "1", "-6")
    assert got == {"k": "correct", "factors": "wrong"}


def test_a_blank_coefficient_is_not_read_as_one():
    sc = _scaffold("quadratic_factor", 1, 0)
    typed = dict(zip(_keys(sc), ("1", "", "-8", "1", "6")))
    graded = grade_scaffold(sc, MODELS["quadratic_factor"].ops, typed)
    assert {v.name: v.status for v in graded.verdicts} == {
        "k": "correct",
        "factors": "missing",
    }
    assert graded.reading.unread == {"factors.first.coefficient": "left blank"}


def test_a_product_whose_move_yields_no_constant_has_no_k_box():
    # trinomial_factorise seed 1: 4x² + 9x + 5 = (4x + 5)(x + 1)
    sc = _scaffold("trinomial_factorise", 1, 0, ask="factorise")
    assert "k" not in [b.role for b in sc.boxes()]
    got = _marks("trinomial_factorise", sc, "4", "5", "1", "1")
    assert got == {"factors": "correct"}


def test_one_bracket_typed_twice_is_a_repeated_factor():
    sc = _scaffold("quadratic_factor", 1, 0)
    values = read(sc, dict(zip(_keys(sc), ("1", "1", "3", "1", "3")))).values
    assert values == {"k": 1, "factors": frozenset({x + 3})}


def test_a_bracket_with_no_letter_in_it_is_wrong_not_a_crash():
    sc = _scaffold("quadratic_factor", 1, 0, 1)
    got = _marks("quadratic_factor", sc, "1", "0", "0", "0", "5", "8", "-6")
    assert got == {"k": "correct", "factors": "wrong", "roots": "correct"}


# ── two values: the same equation's roots, x = 8 or x = −6 ────────────────────


@pytest.mark.parametrize(
    "typed, status",
    [
        (("8", "-6"), "correct"),
        (("x = -6", "x = 8"), "correct"),
        (("-8", "6"), "wrong"),
        (("8", ""), "wrong"),  # says 8 is the only root
        (("8", "8"), "wrong"),
        (("", ""), "missing"),
        (("8", "y"), "missing"),  # unread, so nothing is claimed
        (("8", "1/0"), "missing"),
    ],
)
def test_two_roots(typed, status):
    sc = _scaffold("quadratic_factor", 1, 1)
    assert sc.parts[0].form == VALUES
    assert _marks("quadratic_factor", sc, *typed) == {"roots": status}


def test_a_blank_second_root_is_reported_so_a_page_can_ask():
    sc = _scaffold("quadratic_factor", 1, 1)
    reading = read(sc, {"roots.first": "8"})
    assert reading.blank == ("roots.second",)
    assert reading.unread == {}


def test_one_surviving_root_still_shows_two_boxes_and_one_is_enough():
    # surd_equation seed 1: √(12 − x) = x; 3 survives, −4 doesn't
    sc = _scaffold("surd_equation", 1, 4)
    assert len(sc.boxes()) == 2
    assert _marks("surd_equation", sc, "3", "") == {"valid_roots": "correct"}
    assert _marks("surd_equation", sc, "3", "3") == {"valid_roots": "correct"}
    assert _marks("surd_equation", sc, "3", "-4") == {"valid_roots": "wrong"}


def test_roots_right_from_the_students_own_brackets_are_follow_through():
    sc = _scaffold("quadratic_factor", 1, 0, 1)
    got = _marks("quadratic_factor", sc, "1", "1", "8", "1", "-6", "6", "-8")
    assert got == {"k": "correct", "factors": "wrong", "roots": "follow_through"}


# ── roots the model names smaller and larger: 1 ± √22/2 ──────────────────────


@pytest.mark.parametrize(
    "typed", [("1 - √(22)/2", "1 + √(22)/2"), ("1 + √(22)/2", "1 - √(22)/2")]
)
def test_the_formulas_roots_are_right_in_either_order(typed):
    sc = _scaffold("quadratic_formula", 1, 1)
    assert sc.parts[0].form == ROOTS
    got = _marks("quadratic_formula", sc, *typed)
    assert got == {"exact_small": "correct", "exact_large": "correct"}


def test_a_lone_formula_root_or_one_that_is_not_real():
    sc = _scaffold("quadratic_formula", 1, 1)
    assert set(_marks("quadratic_formula", sc, "1", "").values()) == {"missing"}
    assert set(_marks("quadratic_formula", sc, "√(-5)", "1").values()) == {"wrong"}


# ── a whole quadratic: √(12 − x) = x squares to x² + x − 12 = 0 ──────────────


def test_a_quadratic_has_a_box_per_term_and_one_result():
    sc = _scaffold("surd_equation", 1, 2)
    (part,) = sc.parts
    assert part.form == QUADRATIC and part.letter == x
    assert part.results == ("quadratic",)
    assert [(b.key, b.role) for b in part.boxes] == [
        ("quadratic.square", "square"),
        ("quadratic.letter", "letter"),
        ("quadratic.constant", "constant"),
    ]


@pytest.mark.parametrize(
    "typed, status",
    [
        (("1", "1", "-12"), "correct"),
        (("1", "-1", "-12"), "wrong"),
        (("-1", "-1", "12"), "wrong"),  # not tidied: wrong typed bare too
        (("0", "0", "0"), "wrong"),
        (("", "1", "-12"), "missing"),
        (("1", "x", "-12"), "missing"),
        (("", "", ""), "missing"),
    ],
)
def test_the_terms_of_a_quadratic(typed, status):
    sc = _scaffold("surd_equation", 1, 2)
    assert _marks("surd_equation", sc, *typed) == {"quadratic": status}


def test_a_term_that_is_not_there_is_typed_as_nought():
    # nonlinear_simultaneous seed 6 comes to x² − 16 = 0
    sc = _scaffold("nonlinear_simultaneous", 6, 1)
    assert _marks("nonlinear_simultaneous", sc, "1", "0", "-16") == {
        "quadratic": "correct"
    }
    reading = read(sc, dict(zip(_keys(sc), ("1", "", "-16"))))
    assert reading.values == {}
    assert reading.unread == {"quadratic.letter": "left blank"}


def test_roots_right_from_the_students_own_quadratic_are_follow_through():
    # x² − x − 12 = (x − 4)(x + 3)
    sc = _scaffold("surd_equation", 1, 2, 3)
    got = _marks("surd_equation", sc, "1", "-1", "-12", "4", "-3")
    assert got == {"quadratic": "wrong", "candidate_roots": "follow_through"}


@pytest.mark.parametrize("terms", [("0", "0", "0"), ("0", "0", "5"), ("0", "1", "4")])
def test_roots_after_a_quadratic_with_no_square_are_marked_not_a_crash(terms):
    sc = _scaffold("surd_equation", 1, 2, 3)
    got = _marks("surd_equation", sc, *terms, "3", "-4")
    assert got == {"quadratic": "wrong", "candidate_roots": "correct"}


def test_a_general_term_takes_the_same_boxes():
    sc = _scaffold("quad_seq_nth_term_formula", 1, 5, ask="general_term")
    (part,) = sc.parts
    assert part.form == QUADRATIC and part.letter.name == "n"


# ── a derivative: cubic_inflection_tangent seed 1 is f = −x³ − 3x² + … ────────


def test_a_first_derivative_has_three_boxes_and_a_second_has_two():
    pid = "cubic_inflection_tangent"
    sc = _scaffold(pid, 1, 0, 1, ask="tangent")
    assert [p.form for p in sc.parts] == [QUADRATIC, LINEAR]
    assert _keys(sc) == [
        "f1.square",
        "f1.letter",
        "f1.constant",
        "f2.letter",
        "f2.constant",
    ]
    f = _drawn(pid, 1).givens["f"]
    first, second = sympy.Poly(f.diff(x), x), sympy.Poly(f.diff(x, 2), x)
    right = [str(first.coeff_monomial(x**n)) for n in (2, 1, 0)]
    right += [str(second.coeff_monomial(x**n)) for n in (1, 0)]
    assert _marks(pid, sc, *right) == {"f1": "correct", "f2": "correct"}
    # f' with the x term's sign slipped, then f'' right for that f'
    slipped = [right[0], str(-int(right[1])), right[2], right[3], str(-int(right[4]))]
    assert _marks(pid, sc, *slipped) == {"f1": "wrong", "f2": "follow_through"}
    # an f' of nothing but a constant is wrong, not a crash
    assert _marks(pid, sc, "0", "0", "0", *right[3:])["f1"] == "wrong"


def test_a_derivative_that_is_not_a_polynomial_has_no_form():
    # poster_margins: A′ = 6 − 1350/x²
    item = next_lines(_drawn("poster_margins", 1), "minimise", 0)
    assert not has_scaffold(item)
    with pytest.raises(NoScaffoldError, match="derivative"):
        scaffold(item)


# ── solution pairs: nonlinear_simultaneous seed 1, y = −2x − 1 at x = 4 or −3 ──


def test_solution_pairs_have_an_x_and_a_y_box_each():
    sc = _scaffold("nonlinear_simultaneous", 1, 3)
    (part,) = sc.parts
    assert part.form == PAIRS
    assert [(b.key, b.role) for b in part.boxes] == [
        ("solution_pairs.first.x", "first.x"),
        ("solution_pairs.first.y", "first.y"),
        ("solution_pairs.second.x", "second.x"),
        ("solution_pairs.second.y", "second.y"),
    ]


@pytest.mark.parametrize(
    "typed, status",
    [
        (("4", "-9", "-3", "5"), "correct"),
        (("-3", "5", "4", "-9"), "correct"),
        (("4", "5", "-3", "-9"), "wrong"),  # the right numbers, paired wrongly
        (("-9", "4", "5", "-3"), "wrong"),  # y before x
        (("4", "-9", "", ""), "wrong"),  # says there is one solution
        (("4", "-9", "4", "-9"), "wrong"),
        (("4", "-9", "-3", ""), "missing"),
        (("4", "-9", "-3", "y"), "missing"),
        (("4", "-9", "y", "x"), "missing"),
        (("", "", "", ""), "missing"),
    ],
)
def test_two_solution_pairs(typed, status):
    sc = _scaffold("nonlinear_simultaneous", 1, 3)
    assert _marks("nonlinear_simultaneous", sc, *typed) == {"solution_pairs": status}


def test_a_blank_second_pair_is_reported_and_a_half_pair_is_unread():
    sc = _scaffold("nonlinear_simultaneous", 1, 3)
    one = read(sc, dict(zip(_keys(sc), ("4", "-9"))))
    assert one.unread == {}
    assert one.blank == ("solution_pairs.second.x", "solution_pairs.second.y")
    half = read(sc, dict(zip(_keys(sc), ("4", "-9", "-3"))))
    assert half.unread == {"solution_pairs.second.y": "left blank"}


def test_turning_points_take_the_same_boxes():
    # f = 2x³ − 54x + 1 turns at x = ±3: f(3) = −107 and f(−3) = 109
    pid = "cubic_stationary_points"
    sc = _scaffold(pid, 1, 2, ask="turning_points")
    assert sc.parts[0].form == PAIRS
    for typed in (("3", "-107", "-3", "109"), ("-3", "109", "3", "-107")):
        assert _marks(pid, sc, *typed) == {"tp_coords": "correct"}
    assert _marks(pid, sc, "3", "109", "-3", "-107") == {"tp_coords": "wrong"}


# ── coefficient triples: x² + x(7 − 2x) − (7 − 2x)² = −5x² + 35x − 49, and 11 ──


def test_each_expanded_side_is_a_result_with_three_boxes():
    pid = "nonlinear_simultaneous_conic"
    sc = _scaffold(pid, 1, 2)
    (part,) = sc.parts
    assert part.form == TERMS and part.letter == x
    assert _keys(sc) == [
        f"{side}_terms.{term}"
        for side in ("left", "right")
        for term in ("square", "letter", "constant")
    ]
    right = ("-5", "35", "-49", "0", "0", "11")
    assert _marks(pid, sc, *right) == {
        "left_terms": "correct",
        "right_terms": "correct",
    }
    assert _marks(pid, sc, "-5", "35", "49", "", "", "11") == {
        "left_terms": "wrong",
        "right_terms": "missing",
    }


def test_the_triples_letter_is_the_one_the_draw_leaves():
    # x is replaced at some seeds and y at others
    for pid in ("nonlinear_simultaneous_conic", "reciprocal_simultaneous"):
        seen = set()
        for seed in range(1, 9):
            for k, mv in enumerate(_drawn(pid, seed).asks[0].moves):
                if mv.op == "expanded":
                    (part,) = _scaffold(pid, seed, k).parts
                    # the next line, the quadratic, is in the same letter
                    (after,) = _scaffold(pid, seed, k + 1).parts
                    assert part.letter == after.letter
                    seen.add(part.letter.name)
        assert seen == {"x", "y"}, pid


# ── coefficient pairs ─────────────────────────────────────────────────────────


def test_a_coefficient_pair_is_two_results_each_marked_alone():
    sc = _scaffold("linear_expand", 1, 0)
    (part,) = sc.parts
    assert part.form == COEFFICIENTS
    assert [(b.key, b.role) for b in part.boxes] == [
        ("left_x", "letter"),
        ("left_const", "constant"),
    ]
    # the printed −2(2x − 5) multiplied out is −4x + 10
    got = _marks("linear_expand", sc, "-4", "10")
    assert got == {"left_x": "correct", "left_const": "correct"}
    assert _marks("linear_expand", sc, "4", "") == {
        "left_x": "wrong",
        "left_const": "missing",
    }


def test_an_expanded_parabola_is_three_results_each_marked_alone():
    # −(x + 2)² − 3 = −x² − 4x − 7
    sc = _scaffold("parabola_from_turning_point", 1, 2, ask="equation")
    assert [(b.key, b.role) for b in sc.boxes()] == [
        ("square_coeff", "square"),
        ("x_coeff", "letter"),
        ("const", "constant"),
    ]
    # the middle term forgotten: −x² − 7
    assert _marks("parabola_from_turning_point", sc, "-1", "0", "-7") == {
        "square_coeff": "correct",
        "x_coeff": "wrong",
        "const": "correct",
    }


def test_an_expanded_cubic_has_four_boxes_and_nought_for_a_missing_term():
    # −t²(t − 9) + 30 = −t³ + 9t² + 30
    sc = _scaffold("cubic_level_model", 1, 0, ask="extreme")
    assert [b.role for b in sc.boxes()] == ["cube", "square", "letter", "constant"]
    got = _marks("cubic_level_model", sc, "-1", "9", "0", "30")
    assert set(got.values()) == {"correct"}


def test_a_side_with_a_letter_in_it_takes_an_expression():
    # linear_literal seed 1 gathers to 3x = 4q
    sc = _scaffold("linear_literal", 1, 0)
    assert [(b.role, b.takes) for b in sc.boxes()] == [
        ("letter", "number"),
        ("other_side", "expression"),
    ]
    got = _marks("linear_literal", sc, "3", "4q")
    assert got == {"x_coeff": "correct", "rest": "correct"}


# ── every form in the table ───────────────────────────────────────────────────


@functools.cache
def _scaffolded_items():
    """Every one-move item with a form, at seeds 1 to 8 of the families that have
    one, with its skill."""
    out = []
    for pid, fam in MODELS.items():
        skills = qualify(fam.ops, pid)
        if not FORMS.keys() & set(skills.values()):
            continue
        for seed in range(1, 9):
            model = _drawn(pid, seed)
            for a in model.asks:
                for k, mv in enumerate(a.moves):
                    item = next_lines(model, a.key, k)
                    if has_scaffold(item):
                        out.append((skills[mv.op], pid, item))
    return out


# calculus and sequences: not in the prerequisite graph yet, which is algebra only
_OUTSIDE_THE_GRAPH = {
    "cubic.derivative",
    "cubic.points_on",
    "sequences.quad_general_term",
}


def test_every_form_is_a_skill_the_graph_join_knows_and_some_draw_uses():
    assert set(FORMS) - set(NODES_OF) - set(UNPLACED) == _OUTSIDE_THE_GRAPH
    assert set(FORMS) == {skill for skill, _, _ in _scaffolded_items()}


def _typed_right(sc):
    """The expected values as a student would type them, box by box."""
    want = sc.item.expected()
    out = []
    for part in sc.parts:
        if part.form == PRODUCT:
            *constant, factors = part.results
            out += [want[k] for k in constant]
            brackets = sorted(want[factors], key=str)
            for f in (brackets * 2)[:2]:
                out += [f.coeff(part.letter, 1), f.coeff(part.letter, 0)]
        elif part.form == VALUES:
            values = list(want[part.results[0]])
            assert 1 <= len(values) <= 2, part  # two boxes hold every draw
            out += (values * 2)[:2]
        elif part.form == PAIRS:
            pairs = list(want[part.results[0]])
            assert len(pairs) == 2, part  # two points hold every draw
            out += [c for pair in pairs for c in pair]
        elif part.form == TERMS:
            out += [c for n in part.results for c in want[n]]
        elif part.form in (QUADRATIC, LINEAR):
            q = sympy.expand(want[part.results[0]])
            powers = (2, 1, 0) if part.form == QUADRATIC else (1, 0)
            out += [q.coeff(part.letter, n) for n in powers]
        else:
            out += [want[n] for n in part.results]
    return [str(v) for v in out]


def test_only_poster_margins_has_a_skill_in_the_table_and_no_form():
    bare = set()
    for pid, fam in MODELS.items():
        skills = qualify(fam.ops, pid)
        if not FORMS.keys() & set(skills.values()):
            continue
        for a in _drawn(pid, 1).asks:
            for k, mv in enumerate(a.moves):
                item = next_lines(_drawn(pid, 1), a.key, k)
                if skills[mv.op] in FORMS and not has_scaffold(item):
                    bare.add(pid)
    assert bare == {"poster_margins"}


def test_the_right_answer_typed_into_its_boxes_is_correct_everywhere():
    for skill, pid, item in _scaffolded_items():
        sc = scaffold(item)
        keys = _keys(sc)
        assert len(set(keys)) == len(keys), skill
        got = _marks(pid, sc, *_typed_right(sc))
        assert set(got.values()) == {"correct"}, (skill, pid, got)


def test_the_boxes_do_not_depend_on_the_draw():
    shapes: dict = {}
    for skill, pid, item in _scaffolded_items():
        sc = scaffold(item)
        key = (skill, pid, item.ask, item.k)
        shapes.setdefault(key, set()).add(sc.boxes())
    assert all(len(s) == 1 for s in shapes.values()), shapes


# ── refusals, and the mark on the evidence ────────────────────────────────────


def test_a_move_with_no_form_is_refused_by_name():
    # surd_equation's first move isolates the surd: an expression, no form
    item = next_lines(_drawn("surd_equation", 1), "solve", 0)
    assert not has_scaffold(item)
    with pytest.raises(NoScaffoldError, match="isolate_radical"):
        scaffold(item)


def test_text_for_a_box_that_is_not_there_is_refused():
    with pytest.raises(ScaffoldError, match="roots.third"):
        read(_scaffold("quadratic_factor", 1, 1), {"roots.third": "1"})


def test_a_value_past_the_readers_limits_is_refused():
    with pytest.raises(ValueOverLimitError):
        read(_scaffold("quadratic_factor", 1, 1), {"roots.first": "9" * 5000})


def test_a_scaffolded_pass_is_marked_on_its_evidence():
    pid = "quadratic_factor"
    ops = MODELS[pid].ops
    sc = _scaffold(pid, 1, 1)
    graded = grade_scaffold(sc, ops, {"roots.first": "8", "roots.second": "-6"})
    where = dict(problem_id=pid, seed=1, day=0)
    skills = qualify(ops, pid)
    (with_boxes,) = from_check(
        graded.verdicts, skills, scaffolded=graded.scaffolded, **where
    )
    (bare,) = from_check(graded.verdicts, skills, **where)
    assert with_boxes.outcome == bare.outcome == "pass"
    assert with_boxes.scaffolded and not bare.scaffolded
