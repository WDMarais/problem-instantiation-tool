"""Placement items, "do the next line(s)" (placement/next_lines.py): an ask's moves
split into shown, asked and left out, graded by ``model.check`` with follow-through.

Expected values are worked from what the card prints, not read off the model."""

from __future__ import annotations

import pytest
import sympy

from content.model_catalogue import MODELS
from placement.next_lines import NextLinesError, grade, next_lines
from worksheets.variants import variant


def _model(pid: str, seed: int = 1):
    return MODELS[pid].model(variant(pid, seed).params), MODELS[pid].ops


def _statuses(verdicts):
    return {v.name: v.status for v in verdicts}


# factorised_roots, seed 1: x(x − 7) = 0, k = 1
def test_the_split_shows_before_k_asks_k_to_m_and_leaves_out_the_rest():
    model, _ = _model("factorised_roots")
    item = next_lines(model, "solve", 1, 2)
    assert item.shown == {"k_nonzero": 1}
    assert item.asked_names() == ("first_root", "second_root")
    assert item.expected() == {"first_root": 0, "second_root": 7}
    assert "roots" not in item.shown  # the move after the gap is left out


def test_right_answers_are_correct_and_only_asked_results_are_graded():
    model, ops = _model("factorised_roots")
    item = next_lines(model, "solve", 1, 2)
    got = grade(item, ops, {"first_root": 0, "second_root": 7})
    assert _statuses(got) == {"first_root": "correct", "second_root": "correct"}


def test_a_blank_box_is_missing_and_a_wrong_one_wrong():
    model, ops = _model("factorised_roots")
    item = next_lines(model, "solve", 1, 2)
    got = grade(item, ops, {"second_root": -7})
    assert _statuses(got) == {"first_root": "missing", "second_root": "wrong"}


def test_a_later_asked_line_right_from_an_earlier_mistake_is_follow_through():
    # hyperbola_properties seed 1: f(x) = 9/(x − 4) − 9; M is where the asymptotes
    # meet. Ask both lines; read the asymptotes wrongly as x = −4, y = 9.
    model, ops = _model("hyperbola_properties")
    item = next_lines(model, "M", 0, 1)
    assert item.asked_names() == ("x_asymptote", "y_asymptote", "m_x", "m_y")
    got = grade(
        item,
        ops,
        {"x_asymptote": -4, "y_asymptote": 9, "m_x": -4, "m_y": 9},
    )
    assert _statuses(got) == {
        "x_asymptote": "wrong",
        "y_asymptote": "wrong",
        "m_x": "follow_through",
        "m_y": "follow_through",
    }


def test_earlier_asks_are_shown_whole_and_later_ones_left_out():
    model, ops = _model("hyperbola_properties")
    item = next_lines(model, "A", 1)
    # M (4; −9) and the earlier asks are printed; u = 3 is this ask's shown line
    assert item.shown["m_x"] == 4 and item.shown["m_y"] == -9
    assert item.shown["u"] == 3
    assert "aa_prime" not in item.shown
    assert item.asked_names() == ("a_x", "a_y")
    # A = M + (u; u): (4 + 3; −9 + 3)
    got = grade(item, ops, {"a_x": 7, "a_y": -6})
    assert _statuses(got) == {"a_x": "correct", "a_y": "correct"}


def test_one_move_asked_when_m_is_left_out():
    model, ops = _model("hyperbola_properties")
    item = next_lines(model, "D", 0)
    assert item.asked_names() == ("d_y",)
    # D: f(0) = 9/(0 − 4) − 9 = −45/4
    got = grade(item, ops, {"d_y": sympy.Rational(-45, 4)})
    assert _statuses(got) == {"d_y": "correct"}


@pytest.mark.parametrize("k, m", [(-1, 0), (2, 1), (0, 4), (4, None)])
def test_a_split_that_is_not_a_run_of_the_moves_is_refused(k, m):
    model, _ = _model("factorised_roots")
    with pytest.raises(NextLinesError, match="not a run"):
        next_lines(model, "solve", k, m)


def test_an_unknown_ask_is_refused():
    model, _ = _model("factorised_roots")
    with pytest.raises(NextLinesError, match="no ask 'part'"):
        next_lines(model, "part", 0)


def test_typing_a_shown_or_left_out_result_is_refused():
    model, ops = _model("factorised_roots")
    item = next_lines(model, "solve", 1, 2)
    with pytest.raises(NextLinesError, match="roots"):
        grade(item, ops, {"first_root": 0, "roots": frozenset({0, 7})})
