"""
Euclidean geometry — ``touching_circles_tangent`` (2024 November P2 11), numbers
only.

Nothing is engine-graded, so the tests check that what the card asks to prove is
true of the drawn figure, rebuilt here from the radius and C's position by
intersection (G and D as second cuts, not by the generator's scaling): the five
angles equal to x, DC ∥ GF, AG·AD = AC·AF, △AGF ||| △ABC and GF² = BC·FC·AF/AD.
The memo's claims are checked against the card's text, and the F1 predicate is
exercised both ways.
"""

import math
import types

import pytest

from content.problems.touching_circles_tangent import touching_circles_tangent
from content.scope.touching_circles_tangent import touching_circles_tangent_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {touching_circles_tangent.id: touching_circles_tangent}
        )
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import (
        template_touching_circles_tangent,
    )

    return template_touching_circles_tangent(params)


def _second_cut(start, through, centre, r):
    """Where the line from ``start`` (on the circle) through ``through`` leaves
    the circle about ``centre``."""
    dx, dy = through[0] - start[0], through[1] - start[1]
    fx, fy = start[0] - centre[0], start[1] - centre[1]
    s = -2 * (fx * dx + fy * dy) / (dx * dx + dy * dy)
    assert abs((fx * fx + fy * fy) - r * r) < 1e-9  # start is on the circle
    return (start[0] + s * dx, start[1] + s * dy)


def _figure(p):
    k, phi = p["k"], p["phi"]
    o2, a = (0.0, -1.0 + k), (0.0, -1.0)
    c = (k * math.cos(math.radians(phi)), o2[1] + k * math.sin(math.radians(phi)))
    # the tangent at C, perpendicular to O2C, meets the tangent at A (y = −1) at E
    u = (o2[1] - c[1], c[0])
    e = (c[0] + (-1.0 - c[1]) / u[1] * u[0], -1.0)
    # B and F: the line EC on the unit circle; B the nearer E
    dx, dy = c[0] - e[0], c[1] - e[1]
    qa, qb = dx * dx + dy * dy, 2 * (e[0] * dx + e[1] * dy)
    qc = e[0] ** 2 + e[1] ** 2 - 1
    root = math.sqrt(qb * qb - 4 * qa * qc)
    sb, sf = (-qb - root) / (2 * qa), (-qb + root) / (2 * qa)
    b, f = (e[0] + sb * dx, e[1] + sb * dy), (e[0] + sf * dx, e[1] + sf * dy)
    g = _second_cut(a, c, (0.0, 0.0), 1.0)
    d = _second_cut(a, f, o2, k)
    return {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f, "G": g}


def _angle(pt, v, x, y):
    (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
    t = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
    return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))


# ── the claims hold on the drawn figure ──────────────────────────────────────────


def test_the_five_angles_are_equal_on_the_figure():
    eng = _eng()
    for seed in _SEEDS:
        pt = _figure(eng.instantiate(touching_circles_tangent.id, seed=seed).params)
        five = [
            _angle(pt, "A", "E", "G"),
            _angle(pt, "D", "A", "C"),
            _angle(pt, "C", "B", "A"),
            _angle(pt, "C", "F", "G"),
            _angle(pt, "F", "A", "G"),
        ]
        assert max(five) - min(five) < 1e-6, (seed, five)
        # Â₂ = Â₃, which 11.3 derives and 11.4 uses, and F̂₂ in the same segment
        assert math.isclose(_angle(pt, "A", "B", "C"), _angle(pt, "A", "C", "F"))
        assert math.isclose(_angle(pt, "F", "C", "G"), _angle(pt, "A", "B", "C"))


def test_the_proofs_hold_on_the_figure():
    eng = _eng()
    for seed in _SEEDS:
        pt = _figure(eng.instantiate(touching_circles_tangent.id, seed=seed).params)

        def ln(x, y):
            return math.dist(pt[x], pt[y])

        assert math.isclose(ln("A", "G") * ln("A", "D"), ln("A", "C") * ln("A", "F"))
        # △AGF ||| △ABC, A↔A, G↔B, F↔C
        assert math.isclose(ln("G", "F") / ln("B", "C"), ln("A", "F") / ln("A", "C"))
        assert math.isclose(ln("A", "G") / ln("A", "B"), ln("A", "F") / ln("A", "C"))
        # △ACD ||| △FGC, A↔F, C↔G, D↔C
        assert math.isclose(ln("A", "C") / ln("F", "G"), ln("A", "D") / ln("F", "C"))
        assert math.isclose(ln("C", "D") / ln("G", "C"), ln("A", "C") / ln("F", "G"))
        assert math.isclose(
            ln("G", "F") ** 2, ln("B", "C") * ln("F", "C") * ln("A", "F") / ln("A", "D")
        )


def _plain(tex):
    return tex.replace(r"\hat{", "").replace("}", "").replace("{", "")


def test_the_card_states_the_named_angle_and_the_claims():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_tangent.id, seed=seed).params
        card = _card(p)
        L = p["labels"]
        named = {
            "EAG": f"{L['E']}{L['A']}{L['G']}",
            "D1": f"{L['D']}_1",
            "C4": f"{L['C']}_4",
        }[p["given"]]
        assert f"{named} = {p['letter']}$" in _plain(card.instruction), seed
        four, product, similar, square = card.subparts
        # the four angles listed are the five less the named one
        listed = {_plain(m).split(" = ")[0] for m in four.memo_steps}
        five = {
            f"{L['E']}{L['A']}{L['G']}",
            f"{L['D']}_1",
            f"{L['C']}_1",
            f"{L['C']}_4",
            f"{L['A']}{L['F']}{L['G']}",
        }
        assert listed == five - {named}, seed
        for part in (product, similar, square):
            claim = part.instruction.removeprefix("Prove that $").removesuffix("$.")
            assert claim in part.memo_steps[-1], (seed, part.part)


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(touching_circles_tangent.id, seed=s).params for s in _SEEDS]
    assert {p["given"] for p in ps} == {"EAG", "D1", "C4"}
    assert {p["product_form"] for p in ps} == {"product", "quotient"}
    assert {p["square_form"] for p in ps} == {"product", "quotient"}
    assert len({p["k"] for p in ps}) >= 5
    assert len({p["phi"] for p in ps}) >= 30


def test_the_card_renders_every_form():
    eng = _eng()
    seen = set()
    for seed in _SEEDS:
        p = eng.instantiate(touching_circles_tangent.id, seed=seed).params
        card = _card(p)
        assert "<svg" in card.graph_svg
        assert [s.marks for s in card.subparts] == [6, 4, 4, 6]
        assert all(s.auto_marks == 0 for s in card.subparts)
        seen.add((p["given"], p["product_form"], p["square_form"]))
    assert len(seen) == 12


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(touching_circles_tangent.id, seed=seed)
        assert touching_circles_tangent_in_scope(inst) == [], seed


def _drawn(**changes):
    p = {"k": 0.5, "phi": 120, "given": "EAG"}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_a_good_figure():
    assert touching_circles_tangent_in_scope(_drawn()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"phi": 95}, "off the figure"),
        ({"phi": 90}, "parallel"),
        ({"phi": 230}, "narrow"),
        ({"k": 1.2}, "radius"),
        ({"given": "B1"}, "named angle"),
    ],
    ids=["e-far-out", "tangents-parallel", "crowded", "radius-too-big", "bad-given"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = touching_circles_tangent_in_scope(_drawn(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_touching_circles_tangent,
    )

    assert (
        PROBLEMS[touching_circles_tangent.id].template
        is template_touching_circles_tangent
    )
