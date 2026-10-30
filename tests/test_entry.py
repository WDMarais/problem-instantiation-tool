"""
Step-by-step answer entry (``worksheets/entry.py``): the problem model's second
representation, piloted on ``hyperbola_properties``.

Typed answers are read by a strict parser, never evaluated as code; every move
result gets a box with words; typed text reaches the follow-through checker; and
the page is served only with the drafts. Numbers only.
"""

import re

import pytest
import sympy
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.entry import (
    FORMS,
    PARTS,
    EntryActionError,
    EntryParseError,
    apply_action,
    boxes,
    parse_entry,
    read_parts,
    set_text,
    shape,
    tidy_note,
)
from worksheets.variants import variant


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")
_FORM = FORMS["hyperbola_properties"]
_SET = sympy.Interval(0, 1)  # a set answer, as the model holds one


def _model(seed):
    return _FORM.model(variant("hyperbola_properties", seed).params)


def _text(value) -> str:
    """A value as a student would type it in one line."""
    if isinstance(value, sympy.Interval):
        left = "(" if value.left_open else "["
        right = ")" if value.right_open else "]"
        return f"{left}{value.left}; {value.right}{right}"
    if isinstance(value, tuple):
        return f"({value[0]}; {value[1]})"
    return str(value)


def _interval(prefix, value) -> dict[str, str]:
    return {
        f"{prefix}kind": "interval",
        f"{prefix}left": "(" if value.left_open else "[",
        f"{prefix}lo": str(value.left),
        f"{prefix}hi": str(value.right),
        f"{prefix}right": ")" if value.right_open else "]",
    }


def _fields(name, value) -> dict[str, str]:
    """A value as a student would fill in its box's parts (form field → text); an
    interval is one piece of a set box."""
    if isinstance(value, sympy.Interval):
        return _interval(f"{name}.0.", value)
    if isinstance(value, tuple):
        return {f"{name}.x": str(value[0]), f"{name}.y": str(value[1])}
    return {name: str(value)}


# --- reading what was typed -------------------------------------------------


@pytest.mark.parametrize(
    "text, like, want",
    [
        ("-7", 3, -7),
        ("5/3", 3, sympy.Rational(5, 3)),
        (" - 5 / 3 ", 3, sympy.Rational(-5, 3)),
        ("2.5", 3, sympy.Rational(5, 2)),
        ("2,5", 3, sympy.Rational(5, 2)),
        ("(3; -2)", (0, 0), (3, -2)),
        ("( -1/2 ; 4 )", (0, 0), (sympy.Rational(-1, 2), 4)),
        ("[-2; 3)", sympy.Interval(0, 1), sympy.Interval.Ropen(-2, 3)),
        ("(3; 7]", sympy.Interval(0, 1), sympy.Interval.Lopen(3, 7)),
    ],
)
def test_typed_values_are_read_exactly(text, like, want):
    assert parse_entry(text, like) == want


@pytest.mark.parametrize(
    "text, like",
    [
        ("__import__('os').system('true')", 3),
        ("x + 1", 3),
        ("1/0", 3),
        ("3; -2", (0, 0)),
        ("[1, 2]", sympy.Interval(0, 1)),
        ("2.5.1", 3),
    ],
)
def test_anything_else_is_refused_not_evaluated(text, like):
    with pytest.raises(EntryParseError):
        parse_entry(text, like)


def test_a_choice_must_be_one_of_its_options():
    options = _FORM.choices["transformation"]
    assert parse_entry("reflect_in_y_axis", "", options) == "reflect_in_y_axis"
    with pytest.raises(EntryParseError):
        parse_entry("rotate", "", options)


# --- the boxes --------------------------------------------------------------


def test_every_move_result_has_a_box_with_words():
    m = _model(3)
    by_ask = boxes(_FORM, m, None)
    assert [a.key for a in m.asks] == list(by_ask)
    names = [b.name for bs in by_ask.values() for b in bs]
    assert names == list(m.results())
    assert all(b.label and b.verdict is None for bs in by_ask.values() for b in bs)


def test_typed_right_answers_are_all_correct():
    for seed in (1, 3, 8):
        m = _model(seed)
        typed = {k: t for n, v in m.results().items() for k, t in _fields(n, v).items()}
        verdicts = [b.verdict for bs in boxes(_FORM, m, typed).values() for b in bs]
        assert {v.status for v in verdicts} == {"correct"}, seed


def test_a_typed_slip_is_followed_through():
    # numbers only: the vertical asymptote misread one unit right, t worked from it
    m = _model(3)
    mx, my = m.ask("M").result("m_x") + 1, m.ask("M").result("m_y")
    typed = {"x_asymptote": str(mx), "m_x": str(mx), "t": str(my - mx)}
    status = {
        b.name: b.verdict.status for bs in boxes(_FORM, m, typed).values() for b in bs
    }
    assert status["x_asymptote"] == "wrong"
    assert status["m_x"] == status["t"] == "follow_through"
    assert status["d_y"] == "missing"


def test_an_unreadable_box_says_why_and_counts_as_missing():
    m = _model(3)
    (box,) = [b for b in boxes(_FORM, m, {"t": "two"})["t"]]
    assert box.problem and box.verdict.status == "missing"


def test_points_and_intervals_are_typed_in_parts():
    m = _model(3)
    shaped = {
        n: v for n, v in m.results().items() if isinstance(v, (tuple, sympy.Interval))
    }
    assert {shape(v) for v in shaped.values()} == {"point", "set"}
    for name, value in shaped.items():
        (box,) = [
            b
            for bs in boxes(_FORM, m, _fields(name, value)).values()
            for b in bs
            if b.name == name
        ]
        assert box.verdict.status == "correct", name
        # the one-line notation reads the same value, for a notation mode later
        assert parse_entry(_text(value), value) == value


@pytest.mark.parametrize(
    "parts, like, why",
    [
        ({"x": "3", "y": ""}, (0, 0), "both coordinates"),
        ({"x": "3", "y": "two"}, (0, 0), "not a number"),
        ({"0.kind": "interval", "0.lo": "1", "0.right": ")"}, _SET, "brackets"),
        ({"0.kind": "interval", "0.left": "<", "0.lo": "1"}, _SET, "piece 1: choose"),
        (
            {"0.kind": "interval", "0.left": "[", "0.hi": "2", "0.right": ")"},
            _SET,
            "both ends",
        ),
        ({"0.kind": "value", "0.v": "1", "1.kind": "value"}, _SET, "piece 2 is empty"),
        ({"0.kind": "value", "0.v": "x"}, _SET, "not a number"),
        ({"0.kind": "ray", "0.v": "1"}, _SET, "not an interval or a value"),
        ({"none": "1", "0.kind": "value", "0.v": "1"}, _SET, "no values is ticked"),
    ],
)
def test_a_part_left_out_or_unreadable_says_which(parts, like, why):
    with pytest.raises(EntryParseError, match=why):
        read_parts(parts, like)


def test_interval_toggles_set_open_and_closed_ends():
    parts = {"0.kind": "interval", "0.left": "(", "0.lo": "-5/2"}
    parts |= {"0.hi": "3", "0.right": "]"}
    want = sympy.Interval.Lopen(sympy.Rational(-5, 2), 3)
    assert read_parts(parts, _SET) == want


def test_a_set_is_the_union_of_its_pieces_or_empty():
    parts = _interval("0.", sympy.Interval.Ropen(-2, 1)) | {"1.kind": "value"}
    parts |= {"1.v": "4"}
    want = sympy.Union(sympy.Interval.Ropen(-2, 1), sympy.FiniteSet(4))
    assert read_parts(parts, _SET) == want
    assert read_parts({"none": "1"}, _SET) == sympy.S.EmptySet


# --- building a set: pieces added and removed -------------------------------


def test_pieces_are_added_at_the_end_and_renumbered_on_removal():
    typed = {"t": "5"}
    typed = apply_action("add:s:value", typed, {"s"})
    typed = apply_action("add:s:interval", typed, {"s"})
    typed |= {"s.0.v": "4", "s.1.lo": "1"}
    assert typed["s.1.kind"] == "interval"
    typed = apply_action("remove:s:0", typed, {"s"})
    assert typed == {"t": "5", "s.0.kind": "interval", "s.0.lo": "1"}


@pytest.mark.parametrize(
    "action", ["add:t:value", "add:s:ray", "remove:s:3", "remove:s:x", "jump"]
)
def test_an_action_on_nothing_is_refused(action):
    with pytest.raises(EntryActionError):
        apply_action(action, {"s.0.kind": "value"}, {"s"})


def test_added_but_empty_pieces_count_as_not_answered():
    m = _model(3)
    typed = {"solution_set.0.kind": "interval", "solution_set.1.kind": "value"}
    (box,) = boxes(_FORM, m, typed)["f_le_0"][-1:]
    assert box.verdict.status == "missing" and not box.problem


def test_a_set_is_said_back_in_the_order_it_was_typed():
    parts = {"0.kind": "value", "0.v": "6"} | {"1.kind": "interval", "1.lo": "1"}
    assert set_text(parts) == "{6} ∪ ?1; …?"
    parts |= {"1.left": "(", "1.hi": "5", "1.right": "]"}
    assert set_text(parts) == "{6} ∪ (1; 5]"
    assert set_text({}) == "nothing yet"
    assert set_text({"none": "1"}) == "no values"


def _pieces(*sets) -> dict[str, str]:
    out = {}
    for i, s in enumerate(sets):
        if isinstance(s, sympy.FiniteSet):
            out |= {f"{i}.kind": "value", f"{i}.v": str(s.args[0])}
        else:
            out |= _interval(f"{i}.", s)
    return out


def test_order_and_joins_get_a_note_not_a_mark():
    a, six, b = sympy.Interval.Lopen(1, 5), sympy.FiniteSet(6), sympy.Interval(7, 8)
    assert tidy_note(_pieces(a, six, b)) == ""
    assert tidy_note(_pieces(six, a, b)) == (
        "The same set, written in order: (1; 5] ∪ {6} ∪ [7; 8]"
    )
    joined = _pieces(sympy.Interval(1, 3), sympy.Interval.Lopen(3, 5))
    assert tidy_note(joined) == "The same set, written more simply: [1; 5]"
    assert read_parts(_pieces(six, a, b), _SET) == read_parts(_pieces(a, six, b), _SET)


@pytest.mark.parametrize("lo", ["-∞", "−∞", "-inf", " - Infinity "])
@pytest.mark.parametrize("hi", ["∞", "inf", "+inf"])
def test_an_interval_may_run_to_infinity(lo, hi):
    parts = {"0.kind": "interval", "0.left": "(", "0.lo": lo, "0.hi": "3"}
    parts |= {"0.right": "]"}
    assert read_parts(parts, _SET) == sympy.Interval(-sympy.oo, 3)
    parts |= {"0.lo": "3", "0.hi": hi, "0.right": ")"}
    assert read_parts(parts, _SET) == sympy.Interval.Lopen(3, sympy.oo)


def test_a_square_bracket_at_infinity_is_read_but_noted():
    parts = {"0.kind": "interval", "0.left": "[", "0.lo": "-∞", "0.hi": "3"}
    parts |= {"0.right": ")"}
    assert read_parts(parts, _SET) == sympy.Interval.open(-sympy.oo, 3)
    assert tidy_note(parts).startswith("∞ is never reached")
    parts |= {"0.left": "("}
    assert tidy_note(parts) == ""
    two = parts | {"1.kind": "interval", "1.left": "(", "1.lo": "5"}
    two |= {"1.hi": "inf", "1.right": ")"}
    flipped = {
        k.replace("0.", "2.").replace("1.", "0.").replace("2.", "1."): v
        for k, v in two.items()
    }
    assert tidy_note(flipped) == ("The same set, written in order: (-∞; 3) ∪ (5; ∞)")
    with pytest.raises(EntryParseError, match="or ∞"):
        read_parts(parts | {"0.lo": "infinite"}, _SET)


def test_a_checked_set_box_carries_its_note():
    m = _model(3)
    want = m.ask("f_le_0").result("solution_set")
    split = sympy.Interval(want.start, (want.start + want.end) / 2)
    rest = sympy.Interval(split.end, want.end, right_open=want.right_open)
    typed = {f"solution_set.{k}": v for k, v in _pieces(rest, split).items()}
    (box,) = boxes(_FORM, m, typed)["f_le_0"][-1:]
    assert box.verdict.status == "correct"
    assert box.note.startswith("The same set, written more simply")


# --- the page, behind PIT_DRAFTS --------------------------------------------

client = TestClient(app_module.app)


def test_entry_is_not_served_without_the_drafts():
    assert not app_module.DRAFTS
    assert client.get("/entry/hyperbola_properties?seed=3").status_code == 404


@needs_deno
def test_with_the_drafts_the_page_asks_and_checks(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    assert client.get("/entry/regression_line?seed=3").status_code == 404
    unseeded = client.get("/entry/hyperbola_properties", follow_redirects=False)
    assert unseeded.status_code == 307
    page = client.get("/entry/hyperbola_properties?seed=3")
    assert page.status_code == 200
    m = _model(3)
    kinds = [shape(v, _FORM.choices.get(n)) for n, v in m.results().items()]
    # a set box starts with no pieces, only its "no values" tick box
    want = sum(1 if k == "set" else len(PARTS[k]) for k in kinds)
    want += len(_FORM.layers)  # a tick box per diagram layer
    # the blank pieces the script copies from sit in <template>s
    shown = re.sub(r"<template.*?</template>", "", page.text, flags=re.S)
    assert shown.count("<input ") + shown.count("<select ") == want
    assert page.text.count('class="box ') == len(m.results())
    t = m.ask("t").result("t")
    checked = client.post(
        "/entry/hyperbola_properties?seed=3",
        content=f"t={t}&d_y=999",
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert checked.status_code == 200
    assert "✓ correct" in checked.text and "✗ not yet" in checked.text
    assert "1 of " in checked.text
    # every layer starts shown; one left unticked stays hidden after Check
    assert page.text.count(" checked>") == len(_FORM.layers)
    ticked = "&".join(f"show.{g}=1" for g in _FORM.layers if g != "asymptotes")
    kept = client.post(
        "/entry/hyperbola_properties?seed=3",
        content=f"t={t}&{ticked}",
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert kept.text.count(" checked>") == len(_FORM.layers) - 1
    assert 'id="show-asymptotes" name="show.asymptotes" value="1">' in kept.text
    assert '#show-asymptotes:not(:checked)) [data-group="asymptotes"]' in kept.text


@needs_deno
def test_adding_a_piece_redraws_without_checking(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    r = client.post(
        "/entry/hyperbola_properties?seed=3",
        content="t=5&action=add:solution_set:interval",
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 200
    assert 'name="solution_set.0.kind" value="interval"' in r.text
    assert 'name="solution_set.0.lo"' in r.text and 'value="5"' in r.text
    assert "steps right" not in r.text and "✓" not in r.text
    # Enter in a box presses the form's first submit button: Check, not an add
    first = r.text.index('<button type="submit"')
    assert r.text[first:].startswith('<button type="submit" class="default"')
    bad = client.post(
        "/entry/hyperbola_properties?seed=3",
        content="action=add:t:interval",
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert bad.status_code == 400


def test_an_oversized_post_is_refused(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    r = client.post(
        "/entry/hyperbola_properties?seed=3",
        content="t=" + "1" * 5000,
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 413
