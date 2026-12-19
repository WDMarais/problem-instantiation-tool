"""
Circle geometry — ``diameter_chord_proportion`` (2024 November P2 10.2), numbers
only.

The generator's answers are never trusted: the length is recomputed from what the
card prints (the ratio on OT in either form, ST, and which length is asked), and
the figure is checked from the drawn points: PW a diameter, OR ⊥ PS at its
midpoint, V on SW and OT at the printed ratio, OR = ½WS. The engine mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import math
import re
import types
from fractions import Fraction

import pytest

from content.problems.diameter_chord_proportion import diameter_chord_proportion
from content.scope.diameter_chord_proportion import diameter_chord_proportion_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {diameter_chord_proportion.id: diameter_chord_proportion}
        )
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import (
        template_diameter_chord_proportion,
    )

    return template_diameter_chord_proportion(params)


def _solve(p):
    """The asked length from the card's text: OV : VT gives RS : ST (prop theorem,
    SV ∥ RO), PR = RS, then PT = PR + RS + ST or RT = RS + ST."""
    card, lab = _card(p), p["labels"]
    v, t = lab["V"], lab["T"]
    m = re.search(rf"\$O{v} : (O{t}|{v}{t}) = 1 : (\d+)\$", card.instruction)
    vt = int(m[2]) - 1 if m[1] == f"O{t}" else int(m[2])
    st = int(re.search(rf"{lab['S']}{t} = (\d+)\$ units", card.instruction)[1])
    rs = Fraction(st, vt)
    asked = re.search(r"length of \$(\w)(\w)\$", card.subparts[1].instruction)
    assert asked[2] == t
    if asked[1] == lab["P"]:
        return 2 * rs + st
    assert asked[1] == lab["R"]
    return rs + st


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(diameter_chord_proportion.id, seed=seed).params
        assert _solve(p) == p["answer_length"], seed


def _pts(p):
    return {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}


def test_the_figure_is_what_the_card_states():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(diameter_chord_proportion.id, seed=seed).params
        pt = _pts(p)
        o, pp, w, s, r, t, v = (pt[k] for k in "OPWSRTV")
        assert math.isclose(math.dist(o, pp), 1) and math.isclose(math.dist(o, s), 1)
        assert math.isclose(math.dist(pp, w), 2) and math.isclose(math.dist(o, w), 1)
        assert math.isclose(math.dist(pp, r), math.dist(r, s)), seed  # PR = RS
        assert math.isclose(math.dist(o, r), math.dist(w, s) / 2), seed  # OR = ½WS
        # V on SW, and OV : OT = 1 : n
        assert math.isclose(
            math.dist(s, v) + math.dist(v, w), math.dist(s, w), abs_tol=1e-9
        ), seed
        assert math.isclose(math.dist(o, v) * p["n"], math.dist(o, t)), seed
        # ST : RS as printed
        assert math.isclose(math.dist(s, t) / math.dist(r, s), p["st"] / p["rs"]), seed


def test_the_memo_works_from_the_printed_numbers():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(diameter_chord_proportion.id, seed=seed).params
        card, lab = _card(p), p["labels"]
        ratio, length = card.subparts
        o_r, ws = f"O{lab['R']}", f"{lab['W']}{lab['S']}"
        assert f"{o_r} : {ws} = 1 : 2" in ratio.instruction
        assert ratio.memo_steps[-1] == f"{o_r} : {ws} = 1 : 2"
        assert "midpoint theorem" in ratio.memo_steps[2]
        assert any(f"= {p['rs']}" in s for s in length.memo_steps), seed
        assert length.memo_steps[-1].endswith(f"= {_solve(p)}\\text{{ units}}"), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 November P2 Q10.2: OV : OT = 1 : 4, ST = 15 → RS = 5, PT = 25
    # (numbers only)
    eng = _eng()
    for seed in range(20000):
        p = eng.instantiate(diameter_chord_proportion.id, seed=seed).params
        if (p["n"], p["st"], p["ask"], p["ratio_form"]) == (4, 15, "PT", "OT"):
            break
    else:
        pytest.fail("the source's givens are never drawn")
    assert _solve(p) == 25
    steps = _card(p).subparts[1].memo_steps
    assert any("= 5" in s for s in steps)


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(diameter_chord_proportion.id, seed=s).params for s in _SEEDS]
    assert {p["n"] for p in ps} == {2, 3, 4, 5, 6}
    assert {p["ask"] for p in ps} == {"PT", "RT"}
    assert {p["ratio_form"] for p in ps} == {"OT", "VT"}
    assert len({p["answer_length"] for p in ps}) > 50
    assert len({p["labels"]["P"] for p in ps}) > 3


def test_the_card_states_the_ratio_in_its_form():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(diameter_chord_proportion.id, seed=seed).params
        card, lab = _card(p), p["labels"]
        v, t, n = lab["V"], lab["T"], p["n"]
        want = (
            f"O{v} : O{t} = 1 : {n}"
            if p["ratio_form"] == "OT"
            else f"O{v} : {v}{t} = 1 : {n - 1}"
        )
        assert want in card.instruction, seed
        assert "<svg" in card.graph_svg
        assert [s.marks for s in card.subparts] == [5, 4]
        assert [s.auto_marks for s in card.subparts] == [0, 1]


# ── grading ──────────────────────────────────────────────────────────────────────


def test_the_length_is_engine_graded():
    inst = _eng().instantiate(diameter_chord_proportion.id, seed=7)
    want = int(inst.params["answer_length"])
    right = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(str(want))]))
    assert (right.marks_awarded, right.marks_possible) == (1, 1)
    wrong = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(str(want + 1))]))
    assert wrong.marks_awarded == 0


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(diameter_chord_proportion.id, seed=seed)
        assert diameter_chord_proportion_in_scope(inst) == [], seed


# The source's numbers on a 3-4-5 layout: RS = 0,6 of the radius, n = 4.
_SOURCE_PTS = {
    "O": (0.0, 0.0),
    "P": (-0.6, -0.8),
    "W": (0.6, 0.8),
    "S": (0.6, -0.8),
    "R": (0.0, -0.8),
    "T": (2.4, -0.8),
    "V": (0.6, -0.2),
}


def _source(pts=None, **changes):
    p = {
        "n": 4,
        "st": 15,
        "ask": "PT",
        "ratio_form": "OT",
        "pts": {**_SOURCE_PTS, **(pts or {})},
        "answer_length": 25,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert diameter_chord_proportion_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"n": 5}, "drawn OV : OT"),
        ({"answer_length": 20}, "not the drawn PT"),
        ({"ask": "RT"}, "not the drawn RT"),
        ({"st": 16}, "not a whole number"),
        ({"pts": {"W": (0.8, 0.6)}}, "not a diameter"),
        ({"pts": {"S": (0.7, -0.8)}}, "not on the circle"),
        ({"pts": {"R": (0.1, -0.8)}}, "not perpendicular"),
        ({"pts": {"T": (0.3, -0.8)}}, "beyond S"),
        ({"pts": {"V": (0.6, -0.25)}}, "not on OT"),
        ({"ratio_form": "OW"}, "named form"),
        ({"n": 4.5}, "whole-number given"),
    ],
    ids=[
        "ratio-not-drawn",
        "wrong-answer",
        "rt-not-drawn",
        "rs-not-whole",
        "not-diameter",
        "s-off-circle",
        "not-perpendicular",
        "t-inside",
        "v-off-ot",
        "bad-form",
        "n-not-whole",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = diameter_chord_proportion_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_the_predicate_rejects_a_crowded_or_sprawling_figure():
    h = 0.2  # RS a fifth of the radius: no room for R's and S's letters
    c = math.sqrt(1 - h * h)
    pts = {
        "O": (0.0, 0.0),
        "P": (-h, -c),
        "W": (h, c),
        "S": (h, -c),
        "R": (0.0, -c),
        "T": (4 * h, -c),
        "V": (h, -c / 4),
    }
    reasons = diameter_chord_proportion_in_scope(_source(pts=pts))
    assert any("too short" in r for r in reasons), reasons
    far = {**_SOURCE_PTS, "T": (0.6 * 6, -0.8), "V": (0.6, -0.8 / 6)}
    reasons = diameter_chord_proportion_in_scope(
        _source(pts=far, n=6, st=25, answer_length=35)
    )
    assert any("too far out" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_diameter_chord_proportion,
    )

    assert (
        PROBLEMS[diameter_chord_proportion.id].template
        is template_diameter_chord_proportion
    )
