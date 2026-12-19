"""
Show a ratio past 90° as a root of a double-angle cosine — ``trig_half_angle_show``
(2026 May/June P2 5.3).

The generator's answers are never trusted: the printed statement is evaluated
numerically on both sides, and the memo's sign and co-ratio are recomputed from
the printed angle. It is wholly hand-marked, so there is no verifier round-trip;
the F1 predicate is exercised both ways.
"""

import math
import types

import pytest

from content.problems.trig_half_angle_show import trig_half_angle_show
from content.scope.trig_half_angle_show import trig_half_angle_show_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(200)
_TRIG = {"sin": math.sin, "cos": math.cos}


def _eng():
    return Engine(
        registry=InMemoryRegistry({trig_half_angle_show.id: trig_half_angle_show})
    )


def _sides(p) -> tuple[float, float]:
    """Both sides of the printed statement, evaluated."""
    lhs = _TRIG[p["fn"]](math.radians(p["phi"]))
    c = math.cos(math.radians(p["two_theta"]))
    root = math.sqrt((1 + c) / 2 if p["co"] == "cos" else (1 - c) / 2)
    return lhs, p["sign"] * root


def test_every_printed_statement_is_true():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(trig_half_angle_show.id, seed=seed).params
        lhs, rhs = _sides(p)
        assert math.isclose(lhs, rhs, abs_tol=1e-12), seed
        assert p["two_theta"] == 2 * p["theta"], seed


def test_the_memo_reduces_to_the_reference_angle_and_its_co_ratio():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(trig_half_angle_show.id, seed=seed).params
        phi = p["phi"]
        psi = min(phi % 180, 180 - phi % 180)
        assert p["psi"] == psi and p["theta"] == 90 - psi, seed
        s = "-" if _TRIG[p["fn"]](math.radians(phi)) < 0 else ""
        co = "cos" if p["fn"] == "sin" else "sin"
        first = p["steps"][0]
        assert first.endswith(rf"={s}\{co} {90 - psi}^\circ"), seed


def test_the_source_numbers_reproduce_its_statement():
    # 2026 May/June P2 Q5.3: sin 260° = −√((cos 20° + 1)/2) (numbers only)
    p = {"fn": "sin", "phi": 260, "two_theta": 20, "co": "cos", "sign": -1}
    lhs, rhs = _sides(p)
    assert math.isclose(lhs, rhs, abs_tol=1e-12)


def test_every_function_and_quadrant_is_drawn():
    eng = _eng()
    seen = {
        (p["fn"], p["quadrant"])
        for p in (
            eng.instantiate(trig_half_angle_show.id, seed=s).params for s in _SEEDS
        )
    }
    assert seen == {(f, q) for f in ("sin", "cos") for q in (2, 3, 4)}


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(trig_half_angle_show.id, seed=seed)
        assert trig_half_angle_show_in_scope(inst) == [], seed


def _source(**changes):
    """The source's 5.3, as the predicate reads it."""
    p = {"fn": "sin", "co": "cos", "phi": 260, "theta": 10, "sign": -1}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert trig_half_angle_show_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"sign": 1}, "right side"),
        ({"phi": 80, "sign": 1}, "no reduction"),
        ({"theta": 100}, "not acute"),
    ],
    ids=["wrong-sign", "first-quadrant", "obtuse-theta"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    assert any(match in r for r in trig_half_angle_show_in_scope(_source(**change)))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_trig_half_angle_show

    assert PROBLEMS[trig_half_angle_show.id].template is template_trig_half_angle_show
