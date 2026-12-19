"""
Proportion and similarity — ``parallelogram_produced_side`` (2023 November P2 9),
numbers only.

The generator's answers are never trusted: both lengths are solved from what the
card prints (AB, EB and the ratio on AE, read off the stem) by the proportion
theorem and the similar triangles, and the figure is checked from the drawn
points: ABCD is a parallelogram, E is on AD produced at the printed ratio, F is on
both DC and EB, and the drawn EB : AB is the printed one. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import math
import re
import types
from fractions import Fraction

import pytest

from content.problems.parallelogram_produced_side import (
    _POOL,
    parallelogram_produced_side,
)
from content.scope.parallelogram_produced_side import (
    parallelogram_produced_side_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(300)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {parallelogram_produced_side.id: parallelogram_produced_side}
        )
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import (
        template_parallelogram_produced_side,
    )

    return template_parallelogram_produced_side(params)


_STEM = re.compile(
    r"\$(\w)(\w)(\w)(\w)\$ is a parallelogram, and \$(\w)\$ is a point on \$\1\4\$ "
    r"produced with \$\1\4 : (\4\5|\1\5) = (\d+) : (\d+)\$\. \$\5\2\$ crosses "
    r"\$\4\3\$ at \$(\w)\$\. \$\1\2 = (\d+)\$ units and \$\5\2 = (\d+)\$ units\."
)
_ASKED = re.compile(r"Calculate, with reasons, the length of \$(\w\w)\$\.")


def _printed(p):
    """The letters, AD : DE, AB and EB, and the two lengths asked, off the card."""
    card = _card(p)
    s = _STEM.fullmatch(card.instruction)
    assert s, card.instruction
    a, b, c, d, e = s[1], s[2], s[3], s[4], s[5]
    x, y = int(s[7]), int(s[8])
    ad, de = (x, y) if s[6] == d + e else (x, y - x)  # AD : AE = x : y
    prop, _, length = card.subparts
    asked = [_ASKED.fullmatch(part.instruction)[1] for part in (prop, length)]
    return (a, b, c, d, e, s[9]), (ad, de), int(s[10]), int(s[11]), asked


def _solve(p):
    """DF ∥ AB in △EAB: FB/EB = AD/AE and EF/EB = DE/AE (prop theorem);
    DF/AB = ED/EA (||| △s), FC = DC − DF with DC = AB."""
    (a, b, c, d, e, f), (ad, de), ab, eb, (on_eb, on_dc) = _printed(p)
    ae = ad + de
    lengths = {
        f + b: Fraction(eb * ad, ae),
        e + f: Fraction(eb * de, ae),
        d + f: Fraction(ab * de, ae),
        f + c: ab - Fraction(ab * de, ae),
    }
    out = (lengths[on_eb], lengths[on_dc])
    assert all(x.denominator == 1 and x > 0 for x in out), (p, out)
    return tuple(int(x) for x in out)


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parallelogram_produced_side.id, seed=seed).params
        assert _solve(p) == (p["answer_prop"], p["answer_length"]), seed


def test_the_figure_is_what_the_card_states():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parallelogram_produced_side.id, seed=seed).params
        pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
        a, b, c, d, e, f = (pt[k] for k in "ABCDEF")
        _, (ad, de), ab, eb, _ = _printed(p)
        assert math.isclose(a[0] + c[0], b[0] + d[0], abs_tol=1e-12), seed
        assert math.isclose(a[1] + c[1], b[1] + d[1], abs_tol=1e-12), seed
        assert math.isclose(math.dist(a, d) + math.dist(d, e), math.dist(a, e))
        assert math.isclose(math.dist(a, d) / math.dist(d, e), ad / de), seed
        assert math.isclose(math.dist(d, f) + math.dist(f, c), math.dist(d, c))
        assert math.isclose(math.dist(e, f) + math.dist(f, b), math.dist(e, b))
        assert math.isclose(math.dist(e, b) / math.dist(a, b), eb / ab), seed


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
        p = eng.instantiate(parallelogram_produced_side.id, seed=seed).params
        card = _card(p)
        prop, similar, length = card.subparts
        _, _, _, _, (on_eb, on_dc) = _printed(p)
        want_eb, want_dc = _solve(p)
        assert "prop theorem" in prop.memo_steps[0], seed
        assert prop.memo_steps[-1].endswith(rf"= {want_eb}\text{{ units}}"), seed
        assert prop.memo_steps[-1].startswith(on_eb), seed
        assert "common" in similar.memo_steps[1], seed
        assert sum("corresp" in s for s in similar.memo_steps) == 2, seed
        assert r"(\angle\angle\angle)" in similar.memo_steps[-1], seed
        assert length.memo_steps[-1].startswith(on_dc), seed
        assert length.memo_steps[-1].endswith(rf"= {want_dc}\text{{ units}}"), seed
        if on_dc[0] != p["labels"]["D"]:  # FC: through DC = AB
            assert any("opp sides" in s for s in length.memo_steps), seed
        for tex in [card.instruction] + [s.instruction for s in card.subparts]:
            assert _balanced(tex), (seed, tex)
        for part in card.subparts:
            for tex in part.memo_steps:
                assert _balanced(tex), (seed, tex)
        assert "<svg" in card.graph_svg


def _source_params():
    # 2023 November P2 Q9: AB = 14, AD : DE = 4 : 3, EB = 21; FB = 12, DF = 6,
    # FC = 8 (numbers only). The angle at A is free; 75° is drawn here.
    from content.problems.parallelogram_produced_side import drawn_ae

    alpha = 75
    ae = drawn_ae(alpha, 21 / 14)
    ex, ey = ae * math.cos(math.radians(alpha)), ae * math.sin(math.radians(alpha))
    dx, dy = ex * 4 / 7, ey * 4 / 7
    return {
        "m": 4,
        "n": 3,
        "ab": 14,
        "eb": 21,
        "ratio_form": "DE",
        "prop_ask": "FB",
        "length_ask": "FC",
        "alpha": alpha,
        "labels": {k: k for k in "ABCDEF"},
        "pts": {
            "A": (0.0, 0.0),
            "B": (1.0, 0.0),
            "C": (dx + 1.0, dy),
            "D": (dx, dy),
            "E": (ex, ey),
            "F": (dx + 3 / 7, dy),
        },
        "pose": {"rotate_deg": 0.0, "scale": 1.0, "reflect": False},
        "answer_prop": 12,
        "answer_length": 8,
        "variant": "pps-FB-FC",
    }


def test_the_source_numbers_reproduce_its_answers():
    p = _source_params()
    card = _card(p)
    assert "AD : DE = 4 : 3" in card.instruction
    assert "AB = 14" in card.instruction and "EB = 21" in card.instruction
    assert _solve(p) == (12, 8)
    prop, similar, length = card.subparts
    assert prop.memo_steps[-1] == r"FB = \frac{4}{7} \times 21 = 12\text{ units}"
    assert similar.instruction == r"Prove that $\triangle EDF\ |||\ \triangle EAB$."
    assert length.memo_steps[-1] == r"FC = DC - DF = 14 - 6 = 8\text{ units}"
    assert parallelogram_produced_side_in_scope(types.SimpleNamespace(params=p)) == []


def test_the_draw_varies():
    eng = _eng()
    ps = [
        eng.instantiate(parallelogram_produced_side.id, seed=s).params for s in _SEEDS
    ]
    assert {p["ratio_form"] for p in ps} == {"DE", "AE"}
    assert {p["prop_ask"] for p in ps} == {"FB", "EF"}
    assert {p["length_ask"] for p in ps} == {"FC", "DF"}
    assert len({(p["m"], p["n"]) for p in ps}) > 12
    assert len({(p["ab"], p["eb"]) for p in ps}) > 60
    assert len({p["labels"]["A"] for p in ps}) > 3
    assert (4, 3, 2, 3) in _POOL


# ── grading ──────────────────────────────────────────────────────────────────────


def test_both_lengths_are_engine_graded():
    inst = _eng().instantiate(parallelogram_produced_side.id, seed=7)
    on_eb, on_dc = int(inst.params["answer_prop"]), int(inst.params["answer_length"])
    right = inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(str(on_eb)), SubmittedStep(str(on_dc))])
    )
    assert (right.marks_awarded, right.marks_possible) == (2, 2)
    wrong = inst.verifier.rate(
        SolutionAttempt(
            steps=[SubmittedStep(str(on_eb)), SubmittedStep(str(on_dc + 1))]
        )
    )
    assert wrong.marks_awarded == 1


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(parallelogram_produced_side.id, seed=seed)
        assert parallelogram_produced_side_in_scope(inst) == [], seed


def _stretched(ae):
    """The source's figure with AE drawn ae times AB, the rest following it."""
    ex, ey = ae * math.cos(math.radians(75)), ae * math.sin(math.radians(75))
    dx, dy = ex * 4 / 7, ey * 4 / 7
    return {"C": (dx + 1, dy), "D": (dx, dy), "E": (ex, ey), "F": (dx + 3 / 7, dy)}


def _source(**changes):
    p = _source_params()
    pts = changes.pop("pts", {})
    p["pts"] = {**p["pts"], **pts}
    p.update(changes)
    return types.SimpleNamespace(params=p)


@pytest.mark.parametrize(
    "change, match",
    [
        ({"answer_prop": 13}, "not the solved FB"),
        ({"answer_length": 6}, "not the solved FC"),
        ({"eb": 20}, "not one positive whole"),
        ({"m": 8, "n": 6, "ab": 28, "eb": 42}, "lowest terms"),
        ({"ab": 14.0}, "not positive wholes"),
        ({"prop_ask": "AE"}, "not a named one"),
        ({"labels": {**{k: k for k in "ABCDE"}, "F": "A"}}, "point letters"),
        ({"pts": {"C": (1.5, 1.2)}}, "not a parallelogram"),
        ({"pts": {"E": (0.0, 2.0)}}, "AD produced"),
        ({"pts": {"F": (0.5, 0.5)}}, "not on DC"),
        ({"eb": 28, "answer_prop": 16}, "the drawn EB : AB"),
        ({"pts": _stretched(3.0)}, "label room"),
    ],
    ids=[
        "wrong-prop",
        "wrong-length",
        "not-whole",
        "not-lowest",
        "not-whole-given",
        "bad-ask",
        "repeated-letter",
        "not-parallelogram",
        "e-off-line",
        "f-off-dc",
        "eb-not-drawn",
        "crowded",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = parallelogram_produced_side_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_parallelogram_produced_side,
    )

    assert (
        PROBLEMS[parallelogram_produced_side.id].template
        is template_parallelogram_produced_side
    )
