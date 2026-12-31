"""
The answer pads in a phone's browser (``demo/static/pad.js``): the right answer, tapped
in key by key, earns full marks on every family with a pad; a key that can't come next
does nothing; an unfinished answer is asked for and never marked. Numbers only: the
questions are generated, and requests go to the app in-process.
"""

from __future__ import annotations

import re
from fractions import Fraction

import pytest
import sympy
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.generate import _chrome_slot
from worksheets.grading import answer_format, grade

playwright = pytest.importorskip("playwright.sync_api")


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

client = TestClient(app_module.app)
ORIGIN = "http://pit.test"
FAMILIES = [
    "digit_cards_in_interval",
    "factorise_common_factor",
    "linear_both_sides",
    "linear_formula_subject",
    "ratio_simplest_form",
    "simultaneous_one_multiplier",
    "time_zone_difference",
    "whole_number_part_rounded",
    # sequences: a power of n, an answer in x with one that is a number, several boxes
    "quad_seq_nth_term_formula",
    "arith_terms_in_x",
    "geo_series_sigma",
    "interleaved_sequences_in_x",
    # functions: intervals and unions, x not a value, several values, a point, a log
    "exponential_equation_lead",
    "hyperbola_and_line",
    "log_inverse_shifted_range",
    "exponential_and_line",
    "log_exp_convert",
    "log_find_unknown",
    "line_and_inverse",
    "log_graph_and_inverse",
    "hyperbola_sketch",
    "parabola_and_inverse",
]
SEEDS = (1, 2, 3)


def _serve(route):
    asked = route.request
    path = asked.url.removeprefix(ORIGIN)
    got = client.request(
        asked.method,
        path,
        content=asked.post_data_buffer,
        headers={"content-type": asked.headers.get("content-type", "")},
    )
    keep = ("content-type", "content-security-policy")
    route.fulfill(
        status=got.status_code,
        body=got.content,
        headers={k: got.headers[k] for k in keep if k in got.headers},
    )


@pytest.fixture(scope="module")
def browser():
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def phone(browser, monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.said = []
    page.on("pageerror", lambda e: page.said.append(str(e)))
    page.on("console", lambda m: page.said.append(m.text) if m.type == "error" else 0)
    yield page
    assert page.said == []  # no script error, nothing the site's policy refused
    context.close()


def _open(page, problem_id, seed):
    page.goto(f"{ORIGIN}/answer/{problem_id}?seed={seed}")
    page.wait_for_selector("form[data-ready]")
    return page.locator(".answer")


def _tap(answer, *keys):
    for key in keys:
        answer.locator(f'.pad-key[data-key="{key}"]').tap()


def _focus(answer):
    answer.locator(".pad-cell, .pad-said, math-field").first.tap()


def _check(page):
    page.locator(".tally").evaluate("e => { e.textContent = ''; }")
    page.get_by_role("button", name="Check", exact=True).tap()
    page.wait_for_function(
        "() => { const t = document.querySelector('.tally').textContent;"
        " return (t && t !== 'Checking...') || document.querySelector('.unread'); }"
    )
    return page.locator(".tally").inner_text()


def _number_keys(value, mixed=False) -> list[str]:
    f = Fraction(str(value))
    sign = ["-"] if f < 0 else []
    whole, rest = divmod(abs(f.numerator), f.denominator)
    if f.denominator == 1:
        return [*sign, *str(whole)]
    if mixed and whole:
        return [*sign, *str(whole), "mixed", *str(rest), "next", *str(f.denominator)]
    return [*sign, *str(abs(f.numerator)), "fraction", *str(f.denominator)]


def _sum_keys(expr) -> list[str]:
    """``2n^2 - 6n + 5``: highest power first, each term as typed on the expression
    pad, products of letters (``3nx``) included."""
    keys = []
    for term in sympy.Add.make_args(sympy.expand(expr)):
        a, rest = term.as_coeff_Mul()
        powers = rest.as_powers_dict() if rest != 1 else {}
        size = [] if abs(a) == 1 and powers else list(str(abs(a)))
        body = [*size]
        for letter in sorted(powers, key=str):
            raised = powers[letter]
            body += [str(letter)]
            body += ["power", *str(raised), "right"] if raised != 1 else []
        degree = sum(powers.values())
        keys.append((-degree, ["-" if a < 0 else "+", *body]))
    typed = [k for _, term in sorted(keys, key=lambda t: t[0]) for k in term]
    return typed[1:] if typed[0] == "+" else typed


def _bound_keys(value: str) -> list[str]:
    """A number on a line of maths: a fraction's bottom is reached by an arrow."""
    f = Fraction(value)
    sign = ["-"] if f < 0 else []
    if f.denominator == 1:
        return [*sign, *str(abs(f.numerator))]
    top, bottom = str(abs(f.numerator)), str(f.denominator)
    return [*sign, "fraction", *top, "right", *bottom, "right"]


def _log_keys(expr) -> list[str]:
    """``-log(x)/log(3)`` as minus log to base 3 of x."""
    (letter,) = expr.free_symbols
    times = expr.coeff(sympy.log(letter))
    base = sympy.nsimplify(sympy.exp(1 / abs(times)))
    minus = ["-"] if times < 0 else []
    return [*minus, "log", *_bound_keys(str(base)), "right", str(letter)]


def _root_keys(first: str) -> list[str]:
    """``-sqrt(-x)/2`` as one root, the way it is written by hand: ``-sqrt(-x/4)``."""
    minus = ["-"] if first.startswith("-") else []
    top, bottom = sympy.fraction(sympy.expand(sympy.sympify(first) ** 2))
    if bottom == 1:
        return [*minus, "root", *_sum_keys(top)]
    return [*minus, "root", "fraction", *_sum_keys(top), "right", *str(bottom)]


def _give(answer, pad: str, expected: str, *, mixed: bool = False) -> None:
    """Tap *expected* (the reveal's wording) into *answer*'s pad."""
    _focus(answer)
    first = expected.split(" or ")[0]
    if pad == "number":
        _tap(answer, *_number_keys(first, mixed))
    elif pad == "ratio":
        a, b = first.split(" : ")
        _tap(answer, *a, "next", *b)
    elif pad == "clock":
        _tap(answer, *first.replace(" ", ""))  # a full box hands on to the next
    elif pad == "difference":
        hours = re.search(r"(\d+) hour", first)
        minutes = re.search(r"(\d+) minute", first)
        hours, minutes = (m[1] if m else "" for m in (hours, minutes))
        _tap(answer, *hours)
        if minutes:
            answer.locator(".pad-cell").nth(1).tap()
            _tap(answer, *minutes)
        answer.get_by_role("button", name=first.split()[-1], exact=True).tap()
    elif pad == "named":
        for n, value in enumerate(re.findall(r"= ([^,]+)", first)):
            field = answer.locator(".pad-named").nth(n)
            field.locator(".pad-cell").first.tap()
            _tap(answer, *_number_keys(value))
    elif pad == "point":
        for n, value in enumerate(re.findall(r"-?\d+(?:/\d+)?", first)):
            if n:
                answer.locator(".pad-cell").last.tap()
            _tap(answer, *_number_keys(value))
    elif pad == "solutions":
        for n, value in enumerate(expected.split(" or ")):
            _tap(answer, *(["or"] if n else []), *_bound_keys(value))
    elif pad == "interval":
        for part in re.findall(r"or|[a-z](?![a-z])|∈ ℝ|[<>≤≥=≠]|-?[\d/]+", expected):
            if re.fullmatch(r"-?[\d/]+", part):
                _tap(answer, *_bound_keys(part))
            elif part == "x":  # the pad's own letter, whichever it is
                answer.locator(".letters .pad-key").first.tap()
            else:
                _tap(answer, "real" if part == "∈ ℝ" else part)
    elif pad == "log" and "log" in first:
        _tap(answer, *_log_keys(sympy.sympify(first)))
    elif power := re.fullmatch(r"\(?(\d+)(?:/(\d+)\))?\*\*([a-z])", first):
        if power[2]:
            _tap(answer, "brackets", *_bound_keys(f"{power[1]}/{power[2]}"), "right")
        else:
            _tap(answer, *power[1])
        _tap(answer, "power", power[3])
    elif pad == "words":
        _tap(answer, *re.findall(r"[a-z]+", first))
    elif root := re.fullmatch(r"(?:(\d+)\*)?sqrt\((\d+)\)(?:/(\d+))?", first):
        # 3*sqrt(5)/2
        size = [*(root[1] or ""), "root", *root[2]]
        if root[3]:
            size = ["fraction", *size, "right", "right", *root[3]]
        _tap(answer, *size)
    elif re.search(r"sqrt\(-?[a-z]\)", first):
        _tap(answer, *_root_keys(first))
    elif "(" in first:  # 5*(6*x - 5)
        factor, bracket = re.fullmatch(r"(\d+)\*\((.+)\)", first).groups()
        _tap(answer, *factor, "brackets", *_sum_keys(sympy.sympify(bracket)))
    else:  # d/4 - 2 as (d - 8)/4
        top, bottom = sympy.fraction(sympy.together(sympy.sympify(first)))
        if bottom == 1:
            _tap(answer, *_sum_keys(top))
            return
        _tap(answer, "fraction", *_sum_keys(top), "right")
        _tap(answer, *str(bottom))


def _expected(problem_id, seed) -> list[str]:
    blank = [{"value": ""}] * len(answer_format(problem_id))
    steps = grade(problem_id, seed, blank, reveal=True)["steps"]
    return [s["expected_value"] for s in steps]


@pytest.mark.parametrize("problem_id", FAMILIES)
def test_the_right_answer_tapped_in_earns_full_marks(phone, problem_id):
    steps = answer_format(problem_id)
    most = sum(s["marks"] for s in steps)
    for seed in SEEDS:
        answers = _open(phone, problem_id, seed)
        for n, (step, text) in enumerate(zip(steps, _expected(problem_id, seed))):
            _give(answers.nth(n), step["pad"], text, mixed=seed % 2 == 0)
        said = _check(phone)
        assert said.startswith(f"{most} of {most} mark"), (seed, said)
        assert phone.evaluate("document.documentElement.scrollWidth") <= 390


def _line(answer) -> str:
    """What a pad would send, with the boxes read as they show."""
    return " ".join(answer.locator(".pad-line").inner_text().split())


def _tex(answer) -> str:
    return answer.locator("math-field").evaluate("m => m.getValue('latex')")


def test_a_number_key_that_cant_come_next_does_nothing(phone):
    (answer,) = _open(phone, "linear_both_sides", 3).all()
    _focus(answer)
    _tap(answer, ".", "mixed", "-", "-", "3", "-", ".", ".", "5", "fraction", "mixed")
    assert _line(answer) == "− 3.5"
    _tap(answer, *["delete"] * 4)
    assert _line(answer) == ""


def test_an_expression_key_that_cant_come_next_does_nothing(phone):
    (answer,) = _open(phone, "linear_formula_subject", 3).all()
    _focus(answer)
    _tap(answer, "+", "times", "3", "+", "+", "times", "d", "4", ".")
    assert _tex(answer) == "3+d"
    # 4 1/2 would be read as 4 times 1/2, so the half can't be finished
    _tap(answer, *["delete"] * 3, "4", "times", "fraction", "1", "right", "2")
    assert _tex(answer).startswith("4\\times")
    _tap(answer, *["left"] * 5, "delete")
    assert _tex(answer).startswith("4\\times")


@pytest.mark.parametrize(
    "problem_id, keys, said",
    [
        ("linear_both_sides", ["-"], "Finish"),
        ("linear_both_sides", ["3", "."], "Finish"),
        ("linear_both_sides", ["3", "fraction"], "Finish"),
        ("linear_both_sides", ["3", "fraction", "0"], "0 at the bottom"),
        ("linear_both_sides", ["4", "mixed", "1"], "Finish"),
        ("ratio_simplest_form", ["3"], "Finish"),
        ("simultaneous_one_multiplier", ["3"], "Finish"),
        ("factorise_common_factor", ["3", "brackets"], "Finish"),
        ("factorise_common_factor", ["3", "x", "+"], "Finish"),
        ("factorise_common_factor", ["3", "fraction"], "Finish"),
        ("factorise_common_factor", ["root"], "Finish"),
        ("hyperbola_and_line", ["x"], "Finish"),
        ("hyperbola_and_line", ["x", "<"], "Finish"),
        ("hyperbola_and_line", ["3", "<", "x", "≤"], "Finish"),
        ("hyperbola_and_line", ["x", "<", "3", "or"], "Finish"),
        ("exponential_equation", ["3", "or"], "Finish"),
        ("exponential_equation", ["3", "or", "-"], "Finish"),
        ("time_zone_difference", ["7", "next", "5"], "two digits"),
        ("time_zone_difference", ["2", "5", "1", "0"], "24-hour"),
    ],
)
def test_an_unfinished_answer_is_asked_for_and_not_marked(
    phone, problem_id, keys, said
):
    answer = _open(phone, problem_id, 3).first
    sent = []
    phone.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
    _focus(answer)
    _tap(answer, *keys)
    assert _check(phone) == ""
    assert said in answer.locator(".result").inner_text()
    assert sent == []


def test_a_difference_needs_its_direction_and_minutes_under_sixty(phone):
    answer = _open(phone, "time_zone_difference", 3).nth(1)
    _focus(answer)
    _tap(answer, "5")
    _check(phone)
    assert "ahead or behind" in answer.locator(".result").inner_text()
    answer.get_by_role("button", name="ahead", exact=True).tap()
    answer.locator(".pad-cell").nth(1).tap()
    _tap(answer, "7", "5")
    _check(phone)
    assert "59" in answer.locator(".result").inner_text()


def test_a_wrong_answer_is_marked_and_can_be_changed(phone):
    (answer,) = _open(phone, "linear_both_sides", 3).all()  # -4/3
    assert _check(phone) == "Fill in an answer first."
    _focus(answer)
    _tap(answer, *_number_keys("4/3"))
    assert _check(phone) == "0 of 2 marks"
    assert "Not right" in answer.locator(".result").inner_text()
    _tap(answer, "delete", "delete", "delete", "-", "4", "fraction", "3")
    assert answer.locator(".result").inner_text() == ""  # the old mark goes at once
    assert _check(phone) == "2 of 2 marks"


def test_a_part_left_blank_is_not_called_wrong(phone):
    answers = _open(phone, "whole_number_part_rounded", 3)
    expected = _expected("whole_number_part_rounded", 3)
    _give(answers.nth(0), "number", expected[0])
    assert _check(phone) == "1 of 3 marks"
    assert answers.nth(1).locator(".result").inner_text() == "Not answered."


@pytest.mark.parametrize(
    "problem_id, typed",
    [
        ("linear_both_sides", "-4/3"),
        ("linear_both_sides", "-1 1/3"),
        ("ratio_simplest_form", "3:2"),
        ("factorise_common_factor", "5(6x-5)"),
        ("linear_formula_subject", "(d-8)/4"),
        ("linear_formula_subject", "d/4"),
    ],
)
def test_a_laptop_keyboard_types_the_same_keys(phone, problem_id, typed):
    (answer,) = _open(phone, problem_id, 3).all()
    _focus(answer)
    # keys no pad has, and no digit, are not taken
    phone.keyboard.type("$!q" + typed, delay=20)
    if typed == "d/4":
        phone.keyboard.press("ArrowRight")
        phone.keyboard.type("-2", delay=20)
    phone.keyboard.press("Enter")
    phone.wait_for_function(
        "() => document.querySelector('.tally').textContent.includes('mark')"
    )
    got, most = re.findall(r"\d+", phone.locator(".tally").inner_text())
    assert got == most


def test_number_words_can_be_typed_but_not_misspelt(phone):
    answer = _open(phone, "whole_number_part_rounded", 3).nth(1)
    _focus(answer)
    phone.keyboard.type("fourteen thousand, two hundred and sevventy-four", delay=5)
    assert _line(answer) == "fourteen thousand two hundred and seventy four"
    assert _check(phone) == "1 of 3 marks"


def test_the_keys_are_the_same_on_every_draw(phone):
    keys = "e => [...e.querySelectorAll('.pad-key')].map(k => k.dataset.key).join()"
    for problem_id in ("linear_both_sides", "whole_number_part_rounded"):
        seen = {
            tuple(a.evaluate(keys) for a in _open(phone, problem_id, seed).all())
            for seed in SEEDS
        }
        assert len(seen) == 1


def test_an_interval_key_that_cant_come_next_does_nothing(phone):
    answer = _open(phone, "hyperbola_and_line", 1).nth(6)
    _focus(answer)
    _tap(answer, "<", "or", "3", "≤", "≠", "x", "x", "3", ">", "<", "-", "5", "≠", "<")
    assert _tex(answer) == r"3\le x<-5"
    _tap(answer, "or", "or", "x", "real", "≠")  # neither is a piece among others
    assert _tex(answer).endswith("x")
    _tap(answer, "delete", "delete")
    assert _tex(answer) == r"3\le x<-5"


def test_a_wrong_first_bound_can_be_replaced(phone):
    answer = _open(phone, "hyperbola_and_line", 1).nth(6)
    _focus(answer)
    _tap(answer, "3", "<", "x", "left", "left", "delete", "4")
    assert _tex(answer) == "4<x"


def test_deleting_one_bracket_takes_both(phone):
    (answer,) = _open(phone, "factorise_common_factor", 3).all()
    _focus(answer)
    _tap(answer, "5", "brackets", "6", "x", "right", "delete")
    assert _tex(answer) == "56x"
    _tap(answer, "delete", "delete", "brackets", "7", "x")
    assert _tex(answer) == r"5\left(7x\right)"


def test_a_log_is_always_of_a_bracket(phone):
    answer = _open(phone, "exponential_and_line", 1).nth(7)
    _focus(answer)
    _tap(answer, "log", "3")
    _check(phone)
    assert "Finish" in answer.locator(".result").inner_text()
    _tap(answer, "right", "x", "right", "delete")  # log base 3 of x, or base 3x?
    _check(phone)
    assert "Finish" in answer.locator(".result").inner_text()


@pytest.mark.parametrize(
    "problem_id, n, typed, tex",
    [
        (
            "hyperbola_and_line",
            6,
            "3<x<=5ox>=7",
            r"3<x\le5\operatorname{\mathrm{or}}x\ge7",
        ),
        ("exponential_equation", 0, "2o-6", r"2\operatorname{\mathrm{or}}-6"),
    ],
)
def test_or_and_the_signs_can_be_typed(phone, problem_id, n, typed, tex):
    answer = _open(phone, problem_id, 1).nth(n)
    _focus(answer)
    phone.wait_for_timeout(400)  # a person takes longer from a tap to a key
    phone.keyboard.type(typed, delay=20)
    assert _tex(answer) == tex


def test_a_question_about_a_graph_shows_it(phone):
    _open(phone, "hyperbola_and_line", 1)
    assert phone.locator(".slot-graph svg").count() == 1


def test_a_fraction_after_a_sign_starts_empty(phone):
    answer = _open(phone, "hyperbola_and_line", 1).nth(6)
    _focus(answer)
    _tap(answer, "x", "≤", "fraction", "1", "right", "2", "right", "or")
    _tap(answer, "x", ">", "3", "fraction", "2")  # 3 is taken as its top
    assert _tex(answer) == r"x\le\frac12\operatorname{\mathrm{or}}x>\frac32"


def test_a_full_line_takes_no_more_keys_but_can_be_changed(phone):
    (answer,) = _open(phone, "factorise_common_factor", 1).all()
    _focus(answer)
    _tap(answer, "brackets", *"1234567890" * 2, "5", "x", "+")
    full = _tex(answer)
    assert full == r"\left(12345678901234567890\right)"
    _tap(answer, "delete", "delete", "7", "x", "+")
    assert _tex(answer) == r"\left(1234567890123456787x\right)"
    _check(phone)  # and what fits the pad is marked, not refused
    assert "Not right" in answer.locator(".result").inner_text()
