"""
Statistics — ``box_whisker_in_x`` (NSC P2: a box-and-whisker diagram printed in
x, the IQR given; find x, then the minimum, median or range).

The generator's answers are never trusted: x is found by trying every whole
number from 0 to 100 against Q₃ − Q₁ = IQR, and the asked value recomputed from
it. Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways.
"""

import types
from fractions import Fraction

from content.problems.box_whisker_in_x import box_whisker_in_x
from content.scope.box_whisker_in_x import box_whisker_in_x_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from render.box_whisker import BoxLabel, BoxWhiskerError, box_whisker

_SEEDS = range(200)


def _eng():
    return Engine(registry=InMemoryRegistry({box_whisker_in_x.id: box_whisker_in_x}))


def _at(coef, xv):
    c, e, d = coef
    return Fraction(c * xv + e, d)


def _solve(coeffs, maximum, iqr, target):
    xs = [
        xv for xv in range(101) if _at(coeffs["q3"], xv) - _at(coeffs["q1"], xv) == iqr
    ]
    assert len(xs) == 1, xs
    (xv,) = xs
    lo = _at(coeffs["min"], xv)
    answer = {
        "min": lo,
        "median": _at(coeffs["median"], xv),
        "range": maximum - lo,
    }[target]
    return xv, answer


def test_every_answer_matches_a_brute_force_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(box_whisker_in_x.id, seed=seed).params
        xv, answer = _solve(p["coeffs"], p["maximum"], p["iqr"], p["target"])
        assert (p["x"], p["answer"]) == (xv, answer), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q2.2: (x − 2)%, (3x − 3)/2 %, (2x + 5)%, (3x)%, 91%;
    # IQR 45% gives x = 29 and the minimum 27% (numbers only)
    coeffs = {"min": (1, -2, 1), "q1": (3, -3, 2), "median": (2, 5, 1), "q3": (3, 0, 1)}
    assert _solve(coeffs, 91, 45, "min") == (29, 27)


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(box_whisker_in_x.id, seed=s).params for s in _SEEDS]
    assert {p["target"] for p in ps} == {"min", "median", "range"}
    assert len({p["x"] for p in ps}) >= 20
    assert any(p["coeffs"]["q1"][2] == 2 or p["coeffs"]["q3"][2] == 2 for p in ps)
    assert len({tuple(p["coeffs"].values()) for p in ps}) > 190


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    inst = eng.instantiate(box_whisker_in_x.id, seed=5)
    p = inst.params

    def rate(xv, ans):
        return inst.verifier.rate(
            SolutionAttempt(steps=[SubmittedStep(xv), SubmittedStep(ans)])
        ).marks_awarded

    assert rate(p["x"], p["answer"]) == 2
    assert rate(p["x"] + 1, p["answer"]) == 1
    assert rate(p["x"], p["answer"] + 1) == 1


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(box_whisker_in_x.id, seed=seed)
        assert box_whisker_in_x_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "coeffs": {
            "min": (1, -2, 1),
            "q1": (3, -3, 2),
            "median": (2, 5, 1),
            "q3": (3, 0, 1),
        },
        "maximum": 91,
        "iqr": 45,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_diagram():
    assert box_whisker_in_x_in_scope(_source()) == []


def test_predicate_rejects_an_iqr_with_no_whole_x():
    (why,) = box_whisker_in_x_in_scope(_source(iqr=46))
    assert "one whole x" in why


def test_predicate_rejects_values_out_of_order():
    (why,) = box_whisker_in_x_in_scope(_source(maximum=80))
    assert "not in order" in why


def test_predicate_rejects_values_past_100():
    (why,) = box_whisker_in_x_in_scope(_source(maximum=120))
    assert "leave 0–100" in why


# --- renderer, template + registration ---------------------------------------


def test_the_diagram_refuses_values_out_of_order():
    labels = tuple(BoxLabel(str(i)) for i in range(5))
    try:
        box_whisker((1, 5, 4, 8, 9), labels)
    except BoxWhiskerError:
        return
    raise AssertionError("out-of-order values drew a diagram")


def test_template_draws_the_diagram_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_box_whisker_in_x

    for seed in range(20):
        p = _eng().instantiate(box_whisker_in_x.id, seed=seed).params
        card = template_box_whisker_in_x(p)
        assert card.graph_svg.startswith("<svg")
        assert f"{p['maximum']}%" in card.graph_svg
        assert card.worked_steps[-1].endswith(rf"= {p['answer']}\%")
        assert len(card.worked_steps) >= 3
    assert PROBLEMS[box_whisker_in_x.id].template is template_box_whisker_in_x


def test_each_label_has_a_leader_and_a_fraction_bar_centres_on_its_line():
    import re

    labels = (
        BoxLabel("x − 2", "2", "%"),
        BoxLabel("x + 8", "2", "%"),
        BoxLabel("(2x + 4)%"),
        BoxLabel("(3x)%"),
        BoxLabel("88%"),
    )
    svg = box_whisker((14, 17, 48, 60, 88), labels)
    leaders = re.findall(r'<line x1="([\d.]+)"[^>]*stroke-dasharray', svg)
    assert len(leaders) == 5
    bars = re.findall(r'<line x1="([\d.]+)" y1="[\d.]+" x2="([\d.]+)"[^>]*"1"/>', svg)
    for (a, b), lead in zip(bars, leaders):
        assert abs((float(a) + float(b)) / 2 - float(lead)) < 0.2
