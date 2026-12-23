"""
``background_radiation_tap`` (0625 2026 May/June P42 9(b)): complete the name of
the radiation always around us.

The generator's answer is never trusted: the printed sentence is checked to
describe radiation present with no source nearby, and every printed option is
marked by the engine, only "background" earning the mark. The F1 predicate is
exercised both ways. Numbers only: the words are ours.
"""

import re

import pytest

from content.problems.background_radiation_tap import background_radiation_tap
from content.scope.background_radiation_tap import (
    background_radiation_tap_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(100)
P = background_radiation_tap


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _marks(inst, pick):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=[pick])])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_only_background_earns_the_mark(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    html = card.response.question_html("9(b)")
    words = re.search(r'class="tap-words">(.*?)</div>', html)[1]
    # what is always there, with no source nearby, is the background
    assert "always present" in words or "no radioactive source nearby" in words
    options = re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', html)
    assert "background" in options and len(options) == 4
    for o in options:
        assert _marks(inst, o) == (o == "background"), (seed, o)
    assert "<b>background</b>" in card.worked_steps[0]


def test_both_sentences_are_drawn():
    keys = {_eng().instantiate(P.id, seed=s).params["sentence"] for s in _SEEDS}
    assert keys == {"always", "count"}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert background_radiation_tap_in_scope(inst) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "blanks": [dict(params["blanks"][0])]}
    change(params, params["blanks"][0])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, b: p.update(sentence="cosmic"),
        lambda p, b: b.update(accepted=["corrected"]),
        lambda p, b: b.update(accepted=["background", "alpha"]),
        lambda p, b: b.update(options=["background", "alpha", "infrared"]),
        lambda p, b: b.update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert background_radiation_tap_in_scope(_broken(change)) != []
