"""
Euclidean geometry — ``isosceles_cyclic_two_tangents`` (2023 November P2 10),
numbers only.

Nothing is engine-graded, so the tests check that what the card asks to prove is
true of the drawn figure, rebuilt here from t by another route (A where the two
tangents cross, perpendicular to their radii; S, B, C and M as line cuts), and that
every step of the three memos holds on it: Ŝ₂ = PQ̂R = R̂₃ = Ŝ₃, R̂₁ + R̂₂ = PQ̂R,
P̂₁ = R̂₂ and P̂₂ = Â₁, SMRC concyclic, and RP tangent to the circle PSA. The
memo's claims are checked against the card's text, and the F1 predicate is
exercised both ways.
"""

import math
import types

import pytest

from content.problems.isosceles_cyclic_two_tangents import (
    T_RANGE,
    isosceles_cyclic_two_tangents,
)
from content.scope.isosceles_cyclic_two_tangents import (
    isosceles_cyclic_two_tangents_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(200)
_ROLES = ("P", "Q", "R", "S", "A", "B", "C", "M")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {isosceles_cyclic_two_tangents.id: isosceles_cyclic_two_tangents}
        )
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import (
        template_isosceles_cyclic_two_tangents,
    )

    return template_isosceles_cyclic_two_tangents(params)


def _cross(p1, d1, p2, d2):
    """Where the line through p1 along d1 crosses the line through p2 along d2."""
    det = d1[0] * -d2[1] + d2[0] * d1[1]
    s = ((p2[0] - p1[0]) * -d2[1] + d2[0] * (p2[1] - p1[1])) / det
    return (p1[0] + s * d1[0], p1[1] + s * d1[1])


def _through(a, b):
    return (a, (b[0] - a[0], b[1] - a[1]))


def _rebuilt(t):
    """The figure for Q and R at t° either side of P, the unit circle's foot."""
    r = math.radians(t)
    p, q, rr = (0.0, -1.0), (math.sin(r), -math.cos(r)), (-math.sin(r), -math.cos(r))
    # the tangents are perpendicular to the radii OP and OR
    a = _cross(p, (1.0, 0.0), rr, (rr[1], -rr[0]))
    # S: the other root of |q + s(a − q)|² = 1, s = 0 being Q
    d = (a[0] - q[0], a[1] - q[1])
    s = -2 * (q[0] * d[0] + q[1] * d[1]) / (d[0] ** 2 + d[1] ** 2)
    sp = (q[0] + s * d[0], q[1] + s * d[1])
    return {
        "P": p,
        "Q": q,
        "R": rr,
        "S": sp,
        "A": a,
        "B": _cross(*_through(rr, sp), *_through(p, a)),
        "C": _cross(*_through(p, sp), *_through(rr, a)),
        "M": _cross(*_through(p, rr), *_through(q, sp)),
    }


def _angle(pt, v, x, y):
    (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
    t = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
    return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))


def _drawn(p):
    return {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}


# ── the claims hold on the drawn figure ──────────────────────────────────────────


def test_the_drawn_figure_is_the_rebuilt_one():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(isosceles_cyclic_two_tangents.id, seed=seed).params
        drawn, want = _drawn(p), _rebuilt(p["t"])
        for k in _ROLES:
            assert math.dist(drawn[k], want[k]) < 1e-9, (seed, k)


def test_every_memo_step_holds_on_the_figure():
    for t in range(T_RANGE[0], T_RANGE[1] + 1):
        pt = _rebuilt(t)

        def ang(v, x, y):
            return _angle(pt, v, x, y)

        s1, s2, s3 = ang("S", "A", "B"), ang("S", "B", "P"), ang("S", "P", "Q")
        r1, r2, r3 = ang("R", "A", "S"), ang("R", "S", "P"), ang("R", "P", "Q")
        p1, p2 = ang("P", "A", "S"), ang("P", "S", "R")
        a1 = ang("A", "P", "S")
        pqr = ang("Q", "P", "R")
        # 10.1: ext ∠ of cyclic quad, ∠s opp equal sides, same segment
        assert math.isclose(s2, pqr) and math.isclose(r3, pqr), t
        assert math.isclose(s3, r3), t
        # 10.2: tan-chord, then Ŝ₃ = R̂₁ + R̂₂, the exterior angle of SMRC at S
        assert math.isclose(r1 + r2, pqr), t
        # Ŝ₃ is SMRC's exterior angle at S (SM along SQ, SC opposite SP), and
        # R̂₁ + R̂₂ its interior opposite angle MR̂C
        assert math.isclose(s3, 180 - ang("S", "M", "C")), t
        assert math.isclose(r1 + r2, ang("R", "M", "C")), t
        assert math.isclose(s3, r1 + r2), t
        # 10.3: ext ∠ of △PSR and △PSA, tan-chord, then P̂₂ = Â₁
        assert math.isclose(s2, r2 + p2) and math.isclose(s3, p1 + a1), t
        assert math.isclose(p1, r2) and math.isclose(p2, a1), t
        # Ŝ₁, Ŝ₂, Ŝ₃ fill the straight angle from SA round to SQ
        assert math.isclose(s1 + s2 + s3, 180), t


def _concyclic(a, b, c, d):
    """d on the circle through a, b and c."""
    (x1, y1), (x2, y2), (x3, y3) = a, b, c
    k = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    q1, q2, q3 = x1**2 + y1**2, x2**2 + y2**2, x3**2 + y3**2
    o = (
        (q1 * (y2 - y3) + q2 * (y3 - y1) + q3 * (y1 - y2)) / k,
        (q1 * (x3 - x2) + q2 * (x1 - x3) + q3 * (x2 - x1)) / k,
    )
    return o, math.isclose(math.dist(o, d), math.dist(o, a))


def test_the_claims_are_true_of_the_figure():
    for t in range(T_RANGE[0], T_RANGE[1] + 1):
        pt = _rebuilt(t)
        # 10.1 and the stem: PQRS cyclic with PQ = PR
        assert _concyclic(pt["P"], pt["Q"], pt["R"], pt["S"])[1], t
        assert math.isclose(math.dist(pt["P"], pt["Q"]), math.dist(pt["P"], pt["R"]))
        # 10.2: SMRC cyclic
        assert _concyclic(pt["S"], pt["M"], pt["R"], pt["C"])[1], t
        # 10.3: RP ⟂ the radius at P of the circle PSA
        o, _ = _concyclic(pt["P"], pt["S"], pt["A"], pt["P"])
        rp = (pt["R"][0] - pt["P"][0], pt["R"][1] - pt["P"][1])
        op = (pt["P"][0] - o[0], pt["P"][1] - o[1])
        assert abs(rp[0] * op[0] + rp[1] * op[1]) < 1e-9, t


def _plain(tex):
    return tex.replace(r"\hat{", "").replace("}", "").replace("{", "")


def test_the_card_states_the_figure_and_the_claims():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(isosceles_cyclic_two_tangents.id, seed=seed).params
        L = p["labels"]
        P, Q, R, S, A, B, C, M = (L[k] for k in _ROLES)
        card = _card(p)
        stem = card.instruction
        assert f"${P}{Q}{R}{S}$ is a cyclic quadrilateral" in stem, seed
        assert f"${P}{Q} = {P}{R}$" in stem, seed
        assert f"at ${P}$ and ${R}$ meet at ${A}$" in stem, seed
        assert f"${Q}{S}$ produced" in stem, seed
        assert f"${R}{S}$ produced meets ${A}{P}$ at ${B}$" in stem, seed
        assert f"${P}{S}$ produced meets ${A}{R}$ at ${C}$" in stem, seed
        assert f"${P}{R}$ cuts ${Q}{S}$ at ${M}$" in stem, seed
        equal, cyclic, tangent = card.subparts
        assert _plain(equal.instruction) == f"Prove that ${S}_2 = {S}_3$.", seed
        assert f"{S}{M}{R}{C}" in cyclic.instruction, seed
        assert f"{S}{M}{R}{C}" in cyclic.memo_steps[-1], seed
        assert "converse ext" in cyclic.memo_steps[-1], seed
        assert f"{R}{P}" in tangent.instruction, seed
        assert "converse tan-chord" in tangent.memo_steps[-1], seed
        assert _plain(tangent.memo_steps[-2]).startswith(f"\\therefore {P}_2 = {A}_1")
        assert "<svg" in card.graph_svg
        assert [s.marks for s in card.subparts] == [5, 4, 6]
        assert all(s.auto_marks == 0 for s in card.subparts)


def test_the_draw_varies():
    eng = _eng()
    ps = [
        eng.instantiate(isosceles_cyclic_two_tangents.id, seed=s).params for s in _SEEDS
    ]
    assert len({p["t"] for p in ps}) >= 25
    assert len({p["labels"]["P"] for p in ps}) == 5
    assert {p["pose"]["reflect"] for p in ps} == {True, False}


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(isosceles_cyclic_two_tangents.id, seed=seed)
        assert isosceles_cyclic_two_tangents_in_scope(inst) == [], seed


def _figure(t=120, **pts):
    p = {
        "t": t,
        "pts": {**_rebuilt(t), **pts},
        "labels": dict(zip(_ROLES, _ROLES)),
    }
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_a_good_figure():
    assert isosceles_cyclic_two_tangents_in_scope(_figure()) == []


def _nudged(role, dx=0.05, dy=0.0, t=120):
    x, y = _rebuilt(t)[role]
    return {role: (x + dx, y + dy)}


@pytest.mark.parametrize(
    "change, match",
    [
        (_nudged("S", 0.0, 0.05), "not on the circle"),
        (_nudged("Q", 0.05, 0.0), "PQ is not PR"),
        (_nudged("A", 0.05, 0.0), "tangent at"),
        (_nudged("B", 0.05, 0.0), "B is not on RS produced"),
        (_nudged("C", 0.0, 0.05), "C is not on PS produced"),
        (_nudged("M", 0.0, 0.05), "M is not where PR cuts QS"),
        ({"t": 96, "pts": _rebuilt(96)}, "crowd"),
        ({"t": 144, "pts": _rebuilt(144)}, "no room for the numeral"),
    ],
    ids=[
        "s-off",
        "not-isosceles",
        "a-off",
        "b-off",
        "c-off",
        "m-off",
        "t-low",
        "t-high",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    if "pts" in change:
        inst = _figure(change["t"])
        inst.params["pts"] = change["pts"]
    else:
        inst = _figure(**change)
    reasons = isosceles_cyclic_two_tangents_in_scope(inst)
    assert any(match in r for r in reasons), reasons


def test_the_predicate_rejects_repeated_letters():
    inst = _figure()
    inst.params["labels"] = {**inst.params["labels"], "M": "P"}
    reasons = isosceles_cyclic_two_tangents_in_scope(inst)
    assert any("point letters" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_isosceles_cyclic_two_tangents,
    )

    assert (
        PROBLEMS[isosceles_cyclic_two_tangents.id].template
        is template_isosceles_cyclic_two_tangents
    )
