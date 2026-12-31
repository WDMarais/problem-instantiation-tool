"""
``decay_curve_sketch`` (practice on 0625 2026 May/June P42 9(a)(ii)): the decay
curve over eight isotopes. Numbers only: the words are ours.

The amount, the half-life and the time axis are read off the printed question, in
its own units, and the memo's halvings and pairs worked out again from them; both
figures' labels are checked against the card and for room. Every isotope's printed
half-life is checked against the accepted value, written here from references. The
paper's family keeps the source's setting, and the F1 predicate is exercised both
ways. (The curve's own shape is checked in test_decay_curve_draw.py: the renderer
is the same.)
"""

import itertools
import re
from collections import Counter

import pytest

from content.problems.decay_curve_draw import decay_curve_draw
from content.problems.decay_curve_sketch import DECAYS, decay_curve_sketch
from content.scope.decay_curve_sketch import decay_curve_sketch_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from tests.physics_card import numbers
from worksheets.templates.physics_draw import (
    template_decay_curve_draw,
    template_decay_curve_sketch,
)

_SEEDS = range(300)
_TAG = re.compile(r"<[^>]+>")
P = decay_curve_sketch
_ENGINE = Engine(
    registry=InMemoryRegistry({P.id: P, decay_curve_draw.id: decay_curve_draw})
)

_DAY = 1 / 365.25
# accepted half-lives, in years
_ACCEPTED = {
    "carbon-14": 5700,
    "potassium-40": 1.248e9,
    "radon-222": 3.8215 * _DAY,
    "uranium-238": 4.463e9,
    "cobalt-56": 77.24 * _DAY,
    "plutonium-238": 87.7,
    "iodine-131": 8.025 * _DAY,
    "americium-241": 432.6,
}
_YEARS = {"years": 1, "million years": 1e6, "billion years": 1e9, "days": _DAY}


def _params(seed):
    return _ENGINE.instantiate(P.id, seed=seed).params


@pytest.fixture(scope="module")
def cards():
    return [template_decay_curve_sketch(_params(s)) for s in _SEEDS]


def _maths(text: str) -> list[float]:
    """The numbers in the text's maths, isotope numbers (prose) left out."""
    return [float(n) for n in numbers(" ; ".join(re.findall(r"\$([^$]+)\$", text)))]


def _under(svg: str) -> list[tuple[float, str]]:
    """The numbers under the time axis, left to right, with their pixel x (a
    thousands space, a thin gap, left out)."""
    y0 = float(re.search(r'<line x1="[\d.]+" y1="([\d.]+)"', svg)[1])
    found = re.findall(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', svg)
    texts = [(float(x), float(y), s.replace("\u00a0", "")) for x, y, s in found]
    return sorted((x, s) for x, y, s in texts if y > y0 + 5 and s[0].isdigit())


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_params(s)["setting"] for s in _SEEDS)
    assert set(seen) == {d.setting.name for d in DECAYS} and len(seen) == 8
    assert min(seen.values()) > len(_SEEDS) / 8 / 2, seen


def test_each_isotope_has_its_accepted_half_life(cards):
    seen = set()
    for card in cards:
        text = _TAG.sub("", card.instruction)
        isotope, life, unit = re.search(
            r"half-life of (\S+) is \$([^$]+)\$ ([a-z ]+)\.", text
        ).groups()
        assert float(numbers(life)[0]) * _YEARS[unit] == pytest.approx(
            _ACCEPTED[isotope], rel=0.01
        )
        assert isotope in text.split(" The half-life")[0]
        seen.add(isotope)
    assert seen == set(_ACCEPTED)


def test_an_isotope_s_name_stays_on_one_line(cards):
    """A line may break at a hyphen: "potassium-" was left alone on a phone."""
    paper = Engine(registry=InMemoryRegistry({decay_curve_draw.id: decay_curve_draw}))
    tree = template_decay_curve_draw(
        paper.instantiate(decay_curve_draw.id, seed=1).params
    )
    for card in [*cards, tree]:
        kept = re.findall(
            r'<span style="white-space:nowrap">([a-z]+-\d+)</span>', card.instruction
        )
        named = re.findall(r"[a-z]+-\d+", card.instruction)
        assert kept == named and len(kept) == 3, card.instruction


def test_the_memo_halves_the_printed_amount_every_printed_half_life(cards):
    for card in cards:
        start, life, _ = _maths(card.instruction)
        halving, first, _, pair = card.worked_steps
        want = [life, start, start / 2, life, start / 4, 2 * life]
        assert _maths(halving) == pytest.approx(want)
        assert _maths(first) == [start]
        assert _maths(pair) == pytest.approx([start / 2, life, start / 4, 2 * life])


def test_the_figures_carry_the_card_s_numbers_with_room_between(cards):
    for card in cards:
        _, life, span = _maths(card.instruction)
        assert [float(s) for _, s in _under(card.graph_svg)] == [0, span]
        under = _under(card.memo_svg)
        assert [float(s) for _, s in under] == pytest.approx([0, life, 2 * life, span])
        for (a, s), (b, t) in itertools.pairwise(under):
            assert b - a > 0.29 * 12.5 * (len(s) + len(t) + 2), card.instruction
        unit = re.search(r"next \$[^$]+\$ ([a-z ]+)\.", card.instruction)[1]
        assert f">time ({unit})<" in card.graph_svg


def test_the_paper_s_family_keeps_the_source_s_setting():
    for seed in range(100):
        params = _ENGINE.instantiate(decay_curve_draw.id, seed=seed).params
        assert params["setting"] == "tree"


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert decay_curve_sketch_in_scope(_ENGINE.instantiate(P.id, seed=seed)) == []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(setting="crude oil"),
        lambda p: p.update(half_life=p["half_life"] * 2),
        lambda p: p.update(amount=p["amount"] + 1),
        lambda p: p.update(span=p["span"] * 10),
        lambda p: p.update(points=p["points"][:2] + [p["points"][0]]),
        lambda p: p.update(
            setting="hospital" if p["setting"] != "hospital" else "tree"
        ),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    params = dict(_params(2))
    change(params)
    inst = _ENGINE.instantiate(P.id, params=params)
    assert decay_curve_sketch_in_scope(inst) != []
