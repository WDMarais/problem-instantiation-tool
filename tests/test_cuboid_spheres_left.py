"""
``cuboid_spheres_left`` (Cambridge 0580 2025 Specimen P4 6). Numbers only.

The generator's answers are never trusted: the volume, the base, the count and
the radius are read off the card; the height recomputed by trying each whole
height, and a sphere's volume by integrating its circular slices (not the memo's
⁴⁄₃πr³). The memo's rounded answer is checked against it, every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

import pytest
import sympy

from content.problems.cuboid_spheres_left import answers, cuboid_spheres_left
from content.scope.cuboid_spheres_left import cuboid_spheres_left_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.templates.trigonometry import template_cuboid_spheres_left

_SEEDS = range(300)
_STEM = re.compile(r"volume of (\d+) cm³")
_BASE = re.compile(r"measures (\d+) cm by (\d+) cm")
_SPHERES = re.compile(r"into (\d+) spheres, each of radius ([\d.]+) cm")
_LAST = re.compile(r"= ([\d.]+)\\ \\text\{cm\}\^3$")
_Z, _R = sympy.symbols("z r", positive=True)
# a sphere of radius r as the sum of its circular slices, integrated once
_SPHERE = sympy.integrate(sympy.pi * (_R**2 - _Z**2), (_Z, -_R, _R))


def _eng():
    return Engine(
        registry=InMemoryRegistry({cuboid_spheres_left.id: cuboid_spheres_left})
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(cuboid_spheres_left.id, seed=seed)
    return inst, template_cuboid_spheres_left(inst.params, conv=conv)


def _printed(card):
    prompts = {sp.part: sp.instruction for sp in card.subparts}
    volume = int(_STEM.search(card.instruction)[1])
    length, width = (int(v) for v in _BASE.search(prompts["height"]).groups())
    count, radius = _SPHERES.search(prompts["left"]).groups()
    return volume, length, width, int(count), sympy.Rational(radius)


def _solve(volume, length, width, count, radius):
    height = next(h for h in range(1, 1000) if length * width * h == volume)
    sphere = _SPHERE.subs(_R, radius)
    return height, volume - count * sphere


def _sf3(x):
    v = Decimal(str(sympy.N(x, 40)))
    return v.quantize(Decimal(1).scaleb(v.adjusted() - 2), rounding=ROUND_HALF_UP)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        height, left = _solve(*_printed(card))
        assert inst.params["height"] == height, seed
        assert sympy.simplify(inst.params["left"] - left) == 0, seed
        assert left > 0, seed


def test_the_memo_ends_with_the_rounded_volume():
    for seed in _SEEDS:
        _, card = _card(seed)
        _, left = _solve(*_printed(card))
        memo = {sp.part: sp.memo_steps for sp in card.subparts}["left"]
        got = _LAST.search(memo[-1])
        assert got, (seed, memo[-1])
        assert Decimal(got[1]) == _sf3(left), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q6: 600 cm³ on a 10 by 12 base → 5;
    # 1120 spheres of radius 0.45 → 172 (172.4 to 172.5)
    height, left = _solve(600, 10, 12, 1120, sympy.Rational(45, 100))
    assert height == 5
    assert 172.4 <= float(left) <= 172.5
    assert _sf3(left) == Decimal("172")


def _source():
    drawn = {
        "volume": 600,
        "length": 10,
        "width": 12,
        "count": 1120,
        "radius": sympy.Rational(45, 100),
    }
    params = drawn | answers(**drawn)
    return build_verifier_chain(cuboid_spheres_left.verifier_spec, params)


def _marks(verifier, *typed):
    steps = [SubmittedStep(a) for a in typed]
    return verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("5", "172"), 4),
        (("5", "172.5"), 4),
        (("5", "600 - 136.08*pi"), 4),
        (("5", "428"), 2),
        (("6", "172"), 2),
        (("0", "0"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _marks(_source(), *typed) == marks


def test_every_draw_grades_its_answers_to_full_marks():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cuboid_spheres_left.id, seed=seed)
        card = template_cuboid_spheres_left(inst.params, conv=CAMBRIDGE)
        height, left = _solve(*_printed(card))
        typed = (str(height), str(_sf3(left)))
        assert _marks(inst.verifier, *typed) == 4, (seed, typed)


def test_the_memo_ticks_add_up_to_each_parts_marks():
    _, card = _card(1)
    for sp in card.subparts:
        lines = [line for line in sp.memo_steps if isinstance(line, MemoLine)]
        engine = sum(line.engine for line in lines)
        hand = sum(line.hand for line in lines)
        assert (engine, hand) == (sp.marks, 0), sp.part


def test_the_conventions_decide_the_decimal_mark():
    _, cam = _card(1, CAMBRIDGE)
    _, nsc = _card(1, NSC)
    cam_left, nsc_left = cam.subparts[1], nsc.subparts[1]
    assert "{,}" not in "".join(cam_left.memo_steps)
    assert "{,}" in "".join(nsc_left.memo_steps)
    assert "0." in cam_left.instruction
    assert "0," in nsc_left.instruction


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cuboid_spheres_left.id, seed=seed)
        assert cuboid_spheres_left_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"length": 3}, "outside 4 to 15"),
        ({"volume": 601, "length": 10, "width": 12}, "not a whole number from 2"),
        ({"radius": sympy.Rational(455, 1000)}, "not to 2 decimal places"),
        ({"radius": sympy.Rational(1, 10)}, "outside 0.20 to 0.99"),
        ({"count": 15}, "not a multiple of ten"),
        (
            {
                "volume": 600,
                "length": 10,
                "width": 12,
                "count": 1580,
                "radius": sympy.Rational(45, 100),
            },
            "none left",
        ),
        ({"count": 12.0}, "not a whole number"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(cuboid_spheres_left.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in cuboid_spheres_left_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[cuboid_spheres_left.id].template is template_cuboid_spheres_left
