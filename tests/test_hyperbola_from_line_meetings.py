"""
``hyperbola_from_line_meetings`` (2025 November P1 Q6): a hyperbola found from
where a line through its asymptote's foot meets it.

The generator's answers are never trusted: h and x_f are read off the printed
6.2, and f is found by trying every whole a and c in a box and keeping those whose
f and g satisfy the printed conditions — no algebra. The translation is checked by
moving g and testing that it lands on a line f is symmetric about and cuts twice.
Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways. Numbers only.
"""

import random
import re
from fractions import Fraction

import pytest
import sympy

from content.problems.hyperbola_from_line_meetings import (
    _gen,
    hyperbola_from_line_meetings,
)
from content.scope.hyperbola_from_line_meetings import (
    hyperbola_from_line_meetings_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.functions import template_hyperbola_from_line_meetings

_SEEDS = range(200)
_ID = hyperbola_from_line_meetings.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: hyperbola_from_line_meetings}))


def _read(params):
    card = template_hyperbola_from_line_meetings(params)
    ask = card.subparts[1].instruction
    h, x_f = (int(v) for v in re.findall(r"\$x = (-?\d+)\$", ask))
    return h, x_f


def _search(h, x_f):
    """Every whole (a, p, q) in a box whose f and g = x + p meet the conditions."""
    hits = []
    for c in range(-20, 21):
        if c == 0:
            continue
        q = h + c  # g meets y = q at x = h

        def f(x, a):
            return Fraction(a, x + c) + q if x != -c else None

        for a in range(-80, 81):
            if a and f(0, a) == c and f(x_f, a) == x_f + c:
                hits.append((a, c, q))
    return hits


def test_every_answer_matches_an_independent_search():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        assert _search(*_read(p)) == [(p["a"], p["p"], p["q"])], seed


def test_the_translation_lands_on_an_axis_that_cuts_f_twice():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        a, c, q = p["a"], p["p"], p["q"]
        moved = c + q  # g shifted q vertically: y = x + c + q
        # f is symmetric about y = x + moved: (x, y) ↦ (y − moved, x + moved)
        for x in (Fraction(1, 3) - c, Fraction(7, 2) - c):
            y = Fraction(a) / (x + c) + q
            img_x, img_y = y - moved, x + moved
            assert Fraction(a) / (img_x + c) + q == img_y, seed
        # and cuts f twice: (x + c)² = a has two real roots
        assert a > 0, seed


def test_the_card_says_the_shift_it_means():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(_ID, seed=seed).params
        last = template_hyperbola_from_line_meetings(p).subparts[2].memo_steps[-1]
        word = "down" if p["q"] < 0 else "up"
        assert f"{abs(p['q'])} unit" in last and word in last, seed


class _Picker(random.Random):
    """Feeds the source's numbers: x_f = 3, h = 1."""

    def choice(self, seq):
        return 1

    def randint(self, a, b):
        return 3 if (a, b) == (2, 8) else 1


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q6 (numbers only): h = 1, x_f = 3; f(x) = 2/(x − 2) − 1;
    # 1 unit down
    p = _gen(_Picker())
    assert (p["a"], p["p"], p["q"]) == (2, -2, -1)
    assert _search(1, 3) == [(2, -2, -1)]


def test_both_sides_of_the_y_axis_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["x_f"] > 0 for p in ps} == {True, False}
    assert {p["q"] > 0 for p in ps} == {True, False}


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        r = _rate(inst, "-p", p["a"], p["q"])
        assert r.marks_awarded == r.marks_possible == 3, seed


def test_p_for_minus_p_loses_the_intercept_mark():
    inst = _eng().instantiate(_ID, seed=0)
    r = _rate(inst, sympy.Symbol("p"), inst.params["a"], inst.params["q"])
    assert r.marks_awarded == 2


def test_the_figure_prints_no_numbers():
    eng = _eng()
    for seed in range(20):
        svg = template_hyperbola_from_line_meetings(
            eng.instantiate(_ID, seed=seed).params
        ).graph_svg
        texts = re.findall(r"<text[^>]*>([^<]*)</text>", svg)
        assert not any(re.search(r"\d", t) for t in texts), (seed, texts)
        assert {"f", "g"} <= set(texts), (seed, texts)


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert hyperbola_from_line_meetings_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"h": 2, "x_f": 4}, "already the axis"),
        ({"h": 5, "x_f": 3}, "does not cut f twice"),
        ({"h": 0, "x_f": 3}, "not one"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_figure(changes, why):
    inst = _eng().instantiate(_ID, seed=0)
    reasons = hyperbola_from_line_meetings_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_a_wrong_stored_answer():
    inst = _eng().instantiate(_ID, seed=0)
    reasons = hyperbola_from_line_meetings_in_scope(_with(inst, a=99))
    assert any("stored a" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_hyperbola_from_line_meetings
