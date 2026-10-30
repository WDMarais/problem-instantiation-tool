"""
Step-by-step answer entry (``worksheets/entry.py``): the problem model's second
representation, piloted on ``hyperbola_properties``.

Typed answers are read by a strict parser, never evaluated as code; every move
result gets a box with words; typed text reaches the follow-through checker; and
the page is served only with the drafts. Numbers only.
"""

import pytest
import sympy
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.entry import (
    FORMS,
    PARTS,
    EntryParseError,
    boxes,
    parse_entry,
    read_parts,
    shape,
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


def _fields(name, value) -> dict[str, str]:
    """A value as a student would fill in its box's parts (form field → text)."""
    if isinstance(value, sympy.Interval):
        return {
            f"{name}.left": "(" if value.left_open else "[",
            f"{name}.lo": str(value.left),
            f"{name}.hi": str(value.right),
            f"{name}.right": ")" if value.right_open else "]",
        }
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
    assert {shape(v) for v in shaped.values()} == {"point", "interval"}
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
        (
            {"left": "", "lo": "1", "hi": "2", "right": ")"},
            sympy.Interval(0, 1),
            "brackets",
        ),
        (
            {"left": "<", "lo": "1", "hi": "2", "right": ")"},
            sympy.Interval(0, 1),
            "brackets",
        ),
        (
            {"left": "[", "lo": "", "hi": "2", "right": ")"},
            sympy.Interval(0, 1),
            "both ends",
        ),
    ],
)
def test_a_part_left_out_or_unreadable_says_which(parts, like, why):
    with pytest.raises(EntryParseError, match=why):
        read_parts(parts, like)


def test_interval_toggles_set_open_and_closed_ends():
    parts = {"left": "(", "lo": "-5/2", "hi": "3", "right": "]"}
    want = sympy.Interval.Lopen(sympy.Rational(-5, 2), 3)
    assert read_parts(parts, sympy.Interval(0, 1)) == want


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
    want = sum(
        len(PARTS[shape(v, _FORM.choices.get(n))]) for n, v in m.results().items()
    )
    want += len(_FORM.layers)  # a tick box per diagram layer
    assert page.text.count("<input ") + page.text.count("<select ") == want
    assert page.text.count('class="box"') == len(m.results())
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


def test_an_oversized_post_is_refused(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    r = client.post(
        "/entry/hyperbola_properties?seed=3",
        content="t=" + "1" * 5000,
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 413
