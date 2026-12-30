"""
``worksheets.maths_reader``: points, solutions and intervals as typed here, in the
forms the NSC memos use (numbers only: the forms, never a memo's words).
"""

from __future__ import annotations

import re

import pytest
import sympy
from sympy import FiniteSet, Interval, Rational, Union, oo, sqrt

from content.model_catalogue import MODELS
from worksheets.grading import UnreadableValueError, ValueOverLimitError, read_value
from worksheets.maths_reader import (
    CAMBRIDGE_NOTATION,
    MAX_PIECES,
    NSC_NOTATION,
    UnknownNotationError,
    notation_for,
    read_interval,
    read_point,
    read_points,
    read_solutions,
    set_text,
)
from worksheets.variants import variant


@pytest.mark.parametrize(
    "text, size, want",
    [
        ("(3 ; 4)", 2, (3, 4)),
        ("(3;4)", 2, (3, 4)),
        ("(2,5 ; −1)", 2, (Rational(5, 2), -1)),
        # a comma between the coordinates, where only one split is possible
        ("(3, -4)", 2, (3, -4)),
        ("(3,-4)", 2, (3, -4)),
        ("(2,5, −1)", 2, (Rational(5, 2), -1)),
        ("(3, −1,5)", 2, (3, Rational(-3, 2))),
        ("( -√2 ; 1/2 )", 2, (-sqrt(2), Rational(1, 2))),
        ("(1 ; 2 ; 3)", 3, (1, 2, 3)),
    ],
)
def test_a_point(text, size, want):
    assert read_point(text, size) == want


@pytest.mark.parametrize(
    "text, size",
    [
        ("(3 , 4 , 5)", 2),  # the comma is the decimal comma: a point takes ;
        ("3 ; 4", 2),
        ("(1 ; 2 ; 3)", 2),
        ("(1 ; x)", 2),
        ("( ; 4)", 2),
    ],
)
def test_not_a_point(text, size):
    with pytest.raises(UnreadableValueError):
        read_point(text, size)


@pytest.mark.parametrize(
    "text",
    ["(−3 ; 109) and (3 ; −107)", "(-3;109) or (3;-107)", "(−3 ; 109), (3 ; −107)"],
)
def test_a_set_of_points(text):
    assert read_points(text, 2) == FiniteSet((-3, 109), (3, -107))


def test_a_set_of_points_wants_each_point_whole():
    with pytest.raises(UnreadableValueError):
        read_points("(−3 ; 109) and 3", 2)


@pytest.mark.parametrize(
    "text, want",
    [
        ("x = 2 or x = 6", {2, 6}),
        ("2 or 6", {2, 6}),
        ("2 ; -6", {2, -6}),
        ("k = 1,5 and k = -1", {Rational(3, 2), -1}),
        ("x=√3", {sqrt(3)}),
    ],
)
def test_solutions(text, want):
    assert read_solutions(text) == frozenset(want)


@pytest.mark.parametrize(
    "text, want",
    [
        ("x ∈ (−3 ; −1]", Interval.Lopen(-3, -1)),
        ("x ∈ [2 ; ∞)", Interval(2, oo)),
        ("(−∞ ; 2)", Interval.open(-oo, 2)),
        ("−3 < x < −1", Interval.open(-3, -1)),
        ("1 ≤ x < 3", Interval.Ropen(1, 3)),
        ("-1 <= x <= 2,5", Interval(-1, Rational(5, 2))),
        ("3 > x ≥ 1", Interval.Ropen(1, 3)),
        ("x ≤ 180", Interval(-oo, 180)),
        ("x > 4", Interval.open(4, oo)),
        ("4 < x", Interval.open(4, oo)),
        ("x < -1 or x > 3", Union(Interval.open(-oo, -1), Interval.open(3, oo))),
        ("(-∞ ; 2) ∪ [5 ; ∞)", Union(Interval.open(-oo, 2), Interval(5, oo))),
        ("x = 2", FiniteSet(2)),
        ("x ≤ 0 or x = 3", Union(Interval(-oo, 0), FiniteSet(3))),
    ],
)
def test_an_interval(text, want):
    assert read_interval(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "x < y",  # a bound is a number
        "1 < x > 2",  # the relations point both ways
        "[-∞ ; 2)",  # ∞ takes a round bracket
        "x ∈ (1 ; a)",
        "1 < 2",  # no letter
        "x < 1 or",
        "",
    ],
)
def test_not_an_interval(text):
    with pytest.raises(UnreadableValueError):
        read_interval(text)


def test_too_many_pieces_is_over_a_limit():
    text = " or ".join(f"x = {i}" for i in range(MAX_PIECES + 1))
    with pytest.raises(ValueOverLimitError):
        read_interval(text)
    with pytest.raises(ValueOverLimitError):
        read_solutions(text)


def test_too_long_is_over_a_limit():
    with pytest.raises(ValueOverLimitError):
        read_interval("x < " + "1" * 300)


# ── Cambridge (0580, 0625): a decimal point, so the comma separates ─────────

CAM = CAMBRIDGE_NOTATION


@pytest.mark.parametrize(
    "text, want",
    [
        ("(3, 4)", (3, 4)),
        ("(2.5, −1)", (Rational(5, 2), -1)),
        ("( -3 ,4 )", (-3, 4)),
        ("(3 ; 4)", (3, 4)),  # nothing else a ";" could mean
    ],
)
def test_a_cambridge_point(text, want):
    assert read_point(text, 2, CAM) == want


@pytest.mark.parametrize("text", ["(2,5, 1)", "(2,5 ; 1)", "3, 4"])
def test_not_a_cambridge_point(text):
    # a comma inside a number is refused, not read as a decimal or a separator
    with pytest.raises(UnreadableValueError):
        read_point(text, 2, CAM)


@pytest.mark.parametrize("text", ["(2,5,1)", "(2, 5, 1)", "(2,5,1,5)", "(3 4)"])
def test_an_nsc_point_whose_commas_split_two_ways_is_not_guessed(text):
    with pytest.raises(UnreadableValueError):
        read_point(text, 2, NSC_NOTATION)


@pytest.mark.parametrize(
    "text", ["x = 2, x = 6", "x = 2 or x = 6", "2, 6", "2 ; 6", "x = 2 and x = 6"]
)
def test_cambridge_solutions(text):
    assert read_solutions(text, CAM) == frozenset({2, 6})


def test_cambridge_points():
    want = FiniteSet(sympy.Tuple(-3, 109), sympy.Tuple(3, -107))
    assert read_points("(−3, 109) and (3, −107)", 2, CAM) == want
    assert read_points("(−3, 109), (3, −107)", 2, CAM) == want


@pytest.mark.parametrize(
    "text, want",
    [
        ("-3 < x ⩽ 1", Interval.Lopen(-3, 1)),
        ("x ⩾ 2.5", Interval(Rational(5, 2), oo)),
        ("[2, 5)", Interval.Ropen(2, 5)),
        ("x ∈ (−3, −1]", Interval.Lopen(-3, -1)),
    ],
)
def test_a_cambridge_interval(text, want):
    assert read_interval(text, CAM) == want


def test_the_cambridge_signs_read_in_nsc_too():
    assert read_interval("x ⩽ 3") == Interval(-oo, 3)


def test_a_comma_in_a_cambridge_number_is_unreadable():
    assert read_value("2,5") == Rational(5, 2)
    with pytest.raises(UnreadableValueError, match="point"):
        read_value("2,5", decimal_comma=False)
    with pytest.raises(UnreadableValueError):
        read_value("1,500", decimal_comma=False)  # not a thousands separator either
    assert read_value("2.5", decimal_comma=False) == Rational(5, 2)


def test_notation_by_syllabus():
    assert notation_for("nsc") is NSC_NOTATION
    assert notation_for("cambridge") is CAM
    with pytest.raises(UnknownNotationError):
        notation_for("ieb")


# ── the memo form of a model's interval, written independently of the reader ──


def _bound(v) -> str | None:
    if v == sympy.oo:
        return "∞"
    if v == -sympy.oo:
        return "-∞"
    if not isinstance(v, sympy.Expr) or v.free_symbols or v.has(sympy.E):
        return None  # a point in a set, a letter: no memo form this reader takes
    if re.search(r"[A-Za-z_]{2,}", str(v).replace("sqrt", "")):
        return None  # pi, a log
    return str(v)


def _interval(v) -> str | None:
    if isinstance(v, sympy.Union):
        parts = [_interval(a) for a in v.args]
        return None if None in parts else " ∪ ".join(parts)
    if isinstance(v, sympy.Interval):
        lo, hi = _bound(v.start), _bound(v.end)
        if lo is None or hi is None:
            return None
        left, right = "(["[not v.left_open], ")]"[not v.right_open]
        return f"x ∈ {left}{lo} ; {hi}{right}"
    if isinstance(v, sympy.FiniteSet) and v.args:
        parts = [_bound(a) for a in v.args]
        return None if None in parts else " or ".join(f"x = {p}" for p in parts)
    return None


def _sets(v):
    if isinstance(v, sympy.Set):
        yield v
    elif isinstance(v, tuple | list | frozenset):
        for x in v:
            yield from _sets(x)
    elif isinstance(v, dict):
        for x in v.values():
            yield from _sets(x)


def _model_sets():
    out = []
    for pid, f in sorted(MODELS.items()):
        for seed in (1, 2, 3):
            m = f.model(variant(pid, seed).params)
            out += [(pid, seed, s) for v in m.results().values() for s in _sets(v)]
    return out


def test_every_interval_a_model_holds_reads_back_from_its_memo_form():
    """Each interval or union in a model's results (seeds 1-3), written as the memo
    writes it, reads back as the same set. A set with a bound the memo form can't
    hold (a letter) is skipped, and there are few."""
    sets = _model_sets()
    written = [(p, s, v, t) for p, s, v in sets if (t := _interval(v)) is not None]
    assert len(written) >= 20 and len(written) >= 0.8 * len(sets)
    for pid, seed, value, text in written:
        assert read_interval(text) == value, (pid, seed, text)


# ── every value but one, every value, and the text reveal shows ──────────────


@pytest.mark.parametrize(
    "text, want",
    [
        ("x ≠ 1", sympy.S.Reals - FiniteSet(1)),
        ("x ∈ ℝ ; x ≠ 1", sympy.S.Reals - FiniteSet(1)),
        ("y ∈ R, y != -1/2", sympy.S.Reals - FiniteSet(Rational(-1, 2))),
        ("x ∈ ℝ", sympy.S.Reals),
        ("y in RR", sympy.S.Reals),
    ],
)
def test_all_values_or_all_but_one(text, want):
    assert read_interval(text) == want


@pytest.mark.parametrize(
    "text", ["x ≠", "x ≠ a", "x ≠ 1 or x ≠ 2", "x ∈ ℝ or x ≠ 2", "x ∈ ℝ ; x > 1", "≠ 1"]
)
def test_not_all_but_one(text):
    with pytest.raises(UnreadableValueError):
        read_interval(text)


@pytest.mark.parametrize(
    "answers, text",
    [
        (frozenset({6, 2}), "2 or 6"),
        (frozenset({(3, 4), (1, Rational(1, 2))}), "(1 ; 1/2) or (3 ; 4)"),
        (Interval.open(-oo, 5), "x < 5"),
        (Interval(5, oo), "x ≥ 5"),
        (Interval.Lopen(-3, 1), "-3 < x ≤ 1"),
        (Union(Interval.open(-oo, 1), Interval.Ropen(2, 5)), "x < 1 or 2 ≤ x < 5"),
        (Union(Interval(-oo, 0), FiniteSet(3)), "x ≤ 0 or x = 3"),
        (sympy.S.Reals - FiniteSet(3), "x ≠ 3"),
        (sympy.S.Reals, "x ∈ ℝ"),
    ],
)
def test_a_set_is_written_as_it_is_typed(answers, text):
    assert set_text(answers) == text
