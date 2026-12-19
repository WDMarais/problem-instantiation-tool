"""
Circle geometry — ``chord_through_small_circle`` (2023 November P2 8.3), numbers
only.

The generator's answers are never trusted: the length is solved from the numbers
the card prints (AB, and OM or OB) by halving AB and Pythagoras, and the figure is
checked from the drawn points: M is on both the chord and the smaller circle, with
OM ⊥ AB, and the drawn OM : OB is the printed ratio. Every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways.
"""

import math
import re
import types
from fractions import Fraction

import pytest

from content.problems.chord_through_small_circle import (
    _PAIRS,
    chord_through_small_circle,
)
from content.scope.chord_through_small_circle import chord_through_small_circle_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(300)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {chord_through_small_circle.id: chord_through_small_circle}
        )
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import (
        template_chord_through_small_circle,
    )

    return template_chord_through_small_circle(params)


def _printed(p):
    """(AB², the given segment, its length, the asked segment) off the card."""
    length = _card(p).subparts[1].instruction
    m = re.fullmatch(
        r"Given that \$(\w\w) = (?:\\sqrt\{(\d+)\}|(\d+))\$ units and "
        r"\$(\w\w) = (\d+)\$ units, calculate, with reasons, the length of "
        r"\$(\w\w)\$\.",
        length,
    )
    assert m, length
    ab_sq = int(m[2]) if m[2] else int(m[3]) ** 2
    return ab_sq, m[4], int(m[5]), m[6]


def _solve(p):
    """OM̂B = 90° (∠ in semi-circle); MB = ½AB (line from centre ⊥ chord); then
    OB² = OM² + MB²."""
    ab_sq, given, value, asked = _printed(p)
    mb_sq = Fraction(ab_sq, 4)
    o = p["labels"]["O"]
    if asked == o + p["labels"]["B"]:  # OB from OM
        sq = value * value + mb_sq
    else:  # OM from OB
        sq = value * value - mb_sq
    root = math.isqrt(int(sq))
    assert sq.denominator == 1 and root * root == sq, (p, sq)
    return 90, root


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(chord_through_small_circle.id, seed=seed).params
        assert _solve(p) == (p["answer_right"], p["answer_length"]), seed


def test_the_figure_is_what_the_card_states():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(chord_through_small_circle.id, seed=seed).params
        pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
        o, a, b, m = pt["O"], pt["A"], pt["B"], pt["M"]
        r = math.dist(o, b)
        assert math.isclose(math.dist(o, a), r), seed
        assert math.isclose(math.dist(m, ((o[0] + b[0]) / 2, (o[1] + b[1]) / 2)), r / 2)
        assert math.isclose(math.dist(a, m) + math.dist(m, b), math.dist(a, b))
        assert math.isclose(math.dist(a, m), math.dist(m, b)), seed  # bisected
        ab_sq, given, value, asked = _printed(p)
        if given == "O" + p["labels"]["M"]:
            om, ob = value, _solve(p)[1]
        else:
            om, ob = _solve(p)[1], value
        assert math.isclose(math.dist(o, m) / r, om / ob), seed
        assert math.isclose((math.dist(a, b) / r) ** 2, ab_sq / ob**2), seed


def _balanced(tex: str) -> bool:
    depth = 0
    for ch in tex:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth < 0:
            return False
    return depth == 0


def test_the_memo_works_from_the_printed_numbers():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(chord_through_small_circle.id, seed=seed).params
        card = _card(p)
        right, length = card.subparts
        assert "semi-circle" in right.memo_steps[0], seed
        assert any("bisects chord" in s for s in length.memo_steps), seed
        assert any("Pythagoras" in s for s in length.memo_steps), seed
        _, _, _, asked = _printed(p)
        assert length.memo_steps[-1] == (rf"{asked} = {_solve(p)[1]}\text{{ units}}"), (
            seed
        )
        for tex in [card.instruction, right.instruction, length.instruction]:
            assert _balanced(tex), (seed, tex)
        for tex in right.memo_steps + length.memo_steps:
            assert _balanced(tex), (seed, tex)
        assert "<svg" in card.graph_svg


def _source_params():
    # 2023 November P2 Q8.3: AB = √300, OM = 5, so MB = 5√3 and OB = 10 (numbers
    # only). OM : OB = 1 : 2, so the drawn φ is 60°.
    phi = math.radians(60)
    return {
        "mode": "OB",
        "R": 10,
        "a": 5,
        "ab_sq": 300,
        "labels": {"O": "O", "A": "A", "B": "B", "M": "M"},
        "pts": {
            "O": (0.0, 0.0),
            "B": (1.0, 0.0),
            "M": (0.5 * math.cos(phi), 0.5 * math.sin(phi)),
            "A": (math.cos(2 * phi), math.sin(2 * phi)),
            "C": (0.5, 0.0),
        },
        "pose": {"rotate_deg": 0.0, "scale": 1.0, "reflect": False},
        "answer_right": 90,
        "reason_right": "angle_in_semicircle",
        "answer_length": 10,
        "variant": "ctsc-OB",
    }


def test_the_source_numbers_reproduce_its_answers():
    p = _source_params()
    right, length = _card(p).subparts
    assert r"O\hat{M}B" in right.instruction
    assert r"AB = \sqrt{300}" in length.instruction and "OM = 5" in length.instruction
    assert _solve(p) == (90, 10)
    assert length.memo_steps[0] == r"AB = \sqrt{300} = 10\sqrt{3}"
    assert r"= 5\sqrt{3}" in length.memo_steps[1]
    assert length.memo_steps[3] == r"OB^2 = 5^2 + (5\sqrt{3})^2 = 25 + 75 = 100"


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(chord_through_small_circle.id, seed=s).params for s in _SEEDS]
    assert {p["mode"] for p in ps} == {"OB", "OM"}
    assert len({(p["R"], p["a"]) for p in ps}) > 80
    # AB is whole for a Pythagorean triple, at its natural rate, and a surd otherwise
    whole = [math.isqrt(p["ab_sq"]) ** 2 == p["ab_sq"] for p in ps]
    assert any(whole) and not all(whole)
    assert len({p["labels"]["B"] for p in ps}) > 3
    assert len(_PAIRS) == 125


def test_the_surd_is_written_in_simplest_form():
    from worksheets.templates.euclidean_geometry import _surd_tex

    assert _surd_tex(300) == r"10\sqrt{3}"
    assert _surd_tex(75) == r"5\sqrt{3}"
    assert _surd_tex(7) == r"\sqrt{7}"
    assert _surd_tex(64) == "8"
    assert _surd_tex(1) == "1"


# ── grading ──────────────────────────────────────────────────────────────────────


def test_both_parts_are_engine_graded():
    inst = _eng().instantiate(chord_through_small_circle.id, seed=7)
    want = int(inst.params["answer_length"])
    steps = [
        SubmittedStep({"value": "90°", "reason": "∠ in semi-circle"}),
        SubmittedStep(str(want)),
    ]
    right = inst.verifier.rate(SolutionAttempt(steps=steps))
    assert (right.marks_awarded, right.marks_possible) == (3, 3)
    wrong = inst.verifier.rate(
        SolutionAttempt(
            steps=[
                SubmittedStep({"value": "90", "reason": "∠s in the same segment"}),
                SubmittedStep(str(want + 1)),
            ]
        )
    )
    assert wrong.marks_awarded == 1


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(chord_through_small_circle.id, seed=seed)
        assert chord_through_small_circle_in_scope(inst) == [], seed


def _source(**changes):
    p = _source_params()
    pts = changes.pop("pts", {})
    p["pts"] = {**p["pts"], **pts}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert chord_through_small_circle_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"answer_length": 9}, "not the solved"),
        ({"ab_sq": 301}, "not one positive whole value"),
        ({"R": 11}, "does not fit"),
        ({"a": 1.5}, "not positive wholes"),
        ({"mode": "AB"}, "not a named one"),
        ({"labels": {"O": "O", "A": "A", "B": "A", "M": "M"}}, "point letters"),
        ({"reason_right": "same_segment"}, "semi-circle"),
        ({"pts": {"A": (0.9, 0.9)}}, "larger circle"),
        ({"pts": {"M": (0.3, 0.3)}}, "smaller circle"),
        ({"pts": {"M": (0.5, 0.5)}}, "not on the chord"),
        ({"R": 20, "a": 2, "ab_sq": 1584, "answer_length": 20}, "label room"),
    ],
    ids=[
        "wrong-answer",
        "not-whole",
        "not-drawn",
        "not-whole-given",
        "bad-mode",
        "repeated-letter",
        "wrong-reason",
        "a-off-circle",
        "m-off-small-circle",
        "m-off-chord",
        "crowded",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = chord_through_small_circle_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_chord_through_small_circle,
    )

    assert (
        PROBLEMS[chord_through_small_circle.id].template
        is template_chord_through_small_circle
    )
