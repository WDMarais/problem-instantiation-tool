"""The sequences check (placement/sequences_check.py) and its page: every line's right
answer, worked out here from what the question prints; what a slip, a blank and a lost
line count as; when a question is left out; what is credited; the state it carries; and,
through the site, that the browser keeps what was settled and nothing else. Requests go
to the app in-process.
"""

from __future__ import annotations

import html
import json
import re

import pytest
import sympy
from fastapi.testclient import TestClient
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

import demo.app as app_module
from content.graph.sequences import SEQUENCES
from placement.sequences_check import (
    ASKED,
    IN_LETTERS,
    MISSED,
    QUESTIONS,
    RIGHT,
    UNSURE,
    Outcome,
    SequencesCheckError,
    cannot,
    decode,
    encode,
    item,
    mark,
    next_question,
    result,
    skipped,
)
from placement.sequences_page import PATH, records
from worksheets.generate import _chrome_slot
from worksheets.variants import variant

client = TestClient(app_module.app)
n = sympy.Symbol("n")
SEEDS = (1, 7, 26, 4000)


def _printed(it):
    """The terms and the other numbers the question prints."""
    v = variant(it.problem_id, it.seed)
    plain = [
        re.sub(r"(-?)\s*\\d?frac\{(\d+)\}\{(\d+)\}", r"\1\2/\3", t)
        for t in (v.display_math, v.instruction)
    ]
    tex = re.sub(r"([+-])\s+", r" \1", plain[0].replace(r"\ ", " "))
    terms = [sympy.Rational(t) for t in re.findall(r"[+-]?\d+(?:/\d+)?", tex)]
    asked = [sympy.Rational(t) for t in re.findall(r"\$(-?\d+(?:/\d+)?)\$", plain[1])]
    return terms, asked


def _maths(tex: str):
    """The value of a printed expression."""
    tex = re.sub(r"\\(left|right)", "", tex).replace(r"\cdot", "*")
    tex = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex)
    tex = re.sub(r"\^\{([^{}]*)\}", r"^(\1)", tex)
    assert "\\" not in tex and "{" not in tex, tex
    return parse_expr(
        tex,
        transformations=(
            *standard_transformations,
            implicit_multiplication,
            convert_xor,
        ),
    )


def _sigma_by_hand(tex: str) -> dict:
    low, high, inside = re.fullmatch(r"\\sum_\{k=(\d+)\}\^\{(\d+)\}(.*)", tex).groups()
    terms = [_maths(inside).subs("k", k) for k in range(int(low), int(high) + 1)]
    assert int(low) != 1, "the count is only the number on top"
    return {"first": terms[0], "second": terms[1], "count": len(terms)}


def _convergence_by_hand(tex: str) -> dict:
    """r from the first two printed terms, and the third checked against it."""
    depth, parts = 0, [""]
    for i, c in enumerate(tex):
        depth += (c in "({") - (c in ")}")
        if depth == 0 and c in "+-" and i:
            parts.append("")
        parts[-1] += c
    one, two, three = (_maths(t) for t in parts[:3])
    assert sympy.simplify(three * one - two**2) == 0
    return {"r": sympy.simplify(two / one), "condition": "between"}


def _by_hand(it) -> dict:
    """Each line's answer from the printed question alone, by adding terms up one at a
    time where the memo has a formula."""
    display = variant(it.problem_id, it.seed).display_math
    if it.key == "sigma":
        return _sigma_by_hand(display)
    if it.key == "convergence":
        return _convergence_by_hand(display)
    terms, asked = _printed(it)
    t1, t2 = terms[:2]
    d, r = t2 - t1, t2 / t1 if t1 else None
    if it.key == "arith_term":
        at = next(k for k in range(1, 500) if t1 + (k - 1) * d == asked[0])
        return {"d": d, "general_term": t1 + (n - 1) * d, "n_value": at}
    if it.key == "arith_sum":
        return {"formula": "arith_sum", "a": t1, "d": d, "n": asked[0]}
    if it.key == "arith_terms":
        return {"formula": "arith_sum", "a": t1, "d": d, "value": asked[0]}
    if it.key == "geo_term":
        return {"formula": "geo_term", "a": t1, "r": r, "value": asked[0]}
    if it.key == "geo_sum":
        return {"formula": "geo_sum", "a": t1, "r": r, "n": asked[0]}
    if it.key == "geo_infinity":
        assert abs(r) < 1
        return {"formula": "geo_infinity", "a": t1, "r": r}
    a, b, c = sympy.symbols("a b c")
    u1, u2, u3 = (a * k * k + b * k + c for k in (1, 2, 3))
    return {
        "s": terms[2] - 2 * terms[1] + terms[0],
        "s_is": _key(u3 - 2 * u2 + u1),
        "t1_is": _key(u1),
        "step_is": _key(u2 - u1),
    }


def _key(expression) -> str:
    """The one choice in letters that is this expression."""
    fits = [
        k
        for k in IN_LETTERS
        if sympy.expand(sympy.sympify(re.sub(r"(\d)", r"\1*", k)) - expression) == 0
    ]
    assert len(fits) == 1
    return fits[0]


@pytest.mark.parametrize("key", QUESTIONS)
def test_the_answers_worked_out_from_the_question_are_right(key):
    for seed in SEEDS:
        it = item(key, seed)
        assert mark(it, _by_hand(it)).lines == (RIGHT,) * len(it.lines), (key, seed)


@pytest.mark.parametrize("key", QUESTIONS)
def test_a_wrong_last_line_is_that_lines_miss_alone(key):
    it = item(key, 7)
    typed = _by_hand(it)
    last = it.lines[-1]
    typed[last.name] = "a" if last.options else typed[last.name] + 1
    said = mark(it, typed).lines
    assert said == (RIGHT,) * (len(said) - 1) + (MISSED,)


def test_one_slip_is_one_miss():
    # T_n written properly from a wrong d, with d one out: the writing was right
    it = item("arith_term", 7)
    (t1, *_), _ = _printed(it)
    d = _by_hand(it)["d"] + 1
    typed = {"d": d, "general_term": t1 + (n - 1) * d}
    assert mark(it, typed).lines == (MISSED, RIGHT, UNSURE)
    # and a wrong d doesn't touch the rest of a formula's letters
    it = item("arith_sum", 7)
    typed = _by_hand(it)
    typed["d"] += 1
    assert mark(it, typed).lines == (RIGHT, RIGHT, MISSED, RIGHT)


def test_a_wrong_line_under_a_blank_one_is_not_called_a_miss():
    it = item("arith_term", 7)
    at = _by_hand(it)["n_value"]
    assert mark(it, {"n_value": at + 1}).lines == (UNSURE, UNSURE, UNSURE)
    # but a right one counts, however it was found
    assert mark(it, {"n_value": at}).lines == (UNSURE, UNSURE, RIGHT)


@pytest.mark.parametrize("key", [k for k, q in QUESTIONS.items() if q.set_up])
def test_every_other_choice_of_formula_or_letters_is_a_miss(key):
    it = item(key, 7)
    right = _by_hand(it)
    picks = [ln for ln in it.lines if ln.options]
    if not picks:
        assert key == "sigma"
        return
    for ln in picks:
        for other in set(ln.options) - {right[ln.name]}:
            said = mark(it, right | {ln.name: other})
            assert said.lines.count(MISSED) == 1, (ln.name, other)
            assert said.nodes()[ln.node] == MISSED
    # a letter left blank leaves the move open, whatever else is right
    ln = picks[0]
    blank = {k: v for k, v in right.items() if k != ln.name}
    assert mark(it, blank).nodes()[ln.node] == UNSURE


def test_a_count_one_short_is_the_counts_miss_alone():
    it = item("sigma", 7)
    typed = _by_hand(it)
    typed["count"] -= 1
    said = mark(it, typed).nodes()
    assert said == {"series.expand_sigma": RIGHT, "series.count_terms": MISSED}


def test_a_ratio_with_another_letter_in_it_asks_again():
    so_far = encode(_done()[: list(QUESTIONS).index("convergence")])
    got = _post(do="answer", so_far=so_far, r="(n - 5)/3", condition="between")
    assert "as a formula in x" in got.text
    assert 'value="between" selected' in got.text


def test_the_sum_itself_is_never_asked_for():
    asked = {ln.name for q in QUESTIONS.values() if q.set_up for ln in q.lines}
    assert not asked & {"S_k", "S_inf", "n_value", "b", "c"}


def test_a_line_that_cannot_be_followed_from_a_wrong_one_is_not_called_a_miss():
    # with d one out, no term has the value, so there was no right n to find
    it = item("arith_term", 7)
    _, (value,) = _printed(it)
    typed = _by_hand(it)
    t1 = typed["general_term"].subs(n, 1)
    wrong = next(d for d in range(100, 200) if (value - t1) % d)
    typed |= {"d": wrong, "general_term": t1 + (n - 1) * wrong, "n_value": 3}
    assert mark(it, typed).lines == (MISSED, RIGHT, UNSURE)


def test_a_line_that_was_not_asked_is_refused():
    with pytest.raises(SequencesCheckError):
        mark(item("arith_sum", 7), {"T_n": 3})


def _done(**said):
    """The outcomes of a whole check, all right but for ``said``."""
    out = []
    while (key := next_question(out)) is not None:
        lines = said.get(key, (RIGHT,) * len(QUESTIONS[key].lines))
        out.append(Outcome(key, lines))
    return out


def test_all_right_is_every_move_right_and_nothing_else_claimed():
    got = result(_done())
    assert all(s.state == RIGHT for s in got.values())
    assert set(ASKED) <= set(got) <= set(SEQUENCES.nodes)
    # the first differences were never a line of their own
    assert got["pattern.first_differences"].credited
    assert not got["series.arith.sum"].credited
    # adding only some of the terms, for one, was neither asked nor needed
    assert "series.sum_between" not in got


def test_a_missed_sum_leaves_out_the_question_that_runs_it_backwards():
    done = _done(arith_sum=(RIGHT, RIGHT, RIGHT, MISSED))
    assert "arith_terms" not in [o.key for o in done]
    assert len(done) == len(QUESTIONS) - 1
    got = result(done)
    assert got["series.arith.sum"].state == MISSED
    assert got["series.terms_for_sum"].state == UNSURE


def test_right_once_and_wrong_once_is_not_sure():
    got = result(_done(geo_term=(RIGHT, RIGHT, MISSED, RIGHT)))
    assert got["series.geo.common_ratio"].state == UNSURE
    assert got["series.geo.general_term"].state == RIGHT
    # and is not credited from above: what they did outranks what we infer
    got = result(_done(geo_sum=(RIGHT, RIGHT, MISSED, RIGHT)))
    assert got["series.geo.common_ratio"].state == UNSURE


def test_a_blank_takes_nothing_from_a_line_that_was_marked():
    got = result(_done(geo_sum=(RIGHT, RIGHT, UNSURE, RIGHT)))
    assert got["series.geo.common_ratio"].state == RIGHT


def test_nothing_right_credits_nothing():
    done = []
    while (key := next_question(done)) is not None:
        done.append(cannot(key))
    assert {s.state for s in result(done).values()} == {MISSED, UNSURE}


def test_a_skip_is_never_right_never_missed_and_never_kept():
    done = []
    while (key := next_question(done)) is not None:
        done.append(skipped(key))
        assert records(done[-1], 26) == []
    assert len(done) == len(QUESTIONS), "a skipped sum still asks the one after it"
    assert {s.state for s in result(done).values()} == {UNSURE}
    # and it doesn't soften a miss elsewhere
    got = result(_done(geo_term=(UNSURE,) * 4, geo_sum=(MISSED,) * 4))
    assert got["series.geo.sum"].state == MISSED


def test_the_state_goes_round_and_a_made_up_one_is_refused():
    for done in (_done(), _done(arith_sum=(MISSED,) * 4), []):
        assert list(decode(encode(done))) == done
    for bad in ("r", "rrrr", "xyz", encode(_done()) + ".rr", "."):
        with pytest.raises(SequencesCheckError):
            decode(bad)


def test_a_result_is_kept_only_where_it_is_settled():
    got = records(Outcome("arith_term", (RIGHT, MISSED, UNSURE)), 26)
    assert [(r["skill"], r["result"]) for r in got] == [
        ("node:series.arith.common_difference", "passed"),
        ("node:series.arith.general_term", "missed"),
    ]
    assert {r["from"] for r in got} == {"check/sequences/26/arith_term"}
    assert {r["how"] for r in got} == {"checked"}


# ── through the site ────────────────────────────────────────────────────────────


def _post(**form):
    return client.post(PATH, data={"seed": "7", **form})


def _typed(it):
    return {k: str(v).replace("**", "^") for k, v in _by_hand(it).items()}


def test_a_whole_check_through_the_site():
    page = client.get(PATH).text
    assert re.search(r'name="seed" value="[1-9]\d{0,3}"', page)
    got = _post(do="start")
    kept = []
    for key in QUESTIONS:
        so_far = re.search(r'name="so_far" value="([rmu.]*)"', got.text)[1]
        got = _post(do="answer", so_far=so_far, **_typed(item(key, 7)))
        assert got.status_code == 200
        data = re.search(r'id="check-results">(.*?)</script>', got.text)[1]
        kept += json.loads(data)
    assert "What to do next" in got.text and "You got every step we asked" in got.text
    assert "we didn&#x27;t ask you to work it out" in got.text.replace("'", "&#x27;")
    assert {r["result"] for r in kept} == {"passed"}
    assert {r["skill"] for r in kept} == {f"node:{a}" for a in ASKED}
    said = html.unescape(re.sub(r"<[^>]+>", " ", got.text))
    assert not re.search(r"you('d| would| will) pass", said)


def _last_page(**buttons):
    """The result page, pressing "cannot" on every question but these."""
    got = _post(do="start")
    for key in QUESTIONS:
        if "so_far" not in got.text:
            break
        so_far = re.search(r'name="so_far" value="([rmu.]*)"', got.text)[1]
        got = _post(do=buttons.get(key, "cannot"), so_far=so_far)
    return got.text


def test_the_result_opens_with_the_one_step_to_start_with():
    page = _last_page(arith_term="skip")
    heads = re.findall(r"<h2>(.*?)</h2>", page)
    assert heads[:3] == ["Start with this", "Missed", "Not sure yet"]
    assert "question below" in page.replace("\n", " ")


def test_skipping_everything_says_what_to_do_and_keeps_nothing():
    page = _last_page(**dict.fromkeys(QUESTIONS, "skip"))
    heads = re.findall(r"<h2>(.*?)</h2>", page)
    assert heads[:2] == ["What to do next", "Not sure yet"]
    assert "Missed" not in heads and "Right" not in heads
    assert 'id="check-results">[]<' in page


@pytest.mark.parametrize("typed", ["2 3", "x + 1", "1/0", "__import__('os')", "$5$"])
def test_an_unreadable_line_asks_again_and_keeps_what_was_typed(typed):
    got = _post(do="answer", d=typed, n_value="4")
    assert got.status_code == 200
    assert "couldn&#x27;t read" in got.text and 'id="check-results"' not in got.text
    assert "Question 1, of up to 9" in got.text
    assert 'name="n_value" value="4"' in got.text


def test_a_pick_is_kept_when_another_line_cannot_be_read():
    got = _post(do="answer", so_far="uuu", formula="geo_sum", d="2 3")
    assert "Question 2, of up to 9" in got.text
    assert re.findall(r'value="(\w*)" checked', got.text) == ["geo_sum"]
    # "Not sure" is a blank, not a choice
    assert "Fill in the lines" in _post(do="answer", so_far="uuu", formula="").text


def test_a_form_the_page_did_not_make_is_refused():
    assert _post(do="answer", so_far="uuu", formula="zz").status_code == 400
    assert _post(do="answer", so_far="zz").status_code == 400
    assert _post(do="dance").status_code == 400
    assert client.post(PATH, data={"seed": "0", "do": "start"}).status_code == 400
    assert _post(do="start", d="1" * 5000).status_code == 413
    whole = encode(_done())
    assert _post(do="skip", so_far=whole).status_code == 400


def test_the_browser_keeps_what_was_marked_and_the_report_shows_it():
    playwright = pytest.importorskip("playwright.sync_api")

    def serve(route):
        r = route.request
        got = client.request(
            r.method,
            r.url.removeprefix("http://pit.test"),
            content=r.post_data_buffer,
            headers={"content-type": r.headers.get("content-type", "")},
        )
        route.fulfill(
            status=got.status_code, body=got.content, headers=dict(got.headers)
        )

    with _chrome_slot(), playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1366, "height": 768})
        context.route("http://pit.test/**", serve)
        page = context.new_page()
        page.goto("http://pit.test" + PATH)
        seed = int(page.locator("[name=seed]").input_value())
        page.click("text=Start")
        for name, value in _typed(item("arith_term", seed)).items():
            page.fill(f"[name={name}]", value)
        page.click("text=Check my lines")
        page.wait_for_selector("text=Your last answer")
        kept = page.evaluate("pitResults.all()")
        assert len(kept) == 3 and {r["result"] for r in kept} == {"passed"}
        assert {r["date"] for r in kept} == {page.evaluate("pitResults.today()")}
        # the next question is a pick and its letters
        typed = _typed(item("arith_sum", seed))
        page.check(f"[name=formula][value={typed.pop('formula')}]")
        for name, value in typed.items():
            page.fill(f"[name={name}]", value)
        page.click("text=Check my lines")
        page.wait_for_selector("text=Question 3")
        kept = page.evaluate("pitResults.all()")
        assert "node:series.arith.sum" in {r["skill"] for r in kept}
        assert len(kept) == 5 and {r["result"] for r in kept} == {"passed"}
        page.goto("http://pit.test/me/report")
        said = page.locator("#my-report").inner_text()
        assert "5 steps checked" in said and "5 marked by the site" in said
        assert f"Sequences check #{seed:04}" in said
        browser.close()
