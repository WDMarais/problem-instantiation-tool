"""
``quadrilateral_two_triangles`` (Cambridge 0580 2025 Specimen P4 13). Numbers
only.

The generator's answers are never trusted: AB, BC, AD and angle DAC are read off
the card's stem, and the answers recomputed in floats by coordinates (D placed by
rotating AC, BD by the distance formula, the distance from D to AC by a cross
product), not by the memo's tan, cosine rule and sine. The memo's rounded answers
are checked against those, every mark is round-tripped through the verifier, and
the F1 predicate is exercised both ways.
"""

import math
import re
from decimal import ROUND_HALF_UP, Decimal

import pytest

from content.problems.quadrilateral_two_triangles import (
    answers,
    quadrilateral_two_triangles,
)
from content.scope.quadrilateral_two_triangles import (
    quadrilateral_two_triangles_in_scope,
)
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
from worksheets.templates.trigonometry import (
    quadrilateral_two_triangles_svg,
    template_quadrilateral_two_triangles,
)

_SEEDS = range(200)
_STEM = re.compile(
    r"\$AB = (\d+)\$ cm, \$BC = (\d+)\$ cm, \$AD = (\d+)\$ cm and angle "
    r"\$DAC = (\d+)\^\\circ\$"
)
_LAST = re.compile(r"= ([\d.{},]+)(?:\^\\circ|\\ \\text\{cm\})$")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {quadrilateral_two_triangles.id: quadrilateral_two_triangles}
        )
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(quadrilateral_two_triangles.id, seed=seed)
    return inst, template_quadrilateral_two_triangles(inst.params, conv=conv)


def _solve(ab, bc, ad, dac):
    """BAC (degrees), BAD, BD², BD and the distance from D to AC, by
    coordinates: B at the origin, A on the negative x-axis, C up the y-axis."""
    a, c = (-ab, 0.0), (0.0, bc)
    ac = (c[0] - a[0], c[1] - a[1])
    n = math.hypot(*ac)
    t = math.radians(dac)  # D: AC turned by DAC, away from B, and cut to AD
    u = (
        ac[0] * math.cos(t) - ac[1] * math.sin(t),
        ac[0] * math.sin(t) + ac[1] * math.cos(t),
    )
    d = (a[0] + ad * u[0] / n, a[1] + ad * u[1] / n)
    bac = math.degrees(math.acos(ab / n))
    bd2 = d[0] ** 2 + d[1] ** 2
    dist = abs(ac[0] * (d[1] - a[1]) - ac[1] * (d[0] - a[0])) / n
    return bac, bac + dac, bd2, math.sqrt(bd2), dist


def _round(x, key, n):
    v = Decimal(repr(x))
    place = -n if key == "dp" else v.adjusted() - n + 1
    return v.quantize(Decimal(1).scaleb(place), rounding=ROUND_HALF_UP)


def _printed(card):
    return tuple(int(g) for g in _STEM.search(card.instruction).groups())


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        p = inst.params
        mine = _solve(*_printed(card))
        theirs = (p["bac"], p["bad"], p["bd2"], p["bd"], p["distance"])
        for m, t in zip(mine, theirs):
            assert math.isclose(m, float(t), rel_tol=1e-9), seed
        assert math.isclose(float(p["tan_bac"]), p["bc"] / p["ab"]), seed


def test_the_memo_ends_each_part_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        bac, _, _, bd, dist = _solve(*_printed(card))
        want = {
            "angle": _round(bac, "dp", 1),
            "diagonal": _round(bd, "sf", 3),
            "distance": _round(dist, "sf", 3),
        }
        for sp in card.subparts:
            got = _LAST.search(sp.memo_steps[-1])
            assert got, (seed, sp.memo_steps[-1])
            assert Decimal(got[1]) == want[sp.part], seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q13: 12, 14, 15, 62 → 49.4 (49.39 to
    # 49.40), BD² 500.3 to 500.4, 22.4 (22.36 to 22.37), 13.2 (13.24...)
    bac, _, bd2, bd, dist = _solve(12, 14, 15, 62)
    assert 49.39 <= bac <= 49.40
    assert 500.3 <= bd2 <= 500.4
    assert 22.36 <= bd <= 22.37
    assert 13.24 <= dist < 13.25
    assert _round(bac, "dp", 1) == Decimal("49.4")
    assert _round(bd, "sf", 3) == Decimal("22.4")
    assert _round(dist, "sf", 3) == Decimal("13.2")


def _source():
    """The verifier for the source's numbers: 12, 14, 15 and 62°."""
    params = {"ab": 12, "bc": 14, "ad": 15, "dac": 62} | answers(12, 14, 15, 62)
    return build_verifier_chain(quadrilateral_two_triangles.verifier_spec, params)


def _marks(verifier, *answers):
    steps = [SubmittedStep(a) for a in answers]
    r = verifier.rate(SolutionAttempt(steps=steps))
    return r.marks_awarded


@pytest.mark.parametrize(
    ("answers", "marks"),
    [
        # every step, as the mark scheme writes it: 2 + 4 + 3
        (("14/12", "49.4", "111.4", "500.3", "22.4", "13.2"), 9),
        # the more accurate values in the mark scheme's ranges
        (("7/6", "49.39", "111.40", "500.35", "22.37", "13.24"), 9),
        # a correct final answer earns its part's earlier marks
        (("0", "49.4", "0", "0", "22.4", "13.2"), 9),
        # rounded too early, or to the wrong accuracy: the A marks go
        (("7/6", "49.35", "111.4", "500.3", "22.38", "13.3"), 1 + 1 + 2),
        (("7/6", "49", "111", "500", "22", "13"), 1 + 2),
        (("0", "0", "0", "0", "0", "0"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(answers, marks):
    assert _marks(_source(), *answers) == marks


def test_every_step_grades_its_own_rounded_answer_on_every_draw():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(quadrilateral_two_triangles.id, seed=seed)
        bac, bad, bd2, bd, dist = _solve(
            *(inst.params[k] for k in ("ab", "bc", "ad", "dac"))
        )
        typed = [
            f"{inst.params['bc']}/{inst.params['ab']}",
            str(_round(bac, "dp", 1)),
            str(_round(bad, "dp", 1)),
            str(_round(bd2, "sf", 3)),
            str(_round(bd, "sf", 3)),
            str(_round(dist, "sf", 3)),
        ]
        assert _marks(inst.verifier, *typed) == 9, (seed, typed)


def test_the_memo_ticks_add_up_to_each_parts_marks():
    _, card = _card(1)
    for sp in card.subparts:
        engine = sum(
            line.engine for line in sp.memo_steps if isinstance(line, MemoLine)
        )
        hand = sum(line.hand for line in sp.memo_steps if isinstance(line, MemoLine))
        assert (engine, hand) == (sp.marks, 0), sp.part


def test_the_conventions_decide_the_decimal_mark():
    _, cam = _card(1, CAMBRIDGE)
    _, nsc = _card(1, NSC)
    assert "{,}" not in "".join(cam.subparts[0].memo_steps)
    assert "{,}" in "".join(nsc.subparts[0].memo_steps)


def test_the_figure_labels_the_given_sides_and_angle_but_not_bd():
    inst, card = _card(1)
    p = inst.params
    svg = quadrilateral_two_triangles_svg(p)
    for text in (f"{p['ab']} cm", f"{p['bc']} cm", f"{p['ad']} cm", f"{p['dac']}°"):
        assert f">{text}</text>" in svg, text
    assert svg.count("<line") == 5  # AB, BC, CD, DA and the diagonal AC


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(quadrilateral_two_triangles.id, seed=seed)
        assert quadrilateral_two_triangles_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"ab": 4}, "AB = 4 cm outside 5 to 20"),
        ({"ad": 21}, "AD = 21 cm outside 5 to 20"),
        ({"dac": 85}, "outside 20° to 80°"),
        ({"dac": 170}, "reflex corner"),
        ({"bc": 7.5}, "not whole centimetres"),
        ({"dac": 62.5}, "not a whole number of degrees"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(quadrilateral_two_triangles.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in quadrilateral_two_triangles_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[quadrilateral_two_triangles.id].template
        is template_quadrilateral_two_triangles
    )
