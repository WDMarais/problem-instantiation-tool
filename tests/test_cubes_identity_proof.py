"""
``cubes_identity_proof`` (2025 Nov P2 6.1): prove tan(base° ± x)·(1 − cos²x) +
cos²x (or the 1 − sin²x twin) equals a factored sum or difference of cubes.

The generator's answers are never trusted: the identity is read back off the
printed card (the angle, the square and the right side, by pattern) and checked
in floats at points away from the asymptotes, with tan of the printed angle
taken straight, not reduced. The variable is read off the card too, and must be
one letter throughout. There is no engine-graded mark (a proof), so the
checks are on the card and the memo. The F1 predicate is exercised both ways.
Numbers only.
"""

import functools
import math
import re
import types

from content.problems.cubes_identity_proof import (
    BASES,
    LETTERS,
    cubes_identity_proof,
)
from content.scope.cubes_identity_proof import cubes_identity_proof_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.templates.trigonometry import template_cubes_identity_proof

_SEEDS = range(200)
_LHS = re.compile(
    r"\\tan\((?:(\d+)\^\\circ )?(- |\+ |-)?x\)"
    r"\(1 - \\(cos|sin)\^2 x\) \+ \\(cos|sin)\^2 x"
)
_RHS = re.compile(
    r"\\dfrac\{\(\\sin x ([+-]) \\cos x\)\(1 ([+-]) \\sin x\\cos x\)\}"
    r"\{(-?)\\(cos|sin) x\}"
)
_POINTS = (11.0, 37.0, 104.0, 163.0, 222.0, 251.0, 317.0, 349.0)
_GREEK = (r"\theta", r"\alpha", r"\beta")


def _in_x(display: str) -> str:
    """The card with its variable written as x; it must use only one letter."""
    used = [g for g in _GREEK if g in display]
    assert len(used) <= 1, display
    if used:
        assert not re.search(r"(?<![a-z\\])x", display), display
        display = display.replace(used[0], "x")
    return display


def _eng():
    return Engine(
        registry=InMemoryRegistry({cubes_identity_proof.id: cubes_identity_proof})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(cubes_identity_proof.id, seed=s).params) for s in _SEEDS
    ]


def _sides(display: str):
    """(LHS, RHS) as float functions of x in degrees, read off the printed card."""
    left, right = _in_x(display).split(" = ")
    lm, rm = _LHS.fullmatch(left), _RHS.fullmatch(right)
    assert lm and rm, display
    base = int(lm[1] or 0)
    sign = -1 if (lm[2] or "").strip() == "-" else 1
    sq_given, sq_other = lm[3], lm[4]
    assert sq_given == sq_other  # 1 − cos²x with + cos²x: the twin squares

    def fn(name, r):
        return math.cos(r) if name == "cos" else math.sin(r)

    def lhs(deg):
        r = math.radians(deg)
        t = math.tan(math.radians(base + sign * deg))
        return t * (1 - fn(sq_given, r) ** 2) + fn(sq_other, r) ** 2

    def rhs(deg):
        r = math.radians(deg)
        s, c = math.sin(r), math.cos(r)
        pair = s - c if rm[1] == "-" else s + c
        rest = 1 - s * c if rm[2] == "-" else 1 + s * c
        den = (-1 if rm[3] else 1) * fn(rm[4], r)
        return pair * rest / den

    return lhs, rhs


def test_every_printed_identity_is_true():
    for seed, p in _all_params():
        lhs, rhs = _sides(template_cubes_identity_proof(p).display_math)
        for deg in _POINTS:
            assert math.isclose(lhs(deg), rhs(deg), rel_tol=1e-9, abs_tol=1e-9), (
                seed,
                deg,
            )


def test_the_source_numbers_reproduce_its_identity():
    # 2025 Nov P2 Q6.1: tan(180° − x), 1 − cos²x and cos²x; the right side is
    # (sin x − cos x)(1 + sin x cos x) over −cos x
    card = template_cubes_identity_proof(
        {"base": 180, "sign": -1, "eps": -1, "left": "tan", "letter": "x"}
    )
    left, right = card.display_math.split(" = ")
    assert left.startswith(r"\tan(180^\circ - x)(1 - \cos^2 x)")
    assert right == (r"\dfrac{(\sin x - \cos x)(1 + \sin x\cos x)}{-\cos x}")
    lhs, rhs = _sides(card.display_math)
    assert all(math.isclose(lhs(d), rhs(d), rel_tol=1e-9) for d in _POINTS)


def test_draws_cover_every_base_both_signs_and_both_ratios():
    ps = [p for _, p in _all_params()]
    assert {p["base"] for p in ps} == set(BASES)
    assert {(p["eps"], p["left"]) for p in ps} == {
        (-1, "tan"),
        (1, "tan"),
        (-1, "cot"),
        (1, "cot"),
    }
    assert not any(p["base"] == 0 and p["sign"] > 0 for p in ps)
    assert {p["letter"] for p in ps} == set(LETTERS)


def test_the_card_is_written_in_the_drawn_letter():
    want = {"x": "x", "theta": r"\theta", "alpha": r"\alpha", "beta": r"\beta"}
    for _, p in _all_params()[:40]:
        card = template_cubes_identity_proof(p)
        assert rf"\cos {want[p['letter']]}" in card.display_math
        for line in card.worked_steps:
            _in_x(line)


def test_the_memo_walks_from_left_to_right():
    for _, p in _all_params()[:40]:
        card = template_cubes_identity_proof(p)
        steps = card.worked_steps
        assert len(steps) == 6
        assert steps[0].startswith(r"\text{LHS}") and steps[-1].endswith(r"\text{RHS}")
        assert r"\cos^3 x" in _in_x(steps[3])  # the single fraction of cubes
        assert template_cubes_identity_proof(p, detail="short").worked_steps == [
            steps[-1]
        ]


def test_the_proof_is_wholly_hand_marked():
    assert cubes_identity_proof.verifier_spec == []
    assert cubes_identity_proof.corpus_anchor.marks == 6


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = cubes_identity_proof_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _pred(letter="x", **p):
    p["letter"] = letter
    return cubes_identity_proof_in_scope(types.SimpleNamespace(params=p))


def test_predicate_rejects_a_bare_tan_x():
    reasons = _pred(base=0, sign=1, eps=1, left="tan")
    assert any("no reduction" in why for why in reasons), reasons


def test_predicate_rejects_the_wrong_square_for_the_ratio():
    # past a quarter turn the reduction leaves 1/tan x: 1 − cos²x will not clear
    reasons = _pred(base=90, sign=-1, eps=1, left="tan")
    assert any("does not suit" in why for why in reasons), reasons


def test_predicate_rejects_a_false_identity():
    # the source's angle with the sum of cubes on the right: not an identity
    reasons = _pred(base=180, sign=-1, eps=1, left="tan")
    assert any("LHS =" in why for why in reasons), reasons


def test_predicate_rejects_a_base_off_the_quarter_turns():
    reasons = _pred(base=135, sign=-1, eps=-1, left="tan")
    assert any("quarter-turn" in why for why in reasons), reasons


def test_predicate_rejects_a_letter_off_the_list():
    reasons = _pred(base=180, sign=-1, eps=-1, left="tan", letter="y")
    assert any("variable" in why for why in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[cubes_identity_proof.id].template is template_cubes_identity_proof
