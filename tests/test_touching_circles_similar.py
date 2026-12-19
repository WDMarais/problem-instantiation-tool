"""
Two circles touching at a point, a similarity, a length and two riders —
``touching_circles_similar`` (2026 May/June P2 11).

The generator's answers are never trusted: the length is recomputed from what the
card prints (the ratio and the given length), and again off the figure, rebuilt from
B's and C's positions by intersecting the chords with the smaller circle and the
tangents with each other. The three proofs are checked as facts of that figure: the
similar triangles' angles are equal, and both riders' identities hold. The one
engine mark is round-tripped through the verifier, and the F1 predicate is exercised
both ways.
"""

import math
import re
import types

import pytest
import sympy

from content.problems.touching_circles_similar import RATIOS, touching_circles_similar
from content.scope.touching_circles_similar import touching_circles_similar_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {touching_circles_similar.id: touching_circles_similar}
        )
    )


def _meet(p1, d1, p2, d2):
    det = d1[0] * d2[1] - d1[1] * d2[0]
    t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / det
    return (p1[0] + t * d1[0], p1[1] + t * d1[1])


def _figure(p):
    """Every point, rebuilt from B's and C's positions and the smaller radius."""
    pt = {"A": (0.0, -1.0)}
    for role, deg in (("B", p["tb"]), ("C", p["tc"])):
        pt[role] = (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    centre = (0.0, -1.0 + p["m"] / p["n"])
    for far, cut in (("B", "D"), ("C", "E")):
        (ax, ay), (fx, fy) = pt["A"], pt[far]
        ux, uy = fx - ax, fy - ay
        s = -2 * (ux * (ax - centre[0]) + uy * (ay - centre[1])) / (ux * ux + uy * uy)
        pt[cut] = (ax + s * ux, ay + s * uy)
    (cx, cy), (dx, dy), (ex, ey) = pt["C"], pt["D"], pt["E"]
    pt["G"] = _meet(pt["A"], (1.0, 0.0), pt["C"], (-cy, cx))
    gx, gy = pt["G"]
    pt["H"] = _meet(pt["D"], (ex - dx, ey - dy), pt["C"], (gx - cx, gy - cy))
    return pt


def _angle(pt, v, x, y):
    (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
    u = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
    return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))


def _printed_length(card):
    """The asked length, from the ratio and the length the card prints."""
    m = re.search(
        r"= (\d+) : (\d+)\$ and \$(\w)(\w) = (\d+)\\text",
        card.subparts[1].instruction,
    )
    ratio_m, ratio_n, first, _, given = (
        int(g) if g.isdigit() else g for g in m.groups()
    )
    a = card.subparts[0].instruction.split("triangle ")[1][0]
    if first == a:  # AE printed: EC = AE · (n − m) / m
        return sympy.Rational(given * (ratio_n - ratio_m), ratio_m)
    return sympy.Rational(given * ratio_m, ratio_n - ratio_m)


def test_the_length_is_the_printed_ratio_s():
    from worksheets.templates.euclidean_geometry import (
        template_touching_circles_similar,
    )

    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_similar.id, seed=seed).params
        card = template_touching_circles_similar(p)
        assert _printed_length(card) == p["answer_length"], seed


def test_the_length_memo_s_ratios_are_in_lowest_terms():
    # with 1 : 2 the memo once read "1/1 = MR/2"; with 2 : 3, "2/1"
    from worksheets.templates.euclidean_geometry import (
        template_touching_circles_similar,
    )

    eng = _eng()
    seen = set()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_similar.id, seed=seed).params
        memo = " ".join(template_touching_circles_similar(p).subparts[1].memo_steps)
        for top, bottom in re.findall(r"\\frac\{(\d+)\}\{(\d+)\}", memo):
            assert bottom != "1" and math.gcd(int(top), int(bottom)) == 1, (seed, memo)
        seen.add((p["m"], p["n"]))
    assert {(1, 2), (2, 3)} <= seen


def test_the_length_is_the_drawn_one():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_similar.id, seed=seed).params
        pt = _figure(p)
        ae, ec = math.dist(pt["A"], pt["E"]), math.dist(pt["E"], pt["C"])
        drawn = p["ae"] * ec / ae if p["given"] == "ae" else p["ec"] * ae / ec
        assert math.isclose(float(p["answer_length"]), drawn), seed


def test_the_proofs_hold_on_the_figure():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_similar.id, seed=seed).params
        pt = _figure(p)

        def d(x, y):
            return math.dist(pt[x], pt[y])

        # the first part: ADE ||| ABC
        assert math.isclose(_angle(pt, "D", "A", "E"), _angle(pt, "B", "A", "C"))
        assert math.isclose(_angle(pt, "E", "A", "D"), _angle(pt, "C", "A", "B"))
        # the third: ECH ||| CBA, so EH · CB = EC · CA
        assert math.isclose(_angle(pt, "E", "C", "H"), _angle(pt, "C", "B", "A"))
        assert math.isclose(_angle(pt, "C", "A", "H"), _angle(pt, "B", "A", "C"))
        assert math.isclose(d("E", "H") * d("C", "B"), d("E", "C") * d("C", "A"))
        # the fourth: EC² = m · EH · CB · DB / (n · AD)
        rhs = p["m"] * d("E", "H") * d("C", "B") * d("D", "B") / (p["n"] * d("A", "D"))
        assert math.isclose(d("E", "C") ** 2, rhs), seed


def test_the_source_s_answer():
    # 2026 May/June P2 Q11.2: AD : AB = 1 : 3, AE = 4 → EC = 8 (numbers only)
    eng = _eng()
    for seed in range(500):
        p = eng.instantiate(touching_circles_similar.id, seed=seed).params
        if (p["m"], p["n"], p["given"], p["ae"]) == (1, 3, "ae", 4):
            break
    else:
        pytest.fail("the source's draw is never made")
    assert p["answer_length"] == 8


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(touching_circles_similar.id, seed=s).params for s in _SEEDS]
    assert {(p["m"], p["n"]) for p in ps} == set(RATIOS)
    assert {p["given"] for p in ps} == {"ae", "ec"}
    assert {p["ratio_form"] for p in ps} == {"quotient", "product"}
    assert len({p["labels"]["A"] for p in ps}) > 3
    assert len({p["answer_length"] for p in ps}) > 8
    assert len({(p["tb"], p["tc"]) for p in ps}) > 100


def test_the_card_renders_every_form():
    from worksheets.templates.euclidean_geometry import (
        template_touching_circles_similar,
    )

    eng = _eng()
    seen = set()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_similar.id, seed=seed).params
        card = template_touching_circles_similar(p)
        assert [s.marks for s in card.subparts] == [4, 4, 4, 5]
        assert [s.auto_marks for s in card.subparts] == [0, 1, 0, 0]
        assert f"{p['m']} : {p['n']}" in card.subparts[1].instruction
        assert f"{p['n']}" in card.subparts[3].instruction
        seen.add((p["ratio_form"], p["given"], p["m"] == 1))
    assert len(seen) == 8


# ── grading ──────────────────────────────────────────────────────────────────────


def _rate(inst, steps):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(s) for s in steps]))


def test_the_length_scores():
    inst = _eng().instantiate(touching_circles_similar.id, seed=3)
    r = _rate(inst, [str(inst.params["answer_length"])])
    assert (r.marks_awarded, r.marks_possible) == (1, 1) and r.is_correct


def test_the_given_length_for_the_asked_one_scores_nothing():
    for seed in _SEEDS:
        inst = _eng().instantiate(touching_circles_similar.id, seed=seed)
        p = inst.params
        if p["ae"] != p["ec"]:
            break
    printed = p["ae"] if p["given"] == "ae" else p["ec"]
    assert _rate(inst, [str(printed)]).marks_awarded == 0


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(touching_circles_similar.id, seed=seed)
        assert touching_circles_similar_in_scope(inst) == [], seed


def _source(**changes):
    # the source's ratio and length (numbers only), drawn at B 120°, C 40°
    p = {
        "m": 1,
        "n": 3,
        "tb": 120,
        "tc": 40,
        "given": "ae",
        "ae": 4,
        "ec": 8,
        "answer_length": sympy.Integer(8),
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert touching_circles_similar_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"tc": -30}, "between C and G"),
        ({"tb": 110, "tc": 37}, "labels collide"),
        ({"tb": 100, "tc": 72}, "narrow"),
        ({"answer_length": sympy.Integer(6)}, "answer_length"),
        ({"given": "ec"}, "answer_length"),
        ({"m": 3, "n": 2}, "ratio"),
    ],
    ids=[
        "h-past-g",
        "h-on-g",
        "crowded",
        "wrong-length",
        "given-mismatch",
        "ratio-above-1",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = touching_circles_similar_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_touching_circles_similar,
    )

    assert (
        PROBLEMS[touching_circles_similar.id].template
        is template_touching_circles_similar
    )
