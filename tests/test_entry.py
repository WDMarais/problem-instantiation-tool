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
from worksheets.entry import FORMS, EntryParseError, boxes, parse_entry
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
    """A value as a student would type it."""
    if isinstance(value, sympy.Interval):
        left = "(" if value.left_open else "["
        right = ")" if value.right_open else "]"
        return f"{left}{value.left}; {value.right}{right}"
    if isinstance(value, tuple):
        return f"({value[0]}; {value[1]})"
    return str(value)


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
        typed = {n: _text(v) for n, v in m.results().items()}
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
    assert page.text.count("<input ") + page.text.count("<select ") == len(m.results())
    t = m.ask("t").result("t")
    checked = client.post(
        "/entry/hyperbola_properties?seed=3",
        content=f"t={t}&d_y=999",
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert checked.status_code == 200
    assert "✓ correct" in checked.text and "✗ not yet" in checked.text
    assert "1 of " in checked.text


def test_an_oversized_post_is_refused(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    r = client.post(
        "/entry/hyperbola_properties?seed=3",
        content="t=" + "1" * 5000,
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 413
